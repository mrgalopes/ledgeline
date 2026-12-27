import {fireEvent, render, screen, waitFor} from "@testing-library/svelte";
import {afterEach, beforeEach, describe, expect, it, vi} from "vitest";
import {connectFakeEngine, journalInfoBody, routes} from "#lib/testing/fakeEngine.js";
import {balanceSeriesWire} from "#lib/testing/balanceSeriesFixture.js";
import {journal} from "#lib/stores/journal.svelte.js";
import {editing} from "#lib/stores/editing.svelte.js";
import FixedIncomeBalancePanel from "./FixedIncomeBalancePanel.svelte";

const ACCOUNT = "Assets:Investimentos:Itau:CDB";
let posted: unknown[] = [];
let balanceRequests = 0;
let delayedRunning: (() => Promise<Response>) | null = null;

async function mount(current = "2100000", commodities = ["BRL"]) {
    await connectFakeEngine();
    posted = [];
    balanceRequests = 0;
    const table = routes({
        "/api/journal": journalInfoBody({contextId: "test-ledger", accounts: {[ACCOUNT]: {type: "asset", typeDeclared: true}}}),
        "/api/transactions": {},
        "/api/journal/running": {
            generation: "fake-1",
            account: ACCOUNT,
            commodities: commodities.map((commodity) => ({commodity, postings: 1})),
            assertions: {},
        },
        "/api/journal/running/series": balanceSeriesWire({
            account: ACCOUNT,
            commodity: "BRL",
            from: "2026-12-26",
            to: "2026-12-26",
            interval: "daily",
            points: [{bucket: "2026-12-26", label: "26 dez", end: "2026-12-26", balance: {m: current, p: 2}, tindex: 1, failures: []}],
        }),
    });
    vi.stubGlobal("fetch", (input: unknown, init?: RequestInit) => {
        if (init?.method === "POST") {
            posted.push(JSON.parse(String(init.body)));
            return Promise.resolve(new Response(JSON.stringify({index: 2}), {status: 201}));
        }
        if (String(input).includes("/api/journal/running")) balanceRequests++;
        if (String(input).includes("/api/journal/running?") && delayedRunning !== null) return delayedRunning();
        return table(String(input));
    });
    await journal.refresh({force: true});
    await editing.probe();
    const view = render(FixedIncomeBalancePanel);
    await fireEvent.click(screen.getByText("Update investment balance"));
    await fireEvent.input(screen.getByLabelText("Investment account"), {target: {value: ACCOUNT}});
    if (screen.getByLabelText<HTMLInputElement>("Offset account").value === "")
        await fireEvent.input(screen.getByLabelText("Offset account"), {target: {value: "Income:CDB"}});
    await fireEvent.input(screen.getByLabelText("Balance date"), {target: {value: "2026-12-26"}});
    await fireEvent.input(screen.getByLabelText("Bank balance"), {target: {value: "21.234,56"}});
    return view;
}

beforeEach(() => {
    localStorage.clear();
    delayedRunning = null;
});
afterEach(() => vi.unstubAllGlobals());

describe("COMPONENT saldo observado de renda fixa", () => {
    it("confere a diferença e registra um saldo final em BRL", async () => {
        await mount();
        expect((await screen.findByTestId("fixed-income-preview")).textContent).toContain("R$ 234,56");
        await fireEvent.click(screen.getByText("Save balance"));
        await screen.findByText("Balance saved.");
        expect(posted).toHaveLength(1);
        expect(posted[0]).toMatchObject({
            postings: [{account: ACCOUNT, balanceAssertion: {amount: {commodity: "BRL", quantity: {mantissa: "2123456", places: 2}}}}, {account: "Income:CDB"}],
        });
    });
    it("não cria lançamento quando o saldo já coincide e invalida a prévia ao editar", async () => {
        await mount("2123456");
        await screen.findByText("The balance is up to date. No transaction will be created.");
        expect(screen.getByText<HTMLButtonElement>("Save balance").disabled).toBe(true);
        await fireEvent.input(screen.getByLabelText("Bank balance"), {target: {value: "22.000,00"}});
        expect(screen.getByTestId("fixed-income-preview").textContent).toContain("R$ 765,44");
        expect(posted).toHaveLength(0);
    });
    it("recusa contas com cotas ou outra moeda", async () => {
        await mount("2100000", ["BRL", "CDB"]);
        expect((await screen.findByRole("alert")).textContent).toContain("only in BRL");
        expect(screen.getByText<HTMLButtonElement>("Save balance").disabled).toBe(true);
    });
    it("loads the recorded balance automatically and changes the difference without refetching", async () => {
        await mount();
        await screen.findByTestId("fixed-income-preview");
        const requests = balanceRequests;
        await fireEvent.input(screen.getByLabelText("Bank balance"), {target: {value: "22.000,00"}});
        expect(screen.getByTestId("fixed-income-preview").textContent).toContain("R$ 1.000,00");
        expect(balanceRequests).toBe(requests);
        expect(screen.queryByText("Check balance")).toBeNull();
    });
    it("remembers the chosen offset after a successful save and clears it for a different investment", async () => {
        const view = await mount();
        await screen.findByTestId("fixed-income-preview");
        await fireEvent.input(screen.getByLabelText("Offset account"), {target: {value: "Income:Custom investment"}});
        await fireEvent.click(screen.getByText("Save balance"));
        await screen.findByText("Balance saved.");
        view.unmount();
        await mount();
        expect(screen.getByLabelText<HTMLInputElement>("Offset account").value).toBe("Income:Custom investment");
        await fireEvent.input(screen.getByLabelText("Investment account"), {target: {value: "Assets:Another investment"}});
        expect(screen.getByLabelText<HTMLInputElement>("Offset account").value).toBe("");
        expect(screen.getByText<HTMLButtonElement>("Save balance").disabled).toBe(true);
    });
    it("ignores a balance response after the selected account changes", async () => {
        let release!: (response: Response) => void;
        delayedRunning = () =>
            new Promise<Response>((resolve) => {
                release = resolve;
            });
        await mount();
        await waitFor(() => expect(release).toBeTypeOf("function"));
        await fireEvent.input(screen.getByLabelText("Investment account"), {target: {value: "Assets:Another investment"}});
        release(new Response(JSON.stringify({generation: "fake-1", account: ACCOUNT, commodities: [{commodity: "BRL", postings: 1}], assertions: {}})));
        await waitFor(() => expect(screen.queryByTestId("fixed-income-preview")).toBeNull());
        expect(screen.getByText<HTMLButtonElement>("Save balance").disabled).toBe(true);
    });
});

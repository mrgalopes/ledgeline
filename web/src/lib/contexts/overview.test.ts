import {describe, expect, it} from "vitest";
import {dec, type MixedAmount} from "#lib/domain/money.js";
import type {AccountReport, AccountReportSection, AccountSectionKind} from "#lib/reports/types.js";
import {overviewGroups, overviewTotal} from "./overview";

const amount = (n: number, symbol = "BRL"): MixedAmount => (n === 0 ? new Map() : new Map([[symbol, dec(BigInt(n), 2)]]));
const row = (account: string, n: number, symbol = "BRL") => ({
    account,
    depth: account.split(":").length,
    values: [amount(n, symbol)],
    summary: amount(n, symbol),
});
const section = (section: AccountSectionKind, rows: ReturnType<typeof row>[]): AccountReportSection => ({
    section,
    reading: section === "assets" || section === "liabilities" ? "balance" : "change",
    rows,
    totals: [],
    summary: new Map(),
});
const report = (sections: AccountReportSection[]): AccountReport => ({kind: "accounts", buckets: ["2026"], periods: [], sections});
const prefs = {names: ["Pessoal", "Empresa"], selected: [] as string[], exceptions: {}};

describe("overview of every context", () => {
    it("counts direct parent postings once, preserves currencies, and includes zero and unassigned accounts", () => {
        const root = {...row("Assets", 15000), values: [new Map([...amount(15000), ...amount(200, "USD")])]};
        const groups = overviewGroups(
            report([
                section("assets", [
                    root,
                    row("Assets:Pessoal", 12000),
                    row("Assets:Pessoal:Banco", 10000),
                    row("Assets:Empresa:Banco", 3000),
                    row("Assets:Legado", 0),
                    row("Assets:Empresa:Dólar", 200, "USD"),
                ]),
                section("liabilities", [row("Liabilities:Pessoal:Cartão", -2500)]),
            ]),
            prefs
        );
        // Parent contains its own 20 BRL; its child's 100 BRL is counted once.
        const personal = groups.find((g) => g.name === "Pessoal")!;
        expect(personal.assets).toEqual(amount(12000));
        expect(personal.netWorth).toEqual(amount(9500));
        expect(personal.accounts.find((a) => a.account === "Assets:Pessoal")?.amount).toEqual(amount(2000));
        expect(groups.find((g) => g.name === null)?.accounts.map((a) => a.account)).toContain("Assets:Legado");
        expect(groups.find((g) => g.name === "Empresa")?.assets.get("USD")).toEqual(dec(200n, 2));
        expect(overviewTotal(groups).netWorth.get("BRL")).toEqual(dec(12500n, 2));
        expect(overviewTotal(groups).netWorth.get("USD")).toEqual(dec(200n, 2));
    });

    it("assigns exact exceptions before filtering and totals only the selected groups", () => {
        const book = report([section("assets", [row("Assets:Pessoal", 12000), row("Assets:Pessoal:Banco", 10000), row("Assets:Pessoal:Banco:Reserva", 3000)])]);
        const groups = overviewGroups(book, {...prefs, exceptions: {"Assets:Pessoal:Banco": "Empresa"}});
        expect(groups.find((g) => g.name === "Empresa")?.assets).toEqual(amount(7000));
        expect(groups.find((g) => g.name === "Pessoal")?.assets).toEqual(amount(5000));
        expect(overviewTotal(groups).assets).toEqual(amount(12000));
        const selected = overviewGroups(book, {...prefs, selected: ["Empresa"], exceptions: {"Assets:Pessoal:Banco": "Empresa"}});
        expect(selected.map((group) => group.name)).toEqual(["Empresa"]);
        expect(overviewTotal(selected).assets).toEqual(amount(7000));
        expect(overviewGroups(book, {...prefs, selected: prefs.names})).toEqual(overviewGroups(book, prefs));
    });

    it("uses closing balances for assets and full year activity even with no activity in the last month", () => {
        const asset = {...row("Assets:Empresa:Banco", 8000), values: [amount(6000), amount(8000)], summary: amount(2000)};
        const revenue = {...row("Income:Empresa:Serviços", -10010), values: [amount(-10010), amount(0)]};
        const expense = {...row("Expenses:Empresa:Taxa", 10), values: [amount(10), amount(0)]};
        const [group] = overviewGroups(report([section("assets", [asset]), section("revenue", [revenue]), section("expenses", [expense])]), {
            ...prefs,
            names: ["Empresa"],
        });
        expect(group.assets).toEqual(amount(8000));
        expect(group.result).toEqual(amount(10000));
    });

    it("keeps unconfigured books and contexts with no accounts visible", () => {
        expect(overviewGroups(report([]), prefs).map((g) => g.name)).toEqual(prefs.names);
        const groups = overviewGroups(report([section("assets", [row("Assets:Bank", 100)])]), {names: [], selected: [], exceptions: {}});
        expect(groups[0].name).toBeNull();
        expect(groups[0].assets).toEqual(amount(100));
        expect(overviewTotal([]).accounts).toEqual([]);
    });
});

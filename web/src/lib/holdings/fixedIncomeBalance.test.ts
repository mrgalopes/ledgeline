import {describe, expect, it} from "vitest";
import {dec} from "#lib/domain/money.js";
import {balanceAccounts, observationError, observationTransaction, parseBRL} from "./fixedIncomeBalance";

describe("saldo observado de renda fixa", () => {
    it("lê reais brasileiros com precisão e permite zerar o investimento", () => {
        expect(parseBRL("R$ 21.234,56")).toEqual(dec(2123456n, 2));
        expect(parseBRL("1234,5")).toEqual(dec(123450n, 2));
        expect(parseBRL("0")).toEqual(dec(0n, 2));
        expect(parseBRL("999999999999999999,99")).toEqual(dec(99999999999999999999n, 2));
    });
    it("recusa sinais, decimais ambíguos e grupos inválidos", () => {
        for (const text of ["-1,00", "1.23", "1,234", "1.23.456,00", "", "NaN", "1e3", "1,2,3"]) expect(parseBRL(text)).toBeNull();
    });
    it("oferece somente contas de ativo sem descendentes", () => {
        expect(balanceAccounts(["assets", "assets:itau", "assets:itau:cdb", "liabilities:card"], new Map())).toEqual(["assets:itau:cdb"]);
    });
    it("exige conta explícita e data válida sem saldo futuro", () => {
        expect(observationError("assets:cdb", "2026-12-26", "21.234,56", ["assets:cdb"], "2026-12-26")).toBeNull();
        expect(observationError("", "2026-12-26", "1", ["assets:cdb"], "2026-12-26")).toMatch(/Choose/);
        expect(observationError("assets:cdb", "2026-02-30", "1", ["assets:cdb"], "2026-12-26")).toMatch(/date/);
        expect(observationError("assets:cdb", "2026-12-27", "1", ["assets:cdb"], "2026-12-26")).toMatch(/date/);
    });
    it("registra saldo final e critério sem transformar a diferença em rendimento", () => {
        const body = observationTransaction({account: "assets:cdb", counterpart: "Income:CDB", date: "2026-12-26", amountBRL: dec(2123456n, 2), basis: "net"});
        expect(body.postings).toEqual([
            {account: "assets:cdb", balanceAssertion: {amount: {commodity: "BRL", quantity: {mantissa: "2123456", places: 2}}, inclusive: false, total: false}},
            {account: "Income:CDB"},
        ]);
        expect(body.comment).toContain("balance-basis: net");
        expect(body.position).toBe("dateOrdered");
    });
    it("requires an explicit offset account", () => {
        for (const counterpart of ["", "assets:cdb"]) {
            expect(() => observationTransaction({account: "assets:cdb", counterpart, date: "2026-12-26", amountBRL: dec(100n, 2), basis: "gross"})).toThrow(
                /offset account/
            );
        }
        expect(
            observationTransaction({account: "assets:cdb", counterpart: "Income:Other investment", date: "2026-12-26", amountBRL: dec(100n, 2), basis: "gross"})
                .postings[1]?.account
        ).toBe("Income:Other investment");
    });
});

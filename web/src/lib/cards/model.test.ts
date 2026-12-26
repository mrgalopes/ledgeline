import {describe, expect, it} from "vitest";
import {dec, toNumber} from "#lib/domain/money.js";
import type {Posting, Transaction} from "#lib/domain/types.js";
import {dueMonth, statementPeriod, statementLines, taggedConfigs, total, validConfig} from "./model";
const card = "Liabilities:Alex:Cartão de Crédito Aurora";
const config = {account: card, closingDay: 20, dueDay: 28};
const style = {side: "L" as const, spaced: true, precision: 2, decimalPoint: ".", digitGroups: null};
const posting = (account: string, cents: number, extra: Partial<Posting> = {}): Posting => ({
    account,
    amounts: [{commodity: "BRL", qty: dec(cents, 2), style}],
    status: "unmarked",
    comment: "",
    tags: [],
    ...extra,
});
const transaction = (postings: Posting[], extra: Partial<Transaction> = {}): Transaction => ({
    index: 1,
    date: "2026-12-20",
    status: "unmarked",
    description: "Hospedagem | 01/04",
    code: "",
    comment: "",
    tags: [],
    postings,
    ...extra,
});
const classes = new Map();
describe("card statement periods", () => {
    it("includes the closing day and moves the following day to the next invoice", () => {
        expect(statementPeriod("2026-12", config)).toEqual({month: "2026-12", start: "2026-11-21", close: "2026-12-20", due: "2026-12-28"});
        expect(dueMonth("2026-12-20", config)).toBe("2026-12");
        expect(dueMonth("2026-12-21", config)).toBe("2027-01");
    });
    it("handles due dates in the following month and leap-year short months", () => {
        const nextMonth = {...config, closingDay: 25, dueDay: 5};
        expect(statementPeriod("2027-01", nextMonth)).toEqual({month: "2027-01", start: "2026-11-26", close: "2026-12-25", due: "2027-01-05"});
        expect(dueMonth("2026-12-27", nextMonth)).toBe("2027-02");
        expect(statementPeriod("2028-03", {...config, closingDay: 31, dueDay: 5}).close).toBe("2028-02-29");
        expect(statementPeriod("2027-03", {...config, closingDay: 31, dueDay: 5}).start).toBe("2027-02-01");
    });
    it("keeps February dates in a cycle when close and due clamp to the same day", () => {
        const short = {...config, closingDay: 30, dueDay: 31};
        expect(dueMonth("2027-02-28", short)).toBe("2027-02");
        expect(statementPeriod("2027-03", short).start).toBe("2027-03-01");
    });
    it("uses the previous close when the closing and due days coincide", () => {
        expect(statementPeriod("2027-02", {...config, closingDay: 31, dueDay: 31}).close).toBe("2027-01-31");
        expect(validConfig({...config, dueDay: 32})).toBe(false);
        expect(validConfig({...config, closingDay: 2.5})).toBe(false);
    });
});
describe("card statement amounts", () => {
    it("preserves the full bank charge and separates the receivable share without generating installments", () => {
        const tx = transaction([posting("Expenses:Alex:Viagem", 18000), posting("Assets:Alex:Recebíveis:Lia", 12000), posting(card, -30000)]);
        const rows = statementLines([tx], card, classes);
        expect(rows).toHaveLength(1);
        expect(toNumber(total(rows))).toBe(300);
        expect(toNumber(total(rows, "expense"))).toBe(180);
        expect(toNumber(total(rows, "receivable"))).toBe(120);
        expect(rows[0].installment).toBe("01/04");
        expect(rows[0].kind).toBe("purchase");
    });
    it("includes charges made entirely for another person and honors posting dates", () => {
        const rows = statementLines([transaction([posting("Assets:Alex:Recebíveis:Lia", 24000), posting(card, -24000, {date: "2027-01-18"})])], card, classes);
        expect(rows[0].date).toBe("2027-01-18");
        expect(toNumber(total(rows, "receivable"))).toBe(240);
        expect(toNumber(total(rows, "expense"))).toBe(0);
        expect(toNumber(total(rows))).toBe(240);
    });
    it("keeps refunds, generic asset-bank payments and opening balances distinct", () => {
        const rows = statementLines(
            [
                transaction([posting(card, 2500), posting("Expenses:Alex:Roupas", -2500)]),
                transaction([posting(card, 10000), posting("Assets:Alex:Banco", -10000)], {index: 2}),
                transaction([posting(card, -50000), posting("Equity:Saldos Iniciais", 50000)], {index: 3}),
            ],
            card,
            classes
        );
        expect(rows.map((l) => l.kind)).toEqual(["refund", "payment", "opening"]);
        expect(toNumber(total(rows.filter((l) => l.kind !== "payment" && l.kind !== "opening")))).toBe(-25);
    });
    it("does not duplicate the expense allocation of several liability postings", () => {
        const rows = statementLines(
            [transaction([posting("Expenses:Alex:Viagem", 10000), posting(card, -6000), posting("Liabilities:Outro Cartão", -4000)])],
            card,
            classes
        );
        expect(rows[0].attributionKnown).toBe(false);
        expect(toNumber(total(rows))).toBe(60);
    });
    it("marks mixed bank and card tender as unknown rather than attributing the whole expense", () => {
        const rows = statementLines(
            [transaction([posting("Expenses:Alex:Viagem", 100000), posting("Assets:Bank", -60000), posting(card, -40000)])],
            card,
            classes
        );
        expect(rows[0].attributionKnown).toBe(false);
        expect(toNumber(total(rows))).toBe(400);
    });
    it("ignores virtual card postings and sums decimal amounts exactly", () => {
        const rows = statementLines(
            [
                transaction([posting("Expenses:Alex:Teste", 10), posting(card, -10)]),
                transaction([posting("Expenses:Alex:Teste", 20), posting(card, -20)], {index: 2}),
                transaction([posting(card, -9999, {type: "virtual"})], {index: 3}),
            ],
            card,
            classes
        );
        expect(rows).toHaveLength(2);
        expect(total(rows)).toEqual(dec(30, 2));
    });
    it("reads a single tagged configuration marker and rejects ambiguous or invalid settings", () => {
        const marker = transaction([posting(card, 0), posting("Equity:Opening", 0)], {
            tags: [
                ["card-close", "20"],
                ["card-due", "28"],
            ],
        });
        expect(taggedConfigs([marker], [card])).toEqual([config]);
        expect(
            taggedConfigs(
                [
                    {
                        ...marker,
                        tags: [
                            ["card-close", "50"],
                            ["card-due", "28"],
                        ],
                    },
                ],
                [card]
            )
        ).toEqual([]);
    });
});

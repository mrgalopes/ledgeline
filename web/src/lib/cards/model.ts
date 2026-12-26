import type {Transaction} from "#lib/domain/types.js";
import {isAccountType, type AccountClasses} from "#lib/domain/accountClass.js";
import {add, cmp, dec, isZero, neg, type Dec} from "#lib/domain/money.js";

export interface CreditCardConfig {
    account: string;
    closingDay: number;
    dueDay: number;
}
export interface StatementLine {
    id: string;
    transaction: number;
    date: string;
    description: string;
    commodity: string;
    amount: Dec;
    expense: Dec;
    receivable: Dec;
    installment: string;
    attributionKnown: boolean;
    kind: "purchase" | "refund" | "payment" | "opening" | "adjustment";
}
export interface StatementPeriod {
    month: string;
    start: string;
    close: string;
    due: string;
}
const ZERO = dec(0, 0);
export const validDay = (day: unknown): day is number => typeof day === "number" && Number.isInteger(day) && day >= 1 && day <= 31;
export function validConfig(value: unknown): value is CreditCardConfig {
    if (typeof value !== "object" || value === null) return false;
    const c = value as Partial<CreditCardConfig>;
    return typeof c.account === "string" && validDay(c.closingDay) && validDay(c.dueDay);
}
export function shiftMonth(month: string, offset: number): string {
    const [year, m] = month.split("-").map(Number);
    const date = new Date(Date.UTC(year, m - 1 + offset, 1));
    return date.toISOString().slice(0, 7);
}
function dayIn(month: string, day: number): string {
    const [year, m] = month.split("-").map(Number);
    const last = new Date(Date.UTC(year, m, 0)).getUTCDate();
    return `${month}-${String(Math.min(day, last)).padStart(2, "0")}`;
}
export function statementPeriod(month: string, config: CreditCardConfig): StatementPeriod {
    const due = dayIn(month, config.dueDay);
    const closeMonth = config.closingDay < config.dueDay ? month : shiftMonth(month, -1);
    const close = dayIn(closeMonth, config.closingDay);
    const previousClose = dayIn(shiftMonth(closeMonth, -1), config.closingDay);
    const start = new Date(Date.parse(previousClose + "T00:00:00Z") + 86400000).toISOString().slice(0, 10);
    return {month, start, close, due};
}
export function dueMonth(date: string, config: CreditCardConfig): string {
    for (let offset = 0; offset <= 2; offset++) {
        const month = shiftMonth(date.slice(0, 7), offset);
        const period = statementPeriod(month, config);
        if (date >= period.start && date <= period.close) return month;
    }
    throw new Error("Data fora do ciclo do cartão");
}
export function taggedConfigs(transactions: readonly Transaction[], accounts: readonly string[]): CreditCardConfig[] {
    const configs = new Map<string, CreditCardConfig>();
    for (const txn of transactions) {
        const tags = new Map(txn.tags);
        const closingDay = Number(tags.get("card-close"));
        const dueDay = Number(tags.get("card-due"));
        if (!validDay(closingDay) || !validDay(dueDay)) continue;
        const cards = accounts.filter((account) => txn.postings.some((p) => p.account === account));
        if (cards.length === 1 && !configs.has(cards[0])) configs.set(cards[0], {account: cards[0], closingDay, dueDay});
    }
    return [...configs.values()];
}
export function statementLines(transactions: readonly Transaction[], account: string, classes: AccountClasses): StatementLine[] {
    return transactions
        .flatMap((txn) =>
            txn.postings.flatMap((posting, pIndex) => {
                if (posting.account !== account || (posting.type !== undefined && posting.type !== "regular")) return [];
                const others = txn.postings.filter((p) => p !== posting && (p.type === undefined || p.type === "regular"));
                const cardPostings = txn.postings.filter((p) => p.account === account && (p.type === undefined || p.type === "regular"));
                return posting.amounts
                    .filter((a) => !isZero(a.qty))
                    .map((a, aIndex): StatementLine => {
                        const amount = neg(a.qty);
                        const sum = (test: (name: string) => boolean) =>
                            others
                                .filter((p) => test(p.account))
                                .flatMap((p) => p.amounts)
                                .filter((v) => v.commodity === a.commodity)
                                .reduce((total, v) => add(total, v.qty), ZERO);
                        const opening = others.some((p) => isAccountType(p.account, classes, "equity"));
                        const expense = sum((name) => isAccountType(name, classes, "expense"));
                        const receivable = sum((name) => /(?:^|:)(?:recebíveis|recebiveis|receivables?|debtors?)(?::|$)/iu.test(name));
                        const cash = others.some((p) => isAccountType(p.account, classes, "asset"));
                        const payment = cmp(amount, ZERO) < 0 && cash && isZero(expense) && isZero(receivable);
                        const kind = opening
                            ? "opening"
                            : payment
                              ? "payment"
                              : cmp(amount, ZERO) < 0
                                ? "refund"
                                : !isZero(expense) || !isZero(receivable)
                                  ? "purchase"
                                  : "adjustment";
                        const tags = new Map([...txn.tags, ...posting.tags]);
                        const installment = tags.get("installment") ?? txn.description.match(/\b\d{1,2}\/\d{1,2}\b/)?.[0] ?? "";
                        const attributable =
                            cardPostings.length === 1 &&
                            !others.some((p) => isAccountType(p.account, classes, "liability")) &&
                            (payment || opening || cmp(add(expense, receivable), amount) === 0);
                        return {
                            id: `${txn.index}:${pIndex}:${aIndex}`,
                            transaction: txn.index,
                            date: posting.date ?? txn.date,
                            description: txn.description,
                            commodity: a.commodity,
                            amount,
                            attributionKnown: attributable,
                            expense: attributable ? expense : ZERO,
                            receivable: attributable ? receivable : ZERO,
                            installment,
                            kind,
                        };
                    });
            })
        )
        .sort((a, b) => a.date.localeCompare(b.date) || a.transaction - b.transaction);
}
export function total(lines: readonly StatementLine[], field: "amount" | "expense" | "receivable" = "amount"): Dec {
    return lines.reduce((sum, line) => add(sum, line[field]), ZERO);
}

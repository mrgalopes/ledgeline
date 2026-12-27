import type {AddTransactionBody} from "#lib/api/native.js";
import {encodeDec} from "#lib/api/editMapping.js";
import {isAccountType, type AccountClasses} from "#lib/domain/accountClass.js";
import {dec, type Dec} from "#lib/domain/money.js";
import {isIsoDate} from "#lib/url/params.js";

export type BalanceBasis = "gross" | "net" | "unspecified";

export interface FixedIncomeObservation {
    account: string;
    counterpart: string;
    date: string;
    amountBRL: Dec;
    basis: BalanceBasis;
}

export const BASIS_LABELS: Record<BalanceBasis, string> = {gross: "Gross", net: "Net", unspecified: "As displayed"};

export function parseBRL(text: string): Dec | null {
    const raw = text.trim().replace(/^R\$\s*/u, "");
    if (!/^(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d{1,2})?$/u.test(raw)) return null;
    const [whole = "", fraction = ""] = raw.replaceAll(".", "").split(",");
    return dec(BigInt(whole) * 100n + BigInt(fraction.padEnd(2, "0")), 2);
}

export function balanceAccounts(names: readonly string[], classes: AccountClasses): string[] {
    return names.filter((name) => isAccountType(name, classes, "asset") && !names.some((child) => child.startsWith(`${name}:`)));
}

export function observationError(account: string, date: string, amount: string, accounts: readonly string[], today: string): string | null {
    if (!accounts.includes(account)) return "Choose an asset account without subaccounts.";
    const [year = 0, month = 0, day = 0] = date.split("-").map(Number);
    const leap = year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
    const days = [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
    if (!isIsoDate(date) || year < 1 || day < 1 || day > (days[month - 1] ?? 0) || date > today) return "Enter a valid balance date no later than today.";
    if (parseBRL(amount) === null) return "Enter the BRL balance as shown by the bank, for example 21.234,56.";
    return null;
}

export function observationTransaction(observation: FixedIncomeObservation): AddTransactionBody {
    if (!observation.counterpart.trim() || observation.counterpart === observation.account) throw new Error("Choose a different offset account.");
    return {
        date: observation.date,
        description: "Investment balance update",
        comment: `balance-source: bank-web, balance-basis: ${observation.basis}`,
        position: "dateOrdered",
        postings: [
            {
                account: observation.account,
                balanceAssertion: {amount: {commodity: "BRL", quantity: encodeDec(observation.amountBRL)}, inclusive: false, total: false},
            },
            {account: observation.counterpart},
        ],
    };
}

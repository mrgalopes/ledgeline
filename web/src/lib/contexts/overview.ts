import {maAdd, maIsZero, maNeg, type MixedAmount} from "#lib/domain/money.js";
import type {AccountReport, AccountSectionKind} from "#lib/reports/types.js";
import type {Preferences} from "./model";

export interface OverviewAccount {
    account: string;
    section: AccountSectionKind;
    amount: MixedAmount;
}

export interface OverviewGroup {
    /** null keeps unassigned accounts distinct from a context with any name. */
    name: string | null;
    accounts: OverviewAccount[];
    assets: MixedAmount;
    liabilities: MixedAmount;
    netWorth: MixedAmount;
    result: MixedAmount;
}

function emptyGroup(name: string | null): OverviewGroup {
    return {name, accounts: [], assets: new Map(), liabilities: new Map(), netWorth: new Map(), result: new Map()};
}

export function overviewGroups(report: AccountReport, prefs: Preferences): OverviewGroup[] {
    const groups = new Map<string | null, OverviewGroup>(prefs.names.map((name) => [name, emptyGroup(name)]));
    for (const section of report.sections) {
        const amounts = new Map(section.rows.map((row) => [row.account, section.reading === "balance" ? (row.values.at(-1) ?? new Map()) : row.summary]));
        const children = new Map<string, string[]>();
        for (const row of section.rows) {
            let parent = row.account;
            while (parent.includes(":")) {
                parent = parent.slice(0, parent.lastIndexOf(":"));
                if (!amounts.has(parent)) continue;
                children.set(parent, [...(children.get(parent) ?? []), row.account]);
                break;
            }
        }
        for (const row of section.rows) {
            // The report is inclusive. Remove immediate children before assigning
            // each account, including when an exception splits a subtree.
            const own = (children.get(row.account) ?? []).reduce((amount, child) => maAdd(amount, maNeg(amounts.get(child)!)), amounts.get(row.account)!);
            if (children.has(row.account) && maIsZero(own)) continue;
            const owner = Object.hasOwn(prefs.exceptions, row.account) ? prefs.exceptions[row.account] : row.account.split(":")[1];
            const name = owner !== undefined && prefs.names.includes(owner) ? owner : null;
            const group = groups.get(name) ?? emptyGroup(name);
            group.accounts.push({account: row.account, section: section.section, amount: own});
            if (section.section === "assets") group.assets = maAdd(group.assets, own);
            if (section.section === "liabilities") group.liabilities = maAdd(group.liabilities, maNeg(own));
            if (section.section === "revenue" || section.section === "expenses") group.result = maAdd(group.result, maNeg(own));
            group.netWorth = maAdd(group.assets, maNeg(group.liabilities));
            groups.set(name, group);
        }
    }
    return [...groups.values()].filter((group) => prefs.selected.length === 0 || (group.name !== null && prefs.selected.includes(group.name)));
}

export function overviewTotal(groups: OverviewGroup[]): OverviewGroup {
    return groups.reduce(
        (total, group) => ({
            name: null,
            accounts: [...total.accounts, ...group.accounts],
            assets: maAdd(total.assets, group.assets),
            liabilities: maAdd(total.liabilities, group.liabilities),
            netWorth: maAdd(total.netWorth, group.netWorth),
            result: maAdd(total.result, group.result),
        }),
        emptyGroup(null)
    );
}

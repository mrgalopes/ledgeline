import {includesAccount, restore, type Preferences} from "./model";

import type {UiPrefs} from "#lib/settings/uiPrefs.js";

type Stored = Pick<UiPrefs, "financialContexts" | "selectedContexts" | "contextExceptions">;
let persist: ((patch: Stored) => void) | undefined;
let prefs = $state.raw<Preferences>(restore(null, []));
let id = $state("");
let revision = $state("");
let error = $state("");
let external = $state(false);
let changes = $state(0);
const key = () => "ledgeline.context.v1." + id;

function apply(next: Preferences) {
    prefs = next;
    external = false;
    revision = next.selected.length ? Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, "0")).join("") : "";
    changes++;
}

export const contexts = {
    get prefs() {
        return prefs;
    },
    get enabled() {
        return !!id;
    },
    get changes() {
        return changes;
    },
    get error() {
        return error;
    },
    get external() {
        return external;
    },
    set external(value: boolean) {
        external = value;
    },
    open(journal: string, accounts: string[], stored?: Stored, save?: (patch: Stored) => void) {
        if (journal === id && persist === save) return;
        persist = save;
        id = journal;
        error = "";
        try {
            if (stored) {
                // An empty placeholder distinguishes removing the last context from first use.
                const names = stored.financialContexts;
                const pairs = stored.contextExceptions;
                const exceptions = Object.fromEntries(Array.from({length: Math.floor(pairs.length / 2)}, (_, i) => [pairs[i * 2], pairs[i * 2 + 1]]));
                apply(restore(names.length ? JSON.stringify({names, selected: stored.selectedContexts, exceptions}) : null, accounts));
            } else {
                apply(restore(id ? localStorage.getItem(key()) : null, accounts));
            }
        } catch {
            apply(restore(null, accounts));
            error = "Preferências indisponíveis. Exibindo todos os contextos.";
        }
    },
    save(next: Preferences) {
        apply(next);
        try {
            if (persist) {
                persist({
                    financialContexts: next.names.length ? next.names : [""],
                    selectedContexts: next.selected,
                    contextExceptions: Object.entries(next.exceptions).flat(),
                });
            } else {
                localStorage.setItem(key(), JSON.stringify(next));
            }
            error = "";
        } catch {
            error = "Seleção aplicada apenas nesta sessão.";
        }
    },
    matches(account: string) {
        return includesAccount(prefs, account);
    },
    generation(generation: string | null) {
        return generation && revision ? generation + "-" + revision : generation;
    },
    headers(route: string): Record<string, string> {
        if (!revision || !/^\/api\/(reports|review\/(queue|similar)|journal\/|balances\/cash|holdings|insights|saas|subscriptions|budget)/.test(route))
            return {};
        const value = JSON.stringify({journal: id, revision, selected: prefs.selected, exceptions: prefs.exceptions});
        // HTTP header values must be ASCII, including accented account names.
        return {"x-ledgeline-context": value.replace(/[^\x20-\x7e]/g, (c) => "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0"))};
    },
};

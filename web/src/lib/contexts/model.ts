export interface Preferences {
    names: string[];
    selected: string[];
    exceptions: Record<string, string>;
}

export function discover(accounts: readonly string[]): string[] {
    const classes = new Map<string, Set<string>>();
    for (const account of accounts) {
        const [root, name, leaf] = account.split(":");
        if (!root || !name || !leaf) continue;
        const roots = classes.get(name) ?? new Set<string>();
        roots.add(root);
        classes.set(name, roots);
    }
    // Repeated second levels make useful defaults. Other names are opt-in.
    return [...classes].filter(([, roots]) => roots.size > 1).map(([name]) => name);
}

export function includesAccount(prefs: Preferences, account: string): boolean {
    const owner = Object.hasOwn(prefs.exceptions, account) ? prefs.exceptions[account] : account.split(":")[1];
    return !prefs.selected.length || (owner !== undefined && prefs.selected.includes(owner));
}

export function configure(prefs: Preferences, names: string[]): Preferences {
    const unique = [...new Set(names.map((name) => name.trim()).filter((name) => name && !name.includes(":")))];
    return {
        names: unique,
        selected: prefs.selected.filter((name) => unique.includes(name)),
        exceptions: Object.fromEntries(Object.entries(prefs.exceptions).filter(([, name]) => unique.includes(name))),
    };
}

export function rename(prefs: Preferences, before: string, after: string, accounts: readonly string[] = []): Preferences {
    after = after.trim();
    if (!after || after.includes(":") || prefs.names.includes(after) || !prefs.names.includes(before)) return prefs;
    const exceptions = Object.fromEntries(Object.entries(prefs.exceptions).map(([account, name]) => [account, name === before ? after : name]));
    for (const account of accounts) {
        const owner = Object.hasOwn(prefs.exceptions, account) ? prefs.exceptions[account] : account.split(":")[1];
        if (owner === before) exceptions[account] = after;
    }
    return {
        names: prefs.names.map((name) => (name === before ? after : name)),
        selected: prefs.selected.map((name) => (name === before ? after : name)),
        exceptions,
    };
}

export function restore(saved: string | null, accounts: string[]): Preferences {
    if (saved === null) return {names: discover(accounts), selected: [], exceptions: {}};
    const data: unknown = JSON.parse(saved);
    const strings = (list: unknown): list is string[] => Array.isArray(list) && list.every((item) => typeof item === "string");
    if (
        data &&
        typeof data === "object" &&
        "names" in data &&
        strings(data.names) &&
        "selected" in data &&
        strings(data.selected) &&
        "exceptions" in data &&
        data.exceptions &&
        typeof data.exceptions === "object"
    ) {
        const exceptions = Object.fromEntries(Object.entries(data.exceptions).filter(([, name]) => typeof name === "string"));
        return configure({names: data.names, selected: data.selected, exceptions}, data.names);
    }
    throw new Error("Invalid context preferences");
}

<script lang="ts">
    import {untrack} from "svelte";
    import {dismissible} from "#ui/keys/dismissible.js";
    import AccountInput from "#ui/components/AccountInput.svelte";
    import {LedgelineApi} from "#lib/api/native.js";
    import {decodeBalanceSeries, decodeRunningInfo} from "#lib/api/journalViewDecode.js";
    import {sub, isZero, type Dec} from "#lib/domain/money.js";
    import {formatDec, type AmountStyle} from "#ui/money/format.js";
    import {balanceAccounts, BASIS_LABELS, observationError, observationTransaction, parseBRL, type BalanceBasis} from "../fixedIncomeBalance";
    import {editing} from "#lib/stores/editing.svelte.js";
    import {journal} from "#lib/stores/journal.svelte.js";
    import {settings} from "#lib/stores/settings.svelte.js";
    import {localToday} from "#lib/stores/filters.svelte.js";

    type Balance = {kind: "loading"; key: string} | {kind: "ready"; key: string; current: Dec} | {kind: "error"; key: string; message: string};
    let open = $state(false);
    let counterpart = $state("");
    let account = $state("");
    let date = $state(localToday());
    let amount = $state("");
    let basis = $state<BalanceBasis>("unspecified");
    let saving = $state(false);
    let message = $state("");
    let saveError = $state("");
    let loaded = $state.raw<Balance | null>(null);
    const accounts = $derived(balanceAccounts(journal.openAccountNames, journal.accountClasses));
    const scope = $derived(JSON.stringify([settings.serverUrl, journal.contextId]));
    const loadKey = $derived(JSON.stringify([scope, account, date, journal.generation]));
    const validDate = $derived(observationError(account, date, "0", accounts, localToday()) === null);
    const current = $derived(loaded?.key === loadKey && loaded.kind === "ready" ? loaded.current : null);
    const value = $derived(parseBRL(amount));
    const difference = $derived(current !== null && value !== null ? sub(value, current) : null);
    const error = $derived(
        observationError(account, date, amount, accounts, localToday()) ??
            (counterpart.trim() === "" || counterpart.trim() === account ? "Choose a different offset account." : null)
    );
    const style: AmountStyle = {precision: 2, decimalPoint: ",", digitGroups: [".", [3]], side: "R", spaced: true};
    const money = (value: Dec): string => `R$ ${formatDec(value, style)}`;
    const storageKey = (scope: string, account: string): string => `ledgeline.investment-offset.v1:${JSON.stringify([scope, account])}`;

    $effect(() => {
        const selectedScope = scope;
        const selected = account;
        untrack(() => {
            try {
                counterpart = localStorage.getItem(storageKey(selectedScope, selected)) ?? "";
            } catch {
                counterpart = "";
            }
            message = "";
            saveError = "";
        });
    });

    $effect(() => {
        const requested = loadKey;
        const url = settings.serverUrl;
        const selected = account;
        const asof = date;
        const generation = journal.generation;
        if (!open || !validDate || url === null) return;
        let active = true;
        untrack(() => {
            loaded = {kind: "loading", key: requested};
            void (async () => {
                try {
                    const api = new LedgelineApi(url);
                    const info = decodeRunningInfo(await api.journalRunning(selected));
                    if (info.commodities.some((item) => item.commodity !== "BRL"))
                        throw new Error("This account contains units or another currency. Choose an investment account recorded only in BRL.");
                    const series = decodeBalanceSeries(
                        await api.journalRunningSeries({account: selected, commodity: "BRL", from: asof, to: asof, today: localToday()})
                    );
                    if (info.generation !== series.generation || series.generation !== generation)
                        throw new Error("The journal changed. Select the account again to reload its balance.");
                    const balance = series.points.at(-1)?.balance;
                    if (balance === undefined) throw new Error("No balance was returned for this date.");
                    if (active) loaded = {kind: "ready", key: requested, current: balance};
                } catch (cause) {
                    if (active) loaded = {kind: "error", key: requested, message: cause instanceof Error ? cause.message : String(cause)};
                }
            })();
        });
        return () => {
            active = false;
        };
    });

    async function save(): Promise<void> {
        if (saving || current === null || value === null || error !== null || difference === null || isZero(difference)) return;
        const rememberedScope = scope;
        const selected = account;
        const offset = counterpart.trim();
        saving = true;
        saveError = "";
        const result = await editing.add(observationTransaction({account: selected, counterpart: offset, date, amountBRL: value, basis}));
        if (result.ok) {
            try {
                localStorage.setItem(storageKey(rememberedScope, selected), offset);
            } catch {
                /* Saving the transaction does not require browser storage. */
            }
            message = "Balance saved.";
        } else saveError = result.failure.message;
        saving = false;
    }
</script>

<div>
    <button
        class="btn btn-sm"
        onclick={() => {
            open = true;
        }}
    >
        Update investment balance
    </button>
</div>
{#if open}
    <div
        class="modal-open modal"
        role="dialog"
        aria-modal="true"
        aria-label="Update investment balance"
        use:dismissible={{
            trap: true,
            onDismiss: () => {
                if (!saving) open = false;
            },
        }}
    >
        <div class="modal-box max-w-2xl" data-testid="fixed-income-balance">
            <h3 class="text-base font-semibold">Update investment balance</h3>
            <div class="mt-3 flex flex-col gap-3">
                <p class="max-w-3xl text-sm text-muted">Enter the BRL balance shown by your bank.</p>
                <label class="flex min-w-0 flex-col gap-1 text-xs">
                    <span>Investment account</span><AccountInput
                        bind:value={account}
                        accountNames={accounts}
                        label="Investment account"
                        placeholder="Choose an investment account"
                        disabled={saving}
                    />
                </label>
                <div class="grid grid-cols-1 gap-3 sm:grid-cols-3">
                    <label class="flex flex-col gap-1 text-xs">
                        <span>Balance date</span>
                        <input class="input w-full input-sm" type="date" bind:value={date} max={localToday()} disabled={saving} />
                    </label>
                    <label class="flex flex-col gap-1 text-xs">
                        <span>Bank balance</span>
                        <input class="input w-full input-sm" inputmode="decimal" bind:value={amount} placeholder="21.234,56" disabled={saving} />
                    </label>
                    <label class="flex flex-col gap-1 text-xs">
                        <span>Balance basis</span>
                        <select class="select w-full select-sm" bind:value={basis} disabled={saving}>
                            {#each Object.entries(BASIS_LABELS) as [value, label] (value)}<option {value}>{label}</option>{/each}
                        </select>
                    </label>
                </div>
                <label class="flex flex-col gap-1 text-xs">
                    <span>Offset account</span><AccountInput
                        bind:value={counterpart}
                        label="Offset account"
                        accountNames={journal.openAccountNames.filter((name) => name !== account)}
                        disabled={saving}
                        placeholder="Choose an income or adjustment account"
                    />
                </label>
                <p class="text-xs text-muted">
                    Use the same balance basis each time. Record deposits and withdrawals first. Select the income or adjustment account that should receive the
                    difference.
                </p>
                {#if accounts.length === 0}<p class="text-sm text-warning">Create an asset account for this investment first.</p>{/if}
                {#if loaded?.key === loadKey && loaded.kind === "loading"}<p role="status" class="text-sm text-muted">Loading balance…</p>{/if}
                {#if current !== null}
                    <div class="rounded-box border border-base-content/15 p-3 text-sm" data-testid="fixed-income-preview">
                        <dl class="grid grid-cols-2 gap-2">
                            <dt>Recorded balance</dt>
                            <dd class="text-right font-mono">{money(current)}</dd>
                            {#if difference !== null}<dt>Bank balance</dt>
                                <dd class="text-right font-mono">{money(value!)}</dd>
                                <dt>Difference</dt>
                                <dd class="text-right font-mono">{money(difference)}</dd>{/if}
                        </dl>
                        {#if difference !== null && isZero(difference)}<p class="mt-3 text-success" role="status">
                                The balance is up to date. No transaction will be created.
                            </p>{/if}
                    </div>
                {/if}
                {#if loaded?.key === loadKey && loaded.kind === "error"}<p class="text-sm text-error-text" role="alert">{loaded.message}</p>{/if}
                {#if saveError}<p class="text-sm text-error-text" role="alert">{saveError}</p>{/if}
                {#if message}<p class="text-sm text-success" role="status">{message}</p>{/if}
                <div class="modal-action">
                    <button
                        class="btn btn-sm"
                        disabled={saving}
                        onclick={() => {
                            open = false;
                        }}
                    >
                        Close
                    </button>
                    <button
                        class="btn btn-primary btn-sm"
                        disabled={saving || current === null || error !== null || difference === null || isZero(difference) || !editing.canEdit}
                        onclick={() => void save()}
                    >
                        {saving ? "Saving…" : "Save balance"}
                    </button>
                </div>
            </div>
        </div>
    </div>
{/if}

<script lang="ts">
    import {maNeg, type MixedAmount} from "#lib/domain/money.js";
    import {formatTotals} from "#lib/journal/rowModel.js";
    import {localToday} from "#lib/stores/filters.svelte.js";
    import {journal} from "#lib/stores/journal.svelte.js";
    import {settings} from "#lib/stores/settings.svelte.js";
    import {contexts} from "./store.svelte";
    import {overview} from "./overview.svelte";
    import {overviewGroups, overviewTotal, type OverviewGroup} from "./overview";
    import type {AccountSectionKind} from "#lib/reports/types.js";

    const titles: Record<AccountSectionKind, string> = {
        assets: "Ativos",
        liabilities: "Dívidas",
        equity: "Patrimônio inicial e aportes",
        revenue: "Receitas",
        expenses: "Despesas",
        other: "Outras contas",
    };
    const to = $derived(localToday());
    const from = $derived(`${to.slice(0, 4)}-01-01`);
    const key = $derived(JSON.stringify([settings.serverUrl, journal.generation, from, to]));
    const answerKey = $derived(
        overview.query === null ? null : JSON.stringify([overview.query.serverUrl, overview.query.generation, overview.query.from, overview.query.to])
    );
    const report = $derived(key === answerKey ? overview.value : null);
    const groups = $derived(report === null ? [] : overviewGroups(report, contexts.prefs));
    const total = $derived(overviewTotal(groups));
    const selection = $derived(contexts.prefs.selected);
    const scopeLabel = $derived(selection.length === 0 ? "Todos os contextos" : selection.join(" + "));

    function accountLabel(account: string, context: string | null): string {
        const parts = account.split(":");
        const label = parts.slice(context !== null && parts[1] === context ? 2 : 1).join(":");
        return label || account;
    }

    function refresh(): void {
        const serverUrl = settings.serverUrl;
        const generation = journal.generation;
        if (serverUrl !== null && generation !== null) void overview.load(serverUrl, {serverUrl, generation, from, to});
    }

    $effect(() => {
        // Read once for the whole book; group assignment and selection are local.
        refresh();
    });
</script>

{#snippet amount(value: MixedAmount)}
    {#each formatTotals(value, journal.reportStyles) as line (line.text)}
        <span class="block {line.negative ? 'text-error-text' : ''}">{line.text}</span>
    {:else}<span>0</span>{/each}
{/snippet}

{#snippet metrics(group: OverviewGroup, compact = false)}
    <dl class="grid grid-cols-2 gap-3 {compact ? '' : 'lg:grid-cols-4'}">
        {#each [{label: "Ativos", value: group.assets}, {label: "Dívidas", value: group.liabilities}, {label: "Patrimônio líquido", value: group.netWorth}, {label: "Resultado do ano", value: group.result}] as metric (metric.label)}
            <div class="min-w-0">
                <dt class="text-xs text-muted">{metric.label}</dt>
                <dd class="mt-1 font-mono font-semibold [overflow-wrap:anywhere] tabular-nums {compact ? 'text-sm' : 'text-xl'}" data-metric={metric.label}>
                    {@render amount(metric.value)}
                </dd>
            </div>
        {/each}
    </dl>
{/snippet}

<section class="mb-8 flex flex-col gap-4" aria-labelledby="overview-title" data-testid="account-overview">
    <div class="flex flex-wrap items-start justify-between gap-3">
        <div>
            <h1 id="overview-title" class="text-2xl font-semibold tracking-tight">Visão geral</h1>
            <p class="mt-1 text-sm text-muted">{selection.length === 0 ? "Todas as contas, separadas por contexto." : `Contas de ${scopeLabel}.`}</p>
        </div>
        <a class="btn btn-outline btn-sm" href="#journal">Ver lançamentos ↓</a>
    </div>
    <p class="text-xs text-muted">Saldos em {to}. Movimentações de {from} a {to}. Moedas e unidades são mantidas separadas, sem conversão.</p>
    {#if report !== null}
        <div class="rounded-box border border-base-300 bg-base-200 p-4" data-testid="overview-total">
            <h2 class="mb-3 text-sm font-semibold">{selection.length === 0 ? "Total de todos os contextos" : `Total de ${scopeLabel}`}</h2>
            {@render metrics(total)}
            <p class="mt-3 text-xs text-muted">Patrimônio líquido = ativos − dívidas. Resultado do ano = receitas − despesas.</p>
        </div>
        {#if overview.status === "error"}
            <p role="alert" class="text-sm text-error-text">
                Não foi possível atualizar os saldos. Os valores anteriores estão sendo exibidos. <button class="link" onclick={refresh}>
                    Tentar novamente
                </button>
            </p>
        {:else if overview.refreshing}<p role="status" class="text-xs text-muted">Atualizando saldos…</p>{/if}
        <div class="grid items-start gap-4 {groups.length === 1 ? '' : 'md:grid-cols-2 xl:grid-cols-4'}">
            {#each groups as group (group.name)}
                <article
                    class="min-w-0 overflow-hidden rounded-box border border-base-300 bg-base-100"
                    data-testid="overview-group"
                    data-context={group.name ?? ""}
                >
                    <div class="border-b border-base-300 bg-base-200/50 p-4">
                        <div class="flex items-center justify-between gap-2 {groups.length > 1 ? 'mb-4' : ''}">
                            <h2 class="font-semibold">{group.name ?? "Sem contexto"}</h2>
                            <span class="text-xs text-muted">{group.accounts.length} contas</span>
                        </div>
                        {#if groups.length > 1}{@render metrics(group, true)}{/if}
                    </div>
                    <div class="p-4 {groups.length === 1 ? 'grid gap-6 md:grid-cols-2 xl:grid-cols-3' : 'space-y-4'}">
                        {#each Object.entries(titles) as [kind, title] (kind)}
                            {@const rows = group.accounts.filter((row) => row.section === kind)}
                            {#if rows.length > 0}
                                <section>
                                    <h3 class="mb-1 text-xs font-semibold text-muted">{title}</h3>
                                    <ul class="divide-y divide-base-300/50">
                                        {#each rows as row (row.account)}
                                            <li class="flex items-start justify-between gap-3 py-2 text-xs" data-account={row.account}>
                                                <span class="min-w-0 [overflow-wrap:anywhere] break-words" title={row.account}>
                                                    {accountLabel(row.account, group.name)}
                                                </span>
                                                <span class="shrink-0 text-right font-mono tabular-nums">
                                                    {@render amount(
                                                        kind === "liabilities" || kind === "revenue" || kind === "equity" ? maNeg(row.amount) : row.amount
                                                    )}
                                                </span>
                                            </li>
                                        {/each}
                                    </ul>
                                </section>
                            {/if}
                        {/each}
                        {#if group.accounts.length === 0}<p class="text-sm text-muted">Nenhuma conta neste contexto.</p>{/if}
                    </div>
                </article>
            {/each}
        </div>
        {#if groups.length === 0}<p class="py-4 text-sm text-muted">Nenhuma conta neste journal.</p>{/if}
        <p class="text-xs text-muted">Cada linha mostra apenas o valor da própria conta. Valores de subcontas não são somados novamente na conta pai.</p>
    {:else if overview.status === "error"}
        <div role="alert" class="rounded-box border border-error p-4 text-sm">
            Não foi possível carregar a visão geral. {overview.error?.message}
            <button class="btn ml-2 btn-sm" onclick={refresh}>Tentar novamente</button>
        </div>
    {:else}<p role="status" class="py-6 text-sm text-muted">Carregando todas as contas…</p>{/if}
</section>

<script lang="ts">
    import {untrack} from "svelte";
    import {journal} from "#lib/stores/journal.svelte.js";
    import {settings} from "#lib/stores/settings.svelte.js";
    import {localToday} from "#lib/stores/filters.svelte.js";
    import {loadJournalWhenReady} from "#lib/stores/serverWatch.svelte.js";
    import {isAccountType} from "#lib/domain/accountClass.js";
    import {formatDec, isZero} from "#lib/domain/money.js";
    import type {Transaction} from "#lib/domain/types.js";
    import {dueMonth, shiftMonth, statementLines, statementPeriod, taggedConfigs, total, validConfig, type CreditCardConfig} from "#lib/cards/model.js";
    import {loadCardTransactions} from "#lib/cards/load.js";

    loadJournalWhenReady();
    let transactions = $state.raw<Transaction[]>([]);
    let saved = $state.raw<CreditCardConfig[]>([]);
    let customAccounts = $state<string[]>([]);
    let storageMessage = $state("");
    let status = $state<"loading" | "ready" | "error">("loading");
    let error = $state("");
    let selected = $state("");
    let month = $state("");
    let commodity = $state("");
    let configOpen = $state(false);
    let closingDay = $state(20);
    let dueDay = $state(28);
    let retry = $state(0);
    const today = localToday();
    const liabilities = $derived(
        journal.accountNames.filter((a) => isAccountType(a, journal.accountClasses, "liability") && !journal.accountNames.some((b) => b.startsWith(a + ":")))
    );
    const accounts = $derived(
        liabilities.filter((a) => /cart[aã]o|credit.?card/iu.test(a) || saved.some((c) => c.account === a) || customAccounts.includes(a))
    );
    const defaults = $derived(taggedConfigs(transactions, accounts));
    const configs = $derived(new Map([...defaults, ...saved].map((c) => [c.account, c])));
    const account = $derived(accounts.includes(selected) ? selected : (accounts[0] ?? ""));
    const config = $derived(configs.get(account));
    const lines = $derived(statementLines(transactions, account, journal.accountClasses));
    const currencies = $derived([...new Set(lines.map((line) => line.commodity))].sort());
    const currency = $derived(currencies.includes(commodity) ? commodity : currencies.includes("BRL") ? "BRL" : (currencies[0] ?? "BRL"));
    const selectedMonth = $derived(month || (config ? dueMonth(today, config) : today.slice(0, 7)));
    const period = $derived(config ? statementPeriod(selectedMonth, config) : null);
    const visible = $derived(period ? lines.filter((l) => l.date >= period.start && l.date <= period.close && l.commodity === currency) : []);
    const charges = $derived(visible.filter((l) => l.kind !== "payment" && l.kind !== "opening"));
    const unknownAttribution = $derived(charges.some((line) => !line.attributionKnown));
    const payments = $derived(visible.filter((l) => l.kind === "payment"));
    const future = $derived(
        config
            ? [...new Set(lines.filter((l) => l.commodity === currency && l.kind !== "payment" && l.kind !== "opening").map((l) => dueMonth(l.date, config)))]
                  .filter((m) => statementPeriod(m, config).due > today)
                  .sort()
            : []
    );
    const storageKey = $derived("ledgeline.cards.v1." + journal.contextId);
    const labels = {purchase: "Compra", refund: "Estorno / crédito", payment: "Pagamento", opening: "Saldo inicial", adjustment: "Ajuste"};
    const name = (value: string) =>
        value
            .split(":")
            .at(-1)
            ?.replace(/^Cartão de Crédito /u, "") ?? value;
    const date = (value: string) => value.split("-").reverse().join("/");
    const monthName = (value: string) =>
        new Intl.DateTimeFormat("pt-BR", {month: "long", year: "numeric", timeZone: "UTC"}).format(new Date(value + "-01T12:00:00Z"));
    const money = (value: ReturnType<typeof total>) =>
        `${currency === "BRL" ? "R$" : currency} ${formatDec(value, {side: "L", spaced: true, precision: 2, decimalPoint: ",", digitGroups: [".", [3]]})}`;

    $effect(() => {
        const key = storageKey;
        if (!journal.contextId) return;
        try {
            const raw: unknown = JSON.parse(localStorage.getItem(key) ?? "[]");
            saved = Array.isArray(raw) ? raw.filter(validConfig) : [];
            storageMessage = "";
        } catch {
            saved = [];
            storageMessage = "Não foi possível ler as configurações deste navegador.";
        }
    });
    $effect(() => {
        const server = settings.serverUrl;
        const generation = journal.viewGeneration;
        const names = accounts;
        void retry;
        if (!server || !generation) return;
        const controller = new AbortController();
        untrack(() => {
            status = "loading";
            error = "";
            transactions = [];
        });
        if (names.length === 0) {
            status = "ready";
            return;
        }
        void loadCardTransactions(server, names, today, controller.signal)
            .then((data) => {
                if (controller.signal.aborted) return;
                transactions = data;
                status = "ready";
            })
            .catch((cause: unknown) => {
                if (controller.signal.aborted) return;
                error = cause instanceof Error ? cause.message : String(cause);
                status = "error";
            });
        return () => controller.abort();
    });
    function editConfig() {
        closingDay = config?.closingDay ?? 20;
        dueDay = config?.dueDay ?? 28;
        configOpen = true;
    }
    function saveConfig(event: SubmitEvent) {
        event.preventDefault();
        const next = {account, closingDay, dueDay};
        if (!account || !validConfig(next)) return;
        saved = [...saved.filter((c) => c.account !== account), next];
        try {
            localStorage.setItem(storageKey, JSON.stringify(saved));
            storageMessage = "";
        } catch {
            storageMessage = "Configuração aplicada apenas nesta sessão. O navegador recusou o salvamento.";
        }
        configOpen = false;
        month = "";
    }
    function choose(value: string) {
        selected = value;
        month = "";
        configOpen = false;
    }
</script>

<svelte:head><title>Cartões · Ledgeline</title></svelte:head>
<div class="cards-page mx-auto max-w-7xl space-y-6" data-testid="cards-page">
    <div class="flex flex-wrap items-end justify-between gap-3">
        <div>
            <p class="mb-1 text-xs font-semibold tracking-widest text-muted uppercase">Finanças do dia a dia</p>
            <h1 class="text-3xl font-semibold tracking-tight">Cartões de crédito</h1>
            <p class="mt-2 text-sm text-muted">Sua fatura completa, inclusive compras compartilhadas e parcelas já lançadas.</p>
        </div>
        <span class="badge badge-outline">Lançamentos do journal</span>
    </div>
    {#if storageMessage}<p role="status" class="alert text-sm alert-warning">{storageMessage}</p>{/if}
    <div class="grid grid-cols-1 gap-5 lg:grid-cols-[15rem_minmax(0,1fr)]">
        <aside class="min-w-0 space-y-3">
            <h2 class="text-xs font-semibold tracking-wider text-muted uppercase">Meus cartões</h2>
            <div class="flex gap-2 overflow-x-auto pb-1 lg:flex-col lg:overflow-visible" aria-label="Selecionar cartão">
                {#each accounts as item, i (item)}
                    <button
                        type="button"
                        class="card-choice min-w-56 shrink-0 rounded-xl border p-4 text-left lg:min-w-0 {item === account
                            ? 'border-primary bg-primary/5'
                            : 'border-base-300 bg-base-200/40'}"
                        aria-pressed={item === account}
                        onclick={() => choose(item)}
                    >
                        <span class="flex items-center justify-between gap-2">
                            <strong class="text-base">{name(item)}</strong><span class="card-symbol" class:purple={i % 2 === 1}>▰</span>
                        </span>
                        <span class="mt-1 block text-xs text-muted">{item.split(":").slice(1, -1).join(" · ")}</span>
                        <span class="mt-4 block text-xs">
                            {#if configs.has(item)}Fecha dia {configs.get(item)!.closingDay} · vence dia {configs.get(item)!.dueDay}{:else}<span
                                    class="text-warning"
                                >
                                    Configurar ciclo da fatura
                                </span>{/if}
                        </span>
                    </button>
                {/each}
            </div>
            <details class="rounded-lg border border-base-300 p-3 text-xs">
                <summary class="cursor-pointer font-medium">Adicionar outra conta</summary><label class="mt-3 block">
                    Conta de passivo<select
                        class="select mt-2 w-full select-sm"
                        value=""
                        onchange={(e) => {
                            const a = e.currentTarget.value;
                            if (a) {
                                customAccounts = [...customAccounts, a];
                                choose(a);
                                closingDay = 20;
                                dueDay = 28;
                                configOpen = true;
                            }
                        }}
                    >
                        <option value="">Selecionar…</option>{#each liabilities.filter((a) => !accounts.includes(a)) as a}<option value={a}>{a}</option>{/each}
                    </select>
                </label>
            </details>
            <p class="px-1 text-xs leading-relaxed text-muted">
                O valor do cartão vem da conta de passivo. A parte de outras pessoas continua incluída no total cobrado pelo banco.
            </p>
        </aside>
        <section class="min-w-0 space-y-5" aria-label="Fatura do cartão">
            {#if status === "loading"}<div class="rounded-xl border border-base-300 p-8" role="status">
                    <span class="loading loading-sm loading-spinner"></span> Lendo os lançamentos dos cartões…
                </div>
            {:else if status === "error"}<div class="alert alert-error" role="alert">
                    <span>{error}</span><button class="btn btn-sm" onclick={() => retry++}>Tentar novamente</button>
                </div>
            {:else if !account}<div class="rounded-xl border border-base-300 p-8">
                    <h2 class="font-semibold">Nenhum cartão neste contexto</h2>
                    <p class="mt-2 text-sm text-muted">Selecione outro contexto ou adicione uma conta de passivo ao menu de cartões.</p>
                </div>
            {:else}
                <div class="flex flex-wrap items-center justify-between gap-3">
                    <div>
                        <h2 class="text-xl font-semibold">Fatura {name(account)}</h2>
                        <p class="mt-1 text-xs break-all text-muted">{account}</p>
                    </div>
                    <button class="btn btn-outline btn-sm" onclick={editConfig}>Configurar fechamento</button>
                </div>
                {#if configOpen || !config}
                    <form onsubmit={saveConfig} class="rounded-xl border border-base-300 bg-base-200/40 p-5">
                        <h3 class="font-semibold">Ciclo de {name(account)}</h3>
                        <p class="mt-1 text-xs text-muted">
                            Os dias são salvos neste navegador, por journal. Compras no dia do fechamento entram nesta fatura. Dias inexistentes usam o último
                            dia do mês.
                        </p>
                        <div class="mt-4 flex flex-wrap items-end gap-3">
                            <label class="text-sm">
                                Dia do fechamento<input
                                    class="input mt-1 block w-36 input-sm"
                                    type="number"
                                    min="1"
                                    max="31"
                                    required
                                    bind:value={closingDay}
                                />
                            </label><label class="text-sm">
                                Dia do vencimento<input class="input mt-1 block w-36 input-sm" type="number" min="1" max="31" required bind:value={dueDay} />
                            </label><button class="btn btn-primary btn-sm" type="submit">Salvar ciclo</button>{#if config}<button
                                    class="btn btn-ghost btn-sm"
                                    type="button"
                                    onclick={() => (configOpen = false)}
                                >
                                    Cancelar
                                </button>{/if}
                        </div>
                    </form>
                {/if}
                {#if period && config}
                    <div class="statement rounded-2xl border border-base-300 p-5 sm:p-6">
                        <div class="flex flex-wrap items-center justify-between gap-3">
                            <div class="flex items-center gap-2">
                                <button
                                    class="btn btn-square btn-ghost btn-sm"
                                    aria-label="Fatura anterior"
                                    onclick={() => (month = shiftMonth(selectedMonth, -1))}
                                >
                                    ‹
                                </button><label class="flex flex-col gap-1 font-medium capitalize sm:flex-row sm:items-center">
                                    {monthName(selectedMonth)}<input
                                        aria-label="Mês de vencimento"
                                        class="input w-40 input-sm sm:ml-3"
                                        type="month"
                                        value={selectedMonth}
                                        onchange={(e) => {
                                            if (e.currentTarget.value) month = e.currentTarget.value;
                                        }}
                                    />
                                </label><button
                                    class="btn btn-square btn-ghost btn-sm"
                                    aria-label="Próxima fatura"
                                    onclick={() => (month = shiftMonth(selectedMonth, 1))}
                                >
                                    ›
                                </button>
                            </div>
                            <span class="badge {period.close < today ? 'badge-neutral' : 'badge-outline badge-primary'}">
                                {period.close < today ? "Ciclo encerrado" : "Fatura em aberto"}
                            </span>
                        </div>
                        <p class="mt-3 text-xs text-muted">Lançamentos de {date(period.start)} a {date(period.close)} · fechamento em {date(period.close)}</p>
                        <div class="mt-5 flex flex-wrap items-end justify-between gap-3">
                            <div>
                                <p class="text-sm text-muted">Total de compras e créditos</p>
                                <p class="mt-1 text-4xl font-semibold tracking-tight tabular-nums" data-testid="statement-total">{money(total(charges))}</p>
                            </div>
                            <div class="text-right">
                                <p class="text-xs text-muted">Vencimento</p>
                                <p class="mt-1 text-lg font-semibold">{date(period.due)}</p>
                                {#if currencies.length > 1}<select
                                        aria-label="Moeda"
                                        class="select mt-2 select-xs"
                                        value={currency}
                                        onchange={(e) => (commodity = e.currentTarget.value)}
                                    >
                                        {#each currencies as c}<option value={c}>{c}</option>{/each}
                                    </select>{/if}
                            </div>
                        </div>
                        <div class="mt-6 grid gap-3 border-t border-base-300 pt-4 sm:grid-cols-3">
                            <div>
                                <p class="text-xs text-muted">Despesas próprias líquidas</p>
                                <p class="mt-1 text-lg font-medium tabular-nums">{unknownAttribution ? "A conferir" : money(total(charges, "expense"))}</p>
                            </div>
                            <div>
                                <p class="text-xs text-muted">Parte lançada em recebíveis</p>
                                <p class="mt-1 text-lg font-medium tabular-nums">{unknownAttribution ? "A conferir" : money(total(charges, "receivable"))}</p>
                            </div>
                            <div>
                                <p class="text-xs text-muted">Pagamentos neste ciclo</p>
                                <p class="mt-1 text-lg font-medium tabular-nums">{money(total(payments))}</p>
                            </div>
                        </div>
                        <p class="mt-3 text-xs text-muted">
                            O total corresponde aos lançamentos deste ciclo. Pagamentos e saldos iniciais do ciclo aparecem na lista, fora do total. Não calcula
                            saldo devedor nem confirma quitação.
                        </p>
                    </div>
                    <div class="overflow-hidden rounded-xl border border-base-300">
                        <div class="flex items-center justify-between border-b border-base-300 px-5 py-4">
                            <h3 class="font-semibold">Lançamentos da fatura</h3>
                            <span class="text-xs text-muted">{visible.length} lançamentos</span>
                        </div>
                        <div class="overflow-x-auto">
                            <table class="table w-full text-sm">
                                <thead><tr><th>Data</th><th>Descrição</th><th>Parcela</th><th class="text-right">Valor no cartão</th></tr></thead><tbody>
                                    {#each visible as line (line.id)}<tr>
                                            <td class="whitespace-nowrap text-muted">{date(line.date)}</td><td>
                                                <p class="min-w-48 font-medium">{line.description}</p>
                                                <p class="mt-1 text-xs text-muted">
                                                    {labels[
                                                        line.kind
                                                    ]}{#if !line.attributionKnown}{" · Divisão entre contas a conferir"}{/if}{#if !isZero(line.receivable)}{" · Recebíveis "}{money(
                                                            line.receivable
                                                        )}{/if}{#if line.date > today}{" · Lançamento futuro"}{/if}
                                                </p>
                                            </td><td>
                                                {#if line.installment}<span class="badge badge-outline badge-sm">{line.installment}</span>{:else}<span
                                                        class="text-muted"
                                                    >
                                                        —
                                                    </span>{/if}
                                            </td><td class="text-right font-medium whitespace-nowrap tabular-nums" class:text-success={line.amount.m < 0n}>
                                                {money(line.amount)}
                                            </td>
                                        </tr>{:else}<tr>
                                            <td colspan="4" class="py-10 text-center text-muted">Nenhum lançamento registrado neste ciclo.</td>
                                        </tr>{/each}
                                </tbody>
                            </table>
                        </div>
                    </div>
                    <div class="rounded-xl border border-base-300 p-5">
                        <h3 class="font-semibold">Próximas faturas já comprometidas</h3>
                        <p class="mt-1 text-xs text-muted">
                            Totais completos dos ciclos com vencimento futuro, somente com lançamentos já registrados. Parcelas não são criadas nem repetidas
                            automaticamente.
                        </p>
                        <div class="mt-4 grid gap-2 sm:grid-cols-3">
                            {#each future as futureMonth}{@const items = lines.filter(
                                    (l) => l.commodity === currency && l.kind !== "payment" && l.kind !== "opening" && dueMonth(l.date, config) === futureMonth
                                )}<button class="rounded-lg border border-base-300 p-3 text-left hover:bg-base-200" onclick={() => (month = futureMonth)}>
                                    <span class="block text-xs text-muted capitalize">{monthName(futureMonth)}</span><strong class="mt-1 block tabular-nums">
                                        {money(total(items))}
                                    </strong><span class="mt-1 block text-xs text-muted">
                                        {items.filter((l) => l.installment).length}
                                        {items.filter((l) => l.installment).length === 1 ? "parcela lançada" : "parcelas lançadas"}
                                    </span>
                                </button>{:else}<p class="text-sm text-muted sm:col-span-3">
                                    Não há faturas futuras com lançamentos registrados para este cartão.
                                </p>{/each}
                        </div>
                    </div>
                {/if}
            {/if}
        </section>
    </div>
</div>

<style>
    .statement {
        background: linear-gradient(115deg, color-mix(in oklab, var(--color-primary) 6%, var(--color-base-100)), var(--color-base-100) 65%);
    }
    .card-symbol {
        display: inline-flex;
        width: 2.1rem;
        height: 1.5rem;
        align-items: center;
        justify-content: center;
        border-radius: 0.3rem;
        background: #276957;
        color: #dff2ea;
    }
    .card-symbol.purple {
        background: #665084;
        color: #f2e8ff;
    }
    .card-choice {
        transition:
            background 0.15s,
            border-color 0.15s;
    }
    .card-choice:hover {
        background: var(--color-base-200);
    }
</style>

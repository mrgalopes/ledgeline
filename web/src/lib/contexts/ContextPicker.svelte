<script lang="ts">
    import {configure, discover, rename} from "./model";
    import {contexts} from "./store.svelte";

    let {accounts}: {accounts: string[]} = $props();
    const prefs = $derived(contexts.prefs);
    let name = $state("");
    let account = $state("");
    let owner = $state("");
    let renaming = $state("");
    let replacement = $state("");

    function toggle(value: string) {
        const selected = prefs.selected.includes(value) ? prefs.selected.filter((item) => item !== value) : [...prefs.selected, value];
        contexts.save({...prefs, selected});
    }

    function assign(key: string, value: string) {
        const exceptions = {...prefs.exceptions};
        if (value) exceptions[key] = value;
        else delete exceptions[key];
        contexts.save({...prefs, exceptions});
        account = "";
    }
</script>

{#if contexts.enabled}
    <details class="dropdown dropdown-end">
        <summary class="btn max-w-40 btn-ghost btn-sm" title="Contexto financeiro">
            <span class="truncate">{prefs.selected.join(" + ") || "Todos"}</span> ▾
        </summary>
        <div
            class="dropdown-content z-50 flex max-h-[75vh] w-80 max-w-[90vw] flex-col gap-2 overflow-auto rounded-box border border-base-300 bg-base-100 p-3 text-sm shadow-lg"
        >
            <strong>Contexto financeiro</strong>
            {#if contexts.error}<p class="text-warning" role="alert">{contexts.error}</p>{/if}
            <button class="btn btn-sm" aria-pressed={!prefs.selected.length} onclick={() => contexts.save({...prefs, selected: []})}>Todos</button>
            {#each prefs.names as item (item)}
                <label class="flex items-center gap-2">
                    <input type="checkbox" class="checkbox checkbox-sm" checked={prefs.selected.includes(item)} onchange={() => toggle(item)} />
                    {item}
                </label>
            {:else}
                <p>Adicione o segundo nível das contas abaixo.</p>
            {/each}
            {#if prefs.selected.length}
                <label class="flex items-center gap-2 border-t border-base-300 pt-2">
                    <input type="checkbox" class="checkbox checkbox-sm" bind:checked={contexts.external} />
                    Sugerir também contas externas
                </label>
            {/if}
            <details>
                <summary class="cursor-pointer py-2 font-semibold">Configurar contextos</summary>
                <div class="flex flex-col gap-2">
                    <div class="flex gap-1">
                        <input class="input min-w-0 input-sm" aria-label="Novo contexto" placeholder="Segundo nível" bind:value={name} />
                        <button
                            class="btn btn-sm"
                            disabled={!name.trim() || name.includes(":") || prefs.names.includes(name.trim())}
                            onclick={() => {
                                contexts.save(configure(prefs, [...prefs.names, name]));
                                name = "";
                            }}
                        >
                            Adicionar
                        </button>
                    </div>
                    <button class="btn btn-ghost btn-sm" onclick={() => contexts.save(configure(prefs, [...prefs.names, ...discover(accounts)]))}>
                        Descobrir nas contas
                    </button>
                    {#each prefs.names as item (item)}
                        <div class="flex items-center justify-between">
                            {item}
                            <button
                                class="btn btn-ghost btn-xs"
                                onclick={() => {
                                    renaming = item;
                                    replacement = item;
                                }}
                            >
                                Renomear
                            </button>
                            <button
                                class="btn btn-ghost btn-xs"
                                onclick={() =>
                                    contexts.save(
                                        configure(
                                            prefs,
                                            prefs.names.filter((n) => n !== item)
                                        )
                                    )}
                            >
                                Remover
                            </button>
                        </div>
                    {/each}
                    {#if renaming}
                        <input class="input input-sm" aria-label="Renomear contexto" bind:value={replacement} />
                        <button
                            class="btn btn-sm"
                            disabled={!replacement.trim() || replacement.includes(":") || prefs.names.includes(replacement.trim())}
                            onclick={() => {
                                contexts.save(rename(prefs, renaming, replacement, accounts));
                                renaming = "";
                            }}
                        >
                            Salvar nome
                        </button>
                        <p class="text-xs">Mantém as contas atuais por exceções. Novas contas com o nome antigo precisarão ser atribuídas aqui.</p>
                    {/if}
                    <strong>Exceções por conta exata</strong>
                    <input class="input input-sm" list="context-accounts" aria-label="Conta legada" placeholder="Conta legada" bind:value={account} />
                    <datalist id="context-accounts">
                        {#each accounts as a (a)}<option value={a}></option>{/each}
                    </datalist>
                    <select class="select select-sm" aria-label="Contexto da conta" bind:value={owner}>
                        <option value="">Escolha o contexto</option>
                        {#each prefs.names as item (item)}<option value={item}>{item}</option>{/each}
                    </select>
                    <button class="btn btn-sm" disabled={!accounts.includes(account) || !prefs.names.includes(owner)} onclick={() => assign(account, owner)}>
                        Atribuir conta
                    </button>
                    {#each Object.entries(prefs.exceptions) as [a, n] (a)}
                        <button class="btn h-auto btn-ghost break-all btn-xs" onclick={() => assign(a, "")}>{a} → {n} ×</button>
                    {/each}
                </div>
            </details>
        </div>
    </details>
{/if}

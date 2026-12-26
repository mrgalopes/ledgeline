import {LedgelineApi} from "#lib/api/native.js";
import {decodeRowsPage} from "#lib/api/journalViewDecode.js";
import type {Transaction} from "#lib/domain/types.js";

export async function loadCardTransactions(serverUrl: string, accounts: readonly string[], today: string, signal: AbortSignal): Promise<Transaction[]> {
    const api = new LedgelineApi(serverUrl, {signal});
    const transactions: Transaction[] = [];
    let generation: string | undefined;
    let offset = 0;
    for (;;) {
        const page = decodeRowsPage(
            await api.journalRows(
                {from: null, to: null, accounts: new Set(accounts), query: ""},
                {offset, limit: 200, order: "asc", today, collapse: false},
                null,
                {mode: "show", expand: []}
            )
        );
        if (generation !== undefined && generation !== page.generation) throw new Error("O journal mudou durante a leitura. Atualize as faturas.");
        generation = page.generation;
        transactions.push(...page.rows.map((row) => row.txn));
        offset += page.rows.length;
        if (offset >= page.total) return transactions;
        if (!page.rows.length) throw new Error("Leitura incompleta dos lançamentos do cartão.");
    }
}

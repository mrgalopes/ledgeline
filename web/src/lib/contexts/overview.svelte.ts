import {LedgelineApi} from "#lib/api/native.js";
import {decodeAccountReport} from "#lib/api/nativeDecode.js";
import type {AccountReport} from "#lib/reports/types.js";
import {createResource} from "#lib/stores/resource.svelte.js";

export interface OverviewQuery {
    serverUrl: string;
    generation: string;
    from: string;
    to: string;
}

export const overview = createResource<OverviewQuery, AccountReport>(async (serverUrl, query) =>
    decodeAccountReport(await new LedgelineApi(serverUrl, {context: "all"}).accounts({from: query.from, to: query.to, depth: 1000, empty: true}))
);

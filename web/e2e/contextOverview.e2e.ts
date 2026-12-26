import {expect, test, type Page} from "@playwright/test";

const names = ["Gabriel", "Compartilhado", "PJ", "Terceiros"];

test.beforeEach(async ({page, request}) => {
    const response = await request.get("http://127.0.0.1:5198/api/journal", {headers: {Authorization: "Bearer synthetic-overview-browser-test"}});
    expect(response.ok()).toBe(true);
    const {contextId} = await response.json();
    await page.clock.install({time: new Date(Date.UTC(2026, 11, 26, 12))});
    await page.addInitScript(
        ({id, contexts}) => {
            localStorage.setItem("ledgeline.settings.v1", JSON.stringify({serverUrl: "http://127.0.0.1:5198", serverToken: "synthetic-overview-browser-test"}));
            localStorage.setItem("ledgeline.context.v1." + id, JSON.stringify({names: contexts, selected: [], exceptions: {}}));
        },
        {id: contextId, contexts: names}
    );
});

async function selectContexts(page: Page, selected: string[]): Promise<void> {
    const summary = page.getByTitle("Contexto financeiro", {exact: true});
    await summary.click();
    await summary.locator("..").getByRole("button", {name: "Todos", exact: true}).click();
    for (const name of selected) await page.getByLabel(name, {exact: true}).check();
    await summary.click();
}

test("no selection shows all four contexts and selecting one scopes accounts and totals", async ({page}) => {
    await page.goto("/");
    const overview = page.getByTestId("account-overview");
    const total = overview.getByTestId("overview-total");
    const metric = (name: string) => total.locator(`[data-metric="${name}"]`);
    await expect(overview.getByTestId("overview-group")).toHaveCount(4);
    expect(await overview.getByTestId("overview-group").evaluateAll((groups) => groups.map((group) => group.getAttribute("data-context")))).toEqual(names);
    await expect(metric("Ativos")).toHaveText("492.880,00 BRL1.500,00 USD");
    await expect(metric("Dívidas")).toHaveText("21.100,00 BRL");
    await expect(metric("Patrimônio líquido")).toHaveText("471.780,00 BRL1.500,00 USD");
    await expect(metric("Resultado do ano")).toHaveText("293.280,00 BRL");
    await expect(overview.locator('[data-account="Assets:Gabriel:Carteira"]')).toContainText("0");
    const allAccounts = await overview.locator("[data-account]").evaluateAll((rows) => rows.map((row) => row.getAttribute("data-account")));
    expect(new Set(allAccounts).size).toBe(allAccounts.length);
    await page.screenshot({path: "../docs/contexts/screenshots/realistic-all-desktop.png"});
    await page.screenshot({path: "../docs/contexts/screenshots/realistic-all-full.png", fullPage: true});

    const expected = [
        {name: "Gabriel", assets: "204.200,00 BRL1.500,00 USD", debt: "1.800,00 BRL", net: "202.400,00 BRL1.500,00 USD", result: "142.200,00 BRL"},
        {name: "Compartilhado", assets: "29.480,00 BRL", debt: "1.200,00 BRL", net: "28.280,00 BRL", result: "-20.520,00 BRL"},
        {name: "PJ", assets: "244.600,00 BRL", debt: "3.500,00 BRL", net: "241.100,00 BRL", result: "171.600,00 BRL"},
        {name: "Terceiros", assets: "14.600,00 BRL", debt: "14.600,00 BRL", net: "0", result: "0"},
    ];
    for (const scope of expected) {
        await selectContexts(page, [scope.name]);
        await expect(overview.getByTestId("overview-group")).toHaveCount(1);
        await expect(overview.getByRole("heading", {name: `Total de ${scope.name}`, exact: true})).toBeVisible();
        await expect(metric("Ativos")).toHaveText(scope.assets);
        await expect(metric("Dívidas")).toHaveText(scope.debt);
        await expect(metric("Patrimônio líquido")).toHaveText(scope.net);
        await expect(metric("Resultado do ano")).toHaveText(scope.result);
        const accounts = await overview.locator("[data-account]").evaluateAll((rows) => rows.map((row) => row.getAttribute("data-account")));
        expect(accounts.length).toBeGreaterThan(0);
        expect(accounts.every((account) => account?.split(":")[1] === scope.name)).toBe(true);
        await page.screenshot({path: `../docs/contexts/screenshots/realistic-${scope.name}-desktop.png`});
    }

    await selectContexts(page, ["Gabriel", "Compartilhado"]);
    await expect(overview.getByTestId("overview-group")).toHaveCount(2);
    await expect(metric("Patrimônio líquido")).toHaveText("230.680,00 BRL1.500,00 USD");
    await expect(metric("Resultado do ano")).toHaveText("121.680,00 BRL");

    await selectContexts(page, []);
    await expect(overview.getByTestId("overview-group")).toHaveCount(4);
    await expect(metric("Patrimônio líquido")).toHaveText("471.780,00 BRL1.500,00 USD");
    expect(await overview.locator("[data-account]").evaluateAll((rows) => rows.map((row) => row.getAttribute("data-account")))).toEqual(allAccounts);
    await page.setViewportSize({width: 390, height: 844});
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    await page.screenshot({path: "../docs/contexts/screenshots/realistic-all-mobile.png"});
    await selectContexts(page, ["Gabriel"]);
    await expect(overview.getByTestId("overview-group")).toHaveCount(1);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    await page.screenshot({path: "../docs/contexts/screenshots/realistic-Gabriel-mobile.png"});
});

test("a failed overview shows an error instead of plausible zero totals", async ({page}) => {
    await page.route("**/api/reports/accounts?**", (route) => route.fulfill({status: 500, body: "Synthetic overview failure"}));
    await page.goto("/");
    const overview = page.getByTestId("account-overview");
    await expect(overview.getByRole("alert")).toContainText("Não foi possível carregar");
    await expect(overview.getByTestId("overview-total")).toHaveCount(0);
    await page.unroute("**/api/reports/accounts?**");
    await overview.getByRole("button", {name: "Tentar novamente"}).click();
    await expect(overview.getByTestId("overview-total")).toBeVisible();
});

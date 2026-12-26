# Fictional Brazilian household

This fixture contains invented people, institutions, securities, transactions,
amounts, and prices. It has no private financial input or connection to bank
accounts. The reference date is December 26, 2026.

The journal covers personal finances for Alex, a shared household, Nimbo
Software, and a relative's money held in custody. Its English account roots
contain nested Portuguese categories. BRL is the main currency, with USD, EUR,
fictional shares and property funds, and a small BTC holding.

Current personal accounts use Aurora, Horizonte, Cedro, and Mesa Benefícios.
Violeta serves the shared household, Horizonte Empresas serves the company,
and Aurora holds the relative's reserve. Closed bank and benefit accounts retain
their history and have zero balances. Custody assets have an equal liability,
so they contribute no net worth.

The company transfers distributions directly to the personal bank account.
That transfer produces no additional consolidated revenue or expense.
All security prices are simulated. Automatic downloads are unnecessary.

## Browser screenshots

Captured with the T3 Code browser against an isolated temporary copy of this
fixture on December 26, 2026.

- [Cash balances and recent card purchases](screenshots/balances.png)
- [Spending and recent transactions](screenshots/journal.png)

## Open the demo

From the repository root, run:

```sh
bash scripts/demo-brazil-household.sh
```

The launcher uses `target/debug/ledgeline`. Set `LEDGELINE_BIN` to use another
built executable. Pass a port as the first argument to replace the default 5067.
Open the address printed by Ledgeline, including its access token.

The launcher copies this fixture into a fresh `/tmp/ledgeline-brazil-demo.*`
folder and isolates app settings, cache, and data there. It disables reading
the user's hledger configuration and keeps view preferences in the browser.
Journal edits affect that temporary copy. The temporary folder remains after
the server stops so that you can inspect demo edits.

## Regenerate and validate

Run these commands from the repository root:

```sh
python3 scripts/gen-brazil-household.py
hledger --no-conf -f fixtures/brazil-household/demo.journal check --strict
```

Use `--conf=` instead of `--no-conf` with older hledger versions that require it.
Always specify the configuration override and the explicit synthetic file.
The generator uses Python's standard library and produces identical bytes
on each run. It checks balanced transactions, nonnegative cash throughout the
history, nonpositive liabilities, zero closed balances, and custody neutrality.

For reports and screenshots, choose a date between January 2025 and December
2026. The monthly budget covers food, groceries, and leisure. Share tickers,
descriptions, and prices are examples for software development, not market data.

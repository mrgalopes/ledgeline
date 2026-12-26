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
- [January card statement and recorded installments](screenshots/cards-january.png)
- [December card statement and shared receivables](screenshots/cards-december.png)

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

## Credit-card statements

Open **Cartões** to inspect the bank-side postings for Aurora, Horizonte, Cedro,
and Violeta. Their closing/due days are respectively 20/28, 25/5, 10/18, and
15/22. Once per card, a zero-value configuration transaction declares
`card-close: N, card-due: N` tags. The earliest valid marker is the default;
manual settings in **Configurar fechamento** override it for that journal in
this browser. No account names or institution names imply a closing day.
Other journals can use the same optional marker or configure each card in the UI.

The statement selector names the **due month**. A closing day belongs to the
current cycle; a purchase on the next day enters the next cycle. The due date
uses the closing month when its configured day is later than the closing
day, otherwise the following month. Days absent in a month use its last day;
closing and due dates can therefore coincide in a short month. Banks can assign a purchase differently; adjust its posting
date to match the bank's booking date.

The fixture includes six separately booked notebook installments through May
2027, four shared lodging installments, three bicycle installments, a fully
receivable-funded charge, a refund, payments, and purchases on both sides of
Aurora's cutoff. Future commitments include only transactions already booked;
the app never expands an installment label into new entries. Shared purchases
show the full liability amount, with the `Recebíveis` portion separately.
Receivable recognition uses account segments `Recebíveis`, `Recebiveis`,
`Receivable(s)`, or `Debtor(s)`. Ambiguous splits across several liabilities
show “A conferir” rather than asserting a personal/receivable allocation.

Totals are purchases, refunds, and adjustments in the cycle. Payments and
opening balances remain visible but are excluded from these spending totals.
This view does not roll forward prior debt or determine whether a statement
has been paid. Currency totals remain separate.

The existing diagnostics report the booked future installments as future-date
findings. Those dates are intentional in this fixture.

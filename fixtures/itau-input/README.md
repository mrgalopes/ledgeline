# Synthetic bank import examples

All accounts, identifiers, transactions and amounts here are invented. No example uses private financial data.

Upload `conta-corrente-simulada.ofx` or `fatura-simulada.xlsx` directly in Imports. The XLSX example is a real workbook with numeric Excel dates, purchases, an installment and a refund. It is not a verified proprietary bank template. The `.csv.rules` files describe normalized rows produced internally. The user does not need to convert the workbook.

Run `bash scripts/demo-itau-input.sh` after building the application. The launcher copies these synthetic files into a new `/tmp` directory and isolates application settings.

In Holdings or Imports, click **Update investment balance**. Select the investment, date, bank balance and balance basis. Select **Offset account** explicitly, for example `Income:Investments:CDB`. After a successful save, this browser remembers the offset account for that investment and journal. Other investments keep their own selection. Existing income accounts appear in the picker.

The recorded balance loads automatically when the investment or date changes. Editing the bank balance updates the difference without another request. Both account pickers use the full modal width, and Save balance stays in the footer.

Record deposits and withdrawals first. Keep the same gross or net basis. Posting the remaining difference to Income is a user choice, not proof of investment return.

## Export research

A public response by Itaú documents **Home > Cards > select card > current or previous invoice > Save invoice > Save in Excel**, while describing the result as CSV:
https://www.reclameaqui.com.br/cartoesitau/solicitacao-de-extrato-de-fatura-em-xls_itpwEvfgMgdcduDN/

Another public complaint describes a change from XLSX to CSV:
https://www.reclameaqui.com.br/itau/mudanca-na-exportacao-de-faturas-no-app_QKbBxpzzef4w_flp/

These sources do not establish a universal workbook layout across channels and dates. XLS and XLSX uploads remain supported directly. Institution detection belongs in the backend and requires explicit evidence. Generic spreadsheet headers do not identify a bank.

## Current screenshots

- [Investment balance dialog with selected income account](screenshots/investment-balance-dialog.png)
- [Direct XLSX upload](screenshots/workbook-upload.png)

Older screenshots show the superseded interface.

## Regenerate

Run `python3 scripts/gen-itau-input.py`. The generator uses invented constants and Python's standard library.

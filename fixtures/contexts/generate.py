"""Create a fresh, deterministic test book and matching bank exports."""
from datetime import date, timedelta
from pathlib import Path
from random import Random
from zipfile import ZipFile, ZipInfo
import csv
import sys

out = Path(sys.argv[1])
out.mkdir(mode=0o700, parents=True, exist_ok=False)
rng = Random(20260110)
contexts = ["Gabriel", "Conjunto", "PJ", "Terceiros:Pai"]
main = ["commodity 1.00 BRL", "alias CaixaAntigo = Assets:Reserva antiga", ""]
rows = [["date", "description", "amount"]]
for year in range(2024, 2027):
    filename = f"{year}.journal"
    main.append(f"include {filename}")
    with (out / filename).open("w") as book:
        for month in range(1, 13):
            for symbol, value in zip(["FII", "ACAO", "CDB", "USD", "EUR"], [90, 25, 100, 5, 6]):
                print(f"P {year}-{month:02}-01 {symbol} {value}.{rng.randrange(100):02} BRL", file=book)
        for i in range(1460):
            day = date(year, 1, 1) + timedelta(days=i // 4)
            c = contexts[i % 4]
            bank = f"Assets:{c}:Bancos:Conta corrente"
            card = f"Liabilities:{c}:Cartão de crédito"
            expense = f"Expenses:{c}:Alimentação:Loja {rng.randrange(34):02}"
            amount = f"{rng.randrange(1, 300)}.{rng.randrange(100):02}"
            symbol = rng.choice(["CDB", "FII", "ACAO"])
            kind = (i // 4) % 12
            title, legs = [
                ("Mercado", [(expense, amount+" BRL"), (bank, "")]),
                ("Compra", [(expense, amount+" BRL"), (card, "")]),
                ("Fatura", [(card, amount+" BRL"), (bank, "")]),
                ("Aporte", [(bank, "500 BRL"), (f"Equity:{c}:Aportes", "")]),
                ("Rendimentos", [(bank, "10 BRL"), (f"Income:{c}:Rendimentos", "")]),
                ("Investimento", [(f"Assets:{c}:Investimentos:{symbol}", f"1 {symbol} @ 25 BRL"), (bank, "")]),
                ("Transferência", [(f"Assets:{c}:Poupança", "15 BRL"), (bank, "")]),
                ("Partilha", [(f"Assets:{contexts[(i+1)%4]}:Bancos:Conta corrente", "5 BRL"), (bank, "")]),
                ("Legado", [("CaixaAntigo", "2 BRL"), (bank, "")]),
                ("Divisão", [(expense, "1 BRL"), (f"Expenses:{c}:Taxas", "0.10 BRL"), (bank, "")]),
                ("Exterior", [(f"Assets:{c}:Exterior", "1 USD @ 5 BRL"), (bank, "")]),
                ("Viagem", [(f"Assets:{c}:Exterior", "1 EUR @ 6 BRL"), (bank, "")]),
            ][kind]
            print(f"\n{day} {title} {year}-{i}", file=book)
            for account, quantity in legs:
                print(f"    {account}  {quantity}".rstrip(), file=book)
            if year == 2026 and i % 4 == 0 and kind == 0:
                rows.append([str(day), f"{title} {year}-{i}", "-"+amount])
(out / "main.journal").write_text("\n".join(main)+"\n")
rows += [rows[1], ["2026-12-31", "Nova compra", "-12.34"]]
with (out / "bank.csv").open("w", newline="") as f:
    csv.writer(f).writerows(rows)
(out / "bank.csv.rules").write_text("""skip 1
fields date, description, amount
currency BRL
account1 Assets:Gabriel:Bancos:Conta corrente
account2 Expenses:Gabriel:Alimentação
""")
with (out / "bank.ofx").open("w") as f:
    print('''OFXHEADER:100
DATA:OFXSGML
VERSION:102
SECURITY:NONE
ENCODING:USASCII
CHARSET:1252
COMPRESSION:NONE
OLDFILEUID:NONE
NEWFILEUID:NONE

<OFX><BANKMSGSRSV1><STMTTRNRS><TRNUID>1<STATUS><CODE>0<SEVERITY>INFO</STATUS><STMTRS><CURDEF>BRL<BANKACCTFROM><BANKID>001<ACCTID>123<ACCTTYPE>CHECKING</BANKACCTFROM><BANKTRANLIST><DTSTART>20260101<DTEND>20261231''', file=f)
    for day, title, amount in rows[1:]:
        print(f"<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>{day.replace('-', '')}<TRNAMT>{amount}<FITID>{day}<NAME>{title}</STMTTRN>", file=f)
    print("</BANKTRANLIST><LEDGERBAL><BALAMT>0<DTASOF>20261231</LEDGERBAL></STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>", file=f)

ns = "http://schemas.openxmlformats.org/"
sheet = ns+"spreadsheetml/2006/main"
rel = ns+"officeDocument/2006/relationships"
with ZipFile(out / "bank.xlsx", "w") as z:
    def write(name, xml):
        z.writestr(ZipInfo(name), xml)
    def link(path, kind, target):
        write(path, f'<Relationships xmlns="{ns}package/2006/relationships"><Relationship Id="rId1" Type="{rel}/{kind}" Target="{target}"/></Relationships>')
    link("_rels/.rels", "officeDocument", "xl/workbook.xml")
    link("xl/_rels/workbook.xml.rels", "worksheet", "worksheets/sheet1.xml")
    write("[Content_Types].xml", f'<Types xmlns="{ns}package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
    write("xl/workbook.xml", f'<workbook xmlns="{sheet}" xmlns:r="{rel}"><sheets><sheet name="Banco" sheetId="1" r:id="rId1"/></sheets></workbook>')
    body = "".join(f'<row r="{i}">'+''.join(f'<c r="{col}{i}" t="inlineStr"><is><t>{value}</t></is></c>' for col, value in zip("ABC", row))+'</row>' for i, row in enumerate(rows, 1))
    write("xl/worksheets/sheet1.xml", f'<worksheet xmlns="{sheet}"><sheetData>{body}</sheetData></worksheet>')

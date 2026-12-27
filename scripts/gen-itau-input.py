#!/usr/bin/env python3
"""Generate invented Itaú input examples. Never reads financial source files."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from xml.sax.saxutils import escape
from datetime import date

OUT = Path(__file__).resolve().parents[1] / "fixtures" / "itau-input"


def write(name, text):
    (OUT / name).write_text(text, encoding="utf-8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    write("demo.journal", """; SIMULATED DATA ONLY. Invented accounts, amounts and identifiers.
decimal-mark .
commodity BRL
    format BRL 1,000.00
account Assets:Banco:Itau:Corrente  ; type: C
account Assets:Investimentos:Itau:CDB  ; type: A, holdings: other
account Liabilities:Cartao:Itau  ; type: L
account Equity:Opening  ; type: E
account Equity:Ajustes de saldo  ; type: E
account Expenses:Alimentacao  ; type: X
account Expenses:Compras  ; type: X
account Expenses:Sem categoria  ; type: X
account Income:Salario  ; type: R

2026-12-01 * Abertura ficticia
    Assets:Banco:Itau:Corrente          BRL 2500.00
    Assets:Investimentos:Itau:CDB      BRL 20000.00
    Liabilities:Cartao:Itau            BRL -480.00
    Equity:Opening                  BRL -22020.00

2026-12-12 APLICACAO CDB SIMULADA
    ; id: SIM-ITAU-20261212-004
    Assets:Banco:Itau:Corrente         BRL -1000.00
    Assets:Investimentos:Itau:CDB       BRL 1000.00
""")
    transactions = [
        ("20261210", "6000.00", "CREDIT", "CREDITO SALARIO SIMULADO"),
        ("20261211", "-95.50", "DEBIT", "PIX MERCADO FICTICIO"),
        ("20261212", "-480.00", "DEBIT", "PAGAMENTO FATURA SIMULADO"),
        ("20261212", "-1000.00", "DEBIT", "APLICACAO CDB SIMULADA"),
    ]
    blocks = []
    for i, (stamp, amount, kind, memo) in enumerate(transactions, 1):
        fitid = f"SIM-ITAU-20261212-{i:03}"
        blocks.append(f"<STMTTRN>\n<TRNTYPE>{kind}\n<DTPOSTED>{stamp}120000[-3:BRT]\n<TRNAMT>{amount}\n<FITID>{fitid}\n<NAME>{memo}\n<MEMO>{memo}\n</STMTTRN>")
    write("conta-corrente-simulada.ofx", """OFXHEADER:100
DATA:OFXSGML
VERSION:102
SECURITY:NONE
ENCODING:UTF-8
CHARSET:UTF-8
COMPRESSION:NONE
OLDFILEUID:NONE
NEWFILEUID:NONE

<OFX><SIGNONMSGSRSV1><SONRS><STATUS><CODE>0<SEVERITY>INFO</STATUS><DTSERVER>20261226120000<LANGUAGE>POR<FI><ORG>ITAU SIMULADO<FID>341</FI></SONRS></SIGNONMSGSRSV1>
<BANKMSGSRSV1><STMTTRNRS><TRNUID>SIMULADO<STATUS><CODE>0<SEVERITY>INFO</STATUS><STMTRS>
<CURDEF>BRL<BANKACCTFROM><BANKID>341<BRANCHID>0000<ACCTID>SIMULADA-0000<ACCTTYPE>CHECKING</BANKACCTFROM>
<BANKTRANLIST><DTSTART>20261210000000<DTEND>20261226235959
""" + "\n".join(blocks) + """
</BANKTRANLIST><LEDGERBAL><BALAMT>6924.50<DTASOF>20261226120000</LEDGERBAL>
</STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>
""")
    write("conta-corrente-simulada.csv.rules", """; Synthetic example rules. These accounts belong to demo.journal only.
skip 1
fields date, amount, name, memo, trntype, fitid, checknum
date-format %Y-%m-%d
currency BRL
account1 Assets:Banco:Itau:Corrente
account2 Expenses:Sem categoria
description %memo
comment id:%fitid

if SALARIO
    account2 Income:Salario

if MERCADO
    account2 Expenses:Alimentacao

if PAGAMENTO FATURA
    account2 Liabilities:Cartao:Itau

if APLICACAO CDB
    account2 Assets:Investimentos:Itau:CDB
""")
    write("fatura-simulada.csv.rules", """; Synthetic example layout, not an official Itaú template.
skip 1
fields date, description, amount-out
date-format %Y-%m-%d
currency BRL
account1 Liabilities:Cartao:Itau
account2 Expenses:Compras
""")
    write("saldo-renda-fixa-simulado.json", """{
  "simulated": true,
  "account": "Assets:Investimentos:Itau:CDB",
  "date": "2026-12-26",
  "displayedAmount": "R$ 21.234,56",
  "basis": "gross",
  "counterpart": "Income:Investments:CDB",
  "previousRecordedBalance": "21000.00",
  "expectedAdjustment": "234.56"
}
""")
    rows = [("Data", "Lançamento", "Valor (R$)"),
            (date(2026, 12, 16), "MERCADO FICTICIO", "245.90"),
            (date(2026, 12, 17), "NOTEBOOK SIMULADO 02/06", "300.00"),
            (date(2026, 12, 18), "LIVRARIA FICTICIA", "120.00"),
            (date(2026, 12, 19), "ESTORNO LIVRARIA FICTICIA", "-20.00")]
    sheet = []
    for r, row in enumerate(rows, 1):
        cells = []
        for col, value in zip("ABC", row):
            ref = f"{col}{r}"
            if isinstance(value, date):
                serial = (value - date(1899, 12, 30)).days
                cells.append(f'<c r="{ref}" s="1"><v>{serial}</v></c>')
            elif r > 1 and col == "C":
                cells.append(f'<c r="{ref}"><v>{value}</v></c>')
            else:
                cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(value)}</t></is></c>')
        sheet.append(f'<row r="{r}">{"".join(cells)}</row>')
    files = {
        "[Content_Types].xml": '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>',
        "_rels/.rels": '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        "xl/workbook.xml": '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Fatura simulada" sheetId="1" r:id="rId1"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels": '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>',
        "xl/styles.xml": '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><fonts count="1"><font/></fonts><fills count="1"><fill><patternFill patternType="none"/></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="2"><xf numFmtId="0"/><xf numFmtId="14" applyNumberFormat="1"/></cellXfs></styleSheet>',
        "xl/worksheets/sheet1.xml": '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>' + "".join(sheet) + '</sheetData></worksheet>',
    }
    with ZipFile(OUT / "fatura-simulada.xlsx", "w", compression=ZIP_DEFLATED) as archive:
        for name, content in files.items():
            info = ZipInfo(name, date_time=(2026, 12, 26, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            archive.writestr(info, '<?xml version="1.0" encoding="UTF-8"?>' + content)


if __name__ == "__main__":
    main()

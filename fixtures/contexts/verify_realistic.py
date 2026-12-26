"""Compare the invented overview's expected totals with hledger, in isolation."""
import csv
from decimal import Decimal
from pathlib import Path
import subprocess
import tempfile

from isolated import environment
from realistic import generate

EXPECTED = {
    "Gabriel": ({"BRL": "202400", "USD": "1500"}, {"BRL": "142200"}),
    "Compartilhado": ({"BRL": "28280"}, {"BRL": "-20520"}),
    "PJ": ({"BRL": "241100"}, {"BRL": "171600"}),
    "Terceiros": ({}, {}),
    None: ({"BRL": "471780", "USD": "1500"}, {"BRL": "293280"}),
}


def decode(text):
    if text == "0":
        return {}
    amounts = {}
    for part in text.split(", "):
        number, symbol = part.rsplit(" ", 1)
        if "," in number:
            number = number.replace(".", "").replace(",", ".")
        amounts[symbol] = Decimal(number)
    return amounts


with tempfile.TemporaryDirectory(prefix="ledgeline-synthetic-oracle-") as directory:
    root = Path(directory)
    book = root / "synthetic.journal"
    generate(book)
    env = environment(root)
    for context, expected in EXPECTED.items():
        query = [] if context is None else ["acct:^[^:]+:" + context + "(:|$)"]
        for report, wanted in zip(["bs", "is"], expected):
            output = subprocess.check_output([
                "hledger", "--no-conf", "-f", str(book), report, "-Ocsv",
                "-b", "2026-01-01", "-e", "2027-01-01", *query,
            ], env=env, text=True)
            actual = decode(list(csv.reader(output.splitlines()))[-1][-1])
            assert actual == {symbol: Decimal(value) for symbol, value in wanted.items()}, (context, report, actual)
        print(context or "Todos", "OK")

"""Exercise a fresh local server and hledger 2 over the same synthetic journal."""
import csv
from decimal import Decimal
import http.client
import json
from pathlib import Path
import re
import secrets
import subprocess
import tempfile
import sys
from isolated import environment

HERE = Path(__file__).resolve().parent
BIN = Path(sys.argv[1] if len(sys.argv) > 1 else "target/debug/ledgeline").resolve()


def mixed(text):
    if text == "0":
        return {}
    return {symbol: Decimal(amount) for amount, symbol in (item.split() for item in text.split(", "))}


def decode(amounts):
    return {symbol: Decimal(q.get("m", q.get("mantissa"))).scaleb(-q.get("p", q.get("places"))) for symbol, q in amounts.items()}


def check(root):
    book = root / "small.journal"
    original = (HERE / book.name).read_bytes()
    book.write_bytes(original)
    env = dict(environment(root), LEDGER_FILE=str(book), LEDGELINE_TOKEN=secrets.token_hex(24),
               LEDGELINE_IGNORE_USER_HLEDGER_CONF="1", LEDGELINE_UI_PREFS_IN_BROWSER="1",
               LEDGELINE_CONFIG_DIR=str(root/"config"), LEDGELINE_DATA_DIR=str(root/"data"))
    for kind in ["CONFIG", "CACHE", "STATE", "DATA"]:
        env[f"XDG_{kind}_HOME"] = str(root/kind)

    def oracle(*args):
        result = subprocess.check_output(["hledger", "--no-conf", "-f", book, *args], env=env, text=True)
        return list(csv.reader(result.splitlines()))

    assert oracle("--version")[0][0].startswith("hledger 2.")
    server = subprocess.Popen([BIN, "--server", book, "--port", "0"], env=env,
                              stderr=subprocess.STDOUT, stdout=subprocess.PIPE, text=True)
    try:
        startup = []
        for line in server.stdout:
            startup.append(line)
            match = re.search(r"listening on http://[\w.]+:(\d+)", line)
            if match:
                break
        else:
            raise RuntimeError("Synthetic server failed to start: " + "".join(startup)[-2000:])
        headers = {"Authorization": "Bearer " + env["LEDGELINE_TOKEN"]}

        def get(route):
            conn = http.client.HTTPConnection("127.0.0.1", int(match[1]), timeout=10)
            conn.request("GET", "/api/"+route, headers=headers)
            response = conn.getresponse()
            body = response.read()
            conn.close()
            assert response.status == 200, (route, body[:300])
            return json.loads(body)

        journal = get("journal")["contextId"]
        baseline = get("reports/balancesheet?asOf=2026-02-28")
        for selected in [[], ["PJ"], ["Gabriel"], ["PJ", "Conjunto"]]:
            query = []
            if selected:
                headers["x-ledgeline-context"] = json.dumps(dict(journal=journal, revision=secrets.token_hex(16),
                                                                 selected=selected, exceptions={}))
                query = ["acct:^[^:]+:("+"|".join(selected)+")(:|$)"]
            for cmd, route in [("bs", "balancesheet?asOf=2026-02-28"), ("is", "incomestatement?from=2026-01-01&to=2026-02-28")]:
                report = get("reports/"+route+"&depth=8")
                reference = oracle(cmd, "-Ocsv", *query)
                expected = mixed(reference[-1][-1])
                assert decode(report["grandTotal"]) == expected, (selected, cmd, report["grandTotal"], expected)
                by_account = {r["account"]: decode(r["own"]) for s in report["sections"] for r in s["rows"] if r["own"]}
                assert by_account == {a: mixed(v) for a, v in reference if ":" in a and not a.endswith(":")}, by_account
            rows = get("journal/rows?collapse=false")
            register = oracle("reg", "-Ocsv", *query)[1:]
            assert sorted(r["index"] for r in rows["rows"]) == sorted({int(r[0]) for r in register})
            if selected == ["PJ"]:
                # Independent decimal expectations, not derived from hledger.
                income = decode(get("reports/incomestatement?from=2026-01-01&to=2026-02-28")["grandTotal"])
                assert income == {"BRL": Decimal("100.00"), "USD": Decimal("2")}, income
                assets = get("reports/balancesheet?asOf=2026-02-28&depth=8")
                own = {r["account"]: decode(r["own"]) for s in assets["sections"] for r in s["rows"]}
                assert own["Assets:PJ:Banco"] == {"BRL": Decimal("60.00")}
                assert own["Assets:PJ:Fundos"] == {"FII": Decimal("2")}
                assert own["Assets:PJ:Dólar"] == {"USD": Decimal("2")}
                assert rows["total"] == 5
                assert len(next(r for r in rows["rows"] if r["index"] == 3)["postings"]) == 3
                assert get("journal/rows?from=2026-02-01")["total"] == 1
                assert get("journal/rows?q=Conjunto")["total"] == 0
                changes = get("journal/rows?balance=Assets%3APJ%3ABanco&order=asc")["rows"]
                actual = sorted((r["index"],decode({"BRL":r["running"]["change"]["qty"]})["BRL"])
                                for r in changes if r["running"]["change"])
                assert actual == [(int(r[0]), mixed(r[5])["BRL"]) for r in register if r[4]=="Assets:PJ:Banco"]
                assert sum(v for _,v in actual) == Decimal("60.00")
                for day, end, value in [("2026-01-31","2026-02-01",80), ("2026-02-28","2026-03-01",94)]:
                    net = get("reports/balancesheet/grouped?asOf="+day+"&valueIn=BRL")
                    assert decode(net["netWorth"]) == mixed(oracle("bs","-V","-e",end,"-Ocsv",*query)[-1][-1]) == {"BRL":value}
            print(selected or "All", "OK", rows["total"])
        del headers["x-ledgeline-context"]
        assert get("reports/balancesheet?asOf=2026-02-28") == baseline
        headers["x-ledgeline-context"] = json.dumps(dict(journal=journal, revision=secrets.token_hex(16), selected=["PJ"], exceptions={"Assets:Antiga": "PJ"}))
        assert get("journal/rows?collapse=false")["total"] == 6
        assert decode(get("reports/balancesheet/grouped?asOf=2026-02-28&valueIn=BRL")["netWorth"]) == {"BRL": Decimal("97")}
        del headers["x-ledgeline-context"]
        assert get("journal/rows?collapse=false")["total"] == 8
        assert book.read_bytes() == original
        assert json.loads((root / "config/recent.json").read_text()) == [str(book)]
    finally:
        server.terminate()
        server.wait(timeout=10)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        check(Path(directory))

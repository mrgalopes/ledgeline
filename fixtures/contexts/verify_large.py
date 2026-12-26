"""Determinism, accounting, imports and timing over the generated synthetic book."""
import csv
import hashlib
import http.client
import json
from pathlib import Path
import re
import secrets
import statistics
import subprocess
import sys
import tempfile
import time

from isolated import environment
from verify import decode, mixed

HERE = Path(__file__).resolve().parent
BIN = Path(sys.argv[1] if len(sys.argv) > 1 else "target/debug/ledgeline").resolve()


def check(root):
    env = environment(root)
    env["LEDGELINE_TOKEN"] = secrets.token_hex(24)
    for name in ("book", "repeat"):
        subprocess.run([sys.executable, HERE / "generate.py", root / name], env=env, check=True)
    book = root / "book"
    hashes = lambda folder: {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir()}
    original = hashes(book)
    assert original == hashes(root / "repeat"), "Generator is not deterministic"
    env["LEDGER_FILE"] = str(book / "main.journal")
    oracle = lambda *args: list(csv.reader(subprocess.check_output(
        ["hledger", "--no-conf", "-f", env["LEDGER_FILE"], *args], env=env, text=True).splitlines()))
    log = (root / "server.log").open("w+")
    server = subprocess.Popen([BIN, "--server", env["LEDGER_FILE"], "--port", "0"], env=env, stdout=log, stderr=log)
    try:
        for _ in range(300):
            log.seek(0)
            match = re.search(r"listening on http://[\w.]+:(\d+)", log.read())
            if match:
                break
            assert server.poll() is None, "Synthetic server failed to start"
            time.sleep(.1)
        else:
            raise RuntimeError("Synthetic server startup timed out")
        headers = {"Authorization": "Bearer " + env["LEDGELINE_TOKEN"]}

        def request(route, data=None, extra=None):
            conn = http.client.HTTPConnection("127.0.0.1", int(match[1]), timeout=30)
            conn.request("POST" if data is not None else "GET", "/api/" + route,
                         body=data, headers={**headers, **(extra or {})})
            response = conn.getresponse()
            body = response.read()
            conn.close()
            assert response.status == 200, (route, response.status, body[:500])
            return json.loads(body)

        journal = request("journal")["contextId"]
        all_rows = request("journal/rows?collapse=false&limit=1")["total"]
        assert all_rows == 4380
        timings = {}
        for selected in ([], ["Gabriel"], ["Conjunto"], ["PJ"], ["Terceiros"], ["PJ", "Conjunto"]):
            headers.pop("x-ledgeline-context", None)
            query = []
            if selected:
                headers["x-ledgeline-context"] = json.dumps(dict(journal=journal, revision=secrets.token_hex(16), selected=selected, exceptions={}))
                query = ["acct:^[^:]+:(" + "|".join(selected) + ")(:|$)"]
            for cmd, route in (("bs", "balancesheet?asOf=2026-12-31"), ("is", "incomestatement?from=2024-01-01&to=2026-12-31")):
                actual = request("reports/" + route + "&depth=10")
                expected = oracle(cmd, "-Ocsv", *query)
                assert decode(actual["grandTotal"]) == mixed(expected[-1][-1]), (selected, cmd)
            samples = []
            for _ in range(5):
                start = time.monotonic()
                request("reports/balancesheet?asOf=2026-12-31")
                samples.append(time.monotonic() - start)
            timings["+".join(selected) or "All"] = round(statistics.median(samples) * 1000, 2)
            print(selected or "All", "large accounting OK", flush=True)
        headers.pop("x-ledgeline-context", None)
        for extension in ("csv", "ofx", "xlsx"):
            staged = request("import/stage", (book / ("bank." + extension)).read_bytes(),
                             {"x-ledgeline-filename": "bank." + extension, "Content-Type": "application/octet-stream"})
            assert staged["preview"]["rowCount"] > 0, staged
            print(extension, "import preview OK", flush=True)
        assert request("journal/rows?collapse=false&limit=1")["total"] == all_rows
        assert hashes(book) == original, "Read-only context/import preview changed the book"
        print("4380 transactions; deterministic exports; median report ms:", timings, flush=True)
    finally:
        server.terminate()
        server.wait(timeout=10)
        log.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="ledgeline-large-test-") as directory:
        check(Path(directory))

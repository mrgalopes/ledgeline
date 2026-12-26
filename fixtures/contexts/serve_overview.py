"""Serve a disposable copy of the synthetic context book for browser verification."""
from pathlib import Path
import subprocess
import tempfile

from isolated import environment, REPO
from realistic import generate

with tempfile.TemporaryDirectory(prefix="ledgeline-overview-") as directory:
    root = Path(directory)
    book = root / "synthetic.journal"
    generate(book)
    env = environment(root)
    env["LEDGELINE_TOKEN"] = "synthetic-overview-browser-test"
    env["LEDGER_FILE"] = str(book)
    subprocess.run([str(REPO / "target/debug/ledgeline"), "--server", str(book),
                    "--port", "5198", "--allow-origin", "http://localhost:5174"], env=env, check=True)

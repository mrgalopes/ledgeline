"""Run development tools with disposable app settings and no inherited secrets.

Usage: python3 fixtures/contexts/isolated.py COMMAND [ARGS...]
Only the repository's synthetic fixtures may be opened by COMMAND.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[2]


def environment(root):
    # Only system toolchains; never search personal profiles or settings.
    tools = [str(Path(sys.executable).resolve().parent)]
    for pattern, executable in (("*-rust-default-*/bin", "cargo"), ("*-bun-*/bin", "bun"),
                                ("*-nodejs-slim-24*/bin", "node"), ("*-hledger-2.0/bin", "hledger"),
                                ("*-gcc-wrapper-*/bin", "cc"), ("*-pkg-config-*/bin", "pkg-config")):
        matches = sorted(p for p in Path("/nix/store").glob(pattern) if (p / executable).is_file())
        if matches:
            tools.append(str(matches[-1]))
    caches = sorted((REPO / "target").glob("ll.*/cargo"))
    env = {
        "PATH": ":".join([str(REPO / "node_modules/.bin"), *tools,
                          "/run/current-system/sw/bin", "/usr/bin", "/bin"]),
        "HOME": str(root),
        "TMPDIR": str(root),
        "LANG": "C.UTF-8",
        "LEDGER_FILE": str(REPO / "fixtures/contexts/small.journal"),
        "LEDGELINE_CONFIG_DIR": str(root / "ledgeline-config"),
        "LEDGELINE_DATA_DIR": str(root / "ledgeline-data"),
        "LEDGELINE_IGNORE_USER_HLEDGER_CONF": "1",
        "LEDGELINE_UI_PREFS_IN_BROWSER": "1",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "CARGO_HOME": str(caches[-1] if caches else REPO / "target/contexts-cargo"),
        "CARGO_NET_OFFLINE": "true",
        "CARGO_BUILD_JOBS": "4",
    }
    for kind in ("CONFIG", "DATA", "CACHE", "STATE"):
        env[f"XDG_{kind}_HOME"] = str(root / kind.lower())
    return env


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="ledgeline-test-") as directory:
        env = environment(Path(directory))
        args = sys.argv[1:]
        if args and args[0] == "--imports":
            env["LEDGELINE_HLEDGER_IMPORT_CHECK"] = "1"
            args = args[1:]
        sys.exit(subprocess.call(args, env=env))

"""Check the overview with a disposable profile and synthetic books.

Uses an installed Playwright browser. No download or personal app settings.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from isolated import environment, REPO

LIBRARIES = (
    "libglib-2.0.so.0", "libgobject-2.0.so.0", "libnspr4.so", "libnss3.so",
    "libnssutil3.so", "libgio-2.0.so.0", "libatk-1.0.so.0", "libatk-bridge-2.0.so.0",
    "libdbus-1.so.3", "libX11.so.6", "libXcomposite.so.1", "libXdamage.so.1",
    "libXext.so.6", "libXfixes.so.3", "libXrandr.so.2", "libgbm.so.1",
    "libexpat.so.1", "libxcb.so.1", "libxkbcommon.so.0", "libudev.so.1",
    "libasound.so.2", "libatspi.so.0",
)


def main():
    browsers = os.environ.get("PLAYWRIGHT_BROWSERS_PATH", str(Path.home() / ".cache/ms-playwright"))
    with tempfile.TemporaryDirectory(prefix="ledgeline-overview-check-") as directory:
        env = environment(Path(directory))
        env["PLAYWRIGHT_BROWSERS_PATH"] = browsers
        if Path("/nix/store").is_dir():
            libraries = set()
            for name in LIBRARIES:
                candidates = sorted(Path("/nix/store").glob("*/lib/" + name))
                if candidates:
                    libraries.add(str(candidates[-1].parent))
            env["LD_LIBRARY_PATH"] = ":".join(sorted(libraries))
        return subprocess.call([
            "node", "../node_modules/@playwright/test/cli.js", "test",
            "--config", "playwright.contexts.config.ts",
        ], cwd=REPO / "web", env=env)


if __name__ == "__main__":
    sys.exit(main())

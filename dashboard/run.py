"""Launch the optional dashboard environment without changing the frozen research environment."""

import argparse
import os
from pathlib import Path
import runpy
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8501)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("Choose a local port between 1024 and 65535.")
    directory = Path(__file__).resolve().parent
    site = directory / ".venv" / ("Lib/site-packages" if os.name == "nt" else "lib/python3.12/site-packages")
    if not (site / "streamlit/__init__.py").is_file():
        print("Dashboard dependencies are missing. From the repository root run:\n"
            "uv sync --project dashboard --extra app --locked --python .python/cpython-3.12.12-windows-x86_64-none/python.exe", file=sys.stderr)
        return 1
    sys.path.insert(0, str(site))
    sys.path.insert(0, str(directory))
    sys.dont_write_bytecode = True
    os.environ["STREAMLIT_BROWSER_GATHER_USAGE_STATS"] = "false"
    os.chdir(directory)
    sys.argv = ["streamlit", "run", str(directory / "app.py"), "--server.address=127.0.0.1",
        f"--server.port={args.port}", "--server.headless=true", "--browser.gatherUsageStats=false"]
    runpy.run_module("streamlit", run_name="__main__")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

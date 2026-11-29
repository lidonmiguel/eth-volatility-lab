"""Streamlit Community Cloud entrypoint for the read-only dashboard.

Community Cloud picks the first dependency file next to the entrypoint, and dashboard/
holds a uv.lock whose packages sit behind an optional extra. This thin wrapper lives in
its own folder beside deploy/requirements.txt and runs dashboard/app.py unchanged.
"""

from pathlib import Path
import runpy
import sys

DASHBOARD = Path(__file__).resolve().parents[1] / "dashboard"
if str(DASHBOARD) not in sys.path:
    sys.path.insert(0, str(DASHBOARD))
runpy.run_path(str(DASHBOARD / "app.py"), run_name="__main__")

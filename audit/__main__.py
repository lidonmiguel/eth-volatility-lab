"""Run with python -m audit; never download, register, edit or publish evidence."""

import argparse
import json
from pathlib import Path

from .verification import verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        result = verify(args.root.resolve())
        print(json.dumps(result, indent=2))
        return 0 if result["frozen_snapshot_verified"] and result["live_content_matches"] else 1
    except (OSError, ValueError, KeyError) as error:
        print(json.dumps({"status": "failed", "error": str(error)}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

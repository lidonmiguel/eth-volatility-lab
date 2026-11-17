"""Audit two fixed 2020 pilot gaps without repairing, synthesizing, or scoring bars."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.parse import urlencode

import pandas as pd

from eth_volatility_lab.acquisition import Downloader, sha256_file, write_json
from eth_volatility_lab.config import load_config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    cache = root / "data/raw/binance/spot/ETHUSDT/5m/recovery-probes"
    client = Downloader(cache, load_config(root / "configs/m1.toml", "pilot"), offline=args.offline)
    queries = [("exchange-info", "exchangeInfo", {"symbol": "ETHUSDT"})]
    for day, first, last in (("2020-02-09", "02:00:00", "03:00:00"), ("2020-02-19", "11:35:00", "17:30:00")):
        queries.append((day, "klines", {
            "symbol": "ETHUSDT", "interval": "5m",
            "startTime": int(pd.Timestamp(f"{day}T{first}Z").timestamp() * 1000),
            "endTime": int(pd.Timestamp(f"{day}T{last}Z").timestamp() * 1000) - 1,
            "limit": 1000, "timeZone": "0",
        }))
    summaries = []
    for name, endpoint, params in queries:
        url = "https://data-api.binance.vision/api/v3/" + endpoint + "?" + urlencode(params)
        path = cache / f"{name}.json"
        provenance_path = cache / f"{name}-provenance.json"
        entry = json.loads(provenance_path.read_text(encoding="utf-8")) if provenance_path.exists() else None
        if not entry or entry["url"] != url or not path.exists() or sha256_file(path) != entry["sha256"]:
            client._download(url, path)
            entry = {"url": url, "status": 200, "sha256": sha256_file(path),
                     "retrieved_at": datetime.now(timezone.utc).isoformat()}
            write_json(provenance_path, entry)
        if entry["status"] != 200:
            raise RuntimeError("The recorded API probe did not succeed; do not bypass access restrictions.")
        payload = json.loads(path.read_text(encoding="utf-8"))
        summaries.append({"probe": name, "sha256": entry["sha256"],
                          "rate_limits": payload.get("rateLimits")} if endpoint == "exchangeInfo" else {
                          "probe": name, "sha256": entry["sha256"], "returned_bars": len(payload),
                          "note": "Audit only; source gaps/invalid bars remain excluded."})
    print(json.dumps(summaries, indent=2))


if __name__ == "__main__":
    main()

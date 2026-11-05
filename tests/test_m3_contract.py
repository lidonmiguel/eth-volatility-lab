"""Fixed HAR configuration and historical M2 freeze integrity."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eth_volatility_lab.acquisition import sha256_file
from eth_volatility_lab.har import COMPONENTS, fit_har
from eth_volatility_lab.m3 import load_config, verified_m2_selection

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("before,after", [
    ('validation_end = "2024-12-31"', 'validation_end = "2025-12-31"'),
    ('target_scale = "variance_levels"', 'target_scale = "log_variance"'),
    ('windows_calendar_days = [1, 7, 30]', 'windows_calendar_days = [1, 5, 22]'),
])
def test_configuration_rejects_unfrozen_choices(tmp_path, before, after):
    path = tmp_path / "bad.toml"
    path.write_text((ROOT / "configs/m3.toml").read_text().replace(before, after))
    with pytest.raises(ValueError, match="contract"):
        load_config(path)


def test_nonconstant_but_rank_deficient_design_is_rejected():
    values = np.linspace(0.001, 0.01, 80)
    rows = pd.DataFrame({name: values * (number + 1) for number, name in enumerate(COMPONENTS)}).assign(rv=values)
    with pytest.raises(ValueError, match="rank deficient"):
        fit_har(rows)


def test_frozen_m2_artifact_is_not_silently_modified(tmp_path):
    path = tmp_path / "selection.json"
    source = {"source_run": "synthetic-test-only"}
    record = {"source": source, "selection_target_end": "2022-12-31", "selected_decay": 0.8,
              "config_sha256": sha256_file(ROOT / "configs/m2.toml"), "config": {"decay_candidates": [0.8]},
              "code_files": {f"src/eth_volatility_lab/{name}": sha256_file(ROOT / "src/eth_volatility_lab" / name)
                  for name in ["baselines.py", "comparison.py", "evaluation.py"]}}
    path.write_text(json.dumps(record))
    path.with_suffix(".sha256").write_text(sha256_file(path))
    assert verified_m2_selection(ROOT, path, source)["selected_decay"] == 0.8
    record["selected_decay"] = 0.9
    path.write_text(json.dumps(record))
    with pytest.raises(ValueError, match="integrity"):
        verified_m2_selection(ROOT, path, source)

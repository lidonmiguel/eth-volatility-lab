"""Synthetic selection, configuration and immutable freeze contracts."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eth_volatility_lab.m4 import checked_json, choose_candidate, freeze_json, load_config, select_development_candidate
from eth_volatility_lab.tree import candidate_grid

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("before,after", [
    ('selection_end = "2022-12-31"', 'selection_end = "2024-12-31"'),
    ('validation_end = "2024-12-31"', 'validation_end = "2025-12-31"'),
    ('max_iter = [100, 200]', 'max_iter = [100, 200, 500]'),
    ('early_stopping = false', 'early_stopping = true'),
])
def test_contract_rejects_budget_drift_and_holdout_access(tmp_path, before, after):
    config = tmp_path / "bad.toml"
    config.write_text((ROOT / "configs/m4.toml").read_text().replace(before, after))
    with pytest.raises(ValueError, match="sealed 2025"):
        load_config(config)


def test_equal_score_candidate_ties_favor_simplicity_and_regularization():
    table = pd.DataFrame([dict(candidate_id=str(i), **row, n=20, mean_qlike=1.0) for i, row in enumerate(candidate_grid())])
    best = choose_candidate(table.sample(frac=1, random_state=4))
    assert [best["max_leaf_nodes"], best["max_iter"], best["l2_regularization"]] == [3, 100, 1]
    with pytest.raises(ValueError, match="twelve"):
        choose_candidate(table.iloc[:-1])
    table.loc[3, "mean_qlike"] = np.nan
    with pytest.raises(ValueError, match="finite"):
        choose_candidate(table)


def test_selection_checksum_rejects_mutation(tmp_path):
    path = tmp_path / "selection.json"
    freeze_json(path, dict(target_end="2022-12-31", seed=42))
    assert checked_json(path)["seed"] == 42
    path.write_text(json.dumps(dict(target_end="2024-12-31", seed=42)))
    with pytest.raises(ValueError, match="checksum"):
        checked_json(path)


def test_sequential_candidate_rule_keeps_simpler_model_for_uncertain_tree():
    comparisons = ["ewma_minus_persistence", "har_minus_persistence", "tree_minus_har"]
    differences = pd.DataFrame(dict(period="overall", comparison=comparisons, delta_qlike=[-.02, -.1, -.2]))
    intervals = pd.DataFrame(dict(comparison=comparisons, block_days=7, loss_difference="delta_qlike",
                                  covered_mean=[-.02, -.1, -.2], ci_high=[.01, -.01, .01]))
    winner, decisions = select_development_candidate(differences, intervals)
    assert winner == "har"
    assert [row["replace"] for row in decisions] == [False, True, False]

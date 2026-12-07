"""
Deterministic session-level dataset splitter (`session_splitter.py`).

Ensures all windows/sequences from a given `session_id` stay strictly in one split
(train, val, or test) so zero session or user leakage occurs.
"""

import json
from pathlib import Path
from typing import Dict, List
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parent.parent.parent
SPLITS_PATH = ROOT_DIR / "datasets" / "processed" / "session_splits.json"


def create_or_load_session_splits(
    csv_path: Path = ROOT_DIR / "traceguard_all_raw_all.csv",
    force: bool = False,
) -> Dict[str, List[str]]:
    if SPLITS_PATH.exists() and not force:
        return json.loads(SPLITS_PATH.read_text())

    df = pd.read_csv(csv_path, usecols=["session_id", "label", "simulation_type", "modality"])
    session_meta = []
    for sid, g in df.groupby("session_id"):
        label = str(g["label"].iloc[0])
        sims = g["simulation_type"].dropna().unique().tolist()
        sim = sims[0] if sims else "HUMAN_REAL"
        n_mouse = int((g["modality"] == "mouse").sum())
        n_kb = int((g["modality"] == "keyboard").sum())
        session_meta.append(
            {
                "session_id": sid,
                "label": label,
                "sim": sim,
                "n_mouse": n_mouse,
                "n_kb": n_kb,
            }
        )

    meta_df = pd.DataFrame(session_meta).sort_values(["label", "sim", "session_id"])

    # Exclude ultra-short aborted session (<10 events) from model fitting; keep as edge test
    aborted = meta_df[meta_df["n_mouse"] < 20]["session_id"].tolist()
    valid_df = meta_df[meta_df["n_mouse"] >= 20].copy()

    humans = valid_df[valid_df["label"] == "HUMAN"]["session_id"].tolist()
    bots = valid_df[valid_df["label"] == "BOT"].sort_values(["sim", "session_id"])

    # Stratified allocation across 7 HUMAN and 14 BOT sessions:
    # Test: 2 HUMAN + 4 BOT (diverse simulation types)
    # Val:  1 HUMAN + 2 BOT
    # Train: 4 HUMAN + 8 BOT
    test_humans = humans[:2]
    val_humans = humans[2:3]
    train_humans = humans[3:]

    # Pick diverse bot simulation types for test & val deterministically
    bot_list = bots.to_dict("records")
    test_bots = []
    val_bots = []
    train_bots = []

    seen_test_sims = set()
    seen_val_sims = set()
    for row in bot_list:
        sim = row["sim"]
        sid = row["session_id"]
        if len(test_bots) < 4 and sim not in seen_test_sims:
            test_bots.append(sid)
            seen_test_sims.add(sim)
        elif len(val_bots) < 2 and sim not in seen_val_sims:
            val_bots.append(sid)
            seen_val_sims.add(sim)
        else:
            train_bots.append(sid)

    splits = {
        "train": sorted(train_humans + train_bots),
        "val": sorted(val_humans + val_bots),
        "test": sorted(test_humans + test_bots),
        "edge_short": sorted(aborted),
    }
    SPLITS_PATH.parent.mkdir(parents=True, exist_ok=True)
    SPLITS_PATH.write_text(json.dumps(splits, indent=2))
    return splits


if __name__ == "__main__":
    s = create_or_load_session_splits(force=True)
    print(json.dumps(s, indent=2))

"""
TRACEGUARD Dataset Inspection Script
Scans the workspace for all behavioural datasets (Custom CSV, Balabit, BeCAPTCHA-Mouse,
ReMouse, CMU Keystroke) without modifying or moving raw files, and outputs a complete
inspection summary (file formats, columns, labels, session IDs, timestamps, missing values,
duplicates, and compatibility assessment).
"""

import glob
import json
import os
from pathlib import Path
from typing import Any, Dict

import pandas as pd


ROOT_DIR = Path(__file__).resolve().parent.parent


def inspect_custom_dataset(csv_path: Path) -> Dict[str, Any]:
    if not csv_path.exists():
        return {"available": False, "path": str(csv_path), "reason": "File not found"}

    df = pd.read_csv(csv_path, low_memory=False)
    sessions = []
    for sid, g in df.groupby("session_id"):
        sessions.append({
            "session_id": sid,
            "label": str(g["label"].iloc[0]),
            "data_origin": str(g["data_origin"].iloc[0]),
            "simulation_types": [str(x) for x in g["simulation_type"].dropna().unique().tolist()],
            "total_events": int(len(g)),
            "mouse_events": int((g["modality"] == "mouse").sum()),
            "keyboard_events": int((g["modality"] == "keyboard").sum()),
            "browser_events": int((g["modality"] == "browser").sum()),
            "duration_ms": float(g["timestamp"].max() - g["timestamp"].min()),
        })

    return {
        "available": True,
        "name": "TraceGuard Custom Multimodal Dataset",
        "path": str(csv_path),
        "format": "CSV",
        "records": int(len(df)),
        "sessions": int(df["session_id"].nunique()),
        "columns": list(df.columns),
        "modalities": {k: int(v) for k, v in df["modality"].value_counts().items()},
        "class_distribution_rows": {k: int(v) for k, v in df["label"].value_counts().items()},
        "class_distribution_sessions": {
            k: int(v) for k, v in df.groupby("label")["session_id"].nunique().items()
        },
        "simulation_types": {
            str(k): int(v) for k, v in df["simulation_type"].fillna("HUMAN_REAL").value_counts().items()
        },
        "missing_values": {k: int(v) for k, v in df.isna().sum().items() if v > 0},
        "duplicate_rows": int(df.duplicated().sum()),
        "timestamp_unit": "milliseconds (relative per session/task)",
        "session_details": sessions,
    }


def inspect_balabit_dataset(balabit_dir: Path) -> Dict[str, Any]:
    train_dir = balabit_dir / "training_files"
    test_dir = balabit_dir / "test_files"
    labels_csv = balabit_dir / "public_labels.csv"

    if not train_dir.exists():
        return {"available": False, "path": str(balabit_dir), "reason": "training_files missing"}

    train_files = sorted(glob.glob(str(train_dir / "user*" / "*")))
    test_files = sorted(glob.glob(str(test_dir / "user*" / "*")))

    train_rows = 0
    train_dups = 0
    train_missing = 0
    cols = []
    for f in train_files:
        d = pd.read_csv(f)
        if not cols:
            cols = list(d.columns)
        train_rows += len(d)
        train_dups += int(d.duplicated().sum())
        train_missing += int(d.isna().sum().sum())

    test_rows = 0
    for f in test_files:
        d = pd.read_csv(f)
        test_rows += len(d)

    pub_dist = {}
    if labels_csv.exists():
        pub = pd.read_csv(labels_csv)
        pub_dist = {str(k): int(v) for k, v in pub["is_illegal"].value_counts().items()}

    return {
        "available": True,
        "name": "Balabit Mouse Dynamics Challenge",
        "path": str(balabit_dir),
        "format": "Per-session CSV files (RDP logs)",
        "records": int(train_rows + test_rows),
        "train_records": int(train_rows),
        "test_records": int(test_rows),
        "sessions": int(len(train_files) + len(test_files)),
        "train_sessions": int(len(train_files)),
        "test_sessions": int(len(test_files)),
        "users": sorted([p.name for p in train_dir.iterdir() if p.is_dir()]),
        "columns": cols,
        "missing_values_train": train_missing,
        "duplicate_rows_train": train_dups,
        "public_labels_distribution": pub_dist,
        "label_semantics": "Behavioural authentication (is_illegal=1 means another human imposter, NOT a bot)",
        "timestamp_unit": "seconds (elapsed since session start)",
        "compatibility": "Auxiliary human mouse baseline / false-positive verification; NOT directly mergeable as bot labels; ~9 Hz RDP sampling vs 60 Hz browser sampling.",
    }


def inspect_cmu_keystroke(cmu_path: Path) -> Dict[str, Any]:
    if not cmu_path.exists():
        return {"available": False, "path": str(cmu_path), "reason": "DSL-StrongPasswordData.csv not found"}

    df = pd.read_csv(cmu_path)
    return {
        "available": True,
        "name": "CMU Keystroke Dynamics Benchmark (DSL-StrongPasswordData)",
        "path": str(cmu_path),
        "format": "CSV",
        "records": int(len(df)),
        "subjects": int(df["subject"].nunique()),
        "sessions": int(df.groupby(["subject", "sessionIndex"]).ngroups),
        "columns": list(df.columns),
        "missing_values": int(df.isna().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum()),
        "label_semantics": "Human-only keystroke authentication dataset (51 human subjects typing '.tie5Roanl'; no bot samples)",
        "timestamp_unit": "seconds (H.*, DD.*, UD.* timing vectors)",
        "compatibility": "Auxiliary human keystroke distribution & false-positive benchmark; NOT directly mergeable as bot labels.",
    }


def inspect_becaptcha_mouse(becaptcha_dir: Path) -> Dict[str, Any]:
    has_data = (becaptcha_dir / "DB_GAN").exists() or (becaptcha_dir / "DB_fnc").exists()
    return {
        "available": has_data,
        "repo_cloned": becaptcha_dir.exists(),
        "name": "BeCAPTCHA-Mouse Benchmark",
        "path": str(becaptcha_dir),
        "reason": (
            "Available"
            if has_data
            else "Repository contains README and figures only; raw DB_GAN/DB_fnc trajectory archives require a signed institutional license agreement emailed to atvs@uam.es."
        ),
    }


def inspect_remouse(remouse_dir: Path) -> Dict[str, Any]:
    has_data = remouse_dir.exists() and any(remouse_dir.iterdir())
    return {
        "available": has_data,
        "name": "ReMouse Dataset",
        "path": str(remouse_dir),
        "reason": (
            "Available"
            if has_data
            else "Not present in workspace and not hosted for direct unauthenticated download (requires direct request to York University authors)."
        ),
    }


def run_inspection(save_json: bool = True) -> Dict[str, Any]:
    report = {
        "custom_traceguard": inspect_custom_dataset(ROOT_DIR / "traceguard_all_raw_all.csv"),
        "balabit": inspect_balabit_dataset(ROOT_DIR / "datasets" / "raw" / "balabit"),
        "cmu_keystroke": inspect_cmu_keystroke(
            ROOT_DIR / "datasets" / "raw" / "cmu_keystroke" / "DSL-StrongPasswordData.csv"
        ),
        "becaptcha_mouse": inspect_becaptcha_mouse(ROOT_DIR / "datasets" / "raw" / "becaptcha_mouse"),
        "remouse": inspect_remouse(ROOT_DIR / "datasets" / "raw" / "remouse"),
    }
    if save_json:
        out_path = ROOT_DIR / "datasets" / "processed" / "dataset_inspection_report.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    res = run_inspection(save_json=True)
    print(json.dumps({k: {"available": v.get("available"), "records": v.get("records"), "sessions": v.get("sessions")} for k, v in res.items()}, indent=2))

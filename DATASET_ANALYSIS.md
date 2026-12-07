# TRACEGUARD Dataset Analysis Report

Generated from direct inspection of all workspace and benchmark datasets via `training/inspect_datasets.py`.
Raw inspection output is stored in `datasets/processed/dataset_inspection_report.json`.

---

## 1. Executive Summary of Dataset Availability

| Dataset | Status | File Location(s) | Records | Sessions | Primary Use in TRACEGUARD |
|---|---|---|---|---|---|
| **TraceGuard Custom Multimodal Dataset** | **Available** | `traceguard_all_raw_all.csv` | 29,885 | 22 (8 HUMAN, 14 BOT) | Primary supervised training, validation, and testing for Mouse BiLSTM, Keyboard RF/BiLSTM, Browser+Session models, and Multimodal Fusion |
| **Balabit Mouse Dynamics Challenge** | **Available** | `datasets/raw/balabit/` (`training_files/`, `test_files/`, `public_labels.csv`) | 4,609,929 (2,253,816 train + 2,356,113 test) | 1,676 (65 train + 1,611 test across 10 users) | Auxiliary **human** mouse baseline & false-positive evaluation only (RDP behavioural authentication, NOT bot labels) |
| **CMU Keystroke Dynamics Benchmark** | **Available** | `datasets/raw/cmu_keystroke/DSL-StrongPasswordData.csv` | 20,400 | 408 (51 subjects × 8 sessions) | Auxiliary **human** keystroke timing baseline & false-positive evaluation only (user authentication, NOT bot labels) |
| **BeCAPTCHA-Mouse Benchmark** | **Unavailable (License-Gated)** | `datasets/raw/becaptcha_mouse/` (docs only) | — | — | GitHub repository contains only `README.md`, `Fig5.png`, `Fig6.png`. Raw `DB_GAN` and `DB_fnc` archives require a signed institutional license agreement emailed to `atvs@uam.es`. |
| **ReMouse Dataset** | **Unavailable** | `datasets/raw/remouse/` (not present) | — | — | Not present in workspace and not hosted for direct unauthenticated download (requires manual author request). |

---

## 2. Detailed Dataset Breakdown

### 2.1 TraceGuard Custom Multimodal Dataset (`traceguard_all_raw_all.csv`)

- **Format:** Single CSV file (`29,885` rows × `29` columns), `0` exact duplicate rows.
- **Timestamp Unit:** Milliseconds (`timestamp` relative within session/task; median mouse `mousemove` `time_diff` = `17.0 ms` for HUMAN, `19.3 ms` for BOT, i.e., ~50–60 Hz browser sampling).
- **Modalities:**
  - `mouse`: `26,445` rows (`mousemove`: 24,468, `mouseup`: 637, `mousedown`: 635, `click`: 616, `wheel`: 89)
  - `keyboard`: `2,500` rows (`keydown`: 1,250, `keyup`: 1,250)
  - `browser`: `940` rows (`button_click`: 492, `task_start`: 152, `task_complete`: 150, `scroll`: 69, `navigation`: 44, `form_interaction`: 33)
- **Columns (29):**
  `modality`, `event_id`, `session_id`, `task_id`, `timestamp`, `event_type`, `x_position`, `y_position`, `time_diff`, `movement_distance`, `speed`, `acceleration`, `jerk`, `direction`, `curvature`, `click_interval`, `scroll_delta_y`, `key_hold_duration`, `key_interval`, `pause_duration`, `element_type`, `scroll_distance`, `scroll_speed`, `interaction_duration`, `sequence_index`, `label`, `simulation_type`, `data_origin`, `created_at`.
- **Class Distribution:**
  - **Row-level:** `HUMAN` = `17,113` (`REAL_HUMAN`), `BOT` = `12,772` (`SCRIPTED_BOT`).
  - **Session-level:** `22` sessions total: `8 HUMAN` (`1` tiny session `TG-3EE70EF9F6A0` with 6 events, `7` full multimodal sessions with `1,304–3,716` events), `14 BOT` (`407–1,299` events each).
- **Bot Simulation Types (14 sessions):**
  - `bezier_curve`: 4 sessions (`4,689` rows)
  - `automated_keyboard`: 3 sessions (`1,614` rows)
  - `straight_line`: 2 sessions (`1,981` rows)
  - `random_jitter`: 2 sessions (`2,195` rows)
  - `constant_speed`: 1 session (`1,299` rows)
  - `replay_based`: 1 session (`587` rows)
  - `automated_clicking`: 1 session (`407` rows)
- **Label Mapping:**
  - `HUMAN` → `0` (Human)
  - `BOT` → `1` (Bot)
- **Missing Values & Structural Sparsity:**
  Columns are modality-specific, so cross-modality fields are naturally `NaN`:
  - Mouse kinematics (`x_position`, `y_position`, `time_diff`, `movement_distance`, `speed`, `acceleration`, `jerk`, `direction`, `curvature`, `scroll_delta_y`): missing on the `3,440` non-mouse rows.
  - `click_interval`: missing on `28,820` rows (populated only on click/mouse-button events).
  - Keyboard (`key_hold_duration` on `keyup`, `key_interval` on `keydown`): missing on `28,635` / `28,656` rows. `pause_duration` is missing on `29,731` rows (populated only for HUMAN pauses > 500 ms; **must be recomputed consistently from `key_interval >= 500 ms` during preprocessing to avoid target leakage**).
  - Browser (`element_type`, `scroll_distance`, `scroll_speed`, `interaction_duration`, `sequence_index`): missing on `28,945` non-browser rows.
  - `simulation_type`: missing on all `17,113` `HUMAN` rows.
- **Preprocessing Requirements:**
  1. Separate into modality-specific pipelines (`mouse`, `keyboard`, `browser`+`session`) while preserving `session_id` boundaries.
  2. Exclude harness-only metadata (`task_start`, `task_complete`, `task_id`, `simulation_type`, `data_origin`, `created_at`) from model features so trained models generalize to live website telemetry.
  3. Recompute mouse kinematics (`dx`, `dy`, `dt`, `velocity`, `acceleration`, `jerk`, `curvature`, direction changes, fractional 0.5-order derivatives) cleanly from `(x_position, y_position, timestamp)` with outlier clipping/robust scaling so inference on browser telemetry matches training identically.
  4. Use **session-level `StratifiedGroupKFold` / grouped train-val-test splits** on `session_id` so windows from the same session never appear in both train and test.

---

### 2.2 Balabit Mouse Dynamics Challenge (`datasets/raw/balabit/`)

- **Format:** Directory of per-session CSV files under `training_files/user*/` and `test_files/user*/`, plus `public_labels.csv`.
- **Records & Sessions:**
  - Training: `65` sessions across `10` users (`user7`, `user9`, `user12`, `user15`, `user16`, `user20`, `user21`, `user23`, `user29`, `user35`), `2,253,816` rows, `0` missing values, `17,419` exact duplicate rows.
  - Test: `1,611` sessions (`2,356,113` rows); `public_labels.csv` covers `816` test sessions (`is_illegal=0`: `411`, `is_illegal=1`: `405`).
- **Columns (6):** `record timestamp`, `client timestamp`, `button` (`NoButton`, `Left`, `Right`, `Scroll`, `XButton`), `state` (`Move`, `Pressed`, `Released`, `Drag`, `Down`, `Up`), `x`, `y`.
- **Label Semantics & Compatibility:**
  - **CRITICAL:** In Balabit, *all* sessions are real human RDP administrative work. `is_illegal=1` means an *imitated account hijack by another human user*, **NOT a bot**.
  - **Sampling Rate Difference:** Median `dt` in Balabit is `109 ms` (~9 Hz RDP polling), whereas browser mouse telemetry in `traceguard_all_raw_all.csv` has median `dt = 17 ms` (~60 Hz). Balabit also contains RDP sentinel coordinates (`65535`).
  - **Integration Strategy:** Do **not** merge Balabit into bot classification labels. Use a dedicated Balabit preprocessing pipeline (`x, y <= 5000`, deduplicated, seconds → ms) as an **independent human false-positive evaluation benchmark** (measuring how often genuine human RDP mouse trajectories trigger false alarms, and documenting domain-shift effects between 9 Hz RDP and 60 Hz browser capture).

---

### 2.3 CMU Keystroke Dynamics Benchmark (`datasets/raw/cmu_keystroke/DSL-StrongPasswordData.csv`)

- **Format:** Single CSV (`20,400` rows × `34` columns), `0` missing values, `0` duplicates.
- **Subjects & Sessions:** `51` human subjects × `8` sessions × `50` repetitions = `408` sessions.
- **Features:** Hold times (`H.*`, mean `90.1 ms`, std `30.5 ms`), Down-Down intervals (`DD.*`), and Up-Down flight times (`UD.*`, mean `158.9 ms`, std `221.7 ms`) in **seconds** while typing fixed password `.tie5Roanl`.
- **Label Semantics & Compatibility:**
  - Human-only authentication benchmark (no bot class).
  - **Integration Strategy:** Convert hold times and up-down intervals from seconds to milliseconds (`× 1000`) to align units with `traceguard_all_raw_all.csv`, aggregate per subject-session window, and use as an **independent human keystroke false-positive & distribution verification benchmark**.

---

## 3. Unified Preprocessing & Splitting Policy

1. **No Row-Level Random Splitting:** All model training and evaluation uses `session_id`-grouped splits (`StratifiedGroupKFold` / session-level holdout) so zero sessions leak across train/validation/test.
2. **Modality-Specific Pipelines:**
   - `ai/feature_extraction/mouse_features.py` & `training/preprocess_mouse.py`
   - `ai/feature_extraction/keyboard_features.py` & `training/preprocess_keyboard.py`
   - `ai/feature_extraction/browser_features.py` & `ai/feature_extraction/session_features.py` & `training/preprocess_browser.py`
3. **Training vs. Inference Parity:** All feature names, window sizes (`50` events for Mouse BiLSTM), clipping bounds, and `RobustScaler`/`StandardScaler` artifacts are persisted alongside the trained models and reused identically by the FastAPI inference engine.

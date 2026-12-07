# TRACEGUARD AI — Multimodal Behavioural Intelligence for Real-Time Bot Detection

TRACEGUARD is a full-stack behavioural cybersecurity platform that detects automated bots in the background without traditional CAPTCHAs, combining:
1. **Mouse Behaviour Detection**: Bidirectional LSTM (`50 × 7` kinematic sequences including `0.5`-order Grünwald–Letnikov fractional derivatives).
2. **Keyboard Dynamics Detection**: Random Forest on 16 timing-only keystroke features (press duration, flight intervals, typing rhythm, pauses — zero key characters or passwords stored).
3. **Browser & Session Anomaly Detection**: Random Forest + Isolation Forest on generalizable click, scroll, navigation cadence, and burstiness metrics.
4. **Multimodal Fusion & Active Defence**: Out-of-fold calibrated fusion model producing distinct `human_probability`, `bot_probability`, `suspicion_score`, `trust_score` (0–100), `confidence_level`, and server-side `ALLOW` / `CHALLENGE` / `BLOCK` enforcement.

---

## Quick Start via Central Controller (`TRACEGUARD_CORE.py`)

```bash
# 1. Check system, database, and AI model readiness
.venv/bin/python TRACEGUARD_CORE.py status

# 2. View source code module registry
.venv/bin/python TRACEGUARD_CORE.py source

# 3. Inspect trained models & metrics
.venv/bin/python TRACEGUARD_CORE.py models

# 4. Run full training + evaluation pipeline (optional, models are already trained)
.venv/bin/python TRACEGUARD_CORE.py train
.venv/bin/python TRACEGUARD_CORE.py evaluate

# 5. Run automated Pytest + Playwright verification suite
.venv/bin/python TRACEGUARD_CORE.py test

# 6. Start complete application (FastAPI backend + React Vite frontend)
.venv/bin/python TRACEGUARD_CORE.py start

# 7. Stop running services gracefully
.venv/bin/python TRACEGUARD_CORE.py stop
```

## Manual Startup Commands

### Backend (FastAPI)
```bash
.venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

### Frontend (React + Vite)
```bash
PATH="$PWD/.tools/node/bin:$PATH" npm --prefix frontend run dev -- --port 5173
```

### PostgreSQL (Optional Production Database)
Copy `.env.example` to `.env` and set `DATABASE_URL=postgresql+psycopg2://...`. Without a running PostgreSQL server, TRACEGUARD defaults cleanly to local SQLite (`traceguard.db`).

## Default Seeded Accounts
- **Administrator (Security Console):** `admin` / `TraceGuardAdmin!2026`
- **Standard User (Portal):** `analyst` / `TraceGuardUser!2026`

## Documentation
- [DATASET_ANALYSIS.md](DATASET_ANALYSIS.md) — Dataset audit, schema, label compatibility, and missing benchmark explanations.
- [MODEL_REPORT.md](MODEL_REPORT.md) — Held-out test evaluation metrics, confusion matrices, ROC curves, and auxiliary human benchmarks.

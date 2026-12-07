#!/usr/bin/env python3
"""
TRACEGUARD_CORE.py — Central Entry Point & System Controller.

Provides unified programmatic and CLI control over the entire TRACEGUARD
platform: AI models, feature extraction, training/evaluation pipelines,
source code module registry, database diagnostics, FastAPI backend,
React frontend, and automated test suites.
"""

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from sqlalchemy import text

from ai.feature_extraction import (
    extract_browser_features,
    extract_keyboard_features,
    extract_mouse_summary_features,
    extract_session_features,
)
from ai.inference.predictor import PredictionResult, TraceGuardPredictor, predictor
from backend.app.database.db import SessionLocal, init_db
from backend.app.database.models import BehaviourEvent, Prediction, SecurityEvent, VisitorSession
from core.model_manager import ModelManager, model_manager
from core.pipeline_manager import (
    run_evaluation_pipeline,
    run_inspection_pipeline,
    run_training_pipeline,
)
from core.source_registry import list_modules
from core.system_config import config


PID_FILE = ROOT_DIR / ".traceguard_pids.json"


class TraceGuardCore:
    """Central controller coordinating TRACEGUARD AI, backend, frontend, and pipelines."""

    def __init__(self) -> None:
        self.config = config
        self.model_manager: ModelManager = model_manager
        self.predictor: TraceGuardPredictor = predictor
        self.feature_extractors = {
            "mouse": extract_mouse_summary_features,
            "keyboard": extract_keyboard_features,
            "browser": extract_browser_features,
            "session": extract_session_features,
        }
        self._initialized = False

    def initialize(self) -> Dict[str, Any]:
        """Initialize database schema, load all trained AI models, and verify compatibility."""
        init_db()
        models_ok = self.model_manager.load_all()
        compat = self.model_manager.verify_compatibility() if models_ok else {"all_ok": False, "errors": self.model_manager.errors}
        self._initialized = bool(models_ok and compat.get("all_ok", False))
        return {
            "initialized": self._initialized,
            "models_loaded": models_ok,
            "compatibility": compat,
            "database_url": self.config.database_url.split("@")[-1] if "@" in self.config.database_url else self.config.database_url,
        }

    def predict(
        self,
        events: Sequence[Dict[str, Any]],
        request_count: int = 0,
        previous_trust_scores: Sequence[float] = (),
        observation_count: int = 1,
    ) -> PredictionResult:
        """Execute a unified multimodal prediction via the central predictor."""
        return self.predictor.predict_session(
            events=events,
            request_count=request_count,
            previous_trust_scores=previous_trust_scores,
            observation_count=observation_count,
        )

    def get_model_configs(self) -> Dict[str, Any]:
        if not self.model_manager.loaded:
            self.model_manager.load_all()
        return self.model_manager.configs

    def get_backend_app(self):
        from backend.app.main import app
        return app

    def status(self) -> Dict[str, Any]:
        """Inspect AI models, database connectivity, and running processes."""
        init_info = self.initialize()

        db_status: Dict[str, Any] = {"connected": False}
        db = SessionLocal()
        try:
            db.execute(text("SELECT 1"))
            db_status = {
                "connected": True,
                "sessions": db.query(VisitorSession).count(),
                "events": db.query(BehaviourEvent).count(),
                "predictions": db.query(Prediction).count(),
                "security_events": db.query(SecurityEvent).count(),
            }
        except Exception as exc:
            db_status = {"connected": False, "error": str(exc)}
        finally:
            db.close()

        procs = self._read_pids()
        running = {}
        for name, pid in procs.items():
            running[name] = {"pid": pid, "alive": self._pid_alive(pid)}

        return {
            "system_initialized": init_info["initialized"],
            "models_compatibility": init_info["compatibility"],
            "database": db_status,
            "services": running,
        }

    def list_models(self) -> Dict[str, Any]:
        avail = self.model_manager.check_availability()
        self.model_manager.load_all()
        compat = self.model_manager.verify_compatibility()
        eval_metrics = self.model_manager.get_evaluation_metrics().get("models", {})
        return {
            "artifacts": avail,
            "compatibility": compat,
            "evaluation_summary": eval_metrics,
        }

    def start(self) -> None:
        """Start the FastAPI backend and React Vite frontend as managed background services."""
        existing = self._read_pids()
        if any(self._pid_alive(pid) for pid in existing.values()):
            print("TRACEGUARD services are already running:", existing)
            return

        self.initialize()
        py_bin = self._python_bin()
        env = os.environ.copy()
        node_bin = str(ROOT_DIR / ".tools" / "node" / "bin")
        if Path(node_bin).exists():
            env["PATH"] = f"{node_bin}:{env.get('PATH', '')}"

        log_dir = ROOT_DIR / "logs"
        log_dir.mkdir(exist_ok=True)
        be_log = open(log_dir / "backend.log", "a")
        fe_log = open(log_dir / "frontend.log", "a")

        be_proc = subprocess.Popen(
            [
                py_bin,
                "-m",
                "uvicorn",
                "backend.app.main:app",
                "--host",
                self.config.backend_host,
                "--port",
                str(self.config.backend_port),
            ],
            cwd=str(ROOT_DIR),
            env=env,
            stdout=be_log,
            stderr=be_log,
            start_new_session=True,
        )

        fe_proc = subprocess.Popen(
            ["npm", "run", "dev", "--", "--port", str(self.config.frontend_port), "--strictPort"],
            cwd=str(self.config.frontend_dir),
            env=env,
            stdout=fe_log,
            stderr=fe_log,
            start_new_session=True,
        )

        pids = {"backend": be_proc.pid, "frontend": fe_proc.pid}
        PID_FILE.write_text(json.dumps(pids, indent=2))
        time.sleep(2.5)

        if not self._pid_alive(fe_proc.pid) or not self._pid_alive(be_proc.pid):
            self.stop()
            raise RuntimeError("Backend or frontend failed to stay running; check logs/backend.log and logs/frontend.log.")

        print("TRACEGUARD started successfully.")
        print(f"  Backend API : http://{self.config.backend_host}:{self.config.backend_port} (PID {be_proc.pid})")
        print(f"  Frontend UI : http://127.0.0.1:{self.config.frontend_port} (PID {fe_proc.pid})")
        print(f"  Logs        : {log_dir}")

    def stop(self) -> None:
        """Gracefully terminate managed backend and frontend processes."""
        pids = self._read_pids()
        if not pids:
            print("No running TRACEGUARD services found.")
            return

        for name, pid in pids.items():
            if self._pid_alive(pid):
                try:
                    os.killpg(os.getpgid(pid), signal.SIGTERM)
                    print(f"Stopped {name} (PID {pid})")
                except Exception as exc:
                    print(f"Failed stopping {name} (PID {pid}): {exc}")
            else:
                print(f"{name} (PID {pid}) was already stopped.")

        if PID_FILE.exists():
            PID_FILE.unlink()

    def train(self) -> Dict[str, Any]:
        return run_training_pipeline()

    def evaluate(self) -> Dict[str, Any]:
        return run_evaluation_pipeline()

    def inspect_datasets(self) -> Dict[str, Any]:
        return run_inspection_pipeline()

    def run_tests(self) -> int:
        py_bin = self._python_bin()
        proc = subprocess.run([py_bin, "-m", "pytest", "-v", "tests/"], cwd=str(ROOT_DIR))
        return proc.returncode

    def simulate(self, profile: str = "all", mode: str = "api", headed: bool = False) -> int:
        py_bin = self._python_bin()
        cmd = [py_bin, str(ROOT_DIR / "scripts" / "simulate_visitors.py"), "--profile", profile, "--mode", mode]
        if headed:
            cmd.append("--headed")
        return subprocess.run(cmd, cwd=str(ROOT_DIR)).returncode

    def show_source_registry(self) -> List[Dict[str, str]]:
        return list_modules(check_exists=True)

    @staticmethod
    def _python_bin() -> str:
        venv_py = ROOT_DIR / ".venv" / "bin" / "python"
        return str(venv_py) if venv_py.exists() else sys.executable

    @staticmethod
    def _read_pids() -> Dict[str, int]:
        if not PID_FILE.exists():
            return {}
        try:
            return json.loads(PID_FILE.read_text())
        except Exception:
            return {}

    @staticmethod
    def _pid_alive(pid: int) -> bool:
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False


def main() -> None:
    parser = argparse.ArgumentParser(
        description="TRACEGUARD AI Central Controller CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "command",
        choices=["start", "stop", "status", "models", "train", "evaluate", "inspect", "test", "simulate", "source"],
        help="Control command to execute",
    )
    parser.add_argument("--profile", default="all", help="Visitor profile for simulate (all, human, straight_line, bezier, ...)")
    parser.add_argument("--mode", default="api", choices=["api", "browser"], help="Simulation mode (api or browser)")
    parser.add_argument("--headed", action="store_true", help="Show browser window in browser simulation mode")
    args = parser.parse_args()
    core = TraceGuardCore()

    try:
        if args.command == "start":
            core.start()
        elif args.command == "stop":
            core.stop()
        elif args.command == "status":
            print(json.dumps(core.status(), indent=2))
        elif args.command == "models":
            print(json.dumps(core.list_models(), indent=2))
        elif args.command == "train":
            core.train()
        elif args.command == "evaluate":
            core.evaluate()
        elif args.command == "inspect":
            print(json.dumps(core.inspect_datasets(), indent=2))
        elif args.command == "test":
            code = core.run_tests()
            sys.exit(code)
        elif args.command == "simulate":
            code = core.simulate(profile=args.profile, mode=args.mode, headed=args.headed)
            sys.exit(code)
        elif args.command == "source":
            mods = core.show_source_registry()
            print(f"{'MODULE':24s} {'CATEGORY':22s} {'OK':4s} {'PATH'}")
            print("-" * 100)
            for m in mods:
                ok = "YES" if m.get("exists") else "NO"
                print(f"{m['name']:24s} {m['category']:22s} {ok:4s} {m['path']}")
                print(f"   -> {m['responsibility']}")
    except Exception as exc:
        print(f"[TRACEGUARD ERROR] {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

"""
Playwright End-to-End Frontend & Backend Integration Tests (`tests/test_playwright_e2e.py`).

Launches the FastAPI backend and Vite frontend, opens the real TRACEGUARD website
in headless Chromium, verifies:
  1. Normal website navigation (Home, Architecture, Protected Vault) with real human mouse dynamics.
  2. Login & Admin Security Console rendering live database metrics.
"""

import os
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent


def _wait_for_http(url: str, timeout: float = 20.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = httpx.get(url, timeout=1.0)
            if r.status_code < 500:
                return
        except Exception:
            pass
        time.sleep(0.4)
    raise RuntimeError(f"Service did not become ready at {url}")


@pytest.fixture(scope="module")
def live_servers():
    py_bin = str(ROOT_DIR / ".venv" / "bin" / "python")
    env = os.environ.copy()
    node_bin = str(ROOT_DIR / ".tools" / "node" / "bin")
    env["PATH"] = f"{node_bin}:{env.get('PATH', '')}"

    be = subprocess.Popen(
        [py_bin, "-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=str(ROOT_DIR),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    fe = subprocess.Popen(
        ["npm", "run", "dev", "--", "--port", "5173"],
        cwd=str(ROOT_DIR / "frontend"),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        _wait_for_http("http://127.0.0.1:8000/api/health", timeout=25.0)
        _wait_for_http("http://127.0.0.1:5173/", timeout=20.0)
        yield {"backend": "http://127.0.0.1:8000", "frontend": "http://127.0.0.1:5173"}
    finally:
        fe.terminate()
        be.terminate()
        fe.wait(timeout=5)
        be.wait(timeout=5)


def test_human_browsing_and_admin_dashboard_e2e(live_servers):
    base_url = live_servers["frontend"]
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        page = context.new_page()

        # 1. Visit Banking Home Page
        page.goto(base_url, wait_until="networkidle")
        assert "ApexTrust" in page.content()

        # 2. Navigate to Security page
        page.get_by_role("link", name="Security", exact=True).click()
        page.wait_for_url("**/about")
        page.wait_for_selector("text=Privacy-First Data Minimization", timeout=10000)
        assert "Privacy-First Data Minimization" in page.content()

        # 3. Access Bank Vault as verified visitor
        page.get_by_role("link", name="Bank Vault", exact=True).click()
        page.wait_for_url("**/resources")
        page.wait_for_selector("text=Q4 Threat Intelligence Brief", timeout=10000)
        assert "Q4 Threat Intelligence Brief" in page.content()

        # 4. Sign in as Admin and verify SOC Console displays live DB data
        page.get_by_role("link", name="Online Banking", exact=True).click()
        page.wait_for_url("**/login")
        page.wait_for_selector("text=ApexTrust Online Banking", timeout=10000)
        page.locator('input[type="text"]').fill("admin")
        page.locator('input[type="password"]').fill("TraceGuardAdmin!2026")
        page.get_by_role("button", name="Sign In", exact=True).click()

        page.wait_for_url("**/admin", timeout=10000)
        page.wait_for_selector("text=Validated Model Performance", timeout=10000)
        assert "Total Sessions" in page.content()
        assert "Validated Model Performance" in page.content()

        browser.close()


def test_bot_session_restricted_and_refresh_recovery_e2e(live_servers):
    base_url = live_servers["frontend"]
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        page = context.new_page()

        page.goto(base_url, wait_until="networkidle")
        page.wait_for_selector("text=Live Bot vs Human Simulator", timeout=10000)

        # 1. Run Floating Straight-Line Bot directly on the main pages -> scrolls, types into /login, BLOCKS entire page!
        page.get_by_role("button", name="Play on Page").click()
        page.wait_for_selector("text=Banking Session Restricted — Automated Bot Blocked", timeout=25000)

        # 2. Refreshing the browser page restores access with a fresh clean session
        page.reload(wait_until="networkidle")
        page.wait_for_selector("text=ApexTrust Online Banking", timeout=10000)
        assert "Banking Session Restricted" not in page.content()

        # 3. Return to Home and run Floating Organic Human Customer -> opens Bank Vault!
        page.goto(base_url, wait_until="networkidle")
        page.wait_for_selector("text=Simplify Your Finances", timeout=10000)
        page.locator("select").select_option("human")
        page.get_by_role("button", name="Play on Page").click()
        page.wait_for_selector("text=Q4 Threat Intelligence Brief", timeout=25000)
        browser.close()

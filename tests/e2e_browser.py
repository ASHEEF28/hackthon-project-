"""Full-stack browser E2E smoke test using Playwright (system Edge) on isolated ports."""

import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT / "frontend"


def wait_for_http(url: str, timeout: float = 45.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status < 500:
                    return
        except Exception:
            time.sleep(0.5)
    raise TimeoutError(f"Service did not start in time: {url}")


def stop_proc_tree(proc: subprocess.Popen) -> None:
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    else:
        proc.terminate()


def main() -> None:
    env_backend = os.environ.copy()
    env_backend["GEMINI_API_KEY"] = ""
    env_backend["APP_ENV"] = "development"
    env_backend["SQLITE_DB_PATH"] = "e2e_smoke.db"
    env_backend["FRONTEND_URL"] = "http://127.0.0.1:3011"

    db_file = BACKEND_DIR / "e2e_smoke.db"
    if db_file.exists():
        db_file.unlink()

    e2e_dist = FRONTEND_DIR / ".next-e2e"
    if e2e_dist.exists():
        shutil.rmtree(e2e_dist, ignore_errors=True)

    backend_proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8011"],
        cwd=str(BACKEND_DIR),
        env=env_backend,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    env_frontend = os.environ.copy()
    env_frontend["NEXT_PUBLIC_API_BASE"] = "http://127.0.0.1:8011"
    env_frontend["NEXT_DIST_DIR"] = ".next-e2e"
    frontend_proc = subprocess.Popen(
        ["npx", "next", "dev", "-p", "3011"],
        cwd=str(FRONTEND_DIR),
        env=env_frontend,
        shell=(os.name == "nt"),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        wait_for_http("http://127.0.0.1:8011/api/health", timeout=30)
        wait_for_http("http://127.0.0.1:3011", timeout=45)

        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge", headless=True)
            page = browser.new_page()

            # 1. Landing page -> Match detail
            page.goto("http://127.0.0.1:3011/", wait_until="networkidle")
            assert "KhojAI" in page.title()
            page.get_by_role("link", name=re.compile(r"Inspect Live 91% Match", re.I)).click()

            # 2. Match detail -> Verify
            page.wait_for_url("**/match/**", timeout=30000)
            page.get_by_text("Why this matched").wait_for(timeout=30000)
            page.get_by_role("link", name=re.compile(r"Verify Ownership", re.I)).click()

            # 3. Verify page -> 1-click Demo Owner sign-in -> answer 3 questions
            page.wait_for_url("**/verify/**", timeout=30000)
            page.get_by_role("button", name=re.compile(r"Sign in as Aarav Owner", re.I)).click()
            page.get_by_label(re.compile(r"Question 1", re.I)).fill("USB drive")
            page.get_by_label(re.compile(r"Question 2", re.I)).fill("CSE 2026")
            page.get_by_label(re.compile(r"Question 3", re.I)).fill("red Hot Wheels car")
            page.get_by_role("button", name=re.compile(r"Verify Ownership", re.I)).click()

            # 4. QR Handover Pass
            page.get_by_role("link", name=re.compile(r"Open Secure QR Handover Pass", re.I)).click()
            page.wait_for_url("**/handover/**", timeout=30000)
            page.get_by_text("Library Security Desk").wait_for(timeout=20000)
            page.get_by_role("link", name=re.compile(r"Open in Admin QR Scanner", re.I)).click()

            # 5. Admin QR Scanner -> sign in as Security Admin -> mark Returned
            page.wait_for_url("**/admin/scan**", timeout=30000)
            page.get_by_role("button", name=re.compile(r"Sign in as Security Admin", re.I)).click()
            page.get_by_role("button", name=re.compile(r"Confirm Handover & Mark Returned", re.I)).click()
            page.get_by_text(re.compile(r"Case Marked RETURNED", re.I)).wait_for(timeout=20000)

            browser.close()
        print("Playwright full E2E browser flow PASSED!")
    finally:
        stop_proc_tree(frontend_proc)
        stop_proc_tree(backend_proc)
        if db_file.exists():
            try:
                db_file.unlink()
            except Exception:
                pass
        if e2e_dist.exists():
            shutil.rmtree(e2e_dist, ignore_errors=True)


if __name__ == "__main__":
    main()

"""
Playwright End-to-End Test for 3D STL Upload & CAD Pipeline Integration.
"""
import os
import sys
import time
import threading
from pathlib import Path
import trimesh
import uvicorn
from playwright.sync_api import sync_playwright

ARTIFACT_DIR = Path(r"C:\Users\hp\.gemini\antigravity\brain\dc8501c9-7e87-49c1-a466-4ea6b9a8854e")
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

def create_sample_stl(filepath: Path):
    """Creates a distinct 3D mechanical bracket STL file."""
    mesh = trimesh.creation.box(extents=(80.0, 50.0, 10.0))
    mesh.export(str(filepath), file_type="stl")
    print(f"[+] Generated sample 3D STL file at: {filepath}")

import socket
import subprocess

def wait_for_port(host="127.0.0.1", port=8000, timeout=10.0):
    start = time.time()
    while time.time() - start < timeout:
        try:
            with socket.create_connection((host, port), timeout=1.0):
                return True
        except OSError:
            time.sleep(0.2)
    return False

def run_stl_e2e_test():
    # 1. Start server in a subprocess
    cmd = [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"]
    proc = subprocess.Popen(cmd, cwd=str(Path(__file__).parent))
    print("[*] Started FastAPI server in subprocess, waiting for port 8000...")
    if not wait_for_port(port=8000, timeout=12.0):
        proc.kill()
        raise RuntimeError("FastAPI server failed to start within timeout.")
    print("[+] Server is up and listening on 127.0.0.1:8000!")

    stl_path = Path("sample_bracket.stl").resolve()
    create_sample_stl(stl_path)

    try:
        with sync_playwright() as p:
            print("[*] Launching Playwright Chromium...")
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()

            # Handle alert dialogs
            page.on("dialog", lambda dialog: dialog.accept())

            print("[*] Navigating to http://127.0.0.1:8000 ...")
            page.goto("http://127.0.0.1:8000", wait_until="networkidle")

            # Check initial parts count
            initial_count_text = page.locator("#parts-total-count").inner_text()
            print(f"[+] Initial Parts Count: {initial_count_text}")

            # Upload STL file via #stl-file-input
            print(f"[*] Uploading STL file '{stl_path.name}' via #stl-file-input...")
            file_input = page.locator("#stl-file-input")
            file_input.set_input_files(str(stl_path))

            # Wait for upload status confirmation to appear
            print("[*] Waiting for upload status confirmation...")
            status_locator = page.locator("#stl-upload-status")
            status_locator.wait_for(state="visible", timeout=15000)

            # Wait for slicing & extraction to finish and show success message
            page.wait_for_function(
                "() => document.getElementById('stl-upload-status').innerText.includes('Extracted 2D profile') || document.getElementById('stl-upload-status').innerText.includes('Successfully extracted')",
                timeout=15000
            )

            status_text = status_locator.inner_text()
            print(f"[+] Upload Status Message: '{status_text}'")
            assert "sample_bracket" in status_text or "80" in status_text or "Successfully" in status_text

            # Verify parts list container now contains sample_bracket
            parts_container = page.locator("#parts-list-container").inner_text()
            print("[+] Parts List Container Content:")
            print(parts_container)
            assert "sample_bracket" in parts_container, "Expected 'sample_bracket' to appear in parts list"
            assert "80x50mm" in parts_container, "Expected '80x50mm' dimensions in parts list"

            # Verify AppState.parts in browser context
            browser_parts = page.evaluate("() => AppState.parts")
            uploaded_part = next((p for p in browser_parts if p.get("name") == "sample_bracket"), None)
            assert uploaded_part is not None, "AppState.parts should contain 'sample_bracket'"
            print(f"[+] Uploaded Part verified in AppState: {uploaded_part}")
            assert uploaded_part["width"] == 80.0
            assert uploaded_part["height"] == 50.0

            # Capture screenshot of parts inventory with uploaded STL
            screenshot_stl = ARTIFACT_DIR / "stl_upload_success.png"
            page.screenshot(path=str(screenshot_stl))
            print(f"[+] Captured STL upload screenshot: {screenshot_stl}")

            # Run nesting to verify the STL part is nestable
            print("[*] Running nesting with newly imported 3D STL part...")
            page.click("#btn-run-nesting")
            page.wait_for_selector("#btn-run-nesting:not([disabled])", timeout=20000)
            page.wait_for_timeout(1000)

            utilization = page.locator("#metric-utilization").inner_text()
            placed_metric = page.locator("#metric-placed").inner_text()
            print(f"[+] Nesting Completed! Utilization: {utilization}, Parts Placed: {placed_metric}")

            screenshot_nested = ARTIFACT_DIR / "stl_part_nested.png"
            page.screenshot(path=str(screenshot_nested))
            print(f"[+] Captured nested screenshot: {screenshot_nested}")

            browser.close()
            print("\n===========================================================")
            print("ALL 3D STL UPLOAD & CAD PIPELINE PLAYWRIGHT TESTS PASSED!!")
            print("===========================================================")

    finally:
        if proc:
            proc.kill()
        if stl_path.exists():
            try:
                stl_path.unlink()
            except Exception:
                pass

if __name__ == "__main__":
    run_stl_e2e_test()

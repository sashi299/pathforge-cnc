"""
Playwright End-to-End Automated Test for PathForge CNC Nesting OS
Tests:
1. Initial page load and telemetry status
2. Clean Nesting Flow (All parts placed, G-Code unlocked)
3. Safety Gate Interlock Flow (Rejections detected, G-Code export locked)
4. Strict Operator Acknowledgment & Unlock Flow (/acknowledge-rejections)
5. 3D View Mode, Three.js Viewport, Machine Kinematics & Simulation DRO updates
6. Artifact Screenshots generation for visual inspection (including 5_3d_simulation_view.png)
7. Restoring and verifying 2D CAD functionality
"""

import os
import sys
import time
import socket
import subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

# Ensure immediate line-buffered stdout for real-time test logging
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

ARTIFACT_DIR = Path(r"C:\Users\hp\.gemini\antigravity\brain\15a20bfd-fbf0-4cfc-af6e-ecc9782d06d2")
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)


def ensure_server():
    """Ensures backend FastAPI server is running on port 8000; spawns if needed."""
    try:
        with socket.create_connection(("127.0.0.1", 8000), timeout=1.0):
            print("[+] FastAPI server is already running on http://127.0.0.1:8000")
            return None
    except OSError:
        pass

    print("[*] Launching FastAPI backend server (backend.main:app) on port 8000...")
    cmd = [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"]
    proc = subprocess.Popen(cmd, cwd=str(Path(__file__).parent))

    start = time.time()
    while time.time() - start < 15.0:
        try:
            with socket.create_connection(("127.0.0.1", 8000), timeout=1.0):
                print("[+] Server successfully started on http://127.0.0.1:8000!")
                return proc
        except OSError:
            time.sleep(0.3)

    proc.kill()
    raise RuntimeError("FastAPI server failed to start within 15 seconds.")


def run_test():
    server_proc = ensure_server()
    try:
        print("[*] Launching Playwright Chromium...")
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()

            # Handle browser alert dialogs automatically
            dialog_messages = []
            page.on("dialog", lambda dialog: (dialog_messages.append(dialog.message), dialog.accept()))
            page.on("pageerror", lambda err: print(f"[BROWSER PAGE ERROR]: {err}"))

            # -------------------------------------------------------------
            # Step 1: Navigate to Web Application
            # -------------------------------------------------------------
            print("[*] Step 1: Navigating to http://127.0.0.1:8000 ...")
            page.goto("http://127.0.0.1:8000", wait_until="networkidle")

            title = page.title()
            print(f"[+] Page Title: '{title}'")
            assert "PATHFORGE" in title.upper() or "CNC" in title.upper(), f"Unexpected title: {title}"

            # Verify Top Status Badges
            api_badge = page.locator("#badge-api").inner_text()
            print(f"[+] API Status Badge: {api_badge}")
            assert "ONLINE" in api_badge

            screenshot_initial = ARTIFACT_DIR / "1_initial_dashboard.png"
            page.screenshot(path=str(screenshot_initial))
            print(f"[+] Captured initial screenshot: {screenshot_initial}")

            # -------------------------------------------------------------
            # Step 2: Test Clean Nesting Flow ("Fit Demo")
            # -------------------------------------------------------------
            print("\n[*] Step 2: Testing Clean Fit Demo...")
            page.click("button:has-text('Fit Demo')")
            page.wait_for_timeout(500)

            page.click("#btn-run-nesting")
            print("[*] Running Nesting... waiting for completion...")
            
            # Wait until button returns to ready state
            page.wait_for_selector("#btn-run-nesting:not([disabled])", timeout=15000)
            page.wait_for_timeout(1000)

            # Verify metrics
            utilization = page.locator("#metric-utilization").inner_text()
            placed_metric = page.locator("#metric-placed").inner_text()
            print(f"[+] Clean Fit Result: Utilization = {utilization}, Parts = {placed_metric}")

            # Verify Safety Gate is CLEAR and Download is Enabled
            safety_status = page.locator("#safety-status-sub").inner_text()
            print(f"[+] Safety Gate Status: '{safety_status}'")
            assert "NO REJECTIONS" in safety_status.upper() or "SUCCESSFULLY" in safety_status.upper()

            btn_download = page.locator("#btn-download-gcode")
            assert not btn_download.is_disabled(), "G-Code Download button should be ENABLED for clean job"

            screenshot_clean = ARTIFACT_DIR / "2_clean_nesting_placed.png"
            page.screenshot(path=str(screenshot_clean))
            print(f"[+] Captured clean fit screenshot: {screenshot_clean}")

            # -------------------------------------------------------------
            # Step 3: Test Rejection Flow & Safety Gate Interlock ("Rejection Demo")
            # -------------------------------------------------------------
            print("\n[*] Step 3: Testing Rejection Demo (Safety Gate Interlock)...")
            page.click("button:has-text('Rejection Demo')")
            page.wait_for_timeout(500)

            page.click("#btn-run-nesting")
            print("[*] Running Nesting with Oversized Parts...")
            page.wait_for_selector("#btn-run-nesting:not([disabled])", timeout=15000)
            page.wait_for_timeout(1000)

            # Verify Safety Gate is LOCKED
            safety_pill = page.locator("#safety-pill").inner_text()
            safety_sub = page.locator("#safety-status-sub").inner_text()
            print(f"[+] Safety Pill: '{safety_pill}', Sub: '{safety_sub}'")
            assert "LOCKED" in safety_pill.upper()

            # Verify Download is DISABLED
            assert btn_download.is_disabled(), "G-Code Download button MUST be DISABLED when Safety Gate is locked"
            print("[+] Safety Interlock verified: G-Code Download is strictly LOCKED.")

            screenshot_locked = ARTIFACT_DIR / "3_safety_gate_locked.png"
            page.screenshot(path=str(screenshot_locked))
            print(f"[+] Captured locked screenshot: {screenshot_locked}")

            # -------------------------------------------------------------
            # Step 4: Test Operator Acknowledgment & Unlock Flow
            # -------------------------------------------------------------
            print("\n[*] Step 4: Testing Operator Sign-off & Unlock...")
            page.fill("#operator-id", "OP-LEAD-MACHINIST-402")
            page.fill("#operator-reason", "Authorized partial batch for initial qualification")
            page.check("#operator-confirm")

            page.click("#btn-acknowledge")
            page.wait_for_timeout(1500)

            # Verify Safety Gate is now OVERRIDDEN / UNLOCKED
            safety_pill_after = page.locator("#safety-pill").inner_text()
            print(f"[+] Safety Pill After Sign-off: '{safety_pill_after}'")
            assert "OVERRIDDEN" in safety_pill_after.upper() or "UNLOCKED" in safety_pill_after.upper()

            # Verify Download is now ENABLED
            assert not btn_download.is_disabled(), "G-Code Download button MUST be UNLOCKED after acknowledgment"
            print("[+] G-Code Download button successfully UNLOCKED after operator sign-off!")

            screenshot_unlocked = ARTIFACT_DIR / "4_safety_gate_unlocked.png"
            page.screenshot(path=str(screenshot_unlocked))
            print(f"[+] Captured unlocked screenshot: {screenshot_unlocked}")

            # -------------------------------------------------------------
            # Step 5: Test 3D Viewport, Kinematics & Simulation
            # -------------------------------------------------------------
            print("\n[*] Step 5: Testing 3D View Mode, Kinematics & Machine Simulation...")

            # 5a. Switch to 3D View mode by clicking #btn-mode-3d
            print("[*] Clicking #btn-mode-3d to switch to 3D View...")
            page.locator("#btn-mode-3d").click(no_wait_after=True)
            print("[*] Clicked #btn-mode-3d successfully, waiting 1000ms...")
            page.wait_for_timeout(1000)

            # 5b. Verify #three-container is visible and #canvas-container is hidden
            three_container = page.locator("#three-container")
            canvas_container = page.locator("#canvas-container")
            assert three_container.is_visible(), "#three-container must be VISIBLE in 3D mode"
            assert canvas_container.is_hidden(), "#canvas-container must be HIDDEN in 3D mode"
            print("[+] Verified: #three-container is VISIBLE and #canvas-container is HIDDEN.")

            # 5c. Verify the 3D simulation HUD (#sim-hud) is visible
            sim_hud = page.locator("#sim-hud")
            assert sim_hud.is_visible(), "3D Simulation Controls HUD (#sim-hud) must be VISIBLE in 3D mode"
            print("[+] Verified: 3D Simulation Controls HUD (#sim-hud) is VISIBLE.")

            # Record initial DRO coordinates and progress state
            dro_x_0 = page.locator("#dro-x").inner_text().strip()
            dro_y_0 = page.locator("#dro-y").inner_text().strip()
            dro_z_0 = page.locator("#dro-z").inner_text().strip()
            pct_0 = page.locator("#sim-progress-pct").inner_text().strip()
            print(f"[+] Initial DRO State: X={dro_x_0}, Y={dro_y_0}, Z={dro_z_0}, Progress={pct_0}")

            # 5d. Click #btn-sim-play to start 3D machine simulation, wait 2 seconds
            print("[*] Clicking #btn-sim-play to start 3D machine simulation...")
            page.locator("#btn-sim-play").click(no_wait_after=True)

            # Verify simulation status pill turns to RUNNING
            sim_pill = page.locator("#sim-status-pill").inner_text()
            print(f"[+] Simulation Status Pill: '{sim_pill}'")
            assert "RUNNING" in sim_pill.upper(), f"Expected RUNNING status, got {sim_pill}"

            # Wait 2 seconds for toolhead kinematics motion
            print("[*] Waiting 2 seconds for machine toolhead kinematics to run...")
            page.wait_for_timeout(2000)

            # 5e. Verify the DRO coordinates (#dro-x, #dro-y, #dro-z) and progress bar update!
            dro_x_1 = page.locator("#dro-x").inner_text().strip()
            dro_y_1 = page.locator("#dro-y").inner_text().strip()
            dro_z_1 = page.locator("#dro-z").inner_text().strip()
            pct_1 = page.locator("#sim-progress-pct").inner_text().strip()
            bar_style_1 = page.locator("#sim-progress-bar").get_attribute("style") or ""
            print(f"[+] Active DRO after 2s: X={dro_x_1}, Y={dro_y_1}, Z={dro_z_1}, Progress={pct_1} ({bar_style_1})")

            # Verify coordinates moved from initial position
            dro_moved = (dro_x_1 != dro_x_0) or (dro_y_1 != dro_y_0) or (dro_z_1 != dro_z_0)
            print(f"[+] DRO Coordinates Changed: {dro_moved} (Initial: X={dro_x_0}, Y={dro_y_0}, Z={dro_z_0} -> Now: X={dro_x_1}, Y={dro_y_1}, Z={dro_z_1})")
            assert dro_moved, f"DRO coordinates did not update during simulation! Before: ({dro_x_0}, {dro_y_0}, {dro_z_0}), After: ({dro_x_1}, {dro_y_1}, {dro_z_1})"

            # Verify progress bar updated
            progress_advanced = (pct_1 != "0%") or ("width: 0%" not in bar_style_1 and "width:" in bar_style_1)
            print(f"[+] Progress Bar Advanced: {progress_advanced} (Text: {pct_1}, Style: {bar_style_1})")
            assert progress_advanced, f"Simulation progress bar did not advance! Text: {pct_1}, Style: {bar_style_1}"

            # 5f. Capture a screenshot of the 3D Simulation Viewport in artifact directory (5_3d_simulation_view.png)
            screenshot_3d = ARTIFACT_DIR / "5_3d_simulation_view.png"
            page.screenshot(path=str(screenshot_3d))
            print(f"[+] Captured 3D Simulation Viewport screenshot: {screenshot_3d}")
            assert screenshot_3d.exists() and screenshot_3d.stat().st_size > 0, "Screenshot 5_3d_simulation_view.png missing or empty!"

            # 5g. Switch back to 2D view and confirm 2D CAD is still functional
            print("\n[*] Switching back to 2D CAD View...")
            page.locator("#btn-mode-2d").click(no_wait_after=True)
            page.wait_for_timeout(800)

            assert canvas_container.is_visible(), "#canvas-container must be VISIBLE after switching back to 2D"
            assert three_container.is_hidden(), "#three-container must be HIDDEN in 2D mode"
            assert sim_hud.is_hidden(), "#sim-hud must be HIDDEN in 2D mode"

            # Confirm 2D CAD canvas and Paper.js project state
            cad_status = page.evaluate("""() => {
                const canvas = document.getElementById('cad-canvas');
                const hasPaper = typeof paper !== 'undefined' && !!paper.project;
                const layerCount = hasPaper && paper.project.activeLayer ? paper.project.activeLayer.children.length : 0;
                return {
                    canvasVisible: canvas && canvas.offsetWidth > 0 && canvas.offsetHeight > 0,
                    hasPaper: hasPaper,
                    layerCount: layerCount
                };
            }""")
            print(f"[+] 2D CAD Functionality Status: {cad_status}")
            assert cad_status["canvasVisible"], "2D CAD Canvas should be visible and sized properly"
            assert cad_status["hasPaper"], "Paper.js CAD engine should remain active"
            assert cad_status["layerCount"] > 0, "2D CAD should maintain rendered sheet and nested part geometry"
            print("[+] 2D CAD view successfully restored and verified fully functional!")

            # -------------------------------------------------------------
            # Step 6: Test True 3D Lord Ganesh Relief Carving & Toolpath Generation
            # -------------------------------------------------------------
            print("\n[*] Step 6: Testing True 3D Ganesh Relief Carving Flow...")
            page.locator("#top-btn-ganesh").click(no_wait_after=True)

            # Wait for 3D Relief generation to finish
            print("[*] Generating 3D Surface Relief Toolpaths for Lord Ganesh...")
            page.wait_for_selector("#relief-status-banner:has-text('3D Ganesh Carve Ready')", timeout=25000)
            page.wait_for_timeout(2500)

            # Check view mode is automatically switched to 3D
            assert three_container.is_visible(), "#three-container must be VISIBLE after loading 3D Ganesh relief"
            print("[+] Verified: Viewport switched to 3D View for Ganesh Relief.")

            # Verify Three.js 3D Relief Mesh exists
            has_relief_mesh = page.evaluate("() => typeof AppState !== 'undefined' && AppState.three && !!AppState.three.reliefMesh")
            print(f"[+] 3D Relief Mesh Rendered in Three.js Scene: {has_relief_mesh}")
            assert has_relief_mesh, "AppState.three.reliefMesh must exist in the Three.js scene!"

            # Verify G-Code Terminal contains 3D XYZ carving moves
            gcode_text = page.locator("#gcode-preview-terminal").inner_text()
            assert ("True 3D Relief Surface Carving" in gcode_text or "FreeCAD CAM" in gcode_text), "G-Code must be true 3D surface carving"
            assert "Z" in gcode_text, "G-Code must contain 3D Z depth height moves"
            print("[+] Verified: 3D Relief G-Code contains XYZ spatial contour milling commands (FreeCAD CAM).")

            # Let simulation run for 3 seconds over the Ganesh contours
            print("[*] Observing 3D Spindle simulation carving the Lord Ganesh idol...")
            page.wait_for_timeout(3000)

            ganesh_dro_x = page.locator("#dro-x").inner_text().strip()
            ganesh_dro_y = page.locator("#dro-y").inner_text().strip()
            ganesh_dro_z = page.locator("#dro-z").inner_text().strip()
            print(f"[+] Active 3D DRO while Carving Ganesh: X={ganesh_dro_x}, Y={ganesh_dro_y}, Z={ganesh_dro_z}")

            # Capture screenshot of 3D Lord Ganesh Relief Carving
            screenshot_ganesh = ARTIFACT_DIR / "6_3d_ganesh_relief_carving.png"
            page.screenshot(path=str(screenshot_ganesh))
            print(f"[+] Captured 3D Ganesh Relief Carving screenshot: {screenshot_ganesh}")
            assert screenshot_ganesh.exists() and screenshot_ganesh.stat().st_size > 0

            browser.close()
            print("\n=======================================================")
            print("ALL PLAYWRIGHT END-TO-END TESTS PASSED SUCCESSFULLY!")
            print("=======================================================")

    finally:
        if server_proc:
            print("[*] Cleaning up background server process...")
            server_proc.terminate()
            try:
                server_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server_proc.kill()


if __name__ == "__main__":
    run_test()

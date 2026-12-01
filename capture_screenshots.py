"""
Captures real screenshots of the running Smart Kitchen Shopping List web application
using headless Chrome.
"""

import os
import sys
import time
import subprocess
import threading
import tempfile
import urllib.request

# Directory for screenshots
SCREENSHOT_DIR = os.path.join(os.path.abspath('.'), 'report_assets', 'screenshots')
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
TEMP_PROFILE = os.path.join(tempfile.gettempdir(), 'chrome_scr_profile')
os.makedirs(TEMP_PROFILE, exist_ok=True)

def run_flask():
    from web_simulator import app
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)

def capture(url, output_filename, window_size="1280,820", wait_sec=1.5):
    out_path = os.path.join(SCREENSHOT_DIR, output_filename)
    cmd = [
        CHROME_PATH,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        f"--user-data-dir={TEMP_PROFILE}",
        f"--window-size={window_size}",
        f"--screenshot={out_path}",
    ]
    # Add virtual time budget if needed to let JS fetch data
    if wait_sec > 0:
        cmd.append(f"--virtual-time-budget={int(wait_sec * 1000)}")
    cmd.append(url)

    print(f"Capturing: {url} -> {output_filename} ...")
    subprocess.run(cmd, capture_output=True, timeout=20)
    if os.path.exists(out_path):
        size = os.path.getsize(out_path)
        print(f"  [OK] Saved {output_filename} ({size:,} bytes)")
        return True
    else:
        print(f"  [FAIL] Could not capture {output_filename}")
        return False

def main():
    print("Starting background Flask server...")
    t = threading.Thread(target=run_flask, daemon=True)
    t.start()

    # Wait until reachable
    for _ in range(10):
        try:
            with urllib.request.urlopen("http://127.0.0.1:5000/login", timeout=1) as resp:
                if resp.status == 200:
                    print("Flask server is live and responding!")
                    break
        except Exception:
            time.sleep(0.5)

    base = "http://127.0.0.1:5000"

    # Capture pages
    capture(f"{base}/login", "01_login_page.png", window_size="1280,800", wait_sec=1.0)
    capture(f"{base}/register", "02_register_page.png", window_size="1280,800", wait_sec=1.0)
    capture(f"{base}/forgot-password", "03_forgot_password.png", window_size="1280,750", wait_sec=1.0)
    capture(f"{base}/?demo_auth=arnav#tab-inventory", "04_inventory_dashboard.png", window_size="1300,900", wait_sec=2.0)
    capture(f"{base}/?demo_auth=arnav#tab-shopping", "05_shopping_list.png", window_size="1300,850", wait_sec=2.0)
    capture(f"{base}/?demo_auth=arnav#tab-reminders", "06_custom_reminders.png", window_size="1300,850", wait_sec=2.0)
    capture(f"{base}/?demo_auth=arnav#tab-telegram", "07_telegram_simulator.png", window_size="1300,900", wait_sec=2.0)
    capture(f"{base}/?demo_auth=arnav#tab-verification", "08_test_runner.png", window_size="1300,900", wait_sec=2.0)
    capture(f"{base}/non-existent-page", "09_custom_404.png", window_size="1280,750", wait_sec=1.0)
    capture(f"{base}/privacy", "10_privacy_policy.png", window_size="1280,850", wait_sec=1.0)
    capture(f"{base}/?demo_auth=arnav#tab-inventory", "11_mobile_dashboard.png", window_size="412,890", wait_sec=2.0)

    print("\nAll screenshot tasks finished!")

if __name__ == "__main__":
    main()


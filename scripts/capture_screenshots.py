"""Capture UI screenshots with a real browser (owner: Tarun).

    pip install playwright        # uses the installed Microsoft Edge/Chrome, no download needed
    python scripts/capture_screenshots.py [--browser msedge|chrome] [--prefix local]

On Prayogshala, take the screenshots by hand from the proxy URL (the guide says to capture them) and name them
prayogshala_*.png in evidence/screenshots/. The report builder picks those up automatically.
"""
import argparse
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

from app import create_app  # noqa: E402

PORT = 5188


def chat(page, text, wait_for=None):
    page.fill("#message", text)
    page.click("#send")
    page.wait_for_function("document.querySelector('#send').disabled === false")
    page.wait_for_timeout(250)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--browser", default="msedge")
    parser.add_argument("--prefix", default="local")
    args = parser.parse_args()
    out = ROOT / "evidence" / "screenshots"
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        app = create_app({"INTERPRETER": "demo", "BATCH_DATA_FILE": str(Path(folder) / "records.json")})
        server = make_server("127.0.0.1", PORT, app)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        with sync_playwright() as p:
            browser = p.chromium.launch(channel=args.browser)
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.goto(f"http://127.0.0.1:{PORT}/")
            page.wait_for_selector("#batches tr")
            page.screenshot(path=out / f"{args.prefix}_01_start.png")
            for text in ["Register T101, 100% cotton, 50 kg.", "Can I mix T101 with T102?", "Can I mix it with T103?"]:
                chat(page, text)
            page.screenshot(path=out / f"{args.prefix}_02_register_blocked_and_context.png")
            chat(page, "Create an output lot from those two.")
            page.screenshot(path=out / f"{args.prefix}_03_pending_approval.png")
            page.click("button.ok")
            page.wait_for_function("document.querySelector('#send').disabled === false")
            page.wait_for_timeout(300)
            chat(page, "Where did that lot come from?")
            page.screenshot(path=out / f"{args.prefix}_04_simulated_lot_and_trace.png")
            for text in ["Hold T102 because the inspection is incomplete.", "Why is T102 on hold?", "Register T101, 50 kg.", "Please order 500 kg of cotton"]:
                chat(page, text)
            page.screenshot(path=out / f"{args.prefix}_05_hold_explain_and_errors.png")
            browser.close()
        server.shutdown()
    print("Screenshots saved to", out)


if __name__ == "__main__":
    main()

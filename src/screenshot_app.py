"""One-off script: drives the running Streamlit app with Playwright to verify
the golden path works and to capture screenshots for the report.
"""
import os
import sys
import time

from playwright.sync_api import sync_playwright

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "outputs", "screenshots")
os.makedirs(OUTPUT_DIR, exist_ok=True)

FAKE_LIKE_TITLE = "You wont believe what doctors don't want you to know!!!"
FAKE_LIKE_BODY = (
    "Share this before its DELETED by the mainstream media!!! Experts are SHOCKED "
    "by this one incredible secret that the government has hidden from you for decades. "
    "Wake up people, do your own research and stop trusting the fake news corporations. "
    "This changes everything we thought we knew, and nobody is talking about it. "
    "Forward this to everyone you know before its too late!!!"
)

REAL_LIKE_TITLE = "Senate committee advances infrastructure funding bill"
REAL_LIKE_BODY = (
    "WASHINGTON (Reuters) - The Senate Appropriations Committee on Tuesday approved a "
    "bill allocating additional funding for road and bridge repairs across several "
    "states, according to a committee statement. The bill, which passed by a vote of "
    "18 to 12, will now move to the full Senate for consideration. Committee chair said "
    "the funding was needed to address a backlog of infrastructure projects identified "
    "in a Department of Transportation report released earlier this year."
)


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            executable_path="/root/.cache/ms-playwright/chromium-1248/chrome-linux64/chrome",
        )
        page = browser.new_page(viewport={"width": 1400, "height": 2600})
        page.goto("http://localhost:8501", wait_until="networkidle", timeout=30000)
        page.wait_for_timeout(2000)

        page.screenshot(path=os.path.join(OUTPUT_DIR, "01_landing_page.png"), full_page=True)
        print("Captured landing page")

        # --- Fake-like article ---
        page.get_by_label("Headline (optional)").fill(FAKE_LIKE_TITLE)
        page.get_by_placeholder("Paste the full text of a news article here...").fill(FAKE_LIKE_BODY)
        page.get_by_role("button", name="Analyze").click()
        page.wait_for_timeout(4000)
        page.screenshot(path=os.path.join(OUTPUT_DIR, "02_fake_prediction.png"), full_page=True)
        fake_label_visible = page.get_by_text("Prediction:").is_visible()
        print(f"Fake-like article analyzed, prediction panel visible: {fake_label_visible}")

        # --- Real-like article ---
        page.get_by_label("Headline (optional)").fill(REAL_LIKE_TITLE)
        page.get_by_placeholder("Paste the full text of a news article here...").fill(REAL_LIKE_BODY)
        page.get_by_role("button", name="Analyze").click()
        page.wait_for_timeout(4000)
        page.screenshot(path=os.path.join(OUTPUT_DIR, "03_real_prediction.png"), full_page=True)
        print("Real-like article analyzed")

        # --- Expand limitations section ---
        page.get_by_text("About this system and its limitations").click()
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(OUTPUT_DIR, "04_limitations_expanded.png"), full_page=True)
        print("Limitations section captured")

        browser.close()


if __name__ == "__main__":
    run()
    print("All screenshots saved to", OUTPUT_DIR)

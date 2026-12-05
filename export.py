"""Export the built page as a dated PNG and a single-page PDF for the record.

    uv run --with playwright python export.py OUT_DIR "Checkmate After Dark dashboard export 2026-12-05"

Needs Playwright's Chromium (`playwright install chromium` once).
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parent / "site" / "index.html"
WIDTH = 1280  # desktop layout, the page's target device


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    out, stem = Path(sys.argv[1]), sys.argv[2]
    if not SITE.exists():
        sys.exit(f"{SITE} not found: run python3 build.py figures/ first")
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": WIDTH, "height": 900})
        page.goto(SITE.as_uri())
        page.wait_for_load_state("networkidle")
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(2500)  # let Plotly finish drawing
        charts = page.evaluate("document.querySelectorAll('.js-plotly-plot').length")
        print("charts drawn:", charts)
        page.screenshot(path=str(out / f"{stem}.png"), full_page=True)
        height = page.evaluate("document.documentElement.scrollHeight")
        page.emulate_media(media="screen")  # the on-screen look, not the print styles
        page.pdf(path=str(out / f"{stem}.pdf"), width=f"{WIDTH}px", height=f"{height + 2}px",
                 print_background=True, page_ranges="1")
        browser.close()


if __name__ == "__main__":
    main()

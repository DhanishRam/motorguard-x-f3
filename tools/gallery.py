"""Capture the two local F3 viewers in a clean browser test context."""
import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BOARDS = [
    ("S1", "Single phase", "J24", "IN_FLOW"),
    ("T3", "Three phase", "J5", "SEC_I1"),
    ("RX", "Receiver", "J5", "UPS_SDA"),
]


def capture(out):
    out.mkdir(parents=True, exist_ok=True)
    errors = []
    with sync_playwright() as engine:
        browser = engine.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000},
                                device_scale_factor=2, offline=True)
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.set_default_timeout(5000)

        def click(name):
            page.get_by_role("button", name=name, exact=True).click()

        page.goto((ROOT / "Dashboard.html").as_uri())
        for board, title, _, _ in BOARDS:
            click(f"{board} · {title}")
            for view, button in [("assembly", "Show top routing"), ("top", "Show 3D view")]:
                if not page.locator("figcaption").inner_text().startswith(board):
                    raise ValueError(f"Wrong dashboard board for {board}")
                page.locator("figure").screenshot(path=out / f"{board}-{view}.png")
                click(button)
        for tab in ["Review", "Assembly", "Power", "Receiver"]:
            click(tab)
            if tab == "Assembly":
                page.locator("img").evaluate("img => img.decode()")
            if tab == "Receiver":
                page.select_option("#condition", "Offline")
                page.set_viewport_size({"width": 1440, "height": 640})
            page.screenshot(path=out / f"{tab.lower()}.png", full_page=True)
        page.goto((ROOT / "Board-explorer.html").as_uri())
        page.locator("#traces").check()
        for board, _, ref, expected in BOARDS:
            page.locator(f'[data-id="{board}"]').click()
            page.select_option("#parts", ref)
            if (page.inner_text("#type") != f"MGX-{board}-F3"
                    or expected not in page.inner_text("#info")):
                raise ValueError(f"Wrong pin map for {board} {ref}")
            page.screenshot(path=out / f"{board}-explorer.png", full_page=True)
        browser.close()
    if errors:
        raise RuntimeError(errors)
    print("Captured three boards, nine PCB views and four dashboard screens")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Use a directory outside the verified tree")
    capture(parser.parse_args().output)

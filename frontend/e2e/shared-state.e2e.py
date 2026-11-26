"""Browser end-to-end test of the full stack.

Real Next.js UI + CopilotKit runtime + FastAPI/Pydantic AI backend + AG-UI.
Only Gemini is replaced (backend/tests/e2e/fake_agent_server.py), so this
checks the real streaming and shared-state plumbing without an API key.

Prereqs:  backend fake server on :8000, `next start` (or dev) on :3000.
Run:      python e2e/shared-state.e2e.py [--shots DIR]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from playwright.sync_api import Page, expect, sync_playwright

URL = "http://localhost:3000"
results: list[tuple[str, bool, str]] = []


def check(name: str, fn) -> None:
    try:
        fn()
        results.append((name, True, ""))
        print(f"PASS  {name}")
    except Exception as exc:  # noqa: BLE001
        results.append((name, False, str(exc).splitlines()[0][:300]))
        print(f"FAIL  {name}: {str(exc).splitlines()[0][:300]}")


def send(page: Page, text: str) -> None:
    box = page.locator("textarea").first
    box.click()
    box.fill(text)
    box.press("Enter")


def wait_idle(page: Page) -> None:
    expect(page.get_by_text("Ready", exact=True)).to_be_visible(timeout=20_000)


def main(shots: Path | None) -> int:
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1400, "height": 900})
        page.goto(URL)
        wait_idle(page)
        voice = page.locator("#brief-brand_voice")

        def empty_state():
            expect(page.get_by_text("Brand Intelligence Assistant").first).to_be_visible()
            expect(page.get_by_text("Define my brand voice")).to_be_visible()  # starter suggestion
            expect(page.get_by_text("0/11 fields")).to_be_visible()

        check("loads with onboarding, starters and empty brief", empty_state)
        if shots:
            page.screenshot(path=str(shots / "01-empty.png"))

        def agent_updates_ui():
            send(page, "Our brand voice should be friendly and professional.")
            expect(voice).to_have_value("Friendly and professional", timeout=20_000)
            expect(page.locator('[data-tool="update_brand_voice"]').last).to_be_visible()
            expect(page.get_by_text("I've updated the Brand Brief.")).to_be_visible()
            wait_idle(page)

        check("Scenario 1: agent update appears in the panel without reload", agent_updates_ui)
        if shots:
            page.screenshot(path=str(shots / "02-agent-update.png"))

        def manual_edit_then_agent_partial_update():
            voice.fill("Minimal and premium")
            voice.press("Enter")
            markets = page.locator("#brief-target_markets")
            markets.fill("India")
            markets.press("Enter")
            expect(page.get_by_text("India", exact=True)).to_be_visible()
            send(page, "We also want to launch in the UK.")
            expect(page.get_by_text("United Kingdom", exact=True)).to_be_visible(timeout=20_000)
            wait_idle(page)
            expect(page.get_by_text("India", exact=True)).to_be_visible()
            expect(voice).to_have_value("Minimal and premium")

        check("Scenarios 2 + 4: agent builds on manual edits and leaves other fields alone", manual_edit_then_agent_partial_update)

        def agent_reads_manual_value():
            send(page, "Write a product introduction.")
            expect(page.get_by_text("written in a Minimal and premium voice.")).to_be_visible(timeout=20_000)
            wait_idle(page)

        check("Scenario 3: copy uses the latest manually edited voice", agent_reads_manual_value)
        if shots:
            page.screenshot(path=str(shots / "03-copy-from-latest-state.png"))

        def reload_keeps_state():
            page.reload()
            wait_idle(page)
            expect(voice).to_have_value("Minimal and premium")
            expect(page.get_by_text("United Kingdom", exact=True)).to_be_visible()
            expect(page.get_by_text("2/11 fields")).to_be_visible()  # voice + markets

        check("Reload restores the same brief", reload_keeps_state)

        def error_is_handled():
            send(page, "Trigger a rate limit please")
            expect(page.locator("[data-error-banner]")).to_contain_text("rate limit", timeout=20_000)
            wait_idle(page)
            send(page, "Hello again")
            expect(page.get_by_text("How should your brand sound?").last).to_be_visible(timeout=20_000)
            expect(page.locator("[data-error-banner]")).to_have_count(0)  # a new run clears the error

        check("Provider error shows a friendly banner and the chat recovers", error_is_handled)
        if shots:
            page.screenshot(path=str(shots / "04-recovered-after-error.png"))

        # Same browser profile (same localStorage), phone-sized viewport.
        mobile = page
        mobile.set_viewport_size({"width": 390, "height": 844})
        mobile.reload()
        wait_idle(mobile)

        def mobile_layout():
            expect(mobile.get_by_role("button", name="Chat")).to_be_visible()
            if shots:
                mobile.screenshot(path=str(shots / "05-mobile-chat.png"))
            mobile.get_by_role("button", name="Brief", exact=False).click()
            expect(mobile.locator("#brief-brand_voice")).to_have_value("Minimal and premium")
            if shots:
                mobile.screenshot(path=str(shots / "06-mobile-brief.png"))

        check("Mobile layout switches between chat and brief", mobile_layout)
        browser.close()

    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", type=Path, default=None)
    a = ap.parse_args()
    if a.shots:
        a.shots.mkdir(parents=True, exist_ok=True)
    sys.exit(main(a.shots))

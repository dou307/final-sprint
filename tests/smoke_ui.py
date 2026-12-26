#!/usr/bin/env python3
"""
Real Chrome E2E & Visual Screenshot QA for Final Sprint Command Center.
Starts an ephemeral loopback companion server (does NOT touch port 8768 if running),
verifies zero console/page errors, zero horizontal overflow on 1440px desktop & 390px mobile,
exercises all 4 views, interactive controls, Markdown preview drawer, and private exam hydration,
then saves desktop light/dark & mobile screenshots to _work/qa/ for visual inspection.
"""
from __future__ import annotations

import json
import os
import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import serve  # noqa: E402

QA_DIR = ROOT / "_work" / "qa"
QA_DIR.mkdir(parents=True, exist_ok=True)


def run_qa() -> int:
    dist_dir = ROOT / "dist"
    assert (dist_dir / "index.html").exists(), "Run scripts/build.py before smoke_ui.py"

    # Spin up temporary companion server on an ephemeral loopback port
    server = ThreadingHTTPServer(("127.0.0.1", 0), serve.make_handler(dist_dir, 0, quiet=True))
    port = server.server_address[1]
    # Rebind handler with exact ephemeral port in allowed_origins
    server.RequestHandlerClass = serve.make_handler(dist_dir, port, quiet=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    base_url = f"http://127.0.0.1:{port}/"
    console_errors: list[str] = []
    page_errors: list[str] = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()
            page.set_default_timeout(8000)

            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)

            # Point companion to ephemeral port before app init
            page.add_init_script(f"localStorage.setItem('final-sprint-companion-url', 'http://127.0.0.1:{port}'); localStorage.setItem('final-sprint-theme', 'light');")

            def assert_no_overflow(label: str) -> None:
                metrics = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert metrics["sw"] <= metrics["iw"], f"Horizontal overflow on {label}: {metrics}"

            # 1. Desktop Light - Today View
            page.goto(base_url, wait_until="networkidle")
            page.wait_for_selector(".task-card")
            assert page.locator("#drawer").is_hidden(), "Drawer MUST be hidden initially!"
            assert "本机已连" in page.locator("#companionPill").inner_text(), "Companion should connect!"
            assert_no_overflow("desktop-light-today")
            page.screenshot(path=str(QA_DIR / "01_desktop_light_today.png"), full_page=False)

            # Verify Daily Detailed MD Plan preview button works when companion connected
            if page.locator("#previewDailyPlan").is_visible():
                page.locator("#previewDailyPlan").click()
                page.wait_for_selector("#drawer:not([hidden]) .markdown-preview h1")
                assert "Day 01" in page.locator("#drawer .markdown-preview").inner_text()
                page.screenshot(path=str(QA_DIR / "02_desktop_drawer.png"), full_page=False)
                page.locator("[data-close-drawer]").click()
                assert page.locator("#drawer").is_hidden()

            # Verify checkbox toggle works ONCE (no double-firing!)
            first_cb = page.locator(".task-card input[type='checkbox']").first
            assert not first_cb.is_checked()
            first_cb.click()
            assert page.locator(".task-card input[type='checkbox']").first.is_checked(), "Checkbox must stay checked!"
            assert "1/" in page.locator(".progress-numbers strong").first.inner_text()

            # Verify postpone + undo
            initial_count = page.locator(".task-card").count()
            page.locator(".task-card [data-action='postpone']").first.click()
            assert page.locator(".task-card").count() == initial_count - 1, "Postpone should move task out of today"
            page.locator(".toast button").click()  # Undo!
            assert page.locator(".task-card").count() == initial_count, "Undo should restore task"

            # Verify backlog move & restore-today
            page.locator(".task-card [data-action='backlog']").first.click()
            page.wait_for_selector("details.slot summary")
            assert "机动池" in page.locator("details.slot summary").inner_text()
            page.locator("details.slot [data-action='restore-today']").first.click()
            assert page.locator(".task-card").count() == initial_count

            # Verify Markdown Preview Drawer from task chip
            page.locator(".task-card [data-action='preview']").first.click()
            page.wait_for_selector("#drawer:not([hidden]) .markdown-preview h1, #drawer:not([hidden]) .markdown-preview h2")
            page.locator("[data-close-drawer]").click()
            assert page.locator("#drawer").is_hidden()

            # 2. Desktop Light - Overview (verify 6 exams + private room hydration!)
            page.locator(".side-nav a[data-view-link='overview']").click()
            page.wait_for_selector(".exam-card")
            assert page.locator(".exam-card").count() == 6, "Must show exactly 6 exams"
            priv_path = ROOT / "local" / "private-exams.json"
            if priv_path.exists():
                priv = json.loads(priv_path.read_text(encoding="utf-8"))
                expected_loc = priv.get("exams", {}).get("cv", {}).get("location")
                if expected_loc:
                    assert expected_loc in page.locator("#examGrid").inner_text(), "Private room should hydrate from localhost companion"
            assert_no_overflow("desktop-light-overview")
            page.screenshot(path=str(QA_DIR / "03_desktop_light_overview.png"), full_page=False)

            # 3. Desktop Light - Subjects
            page.locator(".side-nav a[data-view-link='subjects']").click()
            page.wait_for_selector(".subject-hero")
            assert page.locator("#subjectTabs button").count() == 7
            assert_no_overflow("desktop-light-subjects")
            page.screenshot(path=str(QA_DIR / "04_desktop_light_subjects.png"), full_page=False)

            # 4. Desktop Dark - Today & Sync
            page.locator("#themeToggle").click()
            page.locator(".side-nav a[data-view-link='today']").click()
            page.wait_for_selector("html[data-theme='dark']")
            assert_no_overflow("desktop-dark-today")
            page.screenshot(path=str(QA_DIR / "05_desktop_dark_today.png"), full_page=False)

            page.locator(".side-nav a[data-view-link='sync']").click()
            page.wait_for_selector("#downloadPrivateIcs")
            assert_no_overflow("desktop-dark-sync")
            page.screenshot(path=str(QA_DIR / "06_desktop_dark_sync.png"), full_page=False)

            # 5. Mobile 390x844 Light & Dark
            mob_ctx = browser.new_context(viewport={"width": 390, "height": 844})
            mob = mob_ctx.new_page()
            mob.set_default_timeout(8000)
            mob.on("pageerror", lambda err: page_errors.append(str(err)))
            mob.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            mob.add_init_script(f"localStorage.setItem('final-sprint-companion-url', 'http://127.0.0.1:{port}'); localStorage.setItem('final-sprint-theme', 'light');")

            mob.goto(base_url, wait_until="networkidle")
            mob.wait_for_selector(".task-card")
            for vname in ["today", "overview", "subjects", "sync"]:
                mob.locator(f".bottom-nav a[data-view-link='{vname}']").click()
                mob.wait_for_timeout(120)
                metrics = mob.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert metrics["sw"] <= metrics["iw"], f"Mobile 390px overflow on {vname}: {metrics}"
                if vname in ("today", "overview"):
                    mob.screenshot(path=str(QA_DIR / f"07_mobile_390_{vname}.png"), full_page=False)

            mob.locator("#mobileThemeToggle").click()
            mob.locator(".bottom-nav a[data-view-link='today']").click()
            mob.wait_for_timeout(100)
            mob.screenshot(path=str(QA_DIR / "08_mobile_390_dark_today.png"), full_page=False)

            browser.close()
    finally:
        server.shutdown()
        server.server_close()

    assert not page_errors, f"Page errors detected: {page_errors}"
    assert not console_errors, f"Console errors detected: {console_errors}"
    print("OK: All Chrome E2E assertions & 8 screenshots passed (0 page errors, 0 console errors, 0 overflow).")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_qa())

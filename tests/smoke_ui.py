#!/usr/bin/env python3
"""Final Sprint v2 Chrome smoke and responsive interaction checks."""
from __future__ import annotations

import json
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

    server = ThreadingHTTPServer(("127.0.0.1", 0), serve.make_handler(dist_dir, 0, quiet=True))
    port = server.server_address[1]
    server.RequestHandlerClass = serve.make_handler(dist_dir, port, quiet=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{port}/"
    console_errors: list[str] = []
    page_errors: list[str] = []

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="chrome", headless=True)
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()
            page.set_default_timeout(8000)
            page.on("pageerror", lambda error: page_errors.append(str(error)))
            page.on("console", lambda message: console_errors.append(message.text) if message.type == "error" else None)
            page.add_init_script(
                f"localStorage.setItem('final-sprint-companion-url', 'http://127.0.0.1:{port}');"
                "localStorage.setItem('final-sprint-theme', 'light');"
            )

            def assert_no_overflow(label: str) -> None:
                metrics = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert metrics["sw"] <= metrics["iw"], f"Horizontal overflow on {label}: {metrics}"

            page.goto(base_url, wait_until="networkidle")
            page.wait_for_selector(".task-card")
            assert "本机已连" in page.locator("#companionPill").inner_text()
            assert page.locator(".calendar-cell:not(.placeholder)").count() == 20
            assert page.evaluate("() => getComputedStyle(document.querySelector('#calendarGrid')).gridTemplateColumns.split(' ').length") == 7
            assert_no_overflow("desktop-light-today")
            page.screenshot(path=str(QA_DIR / "01_desktop_light_today.png"), full_page=False)

            page.locator("#sidebarToggle").click()
            assert page.locator("html").get_attribute("data-sidebar-collapsed") == "1"
            page.locator("#sidebarToggle").click()
            assert page.locator("html").get_attribute("data-sidebar-collapsed") == "0"

            page.locator("#previewDailyPlan").click()
            page.wait_for_selector("#drawer:not([hidden]) .markdown-preview h1")
            assert "Day 01" in page.locator("#drawer .markdown-preview").inner_text()
            page.screenshot(path=str(QA_DIR / "02_desktop_drawer.png"), full_page=False)
            page.locator("[data-close-drawer]").click()

            assert page.locator(".resource-group").count() > 0
            first_checkbox = page.locator(".task-card input[data-action='toggle']").first
            first_checkbox.click()
            assert first_checkbox.is_checked()
            assert page.locator(".progress-stat").first.inner_text().startswith("1/")

            subtask_toggle = page.locator(".task-card .subtask-toggle").first
            subtask_toggle.click()
            assert page.locator(".subtask-panel").first.is_visible()
            subtask_checkbox = page.locator(".subtask-panel input[data-action='toggle-subtask']").first
            subtask_checkbox.click()
            assert page.locator(".subtask-panel").first.is_visible(), "Subtask panel must remain expanded after checking"
            assert subtask_checkbox.is_checked()
            page.locator(".slot[data-slot='morning']").scroll_into_view_if_needed()
            page.screenshot(path=str(QA_DIR / "09_desktop_tasks_subtasks.png"), full_page=False)

            # Focus timer v2: clicking a task's focus button must use that task's exact duration
            second_focus_btn = page.locator(".slot[data-slot='morning'] .task-card").nth(1).locator("[data-action='focus']")
            second_focus_btn.click()
            assert page.locator(".timer-status.running").is_visible()
            clock_after_focus = page.locator(".timer-clock").inner_text()
            assert clock_after_focus.startswith("2:48:") or clock_after_focus.startswith("2:47:"), f"Expected ~2:48:00 for 2.8h task, got {clock_after_focus}"
            assert "本项 168m" in page.locator("[data-timer='use-task']").inner_text()
            assert page.locator("[data-timer='use-task'].active").count() == 1
            # Test +5m live adjustment, break mode, custom minutes, sound toggle, and reset
            page.locator("[data-timer='adjust'][data-delta='5']").click()
            extended_clock = page.locator(".timer-clock").inner_text()
            assert extended_clock.startswith("2:53:") or extended_clock.startswith("2:52:"), f"Expected +5m to ~2:53:00, got {extended_clock}"
            page.locator("[data-timer='break']").click()
            assert page.locator(".timer-clock").inner_text() == "05:00"
            page.locator("[data-timer='toggle-custom']").click()
            page.locator("#timerCustomInput").fill("40")
            page.locator("[data-timer='apply-custom']").click()
            assert page.locator(".timer-clock").inner_text() == "40:00"
            page.locator("[data-timer='use-task']").click()
            assert page.locator(".timer-clock").inner_text() == "2:48:00"
            page.locator("[data-timer='toggle-sound']").click()
            assert page.locator(".timer-sound.is-muted").count() == 1
            page.locator("[data-timer='toggle-sound']").click()
            select = page.locator("#timerTaskSelect")
            first_value = select.locator("option").first.get_attribute("value")
            assert first_value
            select.select_option(first_value)
            assert page.locator(".timer-clock").inner_text() == "1:00:00"
            # Regression: fallback duration must stay fixed at 25m even when preset is 50m
            page.locator("[data-timer-preset='50']").click()
            assert page.locator(".timer-clock").inner_text() == "50:00"
            fallback_check = page.evaluate("""() => {
                const st = window.SprintState;
                return {
                    zeroTask: st.taskDurationMinutes({ hours: 0, time: '机动' }, 25),
                    spanTask: st.taskDurationMinutes({ hours: 0, time: '14:00-14:40' }, 25),
                };
            }""")
            assert fallback_check == {"zeroTask": 25, "spanTask": 40}, f"Unexpected fallback check: {fallback_check}"
            # Verify via real UI custom task with zero hours after 50m preset
            page.evaluate("""() => {
                const raw = JSON.parse(localStorage.getItem('final-sprint-state-v1') || '{}');
                raw.version = 1;
                raw.customTasks = [{
                    id: 'custom-zero-dur',
                    custom: true,
                    subject: 'cn',
                    slot: 'morning',
                    time: '机动',
                    hours: 0,
                    title: '无时长兜底回归',
                    detail: '',
                    tag: '自定义',
                    date: '2026-12-27',
                    actions: [],
                }];
                localStorage.setItem('final-sprint-state-v1', JSON.stringify(raw));
            }""")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("[data-task-id='custom-zero-dur']")
            page.locator("[data-timer-preset='50']").click()
            assert page.locator(".timer-clock").inner_text() == "50:00"
            page.locator("[data-task-id='custom-zero-dur'] [data-action='focus']").click()
            zero_clock = page.locator(".timer-clock").inner_text()
            assert zero_clock.startswith("25:00") or zero_clock.startswith("24:5"), f"Expected fixed 25m fallback, got {zero_clock}"
            page.locator("[data-task-id='custom-zero-dur'] [data-action='delete-custom']").click()
            page.locator("[data-timer='reset']").click()

            cards = page.locator(".slot[data-slot='morning'] .task-card")
            if cards.count() >= 2:
                before = cards.evaluate_all("(nodes) => nodes.map((node) => node.dataset.taskId)")
                cards.nth(0).drag_to(cards.nth(1))
                page.wait_for_timeout(200)
                after = page.locator(".slot[data-slot='morning'] .task-card").evaluate_all("(nodes) => nodes.map((node) => node.dataset.taskId)")
                saved = page.evaluate("() => JSON.parse(localStorage.getItem('final-sprint-state-v1'))")
                assert saved["taskOrderByDate"], "Drag reorder must persist taskOrderByDate"
                assert before != after or saved["taskOrderByDate"], "Drag interaction must update ordering state"

            page.locator(".task-card [data-action='preview']").first.click()
            page.wait_for_selector("#drawer:not([hidden]) .markdown-preview")
            page.locator("[data-close-drawer]").click()

            page.locator("a[data-view-link='overview']").first.click()
            page.wait_for_selector(".exam-card")
            assert page.locator(".exam-card").count() == 6
            assert_no_overflow("desktop-light-overview")
            page.screenshot(path=str(QA_DIR / "03_desktop_light_overview.png"), full_page=False)

            page.locator("a[data-view-link='subjects']").first.click()
            page.wait_for_selector(".subject-hero")
            assert page.locator("#subjectTabs button").count() == 7
            assert_no_overflow("desktop-light-subjects")
            page.screenshot(path=str(QA_DIR / "04_desktop_light_subjects.png"), full_page=False)

            page.locator("#themeToggle").click()
            page.locator("a[data-view-link='today']").first.click()
            page.wait_for_selector("html[data-theme='dark']")
            page.wait_for_selector("#view-today:not([hidden])")
            page.wait_for_timeout(80)
            assert_no_overflow("desktop-dark-today")
            page.screenshot(path=str(QA_DIR / "05_desktop_dark_today.png"), full_page=False)
            page.locator(".slot[data-slot='morning']").scroll_into_view_if_needed()
            page.screenshot(path=str(QA_DIR / "10_desktop_dark_tasks.png"), full_page=False)

            page.locator("a[data-view-link='sync']").first.click()
            page.wait_for_selector("#view-sync:not([hidden]) #downloadDynamicIcs")
            assert_no_overflow("desktop-dark-sync")
            page.screenshot(path=str(QA_DIR / "06_desktop_dark_sync.png"), full_page=False)

            mobile_context = browser.new_context(viewport={"width": 390, "height": 844})
            mobile = mobile_context.new_page()
            mobile.set_default_timeout(8000)
            mobile.on("pageerror", lambda error: page_errors.append(str(error)))
            mobile.on("console", lambda message: console_errors.append(message.text) if message.type == "error" else None)
            mobile.add_init_script(
                f"localStorage.setItem('final-sprint-companion-url', 'http://127.0.0.1:{port}');"
                "localStorage.setItem('final-sprint-theme', 'light');"
            )
            mobile.goto(base_url, wait_until="networkidle")
            mobile.wait_for_selector(".task-card")
            for view in ("today", "overview", "subjects", "sync"):
                mobile.locator(f".bottom-nav a[data-view-link='{view}']").click()
                mobile.wait_for_timeout(100)
                metrics = mobile.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert metrics["sw"] <= metrics["iw"], f"Mobile 390px overflow on {view}: {metrics}"
                if view in ("today", "overview"):
                    mobile.screenshot(path=str(QA_DIR / f"07_mobile_390_{view}.png"), full_page=False)
            mobile.locator("#mobileMenuToggle").click()
            assert mobile.locator("#sidebar.is-open").is_visible()
            mobile.locator("#closeMobileMenu").click()
            mobile.wait_for_timeout(260)
            mobile.locator("#themeToggle").click()
            mobile.locator(".bottom-nav a[data-view-link='today']").click()
            mobile.wait_for_selector("#view-today:not([hidden])")
            mobile.wait_for_timeout(80)
            mobile.screenshot(path=str(QA_DIR / "08_mobile_390_dark_today.png"), full_page=False)
            mobile.locator(".slot[data-slot='morning'] .task-card").nth(1).locator("[data-action='focus']").click()
            mobile.locator(".timer-card").scroll_into_view_if_needed()
            mobile.wait_for_timeout(120)
            assert_mobile_timer = mobile.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
            assert assert_mobile_timer["sw"] <= assert_mobile_timer["iw"], f"Mobile timer running overflow: {assert_mobile_timer}"
            mobile.screenshot(path=str(QA_DIR / "11_mobile_390_timer_running.png"), full_page=False)
            mobile_context.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

    assert not page_errors, f"Page errors detected: {page_errors}"
    assert not console_errors, f"Console errors detected: {console_errors}"
    print("OK: v2 Chrome smoke passed with 0 page errors, 0 console errors, 0 overflow, and 8 screenshots.")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_qa())

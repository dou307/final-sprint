#!/usr/bin/env python3
"""Final Sprint Chrome smoke, Shadow DOM timer and cross-origin sync checks."""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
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
    child_dir = Path(tempfile.mkdtemp(prefix="final-sprint-subsite-", dir=str(QA_DIR)))
    orig_timer_state_path = serve.TIMER_STATE_PATH
    serve.TIMER_STATE_PATH = child_dir / "timer-state.json"
    companion = ThreadingHTTPServer(("127.0.0.1", 0), serve.make_handler(dist_dir, 0, quiet=True))
    companion_port = companion.server_address[1]
    companion.RequestHandlerClass = serve.make_handler(dist_dir, companion_port, quiet=True)
    companion_thread = threading.Thread(target=companion.serve_forever, daemon=True)
    companion_thread.start()
    base_url = f"http://127.0.0.1:{companion_port}/"
    companion_url = f"http://127.0.0.1:{companion_port}"

    child_html = child_dir / "index.html"
    child_server = None
    child_thread = None
    console_errors: list[str] = []
    page_errors: list[str] = []

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="chrome", headless=True)
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()
            page.set_default_timeout(10000)
            page.on("pageerror", lambda error: page_errors.append(f"hub: {error}"))
            page.on("console", lambda message: console_errors.append(f"hub: {message.text}") if message.type == "error" else None)
            page.add_init_script(
                f"localStorage.setItem('final-sprint-companion-url', {json.dumps(companion_url)});"
                "localStorage.setItem('final-sprint-theme', 'light');"
                "if (!sessionStorage.getItem('final-sprint-smoke-reset')) {"
                "  localStorage.removeItem('final-sprint-timer-ui-v1-hub-hub');"
                "  localStorage.removeItem('final-sprint-timer-applied-v1');"
                "  sessionStorage.setItem('final-sprint-smoke-reset', '1');"
                "}"
            )

            def timer(selector: str):
                return page.locator("sprint-floating-timer").locator(selector)

            def shell_rect():
                return page.locator("sprint-floating-timer").evaluate(
                    "element => { const r = element.shadowRoot.querySelector('.fs-shell').getBoundingClientRect(); return {x:r.x,y:r.y,width:r.width,height:r.height}; }"
                )

            def assert_no_overflow(label: str, target_page=page) -> None:
                metrics = target_page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert metrics["sw"] <= metrics["iw"], f"Horizontal overflow on {label}: {metrics}"

            page.goto(base_url, wait_until="networkidle")
            page.wait_for_selector(".task-card")
            page.wait_for_selector("sprint-floating-timer")
            assert page.locator(".calendar-cell:not(.placeholder)").count() == 20
            assert page.evaluate("() => getComputedStyle(document.querySelector('#calendarGrid')).gridTemplateColumns.split(' ').length") == 7
            assert page.locator(".tier-zone.tier-core").is_visible()
            # Check extra tier on a day that defines extra tasks (2026-12-29), then return to today
            page.locator(".calendar-cell[data-date='2026-12-29']").click()
            assert page.locator(".tier-zone.tier-extra").is_visible()
            page.locator("#jumpToday").click()
            assert_no_overflow("desktop-light-today")
            page.screenshot(path=str(QA_DIR / "01_desktop_light_today.png"), full_page=False)
            # Also capture exam day (2027-01-08) to verify exact exam time + separate buffer badge
            page.locator(".calendar-cell[data-date='2027-01-08']").click()
            assert page.locator("[data-task-id='d13-exam-cv'] .time-badge").inner_text().strip() == "14:00-16:00"
            assert "13:30" in page.locator("[data-task-id='d13-exam-cv'] .buffer-badge").inner_text()
            for tid, span in (
                ("d13-mg-sprint0", "07:30-08:10"),
                ("d13-cv-pre", "08:20-11:50"),
                ("d12-mg6b", "16:15-17:25"),
                ("d13-mg-sprint1", "17:30-18:50"),
                ("d06-cn67b", "19:35-21:10"),
                ("d13-mg-sprint1b", "21:20-22:50"),
            ):
                assert page.locator(f"[data-task-id='{tid}'] .time-badge").inner_text().strip() == span
            assert_no_overflow("CV exam day")
            page.screenshot(path=str(QA_DIR / "01b_desktop_light_examday.png"), full_page=False)
            page.locator(".calendar-cell[data-date='2027-01-09']").click()
            assert page.locator(".tier-core [data-slot='morning'] .time-badge").all_inner_texts() == [
                "08:30-10:20", "10:30-11:55",
            ]
            assert_no_overflow("MG exam day")
            page.locator("#jumpToday").click()

            page.locator("#sidebarToggle").click()
            assert page.locator("html").get_attribute("data-sidebar-collapsed") == "1"
            page.locator("#sidebarToggle").click()
            page.locator("#previewDailyPlan").click()
            page.wait_for_selector("#drawer:not([hidden]) .markdown-preview h1")
            assert page.locator("#drawer .markdown-preview").inner_text().strip()
            page.screenshot(path=str(QA_DIR / "02_desktop_drawer.png"), full_page=False)
            page.locator("[data-close-drawer]").click()

            first_checkbox = page.locator(".task-card input[data-action='toggle']").first
            first_checkbox.click()
            assert first_checkbox.is_checked()
            first_checkbox.click()

            core_cards = page.locator(".tier-zone.tier-core .task-card")
            task_index = 0
            task_info = core_cards.nth(task_index).evaluate(
                """node => ({
                    id: node.dataset.taskId,
                    hours: Number(node.querySelector('.hours-badge')?.textContent || 0),
                    time: node.querySelector('.time-badge')?.textContent || ''
                })"""
            )
            task_minutes = page.evaluate("task => window.SprintState.taskDurationMinutes(task, 25)", task_info)
            expected_clock = f"{task_minutes // 60}:{task_minutes % 60:02d}:"
            focus_button = core_cards.nth(task_index).locator("[data-action='focus']")
            focus_button.click()
            page.wait_for_function("() => document.querySelector('sprint-floating-timer').shadowRoot.querySelector('.fs-panel')")
            assert timer(".fs-status.running").is_visible()
            assert timer(".fs-ring-clock").inner_text().startswith(expected_clock), (
                f"Expected {expected_clock} for task {task_info}, got {timer('.fs-ring-clock').inner_text()}"
            )
            assert f"本项 {task_minutes}m" in timer("[data-action='use-task']").inner_text()

            timer("[data-action='adjust'][data-delta='5']").click()
            adjusted_minutes = task_minutes + 5
            assert timer(".fs-ring-clock").inner_text().startswith(f"{adjusted_minutes // 60}:{adjusted_minutes % 60:02d}:")
            timer("[data-action='break']").click()
            assert timer(".fs-ring-clock").inner_text() == "05:00"
            timer("[data-action='custom']").click()
            timer("#fsTimerCustomInput").fill("40")
            timer("[data-action='apply-custom']").click()
            assert timer(".fs-ring-clock").inner_text() == "40:00"
            timer("[data-action='use-task']").click()
            assert timer(".fs-ring-clock").inner_text().startswith(expected_clock)
            timer("[data-action='sound']").click()
            assert timer("[data-action='sound']").get_attribute("aria-label") == "开启提示音"
            timer("[data-action='sound']").click()
            timer("#fsTimerTaskSelect").select_option(index=0)
            timer("[data-preset='50']").click()
            assert timer(".fs-ring-clock").inner_text() == "50:00"
            fallback_check = page.evaluate(
                "() => ({ zeroTask: window.SprintState.taskDurationMinutes({hours:0, time:'机动'}, 25), spanTask: window.SprintState.taskDurationMinutes({hours:0, time:'14:00-14:40'}, 25) })"
            )
            assert fallback_check == {"zeroTask": 25, "spanTask": 40}
            timer("[data-action='reset']").click()
            timer("[data-action='collapse']").click()
            assert page.locator("sprint-floating-timer").evaluate("e => Boolean(e.shadowRoot.querySelector('.fs-pill'))")
            timer("[data-action='expand']").click()
            assert timer(".fs-panel").is_visible()
            timer("[data-action='reset']").click()

            timer("[data-action='collapse']").click()
            before = shell_rect()
            page.mouse.move(before["x"] + 80, before["y"] + 20)
            page.mouse.down()
            page.mouse.move(before["x"] + 155, before["y"] + 65, steps=8)
            page.mouse.up()
            after = shell_rect()
            assert abs(after["x"] - before["x"]) > 20 or abs(after["y"] - before["y"]) > 20
            assert 8 <= after["x"] <= 1440 - after["width"] - 8
            assert 8 <= after["y"] <= 900 - after["height"] - 8
            timer("[data-action='expand']").click()
            panel_before = shell_rect()
            handle = page.locator("sprint-floating-timer").locator("[data-drag]").first.bounding_box()
            page.mouse.move(handle["x"] + 50, handle["y"] + 12)
            page.mouse.down()
            page.mouse.move(handle["x"] + 105, handle["y"] + 45, steps=8)
            page.mouse.up()
            panel_after = shell_rect()
            assert abs(panel_after["x"] - panel_before["x"]) > 20 or abs(panel_after["y"] - panel_before["y"]) > 20
            page.reload(wait_until="networkidle")
            page.wait_for_selector("sprint-floating-timer")
            persisted = shell_rect()
            assert abs(persisted["x"] - panel_after["x"]) < 3 and abs(persisted["y"] - panel_after["y"]) < 3

            page.locator("a[data-view-link='subjects']").first.click()
            page.wait_for_selector(".subject-hero")
            page.locator("#subjectTabs button[data-subject='cn']").click()
            assert page.locator(".tier-card.tier-core").is_visible()
            assert page.locator(".tier-card.tier-extra").is_visible()
            assert page.locator("sprint-floating-timer").is_visible()
            if timer(".fs-panel").count() == 0:
                timer("[data-action='expand']").click()
            assert timer(".fs-panel").is_visible()
            assert_no_overflow("desktop-light-subjects")
            page.screenshot(path=str(QA_DIR / "03_desktop_light_subjects.png"), full_page=False)

            page.locator("#themeToggle").click()
            page.locator("a[data-view-link='today']").first.click()
            page.wait_for_selector("html[data-theme='dark']")
            assert timer(".fs-panel").is_visible()
            assert_no_overflow("desktop-dark-today")
            page.screenshot(path=str(QA_DIR / "04_desktop_dark_today.png"), full_page=False)
            page.locator("a[data-view-link='overview']").first.click()
            page.wait_for_selector(".exam-card")
            exam_texts = page.locator("#examGrid .exam-card").all_inner_texts()
            assert any("2027-01-08 · 14:00-16:00" in t for t in exam_texts), f"CV full exam time missing: {exam_texts}"
            assert any("2027-01-12 · 08:00-10:00" in t for t in exam_texts), f"TOC full exam time missing: {exam_texts}"
            assert any("2027-01-12 · 15:30-17:30" in t for t in exam_texts), f"Python full exam time missing: {exam_texts}"
            assert_no_overflow("desktop-dark-overview")
            page.screenshot(path=str(QA_DIR / "05_desktop_dark_overview.png"), full_page=False)
            page.locator("a[data-view-link='sync']").first.click()
            page.wait_for_selector("#view-sync:not([hidden]) #downloadDynamicIcs")
            assert_no_overflow("desktop-dark-sync")
            page.screenshot(path=str(QA_DIR / "06_desktop_dark_sync.png"), full_page=False)

            mobile_context = browser.new_context(viewport={"width": 390, "height": 844})
            mobile = mobile_context.new_page()
            mobile.set_default_timeout(10000)
            mobile.on("pageerror", lambda error: page_errors.append(f"mobile: {error}"))
            mobile.on("console", lambda message: console_errors.append(f"mobile: {message.text}") if message.type == "error" else None)
            mobile.add_init_script(
                f"localStorage.setItem('final-sprint-companion-url', {json.dumps(companion_url)});"
                "localStorage.setItem('final-sprint-theme', 'light');"
            )
            mobile.goto(base_url, wait_until="networkidle")
            mobile.wait_for_selector(".task-card")
            mobile.wait_for_selector("sprint-floating-timer")
            mobile.locator(".tier-zone.tier-core .task-card").nth(task_index).locator("[data-action='focus']").click()
            mobile.wait_for_function("() => document.querySelector('sprint-floating-timer').shadowRoot.querySelector('.fs-panel')")
            assert_no_overflow("mobile-390-panel", mobile)
            mobile.screenshot(path=str(QA_DIR / "07_mobile_390_timer.png"), full_page=False)
            mobile.locator("[data-action='collapse']").click()
            assert_no_overflow("mobile-390-pill", mobile)
            mobile.screenshot(path=str(QA_DIR / "08_mobile_390_pill.png"), full_page=False)

            child_html.write_text(
                "<!doctype html><html><body><main>CN 子站</main>"
                f'<script defer src="{base_url}js/floating-timer.js" data-subject="cn" data-site-name="CN 练习站" data-hub-url="{base_url}" data-companion-url="{companion_url}"></script>'
                "</body></html>",
                encoding="utf-8",
            )
            (child_dir / "favicon.ico").write_bytes(b"")
            child_server = ThreadingHTTPServer(
                ("127.0.0.1", 0),
                lambda *args, **kwargs: SimpleHTTPRequestHandler(*args, directory=str(child_dir), **kwargs),
            )
            child_port = child_server.server_address[1]
            child_thread = threading.Thread(target=child_server.serve_forever, daemon=True)
            child_thread.start()
            child = context.new_page()
            child.set_default_timeout(10000)
            child.on("pageerror", lambda error: page_errors.append(f"child: {error}"))
            child.on("console", lambda message: console_errors.append(f"child: {message.text}") if message.type == "error" else None)
            child.goto(f"http://127.0.0.1:{child_port}/", wait_until="networkidle")
            child.wait_for_selector("sprint-floating-timer")
            child.locator("sprint-floating-timer").locator("[data-action='expand']").click()
            child.wait_for_function("() => document.querySelector('sprint-floating-timer').shadowRoot.querySelector('#fsTimerTaskSelect')")
            child_timer = lambda selector: child.locator("sprint-floating-timer").locator(selector)
            child_timer("#fsTimerTaskSelect").select_option(index=0)
            child_timer("[data-action='adjust'][data-delta='5']").click()
            child_timer("[data-action='finish']").click()
            task_id = page.locator(".tier-zone.tier-core .task-card").nth(task_index).get_attribute("data-task-id")
            page.wait_for_function(
                """taskId => {
                    const value = JSON.parse(localStorage.getItem('final-sprint-state-v1') || '{}');
                    const focus = value.focusMinutesByDay || {};
                    const today = window.SprintState.isoToday();
                    const total = Object.values(focus[today] || {}).reduce((sum, item) => sum + Number(item || 0), 0);
                    return Boolean(value.completed && value.completed[taskId] && total > 0);
                }""",
                arg=task_id,
                timeout=12000,
            )
            assert page.locator(f"[data-task-id='{task_id}'] input[data-action='toggle']").is_checked()

            # Reset progress and reload: historical timer events must NOT replay.
            page.on("dialog", lambda dialog: dialog.accept())
            page.locator("a[data-view-link='sync']").first.click()
            page.wait_for_selector("#view-sync:not([hidden]) #resetState")
            page.locator("#resetState").click()
            page.reload(wait_until="networkidle")
            page.wait_for_selector("sprint-floating-timer")
            page.locator("a[data-view-link='today']").first.click()
            page.wait_for_selector(".task-card")
            reset_state = page.evaluate("() => JSON.parse(localStorage.getItem('final-sprint-state-v1') || '{}')")
            assert not (reset_state.get("completed") or {}).get(task_id), "historical task completion replayed after reset"
            assert sum(
                float(v or 0)
                for day_map in (reset_state.get("focusMinutesByDay") or {}).values()
                for v in (day_map or {}).values()
            ) == 0, "historical focus minutes replayed after reset"

            mobile_context.close()
            browser.close()
    finally:
        if child_server is not None:
            child_server.shutdown()
            child_server.server_close()
        if child_thread is not None:
            child_thread.join(timeout=2)
        companion.shutdown()
        companion.server_close()
        companion_thread.join(timeout=2)
        serve.TIMER_STATE_PATH = orig_timer_state_path
        shutil.rmtree(child_dir, ignore_errors=True)

    assert not page_errors, f"Page errors detected: {page_errors}"
    assert not console_errors, f"Console errors detected: {console_errors}"
    print("OK: Chrome smoke passed with Shadow DOM timer, drag persistence, cross-origin sync, 0 page errors, 0 console errors, and 8 screenshots.")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_qa())

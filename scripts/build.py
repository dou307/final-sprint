#!/usr/bin/env python3
"""
Build static site into dist/ and run strict privacy + integrity scans across
ALL public-tracked repository surfaces and dist/ artifacts to guarantee zero PII,
zero absolute local paths, and zero tokens leak into public GitHub / Cloudflare repos.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_DIR = ROOT / "app"
DATA_DIR = ROOT / "data"
DIST_DIR = ROOT / "dist"
LOCAL_DIR = ROOT / "local"

GENERIC_PATTERNS = [
    (re.compile(r"\b32\d{8}\b"), "10-digit student ID pattern"),
    (re.compile(r"[A-Za-z]:\\(?:desk|Users)", re.IGNORECASE), "Windows absolute path leak"),
    (re.compile(r"[A-Za-z]:/(?:desk|Users)", re.IGNORECASE), "Forward-slash absolute path leak"),
    (re.compile(r"教\d+-\d{3}"), "Exact classroom/exam room number leak"),
    (re.compile(r"座\s*\d+"), "Exact seat number leak"),
    (re.compile("\u7389\u6cc9\u6559\u56db|\u7d2b\u91d1\u6e2f\u673a\u623f|\u8ba1\u7b97\u4e2d\u5fc3"), "Specific venue/building location leak"),
    (re.compile(r"(?:ghp|gho)_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"), "GitHub token leak"),
]

TEXT_EXTS = {
    ".html", ".css", ".js", ".cjs", ".json", ".jsonc",
    ".ics", ".txt", ".md", ".svg", ".py", ".ps1", ".yml", ".yaml",
}

PUBLIC_SCAN_TARGETS = [
    "dist",
    "data",
    "app",
    "scripts",
    "tests",
    ".github",
    "README.md",
    "wrangler.jsonc",
]


def load_patterns() -> list[tuple[re.Pattern[str], str]]:
    patterns = list(GENERIC_PATTERNS)
    deny_file = LOCAL_DIR / "privacy-deny.json"
    if deny_file.exists():
        data = json.loads(deny_file.read_text(encoding="utf-8"))
        for literal in data.get("literals", []):
            if literal:
                patterns.append((re.compile(re.escape(str(literal)), re.IGNORECASE), "Private deny-list match"))
    return patterns


def scan_path_for_leaks(target: Path, patterns: list[tuple[re.Pattern[str], str]] | None = None) -> list[str]:
    active_patterns = patterns if patterns is not None else load_patterns()
    findings: list[str] = []
    files = [target] if target.is_file() else sorted(target.rglob("*"))
    for p in files:
        if not p.is_file() or p.suffix.lower() not in TEXT_EXTS:
            continue
        if "__pycache__" in p.parts:
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        rel = p.relative_to(ROOT).as_posix()
        for rx, reason in active_patterns:
            m = rx.search(text)
            if m:
                findings.append(f"{rel}: {reason} (matched {m.group(0)!r})")
    return findings


def scan_for_leaks(directory: Path) -> list[str]:
    return scan_path_for_leaks(directory)


def scan_public_repo() -> list[str]:
    patterns = load_patterns()
    findings: list[str] = []
    for rel in PUBLIC_SCAN_TARGETS:
        p = ROOT / rel
        if p.exists():
            findings.extend(scan_path_for_leaks(p, patterns))
    return findings


CLOCK_SPAN_RE = re.compile(r"^(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})$")
OVER_60_MMSS_RE = re.compile(r"(?<!:)\b(?:[6-9]\d|1\d\d):\d{2}\b(?!:)")


def parse_clock_span(text: str) -> tuple[int, int] | None:
    """Return (start_min, end_min) for a valid HH:MM-HH:MM span, or (-1, -1) if shaped like a clock span but invalid, or None if not a clock span."""
    m = CLOCK_SPAN_RE.match(str(text or "").strip())
    if not m:
        return None
    h1, m1, h2, m2 = (int(m.group(i)) for i in (1, 2, 3, 4))
    start_ok = 0 <= h1 <= 23 and 0 <= m1 <= 59
    end_ok = (0 <= h2 <= 23 and 0 <= m2 <= 59) or (h2 == 24 and m2 == 0)
    if not (start_ok and end_ok):
        return (-1, -1)
    start = h1 * 60 + m1
    end = h2 * 60 + m2
    if end <= start:
        return (-1, -1)
    return (start, end)


def verify_schedule_json(path: Path) -> list[str]:
    errors: list[str] = []
    raw_text = path.read_text(encoding="utf-8")
    data = json.loads(raw_text)
    if len(data.get("days", [])) != 20:
        errors.append(f"Expected 20 days, got {len(data.get('days', []))}")
    for m in OVER_60_MMSS_RE.finditer(raw_text):
        errors.append(f"Disallowed >=60-minute MM:SS timestamp found in schedule.json: {m.group(0)!r} (use '回放 HH:MM:SS')")
    seen_ids: set[str] = set()
    subject_ids = {s["id"] for s in data.get("subjects", [])}
    for subj in data.get("subjects", []):
        for v in subj.get("videos", []):
            ts = str(v.get("ts", ""))
            if re.search(r"(?<!:)\b\d{1,3}:\d{2}\b(?!:)", ts):
                errors.append(f"Unnormalized video ts in subject {subj.get('id')}: {ts!r} (use '回放 HH:MM:SS')")
    for day in data.get("days", []):
        for t in day.get("tasks", []):
            tid = t.get("id")
            if not tid or tid in seen_ids:
                errors.append(f"Duplicate or missing task id: {tid}")
            seen_ids.add(tid)
            if t.get("subject") not in subject_ids:
                errors.append(f"Unknown subject {t.get('subject')} in task {tid}")
            if t.get("slot") not in {"morning", "afternoon", "evening"}:
                errors.append(f"Invalid slot {t.get('slot')} in task {tid}")
            if t.get("tier", "core") not in {"core", "extra"}:
                errors.append(f"Invalid tier {t.get('tier')} in task {tid}")
            for a in t.get("actions", []):
                if a.get("kind") in {"web", "exercise", "zhiyun"} and not str(a.get("url", "")).startswith("https://"):
                    errors.append(f"Non-HTTPS external url in {tid}: {a.get('url')}")
                if a.get("kind") == "zhiyun":
                    ts = str(a.get("ts", ""))
                    if re.search(r"(?<!:)\b\d{1,3}:\d{2}\b(?!:)", ts):
                        errors.append(f"Unnormalized zhiyun action ts in {tid}: {ts!r}")
            parent_span = parse_clock_span(t.get("time", ""))
            if parent_span == (-1, -1):
                errors.append(f"Invalid parent clock span in {tid}: {t.get('time')}")
                parent_span = None
            elif parent_span is not None:
                span_hours = (parent_span[1] - parent_span[0]) / 60.0
                declared_hours = float(t.get("hours", 0))
                if abs(span_hours - declared_hours) > 0.15:
                    errors.append(
                        f"Task {tid} hours={declared_hours} mismatches clock span {t.get('time')} ({span_hours:.2f}h)"
                    )
            prev_end: int | None = None
            for sub in t.get("subtasks", []):
                sub_span = parse_clock_span(sub.get("time", ""))
                if sub_span is None:
                    continue
                if sub_span == (-1, -1):
                    errors.append(f"Invalid subtask clock span in {tid}/{sub.get('id')}: {sub.get('time')}")
                    continue
                if parent_span is None:
                    errors.append(f"Unscheduled task {tid} must not have clock subtask time in {sub.get('id')}: {sub.get('time')}")
                else:
                    if sub_span[0] < parent_span[0] or sub_span[1] > parent_span[1]:
                        errors.append(f"Subtask time {sub.get('time')} outside parent {t.get('time')} in {tid}/{sub.get('id')}")
                    if prev_end is not None and sub_span[0] < prev_end:
                        errors.append(f"Overlapping/out-of-order subtask time {sub.get('time')} in {tid}/{sub.get('id')}")
                    prev_end = sub_span[1]
    return errors


def verify_ics_crlf(path: Path, disallow_location: bool = False) -> list[str]:
    errors: list[str] = []
    if not path.exists():
        return [f"Missing ICS file: {path.name}"]
    raw = path.read_bytes()
    if b"\r\n" not in raw:
        errors.append(f"{path.name}: missing RFC 5545 CRLF line endings")
    stripped = raw.replace(b"\r\n", b"")
    if b"\r" in stripped or b"\n" in stripped:
        errors.append(f"{path.name}: contains non-CRLF line ending (bare CR/LF or double CR)")
    if not raw.endswith(b"\r\n"):
        errors.append(f"{path.name}: must end with CRLF")
    if disallow_location and b"\nLOCATION:" in raw:
        errors.append(f"{path.name}: public ICS must not expose LOCATION fields")
    return errors


def main() -> int:
    if not (DATA_DIR / "schedule.json").exists():
        print("ERROR: data/schedule.json missing. Run scripts/generate_data.py first.", file=sys.stderr)
        return 1

    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True)

    for item in APP_DIR.iterdir():
        target = DIST_DIR / item.name
        if item.is_dir():
            shutil.copytree(item, target)
        else:
            shutil.copy2(item, target)

    dist_data = DIST_DIR / "data"
    dist_data.mkdir(parents=True, exist_ok=True)
    shutil.copy2(DATA_DIR / "schedule.json", dist_data / "schedule.json")
    if (DATA_DIR / "finals-2026-public.ics").exists():
        shutil.copy2(DATA_DIR / "finals-2026-public.ics", DIST_DIR / "finals-2026.ics")

    (DIST_DIR / ".nojekyll").write_text("", encoding="utf-8")

    schema_errors = verify_schedule_json(dist_data / "schedule.json")
    ics_errors = (
        verify_ics_crlf(DATA_DIR / "finals-2026-public.ics", disallow_location=True)
        + verify_ics_crlf(DIST_DIR / "finals-2026.ics", disallow_location=True)
    )
    for priv_ics in sorted(LOCAL_DIR.glob("*.ics")) if LOCAL_DIR.exists() else []:
        ics_errors.extend(verify_ics_crlf(priv_ics))
    leak_errors = scan_public_repo()

    if schema_errors or ics_errors or leak_errors:
        print("BUILD BLOCKED by integrity/privacy gate:", file=sys.stderr)
        for err in schema_errors + ics_errors + leak_errors:
            print("  -", err, file=sys.stderr)
        return 1

    file_count = sum(1 for p in DIST_DIR.rglob("*") if p.is_file())
    print(f"OK: Built dist/ ({file_count} files), full-repo schema, CRLF & privacy scan passed (0 issues).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

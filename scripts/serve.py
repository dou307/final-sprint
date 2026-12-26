#!/usr/bin/env python3
"""
Local companion & static server for Final Sprint Planner (127.0.0.1:8768).
Security guarantees:
  - Strictly binds 127.0.0.1 only.
  - Strict Origin allowlist for all /api/* endpoints (blocks untrusted websites).
  - Strict resourceId whitelist from local/resources.json (zero raw path input, zero path traversal).
  - Serves private exam room/seat overlay and private .ics ONLY from localhost companion.
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath
from urllib.parse import parse_qs, quote, unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
LOCAL_DIR = ROOT / "local"
DEFAULT_PORT = 8768

ALLOWED_ORIGINS = {
    "https://dou307.github.io",
    "https://finals.yuhaodou307.cv",
    "https://garden.yuhaodou307.cv",
}


def load_json_safe(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _safe_vault_rel(raw_rel: str) -> str | None:
    norm = str(raw_rel or "").replace("\\", "/").strip("/")
    if not norm:
        return None
    parts = PurePosixPath(norm).parts
    if not parts or any(p in {"", ".", ".."} or ":" in p for p in parts):
        return None
    return "/".join(parts)


def resolve_obsidian_uri(target_path: Path, obsidian_map: dict | None = None) -> str | None:
    """Resolve a local .md file to an obsidian://open URI using gitignored local/obsidian-map.json."""
    if not target_path.exists() or not target_path.is_file() or target_path.suffix.lower() != ".md":
        return None
    cfg = obsidian_map if obsidian_map is not None else load_json_safe(LOCAL_DIR / "obsidian-map.json", {})
    vault_name = str(cfg.get("vaultName") or "").strip()
    vault_root_raw = str(cfg.get("vaultRoot") or "").strip()
    if not vault_name or not vault_root_raw:
        return None

    vault_root = Path(vault_root_raw).resolve()
    if not vault_root.exists() or not vault_root.is_dir():
        return None

    resolved = target_path.resolve()
    rel_file: str | None = None

    try:
        rel_file = _safe_vault_rel(resolved.relative_to(vault_root).as_posix())
    except ValueError:
        for fm in cfg.get("fileMappings") or []:
            src = str(fm.get("sourcePath") or "").strip()
            vfile = _safe_vault_rel(str(fm.get("vaultFile") or ""))
            if src and vfile and resolved == Path(src).resolve():
                rel_file = vfile
                break
        if rel_file is None:
            for dm in cfg.get("dirMappings") or []:
                sp_raw = str(dm.get("sourcePrefix") or "").strip()
                vp = _safe_vault_rel(str(dm.get("vaultPrefix") or ""))
                if not sp_raw or not vp:
                    continue
                try:
                    sub = _safe_vault_rel(resolved.relative_to(Path(sp_raw).resolve()).as_posix())
                    if sub:
                        rel_file = _safe_vault_rel(f"{vp}/{sub}")
                        break
                except ValueError:
                    continue

    if not rel_file:
        return None

    # Lexically verify the candidate remains strictly inside vault_root (blocks traversal while supporting valid NTFS junctions)
    vault_norm = os.path.normcase(os.path.normpath(str(vault_root)))
    candidate = vault_root / Path(*PurePosixPath(rel_file).parts)
    cand_norm = os.path.normcase(os.path.normpath(str(candidate)))
    try:
        if os.path.commonpath([vault_norm, cand_norm]) != vault_norm or cand_norm == vault_norm:
            return None
    except ValueError:
        return None
    if not candidate.exists() or not candidate.is_file():
        return None
    return f"obsidian://open?vault={quote(vault_name, safe='')}&file={quote(rel_file, safe='')}"


def open_local_target(target_path: Path, reveal: bool = False, *, require_whitelist: bool = True) -> str:
    if not target_path.exists():
        raise FileNotFoundError(f"Target does not exist: {target_path}")
    if require_whitelist:
        resources = load_json_safe(LOCAL_DIR / "resources.json", {})
        allowed = {Path(p).resolve() for p in resources.values() if p}
        if target_path.resolve() not in allowed:
            raise PermissionError("Target path is not in local/resources.json whitelist")

    if not reveal:
        obs_uri = resolve_obsidian_uri(target_path)
        if obs_uri:
            if sys.platform == "win32":
                os.startfile(obs_uri)  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", obs_uri])
            else:
                subprocess.Popen(["xdg-open", obs_uri])
            return "obsidian"

    if sys.platform == "win32":
        if reveal:
            subprocess.Popen(["explorer.exe", f"/select,{str(target_path)}"])
        else:
            os.startfile(str(target_path))  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        cmd = ["open", "-R", str(target_path)] if reveal else ["open", str(target_path)]
        subprocess.Popen(cmd)
    else:
        target = target_path.parent if reveal else target_path
        subprocess.Popen(["xdg-open", str(target)])
    return "reveal" if reveal else "system"


def make_handler(static_dir: Path, port: int, quiet: bool = False):
    allowed_origins = set(ALLOWED_ORIGINS) | {
        f"http://127.0.0.1:{port}",
        f"http://localhost:{port}",
    }

    class CompanionHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:  # noqa: A002
            if not quiet:
                super().log_message(format, *args)

        def _origin_ok(self, require_for_mutation: bool = False) -> tuple[bool, str | None]:
            origin = self.headers.get("Origin")
            if not origin:
                if require_for_mutation:
                    # Allow same-host curl/local test only when Sec-Fetch-Site isn't cross-site
                    sfs = (self.headers.get("Sec-Fetch-Site") or "").lower()
                    if sfs == "cross-site":
                        return False, None
                    return True, None
                return True, None
            if origin in allowed_origins:
                return True, origin
            return False, origin

        def _send_cors(self, origin: str | None) -> None:
            if origin and origin in allowed_origins:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Vary", "Origin")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")

        def _send_json(self, code: int, payload: dict, origin: str | None = None) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self._send_cors(origin)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_OPTIONS(self) -> None:
            ok, origin = self._origin_ok(require_for_mutation=True)
            if not ok:
                self._send_json(403, {"ok": False, "error": "Origin not allowed"})
                return
            self.send_response(204)
            self._send_cors(origin)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_GET(self) -> None:
            parsed = urlsplit(self.path)
            path = parsed.path

            if path.startswith("/api/"):
                ok, origin = self._origin_ok()
                if not ok:
                    self._send_json(403, {"ok": False, "error": "Origin not allowed"})
                    return

                if path == "/api/health":
                    resources = load_json_safe(LOCAL_DIR / "resources.json", {})
                    self._send_json(
                        200,
                        {
                            "ok": True,
                            "service": "final-sprint-companion",
                            "port": port,
                            "resourceCount": len(resources),
                            "hasPrivateExams": (LOCAL_DIR / "private-exams.json").exists(),
                            "hasPrivateIcs": (LOCAL_DIR / "ZJU-2026秋冬期末冲刺日历_含考场座位.ics").exists(),
                        },
                        origin,
                    )
                    return

                if path == "/api/private-exams":
                    payload = load_json_safe(LOCAL_DIR / "private-exams.json", {"exams": {}, "classes": {}})
                    self._send_json(200, {"ok": True, **payload}, origin)
                    return

                if path == "/api/private-ics":
                    ics_path = LOCAL_DIR / "ZJU-2026秋冬期末冲刺日历_含考场座位.ics"
                    if not ics_path.exists():
                        self._send_json(404, {"ok": False, "error": "Private ICS not found"}, origin)
                        return
                    raw = ics_path.read_bytes()
                    self.send_response(200)
                    self._send_cors(origin)
                    self.send_header("Content-Type", "text/calendar; charset=utf-8")
                    self.send_header("Content-Disposition", 'attachment; filename="ZJU-2026-Finals-Private.ics"')
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                    return

                if path == "/api/preview-md":
                    qs = parse_qs(parsed.query)
                    rid = (qs.get("id") or [""])[0].strip()
                    resources = load_json_safe(LOCAL_DIR / "resources.json", {})
                    if rid not in resources:
                        self._send_json(404, {"ok": False, "error": "Unknown resourceId"}, origin)
                        return
                    target = Path(resources[rid])
                    if not target.exists() or not target.is_file() or target.suffix.lower() != ".md":
                        self._send_json(400, {"ok": False, "error": "Not a readable markdown file"}, origin)
                        return
                    text = target.read_text(encoding="utf-8", errors="replace")
                    if len(text) > 200_000:
                        text = text[:200_000] + "\n\n---\n*(文件较大，此处仅预览前 200KB；请点「本机打开」查看全文)*"
                    self._send_json(
                        200,
                        {"ok": True, "id": rid, "name": target.name, "content": text},
                        origin,
                    )
                    return

                self._send_json(404, {"ok": False, "error": "Unknown API endpoint"}, origin)
                return

            # Static files from dist/
            rel = unquote(path.lstrip("/"))
            if not rel or rel.endswith("/"):
                rel = rel + "index.html"
            candidate = (static_dir / rel).resolve()
            try:
                candidate.relative_to(static_dir.resolve())
            except ValueError:
                self.send_error(403)
                return
            if not candidate.exists() or not candidate.is_file():
                self.send_error(404)
                return
            ctype, _ = mimetypes.guess_type(str(candidate))
            if not ctype:
                ctype = "application/octet-stream"
            if ctype.startswith("text/") or ctype in {"application/javascript", "application/json"}:
                ctype += "; charset=utf-8"
            raw = candidate.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_POST(self) -> None:
            parsed = urlsplit(self.path)
            if parsed.path not in {"/api/open", "/api/reveal"}:
                self._send_json(404, {"ok": False, "error": "Unknown endpoint"})
                return
            ok, origin = self._origin_ok(require_for_mutation=True)
            if not ok:
                self._send_json(403, {"ok": False, "error": "Origin not allowed"})
                return
            length = int(self.headers.get("Content-Length") or "0")
            if length <= 0 or length > 4096:
                self._send_json(400, {"ok": False, "error": "Invalid request body"}, origin)
                return
            try:
                body = json.loads(self.rfile.read(length).decode("utf-8"))
            except Exception:
                self._send_json(400, {"ok": False, "error": "Invalid JSON"}, origin)
                return
            rid = str(body.get("resourceId") or "").strip()
            resources = load_json_safe(LOCAL_DIR / "resources.json", {})
            if rid not in resources:
                self._send_json(404, {"ok": False, "error": "Resource not whitelisted"}, origin)
                return
            target = Path(resources[rid])
            if not target.exists():
                self._send_json(404, {"ok": False, "error": "Target file no longer exists on disk"}, origin)
                return
            try:
                opened_with = open_local_target(target, reveal=(parsed.path == "/api/reveal"))
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)}, origin)
                return
            self._send_json(200, {"ok": True, "id": rid, "name": target.name, "openedWith": opened_with}, origin)

    return CompanionHandler


def main() -> int:
    ap = argparse.ArgumentParser(description="Final Sprint Planner local companion server")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--bind", default="127.0.0.1")
    ap.add_argument("--directory", default="dist")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    if args.bind not in {"127.0.0.1", "localhost"}:
        print("ERROR: Refusing non-loopback bind for security.", file=sys.stderr)
        return 2

    static_dir = (ROOT / args.directory).resolve()
    if not static_dir.exists():
        print(f"ERROR: Static directory missing: {static_dir}", file=sys.stderr)
        return 1

    server = ThreadingHTTPServer((args.bind, args.port), make_handler(static_dir, args.port, args.quiet))
    if not args.quiet:
        print(f"Final Sprint Companion listening at http://{args.bind}:{args.port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

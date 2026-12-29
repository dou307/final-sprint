import http.client
import json
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402
import serve  # noqa: E402


class BuildAndDataTests(unittest.TestCase):
    def test_build_privacy_schema_and_ics(self):
        result = subprocess.run(
            [sys.executable, "-X", "utf8", str(ROOT / "scripts" / "build.py")],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("0 issues", result.stdout)
        self.assertEqual(build.scan_public_repo(), [])
        schedule = json.loads((ROOT / "data" / "schedule.json").read_text(encoding="utf-8"))
        self.assertEqual(len(schedule["days"]), 20)
        self.assertEqual(len(schedule["subjects"]), 7)
        self.assertGreaterEqual(len(schedule["milestones"]), 18)
        raw_ics = (ROOT / "data" / "finals-2026-public.ics").read_bytes()
        self.assertEqual(build.verify_ics_crlf(ROOT / "data" / "finals-2026-public.ics"), [])
        self.assertEqual(build.verify_ics_crlf(ROOT / "dist" / "finals-2026.ics"), [])
        priv_ics_path = ROOT / "local" / "ZJU-2026秋冬期末冲刺日历_含考场座位.ics"
        if priv_ics_path.exists():
            self.assertEqual(build.verify_ics_crlf(priv_ics_path), [])
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "mixed.ics"
            p.write_bytes(b"BEGIN:VCALENDAR\r\nVERSION:2.0\nEND:VCALENDAR\r\n")
            self.assertTrue(build.verify_ics_crlf(p))
            p.write_bytes(b"BEGIN:VCALENDAR\r\r\nEND:VCALENDAR\r\n")
            self.assertTrue(build.verify_ics_crlf(p))
            p.write_bytes(b"BEGIN:VCALENDAR\rEND:VCALENDAR\r\n")
            self.assertTrue(build.verify_ics_crlf(p))
        ics = raw_ics.decode("utf-8")
        self.assertTrue(ics.startswith("BEGIN:VCALENDAR"))
        self.assertIn("END:VCALENDAR", ics)
        self.assertGreater(ics.count("BEGIN:VEVENT"), 5)

    def test_subtask_clock_consistency_gate(self):
        base = json.loads((ROOT / "data" / "schedule.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "schedule.json"
            # 1) Subtask outside parent clock window is rejected
            bad_out = json.loads(json.dumps(base))
            bad_out["days"][2]["tasks"][0]["subtasks"][0]["time"] = "22:50-23:30"
            p.write_text(json.dumps(bad_out, ensure_ascii=False), encoding="utf-8")
            self.assertTrue(any("outside parent" in e for e in build.verify_schedule_json(p)))
            # 2) Unscheduled ('选刷') task with fixed clock subtask is rejected
            bad_flex = json.loads(json.dumps(base))
            extra_task = next(t for t in bad_flex["days"][2]["tasks"] if t.get("tier") == "extra")
            extra_task["subtasks"][0]["time"] = "22:00-23:00"
            p.write_text(json.dumps(bad_flex, ensure_ascii=False), encoding="utf-8")
            self.assertTrue(any("must not have clock subtask" in e for e in build.verify_schedule_json(p)))
            # 3) Overlapping subtasks within parent window are rejected
            bad_ov = json.loads(json.dumps(base))
            bad_ov["days"][2]["tasks"][0]["subtasks"][0]["time"] = "14:00-15:30"
            bad_ov["days"][2]["tasks"][0]["subtasks"][1]["time"] = "15:00-16:00"
            p.write_text(json.dumps(bad_ov, ensure_ascii=False), encoding="utf-8")
            self.assertTrue(any("Overlapping" in e for e in build.verify_schedule_json(p)))
            # 4) Out-of-range hours/minutes and reversed clock spans are rejected on both parent and subtask
            for bad_span in ("25:00-26:00", "18:60-19:00", "18:00-17:00", "24:01-24:30"):
                bad_clock = json.loads(json.dumps(base))
                bad_clock["days"][2]["tasks"][0]["subtasks"][0]["time"] = bad_span
                p.write_text(json.dumps(bad_clock, ensure_ascii=False), encoding="utf-8")
                self.assertTrue(any("Invalid subtask clock span" in e for e in build.verify_schedule_json(p)), bad_span)
            bad_parent = json.loads(json.dumps(base))
            bad_parent["days"][2]["tasks"][0]["time"] = "00:00-26:00"
            p.write_text(json.dumps(bad_parent, ensure_ascii=False), encoding="utf-8")
            self.assertTrue(any("Invalid parent clock span" in e for e in build.verify_schedule_json(p)))
            # 5) Hours mismatching fixed clock span (>0.15h) is rejected
            bad_hours = json.loads(json.dumps(base))
            bad_hours["days"][2]["tasks"][0]["hours"] = 1.0
            p.write_text(json.dumps(bad_hours, ensure_ascii=False), encoding="utf-8")
            self.assertTrue(any("mismatches clock span" in e for e in build.verify_schedule_json(p)))
            # 6) Disallowed >=60-minute MM:SS video timestamps and unnormalized video ts are rejected
            bad_ts = json.loads(json.dumps(base))
            bad_ts["subjects"][0]["videos"][0]["ts"] = "07:00-64:00"
            p.write_text(json.dumps(bad_ts, ensure_ascii=False), encoding="utf-8")
            errs = build.verify_schedule_json(p)
            self.assertTrue(any("Disallowed >=60-minute MM:SS" in e for e in errs))
            self.assertTrue(any("Unnormalized video ts" in e for e in errs))

    @classmethod
    def setUpClass(cls):
        build.main()
        cls.server = serve.ThreadingHTTPServer(("127.0.0.1", 0), serve.make_handler(ROOT / "dist", 0, quiet=True))
        cls.server.server_port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def request(self, method, path, headers=None, body=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        connection.request(method, path, body=body, headers=headers or {})
        response = connection.getresponse()
        payload = response.read()
        connection.close()
        return response.status, response.getheaders(), payload

    def test_loopback_api_origin_and_preview(self):
        status, headers, payload = self.request("GET", "/api/health", {"Origin": "https://dou307.github.io"})
        self.assertEqual(status, 200)
        self.assertIn(b'"ok": true', payload)
        self.assertTrue(any(key.lower() == "access-control-allow-origin" and value == "https://dou307.github.io" for key, value in headers))

        status, _, _ = self.request("GET", "/api/health", {"Origin": "https://evil.example"})
        self.assertEqual(status, 403)

        status, _, payload = self.request("GET", "/api/preview-md?id=unknown-resource", {"Origin": "https://dou307.github.io"})
        self.assertEqual(status, 404)
        self.assertIn(b"Unknown resourceId", payload)

        status, _, _ = self.request("GET", "/api/preview-md?id=..%2F..%2Fsecret", {"Origin": "https://dou307.github.io"})
        self.assertEqual(status, 404)

    def test_post_rejection_and_open_is_mocked(self):
        body = json.dumps({"resourceId": "unknown-resource"}).encode("utf-8")
        status, _, _ = self.request(
            "POST",
            "/api/open",
            {"Origin": "https://dou307.github.io", "Content-Type": "application/json", "Content-Length": str(len(body))},
            body,
        )
        self.assertEqual(status, 404)

        resources_path = ROOT / "local" / "resources.json"
        if resources_path.exists():
            resources = json.loads(resources_path.read_text(encoding="utf-8"))
            resource_id = next(iter(resources))
            with mock.patch.object(serve, "open_local_target") as opener:
                opener.return_value = "system"
                body = json.dumps({"resourceId": resource_id}).encode("utf-8")
                status, _, payload = self.request(
                    "POST",
                    "/api/open",
                    {"Origin": "https://dou307.github.io", "Content-Type": "application/json", "Content-Length": str(len(body))},
                    body,
                )
                self.assertEqual(status, 200)
                self.assertIn(b'"ok": true', payload)
                opener.assert_called_once()

    def test_obsidian_uri_resolution(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            vault = root / "Vault"
            vault.mkdir()
            (vault / "Main.md").write_text("# main", encoding="utf-8")
            (vault / "Mapped" / "Dir.md").parent.mkdir()
            (vault / "Mapped" / "Dir.md").write_text("# dir", encoding="utf-8")
            (vault / "Mapped File.md").write_text("# file", encoding="utf-8")
            source = root / "source"
            source.mkdir()
            direct = vault / "Main.md"
            mapped_dir_source = source / "notes" / "Dir.md"
            mapped_dir_source.parent.mkdir(parents=True)
            mapped_dir_source.write_text("# dir", encoding="utf-8")
            mapped_file_source = source / "renamed.md"
            mapped_file_source.write_text("# file", encoding="utf-8")

            config = {
                "vaultName": "Study Vault",
                "vaultRoot": str(vault),
                "dirMappings": [
                    {"sourcePrefix": str(source / "notes"), "vaultPrefix": "Mapped"},
                ],
                "fileMappings": [
                    {"sourcePath": str(mapped_file_source), "vaultFile": "Mapped File.md"},
                ],
            }
            self.assertEqual(
                serve.resolve_obsidian_uri(direct, config),
                "obsidian://open?vault=Study%20Vault&file=Main.md",
            )
            self.assertEqual(
                serve.resolve_obsidian_uri(mapped_dir_source, config),
                "obsidian://open?vault=Study%20Vault&file=Mapped%2FDir.md",
            )
            self.assertEqual(
                serve.resolve_obsidian_uri(mapped_file_source, config),
                "obsidian://open?vault=Study%20Vault&file=Mapped%20File.md",
            )
            self.assertIsNone(serve.resolve_obsidian_uri(vault / "file.pdf", config))
            directory = vault / "Mapped"
            self.assertIsNone(serve.resolve_obsidian_uri(directory, config))

            # Reject directory disguised with .md suffix
            fake_dir = vault / "Folder.md"
            fake_dir.mkdir()
            self.assertIsNone(serve.resolve_obsidian_uri(fake_dir, config))

            # Reject nonexistent source path even when vault target exists
            missing_src = source / "ghost.md"
            ghost_cfg = {
                **config,
                "fileMappings": [{"sourcePath": str(missing_src), "vaultFile": "Mapped File.md"}],
            }
            self.assertIsNone(serve.resolve_obsidian_uri(missing_src, ghost_cfg))

            # Reject vault path traversal (../Outside.md)
            outside = root / "Outside.md"
            outside.write_text("# outside", encoding="utf-8")
            traversal_src = source / "escape.md"
            traversal_src.write_text("# escape", encoding="utf-8")
            traversal_cfg = {
                **config,
                "fileMappings": [{"sourcePath": str(traversal_src), "vaultFile": "../Outside.md"}],
            }
            self.assertIsNone(serve.resolve_obsidian_uri(traversal_src, traversal_cfg))

            # Reject unwhitelisted direct helper call
            with self.assertRaises(PermissionError):
                serve.open_local_target(direct)


if __name__ == "__main__":
    unittest.main()

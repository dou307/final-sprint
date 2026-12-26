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


if __name__ == "__main__":
    unittest.main()

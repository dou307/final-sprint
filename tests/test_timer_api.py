import json
import select
import socket
import tempfile
import threading
import time
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path

import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import serve  # noqa: E402


class TimerApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.static_dir = Path(cls.temp_dir.name)
        (cls.static_dir / "index.html").write_text("<!doctype html>", encoding="utf-8")
        cls.original_state_path = serve.TIMER_STATE_PATH
        serve.TIMER_STATE_PATH = cls.static_dir / "timer-state.json"
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), serve.make_handler(cls.static_dir, 0, quiet=True))
        cls.port = cls.server.server_address[1]
        cls.server.RequestHandlerClass = serve.make_handler(cls.static_dir, cls.port, quiet=True)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)
        serve.TIMER_STATE_PATH = cls.original_state_path
        cls.temp_dir.cleanup()

    def request(self, method, path, payload=None, origin=None, headers=None):
        connection = HTTPConnection("127.0.0.1", self.port, timeout=3)
        request_headers = {"Content-Type": "application/json"} if payload is not None else {}
        if origin:
            request_headers["Origin"] = origin
        request_headers.update(headers or {})
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
        connection.request(method, path, body=body, headers=request_headers)
        response = connection.getresponse()
        raw = response.read()
        response_headers = {key.lower(): value for key, value in response.getheaders()}
        connection.close()
        return response.status, response_headers, json.loads(raw.decode("utf-8")) if raw else None

    def test_get_and_post_sanitize_and_merge(self):
        status, _, payload = self.request("GET", "/api/timer", origin=f"http://127.0.0.1:{self.port + 17}")
        self.assertEqual(status, 200)
        self.assertTrue(payload["ok"])
        self.assertIsNone(payload["timer"])

        first = {
            "version": 2,
            "updatedAt": 100,
            "revision": 1,
            "source": "hub",
            "mode": "task",
            "seconds": 1200,
            "totalSeconds": 1500,
            "dayTasks": [{"id": "a", "title": "主站任务", "minutes": 25, "secret": "drop"}],
            "focusEvents": [{"id": "same", "subject": "os", "date": "2026-12-29", "minutes": 5, "at": 100}],
            "taskCompletions": [],
            "unknown": "drop",
        }
        status, _, payload = self.request("POST", "/api/timer", first, origin=f"http://localhost:{self.port + 19}")
        self.assertEqual(status, 200)
        self.assertEqual(payload["timer"]["dayTasks"][0]["id"], "a")
        self.assertNotIn("secret", payload["timer"]["dayTasks"][0])
        self.assertNotIn("unknown", payload["timer"])

        second = {
            "version": 2,
            "updatedAt": 200,
            "revision": 2,
            "source": "cn",
            "mode": "preset",
            "seconds": 600,
            "dayTasks": [],
            "todayFocusMinutes": 30,
            "focusEvents": [
                {"id": "same", "subject": "os", "date": "2026-12-29", "minutes": 5, "at": 100},
                {"id": "new", "subject": "cn", "date": "2026-12-29", "minutes": 8, "at": 200},
            ],
            "taskCompletions": [{"id": "done", "taskId": "a", "completed": True, "at": 200}],
        }
        status, _, payload = self.request("POST", "/api/timer", second, origin=f"http://127.0.0.1:{self.port + 20}")
        self.assertEqual(status, 200)
        merged = payload["timer"]
        self.assertEqual(merged["seconds"], 600)
        self.assertEqual(merged["dayTasks"][0]["id"], "a")
        self.assertEqual({event["id"] for event in merged["focusEvents"]}, {"same", "new"})
        self.assertEqual({event["id"] for event in merged["taskCompletions"]}, {"done"})
        self.assertEqual(merged["todayFocusMinutes"], 30)

    def test_origin_boundary_and_private_network_preflight(self):
        status, _, _ = self.request("GET", "/api/timer", origin="https://untrusted.example")
        self.assertEqual(status, 403)
        status, _, _ = self.request("GET", "/api/health", origin=f"http://localhost:{self.port + 99}")
        self.assertEqual(status, 200)
        status, _, _ = self.request("GET", "/api/private-exams", origin=f"http://localhost:{self.port + 99}")
        self.assertEqual(status, 403)

        status, response_headers, _ = self.request(
            "OPTIONS",
            "/api/timer",
            origin=f"http://127.0.0.1:{self.port + 31}",
            headers={"Access-Control-Request-Private-Network": "true"},
        )
        self.assertEqual(status, 204)
        self.assertEqual(response_headers.get("access-control-allow-private-network"), "true")

    def test_body_limit(self):
        connection = HTTPConnection("127.0.0.1", self.port, timeout=3)
        body = b"x" * 65537
        connection.request(
            "POST",
            "/api/timer",
            body=body,
            headers={"Content-Type": "application/json", "Origin": f"http://127.0.0.1:{self.port + 2}"},
        )
        response = connection.getresponse()
        self.assertEqual(response.status, 400)
        response.read()
        connection.close()

    def test_invalid_content_length_and_slow_drain_budget(self):
        origin = f"http://127.0.0.1:{self.port}"
        for path in ("/api/timer", "/api/open", "/api/reveal"):
            for bad_cl, payload in (("+2", b"{}"), ("0_2", b"{}"), ("abc", b"{}"), ("abc", b"x" * 65537)):
                with socket.create_connection(("127.0.0.1", self.port), timeout=3) as sock:
                    req = (
                        f"POST {path} HTTP/1.1\r\n"
                        f"Host: 127.0.0.1:{self.port}\r\n"
                        f"Origin: {origin}\r\n"
                        f"Content-Type: application/json\r\n"
                        f"Content-Length: {bad_cl}\r\n"
                        f"\r\n"
                    ).encode("ascii") + payload
                    sock.sendall(req)
                    chunks = []
                    while True:
                        data = sock.recv(4096)
                        if not data:
                            break
                        chunks.append(data)
                    raw_resp = b"".join(chunks)
                    self.assertTrue(raw_resp.startswith(b"HTTP/1.0 400 "), (path, bad_cl, raw_resp[:80]))

        # Slow trickle exceeding body limit must respond 400 within total drain budget rather than blocking indefinitely
        started = time.monotonic()
        with socket.create_connection(("127.0.0.1", self.port), timeout=3) as sock:
            headers = (
                f"POST /api/timer HTTP/1.1\r\n"
                f"Host: 127.0.0.1:{self.port}\r\n"
                f"Origin: {origin}\r\n"
                f"Content-Type: application/json\r\n"
                f"Content-Length: 100000\r\n"
                f"\r\n"
            ).encode("ascii")
            sock.sendall(headers)
            resp = b""
            for _ in range(20):
                readable, _, _ = select.select([sock], [], [], 0.06)
                if readable:
                    chunk = sock.recv(4096)
                    if not chunk:
                        break
                    resp += chunk
                    if b"Invalid request body" in resp:
                        break
                    continue
                try:
                    sock.sendall(b"x" * 16)
                except OSError:
                    break
            sock.settimeout(1.0)
            while b"Invalid request body" not in resp:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                resp += chunk
        elapsed = time.monotonic() - started
        self.assertTrue(resp.startswith(b"HTTP/1.0 400 "), resp[:80])
        self.assertLess(elapsed, 0.75)


if __name__ == "__main__":
    unittest.main()

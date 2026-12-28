import http.client
import json
import socket
import tempfile
import threading
import unittest
from pathlib import Path

from orbit.cluster import Cluster
from orbit.console import Dashboard
from orbit.network import WorkerPort, receive, send


class TransportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.c = Cluster(Path(tmp.name) / "tasks.db")
        self.addCleanup(self.c.db.close)
        self.port = WorkerPort(("127.0.0.1", 0), self.c, "test-token")
        self.ui = Dashboard(0, self.c, None, self.port.server_address[1])
        for s in (self.port, self.ui):
            threading.Thread(target=s.serve_forever, args=(0.05,), daemon=True).start()
            self.addCleanup(s.server_close)
            self.addCleanup(s.shutdown)

    def test_local_only(self):
        with self.assertRaises(ValueError):
            WorkerPort(("0.0.0.0", 0), self.c, "x")
        conn = http.client.HTTPConnection("127.0.0.1", self.ui.server_port, timeout=3)
        self.addCleanup(conn.close)
        for headers in ({"Host": "another.site"}, {"Origin": "https://remote.invalid"}):
            conn.request("GET", "/api/state", headers=headers)
            self.assertEqual(conn.getresponse().status, 403)
        conn.request("POST", "/api/jobs", b"{}", {"Content-Type": "application/json"})
        self.assertEqual(conn.getresponse().status, 403)

    def test_wrong_join_token(self):
        with (
            socket.create_connection(self.port.server_address, timeout=3) as s,
            s.makefile("rb") as f,
        ):
            send(s, dict(name="test", token="wrong", stats={}))
            self.assertIn("error", receive(f))
        self.assertEqual(len(self.c.workers), 0)

    def test_http_submit_worker_and_report(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.ui.server_port, timeout=3)
        self.addCleanup(conn.close)
        conn.request(
            "POST",
            "/api/jobs",
            json.dumps({"kind": "pi", "total": 1}),
            {"Content-Type": "application/json", "X-Orbit": "console"},
        )
        jid = json.loads(conn.getresponse().read())["id"]
        with (
            socket.create_connection(self.port.server_address, timeout=3) as s,
            s.makefile("rb") as f,
        ):
            send(s, dict(name="test", token="test-token", stats={}))
            task = receive(f)["task"]
            send(s, dict(nonce=task["nonce"], data=117000, stats={}))
            self.assertIsNone(receive(f)["task"])
        conn.request("GET", f"/api/jobs/{jid}/report.json")
        self.assertEqual(json.loads(conn.getresponse().read())["result"]["inside"], 117000)

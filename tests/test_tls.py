"""A complete host-to-worker integration test with the normal LAN protocol."""

import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import orbit.network as net
from orbit.cluster import Cluster
from orbit.workloads import SAMPLES

ROOT = Path(__file__).resolve().parents[1]


class NetworkTests(unittest.TestCase):
    def test_discovery_selects_matching_coordinator(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        stop = threading.Event()

        def respond():
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                while not stop.wait(0.03):
                    for msg in [b"orbit/1 other 9234", b"orbit/1 expected 9417"]:
                        s.sendto(msg, ("127.0.0.1", port))

        with patch.object(net, "BEACON", port):
            t = threading.Thread(target=respond, daemon=True)
            t.start()
            try:
                self.assertEqual(net.discover("expected", 2), ("127.0.0.1", 9417))
            finally:
                stop.set()
                t.join()

    def test_tls_worker_process(self):
        if not shutil.which("openssl"):
            try:
                __import__("cryptography")
            except ImportError:
                self.skipTest("Install cryptography for LAN tests without OpenSSL")
        tls, pin = net.identity()
        token = secrets.token_urlsafe(24)
        with tempfile.TemporaryDirectory() as tmp:
            c = Cluster(Path(tmp) / "test.db")
            try:
                jid = c.submit("pi", 3)
                with net.WorkerPort(("127.0.0.1", 0), c, token, tls) as server:
                    threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True).start()
                    cmd = [
                        sys.executable,
                        str(ROOT / "run.py"),
                        "join",
                        "--name",
                        "tester",
                        "--host",
                        "127.0.0.1",
                        "--port",
                        str(server.server_address[1]),
                    ]
                    try:
                        bad = subprocess.run(
                            cmd,
                            env={**os.environ, "ORBIT_JOIN": "a" * 43 + "." + token},
                            timeout=10,
                            capture_output=True,
                        )
                        self.assertNotEqual(bad.returncode, 0)
                        self.assertIn(b"Certificate mismatch", bad.stderr)
                        self.assertFalse(c.workers)
                        p = subprocess.Popen(
                            cmd,
                            env={**os.environ, "ORBIT_JOIN": pin + "." + token},
                            stdout=subprocess.DEVNULL,
                        )
                        try:
                            deadline = time.monotonic() + 20
                            while time.monotonic() < deadline and not c.jobs[jid].finished:
                                time.sleep(0.05)
                            self.assertEqual(c.report(jid)["result"]["samples"], 3 * SAMPLES)
                        finally:
                            p.terminate()
                            p.wait(timeout=5)
                            until = time.monotonic() + 3
                            while (
                                any(w.online for w in c.workers.values())
                                and time.monotonic() < until
                            ):
                                time.sleep(0.01)
                    finally:
                        server.shutdown()
            finally:
                c.db.close()

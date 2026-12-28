"""Loopback-only browser console, local worker supervision and media export."""

import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from .workloads import HEIGHT, WIDTH, gif_frames, palette

WEB = Path(__file__).resolve().parent / "web"
RUN = WEB.parents[1] / "run.py"


class LocalPool:
    def __init__(self, port, token):
        self.procs = {}
        self.port = port
        self.token = token
        self.lock = threading.RLock()
        self.closing = False

    def spawn(self, name=None):
        with self.lock:
            if self.closing:
                raise ValueError("Cluster shutting down")
            if not name:
                name = next(
                    (f"node-{i:02}" for i in range(1, 33) if f"node-{i:02}" not in self.procs), None
                )
            if not name:
                raise ValueError("Limit of 32 local processes")
            if name in self.procs and self.procs[name].poll() is None:
                raise ValueError("Already running")
            if name not in self.procs and not re.fullmatch(r"node-(0[1-9]|[12][0-9]|3[0-2])", name):
                raise ValueError("Unknown local worker")
            self.procs[name] = subprocess.Popen(
                [sys.executable, str(RUN), "_local", "--port", str(self.port), "--name", name],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                env={**os.environ, "ORBIT_JOIN": self.token},
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            return name

    def stop(self, name):
        with self.lock:
            if name not in self.procs:
                raise ValueError("Unknown worker")
            p = self.procs[name]
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()

    def close(self):
        with self.lock:
            self.closing = True
            for name in self.procs:
                self.stop(name)


def encode_mp4(frames, path):
    colors = palette()
    table = [bytes(colors[i : i + 3]) for i in range(0, 768, 3)]
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        f"{WIDTH}x{HEIGHT}",
        "-framerate",
        "10",
        "-i",
        "pipe:0",
        "-pix_fmt",
        "yuv420p",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-movflags",
        "+faststart",
        str(path),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
        try:
            for frame in frames:
                p.stdin.write(b"".join(map(table.__getitem__, frame)))
            p.stdin.close()
            if p.wait(timeout=90):
                raise ValueError("FFmpeg needs an H.264 encoder. Try GIF export.")
        finally:
            if p.poll() is None:
                p.kill()


class Dashboard(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port, cluster, pool, worker_port):
        self.cluster, self.pool, self.worker_port = cluster, pool, worker_port
        self.export = threading.Lock()
        self.ffmpeg = bool(shutil.which("ffmpeg"))
        super().__init__(("127.0.0.1", port), Handler)


class Handler(BaseHTTPRequestHandler):
    timeout = 15

    def log_message(self, *args):
        pass

    def authorized(self):
        port = self.server.server_port
        return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}") and (
            "Origin" not in self.headers
            or self.headers["Origin"] == "http://" + self.headers["Host"]
        )

    def respond(self, body, mime="application/json", status=200, filename=None):
        if not isinstance(body, bytes):
            body = json.dumps(body, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'",
        )
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self.authorized():
            return self.respond({"error": "Local access only"}, status=403)
        c = self.server.cluster
        path = urlsplit(self.path).path
        if path == "/api/state":
            state = c.snapshot()
            state.update(workerPort=self.server.worker_port, mp4=self.server.ffmpeg)
            return self.respond(state)
        match = re.fullmatch(
            r"/api/jobs/([0-9]{1,10})/(report.json|output.gif|output.mp4|preview.gif)", path
        )
        if match:
            jid, kind = int(match[1]), match[2]
            try:
                report = c.report(jid)
                if kind == "report.json":
                    return self.respond(report, filename=f"orbit-{jid}.json")
                if report["kind"] != "render":
                    raise ValueError("Job has no video")
                if not self.server.export.acquire(False):
                    return self.respond({"error": "Export in progress. Retry shortly."}, status=409)
                try:
                    frames = c.rows(jid)
                    if kind == "output.mp4":
                        if not self.server.ffmpeg:
                            raise ValueError("Install FFmpeg or export GIF")
                        with tempfile.TemporaryDirectory() as tmp:
                            path = Path(tmp) / "orbit.mp4"
                            encode_mp4(frames, path)
                            return self.respond(
                                path.read_bytes(), "video/mp4", filename=f"orbit-{jid}.mp4"
                            )
                    preview = kind == "preview.gif"
                    if preview and len(frames) > 24:
                        frames = [frames[i * len(frames) // 24] for i in range(24)]
                    return self.respond(
                        b"".join(gif_frames(frames)),
                        "image/gif",
                        filename=None if preview else f"orbit-{jid}.gif",
                    )
                finally:
                    self.server.export.release()
            except (ValueError, OSError, subprocess.SubprocessError) as e:
                return self.respond({"error": str(e)}, status=400)
        if path == "/":
            path = "/index.html"
        file = (WEB / path[1:]).resolve()
        if WEB in file.parents and file.is_file():
            return self.respond(
                file.read_bytes(),
                {
                    ".js": "text/javascript",
                    ".css": "text/css",
                    ".svg": "image/svg+xml",
                    ".woff": "font/woff",
                }.get(
                    file.suffix, mimetypes.guess_type(str(file))[0] or "application/octet-stream"
                ),
            )
        self.respond({"error": "Unknown route"}, status=404)

    def do_POST(self):
        if (
            not self.authorized()
            or self.headers.get("X-Orbit") != "console"
            or self.headers.get_content_type() != "application/json"
        ):
            return self.respond({"error": "Local console only"}, status=403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 4096:
                raise ValueError("Invalid request size")
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError("Expected object")
            c = self.server.cluster
            if self.path == "/api/jobs":
                jid = c.submit(data["kind"], data["total"], data.get("name", ""))
                return self.respond({"id": jid})
            if self.path == "/api/control":
                c.control(data["id"], data["action"])
            elif self.path == "/api/local" and self.server.pool:
                pool = self.server.pool
                if data["action"] == "add":
                    return self.respond({"name": pool.spawn()})
                if data["action"] == "stop":
                    pool.stop(data["name"])
                elif data["action"] == "start" and data["name"] in pool.procs:
                    pool.spawn(data["name"])
                else:
                    raise ValueError("Unknown action")
            else:
                raise ValueError("Unknown route")
            self.respond({"ok": True})
        except (KeyError, ValueError, TypeError, RecursionError) as e:
            self.respond({"error": str(e)}, status=400)

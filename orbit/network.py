"""Private worker channel and opt-in IPv4 LAN announcements."""

import base64
import datetime as dt
import getpass
import hashlib
import json
import os
import platform
import random
import secrets
import shutil
import socket
import socketserver
import ssl
import subprocess
import tempfile
import time
from pathlib import Path

from .cluster import metrics
from .workloads import compute, native_kernel

BEACON = 41917
MAX_PACKET = 96_000
IDLE = 0.55


def identity():
    """Ephemeral cluster certificate. Workers pin the exact DER bytes by SHA-256."""
    with tempfile.TemporaryDirectory() as tmp:
        key, cert = Path(tmp) / "key.pem", Path(tmp) / "certificate.pem"
        if shutil.which("openssl"):
            subprocess.run(
                [
                    "openssl",
                    "req",
                    "-x509",
                    "-newkey",
                    "rsa:2048",
                    "-nodes",
                    "-days",
                    "7",
                    "-keyout",
                    str(key),
                    "-out",
                    str(cert),
                    "-subj",
                    "/CN=orbit.local",
                ],
                check=True,
                capture_output=True,
            )
        else:
            try:
                from cryptography import x509
                from cryptography.hazmat.primitives import hashes, serialization
                from cryptography.hazmat.primitives.asymmetric import rsa
            except ImportError:
                raise SystemExit("LAN hosting needs OpenSSL or: python -m pip install cryptography")
            k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            cn = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "orbit.local")])
            now = dt.datetime.now(dt.timezone.utc)
            c = (
                x509.CertificateBuilder()
                .subject_name(cn)
                .issuer_name(cn)
                .public_key(k.public_key())
                .serial_number(x509.random_serial_number())
                .not_valid_before(now)
                .not_valid_after(now + dt.timedelta(days=7))
                .sign(k, hashes.SHA256())
            )
            key.write_bytes(
                k.private_bytes(
                    serialization.Encoding.PEM,
                    serialization.PrivateFormat.PKCS8,
                    serialization.NoEncryption(),
                )
            )
            cert.write_bytes(c.public_bytes(serialization.Encoding.PEM))
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        ctx.load_cert_chain(cert, key)
        der = ssl.PEM_cert_to_DER_cert(cert.read_text())
        return ctx, fingerprint(der)


def fingerprint(der):
    return base64.urlsafe_b64encode(hashlib.sha256(der).digest()).decode().rstrip("=")


def announce(stop, pin, port):
    message = f"orbit/1 {pin} {port}".encode()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        while not stop.is_set():
            try:
                sock.sendto(message, ("255.255.255.255", BEACON))
            except OSError:
                pass  # Direct --host also works on networks that block broadcasts.
            stop.wait(2)


def discover(pin, timeout=8):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("", BEACON))
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            s.settimeout(max(0.01, end - time.monotonic()))
            packet, addr = s.recvfrom(256)
            fields = packet.split()
            if (
                len(fields) == 3
                and fields[:2] == [b"orbit/1", pin.encode()]
                and fields[2].isdigit()
            ):
                if 0 < int(fields[2]) < 65536:
                    return addr[0], int(fields[2])
    raise TimeoutError("No matching cluster")


class Monitor:
    def __init__(self):
        self.cache = {"cores": os.cpu_count()}
        self.last = self.last_gpu = -100
        self.previous = None
        self.nvidia = shutil.which("nvidia-smi")
        try:
            import psutil

            self.psutil = psutil
            psutil.cpu_percent()
        except ImportError:
            self.psutil = None

    def read(self):
        now = time.monotonic()
        if now - self.last > 1:
            self.last = now
            try:
                if self.psutil:
                    m = self.psutil.virtual_memory()
                    self.cache.update(
                        cpu=self.psutil.cpu_percent(), ram=m.percent, memory=m.total / 2**30
                    )
                elif platform.system() == "Linux":
                    cpu = list(
                        map(int, Path("/proc/stat").read_text().splitlines()[0].split()[1:9])
                    )
                    total, idle = sum(cpu), cpu[3] + cpu[4]
                    if self.previous and total > self.previous[0]:
                        self.cache["cpu"] = 100 * (
                            1 - (idle - self.previous[1]) / (total - self.previous[0])
                        )
                    self.previous = total, idle
                    mem = {
                        r.split(":")[0]: int(r.split()[1])
                        for r in Path("/proc/meminfo").read_text().splitlines()
                    }
                    self.cache.update(
                        ram=100 * (1 - mem["MemAvailable"] / mem["MemTotal"]),
                        memory=mem["MemTotal"] / 2**20,
                    )
                elif platform.system() == "Windows":
                    import ctypes as ct

                    kernel = ct.windll.kernel32
                    idle, system, user = (ct.c_ulonglong() for _ in range(3))
                    if kernel.GetSystemTimes(ct.byref(idle), ct.byref(system), ct.byref(user)):
                        total = system.value + user.value
                        if self.previous and total > self.previous[0]:
                            self.cache["cpu"] = 100 * (
                                1 - (idle.value - self.previous[1]) / (total - self.previous[0])
                            )
                        self.previous = total, idle.value
                    mem = (ct.c_ulonglong * 8)()
                    mem[0] = ct.sizeof(mem)
                    if kernel.GlobalMemoryStatusEx(ct.byref(mem)):
                        self.cache.update(ram=mem[0] >> 32, memory=mem[1] / 2**30)
            except (OSError, ValueError, KeyError):
                pass
        if self.nvidia and now - self.last_gpu > 5:
            self.last_gpu = now
            try:
                out = subprocess.check_output(
                    [self.nvidia, "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"],
                    timeout=2,
                    stderr=subprocess.DEVNULL,
                )
                self.cache["gpu"] = max(map(int, out.splitlines()))
            except (OSError, ValueError, subprocess.SubprocessError):
                self.nvidia = None
        return self.cache.copy()


def send(sock, obj):
    sock.sendall(json.dumps(obj, separators=(",", ":"), allow_nan=False).encode() + b"\n")


def receive(file):
    buf = file.readline(MAX_PACKET + 1)
    if not buf or not buf.endswith(b"\n") or len(buf) > MAX_PACKET:
        raise ConnectionError("Channel closed or oversized packet")
    obj = json.loads(buf)
    if not isinstance(obj, dict):
        raise ValueError("Expected object")
    return obj


class WorkerPort(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 128

    def __init__(self, addr, cluster, token, tls=None):
        if not tls and addr[0] != "127.0.0.1":
            raise ValueError("Plaintext workers must be local")
        self.cluster, self.token, self.tls = cluster, token, tls
        self.monitor = Monitor() if cluster.demo else None
        self.local_stats = self.monitor.read() if self.monitor else None
        super().__init__(addr, WorkerHandler)


class WorkerHandler(socketserver.BaseRequestHandler):
    def handle(self):
        s = self.request
        s.settimeout(6)
        c, w = self.server.cluster, None
        try:
            if self.server.tls:
                s = self.server.tls.wrap_socket(s, server_side=True)
            with s.makefile("rb") as f:
                hello = receive(f)
                token = hello.get("token")
                if not isinstance(token, str) or not secrets.compare_digest(
                    token.encode(), self.server.token.encode()
                ):
                    send(s, {"error": "Join code rejected"})
                    return
                try:
                    w = c.connect(
                        hello.get("name"),
                        hello.get("system"),
                        self.server.local_stats or hello.get("stats"),
                    )
                except ValueError as e:
                    send(s, {"error": str(e)})
                    return
                while True:
                    task = c.pull(w)
                    s.settimeout(20 if task else 6)
                    send(s, {"task": task})
                    reply = receive(f)
                    w.stats = metrics(self.server.local_stats or reply.get("stats"))
                    if task:
                        c.finish(w, reply.get("nonce"), reply.get("data"))
        except (OSError, ValueError, TypeError, RecursionError, OverflowError):
            pass
        finally:
            if w:
                c.disconnect(w)
            s.close()


def join(name, host, port, demo=False):
    code = os.environ.get("ORBIT_JOIN") or getpass.getpass("Private join code: ")
    if demo:
        if host != "127.0.0.1":
            raise SystemExit("Local demo only")
        pin, token = None, code
    else:
        pin, _, token = code.strip().partition(".")
        if len(pin) != 43 or len(token) < 24:
            raise SystemExit("Paste the complete join code from the host.")
        if not host:
            print("Looking for a matching Orbit coordinator…", flush=True)
            try:
                host, port = discover(pin)
            except OSError:
                raise SystemExit(
                    "Discovery failed. Specify --host with the coordinator LAN address."
                )
    monitor = None if demo else Monitor()
    native_kernel()  # Report a misconfigured native library before accepting tasks.
    backoff = 1
    while True:
        try:
            with socket.create_connection((host, port), timeout=8) as raw:
                sock = raw
                if pin:
                    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
                    # The invitation contains the exact server pin. Verify before sending anything.
                    ctx.check_hostname = False
                    ctx.verify_mode = ssl.CERT_NONE
                    sock = ctx.wrap_socket(raw, server_hostname=host)
                    if not secrets.compare_digest(pin, fingerprint(sock.getpeercert(True))):
                        sock.close()
                        raise SystemExit("Certificate mismatch. Ask the host for the current code.")
                with sock, sock.makefile("rb") as f:

                    def read_stats():
                        return monitor.read() if monitor else {}

                    send(
                        sock,
                        dict(token=token, name=name, system=platform.system(), stats=read_stats()),
                    )
                    first = True
                    while True:
                        msg = receive(f)
                        if msg.get("error"):
                            raise SystemExit(msg["error"])
                        if first:
                            print(f"{name} joined {host}:{port}. Ctrl+C to leave.", flush=True)
                            first = False
                        backoff = 1
                        task = msg["task"]
                        if task:
                            data = compute(task["kind"], task["part"], task["total"])
                            if demo:
                                time.sleep(random.uniform(1.1, 2.2))
                            send(sock, dict(nonce=task["nonce"], data=data, stats=read_stats()))
                        else:
                            time.sleep(IDLE)
                            send(sock, dict(stats=read_stats()))
        except OSError as e:
            if demo:
                return
            print(f"Lost contact ({e}). Reconnecting in {backoff}s…", flush=True)
            time.sleep(backoff)
            backoff = min(15, 2 * backoff)

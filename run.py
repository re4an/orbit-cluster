"""Run a local cluster, host a private LAN cluster, or join as a worker."""

import argparse
import secrets
import signal
import tempfile
import threading
import webbrowser
from contextlib import ExitStack
from pathlib import Path

from orbit.cluster import Cluster
from orbit.console import Dashboard, LocalPool
from orbit.network import WorkerPort, announce, identity, join


def background(fn, *args):
    t = threading.Thread(target=fn, args=args, daemon=True)
    t.start()
    return t


def serve(args, directory):
    demo = args.mode == "demo"
    token = secrets.token_urlsafe(24)
    ctx, pin = (None, None) if demo else identity()
    c = Cluster(Path(directory) / "orbit.sqlite3", demo)
    stop = threading.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stop.set())
    with ExitStack() as stack:
        bind = "127.0.0.1" if demo else args.bind
        channel = stack.enter_context(WorkerPort((bind, args.port), c, token, ctx))
        port = channel.server_address[1]
        pool = LocalPool(port, token) if demo else None
        ui = stack.enter_context(Dashboard(args.ui, c, pool, port))
        for server in (channel, ui):
            background(server.serve_forever, 0.1)
            stack.callback(server.shutdown)
        if demo:
            stack.callback(pool.close)
            if not args.empty and not c.jobs:
                c.submit("pi", 420, "Monte Carlo π")
                c.submit("digits", 320, "Digit recognition")
                c.submit("render", 240, "Fractal animation")
            for _ in range(args.workers):
                pool.spawn()
            print(
                f"Local demo · {args.workers} worker processes on this machine. Tasks paced for visibility."
            )
        else:
            if not args.no_discovery:
                background(announce, stop, pin, port)
            print(
                f"Worker port: {bind}:{port} (TLS)\nPrivate join code for this session:\n{pin}.{token}"
            )
            print("Keep this code private. Only share it with trusted participants.")
        url = f"http://127.0.0.1:{ui.server_port}"
        print(f"Dashboard: {url}\nPress Ctrl+C to stop Orbit.", flush=True)
        if not args.no_browser:
            background(webbrowser.open, url)
        while not stop.is_set():
            if channel.monitor:
                channel.local_stats = channel.monitor.read()
            c.sample()
            stop.wait(1)
        # Close the listeners before releasing the store. Remote handlers are daemons.
        stop.set()
    if demo:
        with c.lock:
            c.db.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", nargs="?", default="demo", choices=["demo", "host", "join", "_local"])
    p.add_argument("--ui", type=int, default=9416, help="Local console port")
    p.add_argument("--port", type=int, default=9417, help="Worker port")
    p.add_argument("--bind", default="0.0.0.0", help="Host listener address")
    p.add_argument("--workers", type=int, default=20, help="Local processes (1–32)")
    p.add_argument("--no-browser", action="store_true")
    p.add_argument("--empty", action="store_true", help="Skip demo jobs")
    p.add_argument("--data", help="Database directory. Default: temporary demo or .orbit/ on host")
    p.add_argument("--no-discovery", action="store_true", help="Skip LAN broadcasts")
    p.add_argument("--name", default="node-" + secrets.token_hex(3), help="Worker label")
    p.add_argument("--host", help="Coordinator address instead of discovery")
    a = p.parse_args()
    if not 1 <= a.workers <= 32:
        p.error("Choose 1–32 workers")
    try:
        if a.mode in ("join", "_local"):
            local = a.mode == "_local"
            join(a.name, "127.0.0.1" if local else a.host, a.port, local)
        elif a.mode == "demo" and not a.data:
            with tempfile.TemporaryDirectory(prefix="orbit-") as tmp:
                serve(a, tmp)
        else:
            serve(a, a.data or ".orbit")
    except KeyboardInterrupt:
        pass
    except OSError as e:
        p.exit(1, f"Orbit: {e}\nIf the ports are in use, try --ui 9516 --port 9517.\n")


if __name__ == "__main__":
    main()

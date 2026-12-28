"""Time real Python workers over pinned TLS with demo pacing disabled."""

import argparse
import json
import os
import platform
import secrets
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from orbit.cluster import Cluster
from orbit.network import WorkerPort, identity


def wait_for(test, procs, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if test():
            return
        if any(p.poll() is not None for p in procs):
            raise RuntimeError("A worker exited early")
        time.sleep(0.01)
    raise TimeoutError("Cluster did not finish in time")


def trial(count, tasks, repeats):
    with tempfile.TemporaryDirectory() as tmp:
        cluster = Cluster(Path(tmp) / "results.db")
        tls, pin = identity()
        token = secrets.token_urlsafe(24)
        procs = []
        with WorkerPort(("127.0.0.1", 0), cluster, token, tls) as channel:
            threading.Thread(target=channel.serve_forever, args=(0.1,), daemon=True).start()
            try:
                for i in range(count):
                    cmd = [
                        sys.executable,
                        str(ROOT / "run.py"),
                        "join",
                        "--host",
                        "127.0.0.1",
                        "--port",
                        str(channel.server_address[1]),
                        "--name",
                        f"bench-{i:02}",
                    ]
                    procs.append(
                        subprocess.Popen(
                            cmd,
                            stdout=subprocess.DEVNULL,
                            env={**os.environ, "ORBIT_JOIN": pin + "." + token},
                        )
                    )
                wait_for(lambda: len(cluster.snapshot()["nodes"]) == count, procs, 40)
                durations = []
                results = []
                for _ in range(repeats):
                    jid = cluster.submit("pi", tasks)
                    wait_for(lambda: cluster.jobs[jid].finished, procs, 180)
                    report = cluster.report(jid)
                    assert sum(w["tasks"] for w in report["workers"]) == tasks
                    durations.append(report["elapsed"])
                    results.append(report["result"]["inside"])
                assert len(set(results)) == 1
                return dict(
                    workers=count,
                    durations_s=durations,
                    median_s=statistics.median(durations),
                    inside=results[0],
                )
            finally:
                for proc in procs:
                    proc.terminate()
                for proc in procs:
                    proc.wait(timeout=10)
                channel.shutdown()
                wait_for(lambda: all(not w.online for w in cluster.workers.values()), [], 10)
                cluster.db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, nargs="+", default=[1, 4, 20])
    parser.add_argument("--tasks", type=int, default=180)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--out", type=Path)
    a = parser.parse_args()
    if not all(1 <= n <= 32 for n in a.workers) or not 1 <= a.repeats <= 20:
        parser.error("Use 1–32 processes and 1–20 repeats")
    trials = []
    for n in a.workers:
        item = trial(n, a.tasks, a.repeats)
        trials.append(item)
        print(item, flush=True)
    assert len({r["inside"] for r in trials}) == 1
    if a.out:
        a.out.write_text(
            json.dumps(
                dict(
                    system=platform.system(),
                    cpu_count=os.cpu_count(),
                    python=platform.python_version(),
                    tasks=a.tasks,
                    trials=trials,
                ),
                indent=2,
            )
            + "\n"
        )

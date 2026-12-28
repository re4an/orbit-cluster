"""Single-coordinator pull scheduler. Keep all transitions under one lock."""

import json
import math
import re
import secrets
import sqlite3
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

from .workloads import TYPES, reduce_results, validate


@dataclass
class Job:
    id: int
    name: str
    kind: str
    total: int
    state: str
    created: float
    finished: float | None
    retries: int
    todo: deque = field(default_factory=deque)
    done: int = 0
    result: dict | None = None


@dataclass
class Worker:
    name: str
    system: str
    joined: float = field(default_factory=time.time)
    stats: dict = field(default_factory=dict)
    lease: dict | None = None
    since: float = 0
    online: bool = True
    completed: int = 0
    seconds: float = 0


def metrics(data):
    if not isinstance(data, dict):
        raise ValueError("Bad metrics")

    def bounded(key, upper=100):
        n = data.get(key)
        if type(n) in (int, float) and math.isfinite(n) and 0 <= n <= upper:
            return round(n, 1)
        return None

    return dict(
        cpu=bounded("cpu"),
        ram=bounded("ram"),
        gpu=bounded("gpu"),
        memory=bounded("memory", 1_000_000),
        cores=bounded("cores", 65536),
    )


class Cluster:
    def __init__(self, path, demo=False):
        self.lock = threading.RLock()
        self.demo = demo
        self.started = time.time()
        self.workers = {}
        self.jobs = {}
        self.events = deque(maxlen=300)
        self.history = deque(maxlen=60)
        self.completions = deque()
        self.last_turn = 0
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS jobs (
              id INTEGER PRIMARY KEY, name TEXT, kind TEXT, total INTEGER, state TEXT,
              created REAL, finished REAL, retries INTEGER, summary TEXT);
            CREATE TABLE IF NOT EXISTS parts (
              job INTEGER, idx INTEGER, worker TEXT, seconds REAL, data BLOB,
              PRIMARY KEY (job, idx));
        """)
        for *fields, summary in self.db.execute("SELECT * FROM jobs ORDER BY id"):
            j = Job(*fields)
            completed = {
                i for (i,) in self.db.execute("SELECT idx FROM parts WHERE job=?", (j.id,))
            }
            j.done = len(completed)
            j.result = json.loads(summary) if summary else None
            if not j.finished:
                j.todo = deque(i for i in range(j.total) if i not in completed)
            self.jobs[j.id] = j
        self.log("system", "Coordinator started")
        self.sample()

    def log(self, kind, message):
        with self.lock:
            self.events.appendleft(dict(time=time.time(), kind=kind, message=message))

    def submit(self, kind, total, name=""):
        if not isinstance(kind, str) or kind not in TYPES:
            raise ValueError("Unknown workload")
        if type(total) is not int or not 1 <= total <= 900:
            raise ValueError("Choose 1–900 tasks")
        if not isinstance(name, str) or len(name) > 48 or not name.isprintable():
            raise ValueError("Use up to 48 printable characters")
        name = name.strip() or TYPES[kind][0]
        with self.lock, self.db:
            if sum(not j.finished for j in self.jobs.values()) >= 24:
                raise ValueError("Up to 24 open jobs")
            now = time.time()
            jid = self.db.execute(
                "INSERT INTO jobs VALUES(NULL,?,?,?,'running',?,NULL,0,NULL)",
                (name, kind, total, now),
            ).lastrowid
            self.jobs[jid] = Job(
                jid, name, kind, total, "running", now, None, 0, deque(range(total))
            )
            self.log("job", f"{name} · job #{jid} submitted with {total} tasks")
            return jid

    def control(self, jid, action):
        with self.lock, self.db:
            j = self.jobs.get(jid)
            transitions = {
                ("running", "pause"): "paused",
                ("paused", "resume"): "running",
                ("running", "cancel"): "cancelled",
                ("paused", "cancel"): "cancelled",
            }
            state = transitions.get((j.state, action)) if j else None
            if not state:
                raise ValueError("Job changed. Refresh and try again.")
            j.state = state
            if state == "cancelled":
                j.todo.clear()
                j.finished = time.time()
                self.db.execute("DELETE FROM parts WHERE job=?", (jid,))
                j.done = 0
            self.db.execute(
                "UPDATE jobs SET state=?, finished=? WHERE id=?", (state, j.finished, jid)
            )
            self.log("job", f"{j.name} · job #{jid} {state}")

    def connect(self, name, system, stats):
        with self.lock:
            if not isinstance(name, str) or not re.fullmatch(
                r"[A-Za-z0-9][A-Za-z0-9_.-]{0,31}", name
            ):
                raise ValueError("Use 1–32 letters, digits, dots, underscores or hyphens")
            if not isinstance(system, str) or system not in ("Linux", "Windows", "Darwin"):
                system = "Other"
            old = self.workers.get(name)
            if old and old.online:
                raise ValueError("Node name is in use")
            if not old and len(self.workers) >= 256:
                raise ValueError("Node limit reached")
            w = Worker(name, system, stats=metrics(stats))
            if old:
                w.completed, w.seconds = old.completed, old.seconds
            self.workers[name] = w
            self.log("node", f"{name} connected")
            return w

    def disconnect(self, w):
        with self.lock, self.db:
            if not w.online:
                return
            w.online = False
            self.log("node", f"{w.name} disconnected")
            if w.lease:
                j = self.jobs[w.lease["job"]]
                if not j.finished:
                    part = w.lease["part"]
                    j.todo.appendleft(part)
                    j.retries += 1
                    self.db.execute("UPDATE jobs SET retries=? WHERE id=?", (j.retries, j.id))
                    self.log(
                        "retry", f"{w.name} left · task {part + 1} of job #{j.id} returned to queue"
                    )
                w.lease = None

    def pull(self, w):
        with self.lock:
            if not w.online or w.lease:
                raise ValueError("Node is offline or already busy")
            ready = [j for j in self.jobs.values() if j.state == "running" and j.todo]
            if not ready:
                return None
            # Rotate jobs on each pull. Fast workers pull more often.
            j = next((j for j in ready if j.id > self.last_turn), ready[0])
            self.last_turn = j.id
            w.lease = dict(
                job=j.id,
                part=j.todo.popleft(),
                kind=j.kind,
                total=j.total,
                nonce=secrets.token_hex(12),
            )
            w.since = time.monotonic()
            return w.lease.copy()

    def finish(self, w, nonce, data):
        with self.lock:
            lease = w.lease
            if not w.online or not lease or lease["nonce"] != nonce:
                raise ValueError("Stale task result")
            j = self.jobs[lease["job"]]
            if j.finished:
                w.lease = None
                return
            raw = validate(j.kind, data)
            elapsed = time.monotonic() - w.since
            end = j.done + 1 == j.total
            with self.db:
                self.db.execute(
                    "INSERT INTO parts VALUES (?,?,?,?,?)",
                    (j.id, lease["part"], w.name, elapsed, raw),
                )
                if end:
                    rows = self.rows(j.id) if j.kind != "render" else range(j.total)
                    summary = reduce_results(j.kind, rows)
                    now = time.time()
                    self.db.execute(
                        "UPDATE jobs SET state='completed', finished=?, summary=? WHERE id=?",
                        (now, json.dumps(summary), j.id),
                    )
            w.lease = None
            w.completed += 1
            w.seconds += elapsed
            j.done += 1
            self.completions.append(time.monotonic())
            if end:
                j.finished, j.state, j.result = now, "completed", summary
                self.log("done", f"{j.name} · job #{j.id} completed")

    def rows(self, jid):
        with self.lock:
            return [
                row[0]
                for row in self.db.execute(
                    "SELECT data FROM parts WHERE job=? ORDER BY idx", (jid,)
                )
            ]

    def report(self, jid):
        with self.lock:
            j = self.jobs.get(jid)
            if not j or j.state != "completed":
                raise ValueError("Result unavailable")
            workers = [
                dict(name=w, tasks=n, seconds=round(t, 4))
                for w, n, t in self.db.execute(
                    "SELECT worker,COUNT(*),SUM(seconds) FROM parts WHERE job=? GROUP BY worker",
                    (jid,),
                )
            ]
            return dict(
                id=j.id,
                name=j.name,
                kind=j.kind,
                tasks=j.total,
                elapsed=round(j.finished - j.created, 4),
                retries=j.retries,
                workers=workers,
                result=j.result,
            )

    def sample(self):
        with self.lock:
            live = [w for w in self.workers.values() if w.online]

            def mean(k):
                vals = [w.stats[k] for w in live if w.stats[k] is not None]
                return round(sum(vals) / len(vals), 1) if vals else None

            while self.completions and self.completions[0] < time.monotonic() - 5:
                self.completions.popleft()
            self.history.append(
                dict(
                    online=len(live),
                    cpu=mean("cpu"),
                    ram=mean("ram"),
                    rate=len(self.completions) / 5,
                )
            )

    def snapshot(self):
        with self.lock:

            def node(w):
                return dict(
                    name=w.name,
                    system=w.system,
                    online=w.online,
                    joined=w.joined,
                    completed=w.completed,
                    avg=w.seconds / w.completed if w.completed else None,
                    job=w.lease["job"] if w.lease else None,
                    **w.stats,
                )

            workers = [node(w) for w in self.workers.values()]

            def job(j):
                busy = sum(w["job"] == j.id for w in workers)
                state = "queued" if j.state == "running" and not busy else j.state
                return dict(
                    id=j.id,
                    name=j.name,
                    kind=j.kind,
                    state=state,
                    total=j.total,
                    done=j.done,
                    retries=j.retries,
                    created=j.created,
                    finished=j.finished,
                    result=j.result,
                    busy=busy,
                )

            jobs = sorted(self.jobs.values(), key=lambda j: (bool(j.finished), -j.id))
            return dict(
                demo=self.demo,
                nodes=sorted(workers, key=lambda w: w["name"]),
                jobs=[job(j) for j in jobs],
                events=list(self.events),
                history=list(self.history),
                started=self.started,
                now=time.time(),
            )

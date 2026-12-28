import json
import tempfile
import unittest
from pathlib import Path

from orbit.cluster import Cluster
from orbit.workloads import BATCH, SAMPLES, compute, gif_frames, glyph, predict, validate


class SchedulerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "test.sqlite3"
        self.c = Cluster(self.path)
        self.w = self.c.connect("laptop-01", "Linux", {})

    def tearDown(self):
        self.c.db.close()
        self.tmp.cleanup()

    def test_duplicate_name(self):
        with self.assertRaises(ValueError):
            self.c.connect("laptop-01", "Darwin", {})
        with self.assertRaises(ValueError):
            self.c.connect("<script>", "Darwin", {})

    def test_fair_rotation(self):
        one = self.c.submit("pi", 4)
        two = self.c.submit("pi", 2)
        for number in (one, two, one, two, one, one):
            task = self.c.pull(self.w)
            self.assertEqual(task["job"], number)
            self.c.finish(self.w, task["nonce"], SAMPLES)
        self.assertIsNone(self.c.pull(self.w))
        self.assertEqual(self.c.report(one)["result"]["pi"], 4)

    def test_disconnect_requeues_and_rejects_stale_result(self):
        jid = self.c.submit("pi", 1)
        first = self.c.pull(self.w)
        self.c.disconnect(self.w)
        self.c.disconnect(self.w)
        new = self.c.connect(self.w.name, "Linux", {})
        second = self.c.pull(new)
        self.assertEqual(first["part"], second["part"])
        self.assertNotEqual(first["nonce"], second["nonce"])
        for w in [self.w, new]:
            with self.assertRaises(ValueError):
                self.c.finish(w, first["nonce"], 100)
        self.c.finish(new, second["nonce"], 120)
        with self.assertRaises(ValueError):
            self.c.finish(new, second["nonce"], 150)
        self.assertEqual(self.c.report(jid)["retries"], 1)
        self.assertEqual(self.c.report(jid)["result"]["inside"], 120)

    def test_resume_durable_partial_job(self):
        jid = self.c.submit("pi", 2)
        t = self.c.pull(self.w)
        self.c.finish(self.w, t["nonce"], 10)
        missing = self.c.pull(self.w)
        self.c.db.close()
        self.c = Cluster(self.path)
        w = self.c.connect("new", "Linux", {})
        task = self.c.pull(w)
        self.assertEqual(task["part"], missing["part"])
        self.c.finish(w, task["nonce"], 12)
        self.assertEqual(self.c.report(jid)["result"]["inside"], 22)

    def test_pause_drains_and_cancel_rejects_late_work(self):
        jid = self.c.submit("pi", 2)
        t = self.c.pull(self.w)
        self.c.control(jid, "pause")
        self.c.finish(self.w, t["nonce"], 10)
        self.assertIsNone(self.c.pull(self.w))
        self.c.control(jid, "resume")
        t = self.c.pull(self.w)
        self.c.control(jid, "cancel")
        self.c.finish(self.w, t["nonce"], 20)
        self.assertFalse(self.c.rows(jid))
        self.assertEqual(self.c.jobs[jid].state, "cancelled")

    def test_limits_and_unknown_jobs(self):
        for kind, n in [("exec", 10), ("pi", -1), ("pi", True), ("render", 901), ("digits", 0)]:
            with self.assertRaises(ValueError):
                self.c.submit(kind, n)
        with self.assertRaises(ValueError):
            self.c.submit("pi", 2, "\n")

    def test_invalid_data_keeps_lease_until_disconnect(self):
        self.c.submit("pi", 2)
        t = self.c.pull(self.w)
        with self.assertRaises(ValueError):
            self.c.finish(self.w, t["nonce"], -1)
        self.assertEqual(self.w.lease, t)
        self.c.disconnect(self.w)
        self.assertEqual(len(self.c.jobs[t["job"]].todo), 2)

    def test_out_of_order_results(self):
        jid = self.c.submit("pi", 2)
        w2 = self.c.connect("two", "Linux", {})
        a, b = self.c.pull(self.w), self.c.pull(w2)
        self.c.finish(w2, b["nonce"], 20)
        self.c.finish(self.w, a["nonce"], 10)
        self.assertEqual(self.c.rows(jid), [b"10", b"20"])


class WorkloadTests(unittest.TestCase):
    def test_noise_classifier(self):
        samples = [glyph(i) for i in range(1_000_000, 1_000_250)]
        self.assertGreater(sum(predict(x) == y for x, y in samples), 225)
        self.assertEqual(sum(json.loads(validate("digits", compute("digits", 0, 1)))), BATCH)

    def test_seeded_simulation(self):
        value = compute("pi", 0, 1)
        self.assertEqual(value, compute("pi", 0, 1))
        self.assertAlmostEqual(4 * value / SAMPLES, 3.14, delta=0.04)

    def test_validation(self):
        for kind, data in [
            ("pi", True),
            ("pi", SAMPLES + 1),
            ("digits", [1]),
            ("digits", [-1] * 100),
            ("render", "x"),
        ]:
            with self.assertRaises(ValueError):
                validate(kind, data)

    def test_animation(self):
        raw = validate("render", compute("render", 0, 8))
        contents = b"".join(gif_frames([raw]))
        self.assertTrue(contents.startswith(b"GIF89a"))
        self.assertTrue(contents.endswith(b";"))
        self.assertEqual(len(raw), 320 * 180)
        self.assertEqual(raw[90 * 320 + 160], 0)
        self.assertEqual(raw[100 * 320 + 300], 2)
        self.assertNotEqual(raw, validate("render", compute("render", 2, 8)))

import datetime as dt
import json
import unittest

from support import AccessRefused, CabinetCase, NotFound, Pending
from domain import Rejected
from drift import Monitor
from transport import LIMITS, Fetcher, retry_after, safe_url

class Reply:
    def __init__(self, status, body=b"ok", **headers):
        self.status, self.body, self.headers = status, body, headers
    def getheader(self, name):
        return self.headers.get(name.replace("-", "_"))
    def read(self, n):
        return self.body[:n]

def fetcher(*replies, **limits):
    """A Fetcher over scripted replies, with a virtual clock and a log of requests."""
    log, now, queue = [], [0.0], list(replies)
    class Conn:
        def __init__(self, host, *a, **k):
            self.host = host
        def request(self, method, target, headers):
            target.encode("ascii")
            log.append((round(now[0], 3), self.host, target))
        def getresponse(self):
            r = queue.pop(0) if len(queue) > 1 else queue[0]
            if isinstance(r, Exception):
                raise r
            return r
        def close(self):
            pass
    f = Fetcher({**LIMITS, **limits}, Conn, lambda: now[0], lambda s: now.__setitem__(0, now[0] + s))
    f.log, f.now = log, now
    return f

class Transport(unittest.TestCase):
    def test_unsafe_addresses(self):
        for url in ("https://h:abc/", "https://127.0.0.1/", "https://[::1]/", "ftp://h/", "https://u:p@h/",
                    "https://h:8443/", "https:///x", "https://" + "a" * 70 + ".com/", "https://[bad/"):
            with self.assertRaises(Rejected, msg=url):
                safe_url(url)
    def test_malformed_redirects_are_refused_not_raised(self):
        for dest in ("https://h:abc/", "https://[bad/", "http://10.0.0.1/"):
            with self.assertRaises(Rejected):
                fetcher(Reply(302, Location=dest))("https://doi.org/x")
    def test_plain_http_redirect_is_upgraded(self):
        f = fetcher(Reply(302, Location="http://link.example.org/a b/caf\u00c3\u00a9"), Reply(200))
        self.assertEqual(f("https://doi.org/x"), b"ok")
        self.assertEqual(f.log[1][1:], ("link.example.org", "/a%20b/caf%C3%A9"))
    def test_status_meanings_stay_distinct(self):
        for status, kind in ((404, NotFound), (410, NotFound), (403, AccessRefused), (401, AccessRefused),
                             (429, Pending), (503, Pending), (400, Rejected)):
            with self.assertRaises(kind):
                fetcher(Reply(status))("https://h.org/")
    def test_rate_limit_waits_as_asked_then_succeeds(self):
        f = fetcher(Reply(429, Retry_After="7"), Reply(200))
        f("https://h.org/")
        self.assertGreaterEqual(f.log[1][0], 7)
    def test_long_retry_after_is_pending_at_once(self):
        f = fetcher(Reply(429, Retry_After="3600"))
        with self.assertRaises(Pending) as caught:
            f("https://h.org/")
        self.assertEqual((caught.exception.code, len(f.log)), ("rate-limited", 1))
    def test_retry_after_date(self):
        now = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)
        self.assertEqual(retry_after("Thu, 01 Jan 2026 00:00:30 GMT", now), 30)
        self.assertIsNone(retry_after("soon"))
    def test_network_failure_is_pending_after_bounded_attempts(self):
        f = fetcher(OSError("down"))
        with self.assertRaises(Pending):
            f("https://h.org/")
        self.assertEqual(len(f.log), LIMITS["attempts_per_hop"])
    def test_hosts_are_paced(self):
        f = fetcher(Reply(200))
        for _ in range(3):
            f("https://export.arxiv.org/")
        self.assertEqual([t for t, *_ in f.log], [0, 3, 6])
    def test_budgets(self):
        f = fetcher(Reply(200), requests_per_submission=2)
        f("https://h.org/"), f("https://h.org/")
        with self.assertRaises(Pending) as caught:
            f("https://h.org/")
        self.assertEqual(caught.exception.code, "budget-exhausted")
        f.begin_submission()
        self.assertEqual(f("https://h.org/"), b"ok")
        f.now[0] = LIMITS["seconds_per_run"]
        with self.assertRaises(Pending):
            f("https://h.org/")
    def test_body_and_redirect_limits(self):
        with self.assertRaises(Rejected):
            fetcher(Reply(200, b"x" * 11), max_body_bytes=10)("https://h.org/")
        f = fetcher(Reply(302, Location="https://h.org/again"))
        with self.assertRaises(AccessRefused):
            f("https://h.org/")
        self.assertEqual(len(f.log), LIMITS["redirects"])

class Drift(CabinetCase):
    def run_with(self, samples, authors):
        m = Monitor()
        for i in range(samples):
            m.require("crossref", {"DOI": "x", "title": "t", "author": i < authors, "year": 1, "type": "a"})
        return m.finish(self.root)
    def health(self):
        return json.loads((self.root / "diagnostics/source-health.json").read_text(encoding="utf-8"))
    def test_vanished_field_alerts_and_does_not_become_the_baseline(self):
        self.assertEqual(self.run_with(30, 30), [])
        before = self.health()["providers"]
        alerts = self.run_with(10, 0)
        self.assertIn("author fell from 100% to 0%", alerts[0]["detail"])
        self.assertEqual(self.health()["providers"], before)
        self.assertEqual(self.health()["alerts"], alerts)
        self.assertEqual(self.run_with(10, 0)[0]["detail"], alerts[0]["detail"])  # still drifted, still reported
    def test_small_runs_and_normal_variation_stay_quiet(self):
        self.run_with(30, 30)
        self.assertEqual(self.run_with(3, 0), [])
        self.assertEqual(self.run_with(10, 8), [])
    def test_missing_required_field_is_pending(self):
        m = Monitor()
        with self.assertRaises(Pending) as caught:
            m.require("crossref", {"DOI": "", "title": "t", "author": 1, "year": 1, "type": 1})
        self.assertEqual(caught.exception.code, "source-drift")
        self.assertEqual(len(m.finish(self.root)), 1)
        self.assertNotIn("crossref", self.health()["providers"])

if __name__ == "__main__":
    unittest.main()

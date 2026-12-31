"""L1 network boundary: public HTTPS only, paced, bounded, no cookies or credentials."""
import datetime as dt
from email.utils import parsedate_to_datetime
import http.client
import ipaddress
import os
import socket
import ssl
import time
from urllib.parse import quote, urljoin, urlsplit, urlunsplit

from domain import SOURCES, Pending, Rejected

UA = os.environ.get("ATLAS_USER_AGENT") or (
    "Scientific-Provenance-Atlas/0.2 (+https://github.com/SamuelJacksonGrim/Scientific-Provenance-Atlas)")
LIMITS = SOURCES["limits"]
INTERVALS = {p["host"]: p["interval_seconds"] for p in SOURCES["providers"].values() if "host" in p}

class NotFound(Rejected):
    """The server answered that this resource does not exist."""
    def __init__(self, reason):
        super().__init__(reason, "broken-links", "source-inaccessible")

class AccessRefused(Exception):
    """The server exists and declined an automated reader. Not evidence about the paper."""

class PublicHTTPS(http.client.HTTPSConnection):
    """Pin the connection to a resolved public IP; retain hostname TLS validation."""
    def connect(self):
        addresses = socket.getaddrinfo(self.host, self.port, type=socket.SOCK_STREAM)
        ips = list(dict.fromkeys(x[4][0] for x in addresses))
        if not ips or any(not ipaddress.ip_address(ip).is_global for ip in ips):
            raise Rejected("Refusing non-public network destination", code="unsafe-destination")
        last = None
        for ip in ips[:4]:
            raw = None
            try:
                raw = socket.create_connection((ip, self.port), self.timeout)
                self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
                return
            except OSError as exc:
                last = exc
                if raw:
                    raw.close()
        raise OSError("Unable to connect to public HTTPS destination") from last

def safe_url(url):
    """Return (url, host, request target) for a public HTTPS URL, or refuse it.

    A plain-http address is upgraded, never requested: many publishers still register one.
    """
    refuse = Rejected("Source address is not a safe public HTTPS URL", code="unsafe-destination")
    try:
        u = urlsplit(url)
        port, host = u.port, (u.hostname or "").encode("idna").decode("ascii")
    except ValueError as exc:  # includes UnicodeError and malformed ports
        raise refuse from exc
    if u.scheme not in ("http", "https") or not host or u.username or u.password:
        raise refuse
    if port not in (None, 443 if u.scheme == "https" else 80):
        raise refuse
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise Rejected("Refusing literal IP destination", code="unsafe-destination")
    keep = "%/:=&?~+!$,;'@()*[]-._"
    path, query = quote(u.path or "/", safe=keep), quote(u.query, safe=keep)
    return urlunsplit(("https", host, path, query, "")), host, path + ("?" + query if query else "")

def retry_after(value, now=None):
    """Seconds requested by a Retry-After header, or None if absent or unreadable."""
    if not value:
        return None
    if value.strip().isdigit():
        return int(value)
    try:
        when = parsedate_to_datetime(value)
        now = now or dt.datetime.now(dt.timezone.utc)
        return max(0, int((when - now).total_seconds()))
    except (TypeError, ValueError, OverflowError):
        return None

class Fetcher:
    """GET with per-host pacing and total request, time, retry, redirect and body limits."""
    def __init__(self, limits=LIMITS, connection=PublicHTTPS, clock=time.monotonic, sleep=time.sleep):
        self.limits, self.connection, self.clock, self.sleep = limits, connection, clock, sleep
        self.started, self.requests, self.submission_start = clock(), 0, 0
        self.next_at, self.slowdown = {}, {}

    def begin_submission(self):
        self.submission_start = self.requests

    def _pace(self, host):
        if (self.requests >= self.limits["requests_per_run"]
                or self.requests - self.submission_start >= self.limits["requests_per_submission"]
                or self.clock() - self.started >= self.limits["seconds_per_run"]):
            raise Pending("Network budget used up before contacting " + host, "budget-exhausted")
        wait = self.next_at.get(host, 0) - self.clock()
        if wait > 0:
            self.sleep(wait)
        interval = INTERVALS.get(host, SOURCES["default_interval_seconds"]) * self.slowdown.get(host, 1)
        self.next_at[host] = self.clock() + interval
        self.requests += 1

    def __call__(self, url, landing=False):
        for _ in range(self.limits["redirects"]):
            url, host, target = safe_url(url)
            for attempt in range(self.limits["attempts_per_hop"]):
                last = attempt == self.limits["attempts_per_hop"] - 1
                self._pace(host)
                conn = self.connection(host, 443, timeout=self.limits["timeout_seconds"],
                                       context=ssl.create_default_context())
                try:
                    conn.request("GET", target, headers={"User-Agent": UA, "Accept": "*/*",
                                                         "Accept-Encoding": "identity"})
                    resp = conn.getresponse()
                    status = resp.status
                    if status in (301, 302, 303, 307, 308):
                        dest = resp.getheader("Location")
                        if not dest:
                            raise NotFound("Redirect without Location")
                        try:
                            try:  # headers arrive as latin-1; most servers mean UTF-8
                                dest = dest.encode("latin-1").decode("utf-8")
                            except UnicodeError:
                                pass
                            url = urljoin(url, dest)
                        except ValueError as exc:
                            raise Rejected("Source redirect is malformed", code="unsafe-destination") from exc
                        break
                    if status == 429:
                        self.slowdown[host] = min(4, self.slowdown.get(host, 1) * 2)
                        wait = retry_after(resp.getheader("Retry-After"))
                        wait = 5 * 3 ** attempt if wait is None else wait
                        if last or wait > self.limits["max_retry_after_seconds"]:
                            raise Pending(host + " asked us to slow down (HTTP 429)", "rate-limited")
                        self.sleep(wait)
                        continue
                    if status in (408, 500, 502, 503, 504):
                        if last:
                            raise Pending(host + " temporarily unavailable (HTTP " + str(status) + ")",
                                          "provider-unavailable")
                        wait = retry_after(resp.getheader("Retry-After"))
                        self.sleep(min(2 ** attempt if wait is None else wait,
                                       self.limits["max_retry_after_seconds"]))
                        continue
                    if status in (404, 410):
                        raise NotFound(host + " returned HTTP " + str(status))
                    if status in (401, 402, 403, 405, 406, 418, 451):
                        raise AccessRefused(host + " refused automated access (HTTP " + str(status) + ")")
                    if not 200 <= status < 300:
                        raise Rejected(host + " returned HTTP " + str(status), code="source-response-invalid")
                    if landing:
                        resp.read(1024)
                        return b""
                    data = resp.read(self.limits["max_body_bytes"] + 1)
                    if len(data) > self.limits["max_body_bytes"]:
                        raise Rejected("Source response exceeds size limit", code="source-response-invalid")
                    return data
                except UnicodeError as exc:
                    raise Rejected("Source address is malformed", code="unsafe-destination") from exc
                except (OSError, http.client.HTTPException) as exc:
                    if last:
                        raise Pending("Could not reach " + host + ": " + type(exc).__name__,
                                      "network-failure") from exc
                    self.sleep(2 ** attempt)
                finally:
                    conn.close()
        # Endless redirects are how cookie walls treat a client that keeps no cookies.
        raise AccessRefused("Too many redirects at " + host)

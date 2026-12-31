"""L1 drift diagnostics: notice when a provider's response structure stops matching its parser.

Runs only on actual submissions. Two signals:
- a response missing a field its parser cannot work without is refused at once (`require`);
- a field that used to be present and has mostly vanished raises an alert (`finish`).
The current run is compared with earlier healthy runs *before* it is recorded, and a drifted
run is never added to the baseline, so breakage cannot become the new normal.
"""
import datetime as dt
import json

from domain import SOURCES, Pending, json_write

POLICY = SOURCES["drift"]

class Monitor:
    def __init__(self):
        self.seen, self.broken = {}, {}

    def require(self, provider, present):
        """Record which profiled fields one response item had; refuse an unusable one."""
        profile = SOURCES["providers"][provider]
        fields = profile["required"] + profile["expected"]
        if set(present) != set(fields):
            raise ValueError("Adapter and profile disagree on fields: " + provider)
        missing = [f for f in profile["required"] if not present[f]]
        if missing:
            self.fail(provider, "missing " + ", ".join(missing))
        tally = self.seen.setdefault(provider, {"samples": 0, "fields": {f: 0 for f in fields}})
        tally["samples"] += 1
        for f in fields:
            tally["fields"][f] += bool(present[f])

    def fail(self, provider, detail):
        self.broken.setdefault(provider, detail)
        raise Pending(SOURCES["providers"][provider]["label"] + " response not recognised: " + detail,
                      "source-drift")

    def finish(self, root):
        """Compare this run with the baseline, record it if healthy, and return the alerts."""
        if not self.seen and not self.broken:
            return []
        path = root / "diagnostics" / "source-health.json"
        health = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {
            "schema_version": 1, "providers": {}, "alerts": []}
        now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        alerts = [{"at": now, "provider": p, "detail": d} for p, d in sorted(self.broken.items())]
        for provider, run in sorted(self.seen.items()):
            version = SOURCES["providers"][provider]["parser_version"]
            base = health["providers"].get(provider)
            if not base or base["parser_version"] != version:
                base = {"parser_version": version, "samples": 0, "fields": {}}
            drifted = []
            if base["samples"] >= POLICY["min_baseline_samples"] and run["samples"] >= POLICY["min_run_samples"]:
                for field, n in run["fields"].items():
                    before = base["fields"].get(field, 0) / base["samples"]
                    rate = n / run["samples"]
                    if before >= POLICY["expected_rate"] and rate <= POLICY["alert_rate"]:
                        drifted.append("%s fell from %d%% to %d%% of responses"
                                       % (field, round(before * 100), round(rate * 100)))
            alerts += [{"at": now, "provider": provider, "detail": d} for d in drifted]
            if not drifted and provider not in self.broken:
                base["samples"] += run["samples"]
                for field, n in run["fields"].items():
                    base["fields"][field] = base["fields"].get(field, 0) + n
                health["providers"][provider] = base
        health["alerts"] = (health["alerts"] + alerts)[-POLICY["max_alerts"]:]
        json_write(path, health)
        for a in alerts:
            print("::warning::Source drift: " + a["provider"] + " — " + a["detail"])
        return alerts

"""Incoming-webhook alert formatters: Riemann, Watchtower, Constantine.

Each function takes the JSON payload an agent POSTs and returns
(content_or_None, detail_dict). content is None when there is nothing to
alert on (healthy/nominal/warmup), so the server stays silent — exactly
like the Mattermost plugins. Constantine is read-only status only.
"""
import json
import os
import threading

from . import constantine, riemann, watchtower


class RiemannState:
    """Per-metric EWMA series, in memory with optional JSON persistence."""

    def __init__(self, state_file: str = ""):
        self.state_file = state_file
        self.lock = threading.Lock()
        self.series = {}
        if state_file and os.path.exists(state_file):
            try:
                with open(state_file, encoding="utf-8") as fh:
                    self.series = {k: riemann.Series.from_dict(v)
                                   for k, v in json.load(fh).items()}
            except (OSError, ValueError):
                self.series = {}

    def _persist(self):
        if not self.state_file:
            return
        tmp = self.state_file + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({k: v.to_dict() for k, v in self.series.items()}, fh)
        os.replace(tmp, self.state_file)

    def observe(self, metric, value, **kw):
        with self.lock:
            series = self.series.setdefault(metric, riemann.Series())
            obs = riemann.observe(series, value, **kw)
            self._persist()
            return obs


def riemann_alert(payload: dict, state: RiemannState, env=None):
    env = os.environ if env is None else env
    if not isinstance(payload, dict):
        raise ValueError("payload must be a JSON object")
    metric = str(payload.get("metric", "")).strip()
    if not metric or len(metric) > 200:
        raise ValueError("metric is required (max 200 chars)")
    value = float(payload["value"])  # KeyError/TypeError -> caller 400s
    obs = state.observe(
        metric, value,
        z_threshold=float(env.get("RIEMANN_Z_THRESHOLD", "4") or 4),
        min_residual=float(env.get("RIEMANN_MIN_RESIDUAL", "0") or 0),
        abs_threshold=float(payload.get("threshold", 0) or 0))
    detail = {"metric": metric, "value": value, "alert": obs.alert,
              "warmup": obs.warmup, "expected": obs.expected,
              "residual": obs.residual, "z": obs.z, "reason": obs.reason}
    if not obs.alert:
        return None, detail
    return riemann.format_alert(metric, value, obs), detail


def watchtower_alert(payload: dict, env=None):
    env = os.environ if env is None else env
    report = watchtower.Report.from_dict(payload)
    thresholds = watchtower.Thresholds(
        disk=float(env.get("WATCHTOWER_DISK_THRESHOLD", "90") or 90),
        memory=float(env.get("WATCHTOWER_MEMORY_THRESHOLD", "90") or 90),
        load=float(env.get("WATCHTOWER_LOAD_THRESHOLD", "8") or 8))
    breaches = watchtower.evaluate(report, thresholds)
    detail = {"host": report.host, "alert": bool(breaches),
              "breaches": breaches}
    if not breaches:
        return None, detail
    return watchtower.format_report(report, breaches), detail


def constantine_alert(payload: dict, env=None):
    """READ-ONLY: format fleet status/fault alerts. Never sends commands."""
    env = os.environ if env is None else env
    report = constantine.Report.from_dict(payload)
    battery_low = float(env.get("CONSTANTINE_BATTERY_LOW", "20") or 20)
    alerts = constantine.evaluate(report, battery_low)
    detail = {"robot_id": report.robot_id, "alert": bool(alerts),
              "alerts": alerts, "read_only": True}
    if not alerts:
        return None, detail
    return constantine.format_report(report, alerts), detail

"""Watchtower server-health evaluation, ported from logic.go.

Managed service: Watchtower S$299/month per server, Server Audit S$499
(Stripe links in integrations/watchtower/README.md).
"""
from dataclasses import dataclass, field


@dataclass
class Report:
    host: str
    disk_used_percent: float = 0.0
    memory_used_percent: float = 0.0
    load1: float = 0.0
    cpu_count: int = 0
    failed_services: list = field(default_factory=list)
    timestamp: int = 0
    uptime_seconds: int = 0

    @classmethod
    def from_dict(cls, d):
        if not isinstance(d, dict) or not str(d.get("host", "")).strip():
            raise ValueError("host is required")
        failed = d.get("failed_services") or []
        if not isinstance(failed, list) or len(failed) > 100:
            raise ValueError("failed_services must be a list of at most 100")
        return cls(
            host=str(d["host"])[:128],
            disk_used_percent=float(d.get("disk_used_percent", 0)),
            memory_used_percent=float(d.get("memory_used_percent", 0)),
            load1=float(d.get("load1", 0)),
            cpu_count=int(d.get("cpu_count", 0) or 0),
            failed_services=[str(s)[:128] for s in failed],
            timestamp=int(d.get("timestamp", 0) or 0),
            uptime_seconds=int(d.get("uptime_seconds", 0) or 0))


@dataclass
class Thresholds:
    disk: float = 90.0
    memory: float = 90.0
    load: float = 8.0

    def with_defaults(self):
        return Thresholds(self.disk if self.disk > 0 else 90.0,
                          self.memory if self.memory > 0 else 90.0,
                          self.load if self.load > 0 else 8.0)


def evaluate(report: Report, thresholds: Thresholds = None) -> list:
    """Return human-readable breaches; empty means healthy."""
    t = (thresholds or Thresholds()).with_defaults()
    breaches = []
    if report.disk_used_percent >= t.disk:
        breaches.append(f"disk {report.disk_used_percent:.1f}% ≥ {t.disk:.0f}%")
    if report.memory_used_percent >= t.memory:
        breaches.append(f"memory {report.memory_used_percent:.1f}% ≥ {t.memory:.0f}%")
    load, label = report.load1, "load1"
    if report.cpu_count > 0:
        load, label = report.load1 / report.cpu_count, "load1/cpu"
    if load >= t.load:
        breaches.append(f"{label} {load:.2f} ≥ {t.load:.2f}")
    breaches += [f"failed service: {svc}" for svc in report.failed_services]
    return breaches


def format_report(report: Report, breaches: list) -> str:
    icon = "🚨" if breaches else "✅"
    lines = [f"#### {icon} Watchtower: `{report.host}`",
             f"- disk {report.disk_used_percent:.1f}% · memory "
             f"{report.memory_used_percent:.1f}% · load1 {report.load1:.2f}"
             + (f" ({report.cpu_count} CPUs)" if report.cpu_count > 0 else "")]
    if not breaches:
        lines.append("- healthy: no threshold breaches")
    lines += [f"- ⚠️ {b}" for b in breaches]
    return "\n".join(lines) + "\n"

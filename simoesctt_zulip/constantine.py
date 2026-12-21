"""Constantine READ-ONLY robot fleet status, ported from logic.go.

SAFETY: this code NEVER controls a robot. It only receives and displays
status. There are no motion, start, stop, or e-stop-reset commands, and
there never will be here. Safety interlocks and motion control stay on
the robot itself. Full product:
https://github.com/SimoesCTT/Constantine-Rust-Platform
"""
from dataclasses import dataclass, field

VALID_STATES = {"idle", "running", "paused", "charging", "fault", "estop",
                "offline", "maintenance"}


@dataclass
class Report:
    robot_id: str
    state: str
    battery_percent: float = 0.0
    fault_codes: list = field(default_factory=list)
    estop: bool = False
    timestamp: int = 0

    @classmethod
    def from_dict(cls, d):
        if not isinstance(d, dict):
            raise ValueError("report must be a JSON object")
        robot_id = str(d.get("robot_id", ""))
        state = str(d.get("state", ""))
        battery = float(d.get("battery_percent", 0))
        faults = d.get("fault_codes") or []
        if not robot_id or len(robot_id) > 128:
            raise ValueError("robot_id is required (max 128 chars)")
        if state.lower() not in VALID_STATES:
            raise ValueError(f"state must be one of {sorted(VALID_STATES)}")
        if battery < 0 or battery > 100:
            raise ValueError("battery_percent must be 0-100")
        if not isinstance(faults, list) or len(faults) > 50:
            raise ValueError("fault_codes must be a list of at most 50")
        faults = [str(f) for f in faults]
        if any(not f or len(f) > 64 for f in faults):
            raise ValueError("fault codes must be 1-64 chars")
        return cls(robot_id=robot_id, state=state, battery_percent=battery,
                   fault_codes=faults, estop=bool(d.get("estop", False)),
                   timestamp=int(d.get("timestamp", 0) or 0))


def evaluate(report: Report, battery_low: float = 20.0) -> list:
    """Return alert reasons; empty means nominal."""
    if battery_low <= 0:
        battery_low = 20.0
    alerts = []
    state = report.state.lower()
    if report.estop or state == "estop":
        alerts.append("E-STOP ACTIVE")
    if state == "fault":
        alerts.append("robot in fault state")
    if state == "offline":
        alerts.append("robot offline")
    alerts += [f"fault code: {f}" for f in report.fault_codes]
    if report.battery_percent <= battery_low and state != "charging":
        alerts.append(f"battery {report.battery_percent:.0f}% ≤ {battery_low:.0f}%")
    return alerts


def format_report(report: Report, alerts: list) -> str:
    icon = "🚨" if alerts else "✅"
    lines = [f"#### {icon} Constantine: `{report.robot_id}`",
             f"- state: {report.state} · battery {report.battery_percent:.0f}%"
             f" · estop: {str(report.estop).lower()}"]
    if not alerts:
        lines.append("- nominal: no alerts")
    lines += [f"- ⚠️ {a}" for a in alerts]
    lines.append("- Read-only status only. This integration never controls a "
                 "robot; safety interlocks stay on the robot.")
    return "\n".join(lines) + "\n"

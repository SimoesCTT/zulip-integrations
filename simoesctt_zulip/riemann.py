"""Riemann EWMA residual anomaly detector, ported from logic.go.

Compact EWMA detector for chat alerting (alpha 0.2, 8-sample warmup).
It is NOT the full Riemann-CTT Reservoir model:
https://github.com/SimoesCTT/Riemann-CTT-Reservoir
"""
import math
import time
from dataclasses import dataclass, field

EWMA_ALPHA = 0.2
WARMUP_COUNT = 8


@dataclass
class Series:
    mean: float = 0.0
    var: float = 0.0
    count: int = 0
    last: float = 0.0
    updated: int = 0

    def to_dict(self):
        return {"mean": self.mean, "var": self.var, "count": self.count,
                "last": self.last, "updated": self.updated}

    @classmethod
    def from_dict(cls, d):
        return cls(mean=float(d.get("mean", 0)), var=float(d.get("var", 0)),
                   count=int(d.get("count", 0)), last=float(d.get("last", 0)),
                   updated=int(d.get("updated", 0)))


@dataclass
class Observation:
    alert: bool = False
    reason: str = ""
    expected: float = 0.0
    residual: float = 0.0
    z: float = 0.0
    warmup: bool = False


def observe(series: Series, value: float, z_threshold: float = 4.0,
            min_residual: float = 0.0, abs_threshold: float = 0.0) -> Observation:
    """Fold one sample in and decide whether it is anomalous.

    The sample is judged before it is folded in, so a spike does not mask
    itself. The caller persists the mutated series.
    """
    if z_threshold <= 0:
        z_threshold = 4.0
    obs = Observation(expected=series.mean, residual=value - series.mean,
                      warmup=series.count < WARMUP_COUNT)
    sigma = math.sqrt(series.var)
    if sigma > 0:
        obs.z = obs.residual / sigma
    if abs_threshold != 0 and value > abs_threshold:
        obs.alert = True
        obs.reason = f"value {value:.4g} exceeds absolute threshold {abs_threshold:.4g}"
    elif (not obs.warmup and sigma > 0 and abs(obs.z) >= z_threshold
          and abs(obs.residual) >= min_residual):
        obs.alert = True
        obs.reason = (f"residual {obs.residual:.4g} is {obs.z:.1f}σ from "
                      f"expected {obs.expected:.4g}")
    if series.count == 0:
        series.mean, series.var = value, 0.0
    else:
        delta = value - series.mean
        series.mean += EWMA_ALPHA * delta
        series.var = (1 - EWMA_ALPHA) * (series.var + EWMA_ALPHA * delta * delta)
    series.count += 1
    series.last = value
    series.updated = int(time.time())
    return obs


def format_alert(metric: str, value: float, obs: Observation) -> str:
    return (f"#### 🚨 Riemann anomaly: `{metric}`\n"
            f"- value: **{value:.4g}**\n"
            f"- expected: {obs.expected:.4g}\n"
            f"- residual: {obs.residual:.4g} ({obs.z:.1f}σ)\n"
            f"- reason: {obs.reason}\n"
            "\n_EWMA residual detector (alpha 0.2); not the full Riemann-CTT Reservoir model._")

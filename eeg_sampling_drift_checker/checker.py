from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


@dataclass
class DriftReport:
    expected_hz: float
    observed_hz: float
    drift_ppm: float
    duration_s: float
    sample_count: int
    median_interval_ms: float
    interval_iqr_ms: float
    max_abs_jitter_ms: float
    gap_count: int
    largest_gap_ms: float
    duplicate_timestamp_count: int
    monotonic: bool
    status: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def simulate_recording(
    output_csv: str | Path,
    expected_hz: float = 250.0,
    seconds: float = 20.0,
    drift_ppm: float = 120.0,
    jitter_ms: float = 0.12,
    gap_at_s: float | None = 10.0,
    gap_ms: float = 28.0,
    seed: int = 7,
) -> pd.DataFrame:
    """Create a compact simulated EEG timestamp CSV with small drift and jitter."""
    rng = np.random.default_rng(seed)
    sample_count = int(expected_hz * seconds)
    actual_interval = (1.0 / expected_hz) * (1.0 + drift_ppm / 1_000_000.0)
    timestamp_s = np.arange(sample_count, dtype=float) * actual_interval
    timestamp_s += rng.normal(0.0, jitter_ms / 1000.0, sample_count)
    timestamp_s = np.maximum.accumulate(timestamp_s)

    if gap_at_s is not None:
        timestamp_s[timestamp_s >= gap_at_s] += gap_ms / 1000.0

    alpha = np.sin(2 * np.pi * 10.0 * timestamp_s)
    line = 0.08 * np.sin(2 * np.pi * 50.0 * timestamp_s)
    noise = rng.normal(0.0, 0.05, sample_count)
    df = pd.DataFrame(
        {
            "sample": np.arange(sample_count),
            "timestamp_s": timestamp_s,
            "Cz_uV": 15.0 * alpha + line + noise,
            "Pz_uV": 10.0 * np.sin(2 * np.pi * 12.0 * timestamp_s) + noise,
        }
    )
    output_csv = Path(output_csv)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_csv, index=False)
    return df


def analyze_timestamps(
    csv_path: str | Path,
    expected_hz: float,
    timestamp_column: str = "timestamp_s",
    gap_factor: float = 1.8,
    warn_drift_ppm: float = 100.0,
    warn_jitter_ms: float = 1.0,
) -> DriftReport:
    df = pd.read_csv(csv_path)
    if timestamp_column not in df.columns:
        raise ValueError(f"missing timestamp column: {timestamp_column}")
    ts = pd.to_numeric(df[timestamp_column], errors="coerce").to_numpy(dtype=float)
    ts = ts[np.isfinite(ts)]
    if ts.size < 3:
        raise ValueError("need at least three finite timestamps")

    intervals = np.diff(ts)
    positive_intervals = intervals[intervals > 0]
    if positive_intervals.size == 0:
        raise ValueError("timestamps must include increasing values")

    expected_interval = 1.0 / expected_hz
    duration_s = float(ts[-1] - ts[0])
    observed_hz = float((ts.size - 1) / duration_s) if duration_s > 0 else float("nan")
    drift_ppm = float(((observed_hz - expected_hz) / expected_hz) * 1_000_000.0)
    median_interval = float(np.median(positive_intervals))
    q75, q25 = np.percentile(positive_intervals, [75, 25])
    jitter = positive_intervals - expected_interval
    gap_threshold = expected_interval * gap_factor
    gaps = positive_intervals[positive_intervals > gap_threshold]

    duplicate_count = int(np.sum(intervals == 0))
    monotonic = bool(np.all(intervals >= 0))
    largest_gap_ms = float(np.max(gaps) * 1000.0) if gaps.size else 0.0
    max_abs_jitter_ms = float(np.max(np.abs(jitter)) * 1000.0)

    flags = []
    if abs(drift_ppm) > warn_drift_ppm:
        flags.append("drift")
    if gaps.size:
        flags.append("gaps")
    if max_abs_jitter_ms > warn_jitter_ms:
        flags.append("jitter")
    if duplicate_count:
        flags.append("duplicates")
    if not monotonic:
        flags.append("non-monotonic")

    return DriftReport(
        expected_hz=float(expected_hz),
        observed_hz=observed_hz,
        drift_ppm=drift_ppm,
        duration_s=duration_s,
        sample_count=int(ts.size),
        median_interval_ms=median_interval * 1000.0,
        interval_iqr_ms=float((q75 - q25) * 1000.0),
        max_abs_jitter_ms=max_abs_jitter_ms,
        gap_count=int(gaps.size),
        largest_gap_ms=largest_gap_ms,
        duplicate_timestamp_count=duplicate_count,
        monotonic=monotonic,
        status="WARN: " + ", ".join(flags) if flags else "PASS",
    )


def render_markdown(report: DriftReport, source_csv: str | Path) -> str:
    rows = [
        ("Source CSV", str(source_csv)),
        ("Status", report.status),
        ("Expected sample rate", f"{report.expected_hz:.3f} Hz"),
        ("Observed sample rate", f"{report.observed_hz:.3f} Hz"),
        ("Drift", f"{report.drift_ppm:.1f} ppm"),
        ("Duration", f"{report.duration_s:.3f} s"),
        ("Samples", str(report.sample_count)),
        ("Median interval", f"{report.median_interval_ms:.4f} ms"),
        ("Interval IQR", f"{report.interval_iqr_ms:.4f} ms"),
        ("Max absolute jitter", f"{report.max_abs_jitter_ms:.4f} ms"),
        ("Gap count", str(report.gap_count)),
        ("Largest gap", f"{report.largest_gap_ms:.4f} ms"),
        ("Duplicate timestamps", str(report.duplicate_timestamp_count)),
        ("Monotonic timestamps", str(report.monotonic)),
    ]
    lines = [
        "# EEG Sampling-Rate Drift Report",
        "",
        "| Metric | Value |",
        "|---|---:|",
    ]
    lines.extend(f"| {metric} | {value} |" for metric, value in rows)
    lines.extend(
        [
            "",
            "Interpretation: review recordings marked WARN before model training, epoching,",
            "or ERP/SSVEP timing analysis. Gaps and drift can change derived latencies,",
            "window boundaries, and train/test comparability.",
            "",
        ]
    )
    return "\n".join(lines)

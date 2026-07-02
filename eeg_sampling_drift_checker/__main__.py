from __future__ import annotations

import argparse
import json
from pathlib import Path

from .checker import analyze_timestamps, render_markdown, simulate_recording


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m eeg_sampling_drift_checker",
        description="Audit EEG CSV timestamps for sample-rate drift, jitter, gaps, and duplicates.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    sim = subparsers.add_parser("simulate", help="write a simulated EEG timestamp CSV")
    sim.add_argument("--output", default="examples/simulated_drift.csv")
    sim.add_argument("--expected-hz", type=float, default=250.0)
    sim.add_argument("--seconds", type=float, default=20.0)
    sim.add_argument("--drift-ppm", type=float, default=120.0)
    sim.add_argument("--jitter-ms", type=float, default=0.12)
    sim.add_argument("--gap-ms", type=float, default=28.0)
    sim.add_argument("--seed", type=int, default=7)

    check = subparsers.add_parser("check", help="audit timestamps in a CSV file")
    check.add_argument("csv_path")
    check.add_argument("--expected-hz", type=float, required=True)
    check.add_argument("--timestamp-column", default="timestamp_s")
    check.add_argument("--gap-factor", type=float, default=1.8)
    check.add_argument("--warn-drift-ppm", type=float, default=100.0)
    check.add_argument("--warn-jitter-ms", type=float, default=1.0)
    check.add_argument("--json", default=None, help="optional JSON report path")
    check.add_argument("--markdown", default="reports/drift_report.md")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.command == "simulate":
        df = simulate_recording(
            args.output,
            expected_hz=args.expected_hz,
            seconds=args.seconds,
            drift_ppm=args.drift_ppm,
            jitter_ms=args.jitter_ms,
            gap_ms=args.gap_ms,
            seed=args.seed,
        )
        print(f"wrote {args.output} with {len(df)} rows")
        return

    report = analyze_timestamps(
        args.csv_path,
        expected_hz=args.expected_hz,
        timestamp_column=args.timestamp_column,
        gap_factor=args.gap_factor,
        warn_drift_ppm=args.warn_drift_ppm,
        warn_jitter_ms=args.warn_jitter_ms,
    )
    markdown_path = Path(args.markdown)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(render_markdown(report, args.csv_path), encoding="utf-8")
    if args.json:
        json_path = Path(args.json)
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
    print(f"{report.status} observed_hz={report.observed_hz:.3f} drift_ppm={report.drift_ppm:.1f}")
    print(f"wrote {markdown_path}")


if __name__ == "__main__":
    main()

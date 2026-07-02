from pathlib import Path

import pandas as pd

from eeg_sampling_drift_checker import analyze_timestamps, simulate_recording


def test_simulated_gap_is_flagged(tmp_path: Path) -> None:
    csv_path = tmp_path / "simulated.csv"
    simulate_recording(csv_path, expected_hz=250.0, seconds=4.0, gap_at_s=2.0, gap_ms=30.0)
    report = analyze_timestamps(csv_path, expected_hz=250.0)
    assert report.gap_count >= 1
    assert "gaps" in report.status


def test_clean_regular_timestamps_pass(tmp_path: Path) -> None:
    csv_path = tmp_path / "clean.csv"
    pd.DataFrame({"timestamp_s": [i / 100.0 for i in range(300)]}).to_csv(csv_path, index=False)
    report = analyze_timestamps(csv_path, expected_hz=100.0)
    assert report.status == "PASS"
    assert report.gap_count == 0
    assert abs(report.drift_ppm) < 1e-6

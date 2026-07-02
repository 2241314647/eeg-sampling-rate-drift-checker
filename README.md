# EEG Sampling-Rate Drift Checker

A compact Python utility for checking whether EEG/BCI CSV timestamps behave like the
sample rate claimed by the recording. It reports long-run drift, interval jitter,
large gaps, duplicate timestamps, and monotonicity problems before downstream
epoching or model training.

## Why this exists

Small timestamp problems can become analysis problems: windows may cover the wrong
samples, stimulus latencies may shift, and train/test data may become less
comparable across sessions or devices. This tool is intentionally CSV-first so it
can be used before converting data into a larger EEG workflow.

## Install

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Demo

Create a simulated recording with mild drift, jitter, and one gap:

```powershell
python -m eeg_sampling_drift_checker simulate --output examples/simulated_drift.csv
```

Audit it:

```powershell
python -m eeg_sampling_drift_checker check examples/simulated_drift.csv --expected-hz 250 --json reports/drift_report.json --markdown reports/drift_report.md
```

Expected console output is similar to:

```text
WARN: drift, gaps, jitter observed_hz=249.621 drift_ppm=-1516.3
wrote reports/drift_report.md
```

## Input format

The checker expects a CSV with a timestamp column in seconds. By default it uses
`timestamp_s`, but you can change that:

```powershell
python -m eeg_sampling_drift_checker check my_recording.csv --expected-hz 512 --timestamp-column time_seconds
```

Other EEG channels may be present and are ignored by the timing audit.

## Report fields

- `observed_hz`: sample rate implied by first and last timestamps.
- `drift_ppm`: relative error from the expected sample rate in parts per million.
- `max_abs_jitter_ms`: largest absolute single-interval timing error.
- `gap_count`: intervals larger than `expected_interval * gap_factor`.
- `duplicate_timestamp_count`: repeated timestamps that may break epoch indexing.

## Notes

This is a screening utility, not a replacement for full EEG metadata validation.
Use it alongside device logs, acquisition metadata, and event timing checks.

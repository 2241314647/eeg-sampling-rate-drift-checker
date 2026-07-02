# EEG Sampling-Rate Drift Report

| Metric | Value |
|---|---:|
| Source CSV | examples/simulated_drift.csv |
| Status | WARN: drift, gaps, jitter |
| Expected sample rate | 250.000 Hz |
| Observed sample rate | 249.621 Hz |
| Drift | -1516.3 ppm |
| Duration | 20.026 s |
| Samples | 5000 |
| Median interval | 3.9987 ms |
| Interval IQR | 0.2325 ms |
| Max absolute jitter | 28.1172 ms |
| Gap count | 1 |
| Largest gap | 32.1172 ms |
| Duplicate timestamps | 0 |
| Monotonic timestamps | True |

Interpretation: review recordings marked WARN before model training, epoching,
or ERP/SSVEP timing analysis. Gaps and drift can change derived latencies,
window boundaries, and train/test comparability.

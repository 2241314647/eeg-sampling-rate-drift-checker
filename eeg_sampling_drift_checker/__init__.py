"""Utilities for auditing EEG timestamp regularity and sample-rate drift."""

from .checker import DriftReport, analyze_timestamps, simulate_recording

__all__ = ["DriftReport", "analyze_timestamps", "simulate_recording"]

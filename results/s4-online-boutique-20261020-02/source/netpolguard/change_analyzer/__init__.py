"""Offline manifest changes; impact hints are heuristic, not probe verdicts."""

from .analysis import analyze_changes, load_snapshot

__all__ = ["analyze_changes", "load_snapshot"]

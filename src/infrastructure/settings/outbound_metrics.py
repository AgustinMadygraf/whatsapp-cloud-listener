"""
Path: src/infrastructure/settings/outbound_metrics.py
"""

from __future__ import annotations

from collections import defaultdict


class OutboundMetrics:
    def __init__(self) -> None:
        self._counters: dict[str, int] = defaultdict(int)

    def increment_sent(self) -> None:
        self._counters["whatsapp_outbound_total"] += 1

    def increment_failure(self, reason: str) -> None:
        self._counters[f"whatsapp_outbound_failures_total:reason={reason}"] += 1

    def snapshot(self) -> dict[str, int]:
        return dict(self._counters)

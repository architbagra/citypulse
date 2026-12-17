from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


class FeedHealthMonitor:
    """Tracks per-feed consecutive failures and emits circuit-breaker degradation events."""

    def __init__(self, db: Any = None, threshold: int = 3):
        self.db = db
        self.threshold = threshold
        self.failure_counters: Dict[str, int] = {}
        self.degradation_events: List[Dict[str, Any]] = []

    def evaluate_feed(
        self, feed_name: str, status: Optional[str], error: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        if status == "OFFLINE":
            count = self.failure_counters.get(feed_name, 0) + 1
            self.failure_counters[feed_name] = count
            if count == self.threshold:
                return self.trigger_circuit_breaker(feed_name, error)
            return None

        self.failure_counters[feed_name] = 0
        return None

    def trigger_circuit_breaker(
        self, feed_name: str, error: Optional[str]
    ) -> Dict[str, Any]:
        err_label = error or "connection"
        print(f"CIRCUIT BREAKER ENGAGED for {feed_name}: {err_label}")

        degradation_event = {
            "phase": "PHASE 1",
            "title": f"Circuit Breaker Socket Isolation: {feed_name}",
            "status": "COMPLETED",
            "time": datetime.now(timezone.utc).strftime("%H:%M:%S UTC"),
            "detail": (
                f"Detected {self.threshold} consecutive {err_label} timeouts from {feed_name} server. "
                "Automated circuit breaker isolated feed to prevent blocking the ingestion pipeline."
            ),
        }
        self.degradation_events.append(degradation_event)
        return degradation_event

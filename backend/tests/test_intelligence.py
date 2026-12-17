import pytest
from app.database.mongodb import InMemoryDatabase, mask_mongo_url
from intelligence.core.correlation import analyze_and_correlate
from intelligence.core.feed_health import FeedHealthMonitor
from intelligence.core.normalizer import normalize_telemetry


def test_mask_mongo_url_redacts_credentials():
    raw = "mongodb+srv://archit:supersecret123@cluster.mongodb.net/citypulse"
    masked = mask_mongo_url(raw)
    assert "supersecret123" not in masked
    assert "***:***@" in masked


@pytest.mark.asyncio
async def test_in_memory_collection_filters_and_updates():
    db = InMemoryDatabase()
    await db.zones.insert_many(
        [
            {"id": "sector-a", "status": "CRITICAL"},
            {"id": "sector-b", "status": "ELEVATED"},
        ]
    )

    assert await db.zones.count_documents({"status": "CRITICAL"}) == 1
    filtered = await db.zones.find({"id": "sector-b"}).to_list(length=10)
    assert len(filtered) == 1
    assert filtered[0]["status"] == "ELEVATED"

    miss = await db.zones.update_one({"id": "missing"}, {"$set": {"status": "NOMINAL"}})
    assert miss.matched_count == 0
    assert miss.modified_count == 0


def test_normalize_telemetry_uses_synthetic_proxy_when_transit_offline():
    normalized = normalize_telemetry(
        {"precipitation_mm_h": 42.0, "status": "LIVE"},
        {"speed_km_h": 10.0, "status": "LIVE"},
        {"complaint_count": 25, "status": "LIVE"},
        {"status": "OFFLINE", "error": "ECONNREFUSED"},
    )
    transit = normalized["signals"]["transit_speed"]
    assert transit["value"] == 7.5
    assert "SYNTHETIC PROXY" in transit["health"]


def test_correlation_engine_severity_tiers():
    critical = analyze_and_correlate(
        {
            "signals": {
                "precipitation": {"value": 45.0},
                "traffic_speed": {"value": 8.0},
                "citizen_calls": {"value": 30},
                "transit_speed": {"value": 5.5, "health": "DEGRADED (SYNTHETIC PROXY)"},
            }
        }
    )
    assert critical is not None
    assert critical["severity"] == "CRITICAL"

    nominal = analyze_and_correlate(
        {
            "signals": {
                "precipitation": {"value": 2.0},
                "traffic_speed": {"value": 38.0},
                "citizen_calls": {"value": 1},
                "transit_speed": {"value": 22.0, "health": "LIVE"},
            }
        }
    )
    assert nominal is None


def test_feed_health_monitor_triggers_circuit_breaker_on_third_failure():
    monitor = FeedHealthMonitor(threshold=3)
    assert monitor.evaluate_feed("JCTSL_BUS_API", "OFFLINE", "ETIMEDOUT") is None
    assert monitor.evaluate_feed("JCTSL_BUS_API", "OFFLINE", "ETIMEDOUT") is None
    triggered = monitor.evaluate_feed("JCTSL_BUS_API", "OFFLINE", "ETIMEDOUT")
    assert triggered is not None
    assert "JCTSL_BUS_API" in triggered["title"]
    assert monitor.evaluate_feed("JCTSL_BUS_API", "LIVE") is None
    assert monitor.failure_counters["JCTSL_BUS_API"] == 0

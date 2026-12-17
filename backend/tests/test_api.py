import copy
import pytest
from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient
from app.main import app
from app.api.events import MOCK_EVENT


@pytest.fixture
async def async_client(monkeypatch):
    monkeypatch.setenv("SKIP_MONGO_CONNECT", "1")
    async with LifespanManager(app, startup_timeout=10.0, shutdown_timeout=10.0):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            yield client


@pytest.mark.asyncio
async def test_root(async_client):
    response = await async_client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to CityPulse Backend API"}


@pytest.mark.asyncio
async def test_health(async_client):
    response = await async_client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["service"] == "CityPulse Backend API"


@pytest.mark.asyncio
async def test_city_state(async_client):
    response = await async_client.get("/api/city/state")
    assert response.status_code == 200
    assert response.json()["city"] == "Jaipur"


@pytest.mark.asyncio
async def test_get_events_and_by_id(async_client):
    res_list = await async_client.get("/api/events")
    assert res_list.status_code == 200
    events = res_list.json()
    assert isinstance(events, list) and len(events) >= 1

    res_one = await async_client.get(f"/api/events/{events[0]['id']}")
    assert res_one.status_code == 200
    assert res_one.json()["id"] == events[0]["id"]

    res_missing = await async_client.get("/api/events/NONEXISTENT-999")
    assert res_missing.status_code == 404


@pytest.mark.asyncio
async def test_create_event_validation_and_conflict(async_client):
    bad_res = await async_client.post("/api/events", json={"id": "BAD-1"})
    assert bad_res.status_code == 422

    # Ensure initial seed is present, then test duplicate conflict (409)
    await async_client.get("/api/events")
    dup_res = await async_client.post("/api/events", json=MOCK_EVENT)
    assert dup_res.status_code == 409

    custom = copy.deepcopy(MOCK_EVENT)
    custom["id"] = "JPR-TEST-CUSTOM-001"
    create_res = await async_client.post("/api/events", json=custom)
    assert create_res.status_code == 201
    assert create_res.json()["id"] == "JPR-TEST-CUSTOM-001"


@pytest.mark.asyncio
async def test_get_zones_and_by_id(async_client):
    response = await async_client.get("/api/zones")
    assert response.status_code == 200
    zones = response.json()
    assert isinstance(zones, list) and len(zones) >= 5

    res_one = await async_client.get("/api/zones/sector-a")
    assert res_one.status_code == 200
    assert res_one.json()["id"] == "sector-a"

    res_missing = await async_client.get("/api/zones/sector-unknown")
    assert res_missing.status_code == 404


@pytest.mark.asyncio
async def test_get_feeds_replay_and_relationships(async_client):
    for endpoint in [
        "/api/feeds",
        "/api/feeds/degradation",
        "/api/replay",
        "/api/relationships/causes",
        "/api/relationships/empirical",
        "/api/relationships/historical",
        "/api/relationships/recovery",
    ]:
        res = await async_client.get(endpoint)
        assert res.status_code == 200, f"Failed on {endpoint}"
        assert isinstance(res.json(), list)


@pytest.mark.asyncio
async def test_explain_deterministic_fallback(async_client, monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    response = await async_client.post(
        "/api/explain",
        json={
            "eventId": "JPR-2024-0819-B",
            "evidence": {
                "precipitation_mm_h": 51.0,
                "traffic_speed_km_h": 5.5,
                "citizen_calls": 42,
                "time_window": "14:00-14:30 IST",
                "concordance_score": 91.2,
            },
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["groundedInEvidence"] is True
    assert "51.0 mm/h" in body["explanation"]
    assert "91.2%" in body["explanation"]


@pytest.mark.asyncio
async def test_ingest_trigger_succeeds_even_with_offline_transit(async_client):
    res = await async_client.post("/api/ingest/trigger")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "COMPLETED"
    assert "normalizedSignals" in body

# CityPulse — Live Civic Health & Intelligence Dashboard

CityPulse is a full-stack civic telemetry and spatial-temporal anomaly correlation platform. It normalizes multi-source municipal feeds (meteorology, arterial traffic speed, citizen dispatches, and public transit), evaluates feed health with a circuit breaker, correlates overlapping disruptions across city zones, and renders live geospatial views via Leaflet.

Live Frontend Deployment: [citypulse-fawn-psi.vercel.app](https://citypulse-fawn-psi.vercel.app)

---

## Problem Statement

Municipal operations typically monitor weather gauges, road traffic loops, transit schedules, and citizen helplines in isolated silos. Hyper-localized disruptions—such as flash cloudburst waterlogging causing arterial congestion—are often detected reactively after complaint queues spike. CityPulse unifies these streams into a single normalized timeline and zone-level correlation dashboard.

---

## Key Features

- **Multi-Source Telemetry Normalization (`intelligence/core/normalizer.py`):** Converts heterogeneous weather, traffic, citizen-dispatch, and transit payloads into canonical signals, substituting a traffic-derived proxy when transit telemetry is offline.
- **Spatial-Temporal Correlation Engine (`intelligence/core/correlation.py`):** Evaluates precipitation, arterial velocity, and dispatch thresholds to classify `CRITICAL` / `ELEVATED` incidents with diagnostic chains and hypotheses.
- **Feed Health & Circuit Breaker (`intelligence/core/feed_health.py`):** Tracks consecutive feed timeouts and records degradation events when a threshold is reached.
- **Grounded Explanation Synthesizer (`backend/app/services/llm_explainer.py`):** Generates concise incident summaries strictly from observed evidence (using Gemini 1.5 Flash when `GEMINI_API_KEY` is configured, or a deterministic template fallback otherwise).
- **Interactive Geospatial Dashboard (`src/`):** React 19 + TypeScript + Vite + Tailwind CSS v4 + Leaflet map interface with live monitoring, zone inspection, relationship coupling, event replay, and feed diagnostics views.
- **Resilient Database Layer (`backend/app/database/mongodb.py`):** Async Motor client for MongoDB with automatic in-memory fallback (`InMemoryDatabase`) for local development and offline testing.

---

## Architecture

```text
+--------------------+     /api/*     +---------------------------+
|  React 19 + TS UI  | -------------> |   FastAPI Backend (:8000) |
|  Vite + Leaflet    |                |   app/api/* & services/   |
+--------------------+                +-------------+-------------+
                                                    |
                       +----------------------------+----------------------------+
                       v                                                         v
        +------------------------------+                         +-------------------------------+
        |  Intelligence Core Worker    |                         |  MongoDB (Motor) or           |
        |  normalizer / correlation /  |                         |  In-Memory Fallback Store     |
        |  feed_health circuit breaker |                         +-------------------------------+
        +------------------------------+
```

Additional diagrams and contracts:
- [docs/architecture/system-architecture.md](docs/architecture/system-architecture.md)
- [docs/api/api-contract.md](docs/api/api-contract.md)
- [docs/data/data-model.md](docs/data/data-model.md)

---

## Technology Stack

- **Frontend:** React 19, TypeScript (`strict: true`), Vite 8, Tailwind CSS v4, Leaflet 1.9, Motion, Lucide React, Vitest
- **Backend:** Python 3.11+, FastAPI, Uvicorn, Pydantic v2, Motor (async MongoDB), HTTPX, Pytest
- **Infrastructure & CI:** Docker, Docker Compose, GitHub Actions

---

## Installation & Local Development

### 1. Clone & Configure Environment
```bash
git clone https://github.com/architbagra/citypulse.git
cd citypulse
cp backend/.env.example backend/.env
```

Environment variables (`backend/.env`):
| Variable | Required | Description |
|---|---|---|
| `MONGODB_URL` | Optional | MongoDB/Atlas connection string (falls back to in-memory store if unreachable) |
| `DATABASE_NAME` | Optional | Database name (default: `citypulse`) |
| `CORS_ORIGINS` | Optional | Comma-separated allowed origins (default: `http://localhost:3000,http://127.0.0.1:3000`) |
| `GEMINI_API_KEY` | Optional | Gemini API key for LLM-assisted explanations (uses deterministic synthesizer if unset) |

Optional frontend env: `VITE_API_BASE_URL` (defaults to `/api` via Vite dev proxy).

### 2. Run Backend & Frontend Locally
```bash
# Terminal 1 — Backend
cd backend
pip install -r requirements.txt
PYTHONPATH=".:.." uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend
npm ci
npm run dev
```

Or run via Docker Compose:
```bash
docker compose up -d --build
```
- Frontend: `http://localhost:3000`
- Backend Swagger Docs: `http://localhost:8000/docs`

---

## API Overview

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service and database connection status |
| `GET` | `/api/city/state` | High-level city readiness summary |
| `GET` | `/api/events` / `/api/events/{event_id}` | List civic events or fetch by ID (`404` if missing) |
| `POST` | `/api/events` | Create a validated `CivicEvent` (`409` on duplicate ID) |
| `GET` | `/api/zones` / `/api/zones/{zone_id}` | List monitored zones or fetch by ID |
| `GET` | `/api/feeds` / `/api/feeds/degradation` | Telemetry feed health and degradation log |
| `GET` | `/api/replay` | Historical timeline milestones |
| `GET` | `/api/relationships/{causes,empirical,historical,recovery}` | Coupling and analog datasets |
| `POST` | `/api/explain` | Generate grounded event explanation |
| `POST` | `/api/ingest/trigger` | Trigger one normalization + correlation cycle |

---

## Testing

```bash
# Backend unit & API integration tests (14 tests)
cd backend
SKIP_MONGO_CONNECT=1 PYTHONPATH=".:.." pytest -v

# Frontend typecheck, Vitest unit tests, and production build
npm run lint
npm test
npm run build
```

See [DEVELOPMENT.md](DEVELOPMENT.md) and [CONTRIBUTING.md](CONTRIBUTING.md) for full contributor workflow details.

---

## Future Improvements

- Persist `FeedHealthMonitor` state across worker restarts in MongoDB instead of per-request state.
- Replace simulated telemetry adapters (`intelligence/adapters/`) with live meteorological and traffic API integrations.
- Add React component rendering tests with React Testing Library alongside API client unit tests.

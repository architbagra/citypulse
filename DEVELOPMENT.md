# Development Guide — CityPulse

## Prerequisites
- **Python:** 3.11+ (backend & intelligence worker)
- **Node.js:** 20+ and `npm` (frontend)
- **MongoDB:** Optional locally (MongoDB 7+ or MongoDB Atlas); backend automatically falls back to an in-memory store when MongoDB is unavailable.
- **Docker & Docker Compose:** Optional for full multi-container runs.

## Local Setup

### 1. Backend API (FastAPI)
```bash
cd backend
cp .env.example .env
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=".:.." uvicorn app.main:app --reload --port 8000
```
Interactive API docs are available at `http://localhost:8000/docs`.

### 2. Frontend (React + TypeScript + Vite)
```bash
npm ci
npm run dev
```
Vite serves on `http://localhost:3000` and proxies `/api/*` requests to `http://localhost:8000`.

## Running Tests & Quality Checks

### Backend (`pytest`)
```bash
cd backend
# Fast offline unit/integration mode (uses InMemoryDatabase):
SKIP_MONGO_CONNECT=1 PYTHONPATH=".:.." pytest -v
# Or on Windows PowerShell:
# $env:SKIP_MONGO_CONNECT="1"; $env:PYTHONPATH=".;.."; python -m pytest -v
```

### Frontend (`tsc`, `vitest`, `vite build`)
```bash
npm run lint
npm test
npm run build
```

## Code Conventions
- Keep `"strict": true` passing in `tsconfig.json`.
- Never commit `.env` files or database credentials.
- Every API or intelligence engine change must include regression tests in `backend/tests/` or `src/**/*.test.ts`.

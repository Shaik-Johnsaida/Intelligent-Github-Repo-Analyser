# Intelligent GitHub Repository Analyzer

A full-stack software risk intelligence platform built with **FastAPI**, **SQLAlchemy + Alembic**, and **React + TypeScript + Vite**.

Submit any public `https://github.com/owner/repo` URL to audit structural complexity, Git churn history, test coverage gaps, anonymized contributor ownership, dependency blast radius, cross-artifact consistency, and before-vs-after snapshot risk comparisons.

---

## Core Features

1. **Change Impact Prediction** — Estimates the blast radius and co-change/AST dependents of modifying a specific source file.
2. **7-Dimension Risk Fingerprint** — Weighted `0–100` health score across Structural (`0.18`), Defect (`0.20`), Technical Debt (`0.14`), Test (`0.20`), Change Volatility (`0.12`), Dependency (`0.08`), and Socio-Technical (`0.08`) risk.
3. **Risk Evolution Timeline & Root Causes** — Monthly `YYYY-MM` release velocity progression and correlated commit drivers.
4. **Knowledge & Ownership Risk** — Module Herfindahl-Hirschman Index (HHI) and single-author bottleneck alerts without exposing contributor emails.
5. **Risk Propagation Graph** — Interactive `d3-force` dependency and co-change graph with zoom, pan, and neighborhood highlighting.
6. **Fix Priority Ranking** — Searchable, filterable, sortable remediation table with estimated score reduction and effort tags.
7. **Contract Consistency Checker** — Cross-references code routes, README documentation, OpenAPI specs, environment variables, and CI workflows.
8. **Snapshot Comparison & History** — Tracks up to 20 immutable snapshots per repository, detects unchanged `HEAD` commits automatically, and splits **Code-state** vs **History & people** verdicts.

---

## Project Structure

```text
├── backend/       # FastAPI API, mining pipeline, intelligence engines, Alembic migrations, pytest suite
├── frontend/      # React 19 + TypeScript + Vite SPA, Nginx Dockerfile, oxlint config
├── datasets/      # Exported CSV benchmark summaries & labeled per-file ML datasets
├── data/          # Runtime SQLite database & cloned repository workspace (gitignored)
├── .github/       # GitHub Actions CI workflow (backend tests + frontend lint & build)
├── .env.example   # Environment configuration template
└── docker-compose.yml
```

---

## Quick Start

### 1. Backend (Windows PowerShell)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 1b. Backend (Linux / macOS)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173/`. Vite proxies `/api/*` and `/health` to `http://127.0.0.1:8000`.

### 3. Docker Compose

```bash
cp .env.example .env
docker compose up --build -d
```

Frontend runs at `http://localhost:3000`, Backend API at `http://localhost:8000`.

---

## Running Tests & Checks

```bash
# Backend migrations & tests
cd backend
pytest tests -v

# Frontend lint & build
cd frontend
npm run lint
npm run build
```

---

## Security & Privacy Highlights

- Accepts only canonical public `https://github.com/owner/repo` URLs (local paths and invalid schemes return HTTP `422`).
- Contributor emails are hashed internally (`sha256` prefix) and never returned in ownership APIs or snapshot datasets.
- Restricted `CORS_ORIGINS`, `slowapi` rate limiting (`10/minute` on `/analyze`), optional `X-API-Key` protection, symlink skipping, repo footprint/file-count caps, and bounded `CLONE_DEPTH=500`.

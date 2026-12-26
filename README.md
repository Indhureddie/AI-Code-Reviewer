# AI-Assisted Code Review Platform

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-Vite-61DAFB?logo=react&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

A full-stack developer productivity platform that automates the first stage of software code review by combining **deterministic static analysis (Python AST)**, **Google Gemini AI explanations**, **PostgreSQL persistence**, and **GitHub Pull Request integration**.

---

## Why Static Analysis + AI?

Instead of blindly sending raw code to an LLM, this platform uses a two-stage pipeline:
1. **Python AST Static Analyzer** detects exact, factual issues with guaranteed line numbers (fast, free, and deterministic).
2. **Gemini AI Engine** explains *why* a flagged issue matters and suggests a fix—only on demand—and **caches the explanation in PostgreSQL** to save API quota and latency.

---

## Architecture

```mermaid
flowchart TD
    User["Developer (Browser)"] --> FE["Frontend: React + Vite Dashboard"]
    FE -->|"REST JSON"| BE["Backend: FastAPI"]
    BE --> AST["Static Analyzer (Python AST)"]
    BE <-->|"SQLAlchemy 2.0"| DB["Database: PostgreSQL"]
    BE -->|"±10-line Snippet"| AI["AI Engine (Google Gemini)"]
    AI -->|"Cached in DB"| DB
    BE <-->|"REST API v3"| GH["GitHub Pull Requests"]
```

---

## Features Implemented

- **Python AST Static Code Analyzer**
  - Detects syntax errors, unused imports (ignoring `ast.Store` overwrites), long functions, missing docstrings (classes & functions), and McCabe cyclomatic complexity (isolating nested scopes).
  - Returns structured issues with severity (`high`, `medium`, `low`), line/column numbers, and rule-based suggestions.
- **PostgreSQL Persistence (SQLAlchemy 2.0)**
  - Normalized schema with `users`, `projects`, `reviews`, and `issues` tables.
  - Full review history with detail lookup, filtering by project, and safe deletion.
- **React Dashboard**
  - Paste code or upload `.py` files, tune complexity/length thresholds, inspect KPI cards and color-coded issue reports, and browse/delete saved PostgreSQL review history.
  - Live `API Online` / `API Offline` health indicator.
- **AI Explanations with Caching**
  - One-click **Explain with AI** calls Google Gemini with a focused `±10`-line code snippet.
  - Saves explanations in PostgreSQL (`issues.ai_explanation`) with optional regeneration (`?force=true`).
- **GitHub PR Integration**
  - Connects to GitHub repositories, lists open Pull Requests, fetches changed `.py` files at `head_sha`, and generates automated review results from Pull Request code.
- **Automated Test Suite & Docker**
  - `pytest` unit and integration tests using isolated test databases and mocked external APIs (**19 passing tests**).
  - Multi-stage Dockerfiles + Docker Compose stack (`db`, `backend`, `frontend`).

---

## Screenshots

*(Captured from the running application and stored inside `docs/`.)*

| Code Review Dashboard | AI Explanation | GitHub PR Review |
| :---: | :---: | :---: |
| ![Dashboard](docs/dashboard.png) | ![AI Explanation](docs/ai-explanation.png) | ![GitHub PR Review](docs/github-pr-review.png) |

---

## Project Structure

```text
AI-Code-Reviewer/
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI routers (health, users, projects, review, issues, github)
│   │   ├── core/           # Settings & SQLAlchemy database engine
│   │   ├── models/         # ORM models (User, Project, Review, Issue)
│   │   ├── schemas/        # Pydantic request/response schemas
│   │   ├── services/       # AST analyzer, Gemini AI explainer, GitHub client
│   │   └── main.py         # App entry point, CORS, lifespan table creation
│   ├── tests/              # 19 automated unit & integration tests (pytest)
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/client.js   # Centralized fetch client
│   │   └── components/     # CodeInputPanel, ReviewResults, HistorySidebar, GitHubPanel
│   ├── Dockerfile          # Multi-stage Node build + Nginx
│   ├── nginx.conf
│   └── package.json
├── docs/                   # Screenshots & architecture assets
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Quick Start (Docker Compose - Tested Locally)

### Prerequisites

Make sure you have installed:

- Git
- Docker Desktop (with WSL 2 enabled on Windows)

### 1. Clone the repository

```bash
git clone https://github.com/Indhureddie/AI-Code-Reviewer.git

cd AI-Code-Reviewer

### Prerequisites

Make sure you have installed:
- **Git**
- **Docker Desktop** (with **WSL 2** enabled on Windows)

### 1. Clone the repository

```bash
git clone https://github.com/Indhureddie/AI-Code-Reviewer.git
cd AI-Code-Reviewer
```

### 2. Configure environment variables

Create your local `.env` file from the template:

```powershell
# Windows (PowerShell / Command Prompt)
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

Open `.env` and update your values:

```env
POSTGRES_PASSWORD=your_password_here
LLM_API_KEY=your_gemini_api_key_here
GITHUB_TOKEN=your_github_token_here
```

**Notes:**
- `POSTGRES_PASSWORD` can be any local password for the Docker database.
- `LLM_API_KEY` (free key from Google AI Studio) is required for AI explanations.
- `GITHUB_TOKEN` is optional and only required for private repos or posting PR comments.

### 3. Start the application

Make sure Docker Desktop is running, then run:

```bash
docker compose up --build
```

Docker will automatically build and start:
- **React frontend** (served by Nginx)
- **FastAPI backend**
- **PostgreSQL database**

### 4. Open the application

- **Frontend Dashboard:** http://localhost:3000
- **FastAPI Swagger Documentation:** http://localhost:8000/docs
- **Database Health Check:** http://localhost:8000/health/db

*(To stop all containers later, press `Ctrl + C` and run `docker compose down`.)*

---

## Quick Start (Option 2: Local Development)

### Backend
```bash
cd backend
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

---

## Running Automated Tests

All external APIs (Gemini & GitHub) and the database are isolated/mocked in tests:

```bash
cd backend
python -m pytest -v
```

Current suite: **19 tests passing** (`test_analyzer.py`, `test_api.py`, `test_ai_explainer.py`).

---

## Key API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` / `/health/db` | Server and PostgreSQL health checks |
| `POST` | `/api/v1/review` | Analyze Python code and save review + issues |
| `GET` | `/api/v1/reviews` | List saved review history |
| `GET` / `DELETE` | `/api/v1/reviews/{id}` | Inspect full review or delete it |
| `POST` | `/api/v1/issues/{id}/explain` | Generate & cache Gemini AI explanation (`?force=true` regenerates) |
| `POST` / `GET` | `/api/v1/users` | Create and list users |
| `POST` / `GET` / `DELETE` | `/api/v1/projects` | Manage projects linked to reviews |
| `GET` | `/api/v1/github/repos/{owner}/{repo}` | Connect/inspect a GitHub repository |
| `GET` | `/api/v1/github/repos/{owner}/{repo}/pulls` | List Pull Requests |
| `POST` | `/api/v1/github/analyze-pr` | Analyze PR `.py` files and optionally post a Markdown comment |

---

## Environment Variables

| Variable | Required | Purpose |
| :--- | :---: | :--- |
| `DATABASE_URL` | Yes | PostgreSQL connection URL (`postgresql+psycopg://...`) |
| `CORS_ORIGINS` | Yes | Comma-separated allowed frontend URLs |
| `LLM_API_KEY` | For AI | Google Gemini API key |
| `LLM_MODEL` | No | Default: `gemini-3.5-flash-lite` |
| `GITHUB_TOKEN` | For PR comments | GitHub fine-grained PAT (`Contents: Read`, `Pull requests: Read & write`) |

---

## Future Improvements

- Add JWT authentication & password hashing for multi-user workspaces
- Add Alembic database migrations for versioned schema evolution
- Support JavaScript/TypeScript static analysis (e.g., ESLint / Tree-sitter)
- Add GitHub Webhooks to auto-trigger reviews whenever a PR is opened

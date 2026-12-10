# Vruddha Saathi

Backend decision engine, scrapers, DigiLocker verification, and NHA-aligned schema for Indian senior healthcare scheme / insurance optimization — plus a minimal Thread-styled workbench UI.

## Stack

- **Backend:** Python, FastAPI, httpx, BeautifulSoup, deterministic optimizer
- **Frontend:** React, TypeScript, Vite, Tailwind CSS v4, React Router, Lucide
- **Database:** PostgreSQL schema in `backend/database_schema.sql` (Supabase-ready)

## Quick start

### 1. Backend

Use a project venv (recommended on Windows — avoids long-path install failures for PaddleOCR):

```bash
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt paddlepaddle paddleocr
set SCRAPER_ALLOW_SEED=1
.venv\Scripts\uvicorn main:app --reload --port 8000
```

Check OCR: `GET http://127.0.0.1:8000/api/auth/ocr/status` → `"available": true`

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 — public landing with PM-JAY metrics. API is proxied to `:8000`.

### Auth (no DigiLocker)

Use **Get started** walkthrough: age, state, ration card, CGHS/ECHS, optional document upload → session + eligibility snapshot.

### Supabase (optional)

See [SUPABASE_SETUP.md](./SUPABASE_SETUP.md). Without it, JSON + memory still work.

## Modules

| File | Role |
|------|------|
| `backend/scraper_pipeline.py` | PM-JAY HBP, hospitals, IRDAI CIS scrapers |
| `backend/database_schema.sql` | NHA BIS/TMS mirror tables |
| `backend/auth_digilocker.py` | DigiLocker OAuth2 + OCR fallback (zero raw PII) |
| `backend/optimizer_engine.py` | Pathway A / B deterministic calculator |
| `backend/main.py` | FastAPI routes |

## Guardrails

- CGHS / ECHS / CAPF → hard veto on Ayushman Vay Vandana auto-switch
- No LLM financial math
- Masked / hashed identifiers only

*Informational only — not medical advice.*

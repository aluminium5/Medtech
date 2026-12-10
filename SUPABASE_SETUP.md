# Supabase setup — Vruddha Saathi

The API works **without** Supabase (JSON files + memory). Connect Postgres when you want durable sessions and scraped masters.

## 1. Create project

1. Go to [https://supabase.com](https://supabase.com) → New project  
2. Note region (prefer `ap-south-1` / Mumbai)  
3. Set a strong database password and save it  

## 2. Apply schema

1. Open **SQL Editor** in Supabase  
2. Paste the full contents of `backend/database_schema.sql`  
3. Run it  

If `to_tsvector` / gin index errors appear on free tier, you can comment out the `idx_hbp_name_trgm` line and re-run.

## 3. Connection string

1. **Project Settings → Database → Connection string → URI**  
2. Replace `[YOUR-PASSWORD]`  
3. Copy into `backend/.env`:

```env
DATABASE_URL=postgresql://postgres....supabase.com:6543/postgres
SCRAPER_ALLOW_SEED=1
```

For local Python, the **Session mode** (port `5432`) or **Transaction pooler** (`6543`) both work; if SSL fails, append `?sslmode=require`.

## 4. Install driver & restart API

```bash
cd backend
pip install "psycopg[binary]"
# ensure .env is loaded (python-dotenv is already a dependency via pydantic-settings)
uvicorn main:app --reload --port 8000
```

Load env in PowerShell before start if needed:

```powershell
Get-Content .env | ForEach-Object {
  if ($_ -match '^\s*#' -or $_ -notmatch '=') { return }
  $k,$v = $_.Split('=',2); Set-Item -Path "env:$k" -Value $v.Trim()
}
```

## 5. Verify

- `GET http://127.0.0.1:8000/api/db/status` → `configured: true`, `ping.ok: true`  
- `POST /api/scrapers/run` → `supabase_upsert` counts > 0  
- Complete **Get started** walkthrough → row appears in `eligibility_sessions`  

## 6. What syncs today

| Data | Destination |
|------|-------------|
| HBP packages (after scrape) | `hbp_packages` |
| Empanelled hospitals | `empanelled_hospitals` |
| Walkthrough sessions | `eligibility_sessions` |

CIS / private policies remain in API memory + session JSON until you extend upserts (schema table `private_insurance_cis_master` is ready).

## Without Supabase

Skip all of the above. Landing metrics, walkthrough, private insurance, and Assess still run on local JSON.

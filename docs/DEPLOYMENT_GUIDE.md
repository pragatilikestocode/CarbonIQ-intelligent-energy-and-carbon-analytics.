# CarbonIQ — Deployment Guide

## Run locally

```bash
# 1. Clone and enter repository
git clone https://github.com/YOUR_USERNAME/CarbonIQ-Repository.git
cd CarbonIQ-Repository

# 2. Backend
pip install -r requirements.txt
cp .env.example .env           # then edit as needed
uvicorn backend.app:app --port 8000

# 3. Frontend (second terminal)
cd dashboard/frontend
npm install
npm run dev                    # http://localhost:5173
```

## Environment variables (`.env`)

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `CARBONIQ_ENV` | No | `development` | `development` / `production` |
| `CARBONIQ_CORS_ORIGINS` | Prod | (dev list) | Comma-separated allowed origins; production requires explicit origins |
| `CARBONIQ_GITHUB_REPO` | No | (empty) | `owner/repo` for CI/CD status panel |
| `CARBONIQ_GITHUB_TOKEN` | No | (empty) | GitHub personal access token (public_repo scope) |
| `CARBONIQ_LOG_LEVEL` | No | `INFO` | Logging verbosity |

Frontend:

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `VITE_API_BASE` | Prod | (empty = same-origin) | Backend origin (no path); Vite embeds it at build time |

### Vercel + Render production connection

In Vercel, set `VITE_API_BASE` to `https://carboniq-intelligent-energy-and-carbon.onrender.com`
for the Production environment (and Preview too, if preview deployments should use this
backend). Do not add `/api`; the frontend adds the route prefix itself. Rebuild and
redeploy the frontend after changing this variable.

In Render, set `CARBONIQ_ENV=production` and `CARBONIQ_CORS_ORIGINS` to the exact
Vercel origin, including `https://` but with no path or trailing slash, for example
`https://your-project.vercel.app`. Include a custom Vercel domain as an additional
comma-separated origin if users access the app through it. The API does not require
cookies or credentials, so CORS credentials remain disabled. Redeploy the backend
after changing its environment variables.

## Production build

```bash
# Backend: serve with gunicorn / uvicorn workers
pip install gunicorn
gunicorn backend.app:app -k uvicorn.workers.UvicornWorker \
  --workers 2 --bind 0.0.0.0:8000

# Frontend: build then serve dist/ with any static host
cd dashboard/frontend
VITE_API_BASE=https://api.your-domain.com npm run build
# deploy dist/ to Vercel, Netlify, Nginx, S3+CloudFront, etc.
```

## Render (backend)

1. Create a new **Web Service** pointing at this repository.
2. Build command: `pip install -r requirements.txt`
3. Start command: `uvicorn backend.app:app --host 0.0.0.0 --port $PORT`
4. Environment variables: add `CARBONIQ_ENV=production`,
   `CARBONIQ_CORS_ORIGINS=https://your-frontend.vercel.app`
5. Ensure `outputs/` CSVs are present (Git LFS or volume mount).

## Vercel (frontend)

1. Import repository, set framework to **Vite**.
2. Root directory: `dashboard/frontend`
3. Build command: `npm run build`, output: `dist`.
4. Environment variable: `VITE_API_BASE=https://your-backend.render.com`

## Health checks

The backend exposes `/api/health` and `/api/system/health` — use these for
load-balancer health checks.

## Security checklist

- [ ] `CARBONIQ_CORS_ORIGINS` lists only the production frontend URL
- [ ] No `*` wildcard CORS in production
- [ ] `CARBONIQ_GITHUB_TOKEN` stored as a repository secret, not in `.env`
- [ ] `outputs/` CSVs do not contain PII
- [ ] Backend runs behind HTTPS in production
- [ ] `CARBONIQ_ENV=production` disables extra dev-only origins
- [ ] Rate limiting applied at the reverse proxy or load balancer layer

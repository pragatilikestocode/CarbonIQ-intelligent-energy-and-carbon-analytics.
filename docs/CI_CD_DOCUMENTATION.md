# CarbonIQ — CI/CD Documentation

## Workflows

Both workflows live in `.github/workflows/`.

### `ci.yml` — Continuous Integration

Triggers: push to `main`/`master`, pull requests.

**Backend job (`backend`):**
1. `actions/checkout@v4`
2. Set up Python 3.12 (`actions/setup-python@v5`, pip cache)
3. Install dependencies (`requirements.txt`)
4. `python -m compileall backend experiments` — syntax validation
5. `pytest backend/tests -v` — 13 API tests
6. Uvicorn startup + `curl` smoke test of `/api/health`, `/api/overview`, `/api/system/health`

**Frontend job (`frontend`):**
1. `actions/checkout@v4`
2. Set up Node 20 (`actions/setup-node@v4`, npm cache)
3. `npm ci`
4. `npx tsc --noEmit` — type check
5. `npm run build` — production build

Both jobs must pass for a green check.

### `deploy.yml` — Continuous Delivery (prepared)

Triggers: push to `main`, workflow_dispatch.

The deploy **job** contains `if: false` and will not run until you:

1. Choose a hosting provider (see DEPLOYMENT_GUIDE.md).
2. Add repository secrets:
   - `VITE_API_BASE` — public backend URL for the frontend build.
   - Provider-specific credentials (e.g. `RENDER_DEPLOY_HOOK_URL`).
3. Update the deploy job to call your provider's deployment API.

**Current build job:** builds frontend (`npm run build`) and uploads:
- `frontend-dist` artifact — `dashboard/frontend/dist/`
- `backend-app` artifact — `backend/`, `requirements.txt`, required CSVs

## CI/CD status panel (System Health module)

The backend exposes `/api/system/ci-cd` which calls the GitHub Actions API
using `CARBONIQ_GITHUB_TOKEN` and `CARBONIQ_GITHUB_REPO`. When these env
vars are not set, the endpoint honestly reports "Not configured" — it never
fabricates build success.

To enable:
```
CARBONIQ_GITHUB_REPO=owner/repo
CARBONIQ_GITHUB_TOKEN=ghp_xxxx   # public_repo scope; leave blank for public repos
```

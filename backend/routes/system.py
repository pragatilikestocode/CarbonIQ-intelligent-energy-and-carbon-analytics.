"""System Health, CI/CD status and dataset catalog endpoints."""
from __future__ import annotations

import datetime
import logging
import os

import httpx
from fastapi import APIRouter

import backend.data as _data
from backend.config import BASE_DIR, get_settings
from backend.data import (
    DATA_DIR,
    M1_OUTPUTS,
    M2_OUTPUTS,
    OUTPUTS_DIR,
    VIZ_DIR,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/system", tags=["system"])

_last_refresh: datetime.datetime | None = None


def set_refresh_time():
    global _last_refresh
    _last_refresh = datetime.datetime.now(datetime.timezone.utc)


def _format_run(run: dict) -> dict:
    return {
        "id": run.get("id"),
        "name": run.get("name"),
        "branch": run.get("head_branch"),
        "event": run.get("event"),
        "status": run.get("status"),
        "conclusion": run.get("conclusion"),
        "created_at": run.get("created_at"),
        "updated_at": run.get("updated_at"),
        "html_url": run.get("html_url"),
    }


def _compute_overall_status(backend_wf: dict | None, frontend_wf: dict | None, latest: dict | None) -> str:
    items = [w for w in (backend_wf, frontend_wf) if w is not None]
    if not items and latest is not None:
        items = [latest]
    if not items:
        return "No runs"

    statuses = [str(i.get("status") or "").lower() for i in items]
    conclusions = [str(i.get("conclusion") or "").lower() for i in items if i.get("conclusion")]

    if any(s == "in_progress" for s in statuses):
        return "running"
    if any(s == "queued" for s in statuses):
        return "queued"
    if any(c in ("failure", "timed_out", "action_required", "startup_failure") for c in conclusions):
        return "failed"
    if any(c == "cancelled" for c in conclusions):
        return "cancelled"
    if conclusions and all(c in ("success", "neutral", "skipped") for c in conclusions):
        return "success"
    return statuses[0] or "unknown"


@router.get("/health")
def system_health():
    """Extended health: backend, data, models, refresh timestamp."""
    df_workloads = _data.df_workloads
    df_details = _data.df_details
    checks = {
        "backend": {"status": "UP", "detail": "FastAPI responding"},
        "data": {
            "status": "UP" if (df_workloads is not None and not df_workloads.empty) else "DOWN",
            "detail": (
                f"{len(df_workloads) if df_workloads is not None else 0} workloads, "
                f"{len(df_details) if df_details is not None else 0} device instances loaded"
            ),
        },
        "models": {
            "status": "UP" if (M1_OUTPUTS / "rf_model_performance.csv").exists() else "DOWN",
            "detail": (
                "RF energy & carbon forecasting metrics present"
                if (M1_OUTPUTS / "rf_model_performance.csv").exists()
                else "Missing rf_model_performance.csv"
            ),
        },
    }
    overall = "HEALTHY" if all(c["status"] == "UP" for c in checks.values()) else "DEGRADED"
    return {
        "status": overall,
        "checks": checks,
        "latest_refresh_utc": _last_refresh.isoformat() if _last_refresh else None,
        "version": os.environ.get("CARBONIQ_RELEASE", "4.0.0"),
    }


@router.get("/ci-cd")
def ci_cd_status():
    """
    Real GitHub Actions status via the GitHub REST API.
    Supports public repositories without a token; optional CARBONIQ_GITHUB_TOKEN
    is kept strictly server-side and never exposed in API responses.
    Never fabricates workflow runs or statuses.
    """
    settings = get_settings()
    repo = (settings.github_repo or "").strip()
    local_wf_dir = BASE_DIR / ".github" / "workflows"
    local_workflows = sorted(p.name for p in local_wf_dir.glob("*.y*ml")) if local_wf_dir.exists() else []

    if not repo:
        return {
            "configured": False,
            "status": "Not configured",
            "overall_status": "Not configured",
            "repo": None,
            "local_workflows": local_workflows,
            "detail": "Set CARBONIQ_GITHUB_REPO (owner/repo) to enable live GitHub Actions lookup.",
        }

    actions_url = f"https://github.com/{repo}/actions"
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "CarbonIQ-Backend",
    }
    if settings.github_token:
        headers["Authorization"] = f"Bearer {settings.github_token}"

    try:
        with httpx.Client(timeout=12) as client:
            wf_resp = client.get(
                f"https://api.github.com/repos/{repo}/actions/workflows",
                headers=headers,
            )
            if wf_resp.status_code in (403, 429):
                return {
                    "configured": True,
                    "repo": repo,
                    "actions_url": actions_url,
                    "status": "Rate limited",
                    "overall_status": "Rate limited",
                    "local_workflows": local_workflows,
                    "detail": "GitHub API rate limit reached. Configure an optional server-side CARBONIQ_GITHUB_TOKEN to increase quota.",
                }
            wf_resp.raise_for_status()
            remote_workflows = wf_resp.json().get("workflows", [])

            runs_resp = client.get(
                f"https://api.github.com/repos/{repo}/actions/runs",
                params={"per_page": 20},
                headers=headers,
            )
            if runs_resp.status_code in (403, 429):
                return {
                    "configured": True,
                    "repo": repo,
                    "actions_url": actions_url,
                    "status": "Rate limited",
                    "overall_status": "Rate limited",
                    "local_workflows": local_workflows,
                    "remote_workflows": [w.get("name") for w in remote_workflows],
                    "detail": "GitHub API rate limit reached while fetching workflow runs.",
                }
            runs_resp.raise_for_status()
            workflow_runs = runs_resp.json().get("workflow_runs", [])
    except httpx.HTTPError as exc:
        logger.warning("GitHub API lookup failed for %s: %s", repo, exc)
        return {
            "configured": True,
            "repo": repo,
            "actions_url": actions_url,
            "status": "Unreachable",
            "overall_status": "Unreachable",
            "local_workflows": local_workflows,
            "detail": f"GitHub API request failed: {type(exc).__name__}",
        }

    if not remote_workflows and not workflow_runs:
        return {
            "configured": True,
            "repo": repo,
            "actions_url": actions_url,
            "status": "No runs",
            "overall_status": "No runs",
            "local_workflows": local_workflows,
            "remote_workflows": [],
            "backend_workflow": None,
            "frontend_workflow": None,
            "detail": (
                "No GitHub Actions workflows or runs found on the remote repository yet. "
                "Local workflow files exist (.github/workflows/) — push to master to trigger runs."
                if local_workflows
                else "No GitHub Actions workflow files found."
            ),
        }

    if not workflow_runs:
        return {
            "configured": True,
            "repo": repo,
            "actions_url": actions_url,
            "status": "No runs",
            "overall_status": "No runs",
            "local_workflows": local_workflows,
            "remote_workflows": [w.get("name") for w in remote_workflows],
            "backend_workflow": None,
            "frontend_workflow": None,
            "detail": "Workflows are registered on GitHub, but no workflow runs have executed yet.",
        }

    latest_raw = workflow_runs[0]
    latest = _format_run(latest_raw)
    last_success_raw = next((r for r in workflow_runs if r.get("conclusion") == "success"), None)

    backend_raw = next((r for r in workflow_runs if "backend" in str(r.get("name", "")).lower()), None)
    frontend_raw = next((r for r in workflow_runs if "frontend" in str(r.get("name", "")).lower()), None)

    backend_wf = _format_run(backend_raw) if backend_raw else None
    frontend_wf = _format_run(frontend_raw) if frontend_raw else None

    # Fallback: if a unified CI workflow ran with 'backend' / 'frontend' jobs, inspect latest run's jobs
    if (backend_wf is None or frontend_wf is None) and latest_raw.get("jobs_url"):
        try:
            with httpx.Client(timeout=8) as client:
                jobs_resp = client.get(latest_raw["jobs_url"], headers=headers)
                if jobs_resp.status_code == 200:
                    jobs = jobs_resp.json().get("jobs", [])
                    for job in jobs:
                        jname = str(job.get("name", "")).lower()
                        jinfo = {
                            "id": latest_raw.get("id"),
                            "name": job.get("name"),
                            "branch": latest_raw.get("head_branch"),
                            "event": latest_raw.get("event"),
                            "status": job.get("status"),
                            "conclusion": job.get("conclusion"),
                            "created_at": job.get("started_at") or latest_raw.get("created_at"),
                            "updated_at": job.get("completed_at") or latest_raw.get("updated_at"),
                            "html_url": job.get("html_url") or latest_raw.get("html_url"),
                        }
                        if backend_wf is None and "backend" in jname:
                            backend_wf = jinfo
                        if frontend_wf is None and "frontend" in jname:
                            frontend_wf = jinfo
        except httpx.HTTPError:
            pass

    overall_status = _compute_overall_status(backend_wf, frontend_wf, latest)

    return {
        "configured": True,
        "repo": repo,
        "actions_url": actions_url,
        "status": latest.get("status") or "unknown",
        "overall_status": overall_status,
        "local_workflows": local_workflows,
        "remote_workflows": [w.get("name") for w in remote_workflows],
        "backend_workflow": backend_wf,
        "frontend_workflow": frontend_wf,
        "latest_run": latest,
        "last_success": _format_run(last_success_raw) if last_success_raw else None,
        "recent_runs": [_format_run(r) for r in workflow_runs[:8]],
    }


@router.get("/datasets")
def dataset_catalog():
    """Honest catalog of the datasets the backend serves, with real row counts."""
    df_workloads = _data.df_workloads
    df_details = _data.df_details

    def _csv_rows(p):
        try:
            return int(sum(1 for _ in open(p, "r", encoding="utf-8", errors="ignore"))) - 1
        except OSError:
            return None

    entries = [
        {"name": "carboniq_full_integrated_workload.csv", "category": "workloads", "rows": len(df_workloads) if df_workloads is not None else 0, "source": "SAS integration (Member 1+2+3)"},
        {"name": "carboniq_full_integrated_detail.csv", "category": "device telemetry", "rows": len(df_details) if df_details is not None else 0, "source": "SAS integration (Member 1+2+3)"},
        {"name": "carboniq_executive_summary.csv", "category": "summary", "rows": 1, "source": "SAS integration"},
        {"name": "rf_model_performance.csv", "category": "model metrics", "rows": _csv_rows(M1_OUTPUTS / "rf_model_performance.csv"), "source": "Member 2 RF validation"},
        {"name": "rf_test_predictions.csv", "category": "model predictions", "rows": _csv_rows(M1_OUTPUTS / "rf_test_predictions.csv"), "source": "Member 2 RF test scoring"},
        {"name": "gpu_emissions_summary.csv", "category": "emissions", "rows": _csv_rows(M2_OUTPUTS / "gpu_emissions_summary.csv"), "source": "Member 3 emissions calculation"},
        {"name": "national_carbon_features.csv", "category": "carbon features", "rows": _csv_rows(DATA_DIR / "national_carbon_features.csv"), "source": "Member 3 feature engineering"},
    ]
    experiments = OUTPUTS_DIR / "model_experiments"
    if experiments.exists():
        for f in sorted(experiments.glob("*.csv")):
            entries.append({"name": f.name, "category": "experiments", "rows": _csv_rows(f), "source": "Controlled ML experiments"})

    pdfs = [f for f in VIZ_DIR.glob("*.pdf")] if VIZ_DIR.exists() else []
    return {
        "datasets": [e for e in entries if e["rows"] is not None],
        "pdf_reports": len(pdfs),
    }

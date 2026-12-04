"""Backend API tests — run with `pytest backend/tests -v`.

These tests exercise the API against the real repository datasets
(outputs/ CSVs), so they require the repository's data files to be present.
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.app import app, create_app
from backend.config import get_settings


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "HEALTHY"
    assert body["datasets_loaded"]["workloads"] > 0
    assert body["datasets_loaded"]["device_instances"] > 0


def test_production_cors_uses_explicit_origin(monkeypatch):
    origin = "https://carboniq.example.vercel.app"
    monkeypatch.setenv("CARBONIQ_ENV", "production")
    monkeypatch.setenv("CARBONIQ_CORS_ORIGINS", f"{origin}/")
    get_settings.cache_clear()
    try:
        settings = get_settings()
        assert settings.allowed_cors_origins == [origin]

        with TestClient(create_app()) as production_client:
            response = production_client.options(
                "/api/health",
                headers={
                    "Origin": origin,
                    "Access-Control-Request-Method": "GET",
                    "Access-Control-Request-Headers": "content-type",
                },
            )
        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == origin
        assert "GET" in response.headers["access-control-allow-methods"]
        assert "content-type" in response.headers["access-control-allow-headers"].lower()
        assert "access-control-allow-credentials" not in response.headers
    finally:
        get_settings.cache_clear()


def test_production_cors_rejects_wildcard(monkeypatch):
    from pydantic import ValidationError

    monkeypatch.setenv("CARBONIQ_ENV", "production")
    monkeypatch.setenv("CARBONIQ_CORS_ORIGINS", "*")
    get_settings.cache_clear()
    try:
        with pytest.raises(ValidationError, match="wildcards and URL paths are not allowed"):
            get_settings()
    finally:
        get_settings.cache_clear()


def test_overview_matches_executive_summary(client):
    r = client.get("/api/overview")
    assert r.status_code == 200
    body = r.json()
    assert body["workloads"] == 74849
    assert body["device_instances"] == 96893
    assert abs(body["actual_energy_kwh"] - 2657.347) < 0.01
    assert body["anomaly_count"] == 21929
    assert body["anomaly_device_instances"] == 28887
    assert body["model_perf"]["test_r2"] is not None


def test_system_health(client):
    r = client.get("/api/system/health")
    assert r.status_code == 200
    body = r.json()
    assert body["checks"]["backend"]["status"] == "UP"
    assert body["checks"]["data"]["status"] == "UP"
    assert body["latest_refresh_utc"] is not None


def test_ci_cd_status_and_edge_cases(client, monkeypatch):
    # Live or network-isolated call must never fabricate fake success
    r = client.get("/api/system/ci-cd")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] in {
        "Not configured", "Rate limited", "Unreachable",
        "No runs", "queued", "in_progress", "completed",
    }

    # Explicit "Not configured" when CARBONIQ_GITHUB_REPO is empty
    monkeypatch.setenv("CARBONIQ_GITHUB_REPO", "")
    get_settings.cache_clear()
    try:
        r_unconf = client.get("/api/system/ci-cd")
        assert r_unconf.status_code == 200
        assert r_unconf.json()["configured"] is False
        assert r_unconf.json()["status"] == "Not configured"
    finally:
        monkeypatch.delenv("CARBONIQ_GITHUB_REPO", raising=False)
        get_settings.cache_clear()


def test_ci_cd_github_parsing_and_token_redaction(client, monkeypatch):
    monkeypatch.setenv("CARBONIQ_GITHUB_REPO", "pragatilikestocode/CarbonIQ-intelligent-energy-and-carbon-analytics.")
    monkeypatch.setenv("CARBONIQ_GITHUB_TOKEN", "ghp_secret_should_never_leak")
    get_settings.cache_clear()

    wf_resp = MagicMock(status_code=200)
    wf_resp.raise_for_status = MagicMock()
    wf_resp.json.return_value = {"workflows": [{"name": "Backend CI"}, {"name": "Frontend CI"}]}

    runs_resp = MagicMock(status_code=200)
    runs_resp.raise_for_status = MagicMock()
    runs_resp.json.return_value = {
        "workflow_runs": [
            {
                "id": 1001,
                "name": "Backend CI",
                "head_branch": "master",
                "event": "push",
                "status": "completed",
                "conclusion": "success",
                "created_at": "2026-12-03T12:00:00Z",
                "updated_at": "2026-12-03T12:02:00Z",
                "html_url": "https://github.com/pragatilikestocode/CarbonIQ-intelligent-energy-and-carbon-analytics./actions/runs/1001",
            },
            {
                "id": 1002,
                "name": "Frontend CI",
                "head_branch": "master",
                "event": "push",
                "status": "completed",
                "conclusion": "failure",
                "created_at": "2026-12-03T12:00:00Z",
                "updated_at": "2026-12-03T12:01:30Z",
                "html_url": "https://github.com/pragatilikestocode/CarbonIQ-intelligent-energy-and-carbon-analytics./actions/runs/1002",
            },
        ]
    }

    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.get.side_effect = [wf_resp, runs_resp]

    try:
        with patch("backend.routes.system.httpx.Client", return_value=mock_client):
            r = client.get("/api/system/ci-cd")
        assert r.status_code == 200
        body = r.json()
        assert body["configured"] is True
        assert body["overall_status"] == "failed"
        assert body["backend_workflow"]["conclusion"] == "success"
        assert body["frontend_workflow"]["conclusion"] == "failure"
        assert body["latest_run"]["id"] == 1001
        assert body["latest_run"]["branch"] == "master"
        assert "ghp_secret_should_never_leak" not in r.text

        # Test rate limit handling
        rate_resp = MagicMock(status_code=403)
        mock_client.get.side_effect = [rate_resp]
        with patch("backend.routes.system.httpx.Client", return_value=mock_client):
            r_rl = client.get("/api/system/ci-cd")
        assert r_rl.status_code == 200
        assert r_rl.json()["status"] == "Rate limited"

        # Test network error handling
        mock_client.get.side_effect = httpx.ConnectError("offline")
        with patch("backend.routes.system.httpx.Client", return_value=mock_client):
            r_net = client.get("/api/system/ci-cd")
        assert r_net.status_code == 200
        assert r_net.json()["status"] == "Unreachable"
    finally:
        monkeypatch.delenv("CARBONIQ_GITHUB_REPO", raising=False)
        monkeypatch.delenv("CARBONIQ_GITHUB_TOKEN", raising=False)
        get_settings.cache_clear()


def test_dataset_catalog(client):
    r = client.get("/api/system/datasets")
    assert r.status_code == 200
    names = [d["name"] for d in r.json()["datasets"]]
    assert "carboniq_full_integrated_workload.csv" in names
    assert "carbon_model_registry.csv" in names


def test_energy_workloads_pagination_and_filters(client):
    r = client.get("/api/energy/workloads", params={"limit": 10, "skip": 0})
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 74849
    assert len(body["items"]) == 10

    r = client.get("/api/energy/workloads", params={"limit": 5, "job_type": "LLMAPREDUCE:MAP"})
    assert r.status_code == 200
    assert all(item["job_type"] == "LLMAPREDUCE:MAP" for item in r.json()["items"])

    r = client.get("/api/energy/workloads", params={"sort_by": "password"})
    assert r.status_code == 422


def test_energy_model_evaluation(client):
    r = client.get("/api/energy/model-evaluation", params={"sample": 500})
    assert r.status_code == 200
    body = r.json()
    m = body["metrics"]
    assert m["observations"] == 14633
    assert "Improved" in body["current_model"]
    # Round-3 selected RF rich v3 metrics: MAE ≈ 66,971 J, RMSE ≈ 125,106 J, R² ≈ 0.4497
    assert abs(m["mae_j"] - 66971) < 250
    assert abs(m["rmse_j"] - 125106) < 500
    assert m["mse_j"] > 0
    assert 0.44 < m["r2"] < 0.50
    assert len(body["scatter"]) == 500
    assert len(body["experiment_comparison"]) >= 8


def test_anomaly_summary_and_filters(client):
    r = client.get("/api/anomalies/summary")
    assert r.status_code == 200
    body = r.json()
    assert body["total_anomalies"] == 21929
    assert body["total_anomaly_device_instances"] == 28887
    assert len(body["rules"]) == 5
    assert "cannot be computed" in body["ground_truth_note"]

    r = client.get("/api/anomalies/workloads", params={"limit": 5, "anomaly_severity": "CRITICAL"})
    assert r.status_code == 200
    assert all(i["anomaly_severity"] == "CRITICAL" for i in r.json()["items"])


def test_carbon_endpoints(client):
    r = client.get("/api/carbon/national-trend")
    assert r.status_code == 200
    rows = r.json()["rows"]
    assert len(rows) >= 70
    assert r.json()["unit"] == "gCO2/kWh"

    r = client.get("/api/carbon/emissions-summary")
    assert r.status_code == 200
    body = r.json()
    expected_kg = body["total_energy_kwh"] * body["carbon_intensity_g_kwh"] / 1000
    assert abs(body["total_emissions_kg"] - expected_kg) < 1.0

    r = client.get("/api/carbon/optimization")
    assert r.status_code == 200
    opt = r.json()
    assert opt["pct_saved"] == 10.0
    assert "Not a measured saving" in opt["label"]

    r = client.get("/api/carbon/model-comparison")
    assert r.status_code == 200
    assert len(r.json()["experiments"]) >= 6

    r = client.get("/api/carbon/forecast")
    assert r.status_code == 200
    fc = r.json()
    assert len(fc["forecast"]) == 12


def test_twin_racks_real_data(client):
    r = client.get("/api/twin/racks")
    assert r.status_code == 200
    body = r.json()
    assert body["temperature_available"] is False
    assert len(body["racks"]) == 8
    for rack in body["racks"]:
        assert rack["node_count"] > 0
        assert rack["avg_power_watts"] is not None


def test_sas_tables_honest(client):
    r = client.get("/api/sas/tables")
    assert r.status_code == 200
    tables = r.json()
    assert tables[0]["columnCount"] == 22
    assert "CSV" in tables[0]["engine"]


def test_reports_library(client):
    r = client.get("/api/reports")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] >= 1
    report = body["reports"][0]
    assert report["url"].startswith("/api/reports/file/")

    r = client.get("/api/reports/file/..%2F..%2F.env")
    assert r.status_code in (400, 404)


def test_workload_detail(client):
    wl = client.get("/api/energy/workloads", params={"limit": 1}).json()["items"][0]
    r = client.get(f"/api/energy/workloads/{wl['id_job']}")
    assert r.status_code == 200
    assert len(r.json()["devices"]) >= 1

    r = client.get("/api/energy/workloads/99999999999")
    assert r.status_code == 404


def test_overview_model_performance(client):
    """Comprehensive /api/overview/model-performance endpoint across splits, graphs & feature importance."""
    r = client.get("/api/overview/model-performance")
    assert r.status_code == 200
    body = r.json()

    # -- Energy section --
    e = body["energy"]
    assert len(e["scatter"]) == 500
    assert len(e["residual_histogram"]) == 25
    assert len(e["error_by_band"]) >= 3
    assert len(e["comparison"]) >= 8
    assert set(e["splits"].keys()) == {"TRAIN", "VALIDATION", "TEST"}
    assert len(e["splits"]["TEST"]["ordered_trend"]) == 120
    assert len(e["feature_importance"]) >= 15
    cm = e["current_model"]
    assert abs(cm["test_mae_j"] - 66971) < 300
    assert cm["test_r2"] > 0.44

    # -- Carbon section --
    c = body["carbon"]
    assert len(c["forecast"]) == 71
    assert len(c["comparison"]) >= 10
    assert set(c["splits"].keys()) == {"TRAIN", "VALIDATION", "TEST"}
    assert len(c["feature_importance"]) == 6
    cc = c["current_model"]
    assert cc["test_r2"] > 0.80
    assert cc["test_mape"] < 10.0
    assert cc["interval_coverage_pct"] is not None

    # -- Anomaly section --
    a = body["anomaly"]
    assert a["total_anomalous_workloads"] == 21929
    assert len(a["by_type"]) == 4
    assert "cannot be computed" in a["ground_truth_note"]


def test_executive_summary_endpoint(client):
    """Ensure /api/summary used by ExecutiveSummaryReport.tsx returns all real sections."""
    r = client.get("/api/summary")
    assert r.status_code == 200
    body = r.json()
    assert body["workloads"]["unique_jobs"] == 74849
    assert body["workloads"]["device_instances"] == 96893
    assert len(body["energy"]["by_partition"]) == 3
    assert body["anomalies"]["total"] == 21929
    assert len(body["carbon_models"]) >= 1
    assert body["national_trend"]["total_months"] >= 70

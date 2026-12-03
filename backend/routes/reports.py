"""SAS Visual Analytics PDF report library endpoints."""
from __future__ import annotations

import logging
import re
from urllib.parse import quote

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from backend.data import VIZ_DIR

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/reports", tags=["reports"])

_DESC_RULES = [
    (["final", "integrated", "full"], "Final integrated report combining all CarbonIQ modules — energy, carbon, anomalies, and optimization."),
    (["module_1", "module1", "gpu_energy", "energy", "prediction"], "GPU Energy Intelligence Module — Random Forest energy prediction from DCGM telemetry."),
    (["module_2", "module2", "carbon", "emission"], "Carbon Intelligence Module — Scope 2 emissions analysis and optimization scenarios."),
    (["anomaly", "anomalies"], "Anomaly detection results — five-rule physical and statistical engine applied to GPU telemetry."),
    (["optimization", "optimize"], "Optimization recommendations — baseline vs hypothetical energy and emissions scenarios."),
    (["executive", "summary", "dashboard"], "Executive summary — key metrics across all CarbonIQ modules."),
    (["model", "performance", "validation"], "Model performance and validation metrics for energy prediction and carbon forecasting."),
    (["data", "cleaning", "preprocessing"], "Data preprocessing and cleaning pipeline documentation."),
]


def _derive_title(filename: str) -> str:
    stem = filename.replace(".pdf", "").replace(".PDF", "")
    stem = stem.replace("_", " ").replace("-", " ")
    stem = re.sub(r'(?<=[a-zA-Z])(\d+)', r' \1', stem)
    words = stem.split()
    acronyms = {"gpu", "dcgm", "co2", "pue", "wue", "cue", "ere", "sas", "ai", "ml", "rf", "kpi", "esg", "ghg"}
    return " ".join(w.upper() if w.lower() in acronyms else w.capitalize() for w in words)


def _derive_description(filename: str) -> str:
    lower = filename.lower()
    for keywords, desc in _DESC_RULES:
        if any(kw in lower for kw in keywords):
            return desc
    return "SAS Visual Analytics report exported by the CarbonIQ team."


@router.get("")
def get_pdf_reports():
    """List all PDF reports available in the visualizations/ directory."""
    if not VIZ_DIR.exists():
        return {"reports": [], "total": 0, "directory": "visualizations/"}

    pdf_files = [f for f in VIZ_DIR.iterdir() if f.suffix.lower() == ".pdf"]
    pdf_files.sort(key=lambda p: p.stat().st_mtime, reverse=True)

    reports = []
    for path in pdf_files:
        size = path.stat().st_size
        reports.append({
            "id": path.stem,
            "filename": path.name,
            "title": _derive_title(path.name),
            "description": _derive_description(path.name),
            "size_bytes": size,
            "size_kb": round(size / 1024, 1),
            "url": f"/api/reports/file/{quote(path.name)}",
        })

    return {"reports": reports, "total": len(reports), "directory": "visualizations/"}


@router.get("/file/{filename}")
def get_pdf_report_file(filename: str):
    """Serve a PDF report.  Path traversal is blocked by name validation."""
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail={"error": "Invalid filename"})

    path = VIZ_DIR / filename
    if not path.exists() or path.suffix.lower() != ".pdf":
        raise HTTPException(status_code=404, detail={"error": f"Report '{filename}' not found"})

    return FileResponse(path, media_type="application/pdf", filename=filename)

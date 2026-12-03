"""3D Digital Twin telemetry endpoints — real backend-derived rack data."""
from __future__ import annotations

import logging

from fastapi import APIRouter

import backend.data as _data
from backend.data import rack_telemetry_from_detail

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/twin", tags=["digital-twin"])


@router.get("/racks")
def get_rack_telemetry():
    """
    Rack-level telemetry aggregated from the real DCGM device dataset.
    Returns an empty list (not an error) when the underlying dataset is absent.
    Temperature is not present in the recorded telemetry — power and SM
    utilisation are the real thermal proxies available.
    """
    racks = rack_telemetry_from_detail()  # reads live module state
    return {
        "racks": racks,
        "temperature_available": False,
        "note": (
            "Rack aggregates computed from carboniq_full_integrated_detail.csv. "
            "The 3D geometry remains an illustrative layout; these values are real. "
            "No GPU temperature field exists in the recorded telemetry."
        ),
    }

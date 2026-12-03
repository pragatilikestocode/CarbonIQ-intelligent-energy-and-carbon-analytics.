"""SAS dataset catalog — honest description of the exported SAS artifacts.

There is no live CAS connection in this deployment; the backend serves
CSVs exported by the SAS integration program. This endpoint reports the
real row and column counts of what is actually loaded.
"""
from __future__ import annotations

from fastapi import APIRouter

import backend.data as _data

router = APIRouter(prefix="/api/sas", tags=["sas"])


@router.get("/tables")
def get_sas_tables():
    df_workloads = _data.df_workloads
    df_details = _data.df_details
    wl_cols = len(df_workloads.columns) if df_workloads is not None else 0
    det_cols = len(df_details.columns) if df_details is not None else 0
    return [
        {
            "tableName": "CARBONIQ_FULL_INTEGRATED_WORKLOAD",
            "rowCount": len(df_workloads) if df_workloads is not None else 0,
            "columnCount": wl_cols,
            "engine": "CSV (exported from SAS)",
            "status": "LOADED" if wl_cols > 0 else "NOT LOADED",
        },
        {
            "tableName": "CARBONIQ_FULL_INTEGRATED_DETAIL",
            "rowCount": len(df_details) if df_details is not None else 0,
            "columnCount": det_cols,
            "engine": "CSV (exported from SAS)",
            "status": "LOADED" if det_cols > 0 else "NOT LOADED",
        },
    ]

"""
Legacy entry point. Kept for compatibility with older run commands such as:

    uvicorn backend.main:app --port 8000

The new modular entry point is backend/app.py (uvicorn backend.app:app).
This shim re-exports the app so old commands keep working.
"""
from backend.app import app, create_app  # noqa: F401

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app:app", host="0.0.0.0", port=8000)

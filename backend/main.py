"""FastAPI application entry-point for AudioLingua."""

import os

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="AudioLingua", version="1.0.0")

# --- CORS --------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- API routes --------------------------------------------------------------
from backend.api.routes import router  # noqa: E402

app.include_router(router)

# --- Static frontend (if present) -------------------------------------------
frontend_dir = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend"
)
if os.path.exists(frontend_dir):
    app.mount(
        "/", StaticFiles(directory=frontend_dir, html=True), name="frontend"
    )


@app.on_event("shutdown")
async def cleanup():
    """Run garbage-collection sweep on application shutdown."""
    from backend.utils.cleanup import sweep  # noqa: E811

    sweep()

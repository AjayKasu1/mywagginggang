from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.api import (
    auth,
    calendar,
    customers,
    dashboard,
    dogs,
    payments,
    recurring,
    settings_api,
    walkers,
    walks,
)
from app.core.config import settings
from app.db.session import SessionLocal
from app.jobs.scheduler import start_scheduler, stop_scheduler
from app.schemas.common import HealthOut


@asynccontextmanager
async def lifespan(_: FastAPI):
    start_scheduler()
    try:
        yield
    finally:
        stop_scheduler()


app = FastAPI(title="MyWaggingGang API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(walkers.router)
app.include_router(customers.router)
app.include_router(dogs.router)
app.include_router(walks.router)
app.include_router(payments.router)
app.include_router(recurring.router)
app.include_router(dashboard.router)
app.include_router(calendar.router)
app.include_router(settings_api.router)


@app.get("/api/health", response_model=HealthOut)
def health() -> HealthOut:
    db_status = "ok"
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
    except Exception as exc:  # pragma: no cover
        db_status = f"error: {exc}"[:120]
    return HealthOut(status="ok", db=db_status, time=datetime.utcnow())


# --- Serve the bundled React frontend in production -------------------------
# Built by the Dockerfile's stage 1 (Vite) into /app/static. In local dev the
# frontend runs separately on :5173 and this directory may not exist.
_STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
if _STATIC_DIR.is_dir():
    # serve hashed assets directly
    app.mount("/assets", StaticFiles(directory=_STATIC_DIR / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str) -> FileResponse:
        # Pass through any real file in /static (favicon, logo.svg, robots, etc.)
        candidate = _STATIC_DIR / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        # Otherwise return index.html so React Router handles the route.
        return FileResponse(_STATIC_DIR / "index.html")

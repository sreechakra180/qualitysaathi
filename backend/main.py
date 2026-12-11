"""
QualitySaathi AI — FastAPI Unified Backend & Edge Station Server
Tech4Bharat 2026: Problem 4.2 · Applied AI Systems · Industrial Manufacturing
Offline-First AI Quality Inspection & Digital Quality Passport for Small Manufacturers
"""
import os
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from core.config import settings
from core.database import engine, Base
from core.seed import seed_database

# Import API Routers
from api.products import router as products_router
from api.batches import router as batches_router
from api.inspection import router as inspection_router
from api.passport import router as passport_router
from api.agents import router as agents_router
from api.analytics import router as analytics_router
from api.sync import router as sync_router
from api.video_inspection import router as video_router

# Ensure runtime directories exist
Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
Path(settings.PASSPORT_DIR).mkdir(parents=True, exist_ok=True)
(Path(settings.UPLOAD_DIR) / "videos").mkdir(parents=True, exist_ok=True)

# Create DB tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="QualitySaathi AI API & Edge Platform",
    description="Offline-First AI Quality Inspection & Digital Quality Passport Platform (Tech4Bharat 2026)",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static asset directories
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")
app.mount("/passports", StaticFiles(directory=settings.PASSPORT_DIR), name="passports")

# Register Routers under /api
app.include_router(products_router, prefix="/api")
app.include_router(batches_router, prefix="/api")
app.include_router(inspection_router, prefix="/api")
app.include_router(passport_router, prefix="/api")
app.include_router(agents_router, prefix="/api")
app.include_router(analytics_router, prefix="/api")
app.include_router(sync_router, prefix="/api")
app.include_router(video_router, prefix="/api")

# Mount built React frontend if dist exists
FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/")
    async def serve_root():
        return FileResponse(FRONTEND_DIST / "index.html")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        if full_path.startswith("api") or full_path.startswith("uploads") or full_path.startswith("passports"):
            raise HTTPException(status_code=404, detail="Endpoint not found")
        file_path = FRONTEND_DIST / full_path
        if file_path.exists() and file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(FRONTEND_DIST / "index.html")
else:
    @app.get("/")
    def root():
        return {
            "platform": "QualitySaathi AI",
            "competition": "Tech4Bharat - GAVS Hackathon 2026",
            "track": "Problem 4.2 · Applied AI Systems · Industrial Manufacturing",
            "status": "RUNNING_OFFLINE_READY",
            "docs": "/docs"
        }


@app.on_event("startup")
def startup_event():
    try:
        seed_database()
        print("[QualitySaathi] Edge inspection node initialized successfully.")
    except Exception as e:
        print(f"[QualitySaathi] Startup seed error: {e}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8050, reload=True)

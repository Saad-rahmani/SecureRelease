
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.projects import router as projects_router
from app.api.scans import router as scans_router
from app.api.findings import router as findings_router
from app.api.uploads import router as uploads_router
from app.api.reports import router as reports_router
from app.api.application_settings import router as settings_router


app = FastAPI(
    title="SecureRelease",
    description="AI-Assisted Application Security and Release Assurance Platform",
    version="0.1.0"
)


# Allow the local React development server to communicate with FastAPI.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "SecureRelease",
        "version": "0.1.0"
    }


# Register API routers
app.include_router(projects_router)
app.include_router(scans_router)
app.include_router(findings_router)
app.include_router(uploads_router)
app.include_router(reports_router)
app.include_router(settings_router)

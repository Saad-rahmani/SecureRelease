
from fastapi import FastAPI

from app.api.projects import router as projects_router
from app.api.scans import router as scans_router
from app.api.findings import router as findings_router
from app.api.uploads import router as uploads_router


app = FastAPI(
    title="SecureRelease",
    description="AI-Assisted Application Security and Release Assurance Platform",
    version="0.1.0"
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

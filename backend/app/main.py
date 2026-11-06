from fastapi import FastAPI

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
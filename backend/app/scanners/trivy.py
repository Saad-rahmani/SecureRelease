
import json
import subprocess
from pathlib import Path

TRIVY_IMAGE = "aquasec/trivy:0.76.2"
TRIVY_CACHE_VOLUME = "securerelease_trivy_cache"
SCAN_TIMEOUT = 300


class TrivyScanError(Exception):
    """Raised when a Trivy scan cannot be completed."""


def run_trivy(source_dir: str | Path) -> dict:
    source_path = Path(source_dir).resolve()

    if not source_path.exists() or not source_path.is_dir():
        raise ValueError(
            "Source directory does not exist or is not a directory"
        )

    command = [
        "docker", "run", "--rm",
        "--network", "none",
        "--read-only",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=256m",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--pids-limit", "256",
        "--memory", "2g",
        "--cpus", "2",
        "-v", f"{source_path}:/src:ro",
        "-v", f"{TRIVY_CACHE_VOLUME}:/trivy-cache:ro",
        TRIVY_IMAGE,
        "--cache-dir", "/trivy-cache",
        "fs",
        "--skip-db-update",
        "--skip-java-db-update",
        "--skip-version-check",
        "--scanners", "vuln",
        "--format", "json",
        "--quiet",
        "/src",
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=SCAN_TIMEOUT,
            check=False,
            shell=False,
        )

    except subprocess.TimeoutExpired as exc:
        raise TrivyScanError("Trivy scan timed out") from exc

    except FileNotFoundError as exc:
        raise TrivyScanError("Docker CLI was not found") from exc

    if result.returncode != 0:
        raise TrivyScanError(
            f"Trivy execution failed: {result.stderr.strip()}"
        )

    try:
        return json.loads(result.stdout)

    except json.JSONDecodeError as exc:
        raise TrivyScanError(
            f"Trivy returned invalid JSON: {result.stderr.strip()}"
        ) from exc

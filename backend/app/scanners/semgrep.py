
import json
import subprocess
from pathlib import Path


SEMGREP_IMAGE = "semgrep/semgrep:1.184.0"
SCAN_TIMEOUT = 300

RULES_DIR = Path(__file__).resolve().parent / "rules"
RULES_FILE = RULES_DIR / "python-security.yml"


class SemgrepScanError(Exception):
    """Raised when a Semgrep scan cannot be completed."""


def run_semgrep(source_dir: str | Path) -> dict:
    source_path = Path(source_dir).resolve()

    if not source_path.exists() or not source_path.is_dir():
        raise ValueError(
            "Source directory does not exist or is not a directory"
        )

    if not RULES_FILE.is_file():
        raise SemgrepScanError(
            f"Semgrep rules file not found: {RULES_FILE}"
        )

    command = [
        "docker",
        "run",
        "--rm",
        "--network", "none",
        "--read-only",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=256m",
        "--tmpfs", "/root:rw,nosuid,size=32m",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--pids-limit", "256",
        "--memory", "2g",
        "--cpus", "2",
        "-v", f"{source_path}:/src:ro",
        "-v", f"{RULES_DIR}:/rules:ro",
        SEMGREP_IMAGE,
        "semgrep",
        "scan",
        "--config", "/rules/python-security.yml",
        "--json",
        "--quiet",
        "--metrics", "off",
        "--disable-version-check",
        "--no-git-ignore",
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
        raise SemgrepScanError(
            "Semgrep scan timed out"
        ) from exc

    except FileNotFoundError as exc:
        raise SemgrepScanError(
            "Docker CLI was not found"
        ) from exc

    if result.returncode not in (0, 1):
        raise SemgrepScanError(
            f"Semgrep execution failed: {result.stderr.strip()}"
        )

    try:
        return json.loads(result.stdout)

    except json.JSONDecodeError as exc:
        raise SemgrepScanError(
            f"Semgrep returned invalid JSON: {result.stderr.strip()}"
        ) from exc

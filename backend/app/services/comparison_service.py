from dataclasses import dataclass
from typing import Any

from app.models.finding import Finding


@dataclass
class ComparisonResult:
    """Classification of findings between two scans."""

    new: list[Finding]
    fixed: list[Finding]
    persistent: list[Finding]


def _normalise_path(path: str | None) -> str:
    """Normalise path separators without changing filename case."""

    if not path:
        return ""

    normalised = path.replace("\\", "/")

    while normalised.startswith("./"):
        normalised = normalised[2:]

    return normalised.lstrip("/")


def _semgrep_identity(finding: Finding) -> tuple[Any, ...]:
    """Identify a Semgrep finding by rule and exact code location."""

    return (
        "semgrep",
        finding.rule_id,
        _normalise_path(finding.file_path),
        finding.start_line,
        finding.start_column,
        finding.end_line,
        finding.end_column,
    )


def _trivy_identity(finding: Finding) -> tuple[Any, ...]:
    """Identify a Trivy vulnerability independently of installed version."""

    return (
        "trivy",
        (finding.rule_id or "").upper(),
        (finding.package_name or "").lower(),
        (finding.package_type or "").lower(),
        _normalise_path(finding.file_path),
    )


def _finding_identity(finding: Finding) -> tuple[Any, ...]:
    """Return a scanner-specific identity for a finding."""

    scanner = (finding.scanner or "").lower()

    if scanner == "semgrep":
        return _semgrep_identity(finding)

    if scanner == "trivy":
        return _trivy_identity(finding)

    return (
        scanner,
        finding.rule_id,
        _normalise_path(finding.file_path),
        finding.start_line,
        finding.start_column,
        finding.end_line,
        finding.end_column,
    )


def compare_findings(
    older_findings: list[Finding],
    newer_findings: list[Finding],
) -> ComparisonResult:
    """
    Compare findings from an older and a newer scan.

    New:
        Findings present only in the newer scan.

    Fixed:
        Findings present only in the older scan.

    Persistent:
        Findings matched between both scans.

    Duplicate identities are preserved and matched one-to-one.
    Result ordering follows the input finding order.
    """

    older_by_identity: dict[tuple[Any, ...], list[Finding]] = {}

    for finding in older_findings:
        identity = _finding_identity(finding)
        older_by_identity.setdefault(identity, []).append(finding)

    new_findings: list[Finding] = []
    persistent_findings: list[Finding] = []

    for finding in newer_findings:
        identity = _finding_identity(finding)
        older_matches = older_by_identity.get(identity)

        if older_matches:
            older_matches.pop(0)
            persistent_findings.append(finding)
        else:
            new_findings.append(finding)

    fixed_findings: list[Finding] = []

    for finding in older_findings:
        identity = _finding_identity(finding)
        remaining_matches = older_by_identity.get(identity)

        if remaining_matches:
            remaining_matches.pop(0)
            fixed_findings.append(finding)

    return ComparisonResult(
        new=new_findings,
        fixed=fixed_findings,
        persistent=persistent_findings,
    )
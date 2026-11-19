
from pathlib import PurePosixPath


# SecureRelease severity policy for Semgrep findings.
SEMGREP_SEVERITY_MAP = {
    "ERROR": "HIGH",
    "WARNING": "MEDIUM",
    "INFO": "LOW",
}


def normalize_semgrep_results(
    scan_result: dict,
) -> list[dict]:
    """
    Convert raw Semgrep results into SecureRelease finding records.
    """

    normalized_findings = []

    for result in scan_result.get("results", []):
        extra = result.get("extra", {})
        metadata = extra.get("metadata", {})

        rule_id = result.get("check_id", "unknown")

        # Convert the container path into a safe relative path.
        raw_path = result.get("path", "")
        parsed_path = PurePosixPath(raw_path)

        if parsed_path.is_absolute():
            try:
                relative_path = parsed_path.relative_to("/src")
            except ValueError:
                raise ValueError(
                    f"Finding path is outside the scan directory: {raw_path}"
                )
        else:
            relative_path = parsed_path

        if (
            not relative_path.parts
            or ".." in relative_path.parts
            or relative_path.is_absolute()
        ):
            raise ValueError(
                f"Invalid finding path: {raw_path}"
            )

        # Preserve the original scanner severity.
        scanner_severity = extra.get("severity")

        # Convert Semgrep severity into SecureRelease severity.
        normalized_severity = SEMGREP_SEVERITY_MAP.get(
            scanner_severity.upper()
            if isinstance(scanner_severity, str)
            else ""
        )

        # Generate a readable title from the rule identifier.
        title = (
            rule_id.rsplit(".", 1)[-1]
            .replace("-", " ")
            .title()
        )

        start = result.get("start", {})
        end = result.get("end", {})

        finding = {
            "scanner": "semgrep",
            "rule_id": rule_id,
            "title": title,
            "description": extra.get("message"),
            "severity": normalized_severity,
            "scanner_severity": scanner_severity,
            "file_path": relative_path.as_posix(),
            "start_line": start.get("line"),
            "start_column": start.get("col"),
            "end_line": end.get("line"),
            "end_column": end.get("col"),
            "cwe": metadata.get("cwe"),
            "owasp": metadata.get("owasp"),
            "raw_finding": result,
        }

        normalized_findings.append(finding)

    return normalized_findings

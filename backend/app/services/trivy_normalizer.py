
from pathlib import PurePosixPath


SEVERITY_MAP = {
    "CRITICAL": "CRITICAL",
    "HIGH": "HIGH",
    "MEDIUM": "MEDIUM",
    "LOW": "LOW",
}


def normalize_trivy_results(scan_result: dict) -> list[dict]:
    """
    Convert Trivy filesystem vulnerability results into
    SecureRelease's standard Finding format.
    """

    normalized_findings = []

    results = scan_result.get("Results", [])

    for result in results:
        target = result.get("Target")
        package_type = result.get("Type")

        if not isinstance(target, str) or not target.strip():
            raise ValueError("Trivy result is missing a valid Target")

        if "\\" in target or "\x00" in target:
            raise ValueError(f"Invalid Trivy target path: {target}")

        parsed_path = PurePosixPath(target)

        if (
            parsed_path.is_absolute()
            or not parsed_path.parts
            or ".." in parsed_path.parts
            or ":" in parsed_path.parts[0]
        ):
            raise ValueError(f"Invalid Trivy target path: {target}")

        relative_path = parsed_path.as_posix()

        vulnerabilities = result.get("Vulnerabilities") or []

        for vulnerability in vulnerabilities:
            vulnerability_id = vulnerability.get("VulnerabilityID")
            package_name = vulnerability.get("PkgName")

            if not vulnerability_id:
                raise ValueError(
                    "Trivy vulnerability is missing VulnerabilityID"
                )

            if not package_name:
                raise ValueError(
                    f"Trivy vulnerability {vulnerability_id} "
                    "is missing PkgName"
                )

            # Preserve the scanner's severity, using UNKNOWN
            # when the scanner does not provide one.
            raw_severity = vulnerability.get("Severity")
            scanner_severity = (
                raw_severity.upper()
                if isinstance(raw_severity, str) and raw_severity.strip()
                else "UNKNOWN"
            )

            # Unknown or unsupported values remain unclassified.
            normalized_severity = SEVERITY_MAP.get(scanner_severity)

            title = (
                vulnerability.get("Title")
                or vulnerability_id
            )

            finding = {
                "scanner": "trivy",
                "rule_id": vulnerability_id,
                "title": title,
                "description": vulnerability.get("Description"),
                "severity": normalized_severity,
                "scanner_severity": scanner_severity,
                "file_path": relative_path,
                "start_line": None,
                "start_column": None,
                "end_line": None,
                "end_column": None,
                "cwe": vulnerability.get("CweIDs"),
                "owasp": None,
                "package_name": package_name,
                "package_type": package_type,
                "installed_version": vulnerability.get(
                    "InstalledVersion"
                ),
                "fixed_version": vulnerability.get("FixedVersion"),
                "cvss": vulnerability.get("CVSS"),
                "references": vulnerability.get("References"),
                "raw_finding": vulnerability,
            }

            normalized_findings.append(finding)

    return normalized_findings

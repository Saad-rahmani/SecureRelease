
import html
from collections import Counter
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.models.finding import Finding
from app.models.project import Project
from app.models.scan import Scan
from app.models.source_version import SourceVersion


def _safe(value: Any, fallback: str = "Not available") -> str:
    """Convert a value to safely escaped HTML text."""
    if value is None or value == "":
        value = fallback

    return html.escape(str(value))


def _format_datetime(value: datetime | None) -> str:
    if value is None:
        return "Not recorded"

    return _safe(value.strftime("%d %B %Y, %H:%M:%S UTC"))


def _severity_class(severity: str | None) -> str:
    normalized = (severity or "unknown").lower()

    if normalized == "critical":
        return "critical"
    if normalized == "high":
        return "high"
    if normalized == "medium":
        return "medium"
    if normalized == "low":
        return "low"

    return "unknown"


def _build_severity_summary(findings: list[Finding]) -> dict[str, int]:
    counts = Counter(
        (finding.severity or "Unknown").lower()
        for finding in findings
    )

    return {
        "critical": counts.get("critical", 0),
        "high": counts.get("high", 0),
        "medium": counts.get("medium", 0),
        "low": counts.get("low", 0),
        "unknown": sum(
            count
            for severity, count in counts.items()
            if severity not in {"critical", "high", "medium", "low"}
        ),
    }


def _build_overall_assessment(
    severity_summary: dict[str, int],
) -> tuple[str, str]:
    if severity_summary["critical"] > 0:
        return (
            "Critical Risk",
            "Critical-severity findings were detected. "
            "Review and address these findings before release."
        )

    if severity_summary["high"] > 0:
        return (
            "High Risk",
            "High-severity findings were detected. "
            "Prioritise remediation before release."
        )

    if severity_summary["medium"] > 0:
        return (
            "Moderate Risk",
            "Medium-severity findings were detected. "
            "Review their impact and plan remediation."
        )

    if severity_summary["low"] > 0:
        return (
            "Low Risk",
            "Only low-severity findings were detected. "
            "Review them and apply appropriate fixes."
        )

    if severity_summary["unknown"] > 0:
        return (
            "Review Required",
            "Findings were detected, but some have no recognised "
            "severity classification. Review them manually."
        )

    return (
        "No Findings Detected",
        "The completed scan did not return any findings. "
        "This does not guarantee that the software is vulnerability-free."
    )


def _render_finding(finding: Finding) -> str:
    severity = finding.severity or "Unknown"
    severity_class = _severity_class(severity)

    location = finding.file_path or "Not available"

    if finding.start_line is not None:
        location += f":{finding.start_line}"

        if finding.start_column is not None:
            location += f":{finding.start_column}"

    cwe_values = finding.cwe or []
    owasp_values = finding.owasp or []
    reference_values = finding.references or []

    cwe_html = ", ".join(_safe(item) for item in cwe_values) or "Not available"
    owasp_html = ", ".join(
        _safe(item) for item in owasp_values
    ) or "Not available"

    references_html = ""

    for reference in reference_values:
        if isinstance(reference, dict):
            url = reference.get("url") or reference.get("link")
            if url:
                safe_url = _safe(url)
                references_html += (
                    f'<li><a href="{safe_url}" '
                    f'target="_blank" rel="noopener noreferrer">'
                    f'{safe_url}</a></li>'
                )
            else:
                references_html += (
                    f"<li>{_safe(reference)}</li>"
                )
        else:
            references_html += f"<li>{_safe(reference)}</li>"

    if not references_html:
        references_html = "<li>Not available</li>"

    remediation = (
        f"Upgrade the affected package to version "
        f"{_safe(finding.fixed_version)}."
        if finding.fixed_version
        else
        "No fixed version was recorded by the scanner. "
        "Review the finding evidence and references to determine "
        "an appropriate remediation."
    )

    return f"""
    <article class="finding">
        <div class="finding-heading">
            <h3>{_safe(finding.title)}</h3>
            <span class="badge {severity_class}">
                {_safe(severity)}
            </span>
        </div>

        <p class="muted">
            Scanner: {_safe(finding.scanner)}
            &nbsp; | &nbsp;
            Rule: {_safe(finding.rule_id)}
        </p>

        <p>{_safe(finding.description)}</p>

        <div class="finding-details">
            <p><strong>Location:</strong> {_safe(location)}</p>
            <p><strong>Package:</strong> {_safe(finding.package_name)}</p>
            <p><strong>Package type:</strong> {_safe(finding.package_type)}</p>
            <p><strong>Installed version:</strong> {_safe(finding.installed_version)}</p>
            <p><strong>Fixed version:</strong> {_safe(finding.fixed_version)}</p>
            <p><strong>CWE:</strong> {cwe_html}</p>
            <p><strong>OWASP:</strong> {owasp_html}</p>
            <p><strong>CVSS:</strong> {_safe(finding.cvss)}</p>
            <p><strong>Remediation guidance:</strong> {remediation}</p>
        </div>

        <div>
            <strong>References:</strong>
            <ul>{references_html}</ul>
        </div>
    </article>
    """


def generate_scan_report_html(
    db: Session,
    scan_id: int,
) -> str:
    """Generate a self-contained HTML report for a completed scan."""

    scan = db.query(Scan).filter(
        Scan.id == scan_id
    ).first()

    if scan is None:
        raise ValueError("Scan not found.")

    if scan.status != "completed":
        raise ValueError(
            "A report can only be generated for a completed scan."
        )

    project = db.query(Project).filter(
        Project.id == scan.project_id
    ).first()

    if project is None:
        raise ValueError("Project not found.")

    source_version = None

    if scan.source_version_id is not None:
        source_version = db.query(SourceVersion).filter(
            SourceVersion.id == scan.source_version_id,
            SourceVersion.project_id == scan.project_id,
        ).first()

    findings = db.query(Finding).filter(
        Finding.scan_id == scan.id
    ).order_by(
        Finding.severity.asc(),
        Finding.id.asc(),
    ).all()

    severity_summary = _build_severity_summary(findings)
    scanner_summary = Counter(
        (finding.scanner or "Unknown").lower()
        for finding in findings
    )

    assessment_title, assessment_description = (
        _build_overall_assessment(severity_summary)
    )

    findings_html = "".join(
        _render_finding(finding)
        for finding in findings
    )

    if not findings_html:
        findings_html = (
            '<p class="empty">No findings were returned by the scanners.</p>'
        )

    severity_cards = "".join(
        f"""
        <div class="metric">
            <span>{_safe(severity.title())}</span>
            <strong>{count}</strong>
        </div>
        """
        for severity, count in severity_summary.items()
    )

    scanner_rows = "".join(
        f"""
        <tr>
            <td>{_safe(scanner.title())}</td>
            <td>{count}</td>
        </tr>
        """
        for scanner, count in sorted(scanner_summary.items())
    )

    if not scanner_rows:
        scanner_rows = (
            '<tr><td colspan="2">No scanner findings recorded</td></tr>'
        )

    project_description = (
        project.description or "No project description provided."
    )

    repository_url = (
        project.repository_url or "Not recorded"
    )

    source_version_text = (
        str(source_version.version)
        if source_version is not None
        else "Not recorded"
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SecureRelease Security Report - {_safe(project.name)}</title>

<style>
    * {{ box-sizing: border-box; }}

    body {{
        margin: 0;
        padding: 32px;
        background: #f1f5f9;
        color: #1e293b;
        font-family: Arial, sans-serif;
        line-height: 1.6;
    }}

    .container {{
        max-width: 1100px;
        margin: auto;
        background: white;
        padding: 40px;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
    }}

    h1, h2, h3 {{ color: #0f172a; }}

    h1 {{ margin-bottom: 4px; }}

    h2 {{
        margin-top: 36px;
        padding-bottom: 8px;
        border-bottom: 1px solid #e2e8f0;
    }}

    .brand {{
        color: #2563eb;
        font-weight: bold;
        letter-spacing: 1px;
    }}

    .muted {{ color: #64748b; }}

    .metadata {{
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 16px;
        margin-top: 24px;
    }}

    .metadata div, .metric {{
        padding: 16px;
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        overflow-wrap: anywhere;
    }}

    .metrics {{
        display: grid;
        grid-template-columns: repeat(5, minmax(0, 1fr));
        gap: 12px;
        margin-top: 16px;
    }}

    .metric span {{
        display: block;
        color: #64748b;
        font-size: 13px;
    }}

    .metric strong {{
        font-size: 28px;
    }}

    .assessment {{
        padding: 20px;
        margin-top: 20px;
        background: #eff6ff;
        border-left: 4px solid #2563eb;
        border-radius: 6px;
    }}

    .finding {{
        padding: 20px;
        margin: 18px 0;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        page-break-inside: avoid;
        overflow-wrap: anywhere;
    }}

    .finding-heading {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 12px;
    }}

    .finding-heading h3 {{ margin: 0; }}

    .badge {{
        display: inline-block;
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: bold;
    }}

    .critical {{ background: #fee2e2; color: #991b1b; }}
    .high {{ background: #ffedd5; color: #9a3412; }}
    .medium {{ background: #fef3c7; color: #92400e; }}
    .low {{ background: #dbeafe; color: #1e40af; }}
    .unknown {{ background: #e2e8f0; color: #334155; }}

    .finding-details {{
        padding: 12px;
        background: #f8fafc;
        border-radius: 6px;
    }}

    .finding-details p {{ margin: 6px 0; }}

    table {{
        width: 100%;
        border-collapse: collapse;
    }}

    th, td {{
        padding: 12px;
        border-bottom: 1px solid #e2e8f0;
        text-align: left;
    }}

    th {{ background: #f8fafc; }}

    a {{ color: #2563eb; overflow-wrap: anywhere; }}

    .empty {{
        padding: 20px;
        background: #f8fafc;
        border-radius: 8px;
    }}

    footer {{
        margin-top: 40px;
        padding-top: 16px;
        border-top: 1px solid #e2e8f0;
        color: #64748b;
        font-size: 12px;
    }}

    @media (max-width: 700px) {{
        body {{ padding: 10px; }}
        .container {{ padding: 20px; }}
        .metadata {{ grid-template-columns: 1fr; }}
        .metrics {{ grid-template-columns: repeat(2, 1fr); }}
        .finding-heading {{ align-items: flex-start; flex-direction: column; }}
    }}

    @media print {{
        body {{ padding: 0; background: white; }}
        .container {{ border: none; padding: 0; }}
        a {{ color: inherit; text-decoration: none; }}
    }}
</style>
</head>

<body>
<div class="container">

    <header>
        <div class="brand">SECURERELEASE</div>
        <h1>Security Assessment Report</h1>
        <p class="muted">Software vulnerability scan report</p>
    </header>

    <h2>Project Information</h2>

    <div class="metadata">
        <div>
            <strong>Project</strong><br>
            {_safe(project.name)}
        </div>
        <div>
            <strong>Project ID</strong><br>
            {project.id}
        </div>
        <div>
            <strong>Description</strong><br>
            {_safe(project_description)}
        </div>
        <div>
            <strong>Repository</strong><br>
            {_safe(repository_url)}
        </div>
        <div>
            <strong>Scan ID</strong><br>
            {scan.id}
        </div>
        <div>
            <strong>Source Version</strong><br>
            {_safe(source_version_text)}
        </div>
        <div>
            <strong>Scan Started</strong><br>
            {_format_datetime(scan.started_at)}
        </div>
        <div>
            <strong>Scan Completed</strong><br>
            {_format_datetime(scan.completed_at)}
        </div>
        <div>
            <strong>Scan Status</strong><br>
            {_safe(scan.status)}
        </div>
        <div>
            <strong>Scanner Versions</strong><br>
            Not recorded
        </div>
    </div>

    <h2>Executive Summary</h2>

    <p>
        This report summarises the findings returned by the security
        scanners during scan #{scan.id} for project
        <strong>{_safe(project.name)}</strong>.
    </p>

    <p>
        Total findings:
        <strong>{len(findings)}</strong>
    </p>

    <div class="assessment">
        <strong>Overall Assessment: {_safe(assessment_title)}</strong>
        <p>{_safe(assessment_description)}</p>
    </div>

    <h2>Severity Breakdown</h2>

    <div class="metrics">
        {severity_cards}
    </div>

    <h2>Scanner Distribution</h2>

    <table>
        <thead>
            <tr>
                <th>Scanner</th>
                <th>Findings</th>
            </tr>
        </thead>
        <tbody>
            {scanner_rows}
        </tbody>
    </table>

    <h2>Detailed Findings</h2>

    {findings_html}

    <footer>
        Generated by SecureRelease.
        This report reflects the results recorded for this scan.
        Scanner findings require appropriate technical review.
        Absence of findings does not prove the software is vulnerability-free.
    </footer>

</div>
</body>
</html>"""

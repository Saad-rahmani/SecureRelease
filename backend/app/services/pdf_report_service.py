
from collections import Counter
from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
)

from sqlalchemy.orm import Session

from app.models.finding import Finding
from app.models.project import Project
from app.models.scan import Scan
from app.models.source_version import SourceVersion


NAVY = colors.HexColor("#0F172A")
BLUE = colors.HexColor("#2563EB")
LIGHT_BLUE = colors.HexColor("#EFF6FF")
LIGHT_GREY = colors.HexColor("#F8FAFC")
BORDER = colors.HexColor("#E2E8F0")
MUTED = colors.HexColor("#64748B")


def _safe(value, fallback="Not available"):
    if value is None or value == "":
        value = fallback

    return escape(str(value))


def _format_datetime(value: datetime | None) -> str:
    if value is None:
        return "Not recorded"

    return escape(value.strftime("%d %B %Y, %H:%M:%S"))


def _severity_summary(findings: list[Finding]) -> dict[str, int]:
    counts = Counter(
        (finding.severity or "Unknown").lower()
        for finding in findings
    )

    return {
        "Critical": counts.get("critical", 0),
        "High": counts.get("high", 0),
        "Medium": counts.get("medium", 0),
        "Low": counts.get("low", 0),
        "Unknown": sum(
            count
            for severity, count in counts.items()
            if severity not in {"critical", "high", "medium", "low"}
        ),
    }


def _overall_assessment(summary: dict[str, int]) -> tuple[str, str]:
    if summary["Critical"] > 0:
        return (
            "Critical Risk",
            "Critical-severity findings were detected. "
            "Review and address them before release.",
        )

    if summary["High"] > 0:
        return (
            "High Risk",
            "High-severity findings were detected. "
            "Prioritise remediation before release.",
        )

    if summary["Medium"] > 0:
        return (
            "Moderate Risk",
            "Medium-severity findings were detected. "
            "Review their impact and plan remediation.",
        )

    if summary["Low"] > 0:
        return (
            "Low Risk",
            "Only low-severity findings were detected. "
            "Review them and apply appropriate fixes.",
        )

    if summary["Unknown"] > 0:
        return (
            "Review Required",
            "Some findings have no recognised severity classification. "
            "Review them manually.",
        )

    return (
        "No Findings Detected",
        "The completed scan returned no findings. "
        "This does not guarantee that the software is vulnerability-free.",
    )


def _build_styles():
    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=23,
            leading=29,
            textColor=NAVY,
            alignment=TA_CENTER,
            spaceAfter=6,
        )
    )

    styles.add(
        ParagraphStyle(
            name="Brand",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=12,
            textColor=BLUE,
            alignment=TA_CENTER,
            spaceAfter=8,
        )
    )

    styles.add(
        ParagraphStyle(
            name="SectionHeading",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=18,
            textColor=NAVY,
            spaceBefore=17,
            spaceAfter=9,
            keepWithNext=True,
        )
    )

    styles.add(
        ParagraphStyle(
            name="FindingHeading",
            parent=styles["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=14,
            textColor=NAVY,
            spaceBefore=8,
            spaceAfter=5,
            keepWithNext=True,
        )
    )

    styles.add(
        ParagraphStyle(
            name="SmallText",
            parent=styles["BodyText"],
            fontSize=8,
            leading=11,
            textColor=MUTED,
        )
    )

    styles.add(
        ParagraphStyle(
            name="CellText",
            parent=styles["BodyText"],
            fontSize=8,
            leading=11,
            wordWrap="CJK",
        )
    )

    styles.add(
        ParagraphStyle(
            name="BodySmall",
            parent=styles["BodyText"],
            fontSize=9,
            leading=13,
            spaceAfter=5,
        )
    )

    return styles


def _page_header_footer(canvas, document):
    canvas.saveState()

    page_width, page_height = A4

    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(
        18 * mm,
        page_height - 14 * mm,
        page_width - 18 * mm,
        page_height - 14 * mm,
    )

    canvas.setFont("Helvetica-Bold", 8)
    canvas.setFillColor(BLUE)
    canvas.drawString(18 * mm, page_height - 11 * mm, "SECURERELEASE")

    canvas.setStrokeColor(BORDER)
    canvas.line(
        18 * mm,
        14 * mm,
        page_width - 18 * mm,
        14 * mm,
    )

    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(
        18 * mm,
        9 * mm,
        "Security Assessment Report",
    )
    canvas.drawRightString(
        page_width - 18 * mm,
        9 * mm,
        f"Page {document.page}",
    )

    canvas.restoreState()


def _metadata_table(rows, styles):
    data = []

    for label, value in rows:
        data.append([
            Paragraph(f"<b>{_safe(label)}</b>", styles["CellText"]),
            Paragraph(_safe(value), styles["CellText"]),
        ])

    table = Table(data, colWidths=[43 * mm, 125 * mm])

    table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), LIGHT_GREY),
            ("BACKGROUND", (1, 0), (1, -1), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ])
    )

    return table


def _finding_block(finding: Finding, styles):
    severity = finding.severity or "Unknown"

    location = finding.file_path or "Not available"

    if finding.start_line is not None:
        location += f":{finding.start_line}"

        if finding.start_column is not None:
            location += f":{finding.start_column}"

    remediation = (
        f"Upgrade the affected package to version "
        f"{_safe(finding.fixed_version)}."
        if finding.fixed_version
        else
        "No fixed version was recorded by the scanner. "
        "Review the finding evidence and references to determine "
        "an appropriate remediation."
    )

    cwe = ", ".join(
        _safe(item) for item in (finding.cwe or [])
    ) or "Not available"

    owasp = ", ".join(
        _safe(item) for item in (finding.owasp or [])
    ) or "Not available"

    references = []

    for reference in finding.references or []:
        if isinstance(reference, dict):
            reference = (
                reference.get("url")
                or reference.get("link")
                or str(reference)
            )

        references.append(_safe(reference))

    references_text = "<br/>".join(references) or "Not available"

    details = [
        ("Severity", severity),
        ("Scanner", finding.scanner),
        ("Rule", finding.rule_id),
        ("Location", location),
        ("Package", finding.package_name),
        ("Package type", finding.package_type),
        ("Installed version", finding.installed_version),
        ("Fixed version", finding.fixed_version),
        ("CWE", cwe),
        ("OWASP", owasp),
        ("CVSS", finding.cvss),
        ("Remediation guidance", remediation),
    ]

    detail_data = [
        [
            Paragraph(f"<b>{_safe(label)}</b>", styles["CellText"]),
            Paragraph(_safe(value), styles["CellText"]),
        ]
        for label, value in details
    ]

    detail_table = Table(
        detail_data,
        colWidths=[42 * mm, 126 * mm],
    )

    detail_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), LIGHT_GREY),
            ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ])
    )

    content = [
        Paragraph(_safe(finding.title), styles["FindingHeading"]),
    ]

    if finding.description:
        content.append(
            Paragraph(
                _safe(finding.description),
                styles["BodySmall"],
            )
        )

    content.extend([
        detail_table,
        Spacer(1, 5),
        Paragraph(
            f"<b>References:</b><br/>{references_text}",
            styles["SmallText"],
        ),
        Spacer(1, 9),
    ])

    return KeepTogether(content)


def generate_scan_report_pdf(db: Session, scan_id: int) -> bytes:
    """Generate a PDF security report for a completed scan."""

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

    severity_summary = _severity_summary(findings)

    scanner_summary = Counter(
        (finding.scanner or "Unknown").lower()
        for finding in findings
    )

    assessment_title, assessment_description = (
        _overall_assessment(severity_summary)
    )

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=21 * mm,
        leftMargin=21 * mm,
        topMargin=22 * mm,
        bottomMargin=21 * mm,
        title=f"SecureRelease Security Report - {project.name}",
        author="SecureRelease",
    )

    styles = _build_styles()
    story = []

    story.extend([
        Spacer(1, 8 * mm),
        Paragraph("SECURERELEASE", styles["Brand"]),
        Paragraph("Security Assessment Report", styles["ReportTitle"]),
        Paragraph(
            "Software vulnerability scan report",
            styles["SmallText"],
        ),
        Spacer(1, 8 * mm),
        Paragraph("Project Information", styles["SectionHeading"]),
    ])

    source_version_text = (
        str(source_version.version)
        if source_version is not None
        else "Not recorded"
    )

    metadata = [
        ("Project", project.name),
        ("Project ID", project.id),
        ("Description", project.description),
        ("Repository", project.repository_url),
        ("Scan ID", scan.id),
        ("Source Version", source_version_text),
        ("Scan Started", _format_datetime(scan.started_at)),
        ("Scan Completed", _format_datetime(scan.completed_at)),
        ("Scan Status", scan.status),
        ("Scanner Versions", "Not recorded"),
    ]

    story.append(_metadata_table(metadata, styles))

    story.extend([
        Paragraph("Executive Summary", styles["SectionHeading"]),
        Paragraph(
            f"This report summarises the findings returned by the "
            f"security scanners during scan #{scan.id} for project "
            f"<b>{_safe(project.name)}</b>.",
            styles["BodySmall"],
        ),
        Paragraph(
            f"<b>Total findings: {len(findings)}</b>",
            styles["BodySmall"],
        ),
        Spacer(1, 5),
        Paragraph(
            f"<b>Overall Assessment: {_safe(assessment_title)}</b><br/>"
            f"{_safe(assessment_description)}",
            ParagraphStyle(
                "Assessment",
                parent=styles["BodySmall"],
                backColor=LIGHT_BLUE,
                borderColor=BLUE,
                borderWidth=1,
                borderPadding=9,
                spaceBefore=5,
                spaceAfter=8,
            ),
        ),
        Paragraph("Severity Breakdown", styles["SectionHeading"]),
    ])

    severity_data = [
        [
            Paragraph("<b>Severity</b>", styles["CellText"]),
            Paragraph("<b>Findings</b>", styles["CellText"]),
        ]
    ]

    for severity, count in severity_summary.items():
        severity_data.append([
            Paragraph(_safe(severity), styles["CellText"]),
            Paragraph(str(count), styles["CellText"]),
        ])

    severity_table = Table(
        severity_data,
        colWidths=[110 * mm, 58 * mm],
        repeatRows=1,
    )

    severity_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BLUE),
            ("TEXTCOLOR", (0, 0), (-1, 0), NAVY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ])
    )

    story.append(severity_table)

    story.append(
        Paragraph("Scanner Distribution", styles["SectionHeading"])
    )

    scanner_data = [
        [
            Paragraph("<b>Scanner</b>", styles["CellText"]),
            Paragraph("<b>Findings</b>", styles["CellText"]),
        ]
    ]

    for scanner, count in sorted(scanner_summary.items()):
        scanner_data.append([
            Paragraph(_safe(scanner.title()), styles["CellText"]),
            Paragraph(str(count), styles["CellText"]),
        ])

    if not scanner_summary:
        scanner_data.append([
            Paragraph("No scanner findings recorded", styles["CellText"]),
            Paragraph("0", styles["CellText"]),
        ])

    scanner_table = Table(
        scanner_data,
        colWidths=[110 * mm, 58 * mm],
        repeatRows=1,
    )

    scanner_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BLUE),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ])
    )

    story.extend([
        scanner_table,
        Paragraph("Detailed Findings", styles["SectionHeading"]),
    ])

    if findings:
        for finding in findings:
            story.append(_finding_block(finding, styles))
    else:
        story.append(
            Paragraph(
                "No findings were returned by the scanners.",
                styles["BodySmall"],
            )
        )

    story.extend([
        Spacer(1, 10),
        Paragraph(
            "Generated by SecureRelease. This report reflects the "
            "results recorded for this scan. Scanner findings require "
            "appropriate technical review. Absence of findings does "
            "not prove the software is vulnerability-free.",
            styles["SmallText"],
        ),
    ])

    document.build(
        story,
        onFirstPage=_page_header_footer,
        onLaterPages=_page_header_footer,
    )

    pdf_bytes = buffer.getvalue()
    buffer.close()

    return pdf_bytes

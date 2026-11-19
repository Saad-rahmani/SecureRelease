
import pytest

from app.services.trivy_normalizer import normalize_trivy_results


@pytest.fixture
def sample_trivy_report():
    vulnerability = {
        "VulnerabilityID": "CVE-2021-44420",
        "PkgName": "Django",
        "PkgIdentifier": {
            "PURL": "pkg:pypi/django@2.2.0"
        },
        "InstalledVersion": "2.2.0",
        "FixedVersion": "2.2.25, 3.1.14, 3.2.10",
        "Severity": "HIGH",
        "Title": "Django security vulnerability",
        "Description": "A test vulnerability description.",
        "CweIDs": ["CWE-22"],
        "CVSS": {
            "nvd": {
                "V3Score": 7.3,
                "V3Vector": "CVSS:3.1/AV:N"
            },
            "ghsa": {
                "V3Score": 7.3
            }
        },
        "References": [
            "https://example.com/advisory"
        ],
    }

    return {
        "Results": [
            {
                "Target": "requirements.txt",
                "Type": "pip",
                "Vulnerabilities": [vulnerability],
            }
        ]
    }


def test_normalizes_trivy_vulnerability(sample_trivy_report):
    findings = normalize_trivy_results(sample_trivy_report)

    assert len(findings) == 1

    finding = findings[0]

    assert finding["scanner"] == "trivy"
    assert finding["rule_id"] == "CVE-2021-44420"
    assert finding["title"] == "Django security vulnerability"
    assert finding["severity"] == "HIGH"
    assert finding["scanner_severity"] == "HIGH"
    assert finding["file_path"] == "requirements.txt"
    assert finding["package_name"] == "Django"
    assert finding["package_type"] == "pip"
    assert finding["installed_version"] == "2.2.0"
    assert finding["fixed_version"] == "2.2.25, 3.1.14, 3.2.10"


def test_preserves_cvss_providers(sample_trivy_report):
    finding = normalize_trivy_results(sample_trivy_report)[0]

    assert "nvd" in finding["cvss"]
    assert "ghsa" in finding["cvss"]
    assert finding["cvss"]["nvd"]["V3Score"] == 7.3


def test_preserves_references_and_cwe(sample_trivy_report):
    finding = normalize_trivy_results(sample_trivy_report)[0]

    assert finding["cwe"] == ["CWE-22"]
    assert finding["references"] == [
        "https://example.com/advisory"
    ]


def test_preserves_raw_finding(sample_trivy_report):
    finding = normalize_trivy_results(sample_trivy_report)[0]

    original = sample_trivy_report["Results"][0]["Vulnerabilities"][0]

    assert finding["raw_finding"] == original


def test_trivy_line_numbers_are_none(sample_trivy_report):
    finding = normalize_trivy_results(sample_trivy_report)[0]

    assert finding["start_line"] is None
    assert finding["start_column"] is None
    assert finding["end_line"] is None
    assert finding["end_column"] is None


@pytest.mark.parametrize(
    ("scanner_severity", "expected"),
    [
        ("CRITICAL", "CRITICAL"),
        ("HIGH", "HIGH"),
        ("MEDIUM", "MEDIUM"),
        ("LOW", "LOW"),
        ("UNKNOWN", None),
        ("unexpected", None),
    ],
)
def test_normalizes_severity(
    sample_trivy_report,
    scanner_severity,
    expected,
):
    vulnerability = (
        sample_trivy_report["Results"][0]["Vulnerabilities"][0]
    )
    vulnerability["Severity"] = scanner_severity

    finding = normalize_trivy_results(sample_trivy_report)[0]

    assert finding["severity"] == expected
    assert finding["scanner_severity"] == scanner_severity.upper()


def test_missing_severity_is_unclassified(sample_trivy_report):
    vulnerability = (
        sample_trivy_report["Results"][0]["Vulnerabilities"][0]
    )
    del vulnerability["Severity"]

    finding = normalize_trivy_results(sample_trivy_report)[0]

    assert finding["severity"] is None
    assert finding["scanner_severity"] == "UNKNOWN"


def test_empty_results_returns_empty_list():
    assert normalize_trivy_results({"Results": []}) == []


def test_missing_vulnerabilities_returns_empty_list():
    report = {
        "Results": [
            {
                "Target": "requirements.txt",
                "Type": "pip",
            }
        ]
    }

    assert normalize_trivy_results(report) == []


@pytest.mark.parametrize(
    "target",
    [
        "../outside/requirements.txt",
        "/etc/passwd",
        "C:/Windows/system.ini",
        "",
        "folder\\requirements.txt",
    ],
)
def test_rejects_invalid_target_paths(target):
    report = {
        "Results": [
            {
                "Target": target,
                "Type": "pip",
                "Vulnerabilities": [],
            }
        ]
    }

    with pytest.raises(ValueError):
        normalize_trivy_results(report)


def test_rejects_missing_vulnerability_id(sample_trivy_report):
    vulnerability = (
        sample_trivy_report["Results"][0]["Vulnerabilities"][0]
    )
    del vulnerability["VulnerabilityID"]

    with pytest.raises(ValueError, match="VulnerabilityID"):
        normalize_trivy_results(sample_trivy_report)


def test_rejects_missing_package_name(sample_trivy_report):
    vulnerability = (
        sample_trivy_report["Results"][0]["Vulnerabilities"][0]
    )
    del vulnerability["PkgName"]

    with pytest.raises(ValueError, match="PkgName"):
        normalize_trivy_results(sample_trivy_report)

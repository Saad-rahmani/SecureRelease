
import pytest

from app.services.semgrep_normalizer import normalize_semgrep_results


@pytest.fixture
def semgrep_result():
    return {
        "version": "1.184.0",
        "results": [
            {
                "check_id": "rules.python.sql-injection.string-concatenation",
                "path": "/src/vulnerable.py",
                "start": {"line": 9, "col": 5},
                "end": {"line": 9, "col": 26},
                "extra": {
                    "message": "Possible SQL injection.",
                    "severity": "ERROR",
                    "metadata": {
                        "cwe": ["CWE-89: SQL Injection"],
                        "owasp": ["A03:2021 - Injection"]
                    }
                }
            }
        ]
    }


def test_normalize_semgrep_finding(semgrep_result):
    findings = normalize_semgrep_results(semgrep_result)

    assert len(findings) == 1

    finding = findings[0]

    assert finding["scanner"] == "semgrep"
    assert finding["rule_id"] == (
        "rules.python.sql-injection.string-concatenation"
    )
    assert finding["file_path"] == "vulnerable.py"
    assert finding["start_line"] == 9
    assert finding["start_column"] == 5
    assert finding["end_line"] == 9
    assert finding["end_column"] == 26
    assert finding["scanner_severity"] == "ERROR"
    assert finding["severity"] == "HIGH"
    assert finding["cwe"] == ["CWE-89: SQL Injection"]
    assert finding["owasp"] == ["A03:2021 - Injection"]


@pytest.mark.parametrize(
    ("scanner_severity", "expected_severity"),
    [
        ("ERROR", "HIGH"),
        ("WARNING", "MEDIUM"),
        ("INFO", "LOW"),
    ],
)
def test_normalize_semgrep_severity(
    semgrep_result,
    scanner_severity,
    expected_severity,
):
    semgrep_result["results"][0]["extra"]["severity"] = scanner_severity

    findings = normalize_semgrep_results(semgrep_result)

    assert findings[0]["scanner_severity"] == scanner_severity
    assert findings[0]["severity"] == expected_severity


@pytest.mark.parametrize("scanner_severity", ["UNKNOWN", None])
def test_unknown_semgrep_severity_remains_unclassified(
    semgrep_result,
    scanner_severity,
):
    semgrep_result["results"][0]["extra"]["severity"] = scanner_severity

    findings = normalize_semgrep_results(semgrep_result)

    assert findings[0]["severity"] is None


def test_preserve_raw_finding(semgrep_result):
    findings = normalize_semgrep_results(semgrep_result)

    assert findings[0]["raw_finding"] == (
        semgrep_result["results"][0]
    )


def test_empty_results():
    findings = normalize_semgrep_results({"results": []})

    assert findings == []


def test_reject_path_outside_scan_directory(semgrep_result):
    semgrep_result["results"][0]["path"] = "/etc/passwd"

    with pytest.raises(ValueError):
        normalize_semgrep_results(semgrep_result)


def test_reject_path_traversal(semgrep_result):
    semgrep_result["results"][0]["path"] = "/src/../secrets.txt"

    with pytest.raises(ValueError):
        normalize_semgrep_results(semgrep_result)

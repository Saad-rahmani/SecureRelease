from types import SimpleNamespace

from app.services.comparison_service import compare_findings


def make_finding(
    scanner="semgrep",
    rule_id="python.sql-injection",
    file_path="src/app.py",
    start_line=10,
    start_column=5,
    end_line=10,
    end_column=25,
    package_name=None,
    package_type=None,
    installed_version=None,
):
    return SimpleNamespace(
        scanner=scanner,
        rule_id=rule_id,
        file_path=file_path,
        start_line=start_line,
        start_column=start_column,
        end_line=end_line,
        end_column=end_column,
        package_name=package_name,
        package_type=package_type,
        installed_version=installed_version,
    )


def test_identical_findings_are_persistent():
    older = [make_finding()]
    newer = [make_finding()]

    result = compare_findings(older, newer)

    assert len(result.new) == 0
    assert len(result.fixed) == 0
    assert len(result.persistent) == 1


def test_new_finding_is_detected():
    older = []
    newer = [make_finding()]

    result = compare_findings(older, newer)

    assert len(result.new) == 1
    assert len(result.fixed) == 0
    assert len(result.persistent) == 0


def test_fixed_finding_is_detected():
    older = [make_finding()]
    newer = []

    result = compare_findings(older, newer)

    assert len(result.new) == 0
    assert len(result.fixed) == 1
    assert len(result.persistent) == 0


def test_changed_semgrep_location_is_new_and_fixed():
    older = [
        make_finding(start_line=10, end_line=10)
    ]
    newer = [
        make_finding(start_line=20, end_line=20)
    ]

    result = compare_findings(older, newer)

    assert len(result.new) == 1
    assert len(result.fixed) == 1
    assert len(result.persistent) == 0


def test_trivy_version_upgrade_remains_persistent():
    older = [
        make_finding(
            scanner="trivy",
            rule_id="CVE-2026-8404",
            file_path="requirements.txt",
            package_name="Django",
            package_type="pip",
            installed_version="2.2.0",
        )
    ]

    newer = [
        make_finding(
            scanner="trivy",
            rule_id="CVE-2026-8404",
            file_path="requirements.txt",
            package_name="django",
            package_type="pip",
            installed_version="5.2.15",
        )
    ]

    result = compare_findings(older, newer)

    assert len(result.new) == 0
    assert len(result.fixed) == 0
    assert len(result.persistent) == 1


def test_different_trivy_cve_is_new_and_fixed():
    older = [
        make_finding(
            scanner="trivy",
            rule_id="CVE-2026-1111",
            file_path="requirements.txt",
            package_name="Django",
            package_type="pip",
        )
    ]

    newer = [
        make_finding(
            scanner="trivy",
            rule_id="CVE-2026-2222",
            file_path="requirements.txt",
            package_name="Django",
            package_type="pip",
        )
    ]

    result = compare_findings(older, newer)

    assert len(result.new) == 1
    assert len(result.fixed) == 1
    assert len(result.persistent) == 0


def test_duplicate_findings_are_not_lost():
    older = [
        make_finding(),
        make_finding(),
    ]

    newer = [
        make_finding(),
        make_finding(),
        make_finding(),
    ]

    result = compare_findings(older, newer)

    assert len(result.new) == 1
    assert len(result.fixed) == 0
    assert len(result.persistent) == 2


def test_path_separator_difference_does_not_create_new_finding():
    older = [
        make_finding(file_path=r"src\app.py")
    ]

    newer = [
        make_finding(file_path="src/app.py")
    ]

    result = compare_findings(older, newer)

    assert len(result.new) == 0
    assert len(result.fixed) == 0
    assert len(result.persistent) == 1
import json
import sys
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

from portolan_conformance.cli import main
from portolan_conformance.fixture_server import fixture_http_server
from portolan_conformance.protocol import (
    Case,
    METADATA_VALIDATION_OPERATION,
    WRITE_OPERATION,
    load_cases,
    validate_write_response,
)
from portolan_conformance.runner import AdapterFailure, compare, invoke

ROOT = Path(__file__).resolve().parents[1]
COMMAND = [sys.executable, "-m", "portolan_conformance.reference_adapter"]


def test_fixtures_have_unique_cases():
    assert len(load_cases(ROOT / "fixtures/cases")) >= 15


def test_reference_adapter_cases():
    catalogs = ROOT / "fixtures/catalogs"
    with fixture_http_server(catalogs) as http_catalogs:
        for case in load_cases(ROOT / "fixtures/cases"):
            uri = case.uri.replace(
                "${CATALOGS}", catalogs.resolve().as_uri()
            ).replace("${HTTP_CATALOGS}", http_catalogs)
            actual = invoke(COMMAND, case.operation, uri)
            expected = json.loads(
                json.dumps(case.expected)
                .replace("${CATALOGS}", catalogs.resolve().as_uri())
                .replace("${HTTP_CATALOGS}", http_catalogs)
            )
            assert compare(actual, expected)[0], case.id


def test_cli_report(tmp_path):
    report = tmp_path / "report.json"
    assert (
        main(
            [
                "run",
                "--adapter",
                f'"{sys.executable}" -m portolan_conformance.reference_adapter',
                "--report",
                str(report),
            ]
        )
        == 0
    )
    assert json.loads(report.read_text())["summary"]["failed"] == 0


def test_wrong_adapter_fails():
    try:
        invoke(["/path/that/does/not/exist"], "inspect", "file:///x")
    except AdapterFailure:
        pass
    else:
        raise AssertionError("Must fail on missing adapter")


def test_array_order_is_not_normalized():
    assert not compare(
        {"status": "ok", "result": {"entries": [1, 2]}},
        {"status": "ok", "result": {"entries": [2, 1]}},
    )[0]


def test_json_boolean_and_number_are_not_equal():
    assert not compare(
        {"status": "ok", "result": {"document": {"value": True}}},
        {"status": "ok", "result": {"document": {"value": 1}}},
    )[0]


def test_nested_item_fixture_exposes_direct_and_recursive_operations():
    cases = {case.id: case for case in load_cases(ROOT / "fixtures/cases")}

    assert cases["items-direct-nested"].operation == "items"
    assert cases["items-direct-nested"].expected["result"]["entries"] == []
    assert cases["items-recursive-nested"].operation == "items_recursive"
    assert [
        entry["id"]
        for entry in cases["items-recursive-nested"].expected["result"]["entries"]
    ] == ["observation-2025"]


def test_adversarial_read_cases_cover_cycles_and_duplicate_ids():
    cases = {case.id: case for case in load_cases(ROOT / "fixtures/cases")}

    assert cases["collections-cycle"].operation == "collections"
    assert cases["collections-duplicate-ids"].operation == "collections"
    assert all(
        "adversarial" in cases[case_id].tags
        for case_id in ("collections-cycle", "collections-duplicate-ids")
    )


def test_metadata_validation_cases_have_version_matrix():
    cases = load_cases(ROOT / "fixtures/validation/cases")
    assert {"0.2.0", "0.3.0", "missing-profile", "unknown-profile"}.issubset(
        {tag for case in cases for tag in case.tags}
    )
    assert all(case.operation == METADATA_VALIDATION_OPERATION for case in cases)


def test_validation_result_requires_normalized_rule_sets():
    from portolan_conformance.protocol import validate_metadata_response

    validate_metadata_response(
        {
            "status": "ok",
            "result": {
                "profile_version": "1",
                "spec_version": "0.3.0",
                "valid": False,
                "errors": ["PTL-AST-002"],
                "warnings": [],
            },
        }
    )
    with pytest.raises(ValueError, match="sorted unique"):
        validate_metadata_response(
            {
                "status": "ok",
                "result": {
                    "profile_version": "1",
                    "spec_version": "0.3.0",
                    "valid": False,
                    "errors": ["PTL-AST-002", "PTL-AST-002"],
                    "warnings": [],
                },
            }
        )


def test_cli_selects_metadata_validation_profile(monkeypatch):
    seen = []

    def fake_invoke(command, operation, uri, *, timeout):
        seen.append((operation, uri))
        return {
            "status": "ok",
            "result": {
                "profile_version": "1",
                "spec_version": "0.2.0",
                "valid": True,
                "errors": [],
                "warnings": [],
            },
        }

    monkeypatch.setattr("portolan_conformance.cli.invoke", fake_invoke)
    assert (
        main(
            [
                "run",
                "--adapter",
                "unused",
                "--profile",
                "metadata-validation",
                "--tag",
                "smoke",
            ]
        )
        == 0
    )
    assert seen and all(
        operation == METADATA_VALIDATION_OPERATION for operation, _ in seen
    )


def test_write_profile_round_one_has_complete_case_matrix():
    cases = [
        case
        for case in load_cases(ROOT / "fixtures/writing/cases")
        if case.id.startswith("W") and int(case.id[1:]) <= 15
    ]

    assert [case.id for case in cases] == [f"W{number:02d}" for number in range(1, 16)]
    assert all(case.operation == WRITE_OPERATION for case in cases)
    assert all(case.input is not None for case in cases)


def test_write_profile_round_two_has_complete_case_matrix():
    cases = load_cases(ROOT / "fixtures/writing/cases")
    by_id = {case.id: case for case in cases}

    assert all(case_id in by_id for case_id in [f"W{number:02d}" for number in range(16, 23)])
    assert all(case_id in by_id for case_id in [f"R{number:02d}" for number in range(1, 5)])
    assert all(by_id[case_id].input is not None for case_id in by_id if case_id[0] in {"W", "R"})


def test_write_profile_round_three_has_complete_case_matrix():
    cases = {case.id: case for case in load_cases(ROOT / "fixtures/writing/cases")}

    assert all(f"W{number:02d}" in cases for number in range(23, 31))
    assert all(f"R{number:02d}" in cases for number in range(5, 8))
    assert all(
        cases[case_id].input is not None
        for case_id in [*(f"W{number:02d}" for number in range(23, 31)), *(f"R{number:02d}" for number in range(5, 8))]
    )


def test_write_profile_v1_1_has_structural_and_documentation_cases():
    cases = {case.id: case for case in load_cases(ROOT / "fixtures/writing/cases")}

    assert all(f"W{number:02d}" in cases for number in range(31, 37))
    assert "R08" in cases
    assert all(
        "profile-1.1" in cases[case_id].tags
        for case_id in [*(f"W{number:02d}" for number in range(31, 37)), "R08"]
    )


def test_write_profile_v1_2_has_numeric_and_graph_safety_cases():
    cases = {case.id: case for case in load_cases(ROOT / "fixtures/writing/cases")}

    assert all(f"W{number:02d}" in cases for number in range(37, 41))
    assert all(
        "profile-1.2" in cases[case_id].tags
        for case_id in [f"W{number:02d}" for number in range(37, 41)]
    )
    assert cases["W37"].input["documents"][0]["document"]["x-large"] == 184467440737095516160


def test_write_profile_v1_3_requires_publication_documentation():
    cases = {case.id: case for case in load_cases(ROOT / "fixtures/writing/cases")}

    assert all(f"W{number:02d}" in cases for number in range(41, 49))
    assert all(
        "profile-1.3" in cases[f"W{number:02d}"].tags
        for number in range(41, 49)
    )
    assert all(
        cases[f"W{number:02d}"].expected == {
            "status": "error",
            "error": {"code": "MISSING_REQUIRED_METADATA"},
        }
        for number in range(41, 49)
    )


def test_cli_sends_write_profile_version(monkeypatch):
    case = Case.from_path(ROOT / "fixtures/writing/cases/W37.json")
    seen = []

    def fake_invoke(
        command,
        operation,
        uri=None,
        *,
        input_value=None,
        profile_version=None,
        timeout,
    ):
        seen.append((operation, profile_version, input_value))
        return case.expected

    monkeypatch.setattr("portolan_conformance.cli.invoke", fake_invoke)
    assert (
        main(
            [
                "run",
                "--adapter",
                "unused",
                "--profile",
                "write",
                "--tag",
                "numeric-fidelity",
            ]
        )
        == 0
    )
    assert seen == [(WRITE_OPERATION, "1.3", case.input)]


def test_write_profile_expected_responses_have_valid_shape():
    for case in load_cases(ROOT / "fixtures/writing/cases"):
        if case.operation == WRITE_OPERATION:
            validate_write_response(case.expected)


def test_write_response_rejects_unsafe_or_unsorted_operations():
    with pytest.raises(ValueError, match="safe relative POSIX path"):
        validate_write_response(
            {
                "status": "ok",
                "result": {
                    "profile_version": "1.3",
                    "spec_version": "0.3.0",
                    "operations": [{"kind": "put", "key": "../catalog.json", "content": "{}\n"}],
                },
            }
        )

    with pytest.raises(ValueError, match="sorted"):
        validate_write_response(
            {
                "status": "ok",
                "result": {
                    "profile_version": "1.3",
                    "spec_version": "0.3.0",
                    "operations": [
                        {"kind": "put", "key": "z.json", "content": "{}\n"},
                        {"kind": "put", "key": "a.json", "content": "{}\n"},
                    ],
                },
            }
        )


def test_resource_resolution_profile_has_complete_case_matrix():
    cases = load_cases(ROOT / "fixtures/resolution/cases")

    assert [case.id for case in cases] == [f"H{number:02d}" for number in range(1, 13)]
    assert all(case.operation in {"inspect", "links", "collections"} for case in cases)
    assert all("resource-resolution-v1" in case.tags for case in cases)


def test_compatibility_profile_has_version_matrix():
    cases = load_cases(ROOT / "fixtures/compatibility/cases")

    assert [case.id for case in cases] == [f"C{number:02d}" for number in range(1, 7)]
    assert {"0.2.0", "0.3.0", "missing-profile", "unknown-profile"}.issubset(
        {tag for case in cases for tag in case.tags}
    )


def test_traversal_resilience_profile_has_complete_case_matrix():
    cases = load_cases(ROOT / "fixtures/traversal/cases")

    assert [case.id for case in cases] == [f"T{number:02d}" for number in range(1, 11)]
    assert {case.operation for case in cases} == {
        "collections",
        "collections_tolerant",
        "items_recursive",
        "items_recursive_tolerant",
    }
    assert all("traversal-resilience-v1" in case.tags for case in cases)


def test_traversal_response_requires_complete_structured_diagnostics():
    from portolan_conformance.protocol import validate_traversal_response

    validate_traversal_response(
        {
            "status": "ok",
            "result": {
                "profile_version": "1",
                "entries": [],
                "diagnostics": [
                    {
                        "code": "NOT_FOUND",
                        "reference": "file:///missing.json",
                        "parent_reference": "file:///catalog.json",
                        "operation": "read_child",
                        "message": "Linked document was not found",
                    }
                ],
                "complete": False,
            },
        }
    )
    with pytest.raises(ValueError, match="complete must be false"):
        validate_traversal_response(
            {
                "status": "ok",
                "result": {
                    "profile_version": "1",
                    "entries": [],
                    "diagnostics": [
                        {
                            "code": "NOT_FOUND",
                            "reference": "file:///missing.json",
                            "parent_reference": "file:///catalog.json",
                            "operation": "read_child",
                            "message": "Linked document was not found",
                        }
                    ],
                    "complete": True,
                },
            }
        )


def test_cli_selects_traversal_resilience_profile(monkeypatch):
    seen = []

    def fake_invoke(command, operation, uri, *, timeout):
        seen.append((operation, uri))
        return {"status": "error", "error": {"code": "NOT_FOUND"}}

    monkeypatch.setattr("portolan_conformance.cli.invoke", fake_invoke)
    assert (
        main(
            [
                "run",
                "--adapter",
                "unused",
                "--profile",
                "traversal-resilience",
                "--tag",
                "root-error",
            ]
        )
        == 0
    )
    assert seen


def test_cli_selects_resource_resolution_profile(monkeypatch):
    seen = []

    def fake_invoke(command, operation, uri, *, timeout):
        seen.append((operation, uri))
        return {"status": "error", "error": {"code": "READ_ERROR"}}

    monkeypatch.setattr("portolan_conformance.cli.invoke", fake_invoke)
    result = main(
        [
            "run",
            "--adapter",
            "unused",
            "--profile",
            "resource-resolution",
            "--tag",
            "server-error",
        ]
    )

    assert result == 0
    assert seen and all(uri.startswith("http://127.0.0.1:") for _, uri in seen)


def test_fixture_server_exposes_deterministic_transport_failures():
    with fixture_http_server(ROOT / "fixtures/resolution/catalogs") as base_url:
        with pytest.raises(HTTPError) as forbidden:
            urlopen(f"{base_url}/__status/403")
        with pytest.raises(HTTPError) as missing:
            urlopen(f"{base_url}/__status/404")
        with pytest.raises(HTTPError) as server_error:
            urlopen(f"{base_url}/__status/500")

    assert forbidden.value.code == 403
    assert missing.value.code == 404
    assert server_error.value.code == 500


def test_fixture_server_exposes_bounded_delay_and_truncated_body():
    with fixture_http_server(ROOT / "fixtures/resolution/catalogs") as base_url:
        started = time.monotonic()
        with urlopen(f"{base_url}/__delay/basic") as response:
            assert response.status == 200
        elapsed = time.monotonic() - started

        with urlopen(f"{base_url}/__body/truncated") as response:
            assert response.headers.get_content_type() == "application/json"
            assert response.read() == b'{"type":"Catalog"'

    assert elapsed >= 0.05


def test_fixture_server_does_not_serve_paths_outside_catalog_root(tmp_path):
    catalogs = tmp_path / "catalogs"
    catalogs.mkdir()
    (tmp_path / "outside.json").write_text("{}", encoding="utf-8")

    with fixture_http_server(catalogs) as base_url:
        with pytest.raises(HTTPError) as escaped:
            urlopen(f"{base_url}/%2e%2e/outside.json")

    assert escaped.value.code == 404

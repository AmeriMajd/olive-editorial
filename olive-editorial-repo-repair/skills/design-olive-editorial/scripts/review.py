#!/usr/bin/env python3
"""Record or validate a caller's visual-review attestation.

Recording a review explicitly attests that the caller opened EVERY current
page PNG, inspected it visually, and found no unresolved issues.  This command
cannot inspect images or verify who performed the review.  It verifies the
automated report and binds that attestation to the exact current outputs.

Examples:
    python review.py --report output/qa.json --pages 1,2 --note "Checked both pages; no clipping or collisions."
    python review.py --report output/qa.json --check
"""

from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
from typing import Any

sys.dont_write_bytecode = True

from integrity import SCHEMA, approval_digest, file_record, write_json


ATTESTATION = (
    "Caller attests that every listed PNG was visually inspected and no "
    "unresolved issues remain."
)
HASH_PATTERN = re.compile(r"[0-9a-f]{64}\Z")
UTC_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\Z")


class ReviewError(ValueError):
    """A report or artifact cannot support a current review attestation."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ReviewError(message)


def _is_integer(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        _require(key not in result, f"Report contains a duplicate JSON key: {key!r}.")
        result[key] = value
    return result


def _invalid_constant(value: str) -> None:
    raise ReviewError(f"Report contains a nonstandard JSON number: {value}.")


def load_report(path: Path) -> dict[str, Any]:
    _require(not path.is_symlink(), "The QA report must not be a symbolic link.")
    _require(path.is_file(), f"QA report does not exist or is not a file: {path}.")
    report = json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=_unique_object,
        parse_constant=_invalid_constant,
    )
    _require(isinstance(report, dict), "QA report must be a JSON object.")
    return report


def _validate_manifest_record(name: str, record: Any) -> None:
    _require(isinstance(record, dict), f"Invalid artifact record for {name}.")
    _require(
        set(record) == {"sha256", "bytes"},
        f"Artifact record for {name} must contain exactly sha256 and bytes.",
    )
    _require(
        isinstance(record["sha256"], str)
        and HASH_PATTERN.fullmatch(record["sha256"]) is not None,
        f"Invalid SHA-256 value for {name}.",
    )
    _require(
        _is_integer(record["bytes"]) and record["bytes"] > 0,
        f"Artifact byte count for {name} must be a positive integer.",
    )


def validate_report(
    report: dict[str, Any], report_path: Path
) -> tuple[list[int], dict[str, dict[str, str | int]]]:
    """Validate schema, automated pass, complete pages, and current file bytes."""
    _require(report.get("schema") == SCHEMA, f"Expected report schema {SCHEMA!r}.")
    _require(
        isinstance(report.get("status"), str)
        and report["status"] in {"awaiting_visual_review", "needs_correction", "reviewed"},
        "Report status is missing or unsupported.",
    )
    automatic = report.get("automatic_checks")
    _require(isinstance(automatic, dict), "Report is missing automatic_checks.")
    _require(automatic.get("passed") is True, "Automated checks have not passed; render corrected outputs first.")
    _require(
        isinstance(automatic.get("errors"), list) and not automatic["errors"],
        "Automated checks contain errors or have a malformed errors list.",
    )
    _require(
        isinstance(automatic.get("warnings"), list),
        "Automated checks must include a warnings list.",
    )
    _require(
        report["status"] != "needs_correction",
        "The report still needs correction; render corrected outputs first.",
    )
    _require("visual_review" in report, "Report is missing visual_review.")
    if report["status"] == "awaiting_visual_review":
        _require(report["visual_review"] is None, "An awaiting-review report must have visual_review: null.")
    else:
        _require(isinstance(report["visual_review"], dict), "A reviewed report must include a visual review attestation.")

    count = report.get("page_count")
    _require(_is_integer(count) and count > 0, "Report page_count must be a positive integer.")
    pages = report.get("pages")
    _require(isinstance(pages, list) and len(pages) == count, "Report pages do not match page_count.")
    numbers = list(range(1, count + 1))
    expected_pngs: set[str] = set()
    for expected, page in zip(numbers, pages):
        _require(isinstance(page, dict), f"Invalid page record at position {expected}.")
        _require(
            _is_integer(page.get("number")) and page["number"] == expected,
            "Report page numbers must be unique, sequential, and ordered from 1.",
        )
        name = f"page-{expected:02d}.png"
        _require(page.get("png") == name, f"Page {expected} must name {name}.")
        expected_pngs.add(name)

    manifest = report.get("artifacts")
    _require(isinstance(manifest, dict), "Report is missing the artifact manifest.")
    expected_names = {"artifact.html", "artifact.pdf"} | expected_pngs
    _require(
        set(manifest) == expected_names,
        "Artifact manifest must contain exactly artifact.html, artifact.pdf, and every listed page PNG.",
    )
    _require(report_path.name not in expected_names, "QA report must not overwrite an exported artifact.")
    directory = report_path.parent.resolve()
    actual_pngs = {
        path.name
        for path in directory.iterdir()
        if path.name.lower().startswith("page-") and path.name.lower().endswith(".png")
    }
    _require(
        actual_pngs == expected_pngs,
        "Current page PNGs differ from the report "
        f"(missing: {sorted(expected_pngs - actual_pngs)}; extra: {sorted(actual_pngs - expected_pngs)}).",
    )

    current: dict[str, dict[str, str | int]] = {}
    for name in sorted(expected_names):
        # The exact manifest names above already constrain these paths; keep an
        # explicit direct-file check so future schema extensions stay confined.
        _require(
            Path(name).name == name and "/" not in name and "\\" not in name,
            f"Artifact path must be a direct filename: {name!r}.",
        )
        _validate_manifest_record(name, manifest[name])
        artifact = directory / name
        _require(not artifact.is_symlink(), f"Artifact must not be a symbolic link: {name}.")
        _require(artifact.is_file(), f"Missing artifact or non-file artifact: {name}.")
        _require(artifact.resolve().parent == directory, f"Artifact escapes its output directory: {name}.")
        record = file_record(artifact)
        _require(
            record == manifest[name],
            f"Artifact is stale or modified: {name}. Render corrected outputs before reviewing.",
        )
        current[name] = record
    return numbers, current


def validate_attestation(
    report: dict[str, Any], numbers: list[int], current: dict[str, Any]
) -> None:
    """Require an intact attestation against all current report/output bytes."""
    _require(report.get("status") == "reviewed", "Visual review has not been recorded.")
    review = report.get("visual_review")
    _require(isinstance(review, dict), "Visual review attestation is missing or malformed.")
    _require(review.get("kind") == "caller_visual_attestation", "Unsupported visual review attestation kind.")
    _require(review.get("statement") == ATTESTATION, "Visual review attestation statement is missing or changed.")
    reviewed_pages = review.get("pages")
    _require(
        isinstance(reviewed_pages, list)
        and all(_is_integer(number) for number in reviewed_pages)
        and reviewed_pages == numbers,
        "Visual review does not attest to exactly every current page.",
    )
    note = review.get("note")
    _require(isinstance(note, str) and bool(note.strip()), "Visual review must include visible review findings.")
    timestamp = review.get("recorded_at_utc")
    _require(
        isinstance(timestamp, str) and UTC_PATTERN.fullmatch(timestamp) is not None,
        "Visual review timestamp is missing or malformed.",
    )
    try:
        datetime.strptime(timestamp, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as error:
        raise ReviewError("Visual review timestamp is not a valid UTC date.") from error
    review_manifest = review.get("artifact_manifest")
    _require(isinstance(review_manifest, dict), "Visual review artifact snapshot is missing.")
    _require(set(review_manifest) == set(current), "Visual review artifact snapshot is incomplete or contains extras.")
    for name, record in review_manifest.items():
        _validate_manifest_record(name, record)
    _require(review_manifest == current, "Visual review is stale: artifact bytes differ from the attested snapshot.")
    basis = review.get("approval_basis_sha256")
    _require(
        isinstance(basis, str) and HASH_PATTERN.fullmatch(basis) is not None,
        "Visual review approval digest is missing or malformed.",
    )
    _require(basis == approval_digest(report), "Visual review is stale: approval-relevant report fields changed.")


def parse_pages(value: str) -> list[int]:
    components = value.split(",")
    _require(
        all(re.fullmatch(r"[1-9][0-9]*", part.strip()) for part in components),
        "--pages must be comma-separated positive page numbers, for example 1,2,3.",
    )
    numbers = [int(part.strip()) for part in components]
    _require(len(set(numbers)) == len(numbers), "--pages must not contain duplicates.")
    return sorted(numbers)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Record an explicit caller attestation that every page PNG was "
            "visually inspected and no issues remain, or verify a saved attestation."
        )
    )
    parser.add_argument("--report", required=True, type=Path, help="Path to the renderer's qa.json.")
    parser.add_argument("--pages", help="Every visually inspected page number, comma-separated.")
    parser.add_argument("--note", help="Concise visible findings from inspecting every page PNG.")
    parser.add_argument("--check", action="store_true", help="Validate current reviewed status without modifying files.")
    arguments = parser.parse_args(argv)
    if arguments.check:
        if arguments.pages is not None or arguments.note is not None:
            parser.error("--check cannot be combined with --pages or --note")
    elif arguments.pages is None or arguments.note is None:
        parser.error("recording a review requires both --pages and --note")

    try:
        report_path = arguments.report.expanduser().absolute()
        original_report = file_record(report_path)
        report = load_report(report_path)
        numbers, current = validate_report(report, report_path)
        if arguments.check:
            validate_attestation(report, numbers, current)
            _require(
                file_record(report_path) == original_report,
                "QA report changed during validation; run the check again.",
            )
            print(f"Reviewed artifacts are current ({len(numbers)} pages).")
            return 0

        requested = parse_pages(arguments.pages)
        _require(requested == numbers, f"--pages must include exactly every current page: {','.join(map(str, numbers))}.")
        note = arguments.note.strip()
        _require(bool(note), "--note must describe the visible review findings.")
        if report["status"] == "reviewed":
            validate_attestation(report, numbers, current)
        report["visual_review"] = {
            "kind": "caller_visual_attestation",
            "statement": ATTESTATION,
            "pages": numbers,
            "note": note,
            "recorded_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "artifact_manifest": deepcopy(current),
            "approval_basis_sha256": approval_digest(report),
        }
        report["status"] = "reviewed"
        # Recheck immediately before committing the attestation in case an
        # artifact was edited while this command was validating the report.
        validate_report(report, report_path)
        validate_attestation(report, numbers, current)
        _require(
            file_record(report_path) == original_report,
            "QA report changed during validation; no attestation was written.",
        )
        write_json(report_path, report)
        print(f"Recorded caller visual-review attestation for {len(numbers)} pages. Status: reviewed.")
        return 0
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Review blocked: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

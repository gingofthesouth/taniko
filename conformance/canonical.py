"""Canonical serialization, digest, version-constraint, and replay helpers.

These rules are shared by conformance checks and the routing-log lint so a digest
or stage match has one implementation. See schemas/SCHEMAS.md, "Canonical
serialization and digests".
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any

MATRIX_STAGE_RE = re.compile(
    r"^(?P<tier>[a-z0-9][a-z0-9_-]*):(?P<lane>[a-z0-9][a-z0-9_-]*)/"
    r"(?P<destination>[a-z0-9][a-z0-9_-]*)$"
)
LEGACY_SCHEMA_VERSIONS = {"0.1.0", "0.2.0", "0.3.0", "0.4.0"}
OS_CONSTRAINT_RE = re.compile(
    r"^(latest|[0-9]+(?:\.[0-9]+){0,2}|"
    r"(?:<=|>=|<|>|=)\s*[0-9]+(?:\.[0-9]+){0,2}"
    r"(?:\s+(?:<=|>=|<|>|=)\s*[0-9]+(?:\.[0-9]+){0,2})*)$"
)
COMPARATOR_RE = re.compile(r"(<=|>=|<|>|=)\s*([0-9]+(?:\.[0-9]+){0,2})")


def canonical_json(value: Any) -> str:
    """UTF-8 JSON with sorted object keys and no insignificant whitespace.

    Arrays keep their existing order unless a digest definition says to sort
    them. Sortable arrays are sorted explicitly before calling this function.
    """
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_canonical(value: Any) -> str:
    return sha256_text(canonical_json(value))


def is_legacy_schema_version(version: Any) -> bool:
    return version in LEGACY_SCHEMA_VERSIONS


def destination_identity_payload(destination: dict) -> dict:
    payload = {
        "id": destination["id"],
        "platform": destination["platform"],
        "os": destination["os"],
    }
    for key in ("device", "arch"):
        if destination.get(key) is not None:
            payload[key] = destination[key]
    return payload


def destination_identity_digest(destination: dict) -> str:
    return sha256_canonical(destination_identity_payload(destination))


def selection_digest(selection: dict) -> str:
    return sha256_canonical({
        "lanes": sorted(selection["lanes"]),
        "destinations": sorted(selection["destinations"]),
    })


def destination_digest(resolved_destinations: list[dict]) -> str:
    items = []
    for destination in sorted(resolved_destinations, key=lambda d: d["id"]):
        item = destination_identity_payload(destination)
        item["identity_digest"] = destination["identity_digest"]
        items.append(item)
    return sha256_canonical(items)


def machine_attestation_payload(
    declaration_sha256: str,
    checks: list[dict],
    machine_facts: list[dict],
    resolved_destinations: list[dict] | None,
) -> dict:
    toolchain = []
    for check in sorted((c for c in checks if c.get("kind") == "tool"), key=lambda c: c["id"]):
        item = {"id": check["id"], "status": check["status"]}
        if check.get("requirement") is not None:
            item["requirement"] = check["requirement"]
        if check.get("found") is not None:
            item["found"] = check["found"]
        toolchain.append(item)
    facts = [
        {"key": fact["key"], "status": fact["status"]}
        for fact in sorted(machine_facts, key=lambda f: f["key"])
    ]
    destinations = []
    for destination in sorted(resolved_destinations or [], key=lambda d: d["id"]):
        item = destination_identity_payload(destination)
        item["identity_digest"] = destination["identity_digest"]
        destinations.append(item)
    return {
        "declaration_sha256": declaration_sha256,
        "machine_facts": facts,
        "resolved_destinations": destinations,
        "toolchain": toolchain,
    }


def machine_attestation_digest(
    declaration_sha256: str,
    checks: list[dict],
    machine_facts: list[dict],
    resolved_destinations: list[dict] | None,
) -> str:
    return sha256_canonical(
        machine_attestation_payload(declaration_sha256, checks, machine_facts, resolved_destinations)
    )


def _version_tuple(value: str) -> tuple[int, ...]:
    return tuple(int(part) for part in value.split("."))


def _compare(left: tuple[int, ...], right: tuple[int, ...]) -> int:
    width = max(len(left), len(right))
    a = left + (0,) * (width - len(left))
    b = right + (0,) * (width - len(right))
    return (a > b) - (a < b)


def os_constraint_matches(constraint: str, resolved: str) -> bool:
    """Return whether a resolved version string satisfies a declared constraint."""
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+){0,2}", resolved):
        return False
    if constraint == "latest":
        return True
    if not OS_CONSTRAINT_RE.fullmatch(constraint):
        return False
    resolved_version = _version_tuple(resolved)
    if re.fullmatch(r"[0-9]+(?:\.[0-9]+){0,2}", constraint):
        return _compare(_version_tuple(constraint), resolved_version) == 0
    comparators = COMPARATOR_RE.findall(constraint)
    if not comparators:
        return False
    for operator, version in comparators:
        comparison = _compare(resolved_version, _version_tuple(version))
        if operator == "=" and comparison != 0:
            return False
        if operator == ">" and comparison <= 0:
            return False
        if operator == ">=" and comparison < 0:
            return False
        if operator == "<" and comparison >= 0:
            return False
        if operator == "<=" and comparison > 0:
            return False
    return True


def os_constraint_satisfiable(constraint: str) -> bool:
    """Return whether a declared constraint is well formed and non-empty."""
    if constraint == "latest":
        return True
    if not OS_CONSTRAINT_RE.fullmatch(constraint):
        return False
    if re.fullmatch(r"[0-9]+(?:\.[0-9]+){0,2}", constraint):
        return True
    comparators = COMPARATOR_RE.findall(constraint)
    if not comparators:
        return False
    lower = None  # (version tuple, inclusive)
    upper = None
    for operator, version in comparators:
        value = _version_tuple(version)
        if operator in (">", ">="):
            candidate = (value, operator == ">=")
            if lower is None or _compare(candidate[0], lower[0]) > 0 or (
                _compare(candidate[0], lower[0]) == 0 and not candidate[1]):
                lower = candidate
        elif operator in ("<", "<="):
            candidate = (value, operator == "<=")
            if upper is None or _compare(candidate[0], upper[0]) < 0 or (
                _compare(candidate[0], upper[0]) == 0 and not candidate[1]):
                upper = candidate
        else:  # '='
            lower = upper = (value, True)
    if lower is not None and upper is not None:
        comparison = _compare(lower[0], upper[0])
        if comparison > 0:
            return False
        if comparison == 0 and not (lower[1] and upper[1]):
            return False
    return True


def parse_stage_id(stage_id: str) -> dict | None:
    match = MATRIX_STAGE_RE.fullmatch(stage_id)
    return match.groupdict() if match else None


def stage_tier_id(stage_id: str) -> str:
    parsed = parse_stage_id(stage_id)
    return parsed["tier"] if parsed else stage_id


def stage_matches_non_deterministic(entries: list[str], stage_id: str) -> bool:
    """A stage matches if an entry is its exact id or its tier id.

    This is a denylist: matching is a union, not a precedence order.
    """
    parsed_tier = stage_tier_id(stage_id)
    return any(entry == stage_id or entry == parsed_tier for entry in entries)


def flaky_rescued(doc: dict) -> bool:
    return any(stage.get("flaky_passed") for stage in doc.get("stages", []))

#!/usr/bin/env python3
"""Routing-log grammar lint (grammar version 0.2).

JSON Schema validates individual routing records; this lint validates the
SEQUENCE — the rules that only exist between records. Both are required for a
log to be conformant. Rules G1-G10 are normative (see routing-log-grammar.md);
each violation cites its rule.

Usage:
  python3 loglint.py <routing.jsonl> [--evidence-dir <run-dir>] [--schema-dir <dir>]

--evidence-dir enables G8 (verify_ref resolution + timestamp plausibility):
it should be the run directory containing verify-results/.

Exit: 0 clean, 1 violations, 2 error.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

import canonical

GRAMMAR_VERSION = "0.2"
CLOCK_SKEW = timedelta(seconds=300)


def ts(record: dict) -> datetime:
    return datetime.fromisoformat(record["at"].replace("Z", "+00:00"))


def lint_report(records: list[dict], evidence_dir: Path | None, schema_dir: Path | None) -> tuple[list[str], list[str], dict[str, int]]:
    """Return (violations, warnings, stats). Lint() is the list-only wrapper."""
    v: list[str] = []
    warnings: list[str] = []
    stats = {
        "records": len(records),
        "verify_ref_citations": 0,
        "verify_refs_checked": 0,
        "verify_refs_resolved": 0,
        "gate_records": 0,
        "gate_records_citing_evidence": 0,
    }
    if not records:
        return ["G1: empty log"], warnings, stats

    # G1 — seq dense and monotonic from 0 (single-writer total order)
    seqs = [r.get("seq") for r in records]
    if seqs != list(range(len(records))):
        v.append(f"G1: seq must be dense 0..{len(records)-1}; got {seqs[:10]}…")

    # G2 — timestamps nondecreasing with seq
    times = [ts(r) for r in records]
    for i in range(1, len(times)):
        if times[i] < times[i - 1]:
            v.append(f"G2: at decreases at seq {records[i]['seq']} ({records[i]['at']} < {records[i-1]['at']})")

    # G3 — bracket balance per node: enter opens, exit closes, no double-open,
    # no close-without-open; all brackets closed at end of log.
    open_nodes: dict[str, int] = {}
    first_entered: str | None = None
    for r in records:
        nid, ev = r["node"]["id"], r["event"]
        if ev == "enter":
            if nid in open_nodes:
                v.append(f"G3: double enter for node '{nid}' at seq {r['seq']} (opened at seq {open_nodes[nid]})")
            open_nodes[nid] = r["seq"]
            if first_entered is None:
                first_entered = nid
        elif ev == "exit":
            if nid not in open_nodes:
                v.append(f"G3: exit without enter for node '{nid}' at seq {r['seq']}")
            else:
                del open_nodes[nid]
    for nid, seq in open_nodes.items():
        v.append(f"G3: node '{nid}' entered at seq {seq} but never exited — terminal outcomes must close their brackets")

    # G4 — the log terminates with the exit of the first-entered (root) node
    last = records[-1]
    if last["event"] != "exit":
        v.append(f"G4: last record must be an exit (got {last['event']} at seq {last['seq']})")
    elif first_entered and last["node"]["id"] != first_entered:
        v.append(f"G4: last exit is '{last['node']['id']}' but root (first entered) is '{first_entered}'")

    # G5 — a spawn for a node precedes that node's enter
    spawned_at: dict[str, int] = {}
    for r in records:
        if r["event"] == "spawn":
            spawned_at[r["node"]["id"]] = r["seq"]
    for r in records:
        if r["event"] == "enter" and r["node"]["id"] in spawned_at:
            if spawned_at[r["node"]["id"]] > r["seq"]:
                v.append(f"G5: node '{r['node']['id']}' enters at seq {r['seq']} before its spawn at seq {spawned_at[r['node']['id']]}")

    # G6 — checkpoints on enter for model nodes and the root; resolved SHA
    # (SHA pattern is schema territory; presence-on-enter is grammar)
    for r in records:
        if r["event"] == "enter" and (r["node"].get("type") == "model" or r["node"]["id"] == first_entered):
            if "checkpoint" not in r:
                v.append(f"G6: enter of {r['node'].get('type')} node '{r['node']['id']}' at seq {r['seq']} lacks a checkpoint")

    # G7 — sibling spawns under one run declare pairwise-disjoint write sets
    spawn_writes = [(r["node"]["id"], set(r.get("scope", {}).get("writes", []))) for r in records if r["event"] == "spawn"]
    for i in range(len(spawn_writes)):
        for j in range(i + 1, len(spawn_writes)):
            overlap = spawn_writes[i][1] & spawn_writes[j][1]
            if overlap:
                v.append(f"G7: spawned siblings '{spawn_writes[i][0]}' and '{spawn_writes[j][0]}' share write scope {sorted(overlap)}")

    # Count gate activity and evidence citations in the whole log.
    stats["gate_records"] = sum(1 for r in records if r["node"].get("role") == "gate" or r["node"].get("type") == "gate")
    for r in records:
        if r.get("verify_ref"):
            stats["verify_ref_citations"] += 1
            if r["node"].get("role") == "gate" or r["node"].get("type") == "gate":
                stats["gate_records_citing_evidence"] += 1
    if stats["gate_records"] and stats["gate_records_citing_evidence"] == 0:
        warnings.append("gate activity cites zero verify evidence (verify_ref) — a gate with no cited evidence may be passing vacuously")

    # G8 — cited evidence resolves, validates, has coherent digests, and is plausible
    if evidence_dir is not None:
        run_start, run_end = times[0] - CLOCK_SKEW, times[-1] + CLOCK_SKEW
        vr_dir = evidence_dir / "verify-results"
        seen: set[str] = set()
        for r in records:
            ref = r.get("verify_ref")
            if not ref or ref in seen:
                continue
            seen.add(ref)
            stats["verify_refs_checked"] += 1
            before = len(v)
            doc_path = vr_dir / f"{ref}.json"
            if not doc_path.exists():
                v.append(f"G8: verify_ref '{ref[:24]}…' (seq {r['seq']}) does not resolve to {doc_path.name} — a dangling reference in the evidence chain")
                continue
            try:
                doc = json.loads(doc_path.read_text())
            except json.JSONDecodeError as e:
                v.append(f"G8: {doc_path.name} is not valid JSON: {e}")
                continue
            if schema_dir is not None:
                try:
                    from jsonschema import Draft202012Validator
                    schema = json.loads((schema_dir / "verify-result.schema.json").read_text())
                    for err in Draft202012Validator(schema).iter_errors(doc):
                        v.append(f"G8: {doc_path.name} violates verify-result schema: {err.message}")
                except ImportError:
                    v.append("G8: jsonschema is not installed — cannot validate cited evidence; install it (or run through uv)")
            # Recomputed digest checks (canonical rules in schemas/SCHEMAS.md).
            try:
                resolved = doc.get("resolved_destinations", []) or []
                if len({d.get("id") for d in resolved}) != len(resolved):
                    v.append(f"G8: {doc_path.name} resolved_destinations has duplicate ids")
                for dest in resolved:
                    if canonical.destination_identity_digest(dest) != dest.get("identity_digest"):
                        v.append(f"G8: {doc_path.name} destination '{dest.get('id')}' identity_digest does not match canonical identity")
                for stage in doc.get("stages", []):
                    parsed = canonical.parse_stage_id(stage.get("id", ""))
                    if parsed and (stage.get("lane") != parsed["lane"] or stage.get("destination") != parsed["destination"]):
                        v.append(f"G8: {doc_path.name} stage '{stage.get('id')}' lane/destination fields do not match its id")
                if resolved:
                    expected = canonical.destination_digest(doc["resolved_destinations"])
                    if doc.get("cache", {}).get("destination_digest") != expected:
                        v.append(f"G8: {doc_path.name} cache.destination_digest does not match resolved_destinations")
                if doc.get("selection") is not None:
                    expected = canonical.selection_digest(doc["selection"])
                    if doc.get("cache", {}).get("selection_digest") != expected:
                        v.append(f"G8: {doc_path.name} cache.selection_digest does not match selection")
                if doc.get("cache", {}).get("replayed") and canonical.flaky_rescued(doc):
                    v.append(f"G8: {doc_path.name} is a replay of a flaky-rescued verdict — flaky verdicts must not be replayed")
            except Exception as e:  # noqa: BLE001
                v.append(f"G8: {doc_path.name} digest validation failed: {e}")
            started_raw = doc.get("started_at")
            if not started_raw:
                v.append(f"G8: {doc_path.name} is missing started_at — cannot attest evidence time")
            else:
                try:
                    started = datetime.fromisoformat(started_raw.replace("Z", "+00:00"))
                except ValueError:
                    v.append(f"G8: {doc_path.name} started_at is not a valid ISO timestamp: {started_raw}")
                else:
                    if not (run_start <= started <= run_end):
                        v.append(f"G8: {doc_path.name} started_at {started_raw} falls outside the run window "
                                 f"[{records[0]['at']} … {records[-1]['at']}] ±{int(CLOCK_SKEW.total_seconds())}s — "
                                 f"fabricated or reused evidence")
            if len(v) == before:
                stats["verify_refs_resolved"] += 1

    # G9 — schema-conditional payloads (cheap re-check so the lint stands alone)
    for r in records:
        if r["event"] == "route" and "decision" not in r:
            v.append(f"G9: route at seq {r['seq']} lacks decision")
        if r["event"] == "retry" and "attempt" not in r:
            v.append(f"G9: retry at seq {r['seq']} lacks attempt")
        if r["event"] == "spawn" and "parent_node_id" not in r:
            v.append(f"G9: spawn at seq {r['seq']} lacks parent_node_id")

    # G10 — paths named in scope are repository-relative (not absolute, no parent traversal)
    for r in records:
        scope = r.get("scope") or {}
        for field in ("reads", "writes"):
            for path in scope.get(field, []) or []:
                normalized = path.replace("\\", "/")
                if (normalized.startswith("/") or normalized.startswith("//")
                        or normalized.startswith("~")
                        or (len(normalized) > 1 and normalized[1] == ":" and normalized[0].isalpha())
                        or ".." in normalized.split("/")):
                    v.append(f"G10: {field} path '{path}' at seq {r['seq']} is not repository-relative")

    return v, warnings, stats


def lint(records: list[dict], evidence_dir: Path | None, schema_dir: Path | None) -> list[str]:
    """Compatibility wrapper returning only violations."""
    violations, _, _ = lint_report(records, evidence_dir, schema_dir)
    return violations

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("log", type=Path)
    ap.add_argument("--evidence-dir", type=Path, default=None)
    ap.add_argument("--schema-dir", type=Path, default=Path(__file__).resolve().parent.parent / "schemas")
    args = ap.parse_args()
    try:
        records = [json.loads(l) for l in args.log.read_text().splitlines() if l.strip()]
    except Exception as e:  # noqa: BLE001
        print(f"error reading log: {e}", file=sys.stderr)
        return 2
    violations, warnings, stats = lint_report(records, args.evidence_dir, args.schema_dir)
    if violations:
        print(f"LOGLINT FAIL (grammar {GRAMMAR_VERSION}): {len(violations)} violation(s)")
        for x in violations:
            print(" -", x)
        return 1
    if args.evidence_dir is None:
        evidence_line = f"evidence refs: not checked ({stats['verify_ref_citations']} citation(s); pass --evidence-dir to resolve them)"
    else:
        evidence_line = (f"evidence refs: {stats['verify_refs_resolved']} of {stats['verify_refs_checked']} unique resolved "
                         f"({stats['verify_ref_citations']} citation(s); {stats['gate_records_citing_evidence']} gate citation(s))")
    for w in warnings:
        print(f"LOGLINT WARN: {w}")
    suffix = " with warnings" if warnings else ""
    print(f"LOGLINT PASS (grammar {GRAMMAR_VERSION}{suffix}): {len(records)} records, brackets balanced; {evidence_line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

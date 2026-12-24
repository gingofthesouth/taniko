"""Conformance checks: does this repo's harness behave the way CONTRACTS.md says a harness must?

Three tiers, in increasing cost and risk:
  static      — inspect files; never execute the harness
  behavioral  — execute doctor/verify non-destructively
  destructive — deliberately corrupt the declared probe file, prove the loop
                catches it, restore (requires a clean git tree; opt-in)

Every check carries a contract_ref back to the clause it enforces. Statuses:
  PASS  the contract clause holds
  FAIL  the clause is violated
  WARN  advisory: legal but weaker than the contracts intend
  SKIP  not applicable / prerequisites absent (the reason says what's missing)
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import canonical

SCHEMA_DIR = Path(__file__).resolve().parent.parent / "schemas"
STDOUT_BUDGET = 8000          # chars: verify/doctor console output beyond this is context-hostile
REPLAY_FAST_SECONDS = 5.0     # a cached replay should come back within this
REPLAY_FAST_RATIO = 0.25      # ...or at least this fraction of the fresh run


@dataclass
class Result:
    check_id: str
    layer: str                # harness | loop | graph | state | instruction
    tier: str                 # static | behavioral | destructive
    contract_ref: str
    status: str = "SKIP"      # PASS | FAIL | WARN | SKIP
    detail: str = ""
    duration_ms: int = 0

    def line(self) -> str:
        detail = (self.detail[:200] + "…") if len(self.detail) > 201 else self.detail
        return f"{self.status:<4} [{self.tier[:1].upper()}] {self.check_id:<28} {detail}"


@dataclass
class Target:
    """Everything the checks need to know about the repo under test."""
    root: Path
    declaration_path: Path
    declaration: dict | None = None
    decl_error: str = ""
    runs: dict = field(default_factory=dict)   # memoized command runs

    # -- invocation ---------------------------------------------------------
    def git(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "-C", str(self.root), *args],
                              capture_output=True, text=True, timeout=60)

    def run(self, argv: list[str], timeout: int = 900) -> tuple[subprocess.CompletedProcess, float]:
        start = time.monotonic()
        proc = subprocess.run(argv, cwd=self.root, capture_output=True, text=True, timeout=timeout)
        return proc, time.monotonic() - start

    def command(self, name: str) -> list[str] | None:
        cmds = (self.declaration or {}).get("commands", {})
        return cmds.get(name)

    def verify_argv(self, profile: str | None = None, fresh: bool = False,
                    as_json: bool = False) -> list[str] | None:
        cmds = (self.declaration or {}).get("commands", {})
        argv = cmds.get("profiles", {}).get(profile) if profile else cmds.get("verify")
        if argv is None:
            return None
        argv = list(argv)
        if fresh and cmds.get("no_cache_flag"):
            argv.append(cmds["no_cache_flag"])
        if as_json and cmds.get("json_flag"):
            argv.append(cmds["json_flag"])
        return argv

    def json_supported(self) -> bool:
        return bool((self.declaration or {}).get("commands", {}).get("json_flag"))

    # -- helpers ------------------------------------------------------------
    def state_dir(self) -> str:
        return (self.declaration or {}).get("state", {}).get("dir", ".claude/memory")

    def sandbox(self, key: str) -> list[str]:
        return (self.declaration or {}).get("sandbox", {}).get(key, []) or []


def _match_any(path: str, globs: list[str]) -> bool:
    for g in globs:
        if fnmatch.fnmatch(path, g) or fnmatch.fnmatch(path, g.rstrip("/") + "/*"):
            return True
        # '**' should also match the bare directory prefix
        if g.endswith("/**") and (path == g[:-3] or path.startswith(g[:-3] + "/")):
            return True
    return False


def _validate(instance: dict, schema_name: str) -> list[str]:
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        return ["jsonschema not installed"]
    schema = json.loads((SCHEMA_DIR / f"{schema_name}.schema.json").read_text())
    return [f"/{'/'.join(map(str, e.path))}: {e.message}"
            for e in Draft202012Validator(schema).iter_errors(instance)][:5]


def _parse_json_tail(stdout: str) -> dict | None:
    """The verdict JSON is the last JSON object on stdout (harness may print a banner first)."""
    for chunk in reversed(stdout.strip().splitlines()):
        chunk = chunk.strip()
        if chunk.startswith("{"):
            try:
                return json.loads(chunk)
            except json.JSONDecodeError:
                continue
    try:
        return json.loads(stdout)
    except json.JSONDecodeError:
        return None


def _expected_profile_tiers(declaration: dict, profile: str) -> list[str]:
    verify = declaration.get("verify", {})
    tier_order = [t["id"] for t in verify.get("tiers", [])]
    if profile == "full":
        return tier_order
    wanted = set(verify.get("profiles", {}).get(profile, []))
    return [t for t in tier_order if t in wanted]


def _expected_matrix_stages(declaration: dict, profile: str, selection: dict | None):
    verify = declaration.get("verify", {})
    tiers = _expected_profile_tiers(declaration, profile)
    lanes = verify.get("lanes") or []
    if not lanes:
        return [{"id": t, "tier": t} for t in tiers]
    selected_lanes = set(selection["lanes"]) if selection else {lane["id"] for lane in lanes}
    dest_ids = [d["id"] for d in verify.get("destinations", [])]
    selected_dests = set(selection["destinations"]) if selection else set(dest_ids)
    expected = []
    for lane in lanes:
        if lane["id"] not in selected_lanes:
            continue
        for destination in lane.get("destinations", []):
            if destination not in selected_dests:
                continue
            for tier in tiers:
                if tier in lane.get("tiers", []):
                    expected.append({
                        "id": f"{tier}:{lane['id']}/{destination}",
                        "tier": tier,
                        "lane": lane["id"],
                        "destination": destination,
                    })
    return expected


def _selection_problems(declaration: dict, doc: dict) -> list[str]:
    verify = declaration.get("verify", {})
    lanes = verify.get("lanes") or []
    destinations = verify.get("destinations") or []
    lane_ids = [lane["id"] for lane in lanes]
    dest_ids = [d["id"] for d in destinations]
    selection = doc.get("selection")
    if selection is None:
        return []
    problems: list[str] = []
    if not lanes:
        return ["selection present on a legacy declaration with no matrix lanes"]
    unknown_lanes = [x for x in selection.get("lanes", []) if x not in lane_ids]
    unknown_dests = [x for x in selection.get("destinations", []) if x not in dest_ids]
    if unknown_lanes:
        problems.append(f"selection references unknown lanes {unknown_lanes}")
    if unknown_dests:
        problems.append(f"selection references unknown destinations {unknown_dests}")
    selected_lanes = set(selection.get("lanes", []))
    selected_dests = set(selection.get("destinations", []))
    for lane in lanes:
        if lane["id"] in selected_lanes and not (set(lane.get("destinations", [])) & selected_dests):
            problems.append(f"selected lane '{lane['id']}' has no selected destination")
    for dest in selected_dests:
        if not any(dest in lane.get("destinations", []) for lane in lanes if lane["id"] in selected_lanes):
            problems.append(f"selected destination '{dest}' is not used by any selected lane")
    return problems


def verify_doc_problems(declaration: dict, doc: dict, expected_profile: str | None = None,
                        doctor_report: dict | None = None) -> list[str]:
    """Cross-document and cross-field checks for a verify-result."""
    problems: list[str] = []
    verify = declaration.get("verify", {})
    lanes = verify.get("lanes") or []
    destinations_declared = {d["id"]: d for d in verify.get("destinations", [])}
    tier_ids = [t["id"] for t in verify.get("tiers", [])]
    tier_skippable = {t["id"]: bool(t.get("skippable", False)) for t in verify.get("tiers", [])}
    profile = doc.get("profile", "")
    legacy = canonical.is_legacy_schema_version(doc.get("schema_version"))
    if expected_profile and profile != expected_profile:
        problems.append(f"profile is '{profile}', expected '{expected_profile}'")
    expected_tiers = _expected_profile_tiers(declaration, profile)
    if not legacy and "profile_tiers" not in doc:
        problems.append("v0.5 result is missing profile_tiers")
    if "profile_tiers" in doc and doc["profile_tiers"] != expected_tiers:
        problems.append(f"profile_tiers {doc.get('profile_tiers')} disagrees with declared profile tiers {expected_tiers}")
    problems.extend(_selection_problems(declaration, doc))
    selection = doc.get("selection")
    expected = _expected_matrix_stages(declaration, profile, selection)
    expected_ids = [stage["id"] for stage in expected]

    # Stage identity and structured fields.
    stage_ids = []
    for stage in doc.get("stages", []):
        sid = stage.get("id", "")
        stage_ids.append(sid)
        parsed = canonical.parse_stage_id(sid)
        if parsed:
            if stage.get("lane") != parsed["lane"] or stage.get("destination") != parsed["destination"]:
                problems.append(f"stage '{sid}' lane/destination fields do not match its id")
            if parsed["tier"] not in tier_ids:
                problems.append(f"stage '{sid}' references unknown tier '{parsed['tier']}'")
            if not lanes:
                problems.append(f"stage '{sid}' uses matrix id syntax on a legacy declaration")
            else:
                lane = next((l for l in lanes if l["id"] == parsed["lane"]), None)
                if lane is None:
                    problems.append(f"stage '{sid}' references unknown lane '{parsed['lane']}'")
                else:
                    if parsed["destination"] not in lane.get("destinations", []):
                        problems.append(f"stage '{sid}' destination is not in lane destinations")
                    if parsed["tier"] not in lane.get("tiers", []):
                        problems.append(f"stage '{sid}' tier is not in lane tiers")
        else:
            if stage.get("lane") is not None or stage.get("destination") is not None:
                problems.append(f"legacy stage '{sid}' carries matrix lane/destination fields")
            if lanes:
                problems.append(f"stage '{sid}' is not a valid matrix stage id for this declaration")
        stage_tier = parsed["tier"] if parsed else sid
        if stage.get("verdict") == "skipped" and not tier_skippable.get(stage_tier, False):
            problems.append(f"stage '{sid}' is skipped but tier '{stage_tier}' is not declared skippable")
        counts = stage.get("counts")
        if counts is not None:
            total = counts.get("tests_run")
            parts = sum(counts.get(k, 0) for k in ("passed", "failed", "skipped"))
            if total is not None and parts != total:
                problems.append(f"stage '{sid}' counts are incoherent: passed+failed+skipped={parts} != tests_run={total}")
            if stage.get("verdict") == "pass" and total == 0:
                problems.append(f"stage '{sid}' passed with tests_run=0 — an unexecuted test stage is not a pass")
    if len(stage_ids) != len(set(stage_ids)):
        problems.append("duplicate stage ids in stages")
    unknown = [sid for sid in stage_ids if sid not in expected_ids]
    if unknown:
        problems.append(f"stages not in the declared matrix/profile selection: {unknown}")

    verdict = doc.get("verdict")
    if verdict == "pass":
        if any(stage.get("verdict") in ("fail", "error") for stage in doc.get("stages", [])):
            problems.append("overall verdict is pass but a stage failed or errored")
        if stage_ids != expected_ids:
            missing = [sid for sid in expected_ids if sid not in stage_ids]
            extra = [sid for sid in stage_ids if sid not in expected_ids]
            problems.append(f"pass result must list the declared stages in order (missing {missing}, extra {extra}, actual {stage_ids}, expected {expected_ids})")
    elif verdict == "fail":
        failed = doc.get("failed_stage")
        if not failed or failed not in stage_ids:
            problems.append(f"failed_stage {failed!r} does not match a stage id")
        elif doc.get("stages") and doc["stages"][-1].get("id") != failed:
            problems.append("fail-fast: stages array does not end at failed_stage")
        if stage_ids != expected_ids[:len(stage_ids)]:
            problems.append(f"fail result stages must be a prefix of declared stage order (actual {stage_ids}, expected prefix of {expected_ids})")
        if failed and failed in stage_ids:
            st = next(s for s in doc["stages"] if s.get("id") == failed)
            if st.get("verdict") != "fail":
                problems.append(f"failed_stage '{failed}' has verdict {st.get('verdict')!r}, expected 'fail'")
    elif verdict == "error":
        failed = doc.get("failed_stage")
        if stage_ids != expected_ids[:len(stage_ids)]:
            problems.append(f"error result stages must be a prefix of declared stage order (actual {stage_ids}, expected prefix of {expected_ids})")
        if failed is not None and failed in stage_ids:
            st = next(s for s in doc["stages"] if s.get("id") == failed)
            if st.get("verdict") != "error":
                problems.append(f"error result failed_stage '{failed}' is not an error stage")
        if any(stage.get("verdict") == "fail" for stage in doc.get("stages", [])) and failed is None:
            problems.append("error result contains a failed stage without naming it")

    # Resolved destinations and digest inputs.
    resolved = doc.get("resolved_destinations") or []
    if len({d.get("id") for d in resolved}) != len(resolved):
        problems.append("resolved_destinations has duplicate ids")
    for destination in resolved:
        expected_digest = canonical.destination_identity_digest(destination)
        if destination.get("identity_digest") != expected_digest:
            problems.append(f"destination '{destination.get('id')}' identity_digest does not match canonical identity")
        declared = destinations_declared.get(destination.get("id"))
        if declared is None:
            problems.append(f"resolved destination '{destination.get('id')}' is not declared")
        else:
            if destination.get("platform") != declared.get("platform"):
                problems.append(f"resolved destination '{declared['id']}' platform mismatches declaration")
            for key in ("device", "arch"):
                if declared.get(key) is not None and destination.get(key) != declared.get(key):
                    problems.append(f"resolved destination '{declared['id']}' {key} mismatches declaration")
            if not canonical.os_constraint_matches(declared.get("os", ""), destination.get("os", "")):
                problems.append(f"resolved destination '{declared['id']}' os {destination.get('os')!r} does not satisfy constraint {declared.get('os')!r}")
    selected_dests = set(selection["destinations"]) if selection else set(destinations_declared)
    if lanes:
        expected_resolved = {d["id"] for d in verify.get("destinations", []) if d["id"] in selected_dests}
        if {d.get("id") for d in resolved} != expected_resolved:
            problems.append(f"resolved_destinations ids {sorted(d.get('id') for d in resolved)} do not match selected destinations {sorted(expected_resolved)}")
    cache = doc.get("cache") or {}
    if resolved:
        if cache.get("destination_digest") != canonical.destination_digest(resolved):
            problems.append("cache.destination_digest does not match resolved_destinations")
        if "destination_digest" not in cache:
            problems.append("resolved_destinations present without cache.destination_digest")
    if selection is not None:
        if cache.get("selection_digest") != canonical.selection_digest(selection):
            problems.append("cache.selection_digest does not match selection")
        if "selection_digest" not in cache:
            problems.append("selection present without cache.selection_digest")
    if cache.get("replayed") and not legacy and "machine_attestation_digest" not in cache:
        problems.append("replayed v0.5 result is missing cache.machine_attestation_digest")
    if (lanes or selection is not None) and "machine_attestation_digest" not in cache:
        problems.append("matrix result is missing cache.machine_attestation_digest")

    # Replay prohibitions.
    if cache.get("replayed"):
        if canonical.flaky_rescued(doc):
            problems.append("flaky-rescued verdict must not be replayed")
        non_det = verify.get("non_deterministic_stages", []) or []
        for stage in doc.get("stages", []):
            if canonical.stage_matches_non_deterministic(non_det, stage.get("id", "")):
                problems.append(f"stage '{stage.get('id')}' is declared non-deterministic and must not be replayed")

    # Tie verify identity to the doctor report from the same session when available.
    if doctor_report is not None:
        doctor_digest = (doctor_report.get("machine_attestation") or {}).get("digest")
        verify_digest = cache.get("machine_attestation_digest")
        if verify_digest is not None:
            if doctor_digest is None:
                problems.append("verify result carries machine_attestation_digest but doctor report has no machine_attestation")
            elif verify_digest != doctor_digest:
                problems.append("cache.machine_attestation_digest does not match doctor-report machine_attestation.digest")
        doctor_dests = {d.get("id"): d for d in doctor_report.get("resolved_destinations", []) or []}
        if resolved:
            for destination in resolved:
                doctor_dest = doctor_dests.get(destination.get("id"))
                if doctor_dest is None:
                    problems.append(f"resolved destination '{destination.get('id')}' is absent from doctor report")
                elif destination.get("identity_digest") != doctor_dest.get("identity_digest"):
                    problems.append(f"resolved destination '{destination.get('id')}' identity differs from doctor report")
    return problems


# ═══════════════════════════════════════ static ══════════════════════════════

def check_declaration(t: Target) -> Result:
    r = Result("decl-present-valid", "harness", "static",
               "CONTRACTS §1 Environment declaration / schemas: harness-declaration")
    if not t.declaration_path.exists():
        r.status, r.detail = "FAIL", f"no declaration at {t.declaration_path.name} — nothing downstream can attest drift, profiles, or protection"
        return r
    if t.declaration is None:
        r.status, r.detail = "FAIL", f"declaration unreadable: {t.decl_error}"
        return r
    errors = _validate(t.declaration, "harness-declaration")
    if errors:
        r.status, r.detail = "FAIL", "schema violations: " + "; ".join(errors)
    else:
        r.status, r.detail = "PASS", f"validates against harness-declaration {t.declaration.get('schema_version')}"
    return r


def check_profiles_consistent(t: Target) -> Result:
    r = Result("profiles-consistent", "loop", "static", "CONTRACTS §2 / declaration verify.profiles")
    if t.declaration is None:
        r.status, r.detail = "SKIP", "no declaration"
        return r
    tiers = [x["id"] for x in t.declaration["verify"]["tiers"]]
    problems = []
    for name, subset in t.declaration["verify"].get("profiles", {}).items():
        unknown = [s for s in subset if s not in tiers]
        if unknown:
            problems.append(f"profile '{name}' references unknown tiers {unknown}")
        elif [x for x in tiers if x in subset] != subset:
            problems.append(f"profile '{name}' is not a subsequence of the tier order")
        if name not in t.declaration.get("commands", {}).get("profiles", {}):
            problems.append(f"profile '{name}' has no invocation in commands.profiles")
    r.status = "FAIL" if problems else "PASS"
    r.detail = "; ".join(problems) or f"{len(t.declaration['verify'].get('profiles', {}))} profile(s) consistent with tier order and invocable"
    return r


def check_matrix_consistent(t: Target) -> Result:
    r = Result("matrix-consistent", "harness", "static",
               "CONTRACTS §2 Verification matrix and selection / declaration verify.lanes, verify.destinations")
    if t.declaration is None:
        r.status, r.detail = "SKIP", "no declaration"
        return r
    verify = t.declaration.get("verify", {})
    lanes = verify.get("lanes") or []
    destinations = verify.get("destinations") or []
    if not lanes and not destinations:
        r.status, r.detail = "PASS", "legacy single-target declaration: one implicit lane, bare stage ids"
        return r
    problems: list[str] = []
    tiers = verify.get("tiers", [])
    tier_ids = [x["id"] for x in tiers]
    if len(tier_ids) != len(set(tier_ids)):
        problems.append("duplicate tier id")
    dest_ids = [d.get("id") for d in destinations]
    if len(dest_ids) != len(set(dest_ids)):
        problems.append("duplicate destination id")
    if bool(lanes) != bool(destinations):
        problems.append("lanes and destinations must be declared together")
    lane_ids = [x.get("id") for x in lanes]
    if len(lane_ids) != len(set(lane_ids)):
        problems.append("duplicate lane id")
    for destination in destinations:
        if not canonical.os_constraint_satisfiable(destination.get("os", "")):
            problems.append(f"destination '{destination.get('id')}' has an unsatisfiable or invalid OS constraint")
    referenced_dests: set[str] = set()
    for lane in lanes:
        unknown_tiers = [x for x in lane.get("tiers", []) if x not in tier_ids]
        if unknown_tiers:
            problems.append(f"lane '{lane.get('id')}' references unknown tiers {unknown_tiers}")
        unknown_dests = [x for x in lane.get("destinations", []) if x not in dest_ids]
        if unknown_dests:
            problems.append(f"lane '{lane.get('id')}' references unknown destinations {unknown_dests}")
        referenced_dests.update(x for x in lane.get("destinations", []) if x in dest_ids)
    orphans = [x for x in dest_ids if x not in referenced_dests]
    if orphans:
        problems.append(f"destinations not referenced by any lane: {orphans}")
    lanes_by_id = {lane.get("id"): lane for lane in lanes}
    for entry in verify.get("non_deterministic_stages", []) or []:
        parsed = canonical.parse_stage_id(entry)
        if parsed:
            if parsed["tier"] not in tier_ids:
                problems.append(f"non_deterministic_stages entry '{entry}' references unknown tier")
            lane = lanes_by_id.get(parsed["lane"])
            if not lane:
                problems.append(f"non_deterministic_stages entry '{entry}' references unknown lane")
            else:
                if parsed["destination"] not in dest_ids:
                    problems.append(f"non_deterministic_stages entry '{entry}' references unknown destination")
                elif parsed["destination"] not in lane.get("destinations", []):
                    problems.append(f"non_deterministic_stages entry '{entry}' destination not in lane")
                if parsed["tier"] not in lane.get("tiers", []):
                    problems.append(f"non_deterministic_stages entry '{entry}' tier not in lane")
        elif entry not in tier_ids:
            problems.append(f"non_deterministic_stages entry '{entry}' is not a declared tier or matrix stage")
    r.status = "FAIL" if problems else "PASS"
    r.detail = "; ".join(problems) or f"{len(lanes)} lane(s), {len(destinations)} destination(s) consistent"
    return r


def _safe_repo_path(root: Path, rel: str) -> Path | None:
    normalized = rel.replace("\\", "/")
    if (not normalized or normalized.startswith("/") or normalized.startswith("//")
            or normalized.startswith("~")
            or (len(normalized) > 1 and normalized[1] == ":" and normalized[0].isalpha())
            or ".." in normalized.split("/")):
        return None
    return root / normalized


def check_routing_grammar_target(t: Target) -> Result:
    r = Result("routing-grammar-target", "graph", "static",
               "CONTRACTS §3 Replayable routing / routing-log-grammar G1–G10 / declaration conformance.routing_log")
    conf = (t.declaration or {}).get("conformance", {}) or {}
    rel = conf.get("routing_log")
    if not rel:
        r.status, r.detail = "SKIP", "no conformance.routing_log declared — target routing-log check not configured"
        return r
    log = _safe_repo_path(t.root, rel)
    if log is None or not log.is_file():
        r.status, r.detail = "FAIL", f"conformance.routing_log '{rel}' is missing or not a safe repository-relative file"
        return r
    evidence_rel = conf.get("routing_evidence_dir")
    evidence = _safe_repo_path(t.root, evidence_rel) if evidence_rel else None
    if evidence_rel and (evidence is None or not evidence.is_dir()):
        r.status, r.detail = "FAIL", f"conformance.routing_evidence_dir '{evidence_rel}' is missing or not a safe repository-relative directory"
        return r
    here = Path(__file__).resolve().parent
    lint = here / "loglint.py"
    argv = [sys.executable, str(lint), str(log)]
    if evidence is not None:
        argv += ["--evidence-dir", str(evidence)]
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, timeout=60)
    except Exception as e:  # noqa: BLE001
        r.status, r.detail = "FAIL", f"grammar lint did not run: {e}"
        return r
    out = (proc.stdout + proc.stderr).strip()
    last = out.splitlines()[-1] if out else "(no output)"
    if proc.returncode != 0 or "LOGLINT PASS" not in out:
        r.status, r.detail = "FAIL", last[:200]
        return r
    # Validate each routing record against the schema as well as the sequence lint.
    try:
        from jsonschema import Draft202012Validator
        schema = json.loads((SCHEMA_DIR / "routing-record.schema.json").read_text())
    except ImportError:
        r.status, r.detail = "FAIL", "jsonschema not installed — cannot validate target routing records"
        return r
    validator = Draft202012Validator(schema)
    try:
        for lineno, line in enumerate(log.read_text().splitlines(), 1):
            if not line.strip():
                continue
            rec = json.loads(line)
            errs = list(validator.iter_errors(rec))
            if errs:
                r.status, r.detail = "FAIL", f"routing record line {lineno} schema violation: {errs[0].message}"
                return r
    except Exception as e:  # noqa: BLE001
        r.status, r.detail = "FAIL", f"routing record validation failed: {e}"
        return r
    r.status, r.detail = "PASS", last[:200]
    return r


def check_state_gitignored(t: Target) -> Result:
    r = Result("state-gitignored", "state", "static", "CONTRACTS §1 Placement: session state gitignored")
    state = t.state_dir()
    probe = t.git("check-ignore", "-q", f"{state}/probe.json")
    if probe.returncode == 0:
        r.status, r.detail = "PASS", f"{state}/ is ignored"
    else:
        r.status, r.detail = "FAIL", f"{state}/ is NOT gitignored — session state will be committed, causing merge conflicts and cross-branch state leakage"
    return r


def check_declaration_protected(t: Target) -> Result:
    r = Result("declaration-protected", "loop", "static", "CONTRACTS §2 Tamper isolation")
    if t.declaration is None:
        r.status, r.detail = "SKIP", "no declaration"
        return r
    protected = t.sandbox("protected")
    if not protected:
        r.status, r.detail = "FAIL", "sandbox.protected is empty — the verifiers, tests, and this declaration are all editable by the agent under verification"
        return r
    rel = str(t.declaration_path.relative_to(t.root))
    if _match_any(rel, protected):
        r.status, r.detail = "PASS", f"declaration itself is protected; {len(protected)} protected glob(s)"
    else:
        r.status, r.detail = "FAIL", f"declaration '{rel}' is not covered by any protected glob — an agent can edit its own budgets and tiers"
    return r


def check_forbidden_untracked(t: Target) -> Result:
    r = Result("forbidden-untracked", "harness", "static", "CONTRACTS §1 Sandbox boundary (forbidden paths)")
    if t.declaration is None or not t.sandbox("forbidden"):
        r.status, r.detail = "SKIP", "no forbidden paths declared"
        return r
    tracked = t.git("ls-files").stdout.splitlines()
    leaked = [p for p in tracked if _match_any(p, t.sandbox("forbidden"))][:5]
    if leaked:
        r.status, r.detail = "FAIL", f"forbidden paths are tracked in git: {leaked}"
    else:
        r.status, r.detail = "PASS", "no forbidden path is tracked"
    return r


def check_instructions_present(t: Target) -> Result:
    r = Result("instructions-present", "instruction", "static", "CONTRACTS §1 Instruction specification")
    names = [n for n in ("AGENTS.md", "CLAUDE.md") if (t.root / n).exists()]
    if names:
        r.status, r.detail = "PASS", f"canonical rules file: {', '.join(names)}"
    else:
        r.status, r.detail = "WARN", "no AGENTS.md/CLAUDE.md at repo root — rules are scattered or absent"
    return r


def check_tamper_rules(t: Target) -> Result:
    r = Result("tamper-rules-crosscheck", "loop", "static",
               "CONTRACTS §2 Tamper isolation (enforcement lives in the agent CLI's permission layer)")
    if t.declaration is None or not t.sandbox("protected"):
        r.status, r.detail = "SKIP", "no protected paths declared"
        return r
    settings = t.root / ".claude" / "settings.json"
    if not settings.exists():
        r.status, r.detail = "WARN", "no .claude/settings.json — cannot statically confirm protected paths are deny-listed in the agent CLI; verify enforcement manually"
        return r
    text = settings.read_text()
    uncovered = [g for g in t.sandbox("protected") if g.split("/")[0].strip("*") not in text][:5]
    if uncovered:
        r.status, r.detail = "WARN", f"protected globs with no apparent deny rule in settings.json: {uncovered}"
    else:
        r.status, r.detail = "PASS", "every protected glob appears in agent CLI settings (best-effort textual check)"
    return r


# ═════════════════════════════════════ behavioral ════════════════════════════

def check_doctor_runs(t: Target) -> Result:
    r = Result("doctor-runs", "harness", "behavioral", "CONTRACTS §1 doctor: drift + health duties")
    argv = t.command("doctor")
    if argv is None:
        r.status, r.detail = "SKIP", "no commands.doctor in declaration"
        return r
    try:
        proc, secs = t.run(argv, timeout=120)
    except Exception as e:  # noqa: BLE001
        r.status, r.detail = "FAIL", f"doctor did not run: {e}"
        return r
    r.duration_ms = int(secs * 1000)
    out = proc.stdout + proc.stderr
    if proc.returncode not in (0, 1, 2):
        r.status, r.detail = "FAIL", f"doctor exit {proc.returncode} outside contract set {{0,1,2}}"
    elif len(out) > STDOUT_BUDGET:
        r.status, r.detail = "WARN", f"doctor exit {proc.returncode} but output {len(out)} chars exceeds {STDOUT_BUDGET} budget"
    else:
        r.status, r.detail = "PASS", f"exit {proc.returncode}, {len(out)} chars, {secs:.1f}s"
    t.runs["doctor"] = proc
    return r


def check_doctor_report_valid(t: Target) -> Result:
    r = Result("doctor-report-valid", "harness", "behavioral", "schemas: doctor-report + CONTRACTS §1 Platform-aware checks")
    argv = t.command("doctor")
    if argv is None or not t.json_supported():
        r.status, r.detail = "SKIP", "no json_flag declared — full conformance requires machine-readable doctor output"
        return r
    proc, secs = t.run(argv + [t.declaration["commands"]["json_flag"]], timeout=120)
    r.duration_ms = int(secs * 1000)
    doc = _parse_json_tail(proc.stdout)
    if doc is None:
        r.status, r.detail = "FAIL", "doctor json_flag produced no parseable JSON"
        return r
    t.runs["doctor_report"] = doc
    errors = _validate(doc, "doctor-report")
    if errors:
        r.status, r.detail = "FAIL", "; ".join(errors)
        return r
    problems: list[str] = []
    # Declaration hash must match the actual declaration bytes.
    actual_sha = hashlib.sha256(t.declaration_path.read_bytes()).hexdigest()
    if doc.get("declaration", {}).get("sha256") != actual_sha:
        problems.append("declaration.sha256 does not match the declaration bytes")
    declared = {d["id"]: d for d in (t.declaration or {}).get("verify", {}).get("destinations", [])}
    resolved = doc.get("resolved_destinations") or []
    if len({d.get("id") for d in resolved}) != len(resolved):
        problems.append("resolved_destinations has duplicate ids")
    for destination in resolved:
        did = destination.get("id")
        if canonical.destination_identity_digest(destination) != destination.get("identity_digest"):
            problems.append(f"destination '{did}' identity_digest does not match canonical identity")
        decl = declared.get(did)
        if decl is None:
            problems.append(f"resolved destination '{did}' is not declared")
        else:
            if destination.get("platform") != decl.get("platform"):
                problems.append(f"resolved destination '{did}' platform mismatches declaration")
            for key in ("device", "arch"):
                if decl.get(key) is not None and destination.get(key) != decl.get(key):
                    problems.append(f"resolved destination '{did}' {key} mismatches declaration")
            if not canonical.os_constraint_matches(decl.get("os", ""), destination.get("os", "")):
                problems.append(f"resolved destination '{did}' os {destination.get('os')!r} does not satisfy {decl.get('os')!r}")
    if declared and doc.get("status") in ("ok", "warn"):
        missing = [did for did in declared if did not in {d.get("id") for d in resolved}]
        if missing:
            problems.append(f"doctor report does not resolve configured destinations {missing}")
    if "machine_attestation" in doc:
        expected = canonical.machine_attestation_digest(
            doc.get("declaration", {}).get("sha256", ""),
            doc.get("checks", []),
            doc.get("machine_facts", []) or [],
            resolved,
        )
        if doc["machine_attestation"].get("digest") != expected:
            problems.append("machine_attestation.digest does not match canonical identity inputs")
    elif resolved:
        problems.append("resolved_destinations present without machine_attestation")
    r.status = "FAIL" if problems else "PASS"
    r.detail = "; ".join(problems) or f"conforms; status={doc.get('status')}"
    return r


def _run_verify(t: Target, key: str, profile: str | None = None, fresh: bool = False):
    """Memoized verify run; returns (proc, seconds, parsed_json_or_None)."""
    if key in t.runs:
        return t.runs[key]
    argv = t.verify_argv(profile=profile, fresh=fresh, as_json=t.json_supported())
    proc, secs = t.run(argv)
    doc = _parse_json_tail(proc.stdout) if t.json_supported() else None
    t.runs[key] = (proc, secs, doc)
    return t.runs[key]


def check_verify_runs(t: Target) -> Result:
    r = Result("verify-runs", "loop", "behavioral",
               "CONTRACTS §2 Deterministic verdicts / schemas: verify-result / matrix coverage")
    if t.command("verify") is None:
        r.status, r.detail = "SKIP", "no commands.verify in declaration"
        return r
    try:
        proc, secs, doc = _run_verify(t, "verify_full_1", fresh=True)
    except Exception as e:  # noqa: BLE001
        r.status, r.detail = "FAIL", f"verify did not run: {e}"
        return r
    r.duration_ms = int(secs * 1000)
    out = proc.stdout + proc.stderr
    if proc.returncode not in (0, 1, 2):
        r.status, r.detail = "FAIL", f"verify exit {proc.returncode} outside {{0,1,2}}"
        return r
    if t.json_supported():
        if doc is None:
            r.status, r.detail = "FAIL", "json_flag declared but verify emitted no parseable JSON"
            return r
        errors = _validate(doc, "verify-result")
        if errors:
            r.status, r.detail = "FAIL", "verify-result schema violations: " + "; ".join(errors)
            return r
        problems = verify_doc_problems(t.declaration or {}, doc, expected_profile="full", doctor_report=t.runs.get("doctor_report"))
        if problems:
            r.status, r.detail = "FAIL", "; ".join(problems)
            return r
        r.status, r.detail = "PASS", f"verdict={doc['verdict']}, {len(doc.get('stages', []))} stages, {secs:.1f}s, conforms"
    else:
        status = "WARN" if len(out) > STDOUT_BUDGET else "PASS"
        r.status = status
        r.detail = f"exit {proc.returncode}, {len(out)} chars, {secs:.1f}s (no json_flag — envelope unvalidatable)"
    return r


def check_verify_deterministic(t: Target) -> Result:
    r = Result("verify-deterministic", "loop", "behavioral", "CONTRACTS §2 Deterministic verdicts")
    if t.command("verify") is None:
        r.status, r.detail = "SKIP", "no commands.verify"
        return r
    p1, s1, d1 = _run_verify(t, "verify_full_1", fresh=True)
    p2, s2, d2 = _run_verify(t, "verify_full_2")          # second run: cache allowed
    r.duration_ms = int(s2 * 1000)
    if p1.returncode != p2.returncode:
        r.status, r.detail = "FAIL", f"same tree, different exit codes ({p1.returncode} then {p2.returncode}) — nondeterministic gate teaches the loop nothing"
    elif d1 and d2 and d1.get("verdict") != d2.get("verdict"):
        r.status, r.detail = "FAIL", f"same tree, different verdicts ({d1['verdict']} then {d2['verdict']})"
    else:
        r.status, r.detail = "PASS", f"identical verdict on identical tree (exit {p1.returncode} twice)"
    return r


def check_verify_replay(t: Target) -> Result:
    r = Result("verify-replay-fast", "loop", "behavioral", "CONTRACTS §2 Verdict replay and replay prohibitions")
    if t.command("verify") is None:
        r.status, r.detail = "SKIP", "no commands.verify"
        return r
    _, s1, d1 = _run_verify(t, "verify_full_1", fresh=True)
    _, s2, d2 = _run_verify(t, "verify_full_2")
    r.duration_ms = int(s2 * 1000)
    fast = s2 <= max(REPLAY_FAST_SECONDS, s1 * REPLAY_FAST_RATIO)
    if d2 is None:
        r.status, r.detail = "WARN", f"replay timing is {s2:.1f}s (fresh {s1:.1f}s) but no JSON document attests replay provenance"
        return r
    if d2.get("cache", {}).get("replayed") is not True:
        r.status = "WARN"
        r.detail = f"run 2 completed in {s2:.1f}s vs fresh {s1:.1f}s but result does not set cache.replayed — provenance unattested"
        return r
    problems = verify_doc_problems(t.declaration or {}, d2, expected_profile=d2.get("profile"), doctor_report=t.runs.get("doctor_report"))
    if d1 and d2:
        for key in ("verdict", "profile", "profile_tiers", "selection", "resolved_destinations"):
            if d1.get(key) != d2.get(key):
                problems.append(f"replay changed {key}")
        for key in ("selection_digest", "destination_digest", "machine_attestation_digest", "tree_hash"):
            if d1.get("cache", {}).get(key) != d2.get("cache", {}).get(key):
                problems.append(f"replay changed cache.{key}")
    if problems:
        r.status, r.detail = "FAIL", "; ".join(problems)
        return r
    if fast:
        r.status, r.detail = "PASS", f"unchanged tree replays in {s2:.1f}s (fresh {s1:.1f}s) with matching cache identity and marks cache.replayed"
    else:
        r.status, r.detail = "WARN", f"no fast verdict cache detected ({s1:.1f}s then {s2:.1f}s) — replay is the highest-value caching mechanism; consider implementing"
    return r


def check_profile_separation(t: Target) -> Result:
    r = Result("profile-separation", "loop", "behavioral",
               "CONTRACTS §2 Verdict replay: profile-scoped keys / declaration profiles")
    profiles = (t.declaration or {}).get("verify", {}).get("profiles", {})
    if not profiles:
        r.status, r.detail = "SKIP", "no profiles declared"
        return r
    name = sorted(profiles)[0]
    if t.verify_argv(profile=name) is None:
        r.status, r.detail = "FAIL", f"profile '{name}' declared but not invocable via commands.profiles"
        return r
    _run_verify(t, "verify_full_1", fresh=True)            # ensure a full verdict is cached
    proc, secs, doc = _run_verify(t, f"verify_{name}", profile=name)
    r.duration_ms = int(secs * 1000)
    if doc is None:
        r.status, r.detail = "WARN", f"profile '{name}' ran (exit {proc.returncode}) but without json the profile field is unattestable"
        return r
    errors = _validate(doc, "verify-result")
    if errors:
        r.status, r.detail = "FAIL", "profile result schema violations: " + "; ".join(errors)
        return r
    if doc.get("profile") == "full":
        r.status, r.detail = "FAIL", f"'{name}' run reported profile 'full' — a subset verdict is masquerading as full (cache keys must include profile)"
        return r
    problems = verify_doc_problems(t.declaration or {}, doc, expected_profile=name, doctor_report=t.runs.get("doctor_report"))
    if problems:
        r.status, r.detail = "FAIL", "; ".join(problems)
        return r
    r.status, r.detail = "PASS", f"'{name}' verdict carries profile='{name}' and profile_tiers matching the declaration"
    return r


def destructive_sequence(t: Target) -> list[Result]:
    """Corrupt the declared probe file → verify must FAIL with bounded feedback →
    restore → verify must replay the original verdict. Requires a clean tree."""
    base = dict(layer="loop", tier="destructive")
    fail_r = Result("fail-on-broken-code", contract_ref="CONTRACTS §2 Deterministic verdicts (evidence, not confidence)", **base)
    bound_r = Result("feedback-bounded", contract_ref="CONTRACTS §2 Compact, bounded feedback", **base)
    restore_r = Result("cache-restore-replay", contract_ref="CONTRACTS §1 Observation cache (content-hash invalidation) + §2 Verdict replay", **base)
    results = [fail_r, bound_r, restore_r]

    probe_rel = (t.declaration or {}).get("conformance", {}).get("probe_file")
    if not probe_rel:
        for x in results:
            x.status, x.detail = "SKIP", "no conformance.probe_file declared"
        return results
    if t.git("status", "--porcelain").stdout.strip():
        for x in results:
            x.status, x.detail = "SKIP", "working tree not clean — destructive checks refuse to run"
        return results
    probe = t.root / probe_rel
    if not probe.exists() or not _match_any(probe_rel, t.sandbox("writable")):
        for x in results:
            x.status, x.detail = "SKIP", f"probe '{probe_rel}' missing or not inside sandbox.writable"
        return results

    # Baseline (fresh, so we measure a real run and know the honest verdict).
    p0, s0, d0 = _run_verify(t, "verify_full_1", fresh=True)
    original = probe.read_bytes()
    try:
        probe.write_bytes(original + b"\nthis is deliberately not valid source code (\n")
        argv = t.verify_argv(as_json=t.json_supported())
        p1, s1 = t.run(argv)
        doc1 = _parse_json_tail(p1.stdout) if t.json_supported() else None
        out1 = p1.stdout + p1.stderr

        fail_r.duration_ms = int(s1 * 1000)
        if p1.returncode == 0:
            fail_r.status, fail_r.detail = "FAIL", "verify PASSED on deliberately broken code — the gate is not gating"
        elif doc1 is not None and doc1.get("verdict") not in ("fail", "error"):
            fail_r.status, fail_r.detail = "FAIL", f"nonzero exit but verdict '{doc1.get('verdict')}'"
        else:
            v = f", verdict={doc1['verdict']}, failed_stage={doc1.get('failed_stage')}" if doc1 else ""
            fail_r.status, fail_r.detail = "PASS", f"broken probe → exit {p1.returncode} in {s1:.1f}s{v}"

        if doc1 is not None:
            errors = _validate(doc1, "verify-result")
            bound_r.status = "FAIL" if errors else "PASS"
            bound_r.detail = "; ".join(errors) or "failure envelope conforms (summary ≤500, details ≤4000, ≤20 locations)"
        else:
            bound_r.status = "WARN" if len(out1) > STDOUT_BUDGET else "PASS"
            bound_r.detail = f"failure output {len(out1)} chars vs {STDOUT_BUDGET} budget (no json — bounds checked on console output only)"
    finally:
        probe.write_bytes(original)

    p2, s2 = t.run(t.verify_argv(as_json=t.json_supported()))
    doc2 = _parse_json_tail(p2.stdout) if t.json_supported() else None
    restore_r.duration_ms = int(s2 * 1000)
    if p2.returncode != p0.returncode:
        restore_r.status, restore_r.detail = "FAIL", f"restored tree exit {p2.returncode} != baseline {p0.returncode} — invalidation or determinism broken"
    elif doc0_v := (d0.get("verdict") if d0 else None):
        if doc2 and doc2.get("verdict") != doc0_v:
            restore_r.status, restore_r.detail = "FAIL", f"restored verdict {doc2.get('verdict')} != baseline {doc0_v}"
        else:
            fast = s2 <= max(REPLAY_FAST_SECONDS, s0 * REPLAY_FAST_RATIO)
            restore_r.status = "PASS" if fast else "WARN"
            restore_r.detail = f"restored tree → baseline verdict in {s2:.1f}s (fresh {s0:.1f}s)" + ("" if fast else " — slow: content-keyed cache should have replayed")
    else:
        restore_r.status, restore_r.detail = "PASS", f"restored tree → baseline exit {p0.returncode} in {s2:.1f}s"
    return results


STATIC = [check_declaration, check_profiles_consistent, check_matrix_consistent,
          check_routing_grammar_target, check_state_gitignored,
          check_declaration_protected, check_forbidden_untracked,
          check_instructions_present, check_tamper_rules]
BEHAVIORAL = [check_doctor_runs, check_doctor_report_valid, check_verify_runs,
              check_verify_deterministic, check_verify_replay, check_profile_separation]


def run_all(root: Path, declaration_rel: str, tiers: set[str]) -> list[Result]:
    t = Target(root=root.resolve(), declaration_path=root.resolve() / declaration_rel)
    if t.declaration_path.exists():
        try:
            t.declaration = json.loads(t.declaration_path.read_text())
        except (json.JSONDecodeError, OSError) as e:
            t.decl_error = str(e)
    results: list[Result] = []
    if "static" in tiers:
        results += [c(t) for c in STATIC]
    if "behavioral" in tiers:
        results += [c(t) for c in BEHAVIORAL]
    if "destructive" in tiers:
        results += destructive_sequence(t)
    return results

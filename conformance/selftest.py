#!/usr/bin/env python3
"""Self-test: prove the suite passes a conforming harness and catches broken ones.

Fixtures (built in a temp dir from reference-adapter/):
  clean            — expect CONFORMANT, zero FAILs
  broken-state     — state dir not gitignored          → state-gitignored FAIL
  broken-gate      — verify exits 0 on broken code     → fail-on-broken-code FAIL
  broken-profile   — quick verdict claims profile=full → profile-separation FAIL

Also validates the suite's own --json output against conformance-report.schema.json.
Exit 0 only if every expectation holds — the suite eats its own evidence rule.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import canonical
import checks as conformance_checks

HERE = Path(__file__).resolve().parent
REF = HERE / "reference-adapter"


def build_fixture(dest: Path, variant: str) -> None:
    shutil.copytree(REF, dest)
    if variant == "broken-state":
        (dest / ".gitignore").write_text("__pycache__/\n")   # .agent/ no longer ignored
    if variant == "broken-gate":
        harness = dest / "bin" / "harness"
        text = harness.read_text().replace(
            'if outcome["verdict"] != "pass":',
            'if False and outcome["verdict"] != "pass":')     # the gate stops gating
        harness.write_text(text)
    if variant == "broken-profile":
        harness = dest / "bin" / "harness"
        text = harness.read_text().replace(
            '"verdict": verdict, "profile": profile,',
            '"verdict": verdict, "profile": "full",')          # quick masquerades as full
        harness.write_text(text)
    for cmd in (["git", "init", "-q"], ["git", "add", "-A"],
                ["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "init"]):
        subprocess.run(cmd, cwd=dest, check=True, capture_output=True)


def run_suite(repo: Path, as_json: bool = False) -> tuple[int, str]:
    argv = [sys.executable, str(HERE / "run.py"), "--repo", str(repo),
            "--tiers", "static,behavioral,destructive"]
    if as_json:
        argv.append("--json")
    proc = subprocess.run(argv, capture_output=True, text=True)
    return proc.returncode, proc.stdout + proc.stderr


def statuses(report_json: str) -> dict[str, str]:
    return {c["id"]: c["status"] for c in json.loads(report_json)["checks"]}


def main() -> int:
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        print("SELFTEST: FAIL — jsonschema is not installed; install it or run through uv")
        return 1
    failures: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)

        # 1. Clean fixture: fully conformant, and its JSON report conforms too.
        clean = tmp / "clean"
        build_fixture(clean, "clean")
        code, out = run_suite(clean, as_json=True)
        report = json.loads(out)
        if code != 0:
            failures.append(f"clean fixture: expected exit 0, got {code}")
        bad = [c for c in report["checks"] if c["status"] == "fail"]
        if bad:
            failures.append(f"clean fixture FAILs: {[c['id'] for c in bad]}")
        schema = json.loads((HERE / "conformance-report.schema.json").read_text())
        errs = list(Draft202012Validator(schema).iter_errors(report))
        if errs:
            failures.append(f"suite --json violates its own schema: {errs[0].message}")
        print(f"clean:          exit {code}, "
              f"{report['summary']['pass']}p/{report['summary']['fail']}f/"
              f"{report['summary']['warn']}w/{report['summary']['skip']}s")

        # 2. Broken variants: each must be caught by its specific check.
        expectations = {
            "broken-state": "state-gitignored",
            "broken-gate": "fail-on-broken-code",
            "broken-profile": "profile-separation",
        }
        for variant, check_id in expectations.items():
            repo = tmp / variant
            build_fixture(repo, variant)
            code, out = run_suite(repo, as_json=True)
            st = statuses(out)
            caught = st.get(check_id) == "fail"
            print(f"{variant + ':':<15} exit {code}, {check_id} → {st.get(check_id)}")
            if code == 0:
                failures.append(f"{variant}: suite exited 0 — violation not reflected in exit code")
            if not caught:
                failures.append(f"{variant}: expected {check_id}=fail, got {st.get(check_id)}")

        # 3. Routing grammar lint: fixture pass reports denominators; gate with zero evidence warns; truncation fails.
        lint = HERE / "loglint.py"
        fixture = HERE / "fixtures" / "finds-bug-run"
        proc = subprocess.run([sys.executable, str(lint), str(fixture / "routing.jsonl"),
                               "--evidence-dir", str(fixture)], capture_output=True, text=True)
        if proc.returncode != 0 or "LOGLINT PASS" not in proc.stdout or "evidence refs:" not in proc.stdout:
            failures.append(f"loglint fixture did not pass with denominator reporting: {proc.stdout + proc.stderr}")
        else:
            print(f"loglint fixture: exit 0, {proc.stdout.strip().splitlines()[-1]}")
        zero_log = tmp / "zero-citation.jsonl"
        zero_log.write_text("\n".join([
            json.dumps({"seq": 0, "at": "2026-08-08T00:00:00Z", "node": {"id": "gate", "type": "gate", "role": "gate"},
                        "event": "enter", "checkpoint": {"id": "base", "git_ref": "abcdef1"}}),
            json.dumps({"seq": 1, "at": "2026-08-08T00:00:01Z", "node": {"id": "gate", "type": "gate", "role": "gate"},
                        "event": "exit", "detail": "done"}),
        ]) + "\n")
        proc = subprocess.run([sys.executable, str(lint), str(zero_log)], capture_output=True, text=True)
        if proc.returncode != 0 or "LOGLINT WARN" not in proc.stdout or "zero" not in proc.stdout:
            failures.append(f"loglint did not warn on zero-evidence gate activity: {proc.stdout + proc.stderr}")
        else:
            print("loglint zero-citation: exit 0 with warning")
        truncated = tmp / "truncated.jsonl"
        lines = (fixture / "routing.jsonl").read_text().splitlines()
        truncated.write_text("\n".join(lines[:-1]) + "\n")
        proc = subprocess.run([sys.executable, str(lint), str(truncated), "--evidence-dir", str(fixture)],
                              capture_output=True, text=True)
        if proc.returncode == 0 or "LOGLINT FAIL" not in proc.stdout:
            failures.append("loglint did not fail on a truncated log")
        else:
            print("loglint truncated: exit 1 (caught)")
        path_log = tmp / "relative-path.jsonl"
        path_lines = (fixture / "routing.jsonl").read_text().replace(
            'support\\/graph\\/demo-scratch-a.md', '..\\/escape.md')
        path_log.write_text(path_lines)
        proc = subprocess.run([sys.executable, str(lint), str(path_log), "--evidence-dir", str(fixture)],
                              capture_output=True, text=True)
        if proc.returncode == 0 or "G10" not in proc.stdout:
            failures.append("loglint did not reject a parent-relative scope path (G10)")
        else:
            print("loglint relative path: exit 1 (G10 caught)")
        path_log_b = tmp / "relative-path-backslash.jsonl"
        path_log_b.write_text((fixture / "routing.jsonl").read_text().replace(
            'support\\/graph\\/demo-scratch-a.md', '..\\\\escape.md'))
        proc = subprocess.run([sys.executable, str(lint), str(path_log_b), "--evidence-dir", str(fixture)],
                              capture_output=True, text=True)
        if proc.returncode == 0 or "G10" not in proc.stdout:
            failures.append("loglint did not reject a backslash parent-relative scope path (G10)")

        # 4. Schema negative cases and matrix/doc sabotage checks.
        def valid(schema_name: str, instance: dict) -> bool:
            schema = json.loads((HERE.parent / "schemas" / f"{schema_name}.schema.json").read_text())
            return not list(Draft202012Validator(schema).iter_errors(instance))

        vr = json.loads((HERE.parent / "schemas/examples/verify-result.example.json").read_text())
        dr = json.loads((HERE.parent / "schemas/examples/doctor-report.example.json").read_text())
        decl = json.loads((HERE.parent / "schemas/examples/harness-declaration.example.json").read_text())
        rec = json.loads((HERE.parent / "schemas/examples/routing-record.example.json").read_text())

        bad = json.loads(json.dumps(vr)); bad["selection"] = {"lanes": ["ios"]}
        if valid("verify-result", bad):
            failures.append("verify-result accepted selection without destinations")
        bad = json.loads(json.dumps(vr)); bad["cache"].pop("selection_digest", None)
        if valid("verify-result", bad):
            failures.append("verify-result accepted selection without cache.selection_digest")
        bad = json.loads(json.dumps(vr)); bad["cache"].pop("destination_digest", None)
        if valid("verify-result", bad):
            failures.append("verify-result accepted resolved_destinations without cache.destination_digest")
        bad = json.loads(json.dumps(vr))
        bad["stages"][0].pop("lane", None); bad["stages"][0].pop("destination", None)
        if valid("verify-result", bad):
            failures.append("verify-result accepted matrix stage without lane/destination")
        bad = json.loads(json.dumps(dr)); bad["resolved_destinations"][0].pop("identity_digest")
        if valid("doctor-report", bad):
            failures.append("doctor-report accepted resolved destination without identity_digest")
        good = json.loads(json.dumps(rec)); good["failure_kind"] = "progress_invalid"
        if not valid("routing-record", good):
            failures.append("routing-record rejected progress_invalid failure_kind")
        bad = json.loads(json.dumps(decl)); bad["verify"].pop("lanes")
        if valid("harness-declaration", bad):
            failures.append("harness-declaration accepted destinations without lanes")
        bad = json.loads(json.dumps(decl)); bad["verify"].pop("destinations")
        if valid("harness-declaration", bad):
            failures.append("harness-declaration accepted lanes without destinations")
        for bad_os in ("maybe", "27.0 28.0", "27.0 >=28.0", ">=27.0 <28.0 29"):
            bad = json.loads(json.dumps(decl)); bad["verify"]["destinations"][0]["os"] = bad_os
            if valid("harness-declaration", bad):
                failures.append(f"harness-declaration accepted invalid OS constraint {bad_os!r}")

        # Matrix declaration check on a positive and a destinations-only declaration.
        target_example = conformance_checks.Target(
            root=HERE.parent,
            declaration_path=HERE.parent / "schemas/examples/harness-declaration.example.json",
            declaration=decl,
        )
        if conformance_checks.check_matrix_consistent(target_example).status != "PASS":
            failures.append("matrix-consistent rejected the valid example declaration")
        bad_decl = json.loads(json.dumps(decl)); bad_decl["verify"].pop("lanes")
        bad_target = conformance_checks.Target(
            root=HERE.parent,
            declaration_path=HERE.parent / "schemas/examples/harness-declaration.example.json",
            declaration=bad_decl,
        )
        if conformance_checks.check_matrix_consistent(bad_target).status != "FAIL":
            failures.append("matrix-consistent accepted destinations without lanes")

        # B3: satisfiability must reject contradictory/equal-pin constraints.
        for bad_os in (">27.0 =27.0", "=27.0 =28.0", ">27.0 <27.0.1", ">=28.0 <27.0"):
            if canonical.os_constraint_satisfiable(bad_os):
                failures.append(f"os_constraint_satisfiable accepted unsatisfiable {bad_os!r}")
        for good_os in ("latest", "27.1", ">=27.0 <28.0", ">27.0 =27.1"):
            if not canonical.os_constraint_satisfiable(good_os):
                failures.append(f"os_constraint_satisfiable rejected satisfiable {good_os!r}")

        # Cross-document matrix/doc checks via the same helper the suite uses.
        base = conformance_checks.verify_doc_problems(decl, vr, "full", doctor_report=dr)
        if base:
            failures.append(f"verify-result example failed cross-document checks: {base}")
        tier_cost = {x["id"]: x["cost_class"] for x in decl["verify"]["tiers"]}

        def valid_pass_doc() -> dict:
            doc = json.loads(json.dumps(vr))
            doc["verdict"] = "pass"
            doc.pop("failed_stage", None); doc.pop("feedback", None)
            doc["stages"] = []
            for tier in ("lint", "build", "targeted", "unit", "ui"):
                stage = {"id": f"{tier}:ios/iphone", "cost_class": tier_cost[tier],
                         "verdict": "pass", "duration_ms": 1, "lane": "ios", "destination": "iphone"}
                if tier in ("targeted", "unit", "ui"):
                    stage["counts"] = {"tests_run": 1, "passed": 1, "failed": 0, "skipped": 0}
                doc["stages"].append(stage)
            return doc

        pass_doc = valid_pass_doc()
        if conformance_checks.verify_doc_problems(decl, pass_doc, "full", doctor_report=dr):
            failures.append("valid synthetic pass doc failed cross-document checks")
        # B1: skipped stage on a non-skippable tier
        bad = valid_pass_doc(); bad["stages"][0]["verdict"] = "skipped"
        if not any("skipped" in p for p in conformance_checks.verify_doc_problems(decl, bad, "full", doctor_report=dr)):
            failures.append("cross-document check accepted skipped non-skippable tier")
        # B4: pass stages out of declared order
        bad = valid_pass_doc(); bad["stages"] = list(reversed(bad["stages"]))
        if not any("in order" in p for p in conformance_checks.verify_doc_problems(decl, bad, "full", doctor_report=dr)):
            failures.append("cross-document check accepted out-of-order pass stages")
        # B4: fail doc omitting earlier stages (not a fail-fast prefix)
        bad = json.loads(json.dumps(vr)); bad["stages"] = [bad["stages"][-1]]
        if not any("prefix" in p for p in conformance_checks.verify_doc_problems(decl, bad, "full", doctor_report=dr)):
            failures.append("cross-document check accepted fail doc that is not a fail-fast prefix")
        # B2: verify machine attestation digest must match doctor report
        bad = valid_pass_doc(); bad["cache"]["machine_attestation_digest"] = "0" * 64
        if not any("doctor-report machine_attestation" in p for p in conformance_checks.verify_doc_problems(decl, bad, "full", doctor_report=dr)):
            failures.append("cross-document check accepted fake verify machine_attestation_digest")
        # B2-adjacent: doctor report resolving no destinations cannot be bypassed
        bad_doctor = json.loads(json.dumps(dr)); bad_doctor.pop("resolved_destinations", None)
        bad_doctor.pop("machine_attestation", None)
        if not any("absent from doctor report" in p for p in conformance_checks.verify_doc_problems(decl, valid_pass_doc(), "full", doctor_report=bad_doctor)):
            failures.append("cross-document check accepted verify destinations absent from doctor report")
        # N4: pass test stage with zero executed tests is not a pass
        bad = valid_pass_doc()
        bad["stages"][-1]["counts"] = {"tests_run": 0, "passed": 0, "failed": 0, "skipped": 0}
        if not any("tests_run=0" in p for p in conformance_checks.verify_doc_problems(decl, bad, "full", doctor_report=dr)):
            failures.append("cross-document check accepted a passing test stage with tests_run=0")
        # filtered-as-full: strip selection/resolved/cache from a pass doc with one stage
        pass_doc = valid_pass_doc()
        pass_doc["stages"] = [pass_doc["stages"][0]]
        pass_doc.pop("selection", None); pass_doc.pop("resolved_destinations", None)
        pass_doc["cache"] = {"replayed": False}
        if not any("declared stages" in p for p in conformance_checks.verify_doc_problems(decl, pass_doc, "full")):
            failures.append("cross-document check accepted filtered pass as full matrix")
        # mismatched lane fields
        bad = json.loads(json.dumps(vr)); bad["stages"][0]["lane"] = "macos"
        if not conformance_checks.verify_doc_problems(decl, bad, "full", doctor_report=dr):
            failures.append("cross-document check accepted mismatched lane field")
        # fake selection digest
        bad = json.loads(json.dumps(vr)); bad["cache"]["selection_digest"] = "0" * 64
        if not conformance_checks.verify_doc_problems(decl, bad, "full", doctor_report=dr):
            failures.append("cross-document check accepted fake selection_digest")
        # point-release change without cache invalidation
        bad = json.loads(json.dumps(vr)); target = bad["resolved_destinations"][0]
        target["os"] = "27.2"; target["identity_digest"] = canonical.destination_identity_digest(target)
        if not any("destination_digest" in p for p in conformance_checks.verify_doc_problems(decl, bad, "full", doctor_report=dr)):
            failures.append("cross-document check accepted stale destination_digest after point release")
        # non-deterministic replay
        non_det_decl = json.loads(json.dumps(decl)); non_det_decl["verify"]["non_deterministic_stages"] = ["unit"]
        bad = json.loads(json.dumps(vr)); bad["cache"]["replayed"] = True
        if not any("non-deterministic" in p for p in conformance_checks.verify_doc_problems(non_det_decl, bad, "full", doctor_report=dr)):
            failures.append("cross-document check accepted replay of a non-deterministic stage")
        # flaky rescue replay
        bad = json.loads(json.dumps(vr)); bad["cache"]["replayed"] = True
        bad["stages"][-1]["flaky_passed"] = ["ExampleTests/testFlaky"]
        if not any("flaky" in p for p in conformance_checks.verify_doc_problems(decl, bad, "full", doctor_report=dr)):
            failures.append("cross-document check accepted replay of a flaky-rescued verdict")
        print("schema and matrix/doc sabotage checks: passed")
    if failures:
        print("\nSELFTEST: FAIL")
        for f in failures:
            print(" -", f)
        return 1
    print("\nSELFTEST: PASS — conforming harness passes, each violation is caught by its specific check")
    return 0


if __name__ == "__main__":
    sys.exit(main())

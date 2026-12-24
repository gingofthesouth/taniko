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
        try:
            from jsonschema import Draft202012Validator
            schema = json.loads((HERE / "conformance-report.schema.json").read_text())
            errs = list(Draft202012Validator(schema).iter_errors(report))
            if errs:
                failures.append(f"suite --json violates its own schema: {errs[0].message}")
        except ImportError:
            pass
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

        # 4. Schema negative cases for v0.5 matrix/selection/destination/record rules.
        try:
            from jsonschema import Draft202012Validator
            def valid(schema_name: str, instance: dict) -> bool:
                schema = json.loads((HERE.parent / "schemas" / f"{schema_name}.schema.json").read_text())
                return not list(Draft202012Validator(schema).iter_errors(instance))
            # selection requires both lane and destination lists
            vr = json.loads((HERE.parent / "schemas/examples/verify-result.example.json").read_text())
            bad = json.loads(json.dumps(vr)); bad["selection"] = {"lanes": ["ios"]}
            if valid("verify-result", bad):
                failures.append("verify-result accepted selection without destinations")
            bad = json.loads(json.dumps(vr)); bad["cache"].pop("selection_digest", None)
            if valid("verify-result", bad):
                failures.append("verify-result accepted selection without cache.selection_digest")
            bad = json.loads(json.dumps(vr)); bad["cache"].pop("destination_digest", None)
            if valid("verify-result", bad):
                failures.append("verify-result accepted resolved_destinations without cache.destination_digest")
            # matrix stage id requires structured lane/destination
            bad = json.loads(json.dumps(vr))
            for s in bad["stages"]:
                s.pop("lane", None)
                s.pop("destination", None)
                break
            if valid("verify-result", bad):
                failures.append("verify-result accepted matrix stage without lane/destination")
            # resolved destination requires identity digest
            dr = json.loads((HERE.parent / "schemas/examples/doctor-report.example.json").read_text())
            bad = json.loads(json.dumps(dr)); bad["resolved_destinations"][0].pop("identity_digest")
            if valid("doctor-report", bad):
                failures.append("doctor-report accepted resolved destination without identity_digest")
            # routing scope paths must be repository-relative; progress_invalid is canonical
            rec = json.loads((HERE.parent / "schemas/examples/routing-record.example.json").read_text())
            bad = json.loads(json.dumps(rec)); bad["scope"] = {"writes": ["../escape.txt"]}
            if valid("routing-record", bad):
                failures.append("routing-record accepted a parent-relative scope path")
            good = json.loads(json.dumps(rec)); good["failure_kind"] = "progress_invalid"
            if not valid("routing-record", good):
                failures.append("routing-record rejected progress_invalid failure_kind")
            # invalid declaration matrix and OS constraint
            decl = json.loads((HERE.parent / "schemas/examples/harness-declaration.example.json").read_text())
            bad = json.loads(json.dumps(decl)); bad["verify"].pop("destinations")
            if valid("harness-declaration", bad):
                failures.append("harness-declaration accepted lanes without destinations")
            bad = json.loads(json.dumps(decl)); bad["verify"]["destinations"][0]["os"] = "maybe"
            if valid("harness-declaration", bad):
                failures.append("harness-declaration accepted invalid OS constraint")
            print("schema negative cases: matrix, selection, destination, routing checks enforced")
        except ImportError:
            pass

    if failures:
        print("\nSELFTEST: FAIL")
        for f in failures:
            print(" -", f)
        return 1
    print("\nSELFTEST: PASS — conforming harness passes, each violation is caught by its specific check")
    return 0


if __name__ == "__main__":
    sys.exit(main())

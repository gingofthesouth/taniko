# Tāniko Code Atlas

> **Scope:** the Tāniko specification repository at `/Users/ernest/Developer/taniko` as it currently stands on branch `feature/v0.5-spec` at commit `f8f1a654e3019c3e6cb5bf5c7ffd3bf949215d9e` (v0.5.0). This is an incremental update from atlas v1.3 (recorded at `31f28d3`). Historical records and the production fixture remain immutable; current behaviour is defined by `CONTRACTS.md` and the v0.5.0 schemas plus their v0.5 enforcement in `conformance/canonical.py`, `conformance/checks.py` and `conformance/loglint.py`.

## Table of Contents

1. [At a Glance](#1-at-a-glance)
2. [Architectural Overview](#2-architectural-overview)
3. [Build, Configuration & Environments](#3-build-configuration--environments)
4. [Security & Identity](#4-security--identity)
5. [Networking & External Integrations](#5-networking--external-integrations)
6. [Component Catalog](#6-component-catalog)
7. [Data Model & UI Hierarchy](#7-data-model--ui-hierarchy)
8. [User Stories & Flows](#8-user-stories--flows)
9. [Testing Architecture](#9-testing-architecture)
10. [CI/CD & Release Process](#10-cicd--release-process)
11. [Quality Gates & Hotspots](#11-quality-gates--hotspots)
12. [Cross-Reference Index](#12-cross-reference-index)
13. [Glossary](#13-glossary)
14. [Maintenance](#14-maintenance)

---

## 1. At a Glance

| Fact | Value | Source / command |
| --- | --- | --- |
| Repository | Tāniko — contracts, schemas, conformance suite and adoption kit for a three-layer agent architecture (Harness / Loop / Graph) | `README.md`, `CONTRACTS.md` |
| Commit | `f8f1a654e3019c3e6cb5bf5c7ffd3bf949215d9e` on `feature/v0.5-spec` | `git rev-parse HEAD`, `git branch --show-current` |
| Generation date | 2026-12-25 | — |
| Release state | Current version v0.5.0 per `README.md` and schema `$id`s; the existing git tag `v0.4.0` remains at `0c84ea4`; latest v0.5 enforcement commit is `f8f1a65` ("Close doctor destination linkage bypass") | `README.md`, `git tag -l`, `schemas/*.schema.json`, `git log --oneline` |
| Tracked files | 63 (includes tracked `CODE-ATLAS.md`) | `git ls-files | wc -l` |
| Total lines (tracked) | 9,020 (7,994 excluding tracked `CODE-ATLAS.md`) | `git ls-files | xargs wc -l | tail -1`; `git ls-files | grep -v '^CODE-ATLAS.md$' | xargs wc -l | tail -1` |
| Markdown | 3,546 lines / 26 files (2,520 lines / 25 files excluding `CODE-ATLAS.md`) | `git ls-files '*.md' | xargs wc -l | tail -1`, `git ls-files '*.md' | wc -l` |
| Python (`.py`) | 1,834 lines / 8 files (includes `conformance/canonical.py`) | `git ls-files '*.py' | xargs wc -l | tail -1`, `git ls-files '*.py' | wc -l` |
| Harness scripts (extensionless Python) | 488 lines / 2 files (`bin/harness` 233, `conformance/reference-adapter/bin/harness` 255) | `wc -l bin/harness conformance/reference-adapter/bin/harness` |
| Shell | 228 lines / 2 files (`adoption/install-skills.sh` 173, `adoption/test-install-skills.sh` 55) | `wc -l adoption/install-skills.sh adoption/test-install-skills.sh` |
| JSON / JSONL | 2,743 lines / 21 files | `git ls-files '*.json' '*.jsonl' | xargs wc -l | tail -1` |
| YAML | 173 lines / 2 files | `git ls-files '*.yml' | xargs wc -l | tail -1` |
| Executable tooling total | 2,550 lines (1,834 `.py` + 488 harness scripts + 228 shell) | Sum of the three rows above |
| Layer schemas | 6 (`harness-declaration`, `doctor-report`, `progress`, `tool-cache`, `verify-result`, `routing-record`), schema set version 0.5.0 | `schemas/*.schema.json` |
| Tooling schema | 1 (`conformance/conformance-report.schema.json`, version 0.2.0) | `conformance/conformance-report.schema.json` |
| Schema examples | 6, one per layer schema, all updated to `schema_version: "0.5.0"` | `schemas/examples/*.example.json` |
| Third-party dependencies | 1 (`jsonschema`); otherwise Python 3.10+ stdlib, git 2.30+, POSIX shell | `.claude/harness.json`, `bin/harness`, `.github/workflows/gates.yml` |
| Conformance checks | 18 possible: exactly 9 static, 6 behavioural, 3 destructive | `conformance/checks.py` (`STATIC`, `BEHAVIORAL`, `destructive_sequence`) |
| Self-test fixtures / cases | 4 suite fixtures (clean v0.5 reference adapter + 3 sabotaged variants) plus lint fixture/zero-citation/truncated/forward+backslash G10 assertions, matrix-consistency positive/negative checks, satisfiability positive/negative checks, and schema/cross-document matrix/replay/skip/order/counts/doctor-attestation/empty-doctor-destination sabotage checks; clean fixture reports `16p/0f/0w/2s`; fails loudly without `jsonschema` | `conformance/selftest.py` |
| Reference adapter unit tests | 3 `unittest` cases | `conformance/reference-adapter/tests/test_calc.py` |
| Reference adapter | Emits v0.5.0 doctor/verify envelopes with machine attestation and cache identity; verdict-cache key includes a machine-attestation prefix | `conformance/reference-adapter/bin/harness`, `conformance/reference-adapter/.claude/harness.json` |
| Routing fixture | 22 records, 3 referenced verify-result documents; unchanged, immutable production evidence (`schema_version: "0.3.0"`) | `conformance/fixtures/finds-bug-run/` |
| Entry points | `bin/harness`, `schemas/validate.py`, `conformance/run.py`, `conformance/selftest.py`, `conformance/loglint.py`, `adoption/install-skills.sh`, `adoption/test-install-skills.sh` | Repository files |
| Build platforms | No compiled build. Python 3.10+ locally; CI uses Ubuntu with Python 3.12 | `.claude/harness.json`, `.github/workflows/gates.yml` |

### Baseline checks at `f8f1a65` (atlas generation)

| Command | Result |
| --- | --- |
| `bin/harness doctor` | `PASS` for `python3: 3.11.15 (require >=3.10)`, `git: 2.49.0 (require >=2.30)`, `jsonschema: 4.26.0`, `git-repo: present`, `state-dir: .agent writable` (exit 0) |
| `bin/harness verify` | `VERDICT: PASS [profile: full, attempt 1/3]`; evidence: `validate PASS | loglint-fixture PASS | selftest PASS` (exit 0) |
| `adoption/test-install-skills.sh` | `install-skills smoke: PASS (six valid modes, seven malformed marker states rejected)` (exit 0) |
| `uv run --quiet --with jsonschema python3 schemas/validate.py` | `OK` for all six schemas/examples (exit 0) |
| `uv run --quiet --with jsonschema python3 conformance/run.py --repo . --tiers static,behavioral` | `12 pass, 0 fail, 1 warn, 2 skip`; `VERDICT: CONFORMANT (with warnings)` (exit 0). `routing-grammar-target` PASSes on the fixture through declaration hints; the warn is the pre-existing `verify-replay-fast` no-cache warning; skips are `forbidden-untracked` (no forbidden paths declared) and `profile-separation` (no profiles declared) |
| `uv run --quiet --with jsonschema python3 conformance/loglint.py conformance/fixtures/finds-bug-run/routing.jsonl --evidence-dir conformance/fixtures/finds-bug-run` | `LOGLINT PASS (grammar 0.2): 22 records, brackets balanced; evidence refs: 3 of 3 unique resolved (12 citation(s); 2 gate citation(s))` (exit 0) |
| `python3 conformance/loglint.py ...` (system `python3`) | **Known host caveat:** plain system `python3` lacks `jsonschema`, so G8 fails loudly with `G8: jsonschema is not installed` violations (exit 1); running through `uv` or `bin/harness` succeeds |
| `python3 schemas/validate.py` / `python3 conformance/selftest.py` (system `python3`) | Same known host caveat: system `python3` lacks `jsonschema`; `selftest.py` fails loudly (exit 1) instead of skipping schema checks; both pass under the harness interpreter (`bin/harness verify` reports validate and selftest PASS) or `uv run --with jsonschema` |
| `uv run --quiet --with jsonschema python3 conformance/selftest.py` | `SELFTEST: PASS`; clean fixture `16p/0f/0w/2s`, three sabotages caught, loglint fixture/zero-citation/truncated/G10 checks pass, schema and matrix/doc sabotage checks pass |

---

## 2. Architectural Overview

### What the system solves

Tāniko is a **specification repository**, not an agent engine. It defines and tests a three-layer architecture that keeps coding agents honest and parallel work safe (`README.md`, `CONTRACTS.md`):

1. **Harness** — declared toolchain, `doctor` drift/health checks, platform-aware checks, sandbox boundaries, state persistence, observation cache, canonical instructions, hooks.
2. **Loop** — deterministic `verify` with ordered tiers, optional verification matrix (lanes × destinations), selection-aware caching, fail-fast bounded feedback, attempt budgets, self-identifying durable evidence, tamper isolation.
3. **Graph** — typed node interfaces, write-set-disjoint fan-out, bounded cycles with escalation, content assertions, adversarial verification gates, replayable routing logs with repository-relative paths.

The repository ships the **contracts**, the **evidence schemas**, a **conformance judge**, a **sequence grammar and lint**, an **adoption kit** and historical decision records. Adopters write their own project-specific adapters against the contracts; the suite judges them.

v0.5.0 landed from multi-scheme, multi-platform adoption evidence (`docs/RESOLUTIONS-0.5.0.md`). It adds the optional verification matrix (`verify.destinations`, `verify.lanes`, `verify.non_deterministic_stages`), resolved destination identity and canonical cache digests, doctor machine attestation, durable evidence/transcripts, `progress_invalid`, repository-relative routing scope paths, lint denominators/zero-citation warnings, expanded conformance and self-test coverage, and adoption guidance for managed `AGENTS.md` blocks, platform details and local preview/pin semantics. Commit `b0fb341` enforces these rules: shared canonical helpers in `conformance/canonical.py`, cross-document verify/doctor checks and a target-declared routing check in `conformance/checks.py`, grammar 0.2 with G10 and G8 digest/schema/replay checks in `conformance/loglint.py`, loud failures when `jsonschema` is missing, a v0.5 reference adapter, and an installer smoke test. Commit `31f28d3` ("Close remaining v0.5 review enforcement gaps") adds doctor-linked verify attestation/destination checks, skippable-tier/counts/order/prefix rules in `verify_doc_problems`, discrete-candidate OS satisfiability, stricter G8 duplicate-destination/stage-identity checks and G10 backslash/UNC/drive path rejection, extra selftest sabotage cases, and an attestation-prefixed reference verdict cache key. Commit `f8f1a65` ("Close doctor destination linkage bypass") closes the bypass where an empty doctor `resolved_destinations` skipped the comparison, normalises backslashes/UNC/tilde in `_safe_repo_path`, rejects `~`-prefixed G10 scope paths, and adds a selftest sabotage case for verify destinations absent from the doctor report.

### Architectural patterns present

| Pattern | Where it appears |
| --- | --- |
| Contract-first specification | `CONTRACTS.md` normative MUST clauses; each conformance check carries a `contract_ref` |
| Executable specification | `conformance/checks.py` turns contract clauses into checks with exit codes; `conformance/reference-adapter/` is specification-by-example |
| Schema + grammar split | JSON Schema validates each record (`schemas/*.schema.json`); `schemas/routing-log-grammar.md` and `conformance/loglint.py` enforce cross-record rules G1–G10 (grammar 0.2) |
| Single canonical helper implementation | `conformance/canonical.py` defines canonical JSON, SHA-256 digests, OS constraint matching/satisfiability, matrix stage parsing, non-deterministic denylist matching and flaky-rescue detection shared by conformance and lint |
| Self-conformance | The repository carries its own `.claude/harness.json`, `.claude/settings.json`, `AGENTS.md` and `bin/harness` |
| Ratchet | Incidents become mechanisms: rules enforced by mechanism rather than prose (`docs/HISTORY.md` §2–§3) |
| Pinned outside judge | Adopters clone Tāniko at a tag from `TANIKO_VERSION` into `../taniko`, outside the adopter sandbox (`adoption/README.md`, all adoption prompts) |
| Evidence provenance & durability | `mode` real/demo/stub, required v0.5+ `profile_tiers`, `cache.replayed`/selection/destination/machine digests recomputed canonically, `declaration.sha256`, `machine_attestation.digest`, `git_ref` SHA patterns, `failure_kind` enums, evidence copied into run-owned directory before cleanup |
| Matrix orthogonal to profile | A named profile selects tiers only; lane/destination selection is a separate runtime filter recorded in evidence and cache identity; conformance expands profile × lanes × destinations × selection and checks stage coverage |
| Fail-fast cost ordering | Ordered verify tiers in `.claude/harness.json`, `bin/harness`, reference adapter and destructive conformance checks |

### Major modules / layers

| Layer | Purpose | Key files |
| --- | --- | --- |
| Contracts | Normative Harness, Loop, Graph and cross-layer requirements, diagnosis rule, conformance checklist | `CONTRACTS.md` |
| Layer schemas | Six versioned JSON Schemas (0.5.0) and normative-in-spirit examples | `schemas/*.schema.json`, `schemas/examples/`, `schemas/SCHEMAS.md`, `schemas/validate.py` |
| Routing grammar | Sequence rules G1–G10 (grammar 0.2), reporting/advisory rules and denominator semantics | `schemas/routing-log-grammar.md`, `conformance/loglint.py` |
| Evidence layout | Informative on-disk run directory convention with durability and transcripts | `schemas/EVIDENCE-LAYOUT.md` |
| Canonical helpers | Shared canonical JSON/digest helpers, OS constraint matching/satisfiability (candidate-version search), stage parsing/denylist and flaky-rescue helper | `conformance/canonical.py` |
| Conformance suite | 9 static, 6 behavioural, 3 destructive checks with cross-document verify/doctor validation and target routing-log check; CLI and report schema 0.2.0 | `conformance/checks.py`, `conformance/canonical.py`, `conformance/run.py`, `conformance/conformance-report.schema.json`, `conformance/README.md` |
| Self-test | Proves the suite passes a v0.5 conforming adapter, catches sabotages, exercises lint reporting/G10/schema negative/cross-document matrix cases, and fails loudly without `jsonschema` | `conformance/selftest.py` |
| Reference adapter | Minimal conforming Python harness and toy app used as fixture; emits v0.5.0 envelopes with machine attestation and cache identity | `conformance/reference-adapter/` |
| Fixture | Immutable anonymised production routing log and three verify-results (unchanged in v0.5; still `schema_version: "0.3.0"`) | `conformance/fixtures/finds-bug-run/` |
| Repository self-harness | Declaration (0.5.0) with routing-log hints, shim, deny rules, canonical agent instructions | `.claude/harness.json`, `.claude/settings.json`, `bin/harness`, `AGENTS.md` |
| Adoption kit | Four phased prompts, five skills, POSIX installer with exact-own-line fail-closed marker validation, standalone installer smoke test, managed block and platform guidance | `adoption/README.md`, `adoption/prompts/`, `adoption/skills/`, `adoption/install-skills.sh`, `adoption/test-install-skills.sh`, `adoption/agents-block.md`, `adoption/platform-guidance.md` |
| CI and issue intake | Gate workflow and sanitised strain-finding issue form | `.github/workflows/gates.yml`, `.github/ISSUE_TEMPLATE/strain-finding.yml` |
| History and records | Decision record, glossary, v0.4 strain report/resolutions, v0.5 resolutions | `docs/HISTORY.md`, `docs/GLOSSARY.md`, `docs/STRAIN-REPORT.md`, `docs/RESOLUTIONS-0.4.0.md`, `docs/RESOLUTIONS-0.5.0.md` |

### Runtime flow

The repository has two main flows: the repository's own gate and an adopter's implementation/conformance loop.

```mermaid
flowchart TD
    A[Agent or developer session] --> B[bin/harness doctor]
    B -->|exit 0, declaration hash recorded| C[Work on docs/adoption/README or record]
    C --> D[bin/harness verify]
    D --> E[Tier 1: validate<br/>schemas/validate.py]
    E -->|pass| F[Tier 2: loglint-fixture<br/>conformance/loglint.py + fixture]
    F -->|pass| G[Tier 3: selftest<br/>conformance/selftest.py]
    G -->|pass| H[VERDICT: PASS with stage evidence]
    E -->|fail| I[Stop fail-fast; bounded feedback]
    F -->|fail| I
    G -->|fail| I

    J[Adopter repo with TANIKO_VERSION] --> K[Clone Tāniko tag outside sandbox<br/>../taniko]
    K --> L[Prompt 1: harness + loop]
    L --> M[Prompt 2a: graph foundations]
    M --> N[Prompt 2b: graph gates + cleanup]
    N --> O[Prompt 3: first real run]
    L --> P[conformance/run.py --tiers static,behavioral]
    N --> Q[loglint.py routing.jsonl --evidence-dir run]
    O --> R[Human validates evidence and lands result]
```

**Primary runtime flow (repository gates):** `AGENTS.md` requires `bin/harness doctor` before work and treats `bin/harness verify` printing `VERDICT: PASS` as completion evidence. `bin/harness` reads `.claude/harness.json` for the declaration hash and doctor toolchain, mirrors the ordered tiers, runs them fail-fast, writes attempt state to `.agent/attempts.json`, and emits a `verify-result`-shaped envelope with `schema_version: "0.5.0"` and `mode: "real"` (`bin/harness` lines 30–44, 78–208).

**Primary adopter flow:** read `CONTRACTS.md` and `conformance/README.md`, execute the four prompts in order, judge each phase with `conformance/run.py` and `loglint.py`, and report friction as strain notes (`adoption/README.md`, `adoption/prompts/*.md`).

### Transitional architecture

- v0.5.0 is landed on `feature/v0.5-spec`; `README.md` declares v0.5.0 current and says the next revision waits for new real-world adoption evidence. Commit `b0fb341` ("Enforce v0.5 matrix, digest, and replay checks") hardens the v0.5 contract: canonical digest recomputation, cross-document verify/doctor checks, target routing-log validation with declaration hints, grammar 0.2 (G1–G10), loud failures on missing `jsonschema`, v0.5 reference-adapter envelopes, and `adoption/test-install-skills.sh`. Commit `31f28d3` ("Close remaining v0.5 review enforcement gaps") tightens verify/doctor cross-document checks (doctor report linkage, skippable-tier/order/prefix/counts rules), makes OS satisfiability a discrete candidate-version search, adds G8 duplicate-destination/stage-identity checks and G10 backslash/UNC/drive rejection, expands selftest sabotage cases, and keys the reference cache by machine-attestation prefix. Commit `f8f1a65` ("Close doctor destination linkage bypass") makes doctor destination linkage unconditional when verify has `resolved_destinations` (even if the doctor report resolved none), normalises backslashes/UNC/tilde in routing hint path safety, rejects `~`-prefixed G10 scope paths, and adds the matching selftest sabotage case.
- The fixture `conformance/fixtures/finds-bug-run/` remains immutable production evidence and still carries `schema_version: "0.3.0"`; the layer schemas are 0.5.0 and preserve legacy stage/document handling (`canonical.is_legacy_schema_version` covers 0.1.0–0.4.0). The reference adapter now emits `schema_version: "0.5.0"` in its declaration, doctor report and verify result, including `machine_attestation` and `cache.machine_attestation_digest`.
- The repository's own `.claude/harness.json` and `bin/harness` envelopes use `schema_version: "0.5.0"`; the declaration includes `conformance.routing_log` and `conformance.routing_evidence_dir` pointing at the fixture so `routing-grammar-target` validates the target fixture. `bin/harness` does not declare lanes/destinations, so it is a legacy single-target declaration (`matrix-consistent` reports "legacy single-target declaration: one implicit lane, bare stage ids").
- Historical records (`docs/HISTORY.md`, `docs/STRAIN-REPORT.md`, `docs/RESOLUTIONS-0.4.0.md`) remain unchanged, and the fixture is unchanged. `docs/RESOLUTIONS-0.5.0.md` and `CONTRACTS.md` were updated in `b0fb341` to document the enforced v0.5 rules (canonical digests, declared-together lanes/destinations, replay prohibitions, G10, target routing check), and `docs/RESOLUTIONS-0.5.0.md` was updated again in `31f28d3` with a protected-path governance note and clarifications on conformance vs loglint digest recomputation.
- Deferred to a later version: escalation-report and verifier-failure-report schemas (deferred to v0.6), test-author attribution, per-node cost fields, runner cost-cap plan budgets, provenance-in-failure linting, per-product template adapters, plan-file topology and graph topology (engine-owned) (`docs/RESOLUTIONS-0.5.0.md`).

---

## 3. Build, Configuration & Environments

### Build targets / modules

No compiled build, package manager manifest or installer build step exists. The repository is executed directly with Python 3.10+ and POSIX shell:

| Module / artifact | Invocation |
| --- | --- |
| Repository harness | `bin/harness doctor [--json]`, `bin/harness verify [--json]`, `bin/harness tier-validate`, `bin/harness tier-loglint-fixture`, `bin/harness tier-selftest` |
| Schema validator | `python3 schemas/validate.py` |
| Conformance suite | `python3 conformance/run.py --repo <path> [--declaration .claude/harness.json] [--tiers static,behavioral,destructive] [--json]` |
| Conformance self-test | `python3 conformance/selftest.py` |
| Routing-log lint | `python3 conformance/loglint.py <routing.jsonl> [--evidence-dir <run-dir>] [--schema-dir <dir>]` (grammar 0.2; requires `jsonschema` when validating evidence) |
| Adoption installer | `adoption/install-skills.sh --tool claude|copilot|codex|opencode|cursor|all [--target DIR] [--user]` |
| Installer smoke test | `adoption/test-install-skills.sh` (six valid modes + seven malformed marker states) |

### Environment selection mechanism

There are no application environments (dev/test/staging/prod). Selection is per repository path and explicit CLI flags:

1. `.claude/harness.json` is the committed declaration of toolchain, sandbox, state directory, verify tiers, optional matrix, and commands.
2. `bin/harness` resolves `ROOT` as its parent repository and always reads `.claude/harness.json`.
3. `conformance/run.py` requires `--repo` and defaults `--declaration` to `.claude/harness.json`; `--tiers` defaults to `static,behavioral`.
4. `loglint.py` defaults `--schema-dir` to `schemas/` relative to itself.
5. Adopters pass `--repo .` or clone Tāniko to `../taniko`; they choose the repo target with `--target` in the installer.

### Configuration resolution order

| Configuration | Authority / precedence |
| --- | --- |
| Toolchain and verify commands | `.claude/harness.json` (`toolchain`, `commands`, `verify.tiers`); `bin/harness` keeps a mirrored `TIERS` list and treats the declaration as the external authority (`bin/harness` lines 34–42) |
| Verification matrix | `verify.destinations` and `verify.lanes` must be declared together; each declared destination must be referenced by a lane; OS constraints must be one valid form (`latest`, one exact version, or one or more comparators; no bare+comparator mixing); optional `verify.non_deterministic_stages` is a denylist (exact stage id or tier id match, union, no precedence); legacy declarations without lanes declare no destinations and keep bare stage ids (including non-slug ids) |
| Profiles vs selection | `verify.profiles` selects tiers only (`full` reserved, always all tiers in order); lane/destination selection is a separate runtime filter recorded in `verify-result.selection` and cache keys; conformance expands profile × lanes × destinations × selection and validates resulting stage coverage |
| Conformance routing hints | `.claude/harness.json` `conformance.routing_log` and optional `conformance.routing_evidence_dir` point `routing-grammar-target` at a target repository's routing log/evidence; absent hints SKIP the target check instead of validating a suite-owned fixture; `_safe_repo_path` normalises backslashes and rejects absolute/UNC/tilde/drive/`..` paths |
| Sandbox boundary | `.claude/harness.json` `sandbox.writable`, `read_only`, `forbidden`, `protected`; `.claude/settings.json` deny rules mirror protected globs |
| State location | `.claude/harness.json` `state.dir` (`.agent`); gitignored by `.gitignore` |
| Machine-specific values | Declaration `machine_facts` keys interpolated as `${machine.<key>}` at runtime; no machine facts are declared in this repository's declaration |
| Required vs adapter sections | Declaration requires `schema_version`, `toolchain`, `sandbox`, `verify`, `commands`; adapter-specific sections (`lint`, `graph`, `sources`, `workspace`) belong in adapter config files, and the declaration schema rejects unknown top-level fields (`CONTRACTS.md`, `adoption/platform-guidance.md`) |
| Schema version | Each schema `$id` (`urn:taniko:schema:<name>:0.5.0`); instance documents carry `schema_version`; `schemas/SCHEMAS.md` deliberately avoids repeating the version in prose |
| CLI flags | `--json` selects machine-readable envelopes (`commands.json_flag`); `--no-cache` is declared by adopters that implement verdict caching (this repo omits it because `bin/harness` has no cache) |

### Dev/Test/Staging/Prod differences

None in the repository runtime. Local execution uses an environment-supplied `python3` and `jsonschema`; `bin/harness`'s shebang (`#!/usr/bin/env -S uv run --quiet --script`) with inline PEP 723 metadata supplies `jsonschema` when `uv` is present (`bin/harness` lines 1–5). CI runs the same scripts on `ubuntu-latest` with Python 3.12 and `pip install jsonschema` (`.github/workflows/gates.yml` lines 9–27). On the atlas generation host, plain `python3` lacks `jsonschema` while `bin/harness` supplies 4.26.0 through `uv`; `conformance/loglint.py` G8, `conformance/selftest.py` and `routing-grammar-target` now fail loudly without it, so the conformance, lint and selftest baselines were run through `uv run --quiet --with jsonschema ...` or `bin/harness`.

### Feature flags

No feature flags. The mode-like seams are schema fields and declaration options: `verify-result.mode` (`real` | `demo` | `stub`), declared `verify.profiles`, optional `verify.destinations`/`verify.lanes`/`verify.non_deterministic_stages`, optional `conformance.probe_file`/`routing_log`/`routing_evidence_dir`, and optional `commands.no_cache_flag`.

### Required secrets / variables (names only)

No secrets or environment variables are required by repository tooling. `adoption/install-skills.sh --user` uses `HOME` to resolve `~/.claude/skills`. Adopters set `TANIKO_VERSION` as a file at their repository root (not an environment variable) and pass a Tāniko remote URL when cloning. Strain issue reports require removal of private names, internal paths, source excerpts and confidential data (`.github/ISSUE_TEMPLATE/strain-finding.yml`).

### Local build / run / test commands

```bash
bin/harness doctor
bin/harness verify
python3 schemas/validate.py
python3 conformance/selftest.py
python3 conformance/loglint.py conformance/fixtures/finds-bug-run/routing.jsonl \
  --evidence-dir conformance/fixtures/finds-bug-run
python3 conformance/run.py --repo . --tiers static,behavioral
adoption/test-install-skills.sh
```

Requirements: Python 3.10+, `jsonschema`, git 2.30+. On hosts where system `python3` lacks `jsonschema`, use `bin/harness` (via `uv`) or `uv run --with jsonschema ...`; lint G8 and selftest fail loudly without it.

---

## 4. Security & Identity

| Concern | Implementation | Evidence |
| --- | --- | --- |
| Authentication providers | N/A — no service, login or token flow in this repository | Repository scan |
| Authorization model | Agent-CLI permission layer denies Write/Edit on gate paths; harness declaration declares sandbox globs; conformance checks declaration protection and textual deny-rule coverage | `.claude/settings.json`, `.claude/harness.json` `sandbox`, `conformance/checks.py` `check_declaration_protected`, `check_tamper_rules`, `check_state_gitignored` |
| Protected paths (repo) | `.claude/**`, `schemas/*.schema.json`, `conformance/**`, `.github/**` | `.claude/harness.json`, `.claude/settings.json`, `AGENTS.md` |
| Writable paths (repo) | `docs/**`, `adoption/**`, `README.md` | `.claude/harness.json` |
| Forbidden paths (repo) | None declared; conformance `forbidden-untracked` SKIPs when absent | `.claude/harness.json`, `conformance/checks.py` `check_forbidden_untracked` |
| Token storage / refresh | N/A | — |
| Secret handling | No secrets in repository. Doctor reports avoid personal machine-fact values and include only key/status/source; issue template requires redaction; `AGENTS.md` forbids origin-project identifiers | `schemas/SCHEMAS.md`, `schemas/doctor-report.schema.json`, `.github/ISSUE_TEMPLATE/strain-finding.yml`, `AGENTS.md` |
| Transport security | N/A (local files and git only; GitHub Actions/issue template hosted externally) | — |
| State isolation | Session state in `.agent/`, gitignored, never committed; runtime attempt counter stored in `.agent/attempts.json` | `.gitignore`, `.claude/harness.json`, `bin/harness` lines 159–170 |
| Evidence durability | Cited verify-results, result bundles, logs, progress records and runner transcripts are copied into a run-owned evidence directory before worktree/runner cleanup; cited paths must resolve after cleanup | `CONTRACTS.md` §2 Evidence durability, `schemas/EVIDENCE-LAYOUT.md` lines 29–37 |
| Machine attestation | Doctor computes `machine_attestation.digest` as canonical-JSON sha256 over `{declaration_sha256, machine_facts, resolved_destinations, toolchain}`; conformance recomputes it (and declaration hash, destination identity digests, OS constraints) rather than trusting an on-disk report; verify-results copy it into cache identity | `conformance/canonical.py`, `conformance/checks.py` `check_doctor_report_valid`/`verify_doc_problems`, `schemas/SCHEMAS.md`, `schemas/doctor-report.schema.json`, `schemas/verify-result.schema.json` |

### Security-sensitive hotspots

- **Tamper isolation is declared, only textually cross-checked.** `conformance/README.md` "Honest limits" states actual enforcement lives in the agent CLI permission layer; `check_tamper_rules` is a best-effort textual check against `.claude/settings.json`.
- **Destructive check writes the probe file.** `destructive_sequence` in `conformance/checks.py` appends invalid code to `conformance.probe_file`, runs verify, then restores bytes in `finally`; it refuses dirty trees and probe files outside `sandbox.writable`.
- **Anti-fabrication lint and digest enforcement.** `loglint.py` G8 resolves every `verify_ref` under `<evidence-dir>/verify-results/`, validates the document against `verify-result.schema.json` (failing loudly if `jsonschema` is missing), rejects duplicate resolved destination ids, recomputes `identity_digest`, `selection_digest` and `destination_digest`, checks matrix stage lane/destination fields match the stage id, rejects flaky-rescued replays, requires `started_at` within the run window ±300 s, and counts only valid documents as resolved. Lint reports checked/resolved denominators and warns when gate activity cites zero evidence.
- **Repository-relative scope paths.** Grammar G10 normalises backslashes to slashes and rejects absolute paths, UNC/prefixed paths, `~`-prefixed paths, drive-letter paths and `..` segments in `scope.reads`/`scope.writes`; routing-record schema no longer pattern-enforces it so legacy logs remain valid. `_safe_repo_path` applies the same backslash/UNC/tilde/drive/`..` normalisation and rejection to declaration routing hints.
- **Doctor-to-verify identity linkage.** Conformance stores the doctor JSON report in `Target.runs["doctor_report"]`; `verify_doc_problems` compares verify `cache.machine_attestation_digest` with doctor `machine_attestation.digest` and, whenever verify carries `resolved_destinations`, requires every verify destination to exist in the doctor report and match its `identity_digest` — even when the doctor report's `resolved_destinations` is empty/absent. `check_verify_runs`, `check_verify_replay` and `check_profile_separation` pass the doctor report into the helper.
- **Immutability rules.** `AGENTS.md` declares `conformance/fixtures/finds-bug-run/` immutable anonymised production evidence and freezes schema/check changes pending real-world strain evidence. v0.5, `b0fb341`, `31f28d3` and `f8f1a65` left that fixture and historical records (`HISTORY.md`, `STRAIN-REPORT.md`, `RESOLUTIONS-0.4.0.md`) untouched; `docs/RESOLUTIONS-0.5.0.md` records explicit operator approval for protected-path edits in the revision (`docs/RESOLUTIONS-0.5.0.md`).
- **Managed-block fail-closed handling.** `adoption/agents-block.md` requires failing closed on orphan, reversed, duplicate or non-exact-line markers; `adoption/install-skills.sh` validates skills-index markers with exact-own-line matching (stripping trailing CR for comparison), detects inline markers, and exits 2 before modifying `AGENTS.md` or copying skill files when malformed. `adoption/test-install-skills.sh` smoke-tests the six valid modes and seven malformed marker states.
- **Strain findings are sanitised.** Issue form requires a confidentiality checkbox and forbids private consumer names, internal paths, source excerpts and confidential data.

---

## 5. Networking & External Integrations

No runtime networking exists. The repository is local scripts, schemas, Markdown and git history. Tooling integrations:

| Integration | Purpose | Authentication | Client / mechanism | Endpoints / target | Consuming components |
| --- | --- | --- | --- | --- | --- |
| Git / GitHub | Hosting, CI triggers, issue intake, tag pinning | Repository owner credentials outside this repo; no credentials consumed by scripts | `git` CLI, GitHub Actions, GitHub issue forms | `github.com` repository and Actions runners (no URL hardcoded in scripts) | `.github/workflows/gates.yml`, `.github/ISSUE_TEMPLATE/strain-finding.yml`, `bin/harness` tree hash, installer/git clone instructions |
| `uv` | Supplies `jsonschema` to `bin/harness` via inline script metadata and lets local conformance run without system-package install | None | Shebang `uv run --quiet --script` | Local package index / installed environment | `bin/harness` |
| `jsonschema` PyPI package | Draft 2020-12 schema validation (required; lint G8, selftest and target routing check fail loudly without it) | None | Python library | Local Python environment; CI `pip install jsonschema` | `schemas/validate.py`, `conformance/checks.py`, `conformance/loglint.py`, `conformance/selftest.py`, `bin/harness` tier validation |
| Agent CLI skill directories | Install five adoption skills | None | POSIX `cp`, `awk`, `sed` in `adoption/install-skills.sh` | `.claude/skills/`, `.github/skills/`, `.agents/skills/`, `.cursor/rules/`, `AGENTS.md`, or `~/.claude/skills` | Adopting repositories, `adoption/README.md` |
| Adopter's pinned Tāniko clone | Read-only judge outside adopter sandbox | Adopter's git clone auth (outside repo) | `git clone --depth 1 --branch "$(cat TANIKO_VERSION)"` | `../taniko` relative to adopter repo | `adoption/README.md`, all four adoption prompts |
| Local preview cache | Exercise a pin before a public release exists | Operator-controlled | Content-addressed cache with recorded sha256; doctor reports pinned provenance | Operator-local cache (no unpublished URL required) | `adoption/README.md`, glossary *Pin and local preview* |

### Service–environment mapping

| Service / tool | Local dev | CI |
| --- | --- | --- |
| Python | Host Python 3.10+; `bin/harness` uses `uv` if available | Ubuntu latest, Python 3.12 via `actions/setup-python@v5` |
| `jsonschema` | Supplied by `uv` inline dependency or pip | Installed with `pip install jsonschema` |
| Git | Host git 2.30+ with repository history | `actions/checkout@v4` |
| Agent CLI deny rules | `.claude/settings.json` in developer's agent session | Static conformance checks inspect files; enforcement cannot be exercised from CI |

---

## 6. Component Catalog

| Type | Role | Responsibility | Collaborators | File |
| --- | --- | --- | --- | --- |
| Contract document | Normative specification | Defines Harness, Loop, Graph clauses, matrix/selection, evidence durability, cross-layer coupling, diagnosis rule and conformance checklist | Read by adopters, prompts, skills, `conformance/checks.py` references | `CONTRACTS.md` |
| Repository instructions | Canonical rules file | Requires doctor before work, verify as completion gate, names protected paths and frozen schema policy | Read by agents; mirrors `.claude/harness.json` protected globs | `AGENTS.md` |
| Harness declaration | Committed config | Declares Python/git toolchain, sandbox writable/protected globs, `.agent` state dir, three verify tiers and budgets (legacy single-target; schema_version 0.5.0); declares `conformance.routing_log` and `routing_evidence_dir` pointing at the production fixture | Read by `bin/harness`, `conformance/run.py`, checked by conformance; hints consumed by `routing-grammar-target` | `.claude/harness.json` |
| Agent deny rules | Permission config | Deny Write/Edit to all protected globs | Enforced by agent CLI; textually cross-checked by conformance | `.claude/settings.json` |
| Harness shim | CLI entry point | Implements `doctor`, `verify`, `tier-*`; hashes tree content; runs tiers fail-fast; emits schema-shaped 0.5.0 envelopes; tracks attempts | Reads `.claude/harness.json`; invokes `schemas/validate.py`, `conformance/loglint.py`, `conformance/selftest.py` | `bin/harness` |
| Schema validator | CLI / validation script | Checks six schemas against Draft 2020-12 and each example against its schema; prints `OK` or errors | Reads `schemas/*.schema.json`, `schemas/examples/` | `schemas/validate.py` |
| Layer schemas | Data contracts (0.5.0) | Define `harness-declaration` (matrix fields declared together, tightened OS constraint, non-deterministic denylist, conformance routing hints), `doctor-report` (canonical attestation/resolved destinations), `progress`, `tool-cache`, `verify-result` (matching matrix stage identity, required v0.5+ `profile_tiers`, selection/resolved destinations/canonical cache digests, replay prohibitions), `routing-record` (`progress_invalid`, G10-time relative path guidance) | Validated by `validate.py`, `checks.py`, `loglint.py`, `bin/harness` envelopes | `schemas/*.schema.json` |
| Schema examples | Normative-in-spirit samples | Show an iOS matrix declaration with lanes/destinations/non-deterministic stage, plus 0.5.0 runtime examples with recomputed canonical digests | Validated by `schemas/validate.py`; used by selftest negative and cross-document sabotage cases | `schemas/examples/*.example.json` |
| Schema guide | Documentation | Explains schema relationships, design decisions, canonical serialization/digest definitions, versioning, validation, non-coverage and 0.5.0 changelog | Links `CONTRACTS.md`, `GLOSSARY.md`, `RESOLUTIONS-0.5.0.md` | `schemas/SCHEMAS.md` |
| Routing grammar | Sequence specification (version 0.2) | Defines G1–G10 (G8 validates/digest-checks cited evidence and rejects flaky-rescued replay; G10 enforces repository-relative scope paths), denominator/zero-citation reporting and advisory rules | Enforced by `conformance/loglint.py`; referenced by adoption prompts (2a says G1–G10) | `schemas/routing-log-grammar.md` |
| Evidence layout | Informative layout doc | Describes `<state-dir>/graph/<run-id>/` structure including node transcripts, `verifier/` directory and evidence durability before cleanup | Referenced by `CONTRACTS.md`, routing grammar and adoption prompts | `schemas/EVIDENCE-LAYOUT.md` |
| Canonical helpers | Shared Python module | `canonical_json`, `sha256_canonical`, `destination_identity_digest`, `selection_digest`, `destination_digest`, `machine_attestation_digest`/payload, OS constraint matching and satisfiability (discrete candidate-version search around bounds so contradictory constraints like `>27.0 =27.0`, `=27.0 =28.0`, `>27.0 <27.0.1` are rejected), matrix stage parsing, non-deterministic denylist matcher and `flaky_rescued`; single implementation shared by checks and lint | Imported by `conformance/checks.py`, `conformance/loglint.py`, `conformance/selftest.py`; mirrors rules documented in `schemas/SCHEMAS.md` | `conformance/canonical.py` |
| Conformance library | Python module | Defines `Result` (layer includes `graph`), `Target` (with `runs["doctor_report"]` memo), exactly 9 static checks (including stronger matrix consistency and `routing-grammar-target` via declaration hints with `_safe_repo_path` backslash/UNC/tilde/drive/`..` rejection), 6 behavioural checks and `destructive_sequence`; `verify_doc_problems(declaration, doc, expected_profile, doctor_report)` performs cross-document matrix/profile/selection/stage expansion/coverage/order/prefix/verdict/skippable-tier/counts/resolved-destination/canonical-digest/replay checks and doctor-report attestation/destination linkage (every verify destination must exist in the doctor report even when doctor resolved none); memoises command runs | Invoked by `conformance/run.py` and `conformance/selftest.py`; imports `canonical.py` | `conformance/checks.py` |
| Conformance CLI | CLI entry point | Parses repo/declaration/tier flags; runs checks; prints text or JSON conforming to conformance-report schema 0.2.0; exits 0/1/2 | Calls `checks.run_all`; imports `checks.py` | `conformance/run.py` |
| Conformance report schema | Tooling schema (0.2.0) | Validates `--json` conformance reports; adds `graph` to check `layer` enum | Used by `run.py` output contract and `selftest.py` | `conformance/conformance-report.schema.json` |
| Self-test | Test runner / fixture builder | Copies reference adapter to temp git repos, creates 3 sabotaged variants, runs suite with all tiers, validates clean JSON report, tests loglint denominators/zero-citation/truncation/G10 (forward and backslash traversal), matrix-consistency positive/negative, satisfiability positive/negative (`>27.0 =27.0`, `=27.0 =28.0`, `>27.0 <27.0.1`, `>=28.0 <27.0` rejected; valid constraints accepted), schema negatives and cross-document sabotage (filtered-as-full, mismatched lane, fake digests, stale point-release digest, non-deterministic/flaky replay, skipped non-skippable tier, out-of-order pass, non-prefix fail/error, fake verify machine attestation digest, verify destinations absent from a doctor report that resolved none, `tests_run=0` pass) with doctor report passed into helper checks; fails loudly without `jsonschema` | Invokes `conformance/run.py`, `loglint.py` and `checks.verify_doc_problems`; uses `conformance/reference-adapter/` and `canonical.py` | `conformance/selftest.py` |
| Reference adapter harness | Specification-by-example CLI (~255 lines) | Implements doctor, full/quick verify, tree-content verdict cache with profile key plus machine-attestation prefix (`{tree_hash}-{profile}-{attestation[:16]}.json`), bounded feedback, error-vs-fail, and v0.5.0 schema envelopes including `machine_attestation.digest`, `profile_tiers`, `mode`, and `cache.machine_attestation_digest` | Runs `src/calc.py` compile tier and `tests/test_calc.py`; reads its own `.claude/harness.json` | `conformance/reference-adapter/bin/harness` |
| Reference adapter declaration | Declared harness config (`schema_version: 0.5.0`) | Declares static/unit tiers, quick profile, probe file `src/calc.py`, sandbox writable/protected | Read by reference harness and conformance suite | `conformance/reference-adapter/.claude/harness.json` |
| Reference adapter sample code | Toy subject | `add` and `divide` functions used as probe target | Verified by tier static and unit | `conformance/reference-adapter/src/calc.py` |
| Reference adapter unit tests | 3 `unittest` cases | Test `add`, `divide`, division-by-zero | Run by reference harness unit tier | `conformance/reference-adapter/tests/test_calc.py` |
| Reference adapter instructions | Canonical rules file | Echoes verify completion rule and protected `.claude/`, `bin/`, `tests/` | Read by agent sessions in fixture | `conformance/reference-adapter/AGENTS.md` |
| Production fixture | Immutable test data (`schema_version: "0.3.0"`) | 22-line routing log of a two-node fan-out where a verifier found a bug, plus 3 verify-results; unchanged in v0.5, `b0fb341`, `31f28d3` and `f8f1a65` | Linted by `conformance/loglint.py` and conformance `routing-grammar-target` (via repository declaration hints); used by repo harness `loglint-fixture` tier and CI | `conformance/fixtures/finds-bug-run/` |
| Routing-log lint | CLI / library (grammar 0.2) | Parses JSONL, validates records/schemas and G1–G10; G8 validates schema, rejects duplicate resolved destination ids, recomputes digests, checks matrix stage lane/destination equality with id, rejects flaky-rescued replay, counts only valid docs and fails loudly without `jsonschema`; G10 normalises backslashes and rejects absolute/UNC/tilde/drive/`..` scope paths; reports denominators and warns on zero-citation gate activity | Reads routing log, optional evidence dir and `schemas/verify-result.schema.json`; imports `canonical.py` | `conformance/loglint.py` |
| Conformance README | Usage guide | Explains tiers (stronger matrix consistency, target routing log check, cross-document doctor/verify checks), statuses, ~300-line v0.5 reference adapter, expanded self-test, honest limits | Referenced by prompts and adopters | `conformance/README.md` |
| Adoption README | Adoption guide | Explains model, pinned outside clone, local preview/pin semantics, prompt sequence, skills, installer fail-closed markers (orphan/reversed/duplicate/inline), `test-install-skills.sh` smoke test, guidance links, cost expectations, strain notes | Links prompts, skills, `agents-block.md`, `platform-guidance.md`, `CONTRACTS.md`, schemas, history | `adoption/README.md` |
| Managed `AGENTS.md` block | Adoption guidance | Canonical generic operating rules block with `taniko-managed-start`/`end` markers, idempotent merge contract, fail-closed malformed-marker handling, separation from skills markers | Copy-paste guidance for adopters; complementary to `install-skills.sh` | `adoption/agents-block.md` |
| Platform guidance | Adoption guidance | Dispositions/guidance for macOS UI automation prerequisites, test-only dependency checks, Xcode lifecycle, derived-data ownership and optional configuration sections | Referenced by issue dispositions in `docs/RESOLUTIONS-0.5.0.md` | `adoption/platform-guidance.md` |
| Adoption prompts | Phased agent procedures | Four prompts: harness+loop, graph foundations, graph gates, first real run; each phase ends with gate output and stop | Reference contracts/schemas/suite at `../taniko`; invoke skills; require strain notes | `adoption/prompts/1-implement-harness-and-loop.md`, `2a-graph-foundations.md`, `2b-graph-gates.md`, `3-first-real-run.md` |
| Adoption skills | Task-shaped instructions | Five review/build rituals with YAML frontmatter and incident-derived rules | Installed by `install-skills.sh`; consulted by prompts | `adoption/skills/*/SKILL.md` |
| Skill installer | POSIX shell CLI | Installs five skills for claude/copilot/codex/opencode/cursor/all; validates skills-index markers fail-closed with exact-own-line matching (detects orphan/reversed/duplicate/inline, strips trailing CR for comparison) before modifying `AGENTS.md` or copying skill files; idempotently updates `AGENTS.md` marker block; validates args | Reads `adoption/skills/`; writes target skill dirs; smoke-tested in CI and `test-install-skills.sh` | `adoption/install-skills.sh` |
| Installer smoke test | Bash test script | Tests six valid install modes (run twice, exact file counts 5/5/6/6/5/21) and seven malformed marker states (orphan begin/end, reversed, duplicate begin/end, inline begin/end), asserting failure, unchanged `AGENTS.md` checksum and no `.agents` skill files | Invokes `adoption/install-skills.sh` in temp directories | `adoption/test-install-skills.sh` |
| CI workflow | GitHub Actions workflow | Runs three gates, doc-title guard, repo harness front door, installer smoke test across six modes | Invokes validators, selftest, loglint, `bin/harness verify`, installer | `.github/workflows/gates.yml` |
| Issue template | GitHub issue form | Collects sanitised strain finding with required confidentiality confirmation | Feeds next-revision evidence | `.github/ISSUE_TEMPLATE/strain-finding.yml` |
| History | Decision record (historical, unchanged by v0.5) | Records codebase origins, principles, 18 lessons, measured baselines, backlog, v0.5 docket, current state | Linked from README and docs | `docs/HISTORY.md` |
| Glossary | Terminology reference | Defines every specialised term; adds destination, lane, matrix, selection, non-deterministic stage, managed block, pin/local preview; states Tāniko spelling rule | Linked from README, contracts, schemas, docs | `docs/GLOSSARY.md` |
| Strain report | Historical record (immutable, unchanged by v0.5) | Maps v0.1.0 schemas against first real harness; buckets gaps, adapter details, shortfalls | Precedes v0.2.0 changes | `docs/STRAIN-REPORT.md` |
| v0.4.0 resolutions | Historical record (immutable, unchanged by v0.5) | Disposes of 11 graph-build strain findings: schema changes, grammar artifact, advisories, deferrals | Precedes v0.4.0 release | `docs/RESOLUTIONS-0.4.0.md` |
| v0.5.0 resolutions | Historical record of v0.5 formation (updated in `b0fb341`, `31f28d3`) | Disposes issues #2–#15 and every History §6–§7 candidate/backlog item; records frozen v0.5 interface decisions including declared-together lanes/destinations, canonical digests, replay prohibitions, G10, target routing check, deferrals and umbrella closure; governance note records explicit operator approval for protected-path edits (`schemas/*.schema.json`, `conformance/**`, `.claude/harness.json`) and clarifies conformance recomputes all digests + ties verify identity to doctor report while loglint recomputes identity/selection/destination digests on cited evidence | Records why v0.5.0 schemas/contracts/adoption guidance look as they do | `docs/RESOLUTIONS-0.5.0.md` |

---

## 7. Data Model & UI Hierarchy

### Data model

The six layer schemas (set version 0.5.0) form the evidence data model. `harness-declaration` is committed; the other five are runtime documents in the gitignored state directory. `conformance-report` is tooling-owned output (0.2.0).

```mermaid
erDiagram
    HARNESS_DECLARATION ||--o{ DOCTOR_REPORT : "verified by (sha256)"
    HARNESS_DECLARATION ||--o{ VERIFY_RESULT : "governs tiers/profiles/matrix"
    HARNESS_DECLARATION ||--|| TOOL_CACHE : "state.dir location"
    HARNESS_DECLARATION ||--|| PROGRESS : "state.dir location"
    HARNESS_DECLARATION ||--o{ ROUTING_RECORD : "graph run events"
    HARNESS_DECLARATION ||--o{ DESTINATION : "declares"
    HARNESS_DECLARATION ||--o{ LANE : "declares"

    HARNESS_DECLARATION {
        string schema_version
        array toolchain
        object sandbox
        object state
        object verify
        object commands
        object conformance
        array machine_facts
        object hooks
    }
    DESTINATION {
        slug id
        slug platform
        string device
        string arch
        string os_constraint
    }
    LANE {
        slug id
        string description
        array tiers
        array destinations
    }
    DOCTOR_REPORT {
        string schema_version
        string generated_at
        string status
        object declaration
        array checks
        array machine_facts
        string summary
        array resolved_destinations
        object machine_attestation
    }
    PROGRESS {
        string schema_version
        string session_id
        string run_id
        string node_id
        object task
        array items
        array decisions
        array learned
        object last_checkpoint
    }
    TOOL_CACHE {
        string schema_version
        object entries
        object stats
    }
    VERIFY_RESULT {
        string schema_version
        string id
        string verdict
        string profile
        array stages
        string failed_stage
        object feedback
        object cache
        object attempt
        string mode
        array profile_tiers
        object selection
        array resolved_destinations
    }
    ROUTING_RECORD {
        string schema_version
        string run_id
        int seq
        string at
        object node
        string event
        object decision
        object scope
        object attempt
        object checkpoint
        string verify_ref
        string failure_kind
    }
    CONFORMANCE_REPORT {
        string schema_version
        string target
        array tiers_run
        object summary
        array checks
    }
    VERIFY_RESULT ||--o{ ROUTING_RECORD : "verify_ref resolves to id"
    VERIFY_RESULT ||--o{ PROGRESS : "items.evidence_ref"
```

Key schema constraints and relationships:

| Entity | Required core fields | Notable constraints / semantics | File |
| --- | --- | --- | --- |
| `HarnessDeclaration` | `schema_version`, `toolchain`, `sandbox`, `verify`, `commands` | `additionalProperties: false`; `commands.doctor`/`verify` argv arrays; `verify.profiles` forbids `full` and selects tiers only; `verify.tiers` min 1 ordered with cost classes static/build/unit/integration/ui/expensive; `verify.budgets.max_attempts_total` required; sandbox precedence `protected > forbidden > read_only > writable`. Optional matrix: `verify.destinations` (required `id` slug, `platform` slug, `os` = `latest`, one exact version, or one or more comparators `<=/>=/</>/=`; bare version mixed with comparators rejected; optional `device`, `arch`) and `verify.lanes` (required `id`, `tiers`, `destinations`; optional `description`); lanes and destinations must be declared together (`allOf` in both directions); conformance checks unique tier/lane/destination ids, known references, every destination used, OS satisfiability. `verify.non_deterministic_stages` is a unique denylist of stage ids/tier ids; conformance requires real stages/tiers. Legacy declaration without lanes resolves no destinations and keeps bare stage ids (including non-slug legacy ids). Optional `conformance.routing_log` and `conformance.routing_evidence_dir` hints. Required sections only the five above; adapter sections live in adapter config. | `schemas/harness-declaration.schema.json` |
| `DoctorReport` | `schema_version`, `generated_at`, `status`, `checks` | `status` ok/warn/drift/error; checks kind tool/resource/path/capacity/file/other, status pass/warn/fail/error, optional `platform` and `destination` slugs; declaration path/sha256 (exact declaration bytes); summary max 1000; machine facts keys/status/source only. Optional `resolved_destinations` (min 1 of `resolved_destination`: id/platform/os/identity_digest required, optional device/arch); `identity_digest` = canonical JSON sha256 of `{id, platform, os}` plus optional device/arch. Optional `machine_attestation.digest` = canonical JSON sha256 of `{declaration_sha256, machine_facts, resolved_destinations, toolchain}`; conformance recomputes it fresh, checks declaration hash, resolved destination identity/platform/device/arch/OS constraints, requires configured destinations resolved on ok/warn; `allOf` requires `machine_attestation` when `resolved_destinations` present. Platform-aware checks run only for configured destination/platform; legacy declarations keep legacy checks. | `schemas/doctor-report.schema.json` |
| `Progress` | `schema_version`, `session_id`, `task`, `updated_at`, `items` | Item status pending/in_progress/done/blocked/abandoned; `evidence_ref` justifies done; decisions and learned facts bounded; checkpoint `$def` id + git_ref. v0.5 readability pass to descriptions; no semantic field change. | `schemas/progress.schema.json` |
| `ToolCache` | `schema_version`, `entries` | Entry key `{tool}:{args_digest}`; inputs map path/content sha256; either `output` or `output_ref`; stats lookups/hits/misses/tokens_saved_total. v0.5 readability pass to descriptions; no semantic field change. | `schemas/tool-cache.schema.json` |
| `VerifyResult` | `schema_version`, `id`, `verdict`, `profile`, `stages`, `attempt`, `started_at`, `duration_ms`, `exit_code` | Verdict pass/fail/error; stage verdict adds skipped; stage `id` minLength 1 so legacy ids are preserved as written; matrix id `<tier>:<lane>/<destination>` (matching exact matrix pattern) requires `lane` + `destination`, fields must match id segments, and lane/destination fields require matrix id syntax (`allOf`); stage `selection` remains `all`/`targeted`; fail requires `failed_stage` + `feedback` (summary 500/details 4000/locations 20/raw_refs 5); `mode` real/demo/stub; `profile_tiers` required for v0.5+ (schema_version not 0.1–0.4), base tier ids matching slug pattern in declaration order; top-level `selection` requires both `lanes` and `destinations` (min 1 unique slugs), filtered evidence never full-matrix pass; `resolved_destinations` uses `resolved_destination`; cache adds `selection_digest` (required with selection), `destination_digest` (required with resolved_destinations), `machine_attestation_digest` (required on matrix results and v0.5+ replays); replayed verdicts cannot contain `flaky_passed` (maxItems 0) and must not replay flaky-rescued or non-deterministic stages; all digests 64-hex sha256 recomputed canonically. Conformance also checks pass stage exact declared order, fail/error stage prefix, skipped only on skippable tiers, counts coherence (`passed+failed+skipped == tests_run`, no pass with `tests_run=0`), duplicate stage ids, resolved destinations/OS constraints, and verify attestation/destinations against doctor report. | `schemas/verify-result.schema.json` |
| `RoutingRecord` | `schema_version`, `run_id`, `seq`, `at`, `node`, `event` | Events enter/exit/route/spawn/join/retry/escalate/rollback/fail; node type model/code/gate/fanout/join/human; optional node role producer/gate; conditionals require decision on route, attempt on retry, parent_node_id on spawn; `git_ref` `^[0-9a-f]{7,40}$`; `inputs_digest` 64 hex; `failure_kind` enum includes `progress_invalid` between `progress_missing` and `merge_conflict`, with canonical lowercase snake_case spelling required; merge target/result_ref; `scope.reads`/`scope.writes` have minLength 1 but no schema path pattern so legacy logs remain schema-valid; grammar G10 enforces repository-relative scope paths on new logs; `detail` guidance requires repository-relative paths when naming files. | `schemas/routing-record.schema.json` |
| `ConformanceReport` | `schema_version`, `target`, `generated_at`, `tiers_run`, `summary`, `checks` | Version 0.2.0; summary pass/fail/warn/skip counts; check layer enum harness/loop/graph/state/instruction, tier static/behavioural/destructive, contract_ref detail bounds | `conformance/conformance-report.schema.json` |
| `Checkpoint` (`$def` in progress) | `id`, `git_ref` | Used by progress items and `last_checkpoint`; routing record has its own checkpoint with SHA pattern | `schemas/progress.schema.json` |
| `Grammar G1–G10` (version 0.2) | — | G1 dense seq; G2 nondecreasing time; G3 balanced brackets; G4 root exit closes log; G5 spawn-before-enter; G6 checkpoint on model/root enter; G7 disjoint sibling writes; G8 cited evidence resolves, schema-validates (fails loudly without `jsonschema`), rejects duplicate resolved destination ids, checks matrix stage lane/destination fields match id, recomputes canonical `identity_digest`/`selection_digest`/`destination_digest`, rejects flaky-rescued replay, requires plausible `started_at` (±300 s), and counts only valid documents as resolved; G9 conditional payloads; G10 normalises backslashes and requires repository-relative scope reads/writes (no absolute, `//`/UNC, `~`-prefixed, drive-letter or `..` segments). Lint reports records inspected, unique refs resolved/citations, gate citations; warns `LOGLINT WARN` when gate activity has zero evidence citations; warning does not change exit code. | `schemas/routing-log-grammar.md`, `conformance/loglint.py` |

### Canonical serialization and digests

Rules are documented in `schemas/SCHEMAS.md` §Canonical serialization and digests and implemented once in `conformance/canonical.py`:

- **Canonical JSON:** UTF-8 JSON with object keys sorted lexicographically, no insignificant whitespace, array order preserved unless the digest definition says to sort.
- **Declaration hash:** SHA-256 of the declaration file's exact bytes; `doctor-report.declaration.sha256` must match it (conformance recomputes).
- **`identity_digest`:** canonical JSON SHA-256 of `{id, platform, os}` plus `device`/`arch` only when present (never over `identity_digest` itself).
- **`selection_digest`:** canonical JSON SHA-256 of `{lanes, destinations}` with both lists sorted ascending.
- **`destination_digest`:** canonical JSON SHA-256 of resolved destinations sorted by `id`, each with `id`, `platform`, `os`, optional `device`/`arch`, and `identity_digest`.
- **`machine_attestation.digest`:** canonical JSON SHA-256 of `{declaration_sha256, machine_facts, resolved_destinations, toolchain}`; `toolchain` = doctor checks with `kind: "tool"` sorted by `id` (id, status, optional requirement/found); `machine_facts` = `{key, status}` sorted by key; `resolved_destinations` = identity objects sorted by id.
- **Other helpers:** `os_constraint_matches` (version comparison) and `os_constraint_satisfiable` (discrete candidate-version search around each bound, including adjacent patch/minor/major values, so contradictory constraints like `>27.0 =27.0`, `=27.0 =28.0`, `>27.0 <27.0.1`, `>=28.0 <27.0` are rejected), `parse_stage_id`/`stage_tier_id` (matrix stage parsing), `stage_matches_non_deterministic` (denylist union: exact stage id or tier id), `flaky_rescued` (any stage has non-empty `flaky_passed`), `is_legacy_schema_version` (0.1.0–0.4.0).
- **Cross-document linkage:** `verify_doc_problems` accepts an optional `doctor_report`; conformance stores doctor JSON in `Target.runs["doctor_report"]`, compares verify `cache.machine_attestation_digest` with doctor `machine_attestation.digest`, and whenever verify has `resolved_destinations` requires every entry to appear in the doctor report with matching `identity_digest` — even when doctor's `resolved_destinations` is empty/absent.

### CLI / interface hierarchy (no GUI)

There is no graphical UI. The user-facing interface is a set of CLIs and an installable prompt/skill/guidance kit:

```text
bin/harness
├── doctor [--json]                         # drift + health, exit 0 ok/warn, 2 drift/fail, 1 error
├── verify [--json]                         # ordered tiers fail-fast, exit 0/1/2
├── tier-validate                           # schemas/validate.py
├── tier-loglint-fixture                    # loglint.py on production fixture
└── tier-selftest                           # conformance/selftest.py

python3 conformance/run.py --repo <path>
├── --declaration <path>                    # default .claude/harness.json
├── --tiers static,behavioral,destructive   # default static,behavioral
└── --json                                  # conformance-report schema 0.2.0 output

python3 conformance/loglint.py <routing.jsonl>
├── --evidence-dir <run-dir>                # enables G8 (schema/digest/replay) + resolution denominators
└── --schema-dir <dir>                      # default ../schemas

adoption/install-skills.sh --tool <tool>
├── --target <dir>                          # default current directory
└── --user                                  # claude only: ~/.claude/skills

adoption/test-install-skills.sh             # six valid modes + seven malformed marker states
```

| Interface surface | State displayed | State mutated |
| --- | --- | --- |
| `bin/harness doctor` | Toolchain versions, jsonschema health, git repo, state-dir writability; declaration path/sha256 and schema_version 0.5.0 in JSON | Creates `.agent/` and probes writability (`.agent/.probe` removed) |
| `bin/harness verify` | Stage verdicts/durations, profile `full`, attempt number/max, feedback, `mode: real`, schema_version 0.5.0 | `.agent/attempts.json` (reset on pass, incremented on fail keyed by tree hash) |
| `conformance/run.py` | Check results with status/detail/contract_ref; JSON report schema 0.2.0 | Non-destructive by default; destructive tier temporarily corrupts and restores `probe_file`; behavioural tier runs target harness commands; static `routing-grammar-target` runs lint/schema checks on configured target routing log |
| `conformance/loglint.py` | Rule violations, `LOGLINT WARN`, denominator line (`evidence refs: X of Y unique resolved (...)`), records/gate citation counts; fails loudly on missing `jsonschema` when checking evidence | Read-only |
| `conformance/selftest.py` | Clean v0.5 fixture (`16p/0f/0w/2s`), 3 sabotage outcomes, lint fixture/zero-citation/truncated/G10 (forward+backslash), matrix-consistency and satisfiability positive/negative, schema and cross-document sabotage cases (including doctor-linked attestation) | Temp directories only |
| `adoption/install-skills.sh` | Installed paths and next-step message; errors on malformed/inline markers | Validates skills-index markers first; on failure exits 2 without modifying `AGENTS.md` or copying skill files; otherwise copies skill files and rewrites marker block |
| `adoption/test-install-skills.sh` | PASS/FAIL summary for six valid modes and seven malformed marker states | Temp directories only (removed on exit) |
| GitHub strain issue form | Fields for version, context, area, classification, Needed/Offered/Implemented, delta, optional evidence, confidentiality checkbox | Creates GitHub issue |

---

## 8. User Stories & Flows

### US-1 — Declare and verify a harness (adopter)

> As an adopting engineer, I can declare my toolchain, sandbox, verify tiers, optional verification matrix and commands in `.claude/harness.json`, so that external tools can check drift, protection and verification without adapter-specific knowledge.

- **Flow:** `adoption/prompts/1-implement-harness-and-loop.md` Phase 0–1 → write declaration against `schemas/harness-declaration.schema.json` → run `conformance/run.py --repo . --tiers static`. For multi-lane work, declare `verify.destinations` and `verify.lanes` together (a destinations-only or lanes-only declaration is invalid), optional `verify.non_deterministic_stages` (denylist of real stages/tiers), and optionally `conformance.routing_log`/`routing_evidence_dir` hints; a legacy declaration without lanes declares no destinations and keeps bare stage ids (including non-slug legacy ids).
- **Implementing files:** `schemas/harness-declaration.schema.json`, `conformance/checks.py` (`check_declaration`, `check_profiles_consistent`, `check_matrix_consistent`, `check_routing_grammar_target`, `check_state_gitignored`, `check_declaration_protected`, `check_instructions_present`, `check_tamper_rules`), `conformance/canonical.py`, `adoption/platform-guidance.md`.
- **Validation points:** `additionalProperties: false`, required sections, profile subsequence of tiers, declaration covered by its own protected globs, `commands.profiles` invocation exists, state dir gitignored, 9 static checks include matrix uniqueness/known references/declared-together/OS satisfiability/every destination used/valid non-deterministic entries, and the target routing-log check skips cleanly when no hints are declared.

### US-2 — Run deterministic verification with bounded, durable, self-identifying evidence (adopter)

> As an adopter agent or human, I can run `verify` and receive a deterministic pass/fail/error verdict with bounded feedback, selection/resolved-destination provenance, replay provenance and durable evidence, so work advances only on evidence.

- **Flow:** `verify` → tiers cheapest-first, fail fast, lane/destination matrix in global tier order if declared → emit `verify-result` JSON when `json_flag` declared → second run on unchanged tree replays fast with `cache.replayed: true` and matching identity unless a stage is non-deterministic or flaky-rescued → subset profile never claims `full`; filtered run records `selection` and never masquerades as full matrix. Conformance cross-checks profile × lanes × destinations × selection expansion; a pass must list every expected stage in declared order, fail/error stages must be a prefix, skipped is legal only for declared skippable tiers, counts must be coherent (`passed+failed+skipped == tests_run`, and a passing test stage with `tests_run=0` is invalid), resolved destinations must satisfy declared OS constraints, and verify machine attestation/destination identities must match the session doctor report.
- **Implementing files:** `schemas/verify-result.schema.json`, `schemas/doctor-report.schema.json`, `conformance/canonical.py`, `conformance/checks.py` `verify_doc_problems`, `check_verify_runs`, `check_verify_deterministic`, `check_verify_replay`, `check_profile_separation`, `destructive_sequence`, `check_doctor_report_valid`; reference implementation `conformance/reference-adapter/bin/harness`.
- **Business rules:** verdicts only `pass|fail|error`; error is tooling failure; flaky reruns declared and disclosed in `flaky_passed`; `mode` non-real never satisfies done-evidence; failed stage feedback bounded (summary ≤500, details ≤4000, ≤20 locations); attempt exhaustion explicit; `profile_tiers` required for v0.5+ and equals base tier ids in declaration order; matrix stage id `<tier>:<lane>/<destination>` requires matching `lane` + `destination` fields; legacy stage ids preserved as written; `selection` requires `cache.selection_digest`; `resolved_destinations` requires `cache.destination_digest`; matrix results and v0.5+ replays require `cache.machine_attestation_digest` matching doctor `machine_attestation.digest`; every verify `resolved_destinations` entry must exist in the doctor report with matching identity even when the doctor report resolved no destinations; identity/selection/destination/machine digests recomputed canonically; non-deterministic stages and flaky-rescued verdicts never cached/replayed; reference adapter cache key includes an attestation prefix so attestation changes cannot reuse stale verdicts; evidence copied into run-owned directory before worktree/runner cleanup; runner transcripts stored in evidence directory.

### US-3 — Diagnose environment problems before work (repo agent)

> As an agent starting work in Tāniko, I can run `bin/harness doctor` and halt on drift or failed health, so I do not act on a broken environment.

- **Flow:** `AGENTS.md` instruction → `bin/harness doctor` → reads `.claude/harness.json` → checks toolchain declarations against actual commands + health resources → exits 0 (ok/warn) or 2 (drift/fail) or 1 (doctor error).
- **Implementing files:** `AGENTS.md`, `.claude/harness.json`, `bin/harness` `doctor()`, `schemas/doctor-report.schema.json`.
- **Validation points:** version requirement matching (`>=x.y` or exact), jsonschema import, git repo commit present, `.agent` writable; report includes declaration sha256 (conformance recomputes against exact declaration bytes). Platform-aware doctor guidance (`adoption/platform-guidance.md`): macOS UI automation prerequisites are documented operator remediation rather than unreliable probe; optional test-only dependencies (`python`, `jsonschema`) should be discoverable and warn non-haltingly; per-destination checks use ids like `destination:<id>` with `platform`/`destination`; resolved destination identities include canonical `identity_digest`, satisfy declared OS constraints, and feed canonical `machine_attestation.digest` (recomputed fresh by conformance, never trusted from disk).

### US-4 — Judge a harness with the conformance suite (adopter / CI)

> As an adopter or reviewer, I can run the conformance suite in three tiers and get exit-coded verdicts, so "conforming" is a tested claim rather than a README assertion.

- **Flow:** `conformance/run.py --repo <target>` → 9 static checks (declaration, profiles, stronger matrix consistency, target routing-log check via declaration hints, state gitignore, declaration protection, forbidden untracked, instructions, tamper cross-check) → 6 behavioural checks (doctor runs, doctor report schema/digest/declaration/ledger checks, verify runs with cross-document checks, determinism, replay speed+identity, profile separation) → optional destructive corrupt-probe/restore sequence (3 checks) → report `PASS`/`FAIL`/`WARN`/`SKIP` with contract references; exit 0/1/2; JSON report conforms to schema 0.2.0. Exactly 9 static and 6 behavioural checks.
- **Implementing files:** `conformance/checks.py`, `conformance/canonical.py`, `conformance/run.py`, `conformance/conformance-report.schema.json`, `conformance/README.md`.
- **Validation points:** dirty tree or missing probe skips destructive checks; probe must lie in `sandbox.writable`; stdout budget 8000 chars; replay threshold max(5 s, 25% of fresh run); textual deny-rule cross-check warns if absent; legacy declaration without matrix passes `matrix-consistent` as one implicit lane; `routing-grammar-target` SKIPs without `conformance.routing_log` hints and otherwise validates path safety (backslash normalisation, no absolute/UNC/tilde/drive/`..`), runs the target log against G1–G10, and validates routing-record schema; doctor report recomputes declaration hash, destination identity/OS, and attestation digest (stored in `Target.runs["doctor_report"]`); verify results pass `verify_doc_problems` cross-document expansion/order/prefix/skippable-tier/counts/identity/digest/replay checks plus doctor-report attestation/destination linkage (all verify destinations must appear in doctor report even if doctor resolved none); OS satisfiability uses discrete candidate search.

### US-5 — Lint routing logs for sequence truth and honest denominators (graph implementer)

> As a graph implementer, I can lint a routing log against both schema and sequence rules, so logs cannot hide unclosed brackets, overlapping parallel writes, fabricated timestamps, dangling evidence refs, relative-path errors or vacuous gate passes.

- **Flow:** append-only JSONL with single `seq` writer → schema validation per record → `loglint.py` grammar 0.2 G1–G10 checks → optional `--evidence-dir` resolves `verify_ref` documents, schema-validates them (fails loudly if `jsonschema` missing), rejects duplicate resolved destination ids and mismatched matrix stage lane/destination fields, recomputes canonical digests, rejects flaky-rescued replay, validates timestamps and counts only valid docs as resolved → output reports denominator counts and warns on gate activity with zero evidence citations; exit 0 clean/warning, 1 violations, 2 error. G10 normalises backslashes and rejects absolute/UNC/drive/`..` scope paths; legacy logs remain schema-valid.
- **Implementing files:** `schemas/routing-record.schema.json`, `schemas/routing-log-grammar.md`, `conformance/loglint.py`, `conformance/canonical.py`, fixture `conformance/fixtures/finds-bug-run/routing.jsonl`.
- **Validation points:** G3 double-enter/exit-without-enter/unclosed; G4 last record root exit; G7 pairwise disjoint `scope.writes`; G8 file exists, valid JSON, validates against verify-result schema, no duplicate resolved destination ids, matrix stage lane/destination fields equal id segments, canonical `identity_digest`/`selection_digest`/`destination_digest` match, not a flaky-rescued replay, `started_at` within run window ±300 s; G9 route/retry/spawn payloads; G10 scope reads/writes repo-relative (no leading `/`/`//`/UNC, `~`-prefixed, drive-letter, backslash traversal or `..`); `failure_kind` canonical snake_case values including `progress_missing` (no record produced) vs `progress_invalid` (produced but malformed or missing required evidence); detail repo-relative file paths; evidence durable after cleanup.

### US-6 — Build the graph layer in phases (adopter)

> As an adopter agent, I can follow phase-gated prompts 2a and 2b in separate sessions to build routing, worktrees, checkpoints, progress skeletons, retry budgets, escalation reports, joins, gates, cleanup and self-lint.

- **Flow:** Prompt 2a phases 0–6 (log appender, worktree/write scopes, checkpoints, skeletons, retry budgets, escalation reports) → Prompt 2b phases 0–4 + final fan-out (content-asserting join, red→green enforcement, adversarial gate, clean with retention, run self-lint).
- **Implementing files:** `adoption/prompts/2a-graph-foundations.md`, `adoption/prompts/2b-graph-gates.md`, `CONTRACTS.md` §3, `schemas/EVIDENCE-LAYOUT.md`, related skills.
- **Validation points:** each phase ends commit + full stop; stub runner only and self-identifying; lint pass must include counts/denominators (now printed by lint); zero leaked run directories in real repo; evidence layout now documents `transcript.txt` per node and `verifier/` directory, and requires copying cited evidence before cleanup.

### US-7 — Ship one real bug through the machinery (adopter)

> As a human maintainer, I can use Prompt 3 to put one real bug through producer → adversarial verifier and land an adversarially tested fix with evidence.

- **Flow:** fill `TARGET_BUG`, `TEST_MIRROR`, scopes, red→green declaration, budgets → eight pre-flight checks → producer red→green → verifier test-scope attempt → post-run `taniko-validate-run` ritual → human lands.
- **Implementing files:** `adoption/prompts/3-first-real-run.md`, `adoption/skills/taniko-validate-run/SKILL.md`, `adoption/skills/taniko-review-agent-work/SKILL.md`, `adoption/skills/taniko-red-green/SKILL.md`.
- **Validation points:** clean tree; committed infrastructure; runner smoke-tested; bug reproduces; test mirror exists or producer scope; demo/stub unset and mode real; deny rules active; `TANIKO_VERSION` match.

### US-8 — Install adoption skills across tools (adopter)

> As an adopting engineer, I can install the five Tāniko skills into my agent tool's directory with one idempotent command, so review rituals apply consistently.

- **Flow:** `adoption/install-skills.sh --tool <claude|copilot|codex|opencode|cursor|all>` → copies files to tool-specific paths → for codex/opencode/all validates skills-index markers (exact own line after CR strip; rejects orphan/reversed/duplicate/inline) before copying skill files or updating `AGENTS.md` → updates `AGENTS.md` between markers → prints tamper-isolation next step.
- **Implementing files:** `adoption/install-skills.sh`, `adoption/test-install-skills.sh`, `adoption/skills/*/SKILL.md`, `adoption/README.md`.
- **Validation points:** tool in allowed set; `--user` only with claude; target directory exists; source skills dir exists; malformed markers fail closed (exit 2) with `AGENTS.md` checksum unchanged and no skill files written; both markers absent is valid append; `adoption/test-install-skills.sh` smoke-tests six valid modes twice (exact file counts 5/5/6/6/5/21) and seven malformed states (orphan begin/end, duplicate begin/end, reversed, inline begin/end); CI still runs an inline six-mode smoke loop.

### US-9 — Self-conform the specification repository (maintainer) — **(inferred from repo state)**

> As a Tāniko maintainer, I can run the repo's own harness and CI gates so the contracts repository demonstrates the gates it ships.

- **Flow:** `bin/harness doctor` → edit allowed docs/adoption/README → `bin/harness verify` → CI gates workflow on push/PR → optional conformance run static+behavioral (12 pass, 0 fail, 1 warn, 2 skip at `f8f1a65` with jsonschema available; `routing-grammar-target` passes on the fixture via declaration hints) → `adoption/test-install-skills.sh`.
- **Implementing files:** `.claude/harness.json`, `bin/harness`, `.claude/settings.json`, `AGENTS.md`, `.github/workflows/gates.yml`, `adoption/test-install-skills.sh`.
- **Validation points:** verify stages ordered validate → loglint-fixture → selftest; protected paths denied; doctor declaration hash; CI doc-title version guard; routing-log hints present in `.claude/harness.json`.

### US-10 — Report sanitised strain findings and resolve the next revision (adopter → maintainer)

> As an adopter, I can file a sanitised strain-finding issue describing Needed/Offered/Implemented and the delta, so Tāniko's next revision is driven by real evidence.

- **Flow:** work through prompts → record `docs/taniko/STRAIN.md` in adopter repo → open issue using form with spec version/commit, context, area, classification, fields, optional redacted evidence, confidentiality confirmation → maintainers dispose issues and history candidates in a resolutions record (`docs/RESOLUTIONS-0.5.0.md`, updated in `b0fb341` and `31f28d3` to record enforced canonical digest/check/replay/G10 rules, governance approval and conformance-vs-lint scope).
- **Implementing files:** `.github/ISSUE_TEMPLATE/strain-finding.yml`, `adoption/README.md`, all adoption prompts, `docs/RESOLUTIONS-0.5.0.md`.
- **Validation points:** required fields enforced by GitHub issue form; confidentiality checkbox required; no private names/paths/excerpts/confidential data; every issue/history candidate recorded as accepted, adapter detail, guidance, resolved or deferred with reasons.

### US-11 — Adopt a managed `AGENTS.md` block and local pin preview (adopter)

> As an adopting engineer, I can publish a managed block of generic operating rules without losing project-specific rules, and preview a pinned artifact locally before a public release exists.

- **Flow:** copy canonical `<!-- taniko-managed-start -->` … `<!-- taniko-managed-end -->` block from `adoption/agents-block.md`; merger appends when absent, replaces only marked region when valid, fails closed on malformed markers; keep skills markers and project-specific rules separate/outside. For pins: pin exact version by tag + content hash; local preview builds artifact, places in content-addressed cache, records sha256, may use placeholder release URL; doctor reports pinned provenance; unstamped dev version like `0.0.0-dev` compared by content hash, only stamped releases set `version=`.
- **Implementing files:** `adoption/agents-block.md`, `adoption/README.md`, `docs/GLOSSARY.md`.
- **Validation points:** idempotent re-run is no-op; malformed markers leave file untouched; project-specific build/target/test rules remain outside markers; managed-block markers must not nest inside skills-index region or vice versa.

---

## 9. Testing Architecture

### Test targets and structure

| Layer | Runner | What it proves | Files |
| --- | --- | --- | --- |
| Schema/example validation | `schemas/validate.py` | Every layer schema is valid Draft 2020-12; every example validates against its schema | `schemas/*.schema.json`, `schemas/examples/`, `schemas/validate.py` |
| Conformance suite | `conformance/run.py` / `checks.py` | A target harness satisfies static (9), behavioural (6) and optional destructive (3) clauses, including cross-document matrix/digest/replay validation | `conformance/checks.py`, `conformance/canonical.py`, `conformance/run.py`, `conformance/conformance-report.schema.json` |
| Suite self-test | `conformance/selftest.py` | Suite passes clean v0.5 reference adapter (`16p/0f/0w/2s`), catches 3 targeted sabotages, lint reports denominators/zero-citation/truncation and G10 rejection (forward and backslash traversal), matrix-consistency and OS satisfiability positive/negative, schema negatives and cross-document matrix/doc sabotage cases (including skipped/order/prefix/counts/doctor-attestation and verify destinations absent from a doctor report that resolved none); fails loudly without `jsonschema` | `conformance/selftest.py`, `conformance/reference-adapter/`, `conformance/canonical.py` |
| Reference adapter unit tests | `unittest discover -s tests` invoked by reference unit tier | Toy `calc.py` behaviour (3 tests) | `conformance/reference-adapter/tests/test_calc.py` |
| Routing-log grammar lint | `conformance/loglint.py` | Fixture log satisfies G1–G10 (grammar 0.2), schema/digest/duplicate-destination/stage-identity checks, evidence resolution; denominators, zero-citation warning and G10 forward/backslash relative-path rejection | `conformance/fixtures/finds-bug-run/`, `conformance/loglint.py`, `conformance/canonical.py` |
| Installer smoke test | CI shell loop + `adoption/test-install-skills.sh` | Six install modes idempotent, exact file counts, single `AGENTS.md` marker block; standalone script additionally proves seven malformed marker states fail closed without modifying `AGENTS.md` or writing skill files | `.github/workflows/gates.yml`, `adoption/test-install-skills.sh` |
| Repo self-harness | `bin/harness verify` | Runs validate, loglint-fixture and selftest tiers fail-fast | `bin/harness`, `.claude/harness.json` |

### Conformance check inventory

| Tier | Check ID | Contract / schema reference | What it tests |
| --- | --- | --- | --- |
| Static | `decl-present-valid` | CONTRACTS §1 Environment declaration / `harness-declaration` | Declaration exists, parses, validates |
| Static | `profiles-consistent` | CONTRACTS §2 / declaration `verify.profiles` | Profiles reference known tiers in subsequence order and have invocations |
| Static | `matrix-consistent` | CONTRACTS §2 Verification matrix and selection / `verify.lanes`, `verify.destinations` | Legacy passes as one implicit lane; matrix checks duplicate tier/lane/destination ids, lanes and destinations declared together (both directions), known tier/destination references, every destination referenced by a lane, OS constraint satisfiable under discrete candidate-version search (rejects contradictions like `>27.0 =27.0`, `=27.0 =28.0`, `>27.0 <27.0.1`), and `non_deterministic_stages` entries reference real tiers/stages/lanes/destinations |
| Static | `routing-grammar-target` | CONTRACTS §3 Replayable routing / grammar G1–G10 / declaration `conformance.routing_log` | SKIPs if no `conformance.routing_log` hint; validates path safety through `_safe_repo_path` (normalises backslashes and rejects absolute/UNC/tilde/drive/`..` paths), runs `loglint.py` on the target log (with optional `conformance.routing_evidence_dir` as `--evidence-dir`), requires `LOGLINT PASS`, and validates every routing record against `routing-record.schema.json` (fails if `jsonschema` missing). At `f8f1a65` the repo declaration points this at the production fixture |
| Static | `state-gitignored` | CONTRACTS §1 Placement | State directory probe is gitignored |
| Static | `declaration-protected` | CONTRACTS §2 Tamper isolation | Declaration path is covered by `sandbox.protected` |
| Static | `forbidden-untracked` | CONTRACTS §1 Sandbox boundary | No tracked path matches `sandbox.forbidden` |
| Static | `instructions-present` | CONTRACTS §1 Instruction specification | `AGENTS.md` or `CLAUDE.md` exists at root (WARN if absent) |
| Static | `tamper-rules-crosscheck` | CONTRACTS §2 Tamper isolation | Protected glob roots appear in `.claude/settings.json` (textual best effort) |
| Behavioural | `doctor-runs` | CONTRACTS §1 doctor duties | Doctor exit code in `{0,1,2}` and stdout within 8000 chars |
| Behavioural | `doctor-report-valid` | `doctor-report` schema + CONTRACTS §1 Platform-aware checks | Doctor `--json` parses/validates and is stored in `Target.runs["doctor_report"]`; recomputes declaration sha256, canonical destination `identity_digest`, platform/device/arch/OS constraint satisfaction, requires all configured destinations resolved on ok/warn, recomputes canonical `machine_attestation.digest`, rejects resolved destinations without attestation |
| Behavioural | `verify-runs` | CONTRACTS §2 / `verify-result` schema / matrix coverage | Full verify runs, validates, then `verify_doc_problems(..., expected_profile="full", doctor_report=...)`: profile/profile_tiers (required v0.5+), selection validity, profile×lane×destination×selection stage expansion, pass stage exact declared order, fail/error stage prefix, stage identity matching, duplicate stage ids, skipped only on declared skippable tiers, counts coherence (`passed+failed+skipped == tests_run`, no passing test stage with `tests_run=0`), fail-fast/verdict linkage, resolved destinations/OS constraints, canonical digest recomputation, replay prohibitions, and verify machine attestation/resolved destinations against the doctor report (every verify destination must exist in doctor report even when doctor resolved none) |
| Behavioural | `verify-deterministic` | CONTRACTS §2 Deterministic verdicts | Two runs on same tree produce identical exit/verdict |
| Behavioural | `verify-replay-fast` | CONTRACTS §2 Verdict replay and replay prohibitions | Second unchanged run must set `cache.replayed` and match first run's verdict/profile/profile_tiers/selection/resolved_destinations and cache digests/tree_hash; runs `verify_doc_problems` with doctor report; WARN if no JSON or no fast cache; repo itself warns pre-existing no-cache |
| Behavioural | `profile-separation` | CONTRACTS §2 Verdict replay / profiles | Subset profile schema-validates, reports its own name never `full`, has profile_tiers matching declared profile, and passes full `verify_doc_problems` for that profile with doctor report |
| Destructive | `fail-on-broken-code` | CONTRACTS §2 Deterministic verdicts | Corrupted probe causes non-zero exit / fail-or-error verdict |
| Destructive | `feedback-bounded` | CONTRACTS §2 Compact bounded feedback | Failure envelope validates bounds or stdout within budget |
| Destructive | `cache-restore-replay` | CONTRACTS §1 Observation cache + §2 Verdict replay | Restored tree returns baseline verdict, fast if cache works |

### Mocking strategy

No mocking framework is used. `conformance/selftest.py` first requires `jsonschema` importable and fails loudly (`SELFTEST: FAIL — jsonschema is not installed...`, exit 1) if it is not; it no longer skips schema checks. It copies the v0.5 `conformance/reference-adapter/` into a temp directory, initialises a git repo with a test commit, and optionally applies textual sabotage:

- `broken-state` — rewrites `.gitignore` to drop `.agent/`.
- `broken-gate` — disables the fail-fast gate condition in `bin/harness`.
- `broken-profile` — makes quick verdicts report `profile: "full"`.

It runs the real suite with all three tiers and asserts specific check IDs fail. It runs the lint against the fixture (must pass with `evidence refs:` denominator), a gate-only log with zero citations (must `LOGLINT WARN` and exit 0), a truncated fixture log (must `LOGLINT FAIL` and exit 1), a parent-relative scope path log (must fail with G10), and a backslash parent-relative path log (must fail with G10). It validates matrix consistency on the valid example (PASS) and a destinations-only declaration (FAIL). Satisfiability checks reject `>27.0 =27.0`, `=27.0 =28.0`, `>27.0 <27.0.1`, `>=28.0 <27.0` and accept `latest`, `27.1`, `>=27.0 <28.0`, `>27.0 =27.1`. Cross-document sabotage cases call the same `checks.verify_doc_problems` helper with the doctor report passed in and require rejection of: filtered pass claiming full coverage, mismatched lane field, fake `selection_digest`, stale `destination_digest` after a point-release change, non-deterministic stage replay, flaky-rescue replay, skipped non-skippable tier, out-of-order pass stages, non-prefix fail stage list, fake verify `machine_attestation_digest`, verify destinations absent from a doctor report with no resolved destinations/attestation, and a passing test stage with `tests_run=0`; the example verify-result must pass base cross-document checks and synthetic valid pass docs must pass. Schema negative cases check selection requiring both lane and destination lists, missing cache selection/destination digests, matrix stage missing lane/destination, doctor resolved destination missing identity_digest, `progress_invalid` accepted, destinations-without-lanes and lanes-without-destinations rejected, and invalid OS constraints (`maybe`, bare+comparator mixes, etc.) rejected. `checks.py` memoises command runs in `Target.runs` (including `doctor_report`) and uses temp fixtures rather than mocks; `canonical.py` is exercised directly through these checks.

### Coverage gaps / honest limits

From `conformance/README.md` and repository evidence:

- Tamper isolation is declared in the declaration and only textually cross-checked against `.claude/settings.json`; actual agent CLI enforcement is outside the suite.
- Doctor drift detection has no portable invocation yet and is exercised only indirectly.
- Determinism is sampled with two runs, not proved; rare flakes rely on the contract's flaky-disclosure clauses.
- "Conformant" means correctly built, not well-tuned; feedback quality, tier cost balance and cache hit rate are evaluation-layer concerns.
- `conformance/run.py` is not invoked directly in `.github/workflows/gates.yml`; CI runs overlapping gates (`schemas/validate.py`, `conformance/selftest.py`, `loglint.py`) plus `bin/harness verify`, but not the full conformance suite against this repository or the destructive tier.
- G8 denominator/zero-citation reporting and G10 scope path enforcement are implemented and exercised by selftest. Advisory rules (provenance-in-failure, `failure_kind` on fail/escalate/rollback, structured merge, relative paths in `detail`/evidence) remain advisory rather than linted.
- `jsonschema` is now mandatory for lint G8, selftest and the target routing check; on hosts where system `python3` lacks it these fail loudly. `bin/harness` supplies it through `uv` on this host; `uv run --with jsonschema` is required for standalone checks.
- The reference adapter emits `schema_version: "0.5.0"` and canonical attestation/cache fields, and its verdict-cache key includes a machine-attestation prefix so attestation changes do not reuse stale cache entries. The immutable fixture still carries `schema_version: "0.3.0"` historical production evidence; legacy schema versions remain accepted where documented.
- `adoption/test-install-skills.sh` covers the installer's malformed-marker fail-closed paths, but CI's gates workflow still runs only its inline six-mode smoke loop, not the standalone test script.
- `conformance/canonical.py` has no dedicated unit-test module; it is exercised through selftest cross-document/schema cases and conformance checks.
- Layer schema/check changes remain frozen pending new real-world strain evidence (`AGENTS.md`, `docs/RESOLUTIONS-0.5.0.md` next-revision statement); deferred items (escalation/verifier-failure schemas, attribution/cost fields, provenance lint, template adapters) are not tested or schematised yet.

### CI test execution path

Push/pull request → checkout → Python 3.12 → `pip install jsonschema` → `python3 schemas/validate.py` → `python3 conformance/selftest.py` → `python3 conformance/loglint.py ... --evidence-dir ...` → Markdown title grep guard → `python3 bin/harness verify` → installer six-mode smoke loop (`.github/workflows/gates.yml`). The CI workflow itself is unchanged by v0.5; it inherits the expanded selftest, v0.5 reference adapter, grammar 0.2 lint and G10 checks.

---

## 10. CI/CD & Release Process

### Pipeline stages (`.github/workflows/gates.yml`)

| Order | Step | Command / mechanism | Failure meaning |
| --- | --- | --- | --- |
| 1 | Checkout | `actions/checkout@v4` | — |
| 2 | Python setup | `actions/setup-python@v5`, Python 3.12 | — |
| 3 | Dependencies | `pip install jsonschema` | Missing gate dependency |
| 4 | Schemas and examples validate | `python3 schemas/validate.py` | Invalid schema or example |
| 5 | Conformance suite self-test | `python3 conformance/selftest.py` | Suite cannot pass clean fixture, misses a sabotage, lint reporting/negative cases fail |
| 6 | Routing-log grammar lint (production fixture) | `python3 conformance/loglint.py conformance/fixtures/finds-bug-run/routing.jsonl --evidence-dir conformance/fixtures/finds-bug-run` | Fixture log violates schema/grammar/evidence |
| 7 | No version numbers in doc titles | `grep -rEn --include='*.md' --exclude-dir=docs '^#{1,6} .*v[0-9]+\.[0-9]+\.[0-9]+' .` | Living doc title duplicates version truth |
| 8 | Harness front door | `python3 bin/harness verify` | Repo's own ordered tiers fail |
| 9 | Installer smoke test | Loop over `claude copilot codex opencode cursor all`, install twice, assert probe file, marker count, exact file count (5/5/6/6/5/21) | Installer non-idempotent or path/count wrong |

### Build and deployment workflows

No build, package publish, container or deployment workflow. Release delivery is the git repository itself plus tags.

### Versioning strategy

| Artifact | Version source / scheme | Current value |
| --- | --- | --- |
| Layer schema set | Versioned together; each schema `$id` `urn:taniko:schema:<name>:<version>`; every instance carries `schema_version`; changelog in `schemas/SCHEMAS.md` | 0.5.0 |
| Pre-1.0 policy | While 0.x, any release may break; adopters pin exactly. From 1.0.0: minor adds optional field/enum member; major renames/removes/tightens or changes exit-code semantics | `schemas/SCHEMAS.md` |
| Grammar | Independent grammar version printed by lint | 0.2 |
| Conformance report schema | Tooling-owned, versioned with suite, separate from layer set | 0.2.0 |
| Release tags | Git tags; adopters pin via `TANIKO_VERSION`; upgrade is deliberate change + conformance rerun | `v0.4.0` tag exists; current line is v0.5.0 on `feature/v0.5-spec` at `f8f1a65` |
| Current release | v0.5.0 adds matrix/selection/canonical-digest identity, platform-aware doctor/attestation, evidence durability/transcripts, routing `progress_invalid`/G10 relative paths, lint denominators, conformance report 0.2.0 and adoption guidance; `b0fb341` enforces matrix, digest and replay checks with shared `canonical.py`, target routing check and installer smoke test; `31f28d3` closes remaining review enforcement gaps (doctor-linked attestation/destinations, skippable/counts/order/prefix rules, discrete satisfiability, stricter G8/G10, selftest cases, attestation-prefixed reference cache); `f8f1a65` closes the doctor destination linkage bypass (verify destinations must exist in doctor report even when doctor resolved none), normalises routing-hint path safety, rejects `~`-prefixed G10 scope paths, and adds the matching selftest sabotage case; every issue/history candidate disposed in `docs/RESOLUTIONS-0.5.0.md`; next revision waits for new adoption evidence | `README.md`, `docs/RESOLUTIONS-0.5.0.md`, `conformance/canonical.py`, `conformance/checks.py` |

### Secret injection and code signing

None. No secrets are injected in CI beyond default checkout token, no deployment credentials, no signing or notarisation. Publication is a public GitHub repository; agent environments for adopters are advised to lack git push credentials so humans land results (`docs/HISTORY.md` §4, `adoption/prompts/3-first-real-run.md`).

---

## 11. Quality Gates & Hotspots

### Largest files (by `wc -l`)

| Lines | File | Observation |
| --- | --- | --- |
| 1,026 | `CODE-ATLAS.md` | This atlas at commit `f8f1a65` (tracked since commit `7516646`) |
| 911 | `conformance/checks.py` | Largest code file; all static, behavioural and destructive checks, cross-document `verify_doc_problems` with unconditional doctor destination linkage, doctor/replay checks, `_safe_repo_path` normalisation and target routing check |
| 612 | `schemas/verify-result.schema.json` | Evidence envelope with matrix stage identity, v0.5+ `profile_tiers` requirement, selection/resolved destinations, canonical cache digests and replay prohibitions |
| 531 | `schemas/harness-declaration.schema.json` | Widest schema surface; declared-together lanes/destinations, tightened OS regex, non-deterministic denylist, conformance routing hints |
| 340 | `CONTRACTS.md` | Normative prose; every check cites it; matrix, durability, canonical digest and replay-prohibition clauses |
| 312 | `conformance/selftest.py` | Suite self-test with v0.5 clean fixture, G10/lint/satisfiability checks and expanded cross-document/schema sabotage cases (including empty-doctor destination bypass); fails loudly without `jsonschema` |
| 273 | `schemas/routing-record.schema.json` | Event schema with three `allOf` conditionals, `progress_invalid`, schema-valid legacy scope paths (G10 lint enforces relative paths) |
| 270 | `schemas/examples/harness-declaration.example.json` | Largest example; iOS matrix declaration with lanes, destinations and non-deterministic stage |
| 255 | `conformance/reference-adapter/bin/harness` | Specification-by-example; v0.5.0 envelopes with machine attestation and attestation-prefixed cache key |
| 252 | `conformance/loglint.py` | Implements G1–G10, G8 schema/digest/duplicate-destination/stage-identity/replay checks, G10 backslash/UNC/tilde handling, denominators and zero-citation warning |
| 234 | `schemas/doctor-report.schema.json` | Attestation digest, resolved destinations, platform/destination checks |
| 233 | `bin/harness` | Repo shim; mirrors declaration tiers manually; emits 0.5.0 envelopes |
| 219 | `conformance/canonical.py` | Canonical JSON/digests, discrete-candidate OS satisfiability, stage parsing, denylist and flaky-rescue helpers |
| 191 | `docs/RESOLUTIONS-0.5.0.md` | Updated historical dispositions + governance note and conformance/lint digest clarification |

### TODO / FIXME items

Static search `grep -rnE 'TODO|FIXME|XXX|HACK' --exclude-dir=.git --exclude=CODE-ATLAS.md .` returned no matches. Deferred/backlog items are recorded as prose in `docs/HISTORY.md` §6–§7 and disposed in `docs/RESOLUTIONS-0.5.0.md`.

### High-complexity / high-impact areas

1. **`conformance/checks.py` + `conformance/canonical.py`** — all contract-to-check mapping, cross-document `verify_doc_problems` matrix/profile/selection/stage expansion/order/prefix/skippable/counts, unconditional doctor-report attestation/destination linkage, `_safe_repo_path` path normalisation, canonical digest recomputation, discrete-candidate OS satisfiability, doctor/replay checks, destructive probe restore logic, target routing-log invocation and textual tamper cross-check. Highest concentration of behaviour and risk.
2. **`schemas/verify-result.schema.json` and `doctor-report.schema.json`** — matrix stage-id/field matching conditionals, selection/cache digest conditionals including required machine attestation on matrix/replayed v0.5 docs, `profile_tiers` required for non-legacy docs, replayed-flaky prohibition, canonical resolved destination/attestation semantics.
3. **`schemas/harness-declaration.schema.json`** — lanes/destinations declared together (both `allOf` directions), tighter OS constraint regex, non-deterministic denylist, conformance routing hints, slug/stage-id definitions.
4. **`conformance/loglint.py`** — sequence state (open brackets, first-entered root, spawn order, write-set overlap, evidence resolution) plus G8 schema/digest/duplicate-destination/stage-identity/replay enforcement with loud missing-jsonschema failure, G10 backslash-normalised relative-scope path enforcement including `~` rejection, denominator stats and zero-citation warning; `lint()` compatibility wrapper returns only violations.
5. **`conformance/selftest.py`** — v0.5 clean fixture, expanded cross-document sabotage assertions (skip/order/prefix/counts/doctor attestation) and schema negatives now depend on `jsonschema`; fails loudly without it. Isolates failure cases in temp dirs.
6. **`bin/harness`** — manual mirror of declaration tiers (`TIERS` list) can drift from `.claude/harness.json`; tree hash includes untracked files; attempt counter keyed by tree hash; no verdict cache (so conformance `verify-replay-fast` warns if run against repo).
7. **`adoption/install-skills.sh` + `adoption/test-install-skills.sh`** — shell/awk exact-own-line marker validation and maintenance; standalone test covers seven malformed marker states and checks file checksums/absence of writes; CI inline loop still only exercises valid modes.

### Low-test / gap areas

- `adoption/prompts/`, `adoption/skills/`, `adoption/agents-block.md` and `adoption/platform-guidance.md` are documentation/prose; only the installer and its smoke script are automated. Prompt/block correctness is enforced by human review and historical incident lessons. The managed-block merge contract has no automated merger test in this repo.
- `conformance/checks.py` is tested indirectly by `selftest.py` (clean v0.5 fixture + 3 sabotages + lint/G10 + matrix/schema/cross-document sabotage cases), not by unit tests per check. Its destructive path is exercised by selftest on the reference adapter. `canonical.py` has no dedicated unit-test module; selftest now directly exercises its OS satisfiability helper on positive and negative constraints.
- CI does not run `conformance/run.py` against Tāniko itself; repo self-conformance uses the three harness tiers and CI steps instead. Baseline manual conformance static+behavioral at `f8f1a65` produced 12 pass, 0 fail, 1 warn, 2 skip.
- `adoption/test-install-skills.sh` is not invoked by `.github/workflows/gates.yml`; CI still runs only its inline six-mode smoke loop, so malformed-marker regression coverage depends on running the script manually/CI separately.
- The routing-log grammar's advisory rules (provenance in terminal failure output, failure_kind on fail/escalate/rollback, structured merge, relative paths in detail/evidence, evidence durability) are documented but not all linted: G10 enforces scope paths; denominator/zero-citation reporting is implemented; the rest remain advisory.
- `jsonschema` is mandatory for lint G8, selftest and the target routing check; hosts without it fail loudly, not skip.
- Reference adapter emits v0.5.0 envelopes; only the immutable production fixture retains `schema_version: "0.3.0"` as legacy evidence.

### v0.5 dispositions and remaining deferred items

`docs/RESOLUTIONS-0.5.0.md` disposes every issue #2–#15 and every History §6–§7 candidate/backlog item:

- **Accepted in v0.5.0 (enforced/hardened in `b0fb341`, `31f28d3` and `f8f1a65`):** multi-scheme/multi-destination matrix with lanes/destinations declared together and every destination used; UI as first-class `ui` tier/cost class; destination identity/OS constraints with canonical digest recomputation and discrete-candidate satisfiability; matrix evidence schema with cross-document stage-coverage/order/prefix/skippable-tier/counts/identity/verdict checks; destination-aware doctor with recomputed declaration hash and machine attestation, with verify attestation/destinations tied to the doctor report (every verify destination must appear in doctor report even when doctor resolved none); profiles vs selection; `profile_tiers` required for v0.5+ and cross-checked; `progress_invalid`; canonical failure-kind spelling; target routing grammar lint in conformance (`routing-grammar-target` via declaration hints, skipping when absent) with `_safe_repo_path` backslash/UNC/tilde/drive/`..` path normalisation; lint denominators and zero-citation warning; G10 repository-relative scope path enforcement including backslash/UNC/tilde/drive rejection (legacy logs schema-valid); G8 duplicate-destination and stage-identity checks; evidence durability clause; runner transcripts in evidence layout; schema description readability pass and canonical serialization/digest definitions; v0.5 reference adapter with attestation-prefixed cache key; selftest loud missing-jsonschema failure and expanded sabotage cases (including empty-doctor destination bypass); installer smoke test script. Governance note in `docs/RESOLUTIONS-0.5.0.md` records explicit operator approval for protected-path edits and clarifies conformance vs loglint digest recomputation.
- **Adapter detail / guidance:** non-uniform Xcode lifecycle (#5), derived-data ownership (#6) with destination-identity attestation rule, optional configuration sections (#9), macOS UI automation prerequisites (#13, guidance + adapter example), test-only dependency checks (#15, non-halting `warn`), managed `AGENTS.md` block (#10, guidance), local preview/pin semantics (#11, guidance), origin backlog items (a)–(g) adapter-side.
- **Deferred:** escalation-report and verifier-failure-report schemas (to v0.6), test-author attribution, per-node cost fields, runner cost-cap budgets in plans, provenance-in-failure lint promotion, per-product template/example adapters, plan-file topology (engine-owned), graph topology (engine-owned). Progress markdown-vs-JSON settled in v0.4; real full-pipeline verify document remains adopter-side evidence; housekeeping done.

### Hotspots and risks

| Risk | Detail | Mitigation / status |
| --- | --- | --- |
| Version skew in immutable fixture | Reference adapter now emits `schema_version: "0.5.0"`; immutable fixture records remain `"0.3.0"` historical evidence; layer schemas are 0.5.0 | Legacy schema versions explicitly recognised (`canonical.is_legacy_schema_version`); fixture historical/immutable; conformance handles legacy docs |
| Declaration/shim drift | `bin/harness` hardcodes `TIERS` mirroring `.claude/harness.json` `verify.tiers`; no automated equality check | Comment marks declaration as external authority; manual coordination |
| Matrix identity complexity | Selection, resolved destinations and machine attestation are cache-key inputs; incorrect adapter digest computation could silently share cached verdicts | `conformance/canonical.py` canonicalises digests; conformance recomputes selection/destination/attestation digests, ties verify attestation/destinations to doctor report even when doctor resolved no destinations, validates profile×lanes×destinations×selection stage order/coverage/prefix/skippable/counts, and selftest has digest/replay/skip/order/counts/empty-doctor-destination sabotage cases; reference adapter cache key includes attestation prefix; full adapter semantics remain adopter-side. Reference adapter carries its own small canonical/attestation helper rather than importing `canonical.py` |
| Evidence durability discipline | Adapters must copy cited evidence before cleanup; not enforceable by schema alone | Contract clause + informative layout + routing grammar advisory; prompts/skills guide |
| Missing jsonschema in plain Python | `bin/harness` works via `uv` inline dependency (4.26.0); lint G8, `routing-grammar-target`, `conformance/selftest.py` and `python3 schemas/validate.py` now fail loudly without jsonschema | CI installs jsonschema; README prerequisite states it; use `bin/harness` or `uv run --with jsonschema` |
| Protected-path enforcement | `.claude/settings.json` deny rules only cover declared protected globs; conformance checks are textual best effort | `taniko-protect-gates` skill + Prompt 1 Phase 4 checklist; bypass hardening backlog adapter-side |
| Schema/check freeze | Changes to `.claude/**`, `schemas/*.schema.json`, `conformance/**`, `.github/**` forbidden to agents | Strain findings via issue template; human-reviewed changes |
| Fixture immutability | `conformance/fixtures/finds-bug-run/` is production evidence and must not be edited; historical records (`HISTORY.md`, `STRAIN-REPORT.md`, `RESOLUTIONS-0.4.0.md`) likewise immutable | Stated in `AGENTS.md`, `docs/RESOLUTIONS-0.5.0.md`; protected by `conformance/**` deny rule; fixture still `schema_version: "0.3.0"` |
| No verdict cache in repo harness | `verify` always reruns tiers (~2 s at this scale by design) | Documented in `bin/harness` docstring; conformance `verify-replay-fast` WARN is pre-existing |
| Doc-title version guard scope | CI grep excludes `docs/` because historical records may contain versioned titles; living docs must not hardcode versions in headings | `.github/workflows/gates.yml` lines 29–37 |

---

## 12. Cross-Reference Index

| Term / symbol | Kind | Path |
| --- | --- | --- |
| `agents-block.md` | managed `AGENTS.md` block guidance | `adoption/agents-block.md` |
| `AGENTS.md` | canonical instructions / protected rule | `AGENTS.md` |
| `AGENTS.md` marker block (`taniko-skills-start`/`end`) | installer state markers | `adoption/install-skills.sh` |
| `AGENTS.md` managed markers (`taniko-managed-start`/`end`) | managed block markers | `adoption/agents-block.md` |
| `adoption/` | adoption kit root | `adoption/` |
| `adoption/README.md` | adopter guide including local preview/pin semantics | `adoption/README.md` |
| `adoption/install-skills.sh` | skill installer CLI with exact-own-line fail-closed marker validation | `adoption/install-skills.sh` |
| `adoption/test-install-skills.sh` | installer smoke test (6 valid modes, 7 malformed marker states) | `adoption/test-install-skills.sh` |
| `adoption/platform-guidance.md` | platform and adapter guidance | `adoption/platform-guidance.md` |
| `adoption/prompts/1-implement-harness-and-loop.md` | prompt 1 | `adoption/prompts/1-implement-harness-and-loop.md` |
| `adoption/prompts/2a-graph-foundations.md` | prompt 2a | `adoption/prompts/2a-graph-foundations.md` |
| `adoption/prompts/2b-graph-gates.md` | prompt 2b | `adoption/prompts/2b-graph-gates.md` |
| `adoption/prompts/3-first-real-run.md` | prompt 3 | `adoption/prompts/3-first-real-run.md` |
| `adoption/skills/taniko-debug-verify-failure/SKILL.md` | skill | `adoption/skills/taniko-debug-verify-failure/SKILL.md` |
| `adoption/skills/taniko-protect-gates/SKILL.md` | skill | `adoption/skills/taniko-protect-gates/SKILL.md` |
| `adoption/skills/taniko-red-green/SKILL.md` | skill | `adoption/skills/taniko-red-green/SKILL.md` |
| `adoption/skills/taniko-review-agent-work/SKILL.md` | skill | `adoption/skills/taniko-review-agent-work/SKILL.md` |
| `adoption/skills/taniko-validate-run/SKILL.md` | skill | `adoption/skills/taniko-validate-run/SKILL.md` |
| `bin/harness` | repo harness shim / CLI | `bin/harness` |
| `build_fixture()` | selftest fixture builder | `conformance/selftest.py` |
| `cache.destination_digest` | verify-result canonical digest over resolved destinations | `schemas/verify-result.schema.json`, `conformance/canonical.py` |
| `cache.machine_attestation_digest` | verify-result canonical digest copied from doctor; required on matrix results and v0.5+ replays | `schemas/verify-result.schema.json`, `schemas/doctor-report.schema.json`, `conformance/canonical.py` |
| `cache.selection_digest` | verify-result canonical digest over sorted selection | `schemas/verify-result.schema.json`, `conformance/canonical.py` |
| `canonical.py` | shared canonical serialization/digest/constraint/matcher helpers | `conformance/canonical.py` |
| `canonical_json()`, `sha256_canonical()`, `sha256_text()` | canonical JSON and hashing helpers | `conformance/canonical.py` |
| `Canonical serialization and digests` | schema guide section defining exact digest inputs | `schemas/SCHEMAS.md` |
| `check_declaration()` | conformance static check | `conformance/checks.py` |
| `check_declaration_protected()` | conformance static check | `conformance/checks.py` |
| `check_doctor_report_valid()` | conformance behavioural check | `conformance/checks.py` |
| `check_doctor_runs()` | conformance behavioural check | `conformance/checks.py` |
| `check_forbidden_untracked()` | conformance static check | `conformance/checks.py` |
| `check_instructions_present()` | conformance static check | `conformance/checks.py` |
| `check_matrix_consistent()` | conformance static check (v0.5) | `conformance/checks.py` |
| `check_profile_separation()` | conformance behavioural check (`verify_doc_problems` cross-document check) | `conformance/checks.py` |
| `check_profiles_consistent()` | conformance static check | `conformance/checks.py` |
| `check_routing_grammar_target()` | conformance static check (v0.5; target log via declaration hints, SKIP without hints) | `conformance/checks.py` |
| `check_state_gitignored()` | conformance static check | `conformance/checks.py` |
| `check_tamper_rules()` | conformance static check | `conformance/checks.py` |
| `check_verify_deterministic()` | conformance behavioural check | `conformance/checks.py` |
| `check_verify_replay()` | conformance behavioural check | `conformance/checks.py` |
| `check_verify_runs()` | conformance behavioural check (profile_tiers cross-check) | `conformance/checks.py` |
| `checks.py` | conformance check library | `conformance/checks.py` |
| `.claude/harness.json` | repo harness declaration (schema_version 0.5.0) | `.claude/harness.json` |
| `.claude/settings.json` | agent deny rules | `.claude/settings.json` |
| `commands.verify`, `commands.doctor` | declaration config keys | `schemas/harness-declaration.schema.json`, `.claude/harness.json` |
| `conformance.probe_file` | declaration config key | `schemas/harness-declaration.schema.json` |
| `conformance.routing_log` | declaration hint for target routing-log check (path validated/normalised by `_safe_repo_path`) | `schemas/harness-declaration.schema.json`, `.claude/harness.json` |
| `conformance.routing_evidence_dir` | declaration hint passed as `--evidence-dir` (path validated/normalised by `_safe_repo_path`) | `schemas/harness-declaration.schema.json`, `.claude/harness.json` |
| `conformance/fixtures/finds-bug-run/` | immutable fixture (unchanged in v0.5; `schema_version` 0.3.0) | `conformance/fixtures/finds-bug-run/` |
| `conformance/loglint.py` | grammar 0.2 lint CLI/library with G8 schema/digest/replay checks, G10 relative paths, denominators/zero-citation warning | `conformance/loglint.py` |
| `conformance/README.md` | suite usage doc | `conformance/README.md` |
| `conformance/reference-adapter/` | reference adapter fixture | `conformance/reference-adapter/` |
| `conformance/reference-adapter/.claude/harness.json` | adapter declaration | `conformance/reference-adapter/.claude/harness.json` |
| `conformance/reference-adapter/bin/harness` | adapter harness CLI (cache key includes machine-attestation prefix) | `conformance/reference-adapter/bin/harness` |
| `conformance/reference-adapter/src/calc.py` | fixture subject | `conformance/reference-adapter/src/calc.py` |
| `conformance/reference-adapter/tests/test_calc.py` | fixture tests | `conformance/reference-adapter/tests/test_calc.py` |
| `conformance/run.py` | conformance CLI (report schema 0.2.0) | `conformance/run.py` |
| `conformance/selftest.py` | suite self-test with v0.5 fixture, lint/G10, matrix-consistency, schema and cross-document sabotage cases; fails loudly without jsonschema | `conformance/selftest.py` |
| `conformance-report.schema.json` | tooling schema 0.2.0 (adds graph layer) | `conformance/conformance-report.schema.json` |
| `CONTRACTS.md` | normative contracts (matrix, canonical digest, replay-prohibition, durability, attestation, G10 clauses) | `CONTRACTS.md` |
| `Destination` | declaration entity / glossary term | `schemas/harness-declaration.schema.json`, `docs/GLOSSARY.md` |
| `destination.arch`, `destination.device` | optional declaration/resolved destination fields | `schemas/harness-declaration.schema.json`, `schemas/doctor-report.schema.json`, `schemas/verify-result.schema.json` |
| `destination.os` | OS constraint in declaration (latest/exact/comparators, no bare+comparator mix); resolved version in reports | `schemas/harness-declaration.schema.json`, `schemas/doctor-report.schema.json`, `schemas/verify-result.schema.json`, `conformance/canonical.py` |
| `destination.identity_digest` / `destination_identity_digest()` | canonical sha256 over `{id, platform, os}` plus optional device/arch | `schemas/doctor-report.schema.json`, `schemas/verify-result.schema.json`, `conformance/canonical.py` |
| `destination_digest()` | canonical sha256 over resolved destinations sorted by id including identity_digest | `conformance/canonical.py`, `schemas/verify-result.schema.json` |
| `destination_identity_payload()` | canonical payload builder for destination identity | `conformance/canonical.py` |
| G10 scope path rule | repository-relative `scope.reads`/`scope.writes` (backslash-normalised; no absolute/`//`/UNC/`~`/drive/`..`) | `schemas/routing-log-grammar.md`, `conformance/loglint.py` |
| `destructive_sequence()` | destructive check group | `conformance/checks.py` |
| `doctor` | CLI command | `bin/harness`, `conformance/reference-adapter/bin/harness` |
| `doctor-report.schema.json` | layer schema 0.5.0 | `schemas/doctor-report.schema.json` |
| `docs/GLOSSARY.md` | glossary with new matrix/destination/selection terms | `docs/GLOSSARY.md` |
| `docs/HISTORY.md` | decision/history record (historical, unchanged by v0.5) | `docs/HISTORY.md` |
| `docs/RESOLUTIONS-0.4.0.md` | v0.4.0 resolutions (historical, unchanged) | `docs/RESOLUTIONS-0.4.0.md` |
| `docs/RESOLUTIONS-0.5.0.md` | v0.5.0 issue/candidate dispositions (historical record, updated in `b0fb341`/`31f28d3` with enforced rules, governance note and digest-scope clarification) | `docs/RESOLUTIONS-0.5.0.md` |
| `docs/STRAIN-REPORT.md` | v0.1.0 strain report (historical, unchanged) | `docs/STRAIN-REPORT.md` |
| `EVIDENCE-LAYOUT.md` | evidence layout doc with durability and transcripts | `schemas/EVIDENCE-LAYOUT.md` |
| `failure_kind` | routing-record enum/config key incl. `progress_invalid` | `schemas/routing-record.schema.json` |
| `feedback` | verify-result object (bounded) | `schemas/verify-result.schema.json` |
| `flaky_rescued()` | detects any stage with `flaky_passed` to reject replay | `conformance/canonical.py` |
| `full` (profile) | reserved profile name; selects all tiers in order | `schemas/harness-declaration.schema.json` |
| `.github/ISSUE_TEMPLATE/strain-finding.yml` | strain issue form | `.github/ISSUE_TEMPLATE/strain-finding.yml` |
| `.github/workflows/gates.yml` | CI workflow | `.github/workflows/gates.yml` |
| Grammar rules G1–G10 (grammar 0.2) | routing-log sequence rules + G8 digest/schema/replay + G10 relative scope paths + reporting/advisories | `schemas/routing-log-grammar.md`, `conformance/loglint.py` |
| `harness-declaration.schema.json` | layer schema 0.5.0 | `schemas/harness-declaration.schema.json` |
| `hooks` | declaration config key | `schemas/harness-declaration.schema.json` |
| `identity_digest` | resolved destination canonical identity digest | `schemas/doctor-report.schema.json`, `schemas/verify-result.schema.json`, `conformance/canonical.py` |
| `inputs_digest` | routing-record field | `schemas/routing-record.schema.json` |
| `install_claude()`, `install_copilot()`, `install_agentsmd()`, `install_cursor()` | installer functions | `adoption/install-skills.sh` |
| `is_legacy_schema_version()` | recognises 0.1.0–0.4.0 documents | `conformance/canonical.py` |
| `json_flag` | declaration command config | `schemas/harness-declaration.schema.json`, `bin/harness` |
| `Lane` | declaration entity / glossary term | `schemas/harness-declaration.schema.json`, `docs/GLOSSARY.md` |
| `lint()` / `lint_report()` | grammar lint library functions (lint_report returns violations, warnings, stats) | `conformance/loglint.py` |
| `loglint-fixture` | verify tier id | `.claude/harness.json`, `bin/harness` |
| `machine_attestation_payload()` / `machine_attestation_digest()` | canonical attestation payload/digest helpers | `conformance/canonical.py` |
| `machine_attestation.digest` | doctor report canonical attestation digest | `schemas/doctor-report.schema.json`, `conformance/canonical.py` |
| `machine_facts` | declaration/doctor config key | `schemas/harness-declaration.schema.json`, `schemas/doctor-report.schema.json` |
| Managed block / managed markers | `AGENTS.md` guidance construct | `adoption/agents-block.md`, `docs/GLOSSARY.md` |
| Matrix (verification matrix) | lanes × destinations × tiers concept | `CONTRACTS.md`, `docs/GLOSSARY.md`, `schemas/harness-declaration.schema.json` |
| `merge` | routing-record structured merge field | `schemas/routing-record.schema.json` |
| `mode` (`real`/`demo`/`stub`) | verify-result enum | `schemas/verify-result.schema.json` |
| `no_cache_flag` | declaration command config | `schemas/harness-declaration.schema.json` |
| `node.role` (`producer`/`gate`) | routing-record enum | `schemas/routing-record.schema.json` |
| Non-deterministic stage | denylist stage (exact stage id or tier id union) not cached/replayed | `schemas/harness-declaration.schema.json`, `CONTRACTS.md`, `docs/GLOSSARY.md`, `conformance/canonical.py` |
| `os_constraint_matches()`, `os_constraint_satisfiable()` | OS constraint version matching and discrete candidate-version satisfiability helpers (reject contradictory/equal-pin constraints) | `conformance/canonical.py` |
| `parent_node_id` | routing-record field | `schemas/routing-record.schema.json` |
| `parse_stage_id()`, `stage_tier_id()` | matrix stage id parser / tier extractor | `conformance/canonical.py` |
| Pin and local preview | adoption/glossary concept | `adoption/README.md`, `docs/GLOSSARY.md` |
| `platform-guidance.md` | platform/adapter guidance | `adoption/platform-guidance.md` |
| `profile_tiers` | verify-result base tier ids; required for v0.5+ and cross-checked | `schemas/verify-result.schema.json` |
| `progress.schema.json` | layer schema 0.5.0 (readability pass) | `schemas/progress.schema.json` |
| `progress_invalid` | routing-record failure_kind enum member | `schemas/routing-record.schema.json` |
| `progress_missing` | routing-record failure_kind enum member (distinct from invalid) | `schemas/routing-record.schema.json` |
| `Result` dataclass | conformance result type (layer includes graph) | `conformance/checks.py` |
| `resolved_destinations` | doctor/verify-result resolved identity arrays | `schemas/doctor-report.schema.json`, `schemas/verify-result.schema.json` |
| `routing-record.schema.json` | layer schema 0.5.0 (`progress_invalid`, legacy-valid scope paths; G10 enforces relative paths) | `schemas/routing-record.schema.json` |
| `routing-log-grammar.md` | grammar version 0.2 spec (G1–G10) with reporting/advisories | `schemas/routing-log-grammar.md` |
| `run_all()` | conformance tier runner | `conformance/checks.py` |
| `sandbox` | declaration config key (`writable`, `read_only`, `forbidden`, `protected`) | `schemas/harness-declaration.schema.json` |
| `schema_version` | instance document field (examples and reference adapter 0.5.0; immutable fixture 0.3.0) | all schemas |
| `SCHEMAS.md` | schema guide and changelog incl. 0.5.0 and canonical serialization section | `schemas/SCHEMAS.md` |
| `selection` (top-level) | verify-result filtered-run matrix selection | `schemas/verify-result.schema.json` |
| `selection` (stage) | `all`/`targeted` stage selection | `schemas/verify-result.schema.json` |
| `selection_digest()` | canonical sha256 over sorted selection lanes/destinations | `conformance/canonical.py`, `schemas/verify-result.schema.json` |
| `selftest` | verify tier id | `.claude/harness.json`, `bin/harness` |
| `stage_matches_non_deterministic()` | denylist union matcher (exact stage id or tier id) | `conformance/canonical.py` |
| `state.dir` | declaration config key | `schemas/harness-declaration.schema.json` |
| `STATIC`, `BEHAVIORAL` | check registries (9 static, 6 behavioural) | `conformance/checks.py` |
| `TANIKO_VERSION` | adopter pin file convention | `adoption/README.md`, prompts |
| `Target` dataclass | conformance target wrapper | `conformance/checks.py` |
| `tier-loglint-fixture`, `tier-selftest`, `tier-validate` | repo harness subcommands | `bin/harness` |
| `tool-cache.schema.json` | layer schema 0.5.0 (readability pass) | `schemas/tool-cache.schema.json` |
| `transcript.txt` | runner console transcript in evidence layout | `schemas/EVIDENCE-LAYOUT.md` |
| `tree_hash()` | content hash helper | `bin/harness`, `conformance/reference-adapter/bin/harness` |
| `update_agents_index()` | installer marker writer (exact-line stripping) | `adoption/install-skills.sh` |
| `validate` | verify tier id / validator | `.claude/harness.json`, `schemas/validate.py` |
| `validate_agents_index()` | installer exact-own-line fail-closed marker validator | `adoption/install-skills.sh` |
| `verifier/` | verifier evidence directory in layout | `schemas/EVIDENCE-LAYOUT.md` |
| `verify` | CLI command / tier runner | `bin/harness`, `conformance/reference-adapter/bin/harness` |
| `verify-result.schema.json` | layer schema 0.5.0 (matrix stage identity, canonical cache digests, replay prohibitions; conformance enforces order/prefix/skippable/counts and doctor linkage) | `schemas/verify-result.schema.json` |
| `verify_doc_problems()` | cross-document verify-result checks (matrix/profile/selection/stage coverage/order/prefix/verdict/skippable/counts/destination/digest/replay + optional doctor-report attestation/destination linkage, requiring every verify destination in doctor report even when doctor resolved none) | `conformance/checks.py` |
| `Target.runs["doctor_report"]` | memoised doctor report consumed by verify cross-document checks | `conformance/checks.py` |
| `_safe_repo_path()` | normalises backslashes and rejects absolute/UNC/tilde/drive/`..` declaration hint paths | `conformance/checks.py` |
| `verify.destinations` | declaration matrix config key (declared together with lanes) | `schemas/harness-declaration.schema.json` |
| `verify.lanes` | declaration matrix config key (declared together with destinations) | `schemas/harness-declaration.schema.json` |
| `verify.non_deterministic_stages` | declaration denylist config key (union match, no precedence) | `schemas/harness-declaration.schema.json`, `conformance/canonical.py` |
| `verify.profiles`, `verify.tiers`, `verify.budgets` | declaration config keys | `schemas/harness-declaration.schema.json` |
| Zero-citation warning | lint `LOGLINT WARN` for gate activity with no verify_ref | `conformance/loglint.py`, `schemas/routing-log-grammar.md` |
| `_expected_matrix_stages()`, `_selection_problems()`, `_expected_profile_tiers()` | internal cross-document expansion helpers | `conformance/checks.py` |

---

## 13. Glossary

Full definitions live in `docs/GLOSSARY.md`. Short reference (v0.5 additions marked):

| Term | Meaning in this repository |
| --- | --- |
| Adapter | Project-specific implementation of the generic contracts; the toy `conformance/reference-adapter/` is one |
| Adversarial verifier / gate | Separate agent/node whose job is to break producer work before merge |
| Bounded feedback | Size-limited failure output (summary, details, locations, raw refs) re-injectable into model context |
| Budget cap | Maximum attempts/cost; exhaustion is explicit failure with evidence |
| Canonical JSON / digests *(v0.5)* | Canonical serialization (UTF-8, sorted keys, no insignificant whitespace) used for declaration hash, `identity_digest`, `selection_digest`, `destination_digest`, and `machine_attestation.digest`; implemented in `conformance/canonical.py`; conformance recomputes all digests and ties verify identity to the doctor report, lint recomputes identity/selection/destination digests on cited evidence; OS satisfiability uses discrete candidate-version search |
| Checkpoint | Restorable saved state; git refs must be resolved SHAs (7–40 hex) |
| Content assertion | Proof that content flowed (integration tip differs from base, verifier digest reflects non-empty diff) |
| Conformance suite | Three-tier suite in `conformance/` judging a harness against `CONTRACTS.md`; exactly 9 static + 6 behavioural checks (plus 3 destructive), cross-document verify/doctor checks, report schema 0.2.0 |
| Destination *(v0.5)* | Runtime target with stable id, platform, optional device/arch and OS constraint (`latest`, exact, or comparator list; no bare+comparator mixing); adapter resolves to newest matching runtime and records canonical identity/digest in doctor and evidence |
| Doctor | Command checking drift and health; platform-aware when destinations are declared; runs legacy checks otherwise |
| Evidence | Deterministic record (verify-result, doctor-report, routing log); cited docs/logs/transcripts/result bundles must be copied into run-owned directory before cleanup |
| Evidence provisioning | Producer-declared creation of test surface/assertable seams; only executed tests count |
| Fan-out / join | Parallel split with all-of/any-of/quorum join; disjoint write scopes required |
| Harness declaration | Committed `.claude/harness.json` stating toolchain, sandbox, tiers/budgets, commands and optional matrix; schema 0.5.0 |
| Hook | Deterministic pre/post-tool interception point |
| Lane *(v0.5)* | One verification target/configuration in a matrix with stable id, tier subset and destination subset; declarations without lanes expand to one implicit legacy lane with bare stage ids |
| Learned facts | Stabilising repository facts stored in progress records; graduate to instructions/skills |
| Managed block *(v0.5)* | Installer/operator-managed region of `AGENTS.md` bounded by `taniko-managed-start`/`end` markers; idempotent replacement, fail-closed on malformed markers (orphan/reversed/duplicate/inline); project-specific rules stay outside |
| Matrix *(v0.5)* | Optional cross-product of lanes, destinations and tiers; lanes and destinations declared together, every destination referenced; full verification runs every lane on each destination in global tier order; stage ids `<tier>:<lane>/<destination>` with matching structured fields |
| Mode | Verify-result provenance: `real` ran verification; `demo`/`stub` cannot satisfy done-evidence |
| Node | Graph unit of work with inputs, outputs, write scope; roles include producer and gate |
| Non-deterministic stage *(v0.5)* | Stage in the `verify.non_deterministic_stages` denylist; entry matches when equal to exact stage id or tier id (union, no precedence exception); any verdict containing it is never cached or replayed |
| Routing grammar G1–G10 *(v0.5)* | Grammar 0.2: G8 validates/digest-checks cited evidence and rejects flaky-rescued replay; G10 enforces repository-relative `scope.reads`/`scope.writes` paths on new logs while legacy logs remain schema-valid |
| Pin and local preview *(v0.5)* | Pin fixes exact version by tag + content hash; local preview exercises same pin via operator-built content-addressed artifact/sha256 before public release; unstamped dev versions compared by hash, not version |
| Producer | Node that writes code/tests |
| Profile | Named tier subset with own cache key; selects tiers only; `full` is all tiers in order; orthogonal to lane/destination selection |
| Progress record | Per-node gitignored session state (items, decisions, learned, checkpoints); schema 0.5.0 readability pass |
| Ratchet | Turning a repeated mistake into a mechanism that makes it impossible |
| Red→green | Write failing test first, then make it pass; enforceable via evidence pair |
| Reference adapter | Minimal fully conforming Python harness (~255-line CLI, documented as ~300 lines) used as fixture and example; emits v0.5.0 doctor/verify envelopes with machine attestation and cache identity; verdict cache key includes machine-attestation prefix |
| Routing log | Append-only JSONL record of graph routing decisions; schema 0.5.0 (`progress_invalid`, legacy-valid scope paths) + grammar G1–G10 (version 0.2) + G8 schema/digest/duplicate-destination/stage-identity/replay checks + G10 backslash/UNC/tilde/drive/`..` path rejection + denominators/zero-citation warning |
| Sandbox boundary | Declared writable/read-only/forbidden/protected paths enforced outside the model |
| Selection *(v0.5)* | Runtime filter choosing subset of lanes and destinations; recorded in verify-result `selection` and cache digest; filtered evidence never equals full-matrix pass |
| Session state | Gitignored runtime files in `state.dir` (`.agent/`) |
| Skill | Task-shaped instruction file read on demand; five ship in `adoption/skills/` |
| Strain finding | Mismatch discovered by mapping real code onto generic schemas; recorded via issues and strain notes; disposed in resolutions records (v0.4.0 and v0.5.0) |
| Tier | Ordered verification step, cheapest first, fail-fast; UI is first-class `ui` cost class, never an exclusion |
| Tool cache | Content-hash-keyed observation cache; hits served without tool/model; schema 0.5 readability pass |
| Verdict | Exactly `pass`, `fail`, or `error`; confidence is not a verdict |
| Verdict cache / replay | Cached verification keyed by tree content + profile + selection/destination/machine-attestation digests; conformance recomputes digests and ties verify machine attestation/destinations to the doctor report; reference cache key includes attestation prefix; non-deterministic stages and flaky-rescued verdicts never cached/replayed |
| Verification loop | Attempt → deterministic verify → bounded feedback → retry within budgets |
| Verify-result | Pipeline-run evidence envelope (verdict, stages with matching lane/destination fields and conformance-checked order/coverage/counts, feedback, canonical cache/provenance digests, mode, required v0.5+ base `profile_tiers`, selection, resolved destinations that must appear in the doctor report even when doctor resolved none) |
| Worktree | Separate git checkout used for isolated parallel node work |
| Write scope | Exact paths a node may modify; overlapping sibling scopes are a race condition; routing scope paths are repository-relative |
| Tāniko | The product name in prose, with macron; ASCII `taniko` only in machine identifiers (slugs, URNs, file names, URLs) |

---

## 14. Maintenance

| Field | Value |
| --- | --- |
| Atlas version | 1.4 |
| Commit recorded | `f8f1a654e3019c3e6cb5bf5c7ffd3bf949215d9e` on `feature/v0.5-spec` |
| Previous baseline | Version 1.3 at `31f28d319d89625ba6d693abb21c36033757ed4e` (version 1.2 at `b0fb341`; 1.1 at `f847a03`; 1.0 at `7f2f966`) |
| Generation/update date | 2026-12-25 |
| Mode | Incremental update (1.3 → 1.4) from commit range `31f28d3..f8f1a65`; reason: recorded commit is ancestor of HEAD and changes map to identifiable modules (`conformance/checks.py`, `conformance/loglint.py`, `conformance/selftest.py`); `d27135d` committed the prior atlas v1.3 refresh |
| Scope | Entire repository |
| Metric commands | `git ls-files | wc -l`; `git ls-files | xargs wc -l | tail -1`; per-extension `git ls-files '<glob>' | xargs wc -l | tail -1`; `git ls-files '*.md' | wc -l`; `git ls-files '*.py' | wc -l`; `wc -l bin/harness conformance/reference-adapter/bin/harness adoption/install-skills.sh adoption/test-install-skills.sh` |
| Metric delta | Files 63 → 63; total lines 9,005 → 9,020 (7,986 → 7,994 excluding tracked `CODE-ATLAS.md`; atlas itself 1,019 → 1,026 committed lines); Markdown 3,539 → 3,546 (2,520 excluding atlas, unchanged); Python 1,826 → 1,834; JSON/JSONL 2,743 → 2,743; harness scripts 488 → 488; shell 228 → 228 |
| Baseline health | `bin/harness doctor` PASS; `bin/harness verify` `VERDICT: PASS [profile: full, attempt 1/3]` with validate/loglint-fixture/selftest passing; selftest PASS; `adoption/test-install-skills.sh` PASS (six valid modes, seven malformed marker states); `uv run --with jsonschema python3 schemas/validate.py` all six OK; conformance static+behavioral 12 pass, 0 fail, 1 warn (pre-existing no-cache), 2 skip. System `python3` lacks `jsonschema`; `bin/harness` via `uv` works (4.26.0); lint G8, selftest and target routing check fail loudly without it, so standalone baselines used `uv run --with jsonschema` |
| Stale-reference check | No tracked files were deleted or renamed in `31f28d3..f8f1a65`; all previous paths still exist. Updated metric/line counts, selftest case list, largest files, doctor destination linkage wording, `_safe_repo_path` path-safety and `~`-path G10 notes; schemas and conformance check counts remain 9 static / 6 behavioural / 3 destructive |
| Historical records | `docs/HISTORY.md`, `docs/STRAIN-REPORT.md`, `docs/RESOLUTIONS-0.4.0.md`, and `conformance/fixtures/finds-bug-run/` remain unchanged and marked historical/immutable. `docs/RESOLUTIONS-0.5.0.md` was updated in `b0fb341` and `31f28d3` to record enforced v0.5 rules, protected-path governance approval and conformance-vs-lint digest scope; the fixture still carries `schema_version: "0.3.0"` |

### How to regenerate

Invoke the `code-atlas` skill (regenerate mode) and request a fresh atlas from scratch. Change the major version in §14 and append a new revision entry; carry forward prior revision history.

### How to update incrementally

Invoke the `code-atlas` skill asking for an update. Default to an incremental update from the recorded commit to HEAD:

1. Run `git log f8f1a65..HEAD --stat` and `git diff --name-status f8f1a65..HEAD`.
2. Map changed files to affected sections via §6 and §12.
3. Re-read changed files and direct collaborators, patch affected tables/diagrams/index entries, remove stale references.
4. Recompute §1 metrics with the recorded commands.
5. Bump minor version and append a revision entry with date, version, commit range, sections updated, and update-vs-regenerate reason.

### Update triggers

Refresh the atlas when any of these change:

- Contracts in `CONTRACTS.md`.
- Any layer schema or example in `schemas/` (including version bump or new schema), especially matrix/destination/selection/cache fields, doctor attestation, durability rules or routing paths/failure kinds.
- Routing grammar G1–G10 (version 0.2), reporting/advisory rules, canonical digest checks or `conformance/loglint.py`.
- Conformance check inventory, tiers, report schema (currently 0.2.0), `conformance/canonical.py` helpers (including satisfiability), `verify_doc_problems` cross-document/doctor-linkage checks, target routing hints (`conformance.routing_log`/`routing_evidence_dir`) or `conformance/checks.py` interfaces.
- Repository harness declaration/shim, sandbox/protected globs or deny rules.
- Adoption prompt sequence, skills set, installer behaviour/marker validation, `adoption/test-install-skills.sh`, managed block contract or platform guidance.
- CI pipeline stages or release/tag/version policy.
- `docs/RESOLUTIONS-*.md` dispositions, deferred schema work (e.g. escalation/verifier-failure reports deferred to v0.6), or historical/glossary documentation.

### Revision history

| Date | Version | Commit range | Change | Sections updated |
| --- | --- | --- | --- | --- |
| 2026-12-24 | 1.0 | Initial at `7f2f966` | Full atlas generated | All sections |
| 2026-12-24 | 1.1 | `7f2f966..f847a03` | Incremental update for v0.5.0: matrix fields and resolved destination/digest model; doctor attestation; evidence durability/transcripts; routing `progress_invalid` and relative paths; lint denominators/zero-citation; conformance checks and report schema 0.2.0; adoption managed block/platform guidance/fail-closed installer/local preview; v0.5 dispositions and README version; refreshed counts and baseline | Header/§1, §2, §3, §4, §5, §6, §7, §8, §9, §10, §11, §12, §13, §14 |
| 2026-12-25 | 1.2 | `f847a03..b0fb341` | Incremental update for v0.5 enforcement: added `conformance/canonical.py` canonical JSON/digest/OS/stage/denylist helpers; stronger cross-document `verify_doc_problems`, doctor hash/digest checks, replay identity checks, target `routing-grammar-target` via declaration hints (skip without hints); grammar 0.2 G1–G10 with G8 schema/digest/replay checks and loud missing-jsonschema failures; expanded selftest (v0.5 reference adapter, G10/schema/matrix sabotage, loud jsonschema requirement); schemas/contracts/glossary/resolutions refinements; installer exact-own-line fail-closed validation and `adoption/test-install-skills.sh`; refreshed counts and baseline | Header/§1, §2, §3, §4, §5, §6, §7, §8, §9, §10, §11, §12, §13, §14 |
| 2026-12-25 | 1.3 | `b0fb341..31f28d3` | Incremental update closing v0.5 review enforcement gaps: `verify_doc_problems` doctor-report linkage, skippable-tier/counts/order/prefix checks, doctor digest/destination verification; discrete-candidate `os_constraint_satisfiable`; G8 duplicate-destination/stage-identity checks and G10 backslash/UNC/drive rejection; reference cache key attestation prefix; selftest sabotage expansion and selftest/lint/resolutions line-count refresh; updated counts and baseline at `31f28d3` | Header/§1, §2, §4, §6, §7, §8, §9, §10, §11, §12, §13, §14 |
| 2026-12-25 | 1.4 | `31f28d3..f8f1a65` | Incremental update closing doctor destination linkage bypass: `verify_doc_problems` requires every verify resolved destination to exist in doctor report even when doctor resolved none; `_safe_repo_path` normalises backslashes/UNC/tilde; G10 rejects `~`-prefixed paths; selftest adds empty-doctor destination sabotage case; refreshed line counts and baseline at `f8f1a65` | Header/§1, §2, §3, §4, §6, §7, §8, §9, §10, §11, §12, §13, §14 |

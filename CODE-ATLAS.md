# Tāniko Code Atlas

> **Scope:** the Tāniko specification repository at `/Users/ernest/Developer/taniko` as it currently stands on branch `feature/v0.5-spec` at commit `f847a03d79ba7bea5a1e34f3c920e0a78c691bc7` (v0.5.0). This is an incremental update from atlas v1.0 (recorded at `7f2f966`). Historical records and the production fixture remain immutable; current behaviour is defined by `CONTRACTS.md` and the v0.5.0 schemas.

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
| Commit | `f847a03d79ba7bea5a1e34f3c920e0a78c691bc7` on `feature/v0.5-spec` | `git rev-parse HEAD`, `git branch --show-current` |
| Generation date | 2026-12-24 | — |
| Release state | Current version v0.5.0 per `README.md` and schema `$id`s; the existing git tag `v0.4.0` remains at `0c84ea4` | `README.md`, `git tag -l`, `schemas/*.schema.json` |
| Tracked files | 60 | `git ls-files | wc -l` |
| Total lines (tracked) | 6,964 | `git ls-files | xargs wc -l | tail -1` |
| Markdown | 2,473 lines / 25 files | `git ls-files '*.md' | xargs wc -l | tail -1`, `git ls-files '*.md' | wc -l` |
| Python (`.py`) | 1,092 lines / 7 files | `git ls-files '*.py' | xargs wc -l | tail -1`, `git ls-files '*.py' | wc -l` |
| Harness scripts (extensionless Python) | 457 lines / 2 files (`bin/harness`, `conformance/reference-adapter/bin/harness`) | `wc -l bin/harness conformance/reference-adapter/bin/harness` |
| Shell | 163 lines / 1 file (`adoption/install-skills.sh`) | `wc -l adoption/install-skills.sh` |
| JSON / JSONL | 2,598 lines / 21 files | `git ls-files '*.json' '*.jsonl' | xargs wc -l | tail -1` |
| YAML | 173 lines / 2 files | `git ls-files '*.yml' | xargs wc -l | tail -1` |
| Executable tooling total | 1,712 lines (1,092 `.py` + 457 harness scripts + 163 shell) | Sum of the three rows above |
| Layer schemas | 6 (`harness-declaration`, `doctor-report`, `progress`, `tool-cache`, `verify-result`, `routing-record`), schema set version 0.5.0 | `schemas/*.schema.json` |
| Tooling schema | 1 (`conformance/conformance-report.schema.json`, version 0.2.0) | `conformance/conformance-report.schema.json` |
| Schema examples | 6, one per layer schema, all updated to `schema_version: "0.5.0"` | `schemas/examples/*.example.json` |
| Third-party dependencies | 1 (`jsonschema`); otherwise Python 3.10+ stdlib, git 2.30+, POSIX shell | `.claude/harness.json`, `bin/harness`, `.github/workflows/gates.yml` |
| Conformance checks | 18 possible: 9 static, 6 behavioural, 3 destructive | `conformance/checks.py` (`STATIC`, `BEHAVIORAL`, `destructive_sequence`) |
| Self-test fixtures | 4 suite fixtures (clean reference adapter + 3 sabotaged variants) plus routing-lint positive/zero-citation/truncated assertions and v0.5 schema negative cases | `conformance/selftest.py` |
| Reference adapter unit tests | 3 `unittest` cases | `conformance/reference-adapter/tests/test_calc.py` |
| Routing fixture | 22 records, 3 referenced verify-result documents; unchanged, immutable production evidence | `conformance/fixtures/finds-bug-run/` |
| Entry points | `bin/harness`, `schemas/validate.py`, `conformance/run.py`, `conformance/selftest.py`, `conformance/loglint.py`, `adoption/install-skills.sh` | Repository files |
| Build platforms | No compiled build. Python 3.10+ locally; CI uses Ubuntu with Python 3.12 | `.claude/harness.json`, `.github/workflows/gates.yml` |

### Baseline checks at `f847a03` (atlas generation)

| Command | Result |
| --- | --- |
| `bin/harness doctor` | `PASS` for `python3: 3.11.15 (require >=3.10)`, `git: 2.49.0 (require >=2.30)`, `jsonschema: 4.26.0`, `git-repo: present`, `state-dir: .agent writable` |
| `bin/harness verify` | `VERDICT: PASS [profile: full, attempt 1/3]`; evidence: `validate PASS | loglint-fixture PASS | selftest PASS` (exit 0) |
| `python3 conformance/loglint.py conformance/fixtures/finds-bug-run/routing.jsonl --evidence-dir conformance/fixtures/finds-bug-run` | `LOGLINT PASS (grammar 0.1): 22 records, brackets balanced; evidence refs: 3 of 3 unique resolved (12 citation(s); 2 gate citation(s))` (exit 0) |
| `uv run --quiet --with jsonschema python3 conformance/run.py --repo . --tiers static,behavioral` | `12 pass, 0 fail, 1 warn, 2 skip`; `VERDICT: CONFORMANT (with warnings)` (exit 0). The warn is the pre-existing `verify-replay-fast` no-cache warning; skips are `forbidden-untracked` (no forbidden paths declared) and `profile-separation` (no profiles declared) |
| `python3 schemas/validate.py` | **Known host caveat:** plain system `python3` lacks `jsonschema` (`ModuleNotFoundError: No module named 'jsonschema'`), so standalone invocation fails on this host; `bin/harness` succeeds via its inline `uv` dependency (`jsonschema 4.26.0`) |
| `python3 conformance/selftest.py` | Same known caveat on this host when invoked with system `python3`; it passes under the harness interpreter (`bin/harness verify` reports `selftest PASS`) |

---

## 2. Architectural Overview

### What the system solves

Tāniko is a **specification repository**, not an agent engine. It defines and tests a three-layer architecture that keeps coding agents honest and parallel work safe (`README.md`, `CONTRACTS.md`):

1. **Harness** — declared toolchain, `doctor` drift/health checks, platform-aware checks, sandbox boundaries, state persistence, observation cache, canonical instructions, hooks.
2. **Loop** — deterministic `verify` with ordered tiers, optional verification matrix (lanes × destinations), selection-aware caching, fail-fast bounded feedback, attempt budgets, self-identifying durable evidence, tamper isolation.
3. **Graph** — typed node interfaces, write-set-disjoint fan-out, bounded cycles with escalation, content assertions, adversarial verification gates, replayable routing logs with repository-relative paths.

The repository ships the **contracts**, the **evidence schemas**, a **conformance judge**, a **sequence grammar and lint**, an **adoption kit** and historical decision records. Adopters write their own project-specific adapters against the contracts; the suite judges them.

v0.5.0 landed from multi-scheme, multi-platform adoption evidence (`docs/RESOLUTIONS-0.5.0.md`). It adds the optional verification matrix (`verify.destinations`, `verify.lanes`, `verify.non_deterministic_stages`), resolved destination identity and cache digests, doctor machine attestation, durable evidence/transcripts, `progress_invalid`, canonical routing paths, lint denominators/zero-citation warnings, expanded conformance and self-test coverage, and adoption guidance for managed `AGENTS.md` blocks, platform details and local preview/pin semantics.

### Architectural patterns present

| Pattern | Where it appears |
| --- | --- |
| Contract-first specification | `CONTRACTS.md` normative MUST clauses; each conformance check carries a `contract_ref` |
| Executable specification | `conformance/checks.py` turns contract clauses into checks with exit codes; `conformance/reference-adapter/` is specification-by-example |
| Schema + grammar split | JSON Schema validates each record (`schemas/*.schema.json`); `schemas/routing-log-grammar.md` and `conformance/loglint.py` enforce cross-record rules G1–G9 |
| Self-conformance | The repository carries its own `.claude/harness.json`, `.claude/settings.json`, `AGENTS.md` and `bin/harness` |
| Ratchet | Incidents become mechanisms: rules enforced by mechanism rather than prose (`docs/HISTORY.md` §2–§3) |
| Pinned outside judge | Adopters clone Tāniko at a tag from `TANIKO_VERSION` into `../taniko`, outside the adopter sandbox (`adoption/README.md`, all adoption prompts) |
| Evidence provenance & durability | `mode` real/demo/stub, `profile_tiers`, `cache.replayed`/selection/destination/machine digests, `declaration.sha256`, `machine_attestation.digest`, `git_ref` SHA patterns, `failure_kind` enums, evidence copied into run-owned directory before cleanup |
| Matrix orthogonal to profile | A named profile selects tiers only; lane/destination selection is a separate runtime filter recorded in evidence and cache identity |
| Fail-fast cost ordering | Ordered verify tiers in `.claude/harness.json`, `bin/harness`, reference adapter and destructive conformance checks |

### Major modules / layers

| Layer | Purpose | Key files |
| --- | --- | --- |
| Contracts | Normative Harness, Loop, Graph and cross-layer requirements, diagnosis rule, conformance checklist | `CONTRACTS.md` |
| Layer schemas | Six versioned JSON Schemas (0.5.0) and normative-in-spirit examples | `schemas/*.schema.json`, `schemas/examples/`, `schemas/SCHEMAS.md`, `schemas/validate.py` |
| Routing grammar | Sequence rules G1–G9, reporting/advisory rules and denominator semantics | `schemas/routing-log-grammar.md`, `conformance/loglint.py` |
| Evidence layout | Informative on-disk run directory convention with durability and transcripts | `schemas/EVIDENCE-LAYOUT.md` |
| Conformance suite | Static, behavioural and destructive checks, CLI and report schema 0.2.0 | `conformance/checks.py`, `conformance/run.py`, `conformance/conformance-report.schema.json`, `conformance/README.md` |
| Self-test | Proves the suite passes a conforming adapter, catches sabotages, exercises lint reporting/schema negative cases | `conformance/selftest.py` |
| Reference adapter | Minimal conforming Python harness and toy app used as fixture (still emits `schema_version: 0.3.0`) | `conformance/reference-adapter/` |
| Fixture | Immutable anonymised production routing log and three verify-results (unchanged in v0.5) | `conformance/fixtures/finds-bug-run/` |
| Repository self-harness | Declaration (0.5.0), shim, deny rules, canonical agent instructions | `.claude/harness.json`, `.claude/settings.json`, `bin/harness`, `AGENTS.md` |
| Adoption kit | Four phased prompts, five skills, POSIX installer with fail-closed marker validation, managed block and platform guidance | `adoption/README.md`, `adoption/prompts/`, `adoption/skills/`, `adoption/install-skills.sh`, `adoption/agents-block.md`, `adoption/platform-guidance.md` |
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

- v0.5.0 is now landed on `feature/v0.5-spec`; `README.md` declares v0.5.0 current and says the next revision waits for new real-world adoption evidence. Historical records (`docs/HISTORY.md`, `docs/STRAIN-REPORT.md`, `docs/RESOLUTIONS-0.4.0.md`) and `conformance/fixtures/finds-bug-run/` were not edited by v0.5 (`docs/RESOLUTIONS-0.5.0.md`).
- The reference adapter and fixture still carry `schema_version: "0.3.0"` in their documents while the layer schemas are 0.5.0 (`conformance/reference-adapter/.claude/harness.json`, `conformance/fixtures/finds-bug-run/routing.jsonl`). The schema `schema_version` field is pattern-checked, so validation accepts them. The fixture is immutable; the reference adapter still serves as the conforming fixture example.
- The repository's own `.claude/harness.json` and `bin/harness` envelopes use `schema_version: "0.5.0"`; `bin/harness` does not declare lanes/destinations, so it is a legacy single-target declaration (`matrix-consistent` reports "legacy single-target declaration: one implicit lane, bare stage ids").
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
| Routing-log lint | `python3 conformance/loglint.py <routing.jsonl> [--evidence-dir <run-dir>] [--schema-dir <dir>]` |
| Adoption installer | `adoption/install-skills.sh --tool claude|copilot|codex|opencode|cursor|all [--target DIR] [--user]` |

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
| Verification matrix | `verify.destinations` and `verify.lanes` in the declaration; optional `verify.non_deterministic_stages`; legacy declarations without lanes expand to one implicit lane with bare stage ids |
| Profiles vs selection | `verify.profiles` selects tiers only (`full` reserved, always all tiers in order); lane/destination selection is a separate runtime filter recorded in `verify-result.selection` and cache keys |
| Sandbox boundary | `.claude/harness.json` `sandbox.writable`, `read_only`, `forbidden`, `protected`; `.claude/settings.json` deny rules mirror protected globs |
| State location | `.claude/harness.json` `state.dir` (`.agent`); gitignored by `.gitignore` |
| Machine-specific values | Declaration `machine_facts` keys interpolated as `${machine.<key>}` at runtime; no machine facts are declared in this repository's declaration |
| Required vs adapter sections | Declaration requires `schema_version`, `toolchain`, `sandbox`, `verify`, `commands`; adapter-specific sections (`lint`, `graph`, `sources`, `workspace`) belong in adapter config files, and the declaration schema rejects unknown top-level fields (`CONTRACTS.md`, `adoption/platform-guidance.md`) |
| Schema version | Each schema `$id` (`urn:taniko:schema:<name>:0.5.0`); instance documents carry `schema_version`; `schemas/SCHEMAS.md` deliberately avoids repeating the version in prose |
| CLI flags | `--json` selects machine-readable envelopes (`commands.json_flag`); `--no-cache` is declared by adopters that implement verdict caching (this repo omits it because `bin/harness` has no cache) |

### Dev/Test/Staging/Prod differences

None in the repository runtime. Local execution uses an environment-supplied `python3` and `jsonschema`; `bin/harness`'s shebang (`#!/usr/bin/env -S uv run --quiet --script`) with inline PEP 723 metadata supplies `jsonschema` when `uv` is present (`bin/harness` lines 1–5). CI runs the same scripts on `ubuntu-latest` with Python 3.12 and `pip install jsonschema` (`.github/workflows/gates.yml` lines 9–27). On the atlas generation host, plain `python3` lacks `jsonschema` while `bin/harness` supplies 4.26.0 through `uv`; the conformance baseline was therefore run through `uv run --quiet --with jsonschema python3 conformance/run.py ...`.

### Feature flags

No feature flags. The mode-like seams are schema fields and declaration options: `verify-result.mode` (`real` | `demo` | `stub`), declared `verify.profiles`, optional `verify.destinations`/`verify.lanes`/`verify.non_deterministic_stages`, optional `conformance.probe_file`, and optional `commands.no_cache_flag`.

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
```

Requirements: Python 3.10+, `jsonschema`, git 2.30+. On hosts where system `python3` lacks `jsonschema`, use `bin/harness` (via `uv`) or `uv run --with jsonschema ...`.

---

## 4. Security & Identity

| Concern | Implementation | Evidence |
| --- | --- | --- |
| Authentication providers | N/A — no service, login or token flow in this repository | Repository scan |
| Authorization model | Agent-CLI permission layer denies Write/Edit on gate paths; harness declaration declares sandbox globs; conformance checks declaration protection and textual deny-rule coverage | `.claude/settings.json`, `.claude/harness.json` `sandbox`, `conformance/checks.py` `check_declaration_protected`, `check_tamper_rules`, `check_state_gitignored` |
| Protected paths (repo) | `.claude/**`, `schemas/*.schema.json`, `conformance/**`, `.github/**` | `.claude/harness.json`, `.claude/settings.json`, `AGENTS.md` |
| Writable paths (repo) | `docs/**`, `adoption/**`, `README.md` | `.claude/harness.json` |
| Forbidden paths (repo) | None declared; conformance `forbidden-untracked` SKIPs when absent | `.claude/harness.json`, `conformance/checks.py` lines 255–266 |
| Token storage / refresh | N/A | — |
| Secret handling | No secrets in repository. Doctor reports avoid personal machine-fact values and include only key/status/source; issue template requires redaction; `AGENTS.md` forbids origin-project identifiers | `schemas/SCHEMAS.md`, `schemas/doctor-report.schema.json`, `.github/ISSUE_TEMPLATE/strain-finding.yml`, `AGENTS.md` |
| Transport security | N/A (local files and git only; GitHub Actions/issue template hosted externally) | — |
| State isolation | Session state in `.agent/`, gitignored, never committed; runtime attempt counter stored in `.agent/attempts.json` | `.gitignore`, `.claude/harness.json`, `bin/harness` lines 159–170 |
| Evidence durability | Cited verify-results, result bundles, logs, progress records and runner transcripts are copied into a run-owned evidence directory before worktree/runner cleanup; cited paths must resolve after cleanup | `CONTRACTS.md` §2 Evidence durability, `schemas/EVIDENCE-LAYOUT.md` lines 29–37 |
| Machine attestation | Doctor computes `machine_attestation.digest` over declaration hash, toolchain results, machine-fact presence and sorted resolved destination identities; verify-results may copy it into the cache key | `schemas/doctor-report.schema.json`, `schemas/verify-result.schema.json`, `CONTRACTS.md` §2 Verdict replay |

### Security-sensitive hotspots

- **Tamper isolation is declared, only textually cross-checked.** `conformance/README.md` "Honest limits" states actual enforcement lives in the agent CLI permission layer; `check_tamper_rules` is a best-effort textual check against `.claude/settings.json`.
- **Destructive check writes the probe file.** `destructive_sequence` in `conformance/checks.py` appends invalid code to `conformance.probe_file`, runs verify, then restores bytes in `finally`; it refuses dirty trees and probe files outside `sandbox.writable`.
- **Anti-fabrication lint.** `loglint.py` G8 resolves every `verify_ref` under `<evidence-dir>/verify-results/`, validates the document against `verify-result.schema.json`, and requires `started_at` within the run window ±300 s. Lint now reports checked/resolved denominators and warns when gate activity cites zero evidence.
- **Immutability rules.** `AGENTS.md` declares `conformance/fixtures/finds-bug-run/` immutable anonymised production evidence and freezes schema/check changes pending real-world strain evidence. v0.5 left that fixture and historical records (`HISTORY.md`, `STRAIN-REPORT.md`, `RESOLUTIONS-0.4.0.md`) untouched (`docs/RESOLUTIONS-0.5.0.md`).
- **Managed-block fail-closed handling.** `adoption/agents-block.md` requires failing closed on orphan, reversed, duplicate or non-exact-line markers; `adoption/install-skills.sh` validates skills-index markers and exits 2 without writing `AGENTS.md` when malformed.
- **Strain findings are sanitised.** Issue form requires a confidentiality checkbox and forbids private consumer names, internal paths, source excerpts and confidential data.

---

## 5. Networking & External Integrations

No runtime networking exists. The repository is local scripts, schemas, Markdown and git history. Tooling integrations:

| Integration | Purpose | Authentication | Client / mechanism | Endpoints / target | Consuming components |
| --- | --- | --- | --- | --- | --- |
| Git / GitHub | Hosting, CI triggers, issue intake, tag pinning | Repository owner credentials outside this repo; no credentials consumed by scripts | `git` CLI, GitHub Actions, GitHub issue forms | `github.com` repository and Actions runners (no URL hardcoded in scripts) | `.github/workflows/gates.yml`, `.github/ISSUE_TEMPLATE/strain-finding.yml`, `bin/harness` tree hash, installer/git clone instructions |
| `uv` | Supplies `jsonschema` to `bin/harness` via inline script metadata and lets local conformance run without system-package install | None | Shebang `uv run --quiet --script` | Local package index / installed environment | `bin/harness` |
| `jsonschema` PyPI package | Draft 2020-12 schema validation | None | Python library | Local Python environment; CI `pip install jsonschema` | `schemas/validate.py`, `conformance/checks.py`, `conformance/loglint.py`, `conformance/selftest.py`, `bin/harness` tier validation |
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
| Harness declaration | Committed config | Declares Python/git toolchain, sandbox writable/protected globs, `.agent` state dir, three verify tiers and budgets (legacy single-target; schema_version 0.5.0) | Read by `bin/harness`, `conformance/run.py`, checked by conformance | `.claude/harness.json` |
| Agent deny rules | Permission config | Deny Write/Edit to all protected globs | Enforced by agent CLI; textually cross-checked by conformance | `.claude/settings.json` |
| Harness shim | CLI entry point | Implements `doctor`, `verify`, `tier-*`; hashes tree content; runs tiers fail-fast; emits schema-shaped 0.5.0 envelopes; tracks attempts | Reads `.claude/harness.json`; invokes `schemas/validate.py`, `conformance/loglint.py`, `conformance/selftest.py` | `bin/harness` |
| Schema validator | CLI / validation script | Checks six schemas against Draft 2020-12 and each example against its schema; prints `OK` or errors | Reads `schemas/*.schema.json`, `schemas/examples/` | `schemas/validate.py` |
| Layer schemas | Data contracts (0.5.0) | Define `harness-declaration` (matrix fields), `doctor-report` (attestation/resolved destinations), `progress`, `tool-cache`, `verify-result` (selection/resolved destinations/cache digests), `routing-record` (`progress_invalid`, relative paths) | Validated by `validate.py`, `checks.py`, `loglint.py`, `bin/harness` envelopes | `schemas/*.schema.json` |
| Schema examples | Normative-in-spirit samples | Show an iOS matrix declaration with lanes/destinations/non-deterministic stage, plus 0.5.0 runtime examples for all five runtime documents | Validated by `schemas/validate.py`; used by selftest negative cases | `schemas/examples/*.example.json` |
| Schema guide | Documentation | Explains schema relationships, design decisions, versioning policy, validation, non-coverage and 0.5.0 changelog | Links `CONTRACTS.md`, `GLOSSARY.md`, `RESOLUTIONS-0.5.0.md` | `schemas/SCHEMAS.md` |
| Routing grammar | Sequence specification | Defines G1–G9, denominator/zero-citation reporting and advisory rules (including durable evidence and repository-relative paths) | Enforced by `conformance/loglint.py`; referenced by adoption prompts | `schemas/routing-log-grammar.md` |
| Evidence layout | Informative layout doc | Describes `<state-dir>/graph/<run-id>/` structure including node transcripts, `verifier/` directory and evidence durability before cleanup | Referenced by `CONTRACTS.md`, routing grammar and adoption prompts | `schemas/EVIDENCE-LAYOUT.md` |
| Conformance library | Python module | Defines `Result`, `Target`, 9 static checks (including matrix consistency and routing grammar fixture), 6 behavioural checks and `destructive_sequence`; memoises command runs | Invoked by `conformance/run.py` and `conformance/selftest.py` | `conformance/checks.py` |
| Conformance CLI | CLI entry point | Parses repo/declaration/tier flags; runs checks; prints text or JSON conforming to conformance-report schema 0.2.0; exits 0/1/2 | Calls `checks.run_all`; imports `checks.py` | `conformance/run.py` |
| Conformance report schema | Tooling schema (0.2.0) | Validates `--json` conformance reports; adds `graph` to check `layer` enum | Used by `run.py` output contract and `selftest.py` | `conformance/conformance-report.schema.json` |
| Self-test | Test runner / fixture builder | Copies reference adapter to temp git repos, creates 3 sabotaged variants, runs suite with all tiers, validates clean JSON report, tests loglint denominators/zero-citation/truncation and v0.5 schema negative cases | Invokes `conformance/run.py` and `loglint.py`; uses `conformance/reference-adapter/`; validates with `jsonschema` when importable | `conformance/selftest.py` |
| Reference adapter harness | Specification-by-example CLI | Implements doctor, full/quick verify, tree-content verdict cache with profile key, bounded feedback, error-vs-fail, schema envelopes (still `schema_version: 0.3.0`) | Runs `src/calc.py` compile tier and `tests/test_calc.py`; reads its own `.claude/harness.json` | `conformance/reference-adapter/bin/harness` |
| Reference adapter declaration | Declared harness config | Declares static/unit tiers, quick profile, probe file `src/calc.py`, sandbox writable/protected | Read by reference harness and conformance suite | `conformance/reference-adapter/.claude/harness.json` |
| Reference adapter sample code | Toy subject | `add` and `divide` functions used as probe target | Verified by tier static and unit | `conformance/reference-adapter/src/calc.py` |
| Reference adapter unit tests | 3 `unittest` cases | Test `add`, `divide`, division-by-zero | Run by reference harness unit tier | `conformance/reference-adapter/tests/test_calc.py` |
| Reference adapter instructions | Canonical rules file | Echoes verify completion rule and protected `.claude/`, `bin/`, `tests/` | Read by agent sessions in fixture | `conformance/reference-adapter/AGENTS.md` |
| Production fixture | Immutable test data | 22-line routing log of a two-node fan-out where a verifier found a bug, plus 3 verify-results; unchanged in v0.5 | Linted by `conformance/loglint.py` and conformance `routing-grammar-fixture`; used by repo harness `loglint-fixture` tier and CI | `conformance/fixtures/finds-bug-run/` |
| Routing-log lint | CLI / library | Parses JSONL, validates records/schemas and G1–G9; reports denominators and warns on zero-citation gate activity; resolves evidence refs and checks timestamp plausibility | Reads routing log, optional evidence dir and `schemas/verify-result.schema.json` | `conformance/loglint.py` |
| Conformance README | Usage guide | Explains tiers (including matrix consistency and routing grammar fixture), statuses, reference adapter, expanded self-test, honest limits | Referenced by prompts and adopters | `conformance/README.md` |
| Adoption README | Adoption guide | Explains model, pinned outside clone, local preview/pin semantics, prompt sequence, skills, installer fail-closed markers, guidance links, cost expectations, strain notes | Links prompts, skills, `agents-block.md`, `platform-guidance.md`, `CONTRACTS.md`, schemas, history | `adoption/README.md` |
| Managed `AGENTS.md` block | Adoption guidance | Canonical generic operating rules block with `taniko-managed-start`/`end` markers, idempotent merge contract, fail-closed malformed-marker handling, separation from skills markers | Copy-paste guidance for adopters; complementary to `install-skills.sh` | `adoption/agents-block.md` |
| Platform guidance | Adoption guidance | Dispositions/guidance for macOS UI automation prerequisites, test-only dependency checks, Xcode lifecycle, derived-data ownership and optional configuration sections | Referenced by issue dispositions in `docs/RESOLUTIONS-0.5.0.md` | `adoption/platform-guidance.md` |
| Adoption prompts | Phased agent procedures | Four prompts: harness+loop, graph foundations, graph gates, first real run; each phase ends with gate output and stop | Reference contracts/schemas/suite at `../taniko`; invoke skills; require strain notes | `adoption/prompts/1-implement-harness-and-loop.md`, `2a-graph-foundations.md`, `2b-graph-gates.md`, `3-first-real-run.md` |
| Adoption skills | Task-shaped instructions | Five review/build rituals with YAML frontmatter and incident-derived rules | Installed by `install-skills.sh`; consulted by prompts | `adoption/skills/*/SKILL.md` |
| Skill installer | POSIX shell CLI | Installs five skills for claude/copilot/codex/opencode/cursor/all; validates skills-index markers fail-closed before writing; idempotently updates `AGENTS.md` marker block; validates args | Reads `adoption/skills/`; writes target skill dirs; smoke-tested in CI | `adoption/install-skills.sh` |
| CI workflow | GitHub Actions workflow | Runs three gates, doc-title guard, repo harness front door, installer smoke test across six modes | Invokes validators, selftest, loglint, `bin/harness verify`, installer | `.github/workflows/gates.yml` |
| Issue template | GitHub issue form | Collects sanitised strain finding with required confidentiality confirmation | Feeds next-revision evidence | `.github/ISSUE_TEMPLATE/strain-finding.yml` |
| History | Decision record (historical, unchanged by v0.5) | Records codebase origins, principles, 18 lessons, measured baselines, backlog, v0.5 docket, current state | Linked from README and docs | `docs/HISTORY.md` |
| Glossary | Terminology reference | Defines every specialised term; adds destination, lane, matrix, selection, non-deterministic stage, managed block, pin/local preview; states Tāniko spelling rule | Linked from README, contracts, schemas, docs | `docs/GLOSSARY.md` |
| Strain report | Historical record (immutable, unchanged by v0.5) | Maps v0.1.0 schemas against first real harness; buckets gaps, adapter details, shortfalls | Precedes v0.2.0 changes | `docs/STRAIN-REPORT.md` |
| v0.4.0 resolutions | Historical record (immutable, unchanged by v0.5) | Disposes of 11 graph-build strain findings: schema changes, grammar artifact, advisories, deferrals | Precedes v0.4.0 release | `docs/RESOLUTIONS-0.4.0.md` |
| v0.5.0 resolutions | Historical record of v0.5 formation | Disposes issues #2–#15 and every History §6–§7 candidate/backlog item; records frozen v0.5 interface decisions, deferrals and umbrella closure | Records why v0.5.0 schemas/contracts/adoption guidance look as they do | `docs/RESOLUTIONS-0.5.0.md` |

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
| `HarnessDeclaration` | `schema_version`, `toolchain`, `sandbox`, `verify`, `commands` | `additionalProperties: false`; `commands.doctor`/`verify` argv arrays; `verify.profiles` forbids `full` and selects tiers only; `verify.tiers` min 1 ordered with cost classes static/build/unit/integration/ui/expensive; `verify.budgets.max_attempts_total` required; sandbox precedence `protected > forbidden > read_only > writable`. Optional matrix: `verify.destinations` (unique ids, required `id` slug, `platform` slug, `os` constraint latest/version/range; optional `device`, `arch`) and `verify.lanes` (required `id`, `tiers`, `destinations`; optional `description`); lanes require destinations (`allOf`); `verify.non_deterministic_stages` is a unique list of bare tier ids or `<tier>:<lane>/<destination>` ids. Legacy declaration without lanes expands to one implicit lane with bare stage ids. Required sections only the five above; adapter sections live in adapter config. | `schemas/harness-declaration.schema.json` |
| `DoctorReport` | `schema_version`, `generated_at`, `status`, `checks` | `status` ok/warn/drift/error; checks kind tool/resource/path/capacity/file/other, status pass/warn/fail/error, optional `platform` and `destination` slugs; declaration path/sha256; summary max 1000; machine facts keys/status/source only. Optional `resolved_destinations` (min 1 of `resolved_destination`: id/platform/os/identity_digest required, optional device/arch); optional `machine_attestation.digest` (sha256 over declaration hash, toolchain results, machine-fact presence statuses and resolved destination identities sorted by id); `allOf` requires `machine_attestation` when `resolved_destinations` is present. Platform-aware checks run only for configured destination/platform; legacy declarations keep legacy checks. | `schemas/doctor-report.schema.json` |
| `Progress` | `schema_version`, `session_id`, `task`, `updated_at`, `items` | Item status pending/in_progress/done/blocked/abandoned; `evidence_ref` justifies done; decisions and learned facts bounded; checkpoint `$def` id + git_ref. v0.5 readability pass to descriptions; no semantic field change. | `schemas/progress.schema.json` |
| `ToolCache` | `schema_version`, `entries` | Entry key `{tool}:{args_digest}`; inputs map path/content sha256; either `output` or `output_ref`; stats lookups/hits/misses/tokens_saved_total. v0.5 readability pass to descriptions; no semantic field change. | `schemas/tool-cache.schema.json` |
| `VerifyResult` | `schema_version`, `id`, `verdict`, `profile`, `stages`, `attempt`, `started_at`, `duration_ms`, `exit_code` | Verdict pass/fail/error; stage verdict adds skipped; stage `id` pattern allows bare tier id or `<tier>:<lane>/<destination>`, and a matrix id requires structured `lane` + `destination` (`allOf`); stage `selection` remains `all`/`targeted`; fail requires `failed_stage` + `feedback` (summary 500/details 4000/locations 20/raw_refs 5); `mode` real/demo/stub; `profile_tiers` is base tier ids in declaration order (cross-checked against declaration); top-level `selection` requires both `lanes` and `destinations` (min 1 unique slugs), filtered evidence never cited as full-matrix pass; `resolved_destinations` uses `resolved_destination`; cache adds `selection_digest` (required with selection), `destination_digest` (required with resolved_destinations), `machine_attestation_digest` (copied from doctor); all 64-hex sha256 patterns. | `schemas/verify-result.schema.json` |
| `RoutingRecord` | `schema_version`, `run_id`, `seq`, `at`, `node`, `event` | Events enter/exit/route/spawn/join/retry/escalate/rollback/fail; node type model/code/gate/fanout/join/human; optional node role producer/gate; conditionals require decision on route, attempt on retry, parent_node_id on spawn; `git_ref` `^[0-9a-f]{7,40}$`; `inputs_digest` 64 hex; `failure_kind` enum now includes `progress_invalid` between `progress_missing` and `merge_conflict`, with canonical lowercase snake_case spelling required; merge target/result_ref; `scope.reads`/`scope.writes` paths must be repository-relative (no leading `/`, no `..` segment); `detail` must use repository-relative paths when naming files. | `schemas/routing-record.schema.json` |
| `ConformanceReport` | `schema_version`, `target`, `generated_at`, `tiers_run`, `summary`, `checks` | Version 0.2.0; summary pass/fail/warn/skip counts; check layer enum harness/loop/graph/state/instruction, tier static/behavioural/destructive, contract_ref detail bounds | `conformance/conformance-report.schema.json` |
| `Checkpoint` (`$def` in progress) | `id`, `git_ref` | Used by progress items and `last_checkpoint`; routing record has its own checkpoint with SHA pattern | `schemas/progress.schema.json` |
| `Grammar G1–G9` | — | Cross-record constraints: dense seq, nondecreasing time, balanced brackets, root exit closes log, spawn-before-enter, checkpoint on model/root enter, disjoint sibling writes, evidence resolves+plausible, conditional payloads. Lint reports records inspected, unique refs resolved/citations, gate citations; warns `LOGLINT WARN` when gate activity has zero evidence citations; warning does not change exit code. | `schemas/routing-log-grammar.md`, `conformance/loglint.py` |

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
├── --evidence-dir <run-dir>                # enables G8 + resolution denominators
└── --schema-dir <dir>                      # default ../schemas

adoption/install-skills.sh --tool <tool>
├── --target <dir>                          # default current directory
└── --user                                  # claude only: ~/.claude/skills
```

| Interface surface | State displayed | State mutated |
| --- | --- | --- |
| `bin/harness doctor` | Toolchain versions, jsonschema health, git repo, state-dir writability; declaration path/sha256 and schema_version 0.5.0 in JSON | Creates `.agent/` and probes writability (`.agent/.probe` removed) |
| `bin/harness verify` | Stage verdicts/durations, profile `full`, attempt number/max, feedback, `mode: real`, schema_version 0.5.0 | `.agent/attempts.json` (reset on pass, incremented on fail keyed by tree hash) |
| `conformance/run.py` | Check results with status/detail/contract_ref; JSON report schema 0.2.0 | Non-destructive by default; destructive tier temporarily corrupts and restores `probe_file`; behavioural tier runs target harness commands |
| `conformance/loglint.py` | Rule violations, `LOGLINT WARN`, denominator line (`evidence refs: X of Y unique resolved (...)`), records/gate citation counts | Read-only |
| `conformance/selftest.py` | Clean fixture, 3 sabotage outcomes, lint fixture/zero-citation/truncated, schema negative cases | Temp directories only |
| `adoption/install-skills.sh` | Installed paths and next-step message; errors on malformed markers | Copies skill files into target tool dirs; rewrites marker block in `AGENTS.md`, but validates markers fail-closed before any write |
| GitHub strain issue form | Fields for version, context, area, classification, Needed/Offered/Implemented, delta, optional evidence, confidentiality checkbox | Creates GitHub issue |

---

## 8. User Stories & Flows

### US-1 — Declare and verify a harness (adopter)

> As an adopting engineer, I can declare my toolchain, sandbox, verify tiers, optional verification matrix and commands in `.claude/harness.json`, so that external tools can check drift, protection and verification without adapter-specific knowledge.

- **Flow:** `adoption/prompts/1-implement-harness-and-loop.md` Phase 0–1 → write declaration against `schemas/harness-declaration.schema.json` → run `conformance/run.py --repo . --tiers static`. For multi-lane work, declare `verify.destinations` and `verify.lanes` (lanes require destinations), optional `verify.non_deterministic_stages`; a legacy declaration without lanes expands to one implicit lane with bare stage ids.
- **Implementing files:** `schemas/harness-declaration.schema.json`, `conformance/checks.py` (`check_declaration`, `check_profiles_consistent`, `check_matrix_consistent`, `check_state_gitignored`, `check_declaration_protected`, `check_instructions_present`, `check_tamper_rules`), `adoption/platform-guidance.md`.
- **Validation points:** `additionalProperties: false`, required sections, profile subsequence of tiers, declaration covered by its own protected globs, `commands.profiles` invocation exists, state dir gitignored, matrix uniqueness/known tier/known destination references, lanes-without-destinations rejected, invalid OS constraint rejected.

### US-2 — Run deterministic verification with bounded, durable, self-identifying evidence (adopter)

> As an adopter agent or human, I can run `verify` and receive a deterministic pass/fail/error verdict with bounded feedback, selection/resolved-destination provenance, replay provenance and durable evidence, so work advances only on evidence.

- **Flow:** `verify` → tiers cheapest-first, fail fast, lane/destination matrix in global tier order if declared → emit `verify-result` JSON when `json_flag` declared → second run on unchanged tree replays fast with `cache.replayed: true` unless a stage is non-deterministic → subset profile never claims `full`; filtered run records `selection` and never masquerades as full matrix.
- **Implementing files:** `schemas/verify-result.schema.json`, `schemas/doctor-report.schema.json`, `conformance/checks.py` `check_verify_runs`, `check_verify_deterministic`, `check_verify_replay`, `check_profile_separation`, `destructive_sequence`; reference implementation `conformance/reference-adapter/bin/harness`.
- **Business rules:** verdicts only `pass|fail|error`; error is tooling failure; flaky reruns declared and disclosed in `flaky_passed`; `mode` non-real never satisfies done-evidence; failed stage feedback bounded (summary ≤500, details ≤4000, ≤20 locations); attempt exhaustion explicit; `profile_tiers` base tier ids cross-checked against declaration; matrix stage id `<tier>:<lane>/<destination>` requires `lane` + `destination`; `selection` requires `cache.selection_digest`; `resolved_destinations` requires `cache.destination_digest`; non-deterministic stages never cached/replayed; evidence copied into run-owned directory before worktree/runner cleanup; runner transcripts stored in evidence directory.

### US-3 — Diagnose environment problems before work (repo agent)

> As an agent starting work in Tāniko, I can run `bin/harness doctor` and halt on drift or failed health, so I do not act on a broken environment.

- **Flow:** `AGENTS.md` instruction → `bin/harness doctor` → reads `.claude/harness.json` → checks toolchain declarations against actual commands + health resources → exits 0 (ok/warn) or 2 (drift/fail) or 1 (doctor error).
- **Implementing files:** `AGENTS.md`, `.claude/harness.json`, `bin/harness` `doctor()`, `schemas/doctor-report.schema.json`.
- **Validation points:** version requirement matching (`>=x.y` or exact), jsonschema import, git repo commit present, `.agent` writable; report includes declaration sha256. Platform-aware doctor guidance (`adoption/platform-guidance.md`): macOS UI automation prerequisites are documented operator remediation rather than unreliable probe; optional test-only dependencies (`python`, `jsonschema`) should be discoverable and warn non-haltingly; per-destination checks use ids like `destination:<id>` with `platform`/`destination`; resolved destination identities include `identity_digest` and feed `machine_attestation.digest`.

### US-4 — Judge a harness with the conformance suite (adopter / CI)

> As an adopter or reviewer, I can run the conformance suite in three tiers and get exit-coded verdicts, so "conforming" is a tested claim rather than a README assertion.

- **Flow:** `conformance/run.py --repo <target>` → static inspections (9 checks incl. matrix consistency and routing grammar fixture) → behavioural doctor/verify runs (6 checks, memoised; two full verifies for determinism/replay; profile_tiers cross-check) → optional destructive corrupt-probe/restore sequence (3 checks) → report `PASS`/`FAIL`/`WARN`/`SKIP` with contract references; exit 0/1/2; JSON report conforms to schema 0.2.0.
- **Implementing files:** `conformance/checks.py`, `conformance/run.py`, `conformance/conformance-report.schema.json`, `conformance/README.md`.
- **Validation points:** dirty tree or missing probe skips destructive checks; probe must lie in `sandbox.writable`; stdout budget 8000 chars; replay threshold max(5 s, 25% of fresh run); textual deny-rule cross-check warns if absent; legacy declaration without matrix passes `matrix-consistent` as one implicit lane; routing fixture must pass `LOGLINT PASS`.

### US-5 — Lint routing logs for sequence truth and honest denominators (graph implementer)

> As a graph implementer, I can lint a routing log against both schema and sequence rules, so logs cannot hide unclosed brackets, overlapping parallel writes, fabricated timestamps, dangling evidence refs, relative-path errors or vacuous gate passes.

- **Flow:** append-only JSONL with single `seq` writer → schema validation per record → `loglint.py` G1–G9 checks → optional `--evidence-dir` resolves `verify_ref` documents and validates timestamps/schema → output reports denominator counts and warns on gate activity with zero evidence citations; exit 0 clean/warning, 1 violations, 2 error.
- **Implementing files:** `schemas/routing-record.schema.json`, `schemas/routing-log-grammar.md`, `conformance/loglint.py`, fixture `conformance/fixtures/finds-bug-run/routing.jsonl`.
- **Validation points:** G3 double-enter/exit-without-enter/unclosed; G4 last record root exit; G7 pairwise disjoint `scope.writes`; G8 file exists, valid JSON, validates against verify-result, `started_at` within run window ±300 s; G9 route/retry/spawn payloads; `failure_kind` canonical snake_case values including `progress_missing` (no record produced) vs `progress_invalid` (produced but malformed or missing required evidence); scope reads/writes repo-relative (no leading `/`, no `..` segment); detail repo-relative file paths; evidence durable after cleanup.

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

- **Flow:** `adoption/install-skills.sh --tool <claude|copilot|codex|opencode|cursor|all>` → copies files to tool-specific paths → for codex/opencode/all validates skills-index markers then updates `AGENTS.md` between markers → prints tamper-isolation next step.
- **Implementing files:** `adoption/install-skills.sh`, `adoption/skills/*/SKILL.md`, `adoption/README.md`.
- **Validation points:** tool in allowed set; `--user` only with claude; target directory exists; source skills dir exists; `validate_agents_index` fails closed (exit 2) on orphan/reversed/duplicate markers without modifying `AGENTS.md`; both markers absent is valid append; CI smoke-tests six modes twice with exact file counts (5/5/6/6/5/21).

### US-9 — Self-conform the specification repository (maintainer) — **(inferred from repo state)**

> As a Tāniko maintainer, I can run the repo's own harness and CI gates so the contracts repository demonstrates the gates it ships.

- **Flow:** `bin/harness doctor` → edit allowed docs/adoption/README → `bin/harness verify` → CI gates workflow on push/PR → optional conformance run static+behavioral (12 pass, 0 fail, 1 warn, 2 skip at `f847a03` with jsonschema available).
- **Implementing files:** `.claude/harness.json`, `bin/harness`, `.claude/settings.json`, `AGENTS.md`, `.github/workflows/gates.yml`.
- **Validation points:** verify stages ordered validate → loglint-fixture → selftest; protected paths denied; doctor declaration hash; CI doc-title version guard.

### US-10 — Report sanitised strain findings and resolve the next revision (adopter → maintainer)

> As an adopter, I can file a sanitised strain-finding issue describing Needed/Offered/Implemented and the delta, so Tāniko's next revision is driven by real evidence.

- **Flow:** work through prompts → record `docs/taniko/STRAIN.md` in adopter repo → open issue using form with spec version/commit, context, area, classification, fields, optional redacted evidence, confidentiality confirmation → maintainers dispose issues and history candidates in a resolutions record (`docs/RESOLUTIONS-0.5.0.md`).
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
| Conformance suite | `conformance/run.py` / `checks.py` | A target harness satisfies static (9), behavioural (6) and optional destructive (3) clauses | `conformance/checks.py`, `conformance/run.py`, `conformance/conformance-report.schema.json` |
| Suite self-test | `conformance/selftest.py` | Suite passes clean reference adapter, catches 3 targeted sabotages, lint reports denominators/zero-citation/truncation, v0.5 schema negative cases reject malformed matrix/selection/destination/routing | `conformance/selftest.py`, `conformance/reference-adapter/` |
| Reference adapter unit tests | `unittest discover -s tests` invoked by reference unit tier | Toy `calc.py` behaviour (3 tests) | `conformance/reference-adapter/tests/test_calc.py` |
| Routing-log grammar lint | `conformance/loglint.py` | Fixture log satisfies G1–G9 and evidence resolution; denominators and zero-citation warning behaviour | `conformance/fixtures/finds-bug-run/`, `conformance/loglint.py` |
| Installer smoke test | CI shell loop | Six install modes idempotent, exact file counts, single `AGENTS.md` marker block | `.github/workflows/gates.yml` |
| Repo self-harness | `bin/harness verify` | Runs validate, loglint-fixture and selftest tiers fail-fast | `bin/harness`, `.claude/harness.json` |

### Conformance check inventory

| Tier | Check ID | Contract / schema reference | What it tests |
| --- | --- | --- | --- |
| Static | `decl-present-valid` | CONTRACTS §1 Environment declaration / `harness-declaration` | Declaration exists, parses, validates |
| Static | `profiles-consistent` | CONTRACTS §2 / declaration `verify.profiles` | Profiles reference known tiers in subsequence order and have invocations |
| Static | `matrix-consistent` | CONTRACTS §2 Verification matrix and selection / `verify.lanes`, `verify.destinations` | Legacy passes as one implicit lane; matrix checks duplicate lane/destination ids, lanes-without-destinations, known tier and destination references |
| Static | `routing-grammar-fixture` | CONTRACTS §3 Replayable routing / grammar G1–G9 | Runs bundled `loglint.py` on production fixture with evidence dir; requires `LOGLINT PASS` |
| Static | `state-gitignored` | CONTRACTS §1 Placement | State directory probe is gitignored |
| Static | `declaration-protected` | CONTRACTS §2 Tamper isolation | Declaration path is covered by `sandbox.protected` |
| Static | `forbidden-untracked` | CONTRACTS §1 Sandbox boundary | No tracked path matches `sandbox.forbidden` |
| Static | `instructions-present` | CONTRACTS §1 Instruction specification | `AGENTS.md` or `CLAUDE.md` exists at root (WARN if absent) |
| Static | `tamper-rules-crosscheck` | CONTRACTS §2 Tamper isolation | Protected glob roots appear in `.claude/settings.json` (textual best effort) |
| Behavioural | `doctor-runs` | CONTRACTS §1 doctor duties | Doctor exit code in `{0,1,2}` and stdout within 8000 chars |
| Behavioural | `doctor-report-valid` | `doctor-report` schema | Doctor `--json` output parses and validates |
| Behavioural | `verify-runs` | CONTRACTS §2 / `verify-result` schema | Full verify runs, validates, reports profile `full`, profile_tiers (when present) matches declared tier order |
| Behavioural | `verify-deterministic` | CONTRACTS §2 Deterministic verdicts | Two runs on same tree produce identical exit/verdict |
| Behavioural | `verify-replay-fast` | CONTRACTS §2 Verdict replay | Second unchanged run is fast and sets `cache.replayed` (WARN otherwise; repo itself warns pre-existing no-cache) |
| Behavioural | `profile-separation` | CONTRACTS §2 Verdict replay / profiles | Subset profile reports its own name, never `full`, and profile_tiers agrees with declared profile |
| Destructive | `fail-on-broken-code` | CONTRACTS §2 Deterministic verdicts | Corrupted probe causes non-zero exit / fail-or-error verdict |
| Destructive | `feedback-bounded` | CONTRACTS §2 Compact bounded feedback | Failure envelope validates bounds or stdout within budget |
| Destructive | `cache-restore-replay` | CONTRACTS §1 Observation cache + §2 Verdict replay | Restored tree returns baseline verdict, fast if cache works |

### Mocking strategy

No mocking framework is used. `conformance/selftest.py` copies `conformance/reference-adapter/` into a temp directory, initialises a git repo with a test commit, and optionally applies textual sabotage:

- `broken-state` — rewrites `.gitignore` to drop `.agent/`.
- `broken-gate` — disables the fail-fast gate condition in `bin/harness`.
- `broken-profile` — makes quick verdicts report `profile: "full"`.

It then runs the real suite with all three tiers and asserts specific check IDs fail. It also runs the lint against the fixture (must pass with `evidence refs:` denominator), a gate-only log with zero citations (must `LOGLINT WARN` and exit 0), and a truncated fixture log (must `LOGLINT FAIL` and exit 1). Schema negative cases validate that the v0.5 schemas reject malformed selection/destinations/cache digests, matrix stages missing lane/destination, resolved destination missing identity_digest, parent-relative scope paths, lanes without destinations, invalid OS constraints, and accept `progress_invalid`. `checks.py` memoises command runs in `Target.runs` and uses temp fixtures rather than mocks; schema negative cases are skipped only if `jsonschema` is not importable.

### Coverage gaps / honest limits

From `conformance/README.md` and repository evidence:

- Tamper isolation is declared in the declaration and only textually cross-checked against `.claude/settings.json`; actual agent CLI enforcement is outside the suite.
- Doctor drift detection has no portable invocation yet and is exercised only indirectly.
- Determinism is sampled with two runs, not proved; rare flakes rely on the contract's flaky-disclosure clauses.
- "Conformant" means correctly built, not well-tuned; feedback quality, tier cost balance and cache hit rate are evaluation-layer concerns.
- `conformance/run.py` is not invoked directly in `.github/workflows/gates.yml`; CI runs overlapping gates (`schemas/validate.py`, `conformance/selftest.py`, `loglint.py`) plus `bin/harness verify`, but not the full conformance suite against this repository or the destructive tier.
- G8 denominator/zero-citation reporting is resolved in v0.5; lint now prints checked/resolved counts and warns on zero-citation gate activity, and selftest exercises both. Warning doesn't change exit code by design.
- Self-test schema negative cases depend on `jsonschema` being importable; on hosts where system `python3` lacks it they are skipped (the suite still runs). `bin/harness` supplies it through `uv` on this host.
- Reference adapter and fixture still declare `schema_version: "0.3.0"`; fixture is immutable historical production evidence. Schema version pattern accepts it, but version skew remains visible.
- Layer schema/check changes remain frozen pending new real-world strain evidence (`AGENTS.md`, `docs/RESOLUTIONS-0.5.0.md` next-revision statement); deferred items (escalation/verifier-failure schemas, attribution/cost fields, provenance lint, template adapters) are not tested or schematised yet.

### CI test execution path

Push/pull request → checkout → Python 3.12 → `pip install jsonschema` → `python3 schemas/validate.py` → `python3 conformance/selftest.py` → `python3 conformance/loglint.py ... --evidence-dir ...` → Markdown title grep guard → `python3 bin/harness verify` → installer six-mode smoke loop (`.github/workflows/gates.yml`). The CI workflow itself is unchanged by v0.5; it inherits the expanded selftest and loglint behaviour.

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
| Grammar | Independent grammar version printed by lint | 0.1 |
| Conformance report schema | Tooling-owned, versioned with suite, separate from layer set | 0.2.0 |
| Release tags | Git tags; adopters pin via `TANIKO_VERSION`; upgrade is deliberate change + conformance rerun | `v0.4.0` tag exists; current line is v0.5.0 on `feature/v0.5-spec` |
| Current release | v0.5.0 adds matrix/selection/cache-digest identity, platform-aware doctor/attestation, evidence durability/transcripts, routing `progress_invalid`/relative paths, lint denominators, conformance report 0.2.0 and adoption guidance; every issue/history candidate disposed in `docs/RESOLUTIONS-0.5.0.md`; next revision waits for new adoption evidence | `README.md`, `docs/RESOLUTIONS-0.5.0.md` |

### Secret injection and code signing

None. No secrets are injected in CI beyond default checkout token, no deployment credentials, no signing or notarisation. Publication is a public GitHub repository; agent environments for adopters are advised to lack git push credentials so humans land results (`docs/HISTORY.md` §4, `adoption/prompts/3-first-real-run.md`).

---

## 11. Quality Gates & Hotspots

### Largest files (by `wc -l`)

| Lines | File | Observation |
| --- | --- | --- |
| 550 | `conformance/checks.py` | Largest code file; all static, behavioural and destructive checks plus `Target`/`Result` dataclasses |
| 509 | `schemas/harness-declaration.schema.json` | Widest schema surface; matrix lanes/destinations/non-deterministic stages and nested conditionals |
| 491 | `schemas/verify-result.schema.json` | Evidence envelope with stage matrix grammar, selection/resolved destinations and cache digests |
| 340 | `CONTRACTS.md` | Normative prose; every check cites it; added matrix, durability, attestation clauses |
| 275 | `schemas/routing-record.schema.json` | Event schema with three `allOf` conditionals, relative path patterns, `progress_invalid` |
| 270 | `schemas/examples/harness-declaration.example.json` | Largest example; iOS matrix declaration with lanes, destinations and non-deterministic stage |
| 234 | `schemas/doctor-report.schema.json` | Attestation digest, resolved destinations, platform/destination checks |
| 233 | `bin/harness` | Repo shim; mirrors declaration tiers manually; emits 0.5.0 envelopes |
| 224 | `conformance/reference-adapter/bin/harness` | Specification-by-example; still emits `schema_version: 0.3.0` |
| 207 | `schemas/progress.schema.json` | Readability pass; no semantic field change |
| 205 | `conformance/loglint.py` | Implements G1–G9 plus denominator/zero-citation reporting |

### TODO / FIXME items

Static search `grep -rnE 'TODO|FIXME|XXX|HACK' --exclude-dir=.git --exclude=CODE-ATLAS.md .` returned no matches. Deferred/backlog items are recorded as prose in `docs/HISTORY.md` §6–§7 and disposed in `docs/RESOLUTIONS-0.5.0.md`.

### High-complexity / high-impact areas

1. **`conformance/checks.py`** — all contract-to-check mapping, destructive probe restore logic, JSON-tail parsing, memoised command runs, matrix consistency, routing fixture invocation and textual tamper cross-check. Highest concentration of behaviour and risk.
2. **`schemas/verify-result.schema.json` and `doctor-report.schema.json`** — matrix stage-id conditionals (`lane`/`destination` required with suffix), selection/cache digest conditionals, resolved destination identity digests, machine attestation digest semantics.
3. **`schemas/harness-declaration.schema.json`** — destinations/lanes/non-deterministic stages, OS constraint regex, `allOf` lanes-require-destinations, slug/stage-id definitions.
4. **`conformance/loglint.py`** — sequence state (open brackets, first-entered root, spawn order, write-set overlap, evidence resolution) plus new denominator stats and zero-citation gate warning; `lint()` compatibility wrapper returns only violations.
5. **`bin/harness`** — manual mirror of declaration tiers (`TIERS` list) can drift from `.claude/harness.json`; tree hash includes untracked files; attempt counter keyed by tree hash; no verdict cache (so conformance `verify-replay-fast` warns if run against repo).
6. **`adoption/install-skills.sh`** — shell/awk marker validation and maintenance; CI smoke-tests exact counts and idempotency, but not malformed-marker failure paths directly.

### Low-test / gap areas

- `adoption/prompts/`, `adoption/skills/`, `adoption/agents-block.md` and `adoption/platform-guidance.md` are documentation/prose; only the installer is automated in CI. Prompt/block correctness is enforced by human review and historical incident lessons. The managed-block merge contract has no automated merger test in this repo.
- `conformance/checks.py` is tested indirectly by `selftest.py` (clean + 3 sabotages + lint/schema cases), not by unit tests per check. Its destructive path is exercised by selftest on the reference adapter.
- CI does not run `conformance/run.py` against Tāniko itself; repo self-conformance uses the three harness tiers and CI steps instead. Baseline manual conformance static+behavioral at `f847a03` produced 12 pass, 0 fail, 1 warn, 2 skip.
- The routing-log grammar's advisory rules (provenance in terminal failure output, failure_kind on fail/escalate/rollback, structured merge, relative paths in detail/scope/evidence, evidence durability) are documented but only scope path patterns and denominator/zero-citation reporting are linted/enforced.
- Schema negative cases in selftest depend on `jsonschema` import; skipped on hosts without it.
- Reference adapter/fixture remain `schema_version: "0.3.0"`; fixture is immutable production evidence.

### v0.5 dispositions and remaining deferred items

`docs/RESOLUTIONS-0.5.0.md` disposes every issue #2–#15 and every History §6–§7 candidate/backlog item:

- **Accepted in v0.5.0:** multi-scheme/multi-destination matrix; UI as first-class `ui` tier/cost class; destination identity and OS constraints; matrix evidence schema; destination-aware doctor; profiles vs selection; `profile_tiers` cross-check; `progress_invalid`; canonical failure-kind spelling; routing grammar lint in conformance; lint denominators and zero-citation warning; repository-relative routing paths; evidence durability clause; runner transcripts in evidence layout; schema description readability pass.
- **Adapter detail / guidance:** non-uniform Xcode lifecycle (#5), derived-data ownership (#6) with destination-identity attestation rule, optional configuration sections (#9), macOS UI automation prerequisites (#13, guidance + adapter example), test-only dependency checks (#15, non-halting `warn`), managed `AGENTS.md` block (#10, guidance), local preview/pin semantics (#11, guidance), origin backlog items (a)–(g) adapter-side.
- **Deferred:** escalation-report and verifier-failure-report schemas (to v0.6), test-author attribution, per-node cost fields, runner cost-cap budgets in plans, provenance-in-failure lint promotion, per-product template/example adapters, plan-file topology (engine-owned), graph topology (engine-owned). Progress markdown-vs-JSON settled in v0.4; real full-pipeline verify document remains adopter-side evidence; housekeeping done.

### Hotspots and risks

| Risk | Detail | Mitigation / status |
| --- | --- | --- |
| Version skew in reference adapter/fixture | Reference adapter declaration and emitted doctor/verify docs use `schema_version: "0.3.0"`; immutable fixture records use `"0.3.0"`; layer schemas are 0.5.0. Schema pattern accepts it | Fixture historical/immutable; reference adapter refresh remains a candidate (not changed here) |
| Declaration/shim drift | `bin/harness` hardcodes `TIERS` mirroring `.claude/harness.json` `verify.tiers`; no automated equality check | Comment marks declaration as external authority; manual coordination |
| Matrix identity complexity | Selection, resolved destinations and machine attestation are now cache-key inputs; incorrect adapter digest computation could silently share cached verdicts | Schemas require 64-hex digests and conditional presence; conformance/selftest negative cases cover key required fields; full adapter semantics remain adopter-side |
| Evidence durability discipline | Adapters must copy cited evidence before cleanup; not enforceable by schema alone | Contract clause + informative layout + routing grammar advisory; prompts/skills guide |
| Missing jsonschema in plain Python | `bin/harness` works via `uv` inline dependency (4.26.0); `python3 schemas/validate.py` and `python3 conformance/selftest.py` fail on a host without jsonschema | CI installs jsonschema; README prerequisite states it; use `bin/harness` or `uv run --with jsonschema` |
| Protected-path enforcement | `.claude/settings.json` deny rules only cover declared protected globs; conformance checks are textual best effort | `taniko-protect-gates` skill + Prompt 1 Phase 4 checklist; bypass hardening backlog adapter-side |
| Schema/check freeze | Changes to `.claude/**`, `schemas/*.schema.json`, `conformance/**`, `.github/**` forbidden to agents | Strain findings via issue template; human-reviewed changes |
| Fixture immutability | `conformance/fixtures/finds-bug-run/` is production evidence and must not be edited; historical records likewise immutable | Stated in `AGENTS.md`, `docs/RESOLUTIONS-0.5.0.md`; protected by `conformance/**` deny rule |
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
| `adoption/install-skills.sh` | skill installer CLI with fail-closed marker validation | `adoption/install-skills.sh` |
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
| `cache.destination_digest` | verify-result cache digest | `schemas/verify-result.schema.json` |
| `cache.machine_attestation_digest` | verify-result cache digest copied from doctor | `schemas/verify-result.schema.json`, `schemas/doctor-report.schema.json` |
| `cache.selection_digest` | verify-result cache digest over canonical selection | `schemas/verify-result.schema.json` |
| `check_declaration()` | conformance static check | `conformance/checks.py` |
| `check_declaration_protected()` | conformance static check | `conformance/checks.py` |
| `check_doctor_report_valid()` | conformance behavioural check | `conformance/checks.py` |
| `check_doctor_runs()` | conformance behavioural check | `conformance/checks.py` |
| `check_forbidden_untracked()` | conformance static check | `conformance/checks.py` |
| `check_instructions_present()` | conformance static check | `conformance/checks.py` |
| `check_matrix_consistent()` | conformance static check (v0.5) | `conformance/checks.py` |
| `check_profile_separation()` | conformance behavioural check (profile_tiers cross-check) | `conformance/checks.py` |
| `check_profiles_consistent()` | conformance static check | `conformance/checks.py` |
| `check_routing_grammar_fixture()` | conformance static check (v0.5) | `conformance/checks.py` |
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
| `conformance/fixtures/finds-bug-run/` | immutable fixture (unchanged in v0.5) | `conformance/fixtures/finds-bug-run/` |
| `conformance/loglint.py` | grammar lint CLI/library with denominators/zero-citation warning | `conformance/loglint.py` |
| `conformance/README.md` | suite usage doc | `conformance/README.md` |
| `conformance/reference-adapter/` | reference adapter fixture | `conformance/reference-adapter/` |
| `conformance/reference-adapter/.claude/harness.json` | adapter declaration | `conformance/reference-adapter/.claude/harness.json` |
| `conformance/reference-adapter/bin/harness` | adapter harness CLI | `conformance/reference-adapter/bin/harness` |
| `conformance/reference-adapter/src/calc.py` | fixture subject | `conformance/reference-adapter/src/calc.py` |
| `conformance/reference-adapter/tests/test_calc.py` | fixture tests | `conformance/reference-adapter/tests/test_calc.py` |
| `conformance/run.py` | conformance CLI (report schema 0.2.0) | `conformance/run.py` |
| `conformance/selftest.py` | suite self-test with lint and schema negative cases | `conformance/selftest.py` |
| `conformance-report.schema.json` | tooling schema 0.2.0 (adds graph layer) | `conformance/conformance-report.schema.json` |
| `CONTRACTS.md` | normative contracts (matrix, durability, attestation clauses) | `CONTRACTS.md` |
| `Destination` | declaration entity / glossary term | `schemas/harness-declaration.schema.json`, `docs/GLOSSARY.md` |
| `destination.arch`, `destination.device` | optional declaration/resolved destination fields | `schemas/harness-declaration.schema.json`, `schemas/doctor-report.schema.json`, `schemas/verify-result.schema.json` |
| `destination.os` | OS constraint in declaration; resolved version in reports | `schemas/harness-declaration.schema.json`, `schemas/doctor-report.schema.json`, `schemas/verify-result.schema.json` |
| `destination.identity_digest` | sha256 over canonical resolved destination identity | `schemas/doctor-report.schema.json`, `schemas/verify-result.schema.json` |
| `destructive_sequence()` | destructive check group | `conformance/checks.py` |
| `doctor` | CLI command | `bin/harness`, `conformance/reference-adapter/bin/harness` |
| `doctor-report.schema.json` | layer schema 0.5.0 | `schemas/doctor-report.schema.json` |
| `docs/GLOSSARY.md` | glossary with new matrix/destination/selection terms | `docs/GLOSSARY.md` |
| `docs/HISTORY.md` | decision/history record (historical, unchanged by v0.5) | `docs/HISTORY.md` |
| `docs/RESOLUTIONS-0.4.0.md` | v0.4.0 resolutions (historical, unchanged) | `docs/RESOLUTIONS-0.4.0.md` |
| `docs/RESOLUTIONS-0.5.0.md` | v0.5.0 issue/candidate dispositions (historical record) | `docs/RESOLUTIONS-0.5.0.md` |
| `docs/STRAIN-REPORT.md` | v0.1.0 strain report (historical, unchanged) | `docs/STRAIN-REPORT.md` |
| `EVIDENCE-LAYOUT.md` | evidence layout doc with durability and transcripts | `schemas/EVIDENCE-LAYOUT.md` |
| `failure_kind` | routing-record enum/config key incl. `progress_invalid` | `schemas/routing-record.schema.json` |
| `feedback` | verify-result object (bounded) | `schemas/verify-result.schema.json` |
| `full` (profile) | reserved profile name; selects all tiers in order | `schemas/harness-declaration.schema.json` |
| `.github/ISSUE_TEMPLATE/strain-finding.yml` | strain issue form | `.github/ISSUE_TEMPLATE/strain-finding.yml` |
| `.github/workflows/gates.yml` | CI workflow | `.github/workflows/gates.yml` |
| Grammar rules G1–G9 | routing-log sequence rules + reporting/advisories | `schemas/routing-log-grammar.md`, `conformance/loglint.py` |
| `harness-declaration.schema.json` | layer schema 0.5.0 | `schemas/harness-declaration.schema.json` |
| `hooks` | declaration config key | `schemas/harness-declaration.schema.json` |
| `identity_digest` | resolved destination identity digest | `schemas/doctor-report.schema.json`, `schemas/verify-result.schema.json` |
| `inputs_digest` | routing-record field | `schemas/routing-record.schema.json` |
| `install_claude()`, `install_copilot()`, `install_agentsmd()`, `install_cursor()` | installer functions | `adoption/install-skills.sh` |
| `json_flag` | declaration command config | `schemas/harness-declaration.schema.json`, `bin/harness` |
| `Lane` | declaration entity / glossary term | `schemas/harness-declaration.schema.json`, `docs/GLOSSARY.md` |
| `lint()` / `lint_report()` | grammar lint library functions | `conformance/loglint.py` |
| `loglint-fixture` | verify tier id | `.claude/harness.json`, `bin/harness` |
| `machine_attestation.digest` | doctor report attestation digest | `schemas/doctor-report.schema.json` |
| `machine_facts` | declaration/doctor config key | `schemas/harness-declaration.schema.json`, `schemas/doctor-report.schema.json` |
| Managed block / managed markers | `AGENTS.md` guidance construct | `adoption/agents-block.md`, `docs/GLOSSARY.md` |
| Matrix (verification matrix) | lanes × destinations × tiers concept | `CONTRACTS.md`, `docs/GLOSSARY.md`, `schemas/harness-declaration.schema.json` |
| `merge` | routing-record structured merge field | `schemas/routing-record.schema.json` |
| `mode` (`real`/`demo`/`stub`) | verify-result enum | `schemas/verify-result.schema.json` |
| `no_cache_flag` | declaration command config | `schemas/harness-declaration.schema.json` |
| `node.role` (`producer`/`gate`) | routing-record enum | `schemas/routing-record.schema.json` |
| Non-deterministic stage | stage not cached or replayed | `schemas/harness-declaration.schema.json`, `CONTRACTS.md`, `docs/GLOSSARY.md` |
| `parent_node_id` | routing-record field | `schemas/routing-record.schema.json` |
| Pin and local preview | adoption/glossary concept | `adoption/README.md`, `docs/GLOSSARY.md` |
| `platform-guidance.md` | platform/adapter guidance | `adoption/platform-guidance.md` |
| `profile_tiers` | verify-result base tier ids self-declaration | `schemas/verify-result.schema.json` |
| `progress.schema.json` | layer schema 0.5.0 (readability pass) | `schemas/progress.schema.json` |
| `progress_invalid` | routing-record failure_kind enum member | `schemas/routing-record.schema.json` |
| `progress_missing` | routing-record failure_kind enum member (distinct from invalid) | `schemas/routing-record.schema.json` |
| `Result` dataclass | conformance result type | `conformance/checks.py` |
| `resolved_destinations` | doctor/verify-result resolved identity arrays | `schemas/doctor-report.schema.json`, `schemas/verify-result.schema.json` |
| `routing-record.schema.json` | layer schema 0.5.0 (relative paths, progress_invalid) | `schemas/routing-record.schema.json` |
| `routing-log-grammar.md` | grammar spec with reporting/advisories | `schemas/routing-log-grammar.md` |
| `run_all()` | conformance tier runner | `conformance/checks.py` |
| `sandbox` | declaration config key (`writable`, `read_only`, `forbidden`, `protected`) | `schemas/harness-declaration.schema.json` |
| `schema_version` | instance document field (examples 0.5.0; reference adapter/fixture 0.3.0) | all schemas |
| `SCHEMAS.md` | schema guide and changelog incl. 0.5.0 | `schemas/SCHEMAS.md` |
| `selection` (top-level) | verify-result filtered-run matrix selection | `schemas/verify-result.schema.json` |
| `selection` (stage) | `all`/`targeted` stage selection | `schemas/verify-result.schema.json` |
| `selftest` | verify tier id | `.claude/harness.json`, `bin/harness` |
| `state.dir` | declaration config key | `schemas/harness-declaration.schema.json` |
| `STATIC`, `BEHAVIORAL` | check registries (9 static, 6 behavioural) | `conformance/checks.py` |
| `TANIKO_VERSION` | adopter pin file convention | `adoption/README.md`, prompts |
| `Target` dataclass | conformance target wrapper | `conformance/checks.py` |
| `tier-loglint-fixture`, `tier-selftest`, `tier-validate` | repo harness subcommands | `bin/harness` |
| `tool-cache.schema.json` | layer schema 0.5.0 (readability pass) | `schemas/tool-cache.schema.json` |
| `transcript.txt` | runner console transcript in evidence layout | `schemas/EVIDENCE-LAYOUT.md` |
| `tree_hash()` | content hash helper | `bin/harness`, `conformance/reference-adapter/bin/harness` |
| `update_agents_index()` | installer marker writer | `adoption/install-skills.sh` |
| `validate` | verify tier id / validator | `.claude/harness.json`, `schemas/validate.py` |
| `validate_agents_index()` | installer fail-closed marker validator | `adoption/install-skills.sh` |
| `verifier/` | verifier evidence directory in layout | `schemas/EVIDENCE-LAYOUT.md` |
| `verify` | CLI command / tier runner | `bin/harness`, `conformance/reference-adapter/bin/harness` |
| `verify-result.schema.json` | layer schema 0.5.0 (matrix/selection/cache digests) | `schemas/verify-result.schema.json` |
| `verify.destinations` | declaration matrix config key | `schemas/harness-declaration.schema.json` |
| `verify.lanes` | declaration matrix config key | `schemas/harness-declaration.schema.json` |
| `verify.non_deterministic_stages` | declaration matrix config key | `schemas/harness-declaration.schema.json` |
| `verify.profiles`, `verify.tiers`, `verify.budgets` | declaration config keys | `schemas/harness-declaration.schema.json` |
| Zero-citation warning | lint `LOGLINT WARN` for gate activity with no verify_ref | `conformance/loglint.py`, `schemas/routing-log-grammar.md` |

---

## 13. Glossary

Full definitions live in `docs/GLOSSARY.md`. Short reference (v0.5 additions marked):

| Term | Meaning in this repository |
| --- | --- |
| Adapter | Project-specific implementation of the generic contracts; the toy `conformance/reference-adapter/` is one |
| Adversarial verifier / gate | Separate agent/node whose job is to break producer work before merge |
| Bounded feedback | Size-limited failure output (summary, details, locations, raw refs) re-injectable into model context |
| Budget cap | Maximum attempts/cost; exhaustion is explicit failure with evidence |
| Checkpoint | Restorable saved state; git refs must be resolved SHAs (7–40 hex) |
| Content assertion | Proof that content flowed (integration tip differs from base, verifier digest reflects non-empty diff) |
| Conformance suite | Three-tier suite in `conformance/` judging a harness against `CONTRACTS.md`; report schema 0.2.0 |
| Destination *(v0.5)* | Runtime target with stable id, platform, optional device/arch and OS constraint (`latest`, exact, range); adapter resolves to newest matching runtime and records identity/digest in doctor and evidence |
| Doctor | Command checking drift and health; platform-aware when destinations are declared; runs legacy checks otherwise |
| Evidence | Deterministic record (verify-result, doctor-report, routing log); cited docs/logs/transcripts/result bundles must be copied into run-owned directory before cleanup |
| Evidence provisioning | Producer-declared creation of test surface/assertable seams; only executed tests count |
| Fan-out / join | Parallel split with all-of/any-of/quorum join; disjoint write scopes required |
| Harness declaration | Committed `.claude/harness.json` stating toolchain, sandbox, tiers/budgets, commands and optional matrix; schema 0.5.0 |
| Hook | Deterministic pre/post-tool interception point |
| Lane *(v0.5)* | One verification target/configuration in a matrix with stable id, tier subset and destination subset; declarations without lanes expand to one implicit legacy lane with bare stage ids |
| Learned facts | Stabilising repository facts stored in progress records; graduate to instructions/skills |
| Managed block *(v0.5)* | Installer/operator-managed region of `AGENTS.md` bounded by `taniko-managed-start`/`end` markers; idempotent replacement, fail-closed on malformed markers |
| Matrix *(v0.5)* | Optional cross-product of lanes, destinations and tiers; full verification runs every lane on each destination in global tier order; stage ids `<tier>:<lane>/<destination>` |
| Mode | Verify-result provenance: `real` ran verification; `demo`/`stub` cannot satisfy done-evidence |
| Node | Graph unit of work with inputs, outputs, write scope; roles include producer and gate |
| Non-deterministic stage *(v0.5)* | Stage listed in `verify.non_deterministic_stages` (full matrix stage id or bare tier id); any verdict containing it is never cached or replayed |
| Pin and local preview *(v0.5)* | Pin fixes exact version by tag + content hash; local preview exercises same pin via operator-built content-addressed artifact/sha256 before public release; unstamped dev versions compared by hash, not version |
| Producer | Node that writes code/tests |
| Profile | Named tier subset with own cache key; selects tiers only; `full` is all tiers in order; orthogonal to lane/destination selection |
| Progress record | Per-node gitignored session state (items, decisions, learned, checkpoints); schema 0.5.0 readability pass |
| Ratchet | Turning a repeated mistake into a mechanism that makes it impossible |
| Red→green | Write failing test first, then make it pass; enforceable via evidence pair |
| Reference adapter | Minimal fully conforming Python harness (224-line CLI) used as fixture and example; still emits 0.3.0 envelopes |
| Routing log | Append-only JSONL record of graph routing decisions; schema 0.5.0 (relative paths, `progress_invalid`) + grammar G1–G9 + denominators/zero-citation warning |
| Sandbox boundary | Declared writable/read-only/forbidden/protected paths enforced outside the model |
| Selection *(v0.5)* | Runtime filter choosing subset of lanes and destinations; recorded in verify-result `selection` and cache digest; filtered evidence never equals full-matrix pass |
| Session state | Gitignored runtime files in `state.dir` (`.agent/`) |
| Skill | Task-shaped instruction file read on demand; five ship in `adoption/skills/` |
| Strain finding | Mismatch discovered by mapping real code onto generic schemas; recorded via issues and strain notes; disposed in resolutions records (v0.4.0 and v0.5.0) |
| Tier | Ordered verification step, cheapest first, fail-fast; UI is first-class `ui` cost class, never an exclusion |
| Tool cache | Content-hash-keyed observation cache; hits served without tool/model; schema 0.5 readability pass |
| Verdict | Exactly `pass`, `fail`, or `error`; confidence is not a verdict |
| Verdict cache / replay | Cached verification keyed by tree content + profile + selection/destination/machine-attestation digests; non-deterministic stages never cached/replayed |
| Verification loop | Attempt → deterministic verify → bounded feedback → retry within budgets |
| Verify-result | Pipeline-run evidence envelope (verdict, stages with lane/destination, feedback, cache/provenance digests, mode, base `profile_tiers`, selection, resolved destinations) |
| Worktree | Separate git checkout used for isolated parallel node work |
| Write scope | Exact paths a node may modify; overlapping sibling scopes are a race condition; routing scope paths are repository-relative |
| Tāniko | The product name in prose, with macron; ASCII `taniko` only in machine identifiers (slugs, URNs, file names, URLs) |

---

## 14. Maintenance

| Field | Value |
| --- | --- |
| Atlas version | 1.1 |
| Commit recorded | `f847a03d79ba7bea5a1e34f3c920e0a78c691bc7` on `feature/v0.5-spec` |
| Previous baseline | Version 1.0 at `7f2f966ca14f47c33a1e3d3138cd31350ebfcc05` |
| Generation/update date | 2026-12-24 |
| Mode | Incremental update (1.0 → 1.1) from commit range `7f2f966..f847a03`; reason: recorded commit is ancestor of HEAD and changes map to identifiable sections/modules (schemas, contracts, conformance, lint, adoption guidance, resolutions) |
| Scope | Entire repository |
| Metric commands | `git ls-files | wc -l`; `git ls-files | xargs wc -l | tail -1`; per-extension `git ls-files '<glob>' | xargs wc -l | tail -1`; `git ls-files '*.md' | wc -l`; `git ls-files '*.py' | wc -l`; `wc -l bin/harness conformance/reference-adapter/bin/harness adoption/install-skills.sh` |
| Metric delta | Files 57 → 60; total lines 5,494 → 6,964; Markdown 1,991 → 2,473; Python 906 → 1,092; JSON/JSONL 1,821 → 2,598; shell 138 → 163 |
| Baseline health | `bin/harness doctor` PASS; `bin/harness verify` `VERDICT: PASS [profile: full, attempt 1/3]` with validate/loglint-fixture/selftest passing; conformance static+behavioral 12 pass, 0 fail, 1 warn (pre-existing no-cache), 2 skip. System `python3` lacks `jsonschema`; `bin/harness` via `uv` works (and `uv run --with jsonschema` supplies it for standalone checks) |
| Stale-reference check | No tracked files were deleted or renamed in `7f2f966..f847a03`; all previous paths still exist. New paths added: `adoption/agents-block.md`, `adoption/platform-guidance.md`, `docs/RESOLUTIONS-0.5.0.md`; all are indexed in §6 and §12 |
| Historical records | `docs/HISTORY.md`, `docs/STRAIN-REPORT.md`, `docs/RESOLUTIONS-0.4.0.md`, and `conformance/fixtures/finds-bug-run/` are unchanged in v0.5 and marked historical/immutable |

### How to regenerate

Invoke the `code-atlas` skill (regenerate mode) and request a fresh atlas from scratch. Change the major version in §14 and append a new revision entry; carry forward prior revision history.

### How to update incrementally

Invoke the `code-atlas` skill asking for an update. Default to an incremental update from the recorded commit to HEAD:

1. Run `git log f847a03..HEAD --stat` and `git diff --name-status f847a03..HEAD`.
2. Map changed files to affected sections via §6 and §12.
3. Re-read changed files and direct collaborators, patch affected tables/diagrams/index entries, remove stale references.
4. Recompute §1 metrics with the recorded commands.
5. Bump minor version and append a revision entry with date, version, commit range, sections updated, and update-vs-regenerate reason.

### Update triggers

Refresh the atlas when any of these change:

- Contracts in `CONTRACTS.md`.
- Any layer schema or example in `schemas/` (including version bump or new schema), especially matrix/destination/selection/cache fields, doctor attestation, durability rules or routing paths/failure kinds.
- Routing grammar G1–G9, reporting/advisory rules, or `conformance/loglint.py`.
- Conformance check inventory, tiers, report schema (currently 0.2.0) or `conformance/checks.py` interfaces.
- Repository harness declaration/shim, sandbox/protected globs or deny rules.
- Adoption prompt sequence, skills set, installer behaviour/marker validation, managed block contract or platform guidance.
- CI pipeline stages or release/tag/version policy.
- `docs/RESOLUTIONS-*.md` dispositions, deferred schema work (e.g. escalation/verifier-failure reports deferred to v0.6), or historical/glossary documentation.

### Revision history

| Date | Version | Commit range | Change | Sections updated |
| --- | --- | --- | --- | --- |
| 2026-12-24 | 1.0 | Initial at `7f2f966` | Full atlas generated | All sections |
| 2026-12-24 | 1.1 | `7f2f966..f847a03` | Incremental update for v0.5.0: matrix fields and resolved destination/digest model; doctor attestation; evidence durability/transcripts; routing `progress_invalid` and relative paths; lint denominators/zero-citation; conformance checks and report schema 0.2.0; adoption managed block/platform guidance/fail-closed installer/local preview; v0.5 dispositions and README version; refreshed counts and baseline | Header/§1, §2, §3, §4, §5, §6, §7, §8, §9, §10, §11, §12, §13, §14 |

# v0.5.0 Resolutions

> Historical record: this document disposes of the findings, issues, and
> candidates that formed schema set v0.5.0; it is preserved as evidence of how
> v0.5.0 was formed, not maintained as current guidance. Current behaviour is
> defined by [CONTRACTS.md](../CONTRACTS.md). Specialised terms are defined in
> the [glossary](GLOSSARY.md).

This document is the disposition of every open issue and documented candidate
that shaped Tāniko v0.5. The version was cut from real adoption evidence:
extending a Swift Tāniko implementation to a multi-scheme, multi-platform
consumer exposed mismatches in the declaration, evidence, doctor, and routing
documents. Nothing is silently dropped: every issue #2–#15 and every v0.5
candidate or backlog item from [HISTORY.md](HISTORY.md) §6–§7 is either
accepted, marked adapter detail, marked guidance, marked resolved, or deferred
with reasons.

Historical records remain immutable. `conformance/fixtures/finds-bug-run/` is
unchanged anonymized production evidence, and
[STRAIN-REPORT.md](STRAIN-REPORT.md), [RESOLUTIONS-0.4.0.md](RESOLUTIONS-0.4.0.md),
and [HISTORY.md](HISTORY.md) are not edited by this revision.

## Issue dispositions (#2–#15)

| Issue | Disposition | Outcome |
|---|---|---|
| [#2](https://github.com/gingofthesouth/taniko/issues/2) — Multi-scheme and multi-destination matrix | **Accepted** | Declarations may define verification lanes and destinations; legacy single-target declarations expand to one implicit lane and keep bare stage ids. |
| [#3](https://github.com/gingofthesouth/taniko/issues/3) — UI test stages and test plans | **Accepted (core); adapter detail (test-plan mapping)** | UI is a first-class `ui` tier and cost class, never an exclusion. Mapping test plans to test targets stays adapter configuration, not schema surface. |
| [#4](https://github.com/gingofthesouth/taniko/issues/4) — Destination identity and OS constraints | **Accepted** | Destinations declare stable ids, platforms, optional device/arch, and OS constraints. Resolved runtime identity appears in doctor and evidence and is part of cache invalidation. |
| [#5](https://github.com/gingofthesouth/taniko/issues/5) — Non-uniform Xcode lifecycle | **Adapter detail** | Kept in the Apple adapter and documented in [adoption/platform-guidance.md](../adoption/platform-guidance.md); no Tāniko schema change. |
| [#6](https://github.com/gingofthesouth/taniko/issues/6) — Derived data and macOS bundle registration | **Adapter detail** | Adapter-private state is allowed while destination identity must still be attested; documented in [adoption/platform-guidance.md](../adoption/platform-guidance.md). |
| [#7](https://github.com/gingofthesouth/taniko/issues/7) — Matrix evidence schema | **Accepted** | Matrix stage-id grammar, structured lane and destination fields, selection identity, cache-key inputs, and deterministic matching are defined in `verify-result` and the evidence layout. |
| [#8](https://github.com/gingofthesouth/taniko/issues/8) — Destination-aware doctor | **Accepted** | Doctor checks may depend on declared platform/destination, and resolved destination identities are included in the machine attestation. |
| [#9](https://github.com/gingofthesouth/taniko/issues/9) — Optional configuration sections | **Adapter detail** | Tāniko requires only `schema_version`, `toolchain`, `sandbox`, `verify`, and `commands`; sections such as `lint`, `graph`, `sources`, and `workspace` belong to adapter config. Documented in [adoption/platform-guidance.md](../adoption/platform-guidance.md). |
| [#10](https://github.com/gingofthesouth/taniko/issues/10) — Canonical consumer `AGENTS.md` block | **Guidance** | Managed block, markers, preservation outside markers, and fail-closed malformed-marker handling are published in [adoption/agents-block.md](../adoption/agents-block.md); no schema. |
| [#11](https://github.com/gingofthesouth/taniko/issues/11) — Local preview and pin semantics | **Guidance** | Adoption and release guidance for local cache/prefetch and unstamped development binaries is in [adoption/README.md](../adoption/README.md); no schema. |
| [#12](https://github.com/gingofthesouth/taniko/issues/12) — Profiles versus selection flags | **Accepted** | Named profiles select tiers only; lane and destination selection is an orthogonal run filter recorded in evidence and cache identity. A filtered subset is never a full-matrix pass, and `profile_tiers` is cross-checked against the declaration. |
| [#13](https://github.com/gingofthesouth/taniko/issues/13) — macOS UI automation prerequisites | **Guidance** | Unprobeable prerequisites, remediation, and headless timeout behaviour are documented in [adoption/platform-guidance.md](../adoption/platform-guidance.md); the macOS check remains an example, not a required schema field. |
| [#14](https://github.com/gingofthesouth/taniko/issues/14) — Umbrella issue | **Umbrella** | Tracks the linked issues; closes once every disposition above is recorded in this document. |
| [#15](https://github.com/gingofthesouth/taniko/issues/15) — Test-only dependency doctor check | **Adapter detail (doctor guidance)** | Declare optional test-only tooling (for example Python and `jsonschema`) and report absence as a non-halting `warn`; documented in [adoption/platform-guidance.md](../adoption/platform-guidance.md). No schema change. |

## Frozen v0.5 interface decisions

These are the decisions v0.5.0 implements. They are frozen for this version;
adapters pin the schema set exactly.

### Harness declaration

- `verify.destinations` is optional. Each destination has a stable `id`, a
  `platform`, an OS constraint (`latest`, an exact version such as `27.1`, or a
  range such as `>=27.0 <28.0`), and optional `device` and `arch`. The adapter
  resolves each constraint to the newest installed runtime that matches.
- `verify.lanes` is optional. Each lane has a stable `id`, an optional
  `description`, a `tiers` subset, and a `destinations` subset. Declaring lanes
  requires declared destinations. A lane runs its tiers in the global
  `verify.tiers` order.
- A legacy declaration without lanes expands to one implicit lane. Its stage
  ids stay bare tier ids, and no destination is resolved. Legacy declarations
  keep their existing behaviour.
- Matrix stage ids use `<tier>:<lane>/<destination>`. `verify.non_deterministic_stages`
  matches an exact matrix stage id first, then a bare tier id against every
  matrix stage for that tier. A legacy declaration matches bare tier ids
  against its bare stage ids.
- Required declaration sections remain `schema_version`, `toolchain`,
  `sandbox`, `verify`, and `commands`. Adapter sections are optional and
  outside the declaration schema.

### Verify result

- Stage ids use the matrix grammar `<tier>:<lane>/<destination>`; legacy stage
  ids stay unchanged as bare tier ids. A matrix stage carries structured
  optional `lane` and `destination` fields, required whenever the id carries a
  matrix suffix.
- Top-level `selection` carries the effective `lanes` and `destinations` lists
  for a filtered run. Absent selection means the full declared matrix. A result
  with selection is filtered evidence and must never be cited as a
  full-matrix pass.
- `resolved_destinations` records each resolved destination identity: `id`,
  `platform`, resolved `os` version, optional `device` and `arch`, and
  `identity_digest`. It is required for matrix runs with declared destinations;
  legacy runs may omit it.
- Verdict-cache key inputs now include `selection_digest` (over canonical
  selection), `destination_digest` (over canonical resolved destinations), and
  `machine_attestation_digest` (copied from doctor), alongside the working-tree
  hash and profile. A restricted run cannot replay as a full-matrix pass, and a
  resolved point-release change invalidates stale verdicts.
- `profile_tiers` is the profile's base tier ids in declaration order, not
  generated matrix stage ids. It is cross-checked against the declaration's
  profiles and tier order.
- Profiles select tiers; selection is orthogonal. UI stages are first-class
  `ui` tiers, not exclusions. Test-plan mapping remains adapter detail.

### Doctor report

- `resolved_destinations` records the resolved identity for every configured
  destination.
- `machine_attestation.digest` is a sha256 over the canonical declaration
  hash, toolchain check results, machine-fact presence statuses, and resolved
  destination identities sorted by id. `verify-result` may copy this digest
  into its cache key.
- Checks carry optional `platform` and `destination` fields when conditional on
  a destination or platform. Platform-aware checks run only when the
  declaration configures that destination or platform; a legacy declaration
  without destinations keeps the legacy checks.

### Routing record

- `failure_kind` adds `progress_invalid`, distinguishing a produced but
  malformed progress record (or one lacking required evidence) from
  `progress_missing`, where no progress record exists.
- Failure-kind values use one canonical lowercase snake_case spelling. Internal
  spellings map to a schema value before a record is written.
- Routing details that name files use repository-relative paths.

### Evidence durability and conformance

- Cited verify-results, result bundles, logs, progress records, and runner
  transcripts are copied into a run-owned evidence directory before worktree or
  runner cleanup. A path cited by a result must still resolve after cleanup.
- The conformance suite now runs a routing-log grammar fixture check and schema
  negative cases for malformed declarations, selections, destinations, and
  routing records. The grammar lint reports denominators and warns on gate
  activity with zero evidence citations.

## History candidates and backlog dispositions

Every v0.5 candidate and backlog item from [HISTORY.md](HISTORY.md) §6–§7 is
disposed here.

| Candidate or backlog item | Disposition | Outcome or reason |
|---|---|---|
| Cross-check `profile_tiers` against the declaration | **Accepted** | `profile_tiers` is defined as base tier ids; conformance cross-checks it against the declaration's profiles and tier order. |
| Add `progress_invalid` to the failure-kind enum | **Accepted** | Added to `routing-record.failure_kind` with its distinction from `progress_missing`. |
| Align failure-kind spellings | **Accepted** | Schema description records canonical lowercase snake_case spelling and requires mapping internal spellings before writing. |
| Wire the routing grammar lint into conformance | **Accepted** | Conformance includes a routing grammar fixture check against the production fixture, and the self-test exercises it. |
| Lint denominators and zero-citation warning | **Accepted** | Lint output reports checked and resolved counts; gate activity citing zero evidence warns instead of passing vacuously. |
| Repository-relative paths in routing details | **Accepted** | Scope paths are constrained to repository-relative form; `detail` descriptions and routing guidance require repository-relative file paths; conformance negative cases cover absolute and parent-relative paths. |
| Persist verifier and node evidence independently of runner lifetime | **Accepted** | Added the Loop contract's Evidence durability clause; the evidence layout requires copying cited evidence into the run directory before cleanup. |
| Runner transcripts in the evidence layout | **Accepted** | The evidence layout records `transcript.txt` per node and verifier; transcripts are kept in the evidence directory, not reconstructed from console history. |
| Rewrite schema descriptions for readability | **Accepted** | All changed schemas and `progress`, `tool-cache`, and `routing-record` descriptions received a readability pass with no intended semantic change. |
| Escalation-report and verifier-failure-report schemas | **Deferred to v0.6** | Apply the rule of three and wait for sufficient independent samples; the samples in hand do not yet justify freezing a shape. |
| Name new tests and their author-node in verify counts | **Deferred** | Test author attribution waits for a concrete sample or implementation need; executed counts remain the required evidence. |
| Per-node cost fields | **Deferred** | Waits for a concrete sample or implementation need; no measured per-node cost shape is stable yet. |
| Runner cost-cap budgets in plans | **Deferred** | Waits for a concrete implementation need; the measured cost-cap baseline is recorded, but the plan shape is not yet stable. |
| Promote provenance-in-failure-output from advisory to linted | **Deferred** | Waits for a concrete sample or implementation need; remains advisory guidance for v0.5. |
| Template or example adapters per product type | **Deferred** | Belongs with the post-v0.5 generic-harness spike; Tāniko remains a framework whose adopters tailor their adapter. |
| Plan-file topology ownership | **Deferred (engine-owned)** | Remains engine-version-specific and is not schematised; no plan-file topology schema is added here. |
| Graph-layer schema or topology | **Not added (engine-owned)** | Graph topology and hook invocation protocol stay engine-owned. Only graph execution evidence (the routing record and grammar) is schema surface. |
| Origin-app backlog items (a)–(g) | **Resolved / adapter-side** | Plan validation, new-source prompt template, test-mirror tier, orchestrator-checked red→green, bypass hardening, secret scanning, and merge-request review are origin-adapter operational items, not Tāniko schema changes. |
| Progress markdown versus JSON | **Resolved (v0.4)** | Settled by `progress.json` and schema-conforming skeletons prepared by the orchestrator. |
| Real full-pipeline verify document from the origin app | **Adopter-side evidence** | Remains wanted as adopter evidence; it is not a schema change and does not block the frozen v0.5 interface. |
| Housekeeping (repository, naming, CI gates) | **Done** | Completed in earlier work; this repository carries CI validation, conformance self-test, grammar lint, and installer smoke tests. |

## Umbrella closure

Issue [#14](https://github.com/gingofthesouth/taniko/issues/14) is the umbrella
over issues #2–#13 and #15. Every linked issue now has a recorded disposition
above: accepted for schema or contract change, adapter detail with an owning
document, guidance with a published adoption document, or closed with rationale.
The umbrella can close once this record is merged.

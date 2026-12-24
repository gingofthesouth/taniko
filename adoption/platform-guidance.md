# Platform and adapter guidance

This document records doctor and adapter guidance that emerged from
multi-platform adoption. Some items are Tāniko guidance (how any conforming
adapter should behave); others are explicitly adapter-owned detail (the Apple
or Xcode adapter owns the configuration, and Tāniko does not prescribe it).
Each item names its owner so adopters know what the contracts require and what
their adapter decides.

| Item | Owner | Tāniko surface |
|---|---|---|
| [#13](https://github.com/gingofthesouth/taniko/issues/13) macOS UI automation prerequisites | Tāniko guidance plus adapter example | Doctor guidance/remediation; not a required schema field |
| [#15](https://github.com/gingofthesouth/taniko/issues/15) Test-only dependencies | Tāniko guidance plus adapter detail | Toolchain declaration or doctor capability check; non-halting `warn` |
| [#5](https://github.com/gingofthesouth/taniko/issues/5) Non-uniform Xcode lifecycle | Adapter-owned detail | None; adapter config and docs |
| [#6](https://github.com/gingofthesouth/taniko/issues/6) Derived-data ownership | Adapter-owned detail plus a Tāniko destination rule | Destination identity attestation; layout stays adapter-private |
| [#9](https://github.com/gingofthesouth/taniko/issues/9) Optional configuration sections | Tāniko contract plus adapter-owned detail | Required declaration sections; adapter sections stay adapter config |

## macOS UI automation prerequisites (#13)

**Owner: Tāniko guidance; platform check is an adapter example.**

Some macOS UI automation environments require a one-time operator approval in
Xcode before automation can run. That environment prerequisite cannot be
reliably probed from a headless process: a check that claims to detect approval
can produce both false passes and false failures.

Guidance:

- Treat the approval as a documented operator prerequisite, not a probeable
  fact. Put the remediation in the check's or adapter's remediation text: what
  to open in Xcode, what to approve, and how the operator can confirm it.
- A headless run may time out while enabling automation mode on first use.
  Document that an initial timeout can be approval-related and needs the
  remediation, rather than an automatic retry loop that hides the prerequisite.
- Keep the macOS check as an example or adapter-specific check with
  remediation text. Do not add a required schema field for it; the doctor
  report already carries `detail` and `remediation` on checks.

**Adapter-owned:** the concrete check id, wording, and any example check in the
Apple adapter's doctor implementation.

## Test-only dependencies (#15)

**Owner: Tāniko guidance; exact check ids are adapter detail.**

Optional test-only tooling — for example Python and `jsonschema` used by
validation scripts or conformance checks — should be discoverable before work
starts rather than discovered as a test failure.

Guidance:

- Declare test-only dependencies in the toolchain or as a doctor capability
  check so absence is known at session start.
- For optional test-only tooling, a non-halting `warn` is appropriate: doctor
  returns status `warn` with exit 0. Absence degrades the optional checks and
  is visible, but it is not environment drift for the core harness. Required
  toolchain entries remain halting drift.
- Failing late as a test failure is worse: it misattributes missing
  environment tooling to the code under test and wastes a verification
  attempt.

**Adapter-owned:** the exact check id, `kind`, `requirement`, `found`, and
`remediation` text. No schema change is needed.

## Xcode lifecycle is adapter detail (#5)

**Owner: adapter-owned detail (Apple/Xcode adapter).**

Do not assume every Xcode scheme supports `xcodebuild build-for-testing`
followed by `test-without-building`. Some schemes need a combined `build` and
`test` invocation, and some test-only invocations are valid only when a prior
build's evidence proves the build is current.

Guidance for the adapter:

- Choose the lifecycle per scheme in adapter configuration and document which
  lifecycle each scheme uses.
- State any prior-build evidence rules explicitly: when a test-only step is
  allowed, and what evidence proves its build inputs are current.
- Keep the tier command deterministic and the resulting stage evidence honest;
  that is Tāniko's requirement. The lifecycle choice itself is adapter-owned.

**Tāniko surface:** none. No Tāniko schema change.

## Derived-data ownership is adapter detail (#6)

**Owner: adapter-owned detail, with one Tāniko destination rule.**

Derived-data layout is adapter-private state:

- Simulator destinations can isolate derived data per destination so builds for
  different destinations do not interfere.
- macOS product destinations can share derived-data product directories to
  avoid duplicate LaunchServices bundle-ID registrations that occur when the
  same bundle id is built into separate product directories.
- Per-destination locks remain where any product or derived-data directory is
  shared, so concurrent work cannot corrupt it.

The Tāniko rule that is not adapter-optional: destination identity must be
attested in doctor and verify evidence (the resolved destination identity and
its digest). Adapter-private files under the state directory are permitted;
they must not make the attested destination identity ambiguous.

**Tāniko surface:** destination identity and digest in `doctor-report` and
`verify-result`; no schema change for storage layout.

## Optional configuration sections (#9)

**Owner: Tāniko contract (required versus optional sections); adapter-owned
detail (adapter sections).**

Tāniko's harness declaration requires only:

- `schema_version`
- `toolchain`
- `sandbox`
- `verify`
- `commands`

Adapter-specific sections such as `lint`, `graph`, `sources`, and `workspace`
are optional and belong to adapter configuration — for example the Apple
adapter's own `taniko-harness.config.json` — not to the Tāniko harness
declaration schema. The declaration schema rejects unknown top-level fields.

A consumer adopting only the Harness and Loop layers needs no placeholders:
omit optional adapter sections rather than adding empty `graph`, `lint`, or
`workspace` stubs to satisfy a schema. Nothing in Tāniko requires them.

**Adapter-owned:** the names, shape, and defaults of adapter configuration
sections and their documentation.

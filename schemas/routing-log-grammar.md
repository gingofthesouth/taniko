# Routing-Log Grammar (version 0.2)

This document is for anyone implementing a graph layer that writes a routing log, or tooling that reads one.

JSON Schema validates routing records one at a time; it cannot express the rules that exist *between* records. Real implementations proved that gap exploitable: logs made of perfectly valid records still told false histories — open brackets on failure, success narratives for failed runs — and cited evidence that did not exist.

This grammar is the sequence-level contract. `conformance/loglint.py` is its executable form: a log is conformant only when every record passes the schema **and** the whole log passes the lint.

## The ten rules

**G1 — Total order.** `seq` is dense and monotonic from 0. One writer assigns it; parallel node events interleave but never collide.

**G2 — Time flows forward.** `at` is nondecreasing with `seq`.

**G3 — Brackets balance.** Every `enter` has a later `exit` for the same node id; no exit without enter; no re-enter while open. This holds for *terminal failures too*: a node that fails still closes its bracket (`fail`, then `exit` with the failure detail). An unclosed bracket is indistinguishable from a crashed, truncated log — which is exactly why the rule exists.

**G4 — Runs conclude.** The final record is the `exit` of the first-entered (root) node, success or failure. "The log just stops" is not an outcome.

**G5 — Spawn precedes entry.** A spawned node's `enter` follows its `spawn`.

**G6 — Restore points at entry.** Model-node and root enters carry a `checkpoint` (whose `git_ref` the record schema now constrains to a resolved SHA).

**G7 — Fan-out independence.** Sibling `spawn` records under one run declare pairwise-disjoint `scope.writes`. This makes the graph layer's core correctness property auditable from the log alone.

**G8 — Evidence resolves, validates, and is plausible** (requires the run's evidence directory). Every `verify_ref` resolves to a verify-result document that parses, validates against the schema, has matching canonical digests (`identity_digest`, `selection_digest`, `destination_digest` when present), is not a replay of a flaky-rescued verdict, and has `started_at` within the run's time window (±300s skew). This is the anti-fabrication rule: a document claiming a midnight-January-1st verify inside an August run is caught here, not by `format: date-time`. A schema-invalid or digest-mismatched document is not counted as resolved.

**G9 — Conditional payloads.** `route` carries `decision`, `retry` carries `attempt`, `spawn` carries `parent_node_id` (re-checked so the lint stands alone).

**G10 — Repository-relative scope paths.** Paths in `scope.reads` and `scope.writes` must be repository-relative: no absolute paths, drive-letter paths, or `..` segments. Older logs remain schema-valid, but new logs fail the lint when scope paths escape the repository.

## Reporting and advisory rules

The lint reports what it actually checked: records inspected, unique evidence references resolved, total citations, and gate citations. It never prints a bare "evidence resolves". If the log contains gate activity and no gate record cites `verify_ref`, the lint emits a `LOGLINT WARN` for a possible vacuous gate pass. The warning does not change the exit code; a violation does.

- Terminal failure output should print its provenance: run id, routing-log path, and report paths. This became a requirement after its absence caused a real evidence mix-up in live review.
- `failure_kind` should be set on fail, escalate, and rollback events, using the canonical snake_case enum from the schema.
- `merge` should be structured rather than smuggled through `detail`.
- Paths named in `detail`, `scope`, and evidence references should be repository-relative or run-evidence-relative, never machine-specific absolute paths.
- Cited evidence must remain readable after worktree or runner cleanup. Copy it into the run evidence directory before clean.

## The reference fixture

`conformance/fixtures/finds-bug-run/` is a real production log: a two-node fan-out whose adversarial verifier found a planted bug — the gate working, recorded honestly.

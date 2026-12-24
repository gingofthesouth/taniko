# Evidence Directory Layout (informative)

This document records where a graph run keeps its evidence files on disk. It is *informative*, not contractual: a recommended convention rather than an enforced schema.

The first graph-layer implementation converged on this layout; any adapter would otherwise reinvent it differently. A conformance check may follow once a second implementation exists.

## The layout

```
<state-dir>/graph/<run-id>/
├── routing.jsonl            # append-only routing log (schema + grammar conformant)
├── state.json               # orchestrator run state (engine-owned, unschematized)
├── verify-results/          # every verify-result cited by any verify_ref, as <ref>.json
├── <node-id>/
│   ├── prompt.txt           # the rendered prompt the node ran with
│   ├── progress.json        # node-scoped progress (schema-conformant, node_id set)
│   ├── transcript.txt       # runner console transcript for this node (or runner.log)
│   └── verify/              # node-local copies of its verify evidence
├── verifier/
│   ├── prompt.txt           # adversarial verifier prompt
│   ├── progress.json        # verifier progress record
│   ├── transcript.txt       # verifier runner console transcript
│   └── verify/              # verifier verify evidence and result bundles
├── escalation-<node>.json   # on budget exhaustion (shape unschematized until a later version)
├── verifier-failure.json    # on adversarial-gate trip (same)
└── worktrees/               # live only while the run exists; reaped by clean
```

## The principles behind it

- `verify-results/` is the resolution root for grammar rule G8: every cited evidence reference must exist there.
- **Evidence is durable; worktrees and branches are state.** Before a worktree, branch, or runner is cleaned up, copy the node and verifier evidence that a report or routing record cites into the run directory. This includes verify-results, result bundles, progress records, runner transcripts, and any failure reports. A path cited in evidence must resolve after `clean`.
- Runner transcripts belong inside the run evidence directory. Post-mortems should read one folder, not reconstruct console history by hand.
- Routing details that name files use repository-relative paths, so a log stays readable after the run directory moves to another machine.
- Preserving a failed verifier's worktree (pointed to by its report) is what made this layout's biggest catch possible: a reviewer ran one git command in a preserved worktree and found that no content had ever flowed through the pipeline.

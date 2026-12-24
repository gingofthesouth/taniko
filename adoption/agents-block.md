# The managed `AGENTS.md` block

Tāniko adopters can publish a managed block of generic operating rules inside
their canonical instructions file (`AGENTS.md`, `CLAUDE.md`, or equivalent).
The block carries operating rules that are true for any Tāniko adoption; it
does not carry project-specific build, target, or test commands. Those stay
outside the block, where the adopting repository owns them.

## Canonical block

Copy this block verbatim, including the marker lines:

```markdown
<!-- taniko-managed-start -->
## Tāniko operating rules

- **Done means verified.** A change is complete only when verifier evidence says
  so: run the verify command and read its exit code and output. Paste gate
  output, never describe it. Model confidence is not evidence.
- **Doctor first; halt on drift.** Run the harness doctor command before any
  work. If doctor reports drift or failed health, halt and repair the
  environment or update the declaration. Never proceed and hope.
- **Never edit protected gate paths.** Do not edit verifier scripts, test
  configuration, the harness declaration, hooks, or other declared protected
  paths. They are read-only to the agent being gated; changes go through an
  operator-reviewed path.
- **State is gitignored.** Progress records, tool caches, checkpoints, and
  other session state live in the declared state directory and are never
  committed.
- **Read narrowly.** Failures carry bounded feedback. Read the distilled
  summary first and query retained logs narrowly (search for a pattern or
  error; do not load whole logs). The artifact is the authority; summaries
  above it are places for errors to live.
- **Parallel work needs disjoint write scopes.** Split work by file ownership
  before task type. Two workers that may write the same paths are serialized,
  not parallel. Shared reads are fine.
- **Record strain notes.** Note friction between this project and the generic
  Tāniko contracts in the project's strain file (Needed / Offered /
  Implemented), with a marker where the delta implies a spec change.
<!-- taniko-managed-end -->
```

## Merge contract

The block is maintained idempotently by exact marker lines on their own lines:

- `<!-- taniko-managed-start -->` begins the managed block.
- `<!-- taniko-managed-end -->` ends the managed block.

A merger (tool or operator) follows these rules:

1. **Absent markers:** append the canonical block to the target file, leaving
   existing content untouched. Add a blank line between existing content and the
   block when the file is not empty.
2. **Valid marked block:** there is exactly one begin marker and one end marker
   and the begin marker comes first. Replace only the marked region — from the
   begin marker through the end marker inclusive — with the canonical block.
   Preserve everything before and after the markers byte-for-byte, including
   consumer rules, headings, and custom sections.
3. **Malformed markers — fail closed:** if the file has an orphan marker
   (begin without end, or end without begin), reversed markers (end before
   begin), duplicate markers (more than one begin or more than one end), or
   markers not on their own exact lines, do not write the file. Report the
   malformed marker state and leave the file unchanged so an operator can
   repair it. Never guess which marker was intended.

Re-running the merger on a valid file is a no-op: the block is replaced with
identical content and everything outside it is unchanged.

## Relationship to the skills index

The skills index uses a separate pair of markers,
`<!-- taniko-skills-start -->` and `<!-- taniko-skills-end -->`, maintained by
[install-skills.sh](install-skills.sh). The two marker pairs are independent:

- Do not merge the managed block into the skills index or place it between the
  skills markers; `install-skills.sh` replaces the region between its markers.
- Do not place the managed block markers inside the skills-index region or vice
  versa.
- The installer fails closed on malformed skills-index markers (orphan,
  reversed, or duplicate) before modifying `AGENTS.md`; apply the same
  fail-closed rule to the managed block.

## What stays outside the block

Project-specific rules stay outside the managed markers:

- target and scheme names, build commands, and test commands;
- project-specific test conventions and evidence-provisioning rules;
- tool-specific entry-point notes and pointer text;
- any operating rule that is specific to the adopting repository rather than
  generic to a Tāniko harness.

Because only the marked region is replaced, these rules survive block updates.

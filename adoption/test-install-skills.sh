#!/usr/bin/env bash
# Smoke-test install-skills.sh in every mode and prove malformed skill-index
# markers fail closed without modifying AGENTS.md or installing skill files.
set -eu

SELF_DIR=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
INSTALL="$SELF_DIR/install-skills.sh"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

for tool in claude copilot codex opencode cursor all; do
    target="$WORK/valid-$tool"
    mkdir -p "$target"
    "$INSTALL" --tool "$tool" --target "$target" >/dev/null
    "$INSTALL" --tool "$tool" --target "$target" >/dev/null
    case "$tool" in
        claude)         probe="$target/.claude/skills/taniko-validate-run/SKILL.md"; expected=5 ;;
        copilot)        probe="$target/.github/skills/taniko-validate-run/SKILL.md"; expected=5 ;;
        codex|opencode) probe="$target/.agents/skills/taniko-validate-run.md";       expected=6 ;;
        cursor)         probe="$target/.cursor/rules/taniko-validate-run.mdc";       expected=5 ;;
        all)            probe="$target/.cursor/rules/taniko-validate-run.mdc";       expected=21 ;;
    esac
    [ -f "$probe" ] || { echo "FAIL($tool): missing $probe"; exit 1; }
    [ "$(find "$target" -type f | wc -l | tr -d ' ')" -eq "$expected" ] || {
        echo "FAIL($tool): expected $expected files"; exit 1; }
    if [ "$tool" = codex ] || [ "$tool" = opencode ] || [ "$tool" = all ]; then
        [ "$(grep -c 'taniko-skills-start' "$target/AGENTS.md")" -eq 1 ] || {
            echo "FAIL($tool): AGENTS.md marker missing or duplicated"; exit 1; }
    fi
done

check_rejected() { # name, AGENTS.md content
    name=$1
    content=$2
    target="$WORK/bad-$name"
    mkdir -p "$target"
    printf '%s\n' "$content" > "$target/AGENTS.md"
    before=$(cksum < "$target/AGENTS.md")
    if "$INSTALL" --tool codex --target "$target" >/dev/null 2>&1; then
        echo "FAIL($name): malformed markers accepted"; exit 1
    fi
    after=$(cksum < "$target/AGENTS.md")
    [ "$before" = "$after" ] || { echo "FAIL($name): AGENTS.md modified"; exit 1; }
    [ ! -e "$target/.agents" ] || { echo "FAIL($name): skill files written"; exit 1; }
}

check_rejected orphan-begin '<!-- taniko-skills-start -->'
check_rejected orphan-end '<!-- taniko-skills-end -->'
check_rejected reversed $'<!-- taniko-skills-end -->\n<!-- taniko-skills-start -->'
check_rejected duplicate-begin $'<!-- taniko-skills-start -->\n<!-- taniko-skills-start -->\n<!-- taniko-skills-end -->'
check_rejected duplicate-end $'<!-- taniko-skills-start -->\n<!-- taniko-skills-end -->\n<!-- taniko-skills-end -->'
check_rejected inline 'text <!-- taniko-skills-start -->'
check_rejected inline-end 'text <!-- taniko-skills-end -->'

echo "install-skills smoke: PASS (six valid modes, seven malformed marker states rejected)"

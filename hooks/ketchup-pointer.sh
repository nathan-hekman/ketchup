#!/bin/bash
# Name the other sessions you have been typing in, once, near the top of a new
# one.
#
# Runs on UserPromptSubmit rather than SessionStart because that is where the
# signal is: a scheduled task, an autonomous triage and a skill launch all type
# through the same door a keyboard does, and only the text tells them apart.
#
# Once per session, roughly 40 tokens, names only — the substance costs nothing
# until /ketchup is run.
set -uo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
payload=$(cat)

read_field() {
  printf '%s' "$payload" | python3 -c \
    "import json,sys; print((json.load(sys.stdin).get('$1') or '')[:200])" 2>/dev/null
}
prompt=$(read_field prompt)
session=$(read_field session_id)

mode=$(python3 "$root/scripts/ketchup_state.py" status 2>/dev/null | awk '{print $3}')
[ "$mode" = "off" ] && exit 0
hours=$(python3 -c "
import json,sys;sys.path.insert(0,'$root/scripts')
from ketchup_state import load; print(load()['hours'])" 2>/dev/null || echo 6)

# A bare slash command arrives here as "/name" — the <command-message> wrapper
# only reaches the transcript afterwards, so guarding on the wrapper alone would
# miss it. Scheduled tasks and spawned agents match the rest: their prompt text
# really is the block.
if [ "$mode" != "all" ]; then
  case "$prompt" in
    "/"*|"<command-message>"*|"<scheduled-task"*|"<local-command"*|\
    "Base directory for this skill:"*) exit 0 ;;
  esac
fi

state_dir="$HOME/.claude/ketchup/seen"
mkdir -p "$state_dir" || exit 0
[ -n "$session" ] || exit 0
marker="$state_dir/$session"
[ -e "$marker" ] && exit 0
: > "$marker"

# Sweep markers older than a week so the directory does not grow forever.
find "$state_dir" -type f -mtime +7 -delete 2>/dev/null

timeout 5 python3 "$root/scripts/recent_human_sessions.py" \
  --mode pointer --hours "$hours" --exclude-session "$session" 2>/dev/null
exit 0

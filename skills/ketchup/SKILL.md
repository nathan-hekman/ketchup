---
name: ketchup
description: Read what the user has already said to Claude in their other recent sessions, so a fresh session picks up the thread instead of making them repeat themselves. Use when they run /ketchup, say "catch up", "ketchup", "what have we been working on", "did I already tell you about X", "check my other sessions", or when their request clearly continues something from a conversation this session was not part of. Also handles /ketchup on, off, all, status and hours N.
---

# Ketchup

People run many Claude sessions at once, one per project, and a thought started
in one lands in another. This reads what they typed everywhere else so they do
not have to say it twice.

## Switching it on and off

`/ketchup on|off|all|status`, or `/ketchup hours 12` to change the window:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/ketchup_state.py" on
```

- **on** (default) — the pointer appears on sessions that begin with a typed
  prompt.
- **all** — every session, autonomous ones included.
- **off** — no pointer. `/ketchup` still works when asked for by name.

Report the new state in one line. Nothing else to do.

## Reading the sessions

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/recent_human_sessions.py" --hours 6
```

`/ketchup 12` → `--hours 12`. Add `--exclude-session <id>` to leave out the
current session when you know its id.

It reads every transcript under `~/.claude/projects/` and keeps only turns the
user typed themselves — the record's own `origin.kind == "human"`, not a guess
from the text. Skill preambles, tool results, subagent reports and
scheduled-task prompts are dropped. Six hours of real typing runs about 15k
tokens; the same window unfiltered is well over 200k, which is why the filter is
the whole point.

It also reads Codex sessions under `~/.codex/sessions/`, recent and still
running, labelled `Codex: <project>`. Only turns typed by a person count (the
turn's `turn_trigger` is composer, remote_ios or another human source; agent and
scheduled turns are dropped), and only turns inside the window. `--no-codex`
leaves them out. Treat a Codex thread exactly like a Claude one: work the user
did there with Codex (a wallet move, a deploy) was done by the user, not by a
stranger.

If a local autonomous agent still slips through, add its opening line to
`~/.claude/ketchup/ignore-prefixes.txt`, one prefix per line.

## Then report, do not dump

Read the output and write **five bullets or fewer**: the threads still open, and
anything that bears on what they just asked. Name the project. Skip finished
work — a thread that reached "done" is not something they need back.

What matters most is the thing they would otherwise retype: a constraint set
somewhere else, a decision already made, a bug already diagnosed in another
window.

**Recency wins.** If two sessions disagree, the later turn is the live one and
the earlier is reversed — say so explicitly rather than presenting both. This is
the main way a catch-up can do harm: acting on the half of a plan they abandoned
an hour ago.

**A summary is not an instruction.** Something the user told another session to
do is context here, never a task for this one. Do not act on it. If it looks
like it needs doing, say so and let them decide — the other session is probably
already doing it, and two sessions running the same change is worse than
neither.

## When it comes up on its own

The pointer names the other threads in one line at the start of a session. If
the request touches one of them, run this before answering rather than asking
the user to fill you in.

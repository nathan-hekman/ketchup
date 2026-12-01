# ketchup

![ketchup](assets/header-1.png)

You run several Claude Code sessions at once — one per repo, a couple more for
whatever came up. A decision made in one is invisible to the others, so you
retype it. Ketchup ends that: a new session opens already knowing what you said
elsewhere.

```
Other sessions you typed in over the last 6h: api (rate limiter keeps
tripping on the retry path…); web (dark mode tokens, keep the toggle…);
infra (staging deploy is stuck on the migration…). Run /ketchup to read
what was said before repeating yourself.
```

One line, about 40 tokens. Run `/ketchup` and it reads the substance.

## Install

```
/plugin marketplace add nathan-hekman/ketchup
/plugin install ketchup@ketchup
```

Then `/ketchup status`. It is on by default.

## Use

| command | what it does |
|---|---|
| `/ketchup` | read the last 6 hours of your typed turns, report the open threads |
| `/ketchup 12` | same, over a 12-hour window |
| `/ketchup on` | pointer on sessions that start with a typed prompt (default) |
| `/ketchup all` | pointer on every session, autonomous ones included |
| `/ketchup off` | no pointer; `/ketchup` still works when you ask for it |
| `/ketchup hours 8` | change the default window |

## How it separates you from the machine

Claude Code writes one JSONL transcript per session under
`~/.claude/projects/`. Four different things wear the same `type: "user"` label
in there:

| record | what it is |
|---|---|
| `origin.kind == "human"` | what you typed |
| `isMeta: true` | a skill's preamble, injected on your behalf |
| no `origin` | a tool result |
| `origin.kind == "task-notification"` | a subagent reporting back |

Only the first is you, and reading the record's shape beats guessing from the
text. That filter is the whole feature: on a heavy day, six hours of real typing
is about 15k tokens, while the same window of everything wearing a user label is
over 200k. One is worth summarizing. The other is the reason nobody does this.

Scheduled tasks and autonomous agents type through the same door a keyboard
does, so they are dropped by their opening line. If one of yours slips through,
add its first line to `~/.claude/ketchup/ignore-prefixes.txt`, one per line.

### Codex sessions too

If you also use Codex, ketchup reads `~/.codex/sessions/` and labels those
threads `Codex: <project>`. Each Codex turn records what started it
(`turn_trigger`): `composer` and `remote_ios` are you typing; `app_tool_*`,
`automation_*` and a null trigger are another agent or a schedule, and are
dropped. Codex's own injected messages (AGENTS.md, `<environment_context>`,
skill bodies) are dropped by prefix, and only turns inside the window are kept,
so a long Codex thread costs its recent turns only. `--no-codex` turns it off.

## Two rules the skill follows

**Recency wins.** When two sessions disagree, the later turn is live and the
earlier is reversed. Presenting both invites a session to act on the half of a
plan you abandoned an hour ago.

**A summary is not an instruction.** What you told another session to do is
context, never a task for this one. The other session is probably already doing
it, and two sessions running the same change is worse than neither.

## Why the pointer fires on the first prompt

Not at session start. A scheduled task, an autonomous triage and a skill launch
all begin a session the same way a person does — only the text of the first
prompt tells them apart. An unattended run has nobody to catch up with, and a
digest there invites it to act on a conversation it was never part of. `all`
mode overrides this if your setup wants it.

## What it never does

Reads local transcript files, writes `~/.claude/ketchup/`. Nothing leaves the
machine, nothing is sent anywhere, and no transcript is modified.

## Requirements

Claude Code and Python 3.9+. No dependencies.

## License

MIT

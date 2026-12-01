#!/usr/bin/env python3
"""What you have been typing to Claude in your other sessions, recently.

Answers the question a fresh session cannot: "what have we already been over
today?" Claude Code writes one JSONL transcript per session under
~/.claude/projects/<project-slug>/<session-id>.jsonl, and this reads across all
of them.

The whole trick is telling apart four things that share the `type: "user"`
record:

    origin.kind == "human"        what you typed
    isMeta: true                  a skill's own preamble, injected on his behalf
    (no origin)                   a tool result
    origin.kind == "task-notification"   a subagent reporting back

Only the first is you. Filtering on the record's own shape rather than guessing
from the text is what makes this cheap: 6 hours of real typing is ~15k tokens,
where the same window of everything wearing a user label is ~200k.

Some senders still reach the human path because remote-control and spawned
sessions type through the same door a keyboard does — scheduled tasks and
autonomous agents among them. They announce themselves in their opening line and
are dropped by prefix.

Codex sessions (~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl) are read too and
labelled "Codex". There the human test is the turn's own
`task_started.turn_attribution.turn_trigger`: composer, remote_ios, queue,
edit_user_message and user are a person typing; app_tool_*, automation_* and a
null trigger are another agent or a schedule. Codex also injects AGENTS.md,
<environment_context> and skill bodies as user messages; those are dropped by
prefix. Only Codex turns inside the window are kept, so a long-running Codex
thread costs its recent turns, not its whole history.

  --mode pointer   one line naming the other live threads (for the hook)
  --mode full      every human turn, grouped by session (for /catchup)
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

PROJECTS = Path.home() / ".claude" / "projects"
CODEX_SESSIONS = Path.home() / ".codex" / "sessions"

# First lines that mean a machine is typing. Matched on the turn's opening, so a
# message that merely mentions one of these is unaffected.
MACHINE_PREFIXES = (
    "<command-message>",
    "<scheduled-task",
    "<local-command",
    "Base directory for this skill:",
    "Caveat:",
)

# Extra opening lines to treat as machine-authored, one per line, from
# ~/.claude/ketchup/ignore-prefixes.txt. Autonomous agents in a given setup
# announce themselves in their own words; this is where you name them.
def _extra_prefixes() -> tuple[str, ...]:
    path = Path.home() / ".claude" / "ketchup" / "ignore-prefixes.txt"
    try:
        lines = path.read_text().splitlines()
    except OSError:
        return ()
    return tuple(ln.strip() for ln in lines
                 if ln.strip() and not ln.lstrip().startswith("#"))


def _text(entry: dict) -> str:
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, list):
        content = "".join(p.get("text", "") for p in content
                          if isinstance(p, dict) and p.get("type") == "text")
    return content.strip() if isinstance(content, str) else ""


def _human_turns(path: Path) -> tuple[list[tuple[str, str]], str]:
    """(turns the human typed, oldest first; the session's working directory)."""
    out: list[tuple[str, str]] = []
    cwd = ""
    try:
        with path.open(errors="ignore") as fh:
            for line in fh:
                try:
                    entry = json.loads(line)
                except Exception:
                    continue
                if not cwd and entry.get("cwd"):
                    cwd = str(entry["cwd"])
                if entry.get("type") != "user" or entry.get("isMeta"):
                    continue
                if (entry.get("origin") or {}).get("kind") != "human":
                    continue
                text = _text(entry)
                if not text or "<system-reminder>" in text:
                    continue
                if text.startswith(MACHINE_PREFIXES + _extra_prefixes()):
                    continue
                out.append((entry.get("timestamp", ""), text))
    except OSError:
        pass
    return out, cwd


def collect(hours: float, exclude: str = "") -> list[dict]:
    """Sessions with at least one typed turn inside the window, newest first."""
    cutoff = time.time() - hours * 3600
    sessions = []
    for path in PROJECTS.glob("*/*.jsonl"):
        try:
            mtime = path.stat().st_mtime
        except OSError:
            continue
        if mtime < cutoff or (exclude and path.stem == exclude):
            continue
        turns, cwd = _human_turns(path)
        if not turns:
            continue
        sessions.append({
            "project": path.parent.name,
            "session_id": path.stem,
            "cwd": cwd,
            "mtime": mtime,
            "turns": [t for _ts, t in turns],
        })
    sessions.sort(key=lambda s: -s["mtime"])
    return sessions


# --- Codex -------------------------------------------------------------------

CODEX_HUMAN_TRIGGERS = {"composer", "remote_ios", "queue", "edit_user_message",
                        "user"}
CODEX_INJECTED_PREFIXES = (
    "# AGENTS.md", "<environment_context>", "<skill>", "<task>",
    "<send_user_message_question_reply>", "<turn_aborted>", "<user_instructions>",
    "# Files mentioned by the user", "<subagent", "<permissions",
)


def _iso_to_epoch(ts: str) -> float:
    try:
        from datetime import datetime
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0.0


def _codex_turns(path: Path, cutoff: float) -> tuple[list[str], str, str]:
    """(typed turns inside the window, cwd, session id) for one Codex rollout."""
    out: list[str] = []
    seen: set[str] = set()
    cwd = sid = ""
    human = True  # files without turn attribution: trust the prefix filter
    try:
        with path.open(errors="ignore") as fh:
            for line in fh:
                # Cheap pre-filter: most lines are tool calls and token counts.
                if ("session_meta" not in line and "task_started" not in line
                        and '"user"' not in line):
                    continue
                try:
                    entry = json.loads(line)
                except Exception:
                    continue
                payload = entry.get("payload") or {}
                kind = entry.get("type")
                if kind == "session_meta":
                    cwd = cwd or str(payload.get("cwd") or "")
                    sid = sid or str(payload.get("id") or "")
                    continue
                if kind == "event_msg" and payload.get("type") == "task_started":
                    attr = payload.get("turn_attribution")
                    if isinstance(attr, dict):
                        human = attr.get("turn_trigger") in CODEX_HUMAN_TRIGGERS
                    continue
                if (kind != "response_item" or payload.get("type") != "message"
                        or payload.get("role") != "user" or not human):
                    continue
                if _iso_to_epoch(entry.get("timestamp", "")) < cutoff:
                    continue
                text = "".join(c.get("text", "") for c in payload.get("content") or []
                               if isinstance(c, dict)).strip()
                if not text or text.startswith(CODEX_INJECTED_PREFIXES
                                               + MACHINE_PREFIXES + _extra_prefixes()):
                    continue
                if text in seen:  # compaction can replay a turn
                    continue
                seen.add(text)
                out.append(text)
    except OSError:
        pass
    return out, cwd, sid


def collect_codex(hours: float) -> list[dict]:
    cutoff = time.time() - hours * 3600
    sessions = []
    if not CODEX_SESSIONS.is_dir():
        return sessions
    for path in CODEX_SESSIONS.glob("*/*/*/*.jsonl"):
        try:
            mtime = path.stat().st_mtime
        except OSError:
            continue
        if mtime < cutoff:
            continue
        turns, cwd, sid = _codex_turns(path, cutoff)
        if not turns:
            continue
        sessions.append({
            "project": "codex",
            "session_id": sid or path.stem,
            "cwd": cwd,
            "mtime": mtime,
            "turns": turns,
            "tool": "Codex",
        })
    return sessions


# A project directory is named by its path with every separator turned into a
# dash: /Users/ada/src/api -> "-Users-ada-src-api". That is not reversible — a
# directory named "cy-scraper-new" is indistinguishable from three nested ones.
# So the label comes from the `cwd` each transcript records, and the slug is
# only the fallback.
def _label(session: dict) -> str:
    prefix = "Codex: " if session.get("tool") == "Codex" else ""
    cwd = session.get("cwd") or ""
    if cwd:
        name = Path(cwd).name
        if name:
            return prefix + name
    return prefix + (session.get("project", "").strip("-").split("-")[-1] or "home")


def _gist(turns: list[str]) -> str:
    """The turn that best says what a session was about.

    The opening line is usually it, but not always — a thread that starts "use
    /faq" or "B." is answering something and names nothing. So: the first turn
    long enough to carry a subject, else the longest one there is.
    """
    for turn in turns:
        flat = " ".join(turn.split())
        if len(flat) >= 25:
            return flat
    return " ".join(max(turns, key=len).split())


def render_pointer(sessions: list[dict], hours: float, limit: int = 5) -> str:
    if not sessions:
        return ""
    parts = []
    for s in sessions[:limit]:
        parts.append(f"{_label(s)} ({_gist(s['turns'])[:46].strip()}…)")
    more = len(sessions) - len(parts)
    tail = f", +{more} more" if more > 0 else ""
    return (f"Other sessions you typed in over the last {hours:g}h: "
            f"{'; '.join(parts)}{tail}. "
            f"Run /ketchup to read what was said before repeating yourself.")


def render_full(sessions: list[dict], hours: float, max_chars: int = 400) -> str:
    if not sessions:
        return f"No sessions with typed input in the last {hours:g}h."
    lines = [f"# Your typed turns, last {hours:g}h "
             f"({len(sessions)} sessions, newest first)", ""]
    for s in sessions:
        when = time.strftime("%m-%d %H:%M", time.localtime(s["mtime"]))
        lines.append(f"## {when} · {_label(s)} · {s['session_id'][:8]}")
        for turn in s["turns"]:
            flat = " ".join(turn.split())
            if len(flat) > max_chars:
                flat = flat[:max_chars].rstrip() + "…"
            lines.append(f"- {flat}")
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--hours", type=float, default=6.0)
    ap.add_argument("--mode", choices=("pointer", "full"), default="full")
    ap.add_argument("--exclude-session", default="",
                    help="session id to leave out (normally the caller's own)")
    ap.add_argument("--max-chars", type=int, default=400,
                    help="per-turn truncation in full mode")
    ap.add_argument("--no-codex", action="store_true",
                    help="leave out Codex sessions (~/.codex/sessions)")
    args = ap.parse_args()

    sessions = collect(args.hours, args.exclude_session)
    if not args.no_codex:
        sessions += collect_codex(args.hours)
        sessions.sort(key=lambda s: -s["mtime"])
    if args.mode == "pointer":
        out = render_pointer(sessions, args.hours)
    else:
        out = render_full(sessions, args.hours, args.max_chars)
    if out:
        print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

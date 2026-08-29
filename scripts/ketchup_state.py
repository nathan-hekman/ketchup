#!/usr/bin/env python3
"""On/off switch for the ketchup pointer, read by the hook and set by the skill.

State lives in ~/.claude/ketchup/config.json rather than in settings.json, so
turning ketchup off never risks a bad edit to the file that configures every
other hook.

Three modes:

    on    (default) pointer on sessions that begin with a typed prompt
    all   pointer on every session, autonomous ones included
    off   no pointer; /ketchup still works when asked for by name

`all` exists for setups where scheduled runs genuinely want the context. It is
not the default, because an autonomous session has no one to catch up with, and
a digest there invites an unattended run to act on a decision from a
conversation it was never part of.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

CONFIG = Path.home() / ".claude" / "ketchup" / "config.json"
DEFAULTS = {"mode": "on", "hours": 6}
MODES = ("on", "off", "all")


def load() -> dict:
    cfg = dict(DEFAULTS)
    try:
        cfg.update(json.loads(CONFIG.read_text()))
    except Exception:
        pass
    if cfg.get("mode") not in MODES:
        cfg["mode"] = DEFAULTS["mode"]
    try:
        cfg["hours"] = float(cfg.get("hours", 6)) or 6
    except (TypeError, ValueError):
        cfg["hours"] = 6
    return cfg


def save(**changes) -> dict:
    cfg = load()
    cfg.update(changes)
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(cfg, indent=2) + "\n")
    return cfg


def main() -> int:
    args = sys.argv[1:]
    if not args or args[0] in ("status", "get"):
        cfg = load()
        print(f"ketchup is {cfg['mode']} · window {cfg['hours']:g}h · {CONFIG}")
        return 0
    verb = args[0].lower()
    if verb in MODES:
        cfg = save(mode=verb)
        print(f"ketchup {cfg['mode']} · window {cfg['hours']:g}h")
        return 0
    if verb == "hours" and len(args) > 1:
        cfg = save(hours=float(args[1]))
        print(f"ketchup {cfg['mode']} · window {cfg['hours']:g}h")
        return 0
    print(f"usage: ketchup_state.py [on|off|all|status|hours N]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

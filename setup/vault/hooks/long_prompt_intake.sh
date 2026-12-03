#!/usr/bin/env bash
# UserPromptSubmit hook: for long typed messages, remind Claude to do the intake step
# (numbered restatement of every ask, confirm, then task list). Added 2026-11-29.
# Disable for a session with LONG_PROMPT_INTAKE=0.
[[ "${LONG_PROMPT_INTAKE:-1}" != "1" ]] && exit 0
input=$(cat 2>/dev/null || true)
[[ -z "$input" ]] && exit 0
printf '%s' "$input" | python3 -c '
import json, sys
try:
    d = json.load(sys.stdin)
except Exception:
    sys.exit(0)
p = (d.get("prompt") or "").strip()
if not p or p.startswith("/") or p.startswith("<"):
    sys.exit(0)
if len(p) >= 600:
    print("Intake reminder (long message, %d characters): before starting, count the separate asks in this message. If there are four or more, or any is unclear, reply first with a numbered list restating EVERY ask in one line, where each will run (main window or which agent), and a question beside any you are unsure of. Wait for confirmation, then make that list the task list. If the message is one clear task, proceed normally." % len(p))
' 2>/dev/null
exit 0

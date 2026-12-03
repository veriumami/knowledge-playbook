#!/usr/bin/env bash
# PostToolUse / PostToolUseFailure hook for WebFetch and WebSearch.
# When a fetch fails or comes back blocked, remind Claude of the access ladder so a source is
# never written off after one failed request. Added 2026-11-30. Disable with ACCESS_LADDER=0.
[[ "${ACCESS_LADDER:-1}" != "1" ]] && exit 0
input=$(cat 2>/dev/null || true)
[[ -z "$input" ]] && exit 0
printf '%s' "$input" | python3 -c '
import json, re, sys
try:
    d = json.load(sys.stdin)
except Exception:
    sys.exit(0)
ev = d.get("hook_event_name") or "PostToolUse"
tool = d.get("tool_name") or ""
if tool not in ("WebFetch", "WebSearch"):
    sys.exit(0)
resp = d.get("tool_response")
text = resp if isinstance(resp, str) else json.dumps(resp or "")
text += " " + str(d.get("error") or "") + " " + str(d.get("tool_error") or "")
low = text.lower()
url = (d.get("tool_input") or {}).get("url") or (d.get("tool_input") or {}).get("query") or ""
blocked = ev == "PostToolUseFailure" or bool(re.search(
    r"\b(401|403|407|429|451)\b|forbidden|access denied|unable to fetch|could not be fetched|failed to fetch|blocked|captcha|are you a robot|"
    r"enable javascript|paywall|subscribe to (read|continue)|sign in to (read|continue|view)|log in to (read|continue|view)|institutional access|purchase (this )?(article|pdf)", low))
if tool == "WebFetch" and not blocked and len(text.strip()) < 200:
    blocked = True          # an empty page usually means the content needs a real browser
if not blocked:
    sys.exit(0)
msg = ("Access ladder (this request failed or came back blocked: %s). Do not call the source unavailable and do not write NOT VERIFIED yet. "
       "Step 1: open the same address in Claude in Chrome (the logged-in browser), which gets past most 403s, paywalls the user has access to, and pages that need JavaScript. "
       "Step 2: if that also fails, or no browser tool is available in this session, add the source to the project list with "
       "`python3 _meta/tools/needed_sources.py add <project dir> --title ... --claim ... --where ... --tried ...` and tell the user exactly which item to download. "
       "Step 3: until the file is in the project, anything that depends on it is NOT VERIFIED; do not fill the gap from memory or from a snippet.") % (url[:160] or tool)
print(json.dumps({"hookSpecificOutput": {"hookEventName": ev, "additionalContext": msg}}))
' 2>/dev/null
exit 0

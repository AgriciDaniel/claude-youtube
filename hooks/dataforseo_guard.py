#!/usr/bin/env python3
"""PreToolUse hook: no call to the MCP server `dataforseo` without a person's yes.

DataForSEO bills each call. This hook puts the estimated price into Claude Code's own
permission prompt. Where nobody can answer a prompt it refuses the call. It never allows
one by itself, makes no request and reads no key.

The server belongs to DataForSEO, so it cannot check a one-time ticket as our own paid
scripts in other repositories do. The prompt is the approval, one for each call.

Limit: it runs only where the plugin is on, and only for a server with this name. Whether
a rule that allows the tool can skip the prompt is not documented; docs/dataforseo.md has
an ask rule for that.
Prices: skills/youtube/references/dataforseo-integration.md. A test compares the two.
"""

import json
import os
import re
import sys
from decimal import Decimal

PRICES_READ = "2026-12-24"
SERVER = re.compile(r"mcp__(?:.*_)?dataforseo__(.+)", re.I | re.S)
# Modes that show a prompt. In every other mode, also one that is new, the call is refused.
PROMPT_MODES = ("default", "acceptEdits", "plan", "auto")

VIDEO, SEARCH_PAGE = Decimal("0.006"), Decimal("0.002")
LABS_CALL, LABS_ROW = Decimal("0.012"), Decimal("0.00012")
# Tool of server 2.8.10: price of a call, price of each unit, the field that sets the number
# of units, how many of it make one unit, its value if left out, and its highest value.
# The Labs tools without a limit are priced at the highest one: the server's own default can change.
PRICES = {
    "serp_youtube_organic_live_advanced": (0, SEARCH_PAGE, "block_depth", 20, 20, 200),
    "serp_youtube_video_comments_live_advanced": (0, SEARCH_PAGE, "depth", 20, 20, 200),
    "serp_youtube_video_info_live_advanced": (VIDEO, 0, None, 1, 0, 0),
    "serp_youtube_video_subtitles_live_advanced": (VIDEO, 0, None, 1, 0, 0),
    "kw_data_google_ads_search_volume": (Decimal("0.09"), 0, None, 1, 0, 0),
    "kw_data_google_trends_explore": (Decimal("0.011"), 0, None, 1, 0, 0),
    "dataforseo_labs_google_keyword_ideas": (LABS_CALL, LABS_ROW, "limit", 1, 1000, 1000),
    "dataforseo_labs_google_keyword_suggestions": (LABS_CALL, LABS_ROW, "limit", 1, 1000, 1000),
    "dataforseo_labs_google_related_keywords": (LABS_CALL, LABS_ROW, "limit", 1, 1000, 1000),
    "dataforseo_labs_google_keyword_overview": (LABS_CALL, LABS_ROW, "keywords", 1, 1000, 1000),
    "dataforseo_labs_bulk_keyword_difficulty": (LABS_CALL, LABS_ROW, "keywords", 1, 1000, 1000),
    "dataforseo_labs_search_intent": (LABS_CALL, LABS_ROW, "keywords", 1, 1000, 1000),
}


def size(value, if_missing, highest):
    """The number that a field asks for. What cannot be read counts as the highest."""
    if value is None:
        return if_missing
    if isinstance(value, list) and value:
        return len(value)
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    return highest


def estimate(tool, arguments):
    """The price of one call in US dollars, or None for a tool that is not in the table."""
    if tool not in PRICES:
        return None
    call, unit, field, per_unit, if_missing, highest = PRICES[tool]
    units = -(-size(arguments.get(field), if_missing, highest) // per_unit) if field else 0
    price = call + unit * units
    # "Include clickstream data" doubles the price of a Labs call.
    return price * 2 if arguments.get("include_clickstream_data") not in (None, False) else price


def decide(event, attended=True):
    """The decision and its reason, for the event that Claude Code sends."""
    match = SERVER.fullmatch(str(event.get("tool_name")))
    arguments = event.get("tool_input")
    if not match or not isinstance(arguments, dict):
        return "deny", "This call cannot be read, so its price is unknown. Nothing was sent."
    mode = event.get("permission_mode")
    if not attended or (mode is not None and mode not in PROMPT_MODES):
        return "deny", ("DataForSEO bills each call, and this session shows no prompt in which a person could "
                        "approve it. Nothing was sent. Go on without this data and report it as not measured.")
    price = estimate(match[1].lower(), arguments)
    if price is None:
        return "ask", ("DataForSEO bills most calls, and this plugin knows no price for this tool. "
                       "See dataforseo.com/pricing before you approve.")
    return "ask", (f"DataForSEO bills this call to your account: about ${price.normalize():f}. Estimate for one call from "
                   f"the prices read on {PRICES_READ}; the real charge can differ.")


def main():
    try:
        event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        decision, reason = decide(event, os.environ.get("CLAUDE_CODE_SESSION_ATTENDED") != "0")
    except Exception:  # whatever went wrong, the call must not go out
        decision, reason = "deny", "The price check for DataForSEO failed, so the call was refused. Nothing was sent."
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                             "permissionDecisionReason": reason}}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

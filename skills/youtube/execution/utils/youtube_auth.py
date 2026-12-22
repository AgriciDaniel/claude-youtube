"""
Access to the YouTube APIs: an API key for public data, a Google sign-in for own data.

The key comes only from the environment variable YOUTUBE_API_KEY. The sign-in is
done once by a person with --login. The data scripts never open a browser. How long a
sign-in lasts: https://developers.google.com/identity/protocols/oauth2 (read 2026-12-22)
"""

import contextlib
import json
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # leave nothing in the skill folder
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from utils.common import (
    TMP_DIR, Parser, command, emit, fail, load_state, missing_packages, restrict, start,
    write_private,
)

TOKEN_PATH = TMP_DIR / "youtube_oauth_token.json"
CLIENT_SECRETS_PATH = Path.home() / ".claude" / "youtube_client_secrets.json"
OLD_KEY_PATH = Path.home() / ".claude" / "youtube-credentials.json"
LOGIN_SECONDS = 300
SCOPES = [
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/youtube.readonly",
]

READ_OLD_KEY = {
    "posix": """export YOUTUBE_API_KEY="$(python3 -I -c 'import json, pathlib; """
             """print(json.loads((pathlib.Path.home() / ".claude" / "youtube-credentials.json")"""
             """.read_text(encoding="utf-8"))["api_key"])')\"""",
    "nt": "$env:YOUTUBE_API_KEY = (Get-Content -Raw "
          "\"$HOME\\.claude\\youtube-credentials.json\" | ConvertFrom-Json).api_key",
}
PROFILE = {"posix": "~/.bashrc or ~/.zshrc", "nt": "the file that $PROFILE names"}

NEXT_STEPS = [
    ("quotaExceeded|dailyLimitExceeded",
     "Today's quota of the Google Cloud project is used up. It resets at midnight Pacific Time."),
    ("rateLimitExceeded|userRateLimitExceeded", "Wait a minute and run the command again."),
    ("API_KEY_INVALID|keyInvalid", "Check that YOUTUBE_API_KEY holds the full, current key."),
    ("accessNotConfigured|SERVICE_DISABLED",
     "Enable YouTube Data API v3, and YouTube Analytics API for own data, in the Google Cloud project."),
    ("API_KEY_.*_BLOCKED|ipRefererBlocked",
     "The key's restrictions block this call. Change them in the Google Cloud project."),
    ("insufficientPermissions|ACCESS_TOKEN_SCOPE_INSUFFICIENT|authError",
     "Sign in again with youtube_auth.py --login and allow both permissions."),
    (".*NotFound", "Check the ID or address. The item may be private or deleted."),
]


def get_api_key():
    """Return the YouTube Data API key from the environment, or None."""
    return os.environ.get("YOUTUBE_API_KEY", "").strip() or None


def missing_key():
    """Say how to provide the key. The old key file is named but never read."""
    system = "nt" if os.name == "nt" else "posix"
    error = {"error": "YOUTUBE_API_KEY is not set"}
    if OLD_KEY_PATH.exists():
        error["old_key_file"] = f"{OLD_KEY_PATH} is no longer used and was not read."
        error["command"] = READ_OLD_KEY[system]
        error["next_step"] = (
            "In your own terminal, run the line in 'command', then start Claude Code from that "
            f"terminal. To keep the key for later sessions, add the same line to {PROFILE[system]}.")
    else:
        line = ('$env:YOUTUBE_API_KEY = "YOUR_KEY"' if system == "nt"
                else 'export YOUTUBE_API_KEY="YOUR_KEY"')
        error["next_step"] = (
            "Create an API key in the Google Cloud console with YouTube Data API v3 enabled. Under "
            "the key's API restrictions, allow only YouTube Data API v3. In "
            f"your own terminal, run {line} and start Claude Code from that terminal. To keep the "
            f"key for later sessions, add the same line to {PROFILE[system]}.")
    return error


def describe_api_error(exc, error="YouTube API request failed"):
    """Turn an exception into a dict that is safe to print.

    The text of a Google client error contains the request URL, and with it the
    API key. Only the HTTP status and the reason codes are returned, or the name
    of the exception when there was no HTTP response.
    """
    status = getattr(getattr(exc, "resp", None), "status", None)
    reasons = []
    try:
        body = json.loads(exc.content)["error"]
        for item in body.get("errors", []) + body.get("details", []):
            reason = item.get("reason")
            if reason and re.fullmatch(r"\w{1,80}", reason) and reason not in reasons:
                reasons.append(reason)
        # With alt=json, as the client library asks, Google names a bad key only in the message.
        if "API key not valid" in body.get("message", "") and "API_KEY_INVALID" not in reasons:
            reasons.append("API_KEY_INVALID")
    except Exception:
        pass  # no readable error body

    if status is None:
        next_step = "Check the internet connection and run the command again."
    elif status >= 500:
        next_step = "YouTube had a problem. Run the command again in a few minutes."
    else:
        next_step = "Check the arguments, and that this key or account may read the data."
    for pattern, step in NEXT_STEPS:
        if any(re.fullmatch(pattern, reason) for reason in reasons):
            next_step = step
            break

    return {
        "error": error,
        "status": status,
        "reason": ", ".join(reasons) or type(exc).__name__,
        "next_step": next_step,
    }


def _secure_token():
    """Tighten a token file and folder that an older version left open."""
    if TOKEN_PATH.exists():
        restrict(TMP_DIR, 0o700)
        restrict(TOKEN_PATH, 0o600)


def get_data_api_service():
    """Return (YouTube Data API service, error) for public data."""
    _secure_token()
    try:
        from googleapiclient.discovery import build
    except ImportError:
        return None, missing_packages()

    api_key = get_api_key()
    if not api_key:
        return None, missing_key()
    try:
        return build("youtube", "v3", developerKey=api_key), None
    except Exception as e:
        return None, describe_api_error(e, "Failed to build YouTube service")


def login_command():
    return command(Path(__file__).resolve(), "--login")


def not_signed_in(why):
    return {"error": f"Not signed in: {why}",
            "next_step": f"In your own terminal, run: {login_command()}"}


def missing_client_secrets():
    return {
        "error": "The OAuth client file is missing",
        "next_step": "In the Google Cloud console, enable YouTube Analytics API and YouTube Data "
                     "API v3, create an OAuth client of type Desktop app, and save its JSON file as "
                     f"{CLIENT_SECRETS_PATH}. Then run in your own terminal: {login_command()}",
    }


def get_oauth_credentials():
    """Return (credentials, error) from the saved sign-in. Never starts a new one."""
    try:
        from google.auth.exceptions import TransportError
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
    except ImportError:
        return None, missing_packages()

    if not TOKEN_PATH.exists():
        if not CLIENT_SECRETS_PATH.exists():
            return None, missing_client_secrets()
        return None, not_signed_in("no saved sign-in")
    _secure_token()

    try:
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
    except Exception:
        return None, not_signed_in("the saved sign-in cannot be read")
    if creds.valid:
        return creds, None
    try:
        creds.refresh(Request())
    except TransportError as e:
        return None, describe_api_error(e, "Could not reach Google to renew the sign-in")
    except Exception:
        return None, not_signed_in(
            "Google did not renew the saved sign-in. While the OAuth consent screen is in "
            "Testing, a sign-in lasts 7 days")
    try:
        write_private(TOKEN_PATH, creds.to_json())
    except OSError:
        pass  # the renewed sign-in still works for this run
    return creds, None


def login():
    """Sign in through the browser. Only for a person at a terminal."""
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError:
        return missing_packages()
    if not CLIENT_SECRETS_PATH.exists():
        return missing_client_secrets()
    if not sys.stdin.isatty():
        return not_signed_in("the sign-in opens a browser and waits for a person")

    try:
        flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRETS_PATH), SCOPES)
    except Exception:
        return {"error": "The OAuth client file is not usable",
                "next_step": "Download the JSON file of a Desktop app client again and save it "
                             f"as {CLIENT_SECRETS_PATH}"}
    try:
        with contextlib.redirect_stdout(sys.stderr):  # the library prints the address
            creds = flow.run_local_server(port=0, timeout_seconds=LOGIN_SECONDS)
    except (Exception, KeyboardInterrupt) as e:
        return {"error": "The sign-in was not completed", "reason": type(e).__name__,
                "next_step": f"Run it again, answer in the browser within {LOGIN_SECONDS // 60} "
                             "minutes, and allow both permissions."}
    try:
        write_private(TOKEN_PATH, creds.to_json())
    except OSError as e:
        return {"error": f"Could not save the sign-in to {TOKEN_PATH}: {e.strerror}",
                "next_step": "Make that folder writable and sign in again."}
    return {"status": "ok", "type": "oauth", "token_path": str(TOKEN_PATH)}


def check_auth(auth_type):
    """Report whether access is set up. Makes no request and shows no part of a secret."""
    if auth_type == "api_key":
        if not get_api_key():
            return {"status": "missing", "type": "api_key", **missing_key()}
        result = {"status": "ok", "type": "api_key", "source": "YOUTUBE_API_KEY"}
        if OLD_KEY_PATH.exists():
            result["old_key_file"] = f"{OLD_KEY_PATH} is no longer used."
        return result

    if not TOKEN_PATH.exists():
        if CLIENT_SECRETS_PATH.exists():
            return {"status": "needs_auth", "type": "oauth", **not_signed_in("no saved sign-in")}
        return {"status": "missing", "type": "oauth", **missing_client_secrets()}
    if not (load_state(TOKEN_PATH) or {}).get("refresh_token"):
        return {"status": "needs_auth", "type": "oauth",
                **not_signed_in("the saved sign-in cannot be read")}
    return {"status": "ok", "type": "oauth", "token_path": str(TOKEN_PATH),
            "note": "A saved sign-in was found. It was not tested with Google."}


def main():
    start()
    parser = Parser("Check or set up access to the YouTube APIs.")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", choices=["api_key", "oauth"],
                        help="show whether access is set up, without a request")
    action.add_argument("--login", action="store_true",
                        help="sign in through the browser; run this in your own terminal")
    args = parser.parse_args()

    result = login() if args.login else check_auth(args.check)
    if "error" in result:
        fail(**result)
    emit(result)


if __name__ == "__main__":
    main()

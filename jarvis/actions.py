"""Turn the AI's requested actions into something a device can do.

- iPhone: each action becomes a URL that the Siri Shortcut opens (YouTube search, tel: call, app scheme).
- Mac: the same URL is opened with the `open` command, and apps open with `open -a`.
"""

import json
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote_plus, urlparse

# URL schemes of common iPhone apps. Add your own here.
IPHONE_APP_SCHEMES = {
    "youtube": "youtube://",
    "instagram": "instagram://app",
    "whatsapp": "whatsapp://",
    "spotify": "spotify://",
    "maps": "maps://",
    "messages": "sms://",
    "facetime": "facetime://",
}


class ActionError(Exception):
    pass


def load_contacts() -> dict[str, str]:
    """Contacts live in ~/.jarvis/contacts.json, e.g. {"mom": "+15551234567"}."""
    path = Path(os.environ.get("JARVIS_HOME", Path.home() / ".jarvis")) / "contacts.json"
    if not path.exists():
        return {}
    return {k.lower(): v for k, v in json.loads(path.read_text()).items()}


def action_to_url(action: dict, platform: str) -> str | None:
    """Return the URL for an action, or None when the action is not a URL (open_app on Mac)."""
    kind, value = action["type"], action["value"].strip()
    if kind == "play_youtube":
        return "https://www.youtube.com/results?search_query=" + quote_plus(value)
    if kind == "web_search":
        return "https://www.google.com/search?q=" + quote_plus(value)
    if kind == "open_url":
        if urlparse(value).scheme not in ("http", "https"):
            raise ActionError(f"Refused to open non-web URL: {value}")
        return value
    if kind == "call":
        number = load_contacts().get(value.lower())
        if number is None and value.replace("+", "").replace(" ", "").isdigit():
            number = value
        if number is None:
            raise ActionError(f"No phone number saved for '{value}'. Add it to contacts.json.")
        return "tel:" + number.replace(" ", "")
    if kind == "open_app":
        if platform == "mac":
            return None
        scheme = IPHONE_APP_SCHEMES.get(value.lower())
        if scheme is None:
            raise ActionError(f"Don't know how to open the iPhone app '{value}'.")
        return scheme
    raise ActionError(f"Unknown action type: {kind}")


def run_on_mac(action: dict) -> None:
    if sys.platform != "darwin":
        raise ActionError("Mac actions can only run on macOS.")
    url = action_to_url(action, "mac")
    cmd = ["open", url] if url else ["open", "-a", action["value"]]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
    if result.returncode != 0:
        raise ActionError(f"{' '.join(cmd)} failed: {result.stderr.strip()}")

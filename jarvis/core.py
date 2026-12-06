"""The Jarvis brain: memory + AI + actions. Used by both the Mac voice loop and the iPhone server."""

import os
from datetime import datetime
from pathlib import Path

from .actions import ActionError, action_to_url, run_on_mac
from .memory import Memory

SYSTEM_PROMPT = """You are {name}, a voice assistant for one person. Your replies are spoken aloud,
so keep "reply" short (1-3 sentences), natural, and free of markdown.

The user is on: {platform}. Current time: {now}.

You can ask the device to do things by adding items to "actions":
- play_youtube: value = what to search on YouTube (e.g. "lofi music")
- open_url: value = a full https:// URL
- web_search: value = search query
- open_app: value = app name (e.g. "Spotify", "Instagram")
- call: value = contact name or phone number
Only add an action when the user asked for it. If you can't do something (e.g. trading,
posting to Instagram, or anything not in this list), say so honestly in "reply"; never pretend.

"remember": put any lasting fact about the user worth keeping (preferences, names, routines).
Leave it empty otherwise.

"lesson": if the user is correcting you or telling you that you did something wrong, write
one short rule you should follow next time (e.g. "When user says 'music', play Nepali songs").
Otherwise use an empty string.

Things you know about the user:
{facts}

Lessons learned from past mistakes (follow these):
{lessons}
"""


def _bullets(items: list[str]) -> str:
    return "\n".join(f"- {i}" for i in items) if items else "- (none yet)"


def _to_alternating(history: list[tuple[str, str]]) -> list[dict]:
    """Merge same-role neighbours and drop leading assistant turns so the API accepts the history."""
    out: list[dict] = []
    for role, text in history:
        if not out and role != "user":
            continue
        if out and out[-1]["role"] == role:
            out[-1]["content"] += "\n" + text
        else:
            out.append({"role": role, "content": text})
    return out


class Jarvis:
    def __init__(self, provider=None, memory: Memory | None = None):
        home = Path(os.environ.get("JARVIS_HOME", Path.home() / ".jarvis"))
        self.name = os.environ.get("JARVIS_NAME", "Jarvis")
        self.memory = memory or Memory(home / "memory.db")
        if provider is None:
            from .llm import make_provider

            provider = make_provider()
        self.provider = provider

    def handle(self, text: str, platform: str) -> dict:
        """platform: "mac" (actions run here) or "iphone" (actions returned as URLs)."""
        self.memory.add_message("user", text)
        system = SYSTEM_PROMPT.format(
            name=self.name,
            platform=platform,
            now=datetime.now().strftime("%A %Y-%m-%d %H:%M"),
            facts=_bullets(self.memory.facts()),
            lessons=_bullets(self.memory.lessons()),
        )
        result = self.provider.complete(system, _to_alternating(self.memory.recent_messages()))

        for fact in result.get("remember", []):
            self.memory.add_fact(fact)
        if result.get("lesson"):
            self.memory.add_lesson(result["lesson"], "user_feedback")

        reply = result.get("reply", "")
        urls, errors = [], []
        for action in result.get("actions", []):
            try:
                if platform == "mac":
                    run_on_mac(action)
                else:
                    url = action_to_url(action, platform)
                    if url:
                        urls.append(url)
            except ActionError as e:
                errors.append(str(e))
                # Learning from mistakes: failed actions are stored and shown to the AI next time.
                self.memory.add_lesson(f"Action {action['type']}('{action['value']}') failed: {e}", "action_error")

        if errors:
            reply = (reply + " But there was a problem: " + "; ".join(errors)).strip()
        self.memory.add_message("assistant", reply)
        return {"reply": reply, "open_url": urls[0] if urls else "", "urls": urls, "errors": errors}

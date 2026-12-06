import json

import pytest
from fastapi.testclient import TestClient

from jarvis.core import Jarvis
from jarvis.memory import Memory
from jarvis.server import create_app


class FakeProvider:
    """Returns a canned response and records what it was sent."""

    def __init__(self, response):
        self.response = response
        self.calls = []

    def complete(self, system, messages):
        self.calls.append((system, messages))
        return self.response


def make(tmp_path, response):
    provider = FakeProvider(response)
    return Jarvis(provider=provider, memory=Memory(tmp_path / "m.db")), provider


def resp(reply="ok", actions=(), remember=(), lesson=""):
    return {"reply": reply, "actions": list(actions), "remember": list(remember), "lesson": lesson}


def test_youtube_becomes_url_on_iphone(tmp_path):
    j, _ = make(tmp_path, resp("Playing music", [{"type": "play_youtube", "value": "lofi music"}]))
    out = j.handle("open youtube and play music", "iphone")
    assert out["open_url"] == "https://www.youtube.com/results?search_query=lofi+music"
    assert out["reply"] == "Playing music"


def test_call_uses_contacts(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_HOME", str(tmp_path))
    (tmp_path / "contacts.json").write_text(json.dumps({"Mom": "+1 555 0100"}))
    j, _ = make(tmp_path, resp("Calling mom", [{"type": "call", "value": "mom"}]))
    assert j.handle("call mom", "iphone")["open_url"] == "tel:+15550100"


def test_failed_action_becomes_lesson_and_is_shown_next_time(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_HOME", str(tmp_path))
    j, provider = make(tmp_path, resp("Calling", [{"type": "call", "value": "bob"}]))
    out = j.handle("call bob", "iphone")
    assert out["errors"] and "bob" in out["reply"]
    j.handle("hello", "iphone")
    assert "No phone number saved for 'bob'" in provider.calls[-1][0]


def test_feedback_lesson_and_facts_persist(tmp_path):
    j, provider = make(tmp_path, resp(remember=["Likes Nepali songs"], lesson="Play Nepali songs for 'music'"))
    j.handle("no, I meant Nepali songs", "iphone")
    # New Jarvis on the same database = restart; it must still know.
    j2 = Jarvis(provider=provider, memory=Memory(tmp_path / "m.db"))
    j2.handle("play music", "iphone")
    system = provider.calls[-1][0]
    assert "Likes Nepali songs" in system and "Play Nepali songs" in system


def test_non_web_url_refused(tmp_path):
    j, _ = make(tmp_path, resp("ok", [{"type": "open_url", "value": "file:///etc/passwd"}]))
    out = j.handle("open it", "iphone")
    assert out["open_url"] == "" and out["errors"]


def test_history_alternates(tmp_path):
    j, provider = make(tmp_path, resp())
    j.handle("a", "iphone")
    j.handle("b", "iphone")
    roles = [m["role"] for m in provider.calls[-1][1]]
    assert roles == ["user", "assistant", "user"]


def test_server_requires_token(tmp_path):
    j, _ = make(tmp_path, resp("hi"))
    client = TestClient(create_app(jarvis=j, token="secret"))
    assert client.post("/command", json={"text": "hi"}).status_code == 401
    r = client.post("/command", json={"text": "hi"}, headers={"X-Jarvis-Token": "secret"})
    assert r.status_code == 200 and r.json()["reply"] == "hi"


def test_test_page_and_token_file(tmp_path, monkeypatch):
    from jarvis.server import load_or_create_token

    monkeypatch.delenv("JARVIS_TOKEN", raising=False)
    monkeypatch.setenv("JARVIS_HOME", str(tmp_path))
    tok = load_or_create_token()
    assert len(tok) > 20 and load_or_create_token() == tok  # same token after restart
    assert oct((tmp_path / "token").stat().st_mode)[-3:] == "600"
    j, _ = make(tmp_path, resp("hi"))
    page = TestClient(create_app(jarvis=j, token=tok)).get("/")
    assert page.status_code == 200 and "Jarvis connection test" in page.text and tok not in page.text


def test_unknown_provider(monkeypatch):
    from jarvis.llm import make_provider

    monkeypatch.setenv("JARVIS_PROVIDER", "nope")
    with pytest.raises(ValueError):
        make_provider()

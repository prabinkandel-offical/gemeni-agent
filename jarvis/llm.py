"""AI providers. Each one takes a system prompt + conversation and returns a dict matching RESPONSE_SCHEMA.

Pick the provider with the JARVIS_PROVIDER env var: "gemini" (default) or "claude".
"""

import json
import os

ACTION_TYPES = ["open_url", "play_youtube", "open_app", "call", "web_search"]

RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "reply": {"type": "string"},
        "actions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "type": {"type": "string", "enum": ACTION_TYPES},
                    "value": {"type": "string"},
                },
                "required": ["type", "value"],
                "additionalProperties": False,
            },
        },
        "remember": {"type": "array", "items": {"type": "string"}},
        "lesson": {"type": "string"},
    },
    "required": ["reply", "actions", "remember", "lesson"],
    "additionalProperties": False,
}


class LLMError(RuntimeError):
    pass


class ClaudeProvider:
    def __init__(self):
        import anthropic

        self._anthropic = anthropic
        self.client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY or an `ant auth login` profile
        self.model = os.environ.get("JARVIS_CLAUDE_MODEL", "claude-opus-5-5")

    def complete(self, system: str, messages: list[dict]) -> dict:
        try:
            response = self.client.beta.messages.create(
                model=self.model,
                max_tokens=16000,
                system=system,
                messages=messages,
                # "low" effort keeps voice replies fast; raise it if answers feel shallow.
                output_config={
                    "effort": os.environ.get("JARVIS_EFFORT", "low"),
                    "format": {"type": "json_schema", "schema": RESPONSE_SCHEMA},
                },
                # If the model declines on safety grounds, the API retries on a fallback model.
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        except self._anthropic.RateLimitError as e:
            raise LLMError("Claude rate limit hit, try again in a moment") from e
        except self._anthropic.APIStatusError as e:
            raise LLMError(f"Claude API error {e.status_code}") from e
        except self._anthropic.APIConnectionError as e:
            raise LLMError("Cannot reach the Claude API") from e

        if response.stop_reason == "refusal":
            return {"reply": "I can't help with that one.", "actions": [], "remember": [], "lesson": ""}
        text = next((b.text for b in response.content if b.type == "text"), "")
        return json.loads(text)


class GeminiProvider:
    def __init__(self):
        from google import genai
        from google.genai import types

        self._types = types
        self.client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        # Model names change often; set JARVIS_GEMINI_MODEL to a current one from Google AI Studio.
        self.model = os.environ.get("JARVIS_GEMINI_MODEL", "gemini-2.5-flash")

    def complete(self, system: str, messages: list[dict]) -> dict:
        contents = [
            self._types.Content(
                role="model" if m["role"] == "assistant" else "user",
                parts=[self._types.Part(text=m["content"])],
            )
            for m in messages
        ]
        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=contents,
                config=self._types.GenerateContentConfig(
                    system_instruction=system + "\n\nReply ONLY with JSON matching this schema:\n"
                    + json.dumps(RESPONSE_SCHEMA),
                    response_mime_type="application/json",
                ),
            )
        except Exception as e:  # google-genai raises several error types; report them uniformly
            raise LLMError(f"Gemini API error: {e}") from e
        return json.loads(response.text)


def make_provider():
    name = os.environ.get("JARVIS_PROVIDER", "gemini").lower()
    if name == "claude":
        return ClaudeProvider()
    if name == "gemini":
        return GeminiProvider()
    raise ValueError(f"Unknown JARVIS_PROVIDER: {name!r} (use 'gemini' or 'claude')")

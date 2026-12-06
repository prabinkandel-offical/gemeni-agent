"""HTTP server for the iPhone Siri Shortcut. Run on your Mac:  python -m jarvis.server

The Shortcut POSTs {"text": "..."} with header X-Jarvis-Token and gets back
{"reply": "...", "open_url": "..."}: it speaks the reply and opens the URL.
"""

import os
import secrets

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel

from .core import Jarvis
from .llm import LLMError


class Command(BaseModel):
    text: str


def create_app(jarvis: Jarvis | None = None, token: str | None = None) -> FastAPI:
    token = token or os.environ.get("JARVIS_TOKEN")
    if not token:
        raise RuntimeError("Set JARVIS_TOKEN to a long random secret before starting the server.")
    app = FastAPI(title="Jarvis")
    state = {"jarvis": jarvis}

    def check_token(x_jarvis_token: str = Header(default="")):
        if not secrets.compare_digest(x_jarvis_token, token):
            raise HTTPException(status_code=401, detail="bad token")

    @app.post("/command", dependencies=[Depends(check_token)])
    def command(cmd: Command):
        if state["jarvis"] is None:
            state["jarvis"] = Jarvis()
        try:
            return state["jarvis"].handle(cmd.text, platform="iphone")
        except LLMError as e:
            return {"reply": f"Sorry, my brain is offline: {e}", "open_url": "", "urls": [], "errors": [str(e)]}

    @app.get("/health")
    def health():
        return {"ok": True}

    return app


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(create_app(), host="0.0.0.0", port=int(os.environ.get("JARVIS_PORT", "8765")))

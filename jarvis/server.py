"""HTTP server for the iPhone Siri Shortcut. Run on your Mac:  python -m jarvis.server

The Shortcut POSTs {"text": "..."} with header X-Jarvis-Token and gets back
{"reply": "...", "open_url": "..."}: it speaks the reply and opens the URL.

Open http://<your-mac-ip>:8765/ in Safari on the iPhone to test before building the Shortcut.
"""

import os
import secrets
import socket
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from .core import Jarvis
from .llm import LLMError

TEST_PAGE = """<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Jarvis test</title><style>body{font-family:-apple-system,sans-serif;margin:20px;max-width:600px}
input,button{font-size:18px;width:100%;padding:12px;margin:6px 0;box-sizing:border-box}
#out{white-space:pre-wrap;background:#f2f2f7;padding:12px;border-radius:10px;min-height:3em}</style></head>
<body><h2>Jarvis connection test</h2>
<p>If you can see this page on your iPhone, your iPhone can reach Jarvis.</p>
<input id="token" placeholder="Token (shown in the Mac terminal)" autocapitalize="off" autocorrect="off">
<input id="text" placeholder="Try: play lofi music on YouTube">
<button id="send">Send to Jarvis</button>
<div id="out"></div>
<script>
const t=document.getElementById('token');t.value=localStorage.getItem('jt')||'';
document.getElementById('send').onclick=async()=>{
  localStorage.setItem('jt',t.value);const out=document.getElementById('out');out.textContent='Thinking…';
  try{const r=await fetch('/command',{method:'POST',headers:{'Content-Type':'application/json','X-Jarvis-Token':t.value},
    body:JSON.stringify({text:document.getElementById('text').value})});
    if(r.status===401){out.textContent='Wrong token.';return}
    const j=await r.json();out.textContent='Reply: '+j.reply+(j.open_url?'\\nWould open: '+j.open_url:'');
  }catch(e){out.textContent='Error: '+e}};
</script></body></html>"""


class Command(BaseModel):
    text: str


def load_or_create_token() -> str:
    """Use JARVIS_TOKEN if set, otherwise a random token saved in ~/.jarvis/token (kept across restarts)."""
    if os.environ.get("JARVIS_TOKEN"):
        return os.environ["JARVIS_TOKEN"]
    path = Path(os.environ.get("JARVIS_HOME", Path.home() / ".jarvis")) / "token"
    if path.exists():
        return path.read_text().strip()
    path.parent.mkdir(parents=True, exist_ok=True)
    token = secrets.token_urlsafe(18)
    path.write_text(token)
    path.chmod(0o600)
    return token


def lan_ip() -> str:
    """The Mac's address on the Wi-Fi network (connecting a UDP socket sends no packets)."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def create_app(jarvis: Jarvis | None = None, token: str | None = None) -> FastAPI:
    token = token or load_or_create_token()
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

    @app.get("/", response_class=HTMLResponse)
    def test_page():
        return TEST_PAGE

    @app.get("/health")
    def health():
        return {"ok": True}

    return app


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("JARVIS_PORT", "8765"))
    tok = load_or_create_token()
    print("\n" + "=" * 60)
    print("  Jarvis is running. Put these into your iPhone Shortcut:")
    print(f"  URL:    http://{lan_ip()}:{port}/command")
    print(f"  Token:  {tok}")
    print(f"  Test in iPhone Safari first:  http://{lan_ip()}:{port}/")
    print("=" * 60 + "\n")
    uvicorn.run(create_app(token=tok), host="0.0.0.0", port=port)

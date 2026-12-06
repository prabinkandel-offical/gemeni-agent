# Jarvis: personal voice assistant for Mac + iPhone

One "brain" runs on your Mac. You talk to it in two ways:

- **Mac:** say **"Hey Jarvis"** and it listens. No buttons.
- **iPhone:** say **"Hey Siri, Jarvis"**. A Siri Shortcut sends your words to the brain on your Mac,
  speaks the answer, and opens what you asked for (YouTube, a call, an app).

It **remembers** facts about you and **learns from mistakes**: when you correct it ("no, I meant
Nepali songs") or an action fails, it saves a rule and follows it next time. Everything is stored in
`~/.jarvis/memory.db` on your Mac.

## What works today

| You say | Mac | iPhone |
|---|---|---|
| "Play music on YouTube" | Opens a YouTube search | Opens a YouTube search |
| "Call Mom" | Opens the call (FaceTime/iPhone), you confirm | Opens the call, **you tap Call** (iOS rule) |
| "Open Spotify" | Opens the app | Opens the app if it's in `IPHONE_APP_SCHEMES` |
| "Search the news about Nepal" | Opens Google | Opens Google |
| Questions, chat | Spoken answer | Spoken answer |
| "No, I meant …" | Saved as a lesson | Saved as a lesson |

**Not built yet:** MetaTrader 5 trading and Instagram reel posting. See "Next stages" below.

## Why iPhone can't do everything

These are Apple rules. No app can get around them:
1. **Only Siri can listen for a wake word** while the phone is locked or another app is open. That's why
   iPhone uses "Hey Siri, Jarvis" and not "Hey Jarvis".
2. **Apps can't control other apps.** Jarvis can *open* YouTube to a search, but it can't tap the play button.
3. **Calls always need your tap** to confirm when an app starts them.
4. Your Mac has to be **on and awake**, because the brain runs there.

## Setup (on your Mac)

```bash
git clone <this repo> && cd gemeni-agent
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Pick the AI brain:
```bash
# Gemini (default). Get a key at aistudio.google.com
export GEMINI_API_KEY=...
# or Claude
export JARVIS_PROVIDER=claude
ant auth login            # or: export ANTHROPIC_API_KEY=...
```
API usage is billed by Google or Anthropic.

Save phone numbers in `~/.jarvis/contacts.json`:
```json
{"mom": "+9779800000000", "dad": "+9779800000001"}
```

### Mac voice
```bash
python -m jarvis.mac_listener          # say "Hey Jarvis …"
python -m jarvis.mac_listener --text   # type instead (good for a first test)
```
macOS will ask for microphone permission for Terminal. Allow it.
To use **"Hey Ultron"**, train a custom openWakeWord model (see the openWakeWord project's
training notebook) and set `JARVIS_WAKEWORD_MODEL=/path/to/hey_ultron.onnx`. Set
`JARVIS_NAME=Ultron` to change its name.

### iPhone server
```bash
export JARVIS_TOKEN=$(python3 -c "import secrets; print(secrets.token_urlsafe(24))")
echo $JARVIS_TOKEN        # you'll paste this into the Shortcut
python -m jarvis.server   # listens on port 8765
```
Find your Mac's address: System Settings → Wi-Fi → Details → IP address (e.g. `192.168.1.20`).
To use it **away from home**, install Tailscale (free) on the Mac and the iPhone and use the Mac's
Tailscale address. Don't expose the port to the open internet.

### iPhone Siri Shortcut
In the **Shortcuts** app, tap **+** and name the shortcut **Jarvis**. Add these actions in order:
1. **Dictate Text**
2. **Get Contents of URL**: URL `http://<MAC-IP>:8765/command`, Method **POST**,
   Headers: `X-Jarvis-Token` = your token, Request Body **JSON**: key `text` = *Dictated Text*
3. **Get Dictionary Value**: key `reply` from *Contents of URL*, then **Speak Text** with it
4. **Get Dictionary Value**: key `open_url` from *Contents of URL*
5. **If** *Dictionary Value* **has any value**, then **Open URLs** with *Dictionary Value*

Now say **"Hey Siri, Jarvis"**, then your command.

## Next stages (need your input first)
- **Trading (MetaTrader 5):** the official MT5 Python library runs on Windows only. The plan is news +
  market analysis, a **demo account first**, and **your confirmation before any real-money order**.
  No system can guarantee correct or profitable trades.
- **Instagram reels:** auto-posting through Instagram's official API needs a Business or Creator account
  linked to a Facebook Page. Generated reels will be simple: clips, captions, and music you have rights to.

## Tests
```bash
pip install pytest httpx && python -m pytest tests
```

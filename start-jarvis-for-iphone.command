#!/bin/bash
# Double-click this file on your Mac to start Jarvis for your iPhone.
# First run: installs what it needs and asks for your Gemini API key (saved in ~/.jarvis/gemini_key).
set -e
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
  echo "First run: setting up (takes a minute)…"
  python3 -m venv .venv
fi
source .venv/bin/activate
pip install -q --disable-pip-version-check fastapi uvicorn google-genai anthropic

mkdir -p ~/.jarvis
if [ -z "$GEMINI_API_KEY" ] && [ "${JARVIS_PROVIDER:-gemini}" = "gemini" ]; then
  if [ ! -s ~/.jarvis/gemini_key ]; then
    echo "Paste your Gemini API key (from aistudio.google.com), then press Enter:"
    read -rs key
    printf '%s' "$key" > ~/.jarvis/gemini_key
    chmod 600 ~/.jarvis/gemini_key
  fi
  export GEMINI_API_KEY="$(cat ~/.jarvis/gemini_key)"
fi

# caffeinate keeps the Mac awake while Jarvis runs, so your iPhone can always reach it.
caffeinate -i python -m jarvis.server

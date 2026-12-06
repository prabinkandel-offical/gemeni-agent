"""Hands-free Jarvis for your Mac. Run:  python -m jarvis.mac_listener

Listens for "Hey Jarvis", records what you say until you pause, transcribes it locally with
Whisper, asks the brain, speaks the answer with macOS `say`, and runs any actions on the Mac.

Test without a microphone:  python -m jarvis.mac_listener --text
"""

import argparse
import os
import subprocess
import sys

from .core import Jarvis
from .llm import LLMError

SAMPLE_RATE = 16000
FRAME = 1280  # 80 ms, the frame size openWakeWord expects


def speak(text: str) -> None:
    print(f"🤖 {text}")
    if sys.platform == "darwin" and text:
        subprocess.run(["say", text], check=False)


def ask(jarvis: Jarvis, text: str) -> None:
    print(f"🗣  {text}")
    try:
        speak(jarvis.handle(text, platform="mac")["reply"])
    except LLMError as e:
        speak(f"Sorry, my brain is offline. {e}")


def text_loop(jarvis: Jarvis) -> None:
    while True:
        try:
            line = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            return
        if line:
            ask(jarvis, line)


def voice_loop(jarvis: Jarvis) -> None:
    import numpy as np
    import openwakeword
    import sounddevice as sd
    from faster_whisper import WhisperModel
    from openwakeword.model import Model

    # "hey_jarvis" ships with openWakeWord. For "Hey Ultron" you must train a custom model
    # (see README) and point JARVIS_WAKEWORD_MODEL at the .onnx/.tflite file.
    wake_model = os.environ.get("JARVIS_WAKEWORD_MODEL", "hey_jarvis")
    openwakeword.utils.download_models()
    detector = Model(wakeword_models=[wake_model], inference_framework="onnx")
    whisper = WhisperModel(os.environ.get("JARVIS_WHISPER_MODEL", "base.en"), device="cpu", compute_type="int8")
    threshold = float(os.environ.get("JARVIS_WAKE_THRESHOLD", "0.5"))
    silence_rms = float(os.environ.get("JARVIS_SILENCE_RMS", "500"))

    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="int16", blocksize=FRAME) as mic:
        print(f"Listening for the wake word ({wake_model})… Ctrl+C to quit.")
        while True:
            frame = mic.read(FRAME)[0][:, 0]
            if max(detector.predict(frame).values()) < threshold:
                continue
            detector.reset()
            subprocess.run(["afplay", "/System/Library/Sounds/Tink.aiff"], check=False)

            # Record until ~1.2 s of silence (max 12 s).
            chunks, quiet = [], 0
            for _ in range(int(12 * SAMPLE_RATE / FRAME)):
                chunk = mic.read(FRAME)[0][:, 0]
                chunks.append(chunk)
                rms = float(np.sqrt(np.mean(chunk.astype(np.float32) ** 2)))
                quiet = quiet + 1 if rms < silence_rms else 0
                if quiet > 15 and len(chunks) > 10:
                    break
            audio = np.concatenate(chunks).astype(np.float32) / 32768.0
            segments, _ = whisper.transcribe(audio, language="en")
            text = " ".join(s.text for s in segments).strip()
            if text:
                ask(jarvis, text)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--text", action="store_true", help="type commands instead of speaking")
    args = parser.parse_args()
    jarvis = Jarvis()
    try:
        text_loop(jarvis) if args.text else voice_loop(jarvis)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

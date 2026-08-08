"""
VNTT AI - Voice Layer
======================
Part of VNTT AI. Gives the Evo assistant a voice: speech-to-text via
faster-whisper (runs locally, no internet needed), and text-to-speech via pyttsx3 (offline, works instantly - no setup needed).

We start with PUSH-TO-TALK (press Enter, speak, press Enter again) instead
of a wake word. Wake-word detection is failure-prone to get right first try;
push-to-talk is 100% reliable and lets you confirm everything else works
before adding that complexity.
"""

import pyttsx3

try:
    import sounddevice as sd
    import numpy as np
    from faster_whisper import WhisperModel
    AUDIO_AVAILABLE = True
except Exception as e:
    AUDIO_AVAILABLE = False
    _IMPORT_ERROR = e


# ---------------------------------------------------------------------------
# Text to speech
# ---------------------------------------------------------------------------

_tts_engine = None


def _get_tts_engine():
    global _tts_engine
    if _tts_engine is None:
        _tts_engine = pyttsx3.init()
        _tts_engine.setProperty("rate", 175)
    return _tts_engine


def speak(text: str):
    """Speak text out loud. Falls back to printing if TTS fails."""
    print(f"Evo: {text}")
    try:
        engine = _get_tts_engine()
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        print(f"(voice output failed, text only: {e})")


# ---------------------------------------------------------------------------
# Speech to text
# ---------------------------------------------------------------------------

_whisper_model = None


def _get_whisper_model():
    global _whisper_model
    if _whisper_model is None:
        # "base" is a good speed/accuracy balance for a first version.
        # Use "small" or "medium" later if you want better accuracy and
        # your laptop can handle it.
        _whisper_model = WhisperModel("small", device="cpu", compute_type="int8")
    return _whisper_model


def listen(duration_seconds: int = 5, sample_rate: int = 16000) -> str:
    """
    Records audio from the microphone for a fixed duration, then
    transcribes it. Returns the transcribed text, or an empty string
    if anything fails or nothing was understood.
    """
    if not AUDIO_AVAILABLE:
        print(f"(audio libraries not available: {_IMPORT_ERROR})")
        return ""

    try:
        import time
        time.sleep(0.3)  # tiny buffer so the mic is fully ready before we record
        print(f"Listening for {duration_seconds} seconds...")
        audio = sd.rec(
            int(duration_seconds * sample_rate),
            samplerate=sample_rate,
            channels=1,
            dtype="float32",
        )
        sd.wait()
        audio = audio.flatten()

        model = _get_whisper_model()
        # VAD filter strips out silence/noise-only segments instead of
        # feeding them to the model, which is what causes hallucinated
        # text like "I'm sorry" or "Oh" on noisy laptop mics.
        # min_silence_duration_ms lowered + speech_pad_ms added so brief
        # pauses or a slightly late start don't get treated as no-speech.
        segments, _ = model.transcribe(
            audio,
            language="en",
            vad_filter=True,
            vad_parameters=dict(
                min_silence_duration_ms=300,
                speech_pad_ms=300,
            ),
        )
        # segments can be empty if VAD detects no speech at all - join()
        # on an empty generator safely returns "", never None.
        text = " ".join(segment.text for segment in segments).strip()
        return text or ""

    except Exception as e:
        print(f"(listening failed: {e})")
        return ""


def listen_push_to_talk(duration_seconds: int = 6) -> str:
    """Console-friendly version: press Enter to start recording."""
    input("Press Enter, then speak (you have a few seconds)...")
    print("Go ahead, I'm listening now...")
    return listen(duration_seconds=duration_seconds)


if __name__ == "__main__":
    # Manual test - run this on your laptop with a microphone connected.
    speak("Hello Vedant. Evo voice systems are online.")
    text = listen_push_to_talk(duration_seconds=5)
    print(f"You said: {text!r}")
    speak(f"I heard: {text}" if text else "I didn't catch that.")

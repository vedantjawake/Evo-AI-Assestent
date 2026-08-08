"""
VNTT AI - Main Entry Point
===========================
Product: VNTT AI
Assistant: Evo (the name Evo refers to when speaking to you)

This is the file you actually run: python main.py

Loop:
  1. Wait for you to press Enter, then listen
  2. Convert speech -> text  (voice/speech.py)
  3. Convert text -> structured action  (brain/llm.py)
  4. Execute that action safely  (automation/actions.py)
  5. Speak the result back to you

Type 'text' mode is also supported if your mic isn't set up yet -
this lets you test the brain + automation layers independently of voice.
"""

import sys
from voice import speech
from brain import llm
from automation import actions


def handle_command(user_text):
    """Takes raw text (from voice OR typing) and runs it through the
    full pipeline. Used by both voice mode and text mode so behavior
    stays identical."""

    if not user_text or not user_text.strip():
        speech.speak("I didn't catch that. Could you say it again?")
        return

    print(f"You: {user_text}")

    parsed = llm.parse_command(user_text)
    action_name = parsed.get("action", "unknown")
    params = parsed.get("params", {})

    if action_name == "unknown":
        reason = parsed.get("error", "I'm not sure how to do that yet.")
        speech.speak(reason)
        return

    result = actions.run_action(action_name, params)
    speech.speak(result.get("message", "Done."))


def run_voice_mode():
    speech.speak("Evo is online. Press Enter any time you want to talk to me.")
    while True:
        try:
            user_text = speech.listen_push_to_talk(duration_seconds=5)
            handle_command(user_text)
        except KeyboardInterrupt:
            speech.speak("Goodbye, Vedant.")
            break


def run_text_mode():
    print("Evo (text mode) is online. Type 'exit' to quit.")
    while True:
        try:
            user_text = input("You: ").strip()
            if user_text.lower() in ("exit", "quit"):
                print("Evo: Goodbye, Vedant.")
                break
            handle_command(user_text)
        except KeyboardInterrupt:
            print("\nEvo: Goodbye, Vedant.")
            break


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "text"

    if mode == "voice":
        run_voice_mode()
    else:
        run_text_mode()

"""
VNTT AI - AI Brain
===================
Part of VNTT AI. This is Evo's "brain" - it converts natural language
("open chrome and search python tutorials") into a structured action the automation layer can safely execute:

    {"action": "open_app", "params": {"app_name": "chrome"}}

Uses a LOCAL Ollama model so it works offline and free.
Install Ollama from https://ollama.com, then run:

    ollama pull llama3.1

before using this file.
"""

import json
import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "llama3.2:1b"  # change to "qwen2.5" or another pulled model if you prefer

# This list MUST match the keys in automation/actions.py -> ACTIONS
KNOWN_ACTIONS = """
- open_app        params: {"app_name": "<chrome|vscode|notepad|explorer|calculator|spotify|word|excel>"}
- open_website     params: {"url": "<a website OR a search phrase>"}
- open_folder      params: {"path": "<a Windows folder path>"}
- get_battery      params: {}
- get_ram_usage    params: {}
- get_cpu_usage    params: {}
- get_time         params: {}
- take_screenshot  params: {}
- shutdown         params: {"delay_minutes": <number>}
- cancel_shutdown  params: {}
- unknown          params: {}   (use this if the request doesn't match anything above)
"""

SYSTEM_PROMPT = f"""You are Evo's command parser. Convert the user's request into
ONE JSON object only, with this exact shape and nothing else:

{{"action": "<action_name>", "params": {{...}}}}

Available actions:
{KNOWN_ACTIONS}

Rules:
- Respond with ONLY the JSON object. No explanation, no markdown, no backticks.
- If the request doesn't clearly match an action, use "unknown".
- Never invent an action name that isn't in the list above.
"""


def _call_ollama(prompt: str) -> str:
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL_NAME,
            "prompt": f"{SYSTEM_PROMPT}\n\nUser request: \"{prompt}\"\n\nJSON:",
            "stream": False,
            "options": {"temperature": 0},  # deterministic = fewer random errors
        },
        timeout=30,
    )
    response.raise_for_status()
    return response.json()["response"]


def _extract_json(raw_text: str) -> dict:
    """
    Models sometimes wrap JSON in markdown fences or add stray text.
    This pulls out just the {...} block and parses it safely.
    """
    text = raw_text.strip()

    # Strip markdown code fences if present
    if "```" in text:
        text = text.split("```")[1] if text.count("```") >= 2 else text
        text = text.replace("json", "", 1).strip()

    # Find the first { and the matching last }
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ValueError(f"No JSON object found in model output: {raw_text!r}")

    json_str = text[start:end + 1]
    return json.loads(json_str)


def parse_command(user_text: str) -> dict:
    """
    Main entry point. Returns a dict like:
        {"action": "open_app", "params": {"app_name": "chrome"}}

    On ANY failure (Ollama not running, bad JSON, etc.) returns a safe
    "unknown" action instead of crashing the whole assistant.
    """
    try:
        raw = _call_ollama(user_text)
        parsed = _extract_json(raw)

        if "action" not in parsed:
            raise ValueError("Model response missing 'action' key.")
        parsed.setdefault("params", {})
        return parsed

    except requests.exceptions.ConnectionError:
        return {
            "action": "unknown",
            "params": {},
            "error": "Could not reach Ollama. Is it running? Try: ollama serve",
        }
    except Exception as e:
        return {
            "action": "unknown",
            "params": {},
            "error": f"Could not understand that command: {e}",
        }


if __name__ == "__main__":
    # Manual test - run this on your laptop once Ollama is running.
    test_commands = [
        "open chrome",
        "what's my battery level",
        "shut down in 10 minutes",
        "tell me a joke",  # should map to "unknown"
    ]
    for cmd in test_commands:
        print(f"\n> {cmd}")
        print(parse_command(cmd))

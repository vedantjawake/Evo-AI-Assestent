"""
VNTT AI - Automation Actions
=============================
Part of VNTT AI. This file contains every action the Evo assistant
can actually perform on your laptop.
Each function does ONE thing and returns a result dict so errors never
crash the whole assistant - they just get reported back.

Add new actions here as plain Python functions, then register them
in the ACTIONS dictionary at the bottom.
"""

import os
import subprocess
import webbrowser
import psutil
import datetime

try:
    import pyautogui
    PYAUTOGUI_AVAILABLE = True
except Exception:
    # pyautogui needs a display; this lets the rest of the app still run
    # in headless/testing environments without crashing on import.
    PYAUTOGUI_AVAILABLE = False


def _ok(message, **extra):
    return {"success": True, "message": message, **extra}


def _fail(message, **extra):
    return {"success": False, "message": message, **extra}


# ---------------------------------------------------------------------------
# App control
# ---------------------------------------------------------------------------

# Map friendly names -> actual Windows executable / command.
# Add more apps here as you discover their exact command.
APP_MAP = {
    "chrome": "chrome",
    "vscode": "code",
    "vs code": "code",
    "code": "code",
    "notepad": "notepad",
    "explorer": "explorer",
    "file explorer": "explorer",
    "calculator": "calc",
    "spotify": "spotify",
    "word": "winword",
    "excel": "excel",
}


def open_app(app_name: str):
    """Open a desktop application by friendly name."""
    key = app_name.strip().lower()
    command = APP_MAP.get(key)

    if not command:
        return _fail(
            f"I don't know how to open '{app_name}' yet. "
            f"Add it to APP_MAP in actions.py with its exact command."
        )

    try:
        # Use "start" so Windows resolves apps registered with the OS
        # (like Chrome) even when they aren't literal PATH commands.
        # The empty "" is a required placeholder title argument for start.
        subprocess.Popen(f'start "" {command}', shell=True)
        return _ok(f"Opening {app_name}.")
    except FileNotFoundError:
        return _fail(f"'{command}' was not found. Is it installed and on your PATH?")
    except Exception as e:
        return _fail(f"Could not open {app_name}: {e}")


def open_website(url: str):
    """Open a URL or search query in the default browser."""
    try:
        # Guard against the AI brain echoing back the placeholder text from
        # the prompt instead of a real value - this happens when it doesn't
        # actually understand the request.
        bad_markers = ["<", ">", "a website", "search phrase", "url here"]
        if not url or any(marker in url.lower() for marker in bad_markers):
            return _fail("I didn't catch a clear website or search term to open.")

        if not url.startswith("http"):
            # Treat it as a search query instead of a raw URL
            url = f"https://www.google.com/search?q={url}"
        webbrowser.open(url)
        return _ok(f"Opening {url} in your browser.")
    except Exception as e:
        return _fail(f"Could not open the browser: {e}")


def open_folder(path: str):
    """Open a folder in File Explorer."""
    try:
        if not os.path.exists(path):
            return _fail(f"That folder does not exist: {path}")
        os.startfile(path)  # Windows-only
        return _ok(f"Opening folder: {path}")
    except AttributeError:
        return _fail("os.startfile is Windows-only. Run this on your Windows laptop.")
    except Exception as e:
        return _fail(f"Could not open folder: {e}")


# ---------------------------------------------------------------------------
# System info
# ---------------------------------------------------------------------------

def get_battery():
    try:
        battery = psutil.sensors_battery()
        if battery is None:
            return _fail("No battery detected (desktop PC?).")
        plugged = "charging" if battery.power_plugged else "not charging"
        return _ok(f"Battery is at {battery.percent}% and {plugged}.", percent=battery.percent)
    except Exception as e:
        return _fail(f"Could not read battery: {e}")


def get_ram_usage():
    try:
        mem = psutil.virtual_memory()
        return _ok(f"RAM usage is at {mem.percent}%.", percent=mem.percent)
    except Exception as e:
        return _fail(f"Could not read RAM usage: {e}")


def get_cpu_usage():
    try:
        cpu = psutil.cpu_percent(interval=1)
        return _ok(f"CPU usage is at {cpu}%.", percent=cpu)
    except Exception as e:
        return _fail(f"Could not read CPU usage: {e}")


def get_time():
    now = datetime.datetime.now().strftime("%I:%M %p")
    return _ok(f"It's currently {now}.")


# ---------------------------------------------------------------------------
# Screen / input control (requires a real display - skipped if unavailable)
# ---------------------------------------------------------------------------

def take_screenshot(save_path: str = "screenshot.png"):
    if not PYAUTOGUI_AVAILABLE:
        return _fail("Screen control isn't available in this environment.")
    try:
        img = pyautogui.screenshot()
        img.save(save_path)
        return _ok(f"Screenshot saved to {save_path}.", path=save_path)
    except Exception as e:
        return _fail(f"Could not take screenshot: {e}")


def set_volume_note():
    # Windows volume control needs an extra library (pycaw). Left as a
    # clearly-labeled stub so it fails loudly instead of pretending to work.
    return _fail("Volume control isn't wired up yet - needs the 'pycaw' library on Windows.")


# ---------------------------------------------------------------------------
# Power control
# ---------------------------------------------------------------------------

def shutdown(delay_minutes: int = 0):
    try:
        seconds = max(0, int(delay_minutes) * 60)
        os.system(f"shutdown /s /t {seconds}")
        return _ok(f"Shutting down in {delay_minutes} minute(s). Run 'shutdown /a' to cancel.")
    except Exception as e:
        return _fail(f"Could not schedule shutdown: {e}")


def cancel_shutdown():
    try:
        os.system("shutdown /a")
        return _ok("Scheduled shutdown cancelled.")
    except Exception as e:
        return _fail(f"Could not cancel shutdown: {e}")


# ---------------------------------------------------------------------------
# Action registry - the brain (brain/llm.py) maps AI output to these keys
# ---------------------------------------------------------------------------

ACTIONS = {
    "open_app": open_app,
    "open_website": open_website,
    "open_folder": open_folder,
    "get_battery": get_battery,
    "get_ram_usage": get_ram_usage,
    "get_cpu_usage": get_cpu_usage,
    "get_time": get_time,
    "take_screenshot": take_screenshot,
    "shutdown": shutdown,
    "cancel_shutdown": cancel_shutdown,
}


def run_action(action_name: str, params=None):
    """
    Central dispatcher. The brain decides WHAT to do (action_name + params),
    this function decides HOW to do it safely.
    """
    params = params or {}
    func = ACTIONS.get(action_name)

    if not func:
        return _fail(f"Unknown action: '{action_name}'.")

    try:
        return func(**params)
    except TypeError as e:
        return _fail(f"Wrong parameters for '{action_name}': {e}")
    except Exception as e:
        return _fail(f"Unexpected error running '{action_name}': {e}")


if __name__ == "__main__":
    # Quick manual test - run this file directly to sanity-check actions
    # that don't need a real display (safe to run anywhere).
    print(run_action("get_time"))
    print(run_action("get_battery"))
    print(run_action("unknown_action"))
    print(run_action("open_app", {"app_name": "chrome"}))

# VNTT AI - Setup Guide (Windows)

**Product:** VNTT AI
**Assistant:** Zizu (this is who you actually talk to)

This is v1. It can: understand typed/spoken commands, open apps, check
battery/RAM/CPU, open websites, take screenshots, and shut down your PC
on a timer. Everything else gets added on top of this once it's working.

## Step 1 - Install Python

Skip if you already have it.

1. Download Python 3.11+ from https://python.org/downloads
2. **During install, check the box "Add Python to PATH"** — this is the
   #1 thing people forget and it causes every command below to fail.
3. Verify it worked: open Command Prompt and run:
   ```
   python --version
   ```

## Step 2 - Get the project folder onto your laptop

Download the VNTT-AI folder (shared with this message) and unzip it
somewhere easy to find, e.g. `C:\VNTT-AI`.

## Step 3 - Install the Python packages

Open Command Prompt **inside the VNTT-AI folder** (type `cmd` in the
folder's address bar in File Explorer and hit Enter), then run:

```
pip install -r requirements.txt
```

If you get a "pip not recognized" error, Python wasn't added to PATH in
Step 1 — reinstall Python and check that box.

## Step 4 - Test the brain without voice first (text mode)

This skips voice entirely so you can confirm the AI + automation logic
works before adding microphone complexity:

```
python main.py
```

You'll see `Zizu (text mode) is online.` Try typing:
```
You: what time is it
You: check my battery
You: open chrome
```

**This will say "Could not reach Ollama" until you do Step 5 — that's expected, not a bug.**

## Step 5 - Install Ollama (the local AI brain)

1. Download from https://ollama.com and install it (Windows installer,
   click through normally).
2. Open a NEW Command Prompt window and pull a model:
   ```
   ollama pull llama3.1
   ```
   This downloads ~4.7GB — needs a decent internet connection, one time only.
3. Leave Ollama running in the background (it usually auto-starts after
   install; if not, run `ollama serve` in its own Command Prompt window).

## Step 6 - Re-run Zizu in text mode

```
python main.py
```

Now try the same commands again — they should actually work this time:
```
You: open chrome
You: check my battery
You: shut down in 30 minutes
```

## Step 7 - Turn on voice mode

Once text mode works reliably:

```
python main.py voice
```

Press Enter, speak your command within 5 seconds, and Zizu will respond
out loud.

## Troubleshooting

| Problem | Fix |
|---|---|
| `pip not recognized` | Python not on PATH — reinstall Python, check the PATH box |
| `Could not reach Ollama` | Run `ollama serve` in a separate Command Prompt and leave it open |
| Mic not picking up anything | Check Windows Settings > Privacy > Microphone, make sure Command Prompt/Python has permission |
| `'chrome' is not recognized` when opening apps | Open `automation/actions.py`, find `APP_MAP`, and fix the command for your system (e.g. full path to chrome.exe) |
| Whisper/sounddevice install fails | Run `pip install faster-whisper sounddevice numpy` separately, one at a time, to see which one fails and why |

## What to do next

Once this base works reliably for a few days, the next additions (in order
of how easy they are to add safely):

1. More apps in `APP_MAP`
2. Volume control (`pip install pycaw`)
3. Memory — remembering things between sessions (SQLite)
4. Wake-word detection instead of push-to-talk
5. Mobile control via ADB

Add ONE thing at a time and test it before adding the next. That's the
difference between this working long-term and it turning into an
unmaintainable pile of bugs.

"""
VNTT AI - Floating Widget UI (glowing crystal sphere)
========================================================
A small, frameless, always-on-top widget that floats over the desktop,
showing a glowing glass/crystal sphere with a liquid blue-to-magenta
color surface and a soft morphing aura behind it (matches the reference
video the user provided). The actual visual is HTML/CSS/JS (widget.html,
same folder) rendered inside a transparent QWebEngineView - CSS handles
the smooth color blending and animation far better than manual Qt
painting can, and the background stays fully transparent so only the
sphere is visible on the desktop (no square window edges).

States:
    "idle"      -> widget hidden
    "listening" -> blue/purple glow, normal speed
    "thinking"  -> amber-tinted glow, slower/dimmer
    "speaking"  -> pink/purple glow, faster + brighter

Usage from your main app:

    from ui.widget import run_app, get_widget

    def my_assistant_loop():
        # your existing console assistant code (speech.py / main.py body)
        get_widget().set_state("listening")
        ...
        get_widget().set_state("idle")

    run_app(my_assistant_loop)

Because Qt needs its own event loop, your existing console assistant
logic should run on a background thread while Qt's QApplication owns
the main thread - run_app() below sets that up for you.
"""

import os
import sys
import threading

from PyQt5.QtCore import Qt, QUrl, pyqtSignal, QObject
from PyQt5.QtWidgets import QWidget, QApplication, QVBoxLayout
from PyQt5.QtWebEngineWidgets import QWebEngineView

WIDGET_SIZE = 220
HTML_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "widget.html")


class _Bridge(QObject):
    """Lets non-GUI threads safely request state changes on the GUI thread."""
    state_changed = pyqtSignal(str)


class AssistantWidget(QWidget):
    def __init__(self):
        super().__init__()
        self._state = "idle"

        self.bridge = _Bridge()
        self.bridge.state_changed.connect(self._apply_state)

        self._setup_window()
        self._setup_webview()

        self.hide()

    # -- window setup --------------------------------------------------

    def _setup_window(self):
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool  # keeps it off the taskbar
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.resize(WIDGET_SIZE, WIDGET_SIZE)
        self._move_to_bottom_right()

    def _move_to_bottom_right(self, margin: int = 40):
        screen = QApplication.primaryScreen().availableGeometry()
        x = screen.right() - WIDGET_SIZE - margin
        y = screen.bottom() - WIDGET_SIZE - margin
        self.move(x, y)

    def _setup_webview(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.view = QWebEngineView(self)
        self.view.setAttribute(Qt.WA_TranslucentBackground)
        self.view.setAttribute(Qt.WA_NoSystemBackground)
        self.view.page().setBackgroundColor(Qt.transparent)
        self.view.setStyleSheet("background: transparent;")
        self.view.load(QUrl.fromLocalFile(HTML_PATH))

        layout.addWidget(self.view)
        self.setLayout(layout)

    # -- public API (thread-safe) ---------------------------------------

    def set_state(self, state: str):
        """
        Call this from ANY thread. Pass "listening" / "speaking" / "idle"
        to show + animate the widget in that phase. Pass "hidden" to
        actually hide the widget from the screen (idle is now a visible
        calm-breathing phase, not a hidden one).
        """
        self.bridge.state_changed.emit(state)

    # -- internal: actually applies the state (runs on GUI thread) ------

    def _apply_state(self, state: str):
        self._state = state

        if state == "hidden":
            self.hide()
            return

        # Update the JS-side animation state regardless, so it's ready
        # the instant the widget becomes visible.
        self.view.page().runJavaScript(f"setState('{state}')")
        self._move_to_bottom_right()  # in case screen/taskbar changed
        self.show()
        self.raise_()


# -------------------------------------------------------------------------
# Helper: run the widget's Qt event loop on the MAIN thread, while your
# existing console assistant logic (speech.py / main.py) runs on a
# background thread. This avoids having to rewrite your whole app.
# -------------------------------------------------------------------------

_widget_instance = None


def run_app(assistant_main):
    """
    assistant_main: a zero-argument function containing your existing
    console assistant loop (e.g. the body of your current main.py).
    It will run on a background thread. Call get_widget().set_state(...)
    from inside it to control the floating widget.
    """
    global _widget_instance
    app = QApplication(sys.argv)
    _widget_instance = AssistantWidget()

    t = threading.Thread(target=assistant_main, daemon=True)
    t.start()

    sys.exit(app.exec_())


def get_widget() -> "AssistantWidget":
    """Returns the running widget instance so other modules (e.g. main.py)
    can call get_widget().set_state("listening") etc."""
    if _widget_instance is None:
        raise RuntimeError(
            "Widget not started yet. Call run_app() first from main.py."
        )
    return _widget_instance


if __name__ == "__main__":
    # Quick manual test: cycles through the 3 phases every 3 seconds so
    # you can see the ring's color/speed transitions without wiring up
    # the rest of the assistant yet. Idle is now a visible calm phase,
    # not hidden - call set_state("hidden") separately to hide the ring.
    import time

    def _demo():
        states = ["idle", "listening", "speaking"]
        while True:
            for s in states:
                print(f"Demo state -> {s}")
                get_widget().set_state(s)
                time.sleep(3)

    run_app(_demo)
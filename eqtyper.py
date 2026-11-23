"""Optional: type text into the EverQuest window (same technique as the old RaidBot).

Sends '/', pastes the text from the clipboard (Ctrl+V), then Enter, using scan-code
SendInput. Before typing it brings the window titled exactly `window_title` to the front and
checks it really is in front, so keystrokes never land in Discord or another app.
Windows only; needs `pip install pyperclip`.
"""
from __future__ import annotations

import ctypes
import queue
import sys
import threading
import time
from typing import Callable

try:
    import pyperclip
except ImportError:      # optional dependency
    pyperclip = None

WIN = sys.platform == "win32"
SLASH, CTRL, V, ENTER = 0x35, 0x1D, 0x2F, 0x1C      # scan codes (US layout)
_SCAN, _UP = 0x0008, 0x0002

if WIN:
    PUL = ctypes.POINTER(ctypes.c_ulong)

    class KeyBdInput(ctypes.Structure):
        _fields_ = [("wVk", ctypes.c_ushort), ("wScan", ctypes.c_ushort), ("dwFlags", ctypes.c_ulong),
                    ("time", ctypes.c_ulong), ("dwExtraInfo", PUL)]

    class HardwareInput(ctypes.Structure):
        _fields_ = [("uMsg", ctypes.c_ulong), ("wParamL", ctypes.c_short), ("wParamH", ctypes.c_short)]

    class MouseInput(ctypes.Structure):
        _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", ctypes.c_ulong),
                    ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong), ("dwExtraInfo", PUL)]

    class Input_I(ctypes.Union):
        _fields_ = [("ki", KeyBdInput), ("mi", MouseInput), ("hi", HardwareInput)]

    class Input(ctypes.Structure):
        _fields_ = [("type", ctypes.c_ulong), ("ii", Input_I)]


def _key(code: int, up: bool):
    extra = ctypes.c_ulong(0)
    ii = Input_I()
    ii.ki = KeyBdInput(0, code, _SCAN | (_UP if up else 0), 0, ctypes.pointer(extra))
    packet = Input(ctypes.c_ulong(1), ii)
    ctypes.windll.user32.SendInput(1, ctypes.pointer(packet), ctypes.sizeof(packet))


def _tap(code: int):
    _key(code, False)
    time.sleep(0.05)
    _key(code, True)
    time.sleep(0.05)


def foreground_title() -> str:
    user32 = ctypes.windll.user32
    buf = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(user32.GetForegroundWindow(), buf, 256)
    return buf.value


class EqTyper:
    def __init__(self, window_title: str, report: Callable[[str], None]):
        self.window_title, self.report = window_title, report
        self._q: "queue.Queue[str]" = queue.Queue()
        if self.available:
            threading.Thread(target=self._run, daemon=True).start()

    @property
    def available(self) -> bool:
        return WIN and pyperclip is not None

    def why_unavailable(self) -> str:
        if not WIN:
            return "EQ typing needs Windows."
        return "EQ typing needs pyperclip: pip install pyperclip"

    def say(self, message: str):
        """Raid-say with the '**' marker the old bot used."""
        self.command(f"rs ** {message}")

    def command(self, text: str):
        """`text` is what follows the slash, e.g. 'outputfile raid'."""
        if self.available:
            self._q.put(text)

    def find_eq(self):
        """Handle of the visible window whose title is exactly `window_title` (case-insensitive), else None."""
        user32 = ctypes.windll.user32
        found = []

        @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        def visit(hwnd, _lparam):
            if user32.IsWindowVisible(hwnd):
                length = user32.GetWindowTextLengthW(hwnd)
                if length:
                    buf = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buf, length + 1)
                    if buf.value.strip().lower() == self.window_title.strip().lower():
                        found.append(hwnd)
            return True

        user32.EnumWindows(visit, 0)
        return found[0] if found else None

    def focus_eq(self) -> bool:
        """Bring EverQuest to the front (the button click leaves Raid Leader in front). True if it is now focused."""
        user32 = ctypes.windll.user32
        hwnd = self.find_eq()
        if not hwnd:
            self.report(f"No window titled '{self.window_title}' found; is EverQuest running? "
                        "(Set eq_window_title in config.json if your window title differs.)")
            return False
        if user32.GetForegroundWindow() != hwnd:
            if user32.IsIconic(hwnd):
                user32.ShowWindow(hwnd, 9)      # SW_RESTORE
            user32.SetForegroundWindow(hwnd)
            time.sleep(0.4)
        if user32.GetForegroundWindow() != hwnd:
            self.report("Could not bring EverQuest to the front; click the EverQuest window and try again.")
            return False
        return True

    def _run(self):
        while True:
            text = self._q.get()
            try:
                if not self.focus_eq():
                    self.report(f"Not typed: /{text}")
                    continue
                previous = pyperclip.paste()
                pyperclip.copy(text)
                _tap(SLASH)
                _key(CTRL, False)
                time.sleep(0.05)
                _tap(V)
                _key(CTRL, True)
                time.sleep(0.05)
                _tap(ENTER)
                time.sleep(0.15)
                pyperclip.copy(previous)
            except Exception as exc:
                self.report(f"EQ typing failed: {exc}")
            time.sleep(0.3)

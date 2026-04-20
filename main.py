"""
Chiming Clock – Main entry point.

Runs as a Windows system-tray application that plays two-tone chimes
at quarter-hour intervals within a user-configured time range.
"""

import os
import sys
import threading
import time
from datetime import datetime

import pystray
from PIL import Image, ImageDraw, ImageFont

import chime
import config

# ──────────────────────────────────────────────────────────────────────
#  Globals
# ──────────────────────────────────────────────────────────────────────
_settings: dict = {}
_icon: pystray.Icon | None = None
_icon_normal: Image.Image | None = None
_icon_muted: Image.Image | None = None
_tk_root = None  # hidden Tk root kept alive for CTkToplevel windows
_settings_win = None
_stop_event = threading.Event()


# ──────────────────────────────────────────────────────────────────────
#  Icon generation (Pillow)
# ──────────────────────────────────────────────────────────────────────
def _make_icon_image(size: int = 64) -> Image.Image:
    """Draw a simple clock icon programmatically."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Outer circle – gradient-ish ring
    pad = 2
    draw.ellipse([pad, pad, size - pad, size - pad], fill="#1e293b", outline="#38bdf8", width=3)

    # Inner circle
    inner = 8
    draw.ellipse([inner, inner, size - inner, size - inner], fill="#0f172a")

    # Clock hands
    cx, cy = size // 2, size // 2
    # Hour hand
    draw.line([(cx, cy), (cx, cy - 14)], fill="#38bdf8", width=3)
    # Minute hand
    draw.line([(cx, cy), (cx + 10, cy - 8)], fill="#7dd3fc", width=2)

    # Center dot
    r = 3
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#38bdf8")

    # Hour ticks
    import math
    for h in range(12):
        angle = math.radians(h * 30 - 90)
        x1 = cx + int((size // 2 - inner - 1) * math.cos(angle))
        y1 = cy + int((size // 2 - inner - 1) * math.sin(angle))
        x2 = cx + int((size // 2 - inner - 5) * math.cos(angle))
        y2 = cy + int((size // 2 - inner - 5) * math.sin(angle))
        draw.line([(x1, y1), (x2, y2)], fill="#94a3b8", width=1)

    return img


def _get_icon_image() -> Image.Image:
    """Load icon from assets or generate one on the fly."""
    ico_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "icon.ico")
    if os.path.isfile(ico_path):
        try:
            return Image.open(ico_path)
        except Exception:
            pass
    return _make_icon_image(64)


def _get_muted_icon_image() -> Image.Image:
    """Load muted icon from assets or generate one with strikethrough."""
    ico_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "icon_muted.ico")
    if os.path.isfile(ico_path):
        try:
            return Image.open(ico_path)
        except Exception:
            pass
    # Fallback: draw a strikethrough on the normal icon
    img = _make_icon_image(64).copy()
    draw = ImageDraw.Draw(img)
    draw.line([(8, 8), (56, 56)], fill="#ef4444", width=4)
    return img


def _update_icon():
    """Set tray icon to normal or muted variant."""
    if _icon is None:
        return
    if _settings.get("muted", False):
        _icon.icon = _icon_muted
    else:
        _icon.icon = _icon_normal


# ──────────────────────────────────────────────────────────────────────
#  Scheduler
# ──────────────────────────────────────────────────────────────────────
def _hour_in_range(hour: int) -> bool:
    """Check if *hour* falls within the configured chime range."""
    s = _settings.get("start_hour", 7)
    e = _settings.get("end_hour", 22)
    if s <= e:
        return s <= hour <= e
    else:
        # Overnight range, e.g. 22 → 6
        return hour >= s or hour <= e


def _scheduler_loop():
    """Background thread: checks every 10s for quarter-hour chimes."""
    last_chimed_key = ""  # "HH:MM" of last chime to avoid repeats

    while not _stop_event.is_set():
        now = datetime.now()
        quarter = now.minute in (0, 15, 30, 45)
        key = f"{now.hour:02d}:{now.minute:02d}"

        if (
            quarter
            and now.second < 20
            and key != last_chimed_key
            and not _settings.get("muted", False)
            and _hour_in_range(now.hour)
        ):
            last_chimed_key = key
            if now.minute == 0 and _settings.get("chime_at_00", True):
                chime.play_full_hour()
            elif now.minute == 15 and _settings.get("chime_at_15", True):
                chime.play_quarter(1)
            elif now.minute == 30 and _settings.get("chime_at_30", True):
                chime.play_quarter(2)
            elif now.minute == 45 and _settings.get("chime_at_45", True):
                chime.play_quarter(3)

        # Reset key once we leave the trigger window
        if not quarter or now.second >= 30:
            last_chimed_key = ""

        _stop_event.wait(10)


# ──────────────────────────────────────────────────────────────────────
#  Tray menu actions
# ──────────────────────────────────────────────────────────────────────
def _open_settings(icon=None, item=None):
    """Open the settings window (runs on the Tk thread)."""
    global _settings_win

    def _do_open():
        global _settings_win
        if _settings_win is not None:
            try:
                _settings_win.focus()
                return
            except Exception:
                _settings_win = None

        from gui import SettingsWindow
        _settings_win = SettingsWindow(parent=_tk_root, on_save_callback=_on_settings_saved)

    _tk_root.after(0, _do_open)


def _on_settings_saved(new_settings: dict):
    """Callback when user saves settings from the GUI."""
    global _settings
    _settings = new_settings
    _update_tray_tooltip()
    _update_icon()


def _toggle_mute(icon=None, item=None):
    global _settings
    _settings["muted"] = not _settings.get("muted", False)
    config.save(_settings)
    _update_tray_tooltip()
    _update_icon()


def _is_muted(item) -> bool:
    return _settings.get("muted", False)


def _update_tray_tooltip():
    if _icon is None:
        return
    muted_str = " (MUTED)" if _settings.get("muted") else ""
    s = _settings.get("start_hour", 7)
    e = _settings.get("end_hour", 22)
    _icon.title = f"Chiming Clock {s:02d}:00–{e:02d}:00{muted_str}"


def _quit_app(icon=None, item=None):
    """Gracefully shut down."""
    _stop_event.set()
    if _icon:
        _icon.stop()
    if _tk_root:
        _tk_root.after(0, _tk_root.destroy)


# ──────────────────────────────────────────────────────────────────────
#  Main
# ──────────────────────────────────────────────────────────────────────
def main():
    global _settings, _icon, _icon_normal, _icon_muted, _tk_root

    # Load config
    _settings = config.load()

    # ── Hidden Tk root (needed by customtkinter Toplevel windows) ──
    import customtkinter as ctk
    ctk.set_appearance_mode("dark")
    _tk_root = ctk.CTk()
    _tk_root.withdraw()  # invisible root

    # ── System tray icon ──────────────────────────────────────────
    _icon_normal = _get_icon_image()
    _icon_muted = _get_muted_icon_image()
    image = _icon_muted if _settings.get("muted", False) else _icon_normal

    menu = pystray.Menu(
        pystray.MenuItem("⚙  Settings", _open_settings, default=True),
        pystray.MenuItem(
            "🔇  Muted",
            _toggle_mute,
            checked=_is_muted,
        ),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("❌  Quit", _quit_app),
    )

    _icon = pystray.Icon("ChimingClock", image, "Chiming Clock", menu)
    _update_tray_tooltip()

    # ── Start scheduler thread ────────────────────────────────────
    sched = threading.Thread(target=_scheduler_loop, daemon=True)
    sched.start()

    # ── Run tray icon in its own thread ───────────────────────────
    tray_thread = threading.Thread(target=_icon.run, daemon=True)
    tray_thread.start()

    # ── Tk mainloop on main thread ────────────────────────────────
    _tk_root.mainloop()


if __name__ == "__main__":
    main()

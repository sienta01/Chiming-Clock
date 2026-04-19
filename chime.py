"""
Westminster Quarter chime playback.

Plays pre-composed WAV files for quarter-hour chimes and
sequences E3 bell strikes for the hour count.
"""

import os
import threading
import time
import winsound

_ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

_QUARTER_WAVS = {
    1: os.path.join(_ASSETS, "quarter_1.wav"),      # :15
    2: os.path.join(_ASSETS, "quarter_2.wav"),      # :30
    3: os.path.join(_ASSETS, "quarter_3.wav"),      # :45
}
_QUARTER_FULL = os.path.join(_ASSETS, "quarter_full.wav")
_HOUR_STRIKE   = os.path.join(_ASSETS, "hour_strike.wav")

STRIKE_GAP = 1.2   # seconds between hour-bell strikes


# ──────────────────────────────────────────────────────────────────────
def _play_wav(path: str) -> bool:
    if os.path.isfile(path):
        try:
            winsound.PlaySound(path, winsound.SND_FILENAME)
            return True
        except Exception:
            pass
    return False


def _fallback():
    for f in (600, 800, 1000):
        winsound.Beep(f, 300)


# ──────────────────────────────────────────────────────────────────────
#  Workers (run in daemon threads)
# ──────────────────────────────────────────────────────────────────────
def _worker_quarter(quarter: int):
    wav = _QUARTER_WAVS.get(quarter)
    if not wav or not _play_wav(wav):
        _fallback()


def _worker_full_hour(hour_24: int):
    # Westminster quarter chime (changes 2,3,4,5)
    if not _play_wav(_QUARTER_FULL):
        _fallback()

    time.sleep(1.5)

    # Hour strikes on Big Ben (E3)
    count = hour_to_chime_count(hour_24)
    for i in range(count):
        if not _play_wav(_HOUR_STRIKE):
            winsound.Beep(165, 1500)
        if i < count - 1:
            time.sleep(STRIKE_GAP)


def _worker_test():
    wav = _QUARTER_WAVS.get(1, "")
    if not _play_wav(wav):
        _fallback()


# ──────────────────────────────────────────────────────────────────────
#  Public API
# ──────────────────────────────────────────────────────────────────────
def play_quarter(quarter: int):
    """Play quarter chime. quarter = 1 (:15), 2 (:30), 3 (:45)."""
    threading.Thread(target=_worker_quarter, args=(quarter,), daemon=True).start()


def play_full_hour(hour_24: int):
    """Play full-hour chime (quarters + hour strikes)."""
    threading.Thread(target=_worker_full_hour, args=(hour_24,), daemon=True).start()


def play_test():
    """Play a short test chime (change 1 only)."""
    threading.Thread(target=_worker_test, daemon=True).start()


def hour_to_chime_count(hour_24: int) -> int:
    """Convert 24h → 12h strike count.  0→12, 1→1, 12→12, 13→1."""
    h = hour_24 % 12
    return h if h != 0 else 12

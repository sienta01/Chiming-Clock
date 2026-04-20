"""
Two-tone chime playback.

Plays pre-generated WAV files for quarter-hour chimes:
  :15  high tone (D5, 587 Hz)
  :30  high/low  (D5 → B4, 494 Hz)
  :45  high/low/high
  :00  high/low/high/low
"""

import os
import threading
import winsound

_ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

_CHIME_WAVS = {
    1: os.path.join(_ASSETS, "chime_q1.wav"),   # :15 – H
    2: os.path.join(_ASSETS, "chime_q2.wav"),   # :30 – H/L
    3: os.path.join(_ASSETS, "chime_q3.wav"),   # :45 – H/L/H
    4: os.path.join(_ASSETS, "chime_q4.wav"),   # :00 – H/L/H/L
}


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
    """Simple beep fallback if WAV is missing."""
    winsound.Beep(587, 400)
    winsound.Beep(494, 400)


# ──────────────────────────────────────────────────────────────────────
#  Workers (run in daemon threads)
# ──────────────────────────────────────────────────────────────────────
def _worker_chime(quarter: int):
    wav = _CHIME_WAVS.get(quarter)
    if not wav or not _play_wav(wav):
        _fallback()


def _worker_test():
    """Preview plays the high/low pattern (same as :30)."""
    wav = _CHIME_WAVS.get(2, "")
    if not _play_wav(wav):
        _fallback()


# ──────────────────────────────────────────────────────────────────────
#  Public API
# ──────────────────────────────────────────────────────────────────────
def play_quarter(quarter: int):
    """Play quarter chime. quarter = 1 (:15), 2 (:30), 3 (:45)."""
    threading.Thread(target=_worker_chime, args=(quarter,), daemon=True).start()


def play_full_hour():
    """Play full-hour chime (:00 – H/L/H/L)."""
    threading.Thread(target=_worker_chime, args=(4,), daemon=True).start()


def play_test():
    """Play a preview chime (high/low)."""
    threading.Thread(target=_worker_test, daemon=True).start()

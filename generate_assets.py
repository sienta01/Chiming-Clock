"""
Generate assets for Chiming Clock:
  - assets/icon.ico          (multi-size clock icon)
  - assets/icon_muted.ico    (clock icon with diagonal strikethrough)
  - assets/chime_q1.wav      (:15 – high tone)
  - assets/chime_q2.wav      (:30 – high/low)
  - assets/chime_q3.wav      (:45 – high/low/high)
  - assets/chime_q4.wav      (:00 – high/low/high/low)

Tone specification (§3.4):
  High = 587 Hz (D5)   Low = 494 Hz (B4)
  2nd harmonic ≥ 30 dB below fundamental, each succeeding −3 dB further
  Decay to −30 ±6 dB within 900 ms from peak
  Second tone begins 900 ±100 ms after first tone's peak
"""

import math
import os
import struct
import wave

from PIL import Image, ImageDraw

ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
SR = 44100

# ── Frequencies (Hz) ─────────────────────────────────────────────────
FREQ_HIGH = 587.0   # D5
FREQ_LOW = 494.0    # B4

# ── Timing ────────────────────────────────────────────────────────────
TONE_ONSET = 900          # ms – spacing between tone peaks
ATTACK_MS = 3             # ms – short attack to avoid clicks
# Decay: −30 dB in 900 ms  →  amplitude factor = 10^(−30/20) ≈ 0.0316
# exp(−k * 0.9) = 0.0316  →  k = −ln(0.0316) / 0.9 ≈ 3.84
DECAY_K = -math.log(10 ** (-30 / 20)) / 0.9   # ≈ 3.84 s⁻¹
TONE_DURATION = 1.8       # seconds per single tone render (long enough for tail)


# ══════════════════════════════════════════════════════════════════════
#  Tone synthesis
# ══════════════════════════════════════════════════════════════════════
def _synth_tone(freq: float, duration: float = TONE_DURATION) -> list[float]:
    """Synthesise a single chime tone with harmonics per §3.4.1–3.4.3."""
    n = int(SR * duration)
    buf = [0.0] * n

    # Harmonic amplitudes (linear scale).
    # Fundamental = 1.0
    # 2nd harmonic: −30 dB  →  10^(−30/20) ≈ 0.0316
    # Each successive: −3 dB further
    max_harmonics = 6
    harmonic_amps = [1.0]  # fundamental
    for h in range(1, max_harmonics):
        db_below = 30 + 3 * (h - 1)  # 30, 33, 36, 39, ...
        harmonic_amps.append(10 ** (-db_below / 20))

    for h_idx, amp in enumerate(harmonic_amps):
        h_freq = freq * (h_idx + 1)
        if h_freq > SR / 2:
            break  # Nyquist
        # Each harmonic decays slightly faster to keep spectrum clean
        decay = DECAY_K * (1.0 + 0.3 * h_idx)
        for i in range(n):
            t = i / SR
            # Envelope: attack ramp + exponential decay
            if t < ATTACK_MS / 1000:
                env = t / (ATTACK_MS / 1000)
            else:
                env = math.exp(-decay * t)
            buf[i] += amp * env * math.sin(2 * math.pi * h_freq * t)

    return buf


def _compose_pattern(tones: list[str]) -> list[float]:
    """
    Compose a chime pattern from a list of 'H' / 'L' tone labels.
    Each tone starts TONE_ONSET ms after the previous tone's peak.
    """
    spacing_samples = int(SR * TONE_ONSET / 1000)
    # Total length = position of last tone start + full single-tone duration
    total_samples = (len(tones) - 1) * spacing_samples + int(SR * TONE_DURATION)
    buf = [0.0] * total_samples

    for idx, t in enumerate(tones):
        freq = FREQ_HIGH if t == "H" else FREQ_LOW
        tone_buf = _synth_tone(freq)
        offset = idx * spacing_samples
        end = min(len(buf), offset + len(tone_buf))
        for i in range(offset, end):
            buf[i] += tone_buf[i - offset]

    return buf


# ══════════════════════════════════════════════════════════════════════
#  WAV helpers
# ══════════════════════════════════════════════════════════════════════
def _write_wav(samples: list[float], path: str):
    peak = max((abs(s) for s in samples), default=1.0)
    f = 0.9 / peak if peak > 0 else 1.0
    data = [max(-32767, min(32767, int(s * f * 32767))) for s in samples]
    with wave.open(path, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(struct.pack(f"<{len(data)}h", *data))


# ══════════════════════════════════════════════════════════════════════
#  Generate chime WAVs
# ══════════════════════════════════════════════════════════════════════
def gen_chimes():
    patterns = [
        ("chime_q1.wav", ["H"],                ":15 – high"),
        ("chime_q2.wav", ["H", "L"],           ":30 – high/low"),
        ("chime_q3.wav", ["H", "L", "H"],      ":45 – high/low/high"),
        ("chime_q4.wav", ["H", "L", "H", "L"], ":00 – high/low/high/low"),
    ]
    for fname, tones, desc in patterns:
        _write_wav(_compose_pattern(tones), os.path.join(ASSETS_DIR, fname))
        print(f"  ✅ {fname:20s} ({desc})")


# ══════════════════════════════════════════════════════════════════════
#  Icon generation
# ══════════════════════════════════════════════════════════════════════
def _clock_icon(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = max(1, size // 32)
    d.ellipse(
        [pad, pad, size - pad, size - pad],
        fill="#1e293b", outline="#38bdf8", width=max(2, size // 16),
    )
    inner = max(4, size // 8)
    d.ellipse([inner, inner, size - inner, size - inner], fill="#0f172a")
    cx, cy = size // 2, size // 2
    r = size // 2 - inner - 2
    for h in range(12):
        a = math.radians(h * 30 - 90)
        r1, r2 = r, r - max(2, size // 16)
        d.line(
            [(cx + int(r1 * math.cos(a)), cy + int(r1 * math.sin(a))),
             (cx + int(r2 * math.cos(a)), cy + int(r2 * math.sin(a)))],
            fill="#94a3b8", width=max(1, size // 32),
        )
    ha = math.radians(300 - 90)
    d.line(
        [(cx, cy), (cx + int(r * 0.5 * math.cos(ha)), cy + int(r * 0.5 * math.sin(ha)))],
        fill="#38bdf8", width=max(2, size // 16),
    )
    ma = math.radians(60 - 90)
    d.line(
        [(cx, cy), (cx + int(r * 0.75 * math.cos(ma)), cy + int(r * 0.75 * math.sin(ma)))],
        fill="#7dd3fc", width=max(1, size // 24),
    )
    cr = max(2, size // 16)
    d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill="#38bdf8")
    return img


def _muted_icon(size: int) -> Image.Image:
    """Clock icon with a diagonal red strikethrough."""
    img = _clock_icon(size)
    d = ImageDraw.Draw(img)
    lw = max(2, size // 10)
    margin = max(2, size // 8)
    d.line(
        [(margin, margin), (size - margin, size - margin)],
        fill="#ef4444", width=lw,
    )
    return img


def gen_icon():
    sizes = [16, 24, 32, 48, 64, 128, 256]
    # Normal icon
    imgs = [_clock_icon(s) for s in sizes]
    path = os.path.join(ASSETS_DIR, "icon.ico")
    imgs[0].save(path, format="ICO", sizes=[(s, s) for s in sizes], append_images=imgs[1:])
    print("  ✅ icon.ico")

    # Muted icon
    muted_imgs = [_muted_icon(s) for s in sizes]
    muted_path = os.path.join(ASSETS_DIR, "icon_muted.ico")
    muted_imgs[0].save(
        muted_path, format="ICO", sizes=[(s, s) for s in sizes], append_images=muted_imgs[1:],
    )
    print("  ✅ icon_muted.ico")


# ══════════════════════════════════════════════════════════════════════
#  Main
# ══════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    os.makedirs(ASSETS_DIR, exist_ok=True)
    print("Generating assets...")
    gen_icon()
    gen_chimes()
    print("\n🎉 All assets generated!")

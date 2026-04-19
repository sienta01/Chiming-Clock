"""
Generate assets for Chiming Clock:
  - assets/icon.ico          (multi-size clock icon)
  - assets/quarter_1.wav     (1st quarter: change 1)
  - assets/quarter_2.wav     (2nd quarter: changes 1,2)
  - assets/quarter_3.wav     (3rd quarter: changes 1,2,3)
  - assets/quarter_full.wav  (full hour: changes 2,3,4,5)
  - assets/hour_strike.wav   (single E3 Big Ben strike)
"""

import math, os, struct, wave
from PIL import Image, ImageDraw

ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
SR = 44100

# ── Frequencies (Hz) ─────────────────────────────────────────────────
FREQ = {
    "G#4": 415.305, "F#4": 369.994, "E4": 329.628,
    "B3": 246.942, "E3": 164.814,
}

# ── Westminster changes ──────────────────────────────────────────────
CHANGES = [
    ["G#4", "F#4", "E4",  "B3"],   # 1
    ["E4",  "G#4", "F#4", "B3"],   # 2
    ["E4",  "F#4", "G#4", "E4"],   # 3
    ["G#4", "E4",  "F#4", "B3"],   # 4
    ["B3",  "F#4", "G#4", "E4"],   # 5
]

# ── Timing ────────────────────────────────────────────────────────────
BEAT = 60.0 / 72          # crotchet ≈ 0.833s
BELL_RING = 2.8           # quarter-bell decay
CHANGE_GAP = 0.55         # silence between changes
STRIKE_LEN = 3.0          # hour-strike WAV length


# ══════════════════════════════════════════════════════════════════════
#  Bell synthesis
# ══════════════════════════════════════════════════════════════════════
def _bell(freq, dur, vol, partials):
    n = int(SR * dur)
    buf = [0.0] * n
    for ratio, amp, decay in partials:
        pf = freq * ratio
        for i in range(n):
            t = i / SR
            env = amp * math.exp(-decay * t)
            if t < 0.003: env *= t / 0.003
            buf[i] += vol * env * math.sin(2 * math.pi * pf * t)
    return buf


def _quarter_bell(freq, dur=BELL_RING):
    return _bell(freq, dur, 0.45, [
        (0.5, 0.20, 1.0), (1.0, 1.00, 1.5), (1.183, 0.45, 2.5),
        (1.506, 0.28, 3.0), (2.0, 0.50, 2.8), (2.514, 0.10, 4.5),
        (3.011, 0.07, 5.5), (4.0, 0.03, 7.0),
    ])


def _big_bell(freq, dur=STRIKE_LEN):
    return _bell(freq, dur, 0.55, [
        (0.5, 0.30, 0.5), (1.0, 1.00, 0.7), (1.183, 0.50, 1.3),
        (1.506, 0.35, 1.8), (2.0, 0.55, 1.6), (2.514, 0.12, 3.0),
        (3.011, 0.08, 3.8), (4.0, 0.04, 5.0),
    ])


# ══════════════════════════════════════════════════════════════════════
#  Mixing / WAV helpers
# ══════════════════════════════════════════════════════════════════════
def _mix(dest, src, off):
    end = min(len(dest), off + len(src))
    for i in range(off, end):
        dest[i] += src[i - off]


def _write_wav(samples, path):
    peak = max((abs(s) for s in samples), default=1.0)
    f = 0.9 / peak if peak > 0 else 1.0
    data = [max(-32767, min(32767, int(s * f * 32767))) for s in samples]
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(struct.pack(f"<{len(data)}h", *data))


# ══════════════════════════════════════════════════════════════════════
#  Compose Westminster sequences
# ══════════════════════════════════════════════════════════════════════
def _compose(change_indices):
    """Compose changes into one buffer. Each change = 3 crotchets + 1 minim."""
    spacing = 5 * BEAT + CHANGE_GAP
    nc = len(change_indices)
    total = (nc - 1) * spacing + 3 * BEAT + BELL_RING + 0.3
    buf = [0.0] * int(SR * total)
    for ci, idx in enumerate(change_indices):
        t0 = ci * spacing
        for ni, note in enumerate(CHANGES[idx]):
            tone = _quarter_bell(FREQ[note])
            _mix(buf, tone, int((t0 + ni * BEAT) * SR))
    return buf


def gen_quarters():
    specs = [
        ("quarter_1.wav",    [0],          "change 1"),
        ("quarter_2.wav",    [0, 1],       "changes 1,2"),
        ("quarter_3.wav",    [0, 1, 2],    "changes 1,2,3"),
        ("quarter_full.wav", [1, 2, 3, 4], "changes 2,3,4,5"),
    ]
    for fname, indices, desc in specs:
        _write_wav(_compose(indices), os.path.join(ASSETS_DIR, fname))
        print(f"  ✅ {fname:20s} ({desc})")


def gen_hour_strike():
    tone = _big_bell(FREQ["E3"])
    _write_wav(tone, os.path.join(ASSETS_DIR, "hour_strike.wav"))
    print("  ✅ hour_strike.wav      (E3 Big Ben)")


# ══════════════════════════════════════════════════════════════════════
#  Icon (same as before)
# ══════════════════════════════════════════════════════════════════════
def _clock_icon(size):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = max(1, size // 32)
    d.ellipse([pad, pad, size-pad, size-pad], fill="#1e293b", outline="#38bdf8", width=max(2, size//16))
    inner = max(4, size // 8)
    d.ellipse([inner, inner, size-inner, size-inner], fill="#0f172a")
    cx, cy = size // 2, size // 2
    r = size // 2 - inner - 2
    for h in range(12):
        a = math.radians(h * 30 - 90)
        r1, r2 = r, r - max(2, size // 16)
        d.line([(cx+int(r1*math.cos(a)), cy+int(r1*math.sin(a))),
                (cx+int(r2*math.cos(a)), cy+int(r2*math.sin(a)))], fill="#94a3b8", width=max(1, size//32))
    ha = math.radians(300 - 90)
    d.line([(cx, cy), (cx+int(r*0.5*math.cos(ha)), cy+int(r*0.5*math.sin(ha)))], fill="#38bdf8", width=max(2, size//16))
    ma = math.radians(60 - 90)
    d.line([(cx, cy), (cx+int(r*0.75*math.cos(ma)), cy+int(r*0.75*math.sin(ma)))], fill="#7dd3fc", width=max(1, size//24))
    cr = max(2, size // 16)
    d.ellipse([cx-cr, cy-cr, cx+cr, cy+cr], fill="#38bdf8")
    return img


def gen_icon():
    sizes = [16, 24, 32, 48, 64, 128, 256]
    imgs = [_clock_icon(s) for s in sizes]
    path = os.path.join(ASSETS_DIR, "icon.ico")
    imgs[0].save(path, format="ICO", sizes=[(s, s) for s in sizes], append_images=imgs[1:])
    print("  ✅ icon.ico")


if __name__ == "__main__":
    os.makedirs(ASSETS_DIR, exist_ok=True)
    print("Generating assets...")
    gen_icon()
    gen_quarters()
    gen_hour_strike()
    print("\n🎉 All assets generated!")

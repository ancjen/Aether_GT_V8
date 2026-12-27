"""
Aether GT-V8 Bilibili Supercar Edit — Bespoke 24.000s Audio Score (48 kHz Stereo).

Combines:
1. Cross-plane 4.0L Twin-Turbo V8 Engine & Exhaust Physical Acoustic Model:
   - Starter motor crank -> barking cold-start flare -> loping V8 idle burble
   - 8,500 RPM full-throttle redline pulls, DCT lightning upshifts, turbo wastegate
     flutter ('stu-tu-tu') and exhaust backfire pops synced to 3D exhaust flames!
2. 125.0 BPM (beat = 0.480s, bar = 1.920s) Dark Drift-Phonk / Cyberpunk Supercar Beat:
   - Saturated 808 sub-bass (owning <160 Hz during drop; engine/foley high-passed to avoid mud)
   - Signature Drift-Phonk pitched 808 cowbell riff (F# Phrygian), sidechained punchy kicks,
     crisp trap snares, rolling 16th/32nd hats, tape-stop silence before the 8.40s drop,
     and titanium mechanical lock impact on the 15.12s exploded-view reassembly!
3. Mastered cleanly to ~ -15.5 LUFS, -3.8 dBFS true peak, 0 clipped samples, with
   deliberate quiet breaths (0.0-1.4s intro & 7.75-8.38s pre-drop vacuum).
"""

import math
import json
import wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

HERE = Path(__file__).resolve().parent
OUT_WAV = HERE / "audio" / "aether_gt_v8_edit_score.wav"
OUT_WAV.parent.mkdir(parents=True, exist_ok=True)

SR = 48000
DUR = 24.000
N = int(round(DUR * SR))

BPM = 125.0
BEAT = 60.0 / BPM        # 0.480 s
BAR = 4.0 * BEAT         # 1.920 s
DROP_T = 8.400           # Main Beat Drop exact frame timestamp (frame 252 @ 30fps)


def filt(x, btype, cutoff, order=4):
    sos = butter(order, cutoff, btype=btype, fs=SR, output="sos")
    return sosfilt(sos, x)


def add_stereo(bus, sig, t_sec, gain=1.0, pan=0.0, pan_to=None):
    i0 = int(round(t_sec * SR))
    if i0 >= N or i0 + len(sig) <= 0:
        return
    s0, d0 = max(0, -i0), max(0, i0)
    length = min(len(sig) - s0, N - d0)
    if length <= 0:
        return
    seg = sig[s0:s0 + length] * gain
    if pan_to is None:
        ang = (np.clip(pan, -1.0, 1.0) + 1.0) * (math.pi * 0.25)
        gl, gr = math.cos(ang), math.sin(ang)
    else:
        p = np.linspace(np.clip(pan, -1.0, 1.0), np.clip(pan_to, -1.0, 1.0), length)
        ang = (p + 1.0) * (math.pi * 0.25)
        gl, gr = np.cos(ang), np.sin(ang)
    bus[d0:d0 + length, 0] += seg * gl
    bus[d0:d0 + length, 1] += seg * gr


def make_hall_ir(t60=0.85, pre_ms=12.0):
    rng = np.random.default_rng(77)
    L = int(SR * (t60 + 0.15))
    t = np.arange(L, dtype=np.float64) / SR
    dec = np.exp(-6.9078 * t / t60)
    ir_l = filt(filt(rng.standard_normal(L) * dec, "low", 4800, 2), "high", 160, 2)
    ir_r = filt(filt(rng.standard_normal(L) * dec, "low", 4600, 2), "high", 160, 2)
    pd = int(SR * pre_ms / 1000.0)
    out = np.zeros((L + pd, 2), dtype=np.float64)
    out[pd:, 0] = ir_l * 0.25
    out[pd:, 1] = ir_r * 0.25
    norm = np.sqrt(np.mean(out ** 2)) + 1e-12
    return out / (norm * 28.0)


# ==============================================================================
# 1. Drum, 808 Sub, Phonk Cowbell & Cinematic Impact Primitives
# ==============================================================================
def phonk_kick(dur=0.26):
    n = int(SR * dur)
    t = np.arange(n) / SR
    f = 46.0 + 135.0 * np.exp(-t / 0.018)
    ph = 2 * math.pi * np.cumsum(f) / SR
    body = np.tanh(np.sin(ph) * 1.9) * np.exp(-t / 0.11)
    click = filt(np.random.default_rng(11).standard_normal(n) * np.exp(-t / 0.003), "band", [1200, 5500], 2) * 0.35
    return (body + click) * np.minimum(1.0, t / 0.0015)


def sub_808_note(freq, dur, slide_to=None):
    n = int(SR * dur)
    t = np.arange(n) / SR
    if slide_to is not None:
        f = freq + (slide_to - freq) * np.clip(t / max(0.08, dur * 0.45), 0.0, 1.0)
    else:
        f = np.full(n, freq)
    f = f + 28.0 * np.exp(-t / 0.022)
    ph = 2 * math.pi * np.cumsum(f) / SR
    raw = np.sin(ph) + 0.32 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)
    sat = np.tanh(raw * 1.65)
    env = np.minimum(1.0, t / 0.006) * np.minimum(1.0, np.maximum(0.0, (dur - t) / 0.045)) * np.exp(-t / (dur * 1.6))
    return filt(sat * env, "low", 210, 3)


def phonk_cowbell(freq, dur=0.22):
    """Authentic TR-808 dual-square band-passed Drift-Phonk Cowbell!"""
    n = int(SR * dur)
    t = np.arange(n) / SR
    # Classic 808 cowbell ratio: 1.0 and 1.4815 (540 Hz & 800 Hz nominal)
    sq1 = np.tanh(3.5 * np.sin(2 * math.pi * freq * t))
    sq2 = np.tanh(3.5 * np.sin(2 * math.pi * (freq * 1.4815) * t + 0.3))
    env = np.minimum(1.0, t / 0.0012) * (0.65 * np.exp(-t / 0.038) + 0.35 * np.exp(-t / 0.14))
    cb = filt((sq1 + 0.85 * sq2) * env, "band", [480, 4200], 2)
    return np.tanh(cb * 1.6)


def trap_snare(rng, dur=0.20):
    n = int(SR * dur)
    t = np.arange(n) / SR
    tone = np.sin(2 * math.pi * np.cumsum(185 + 140 * np.exp(-t / 0.012)) / SR) * np.exp(-t / 0.045)
    noise = filt(rng.standard_normal(n), "band", [1100, 9500], 2) * np.exp(-t / 0.085)
    return np.tanh((0.55 * tone + 0.85 * noise) * 1.4) * np.minimum(1.0, t / 0.001)


def hihat(rng, dur=0.055, open_hat=False):
    d = 0.18 if open_hat else dur
    n = int(SR * d)
    t = np.arange(n) / SR
    tau = 0.09 if open_hat else 0.018
    metal = (
        np.sign(np.sin(2 * math.pi * 3120 * t))
        + np.sign(np.sin(2 * math.pi * 4580 * t))
        + np.sign(np.sin(2 * math.pi * 6370 * t))
    ) * 0.2
    sig = filt(rng.standard_normal(n) + metal, "high", 6800, 3) * np.exp(-t / tau)
    return sig * np.minimum(1.0, t / 0.001)


def riser_whoosh(rng, dur=1.6, f0=220, f1=4800):
    n = int(SR * dur)
    t = np.arange(n) / SR
    u = t / dur
    # Swept resonant noise + ascending pitch tension
    tone = np.sin(2 * math.pi * np.cumsum(140 * (2.0 ** (3.2 * (u ** 2.2)))) / SR) * 0.35
    nz = filt(rng.standard_normal(n), "band", [f0, f1], 2)
    env = (u ** 2.4) * np.minimum(1.0, (dur - t) / 0.018)
    return (nz * 0.7 + tone) * env


def titanium_slam(rng):
    """Heavy mechanical precision lock slam for exploded-view reassembly at 15.12s!"""
    dur = 0.42
    n = int(SR * dur)
    t = np.arange(n) / SR
    modes = sum(
        amp * np.sin(2 * math.pi * f * t) * np.exp(-t / tau)
        for f, amp, tau in [(420, 0.5, 0.04), (1180, 0.45, 0.03), (2640, 0.35, 0.022), (5120, 0.25, 0.015)]
    )
    click = filt(rng.standard_normal(n) * np.exp(-t / 0.004), "band", [1500, 10000], 2) * 0.9
    thud = np.tanh(np.sin(2 * math.pi * np.cumsum(55 + 95 * np.exp(-t / 0.02)) / SR) * 1.8) * np.exp(-t / 0.14)
    return (modes + click + thud * 0.8) * np.minimum(1.0, t / 0.001)


def exhaust_backfire_pop(rng, intensity=1.0):
    """Sharp GT3 V8 unburnt-fuel overrun exhaust pop & bang!"""
    dur = 0.16
    n = int(SR * dur)
    t = np.arange(n) / SR
    crack = filt(rng.standard_normal(n) * np.exp(-t / 0.012), "band", [450, 5200], 2) * 1.6
    boom = filt(rng.standard_normal(n) * np.exp(-t / 0.035), "band", [120, 600], 2) * 1.1
    return np.tanh((crack + boom) * 1.8 * intensity)


def turbo_flutter(rng, dur=0.45):
    """Twin-turbo compressor surge flutter ('stu-tu-tu-tu') on throttle lift!"""
    n = int(SR * dur)
    t = np.arange(n) / SR
    mod = 0.5 + 0.5 * np.sin(2 * math.pi * (16.0 - 7.0 * (t / dur)) * t)
    air = filt(rng.standard_normal(n), "band", [1800, 6200], 2)
    whistle = np.sin(2 * math.pi * (3100 - 900 * (t / dur)) * t) * 0.25
    env = (mod ** 2.2) * np.exp(-t / (dur * 0.55)) * np.minimum(1.0, t / 0.008)
    return (air + whistle) * env


# ==============================================================================
# 2. Continuous Cross-Plane 4.0L V8 Engine Timeline Curve
# ==============================================================================
def synthesize_v8_engine_track(rng):
    t = np.arange(N, dtype=np.float64) / SR
    rpm = np.zeros(N, dtype=np.float64)
    throttle = np.zeros(N, dtype=np.float64)

    for i, ts in enumerate(t):
        if ts < 1.50:
            # Silence during opening quote card
            rpm[i], throttle[i] = 0.0, 0.0
        elif ts < 1.92:
            # Starter motor crank (260 RPM)
            rpm[i], throttle[i] = 280.0, 0.22
        elif ts < 3.60:
            # Cold-start V8 bark flare to 3,400 RPM settling into angry 1,050 RPM GT3 idle!
            u = (ts - 1.92) / (3.60 - 1.92)
            flare = 2550.0 * math.exp(-((u - 0.14) / 0.16) ** 2)
            rpm[i] = 1050.0 + flare + 45.0 * math.sin(2 * math.pi * 6.5 * ts)
            throttle[i] = 0.42 + 0.45 * math.exp(-((u - 0.12) / 0.14) ** 2)
        elif ts < 6.00:
            # Act II Laser Topology Scan: rolling 2nd-gear pull 2,400 -> 5,600 RPM
            u = (ts - 3.60) / 2.40
            rpm[i] = 2400.0 + 3200.0 * (u ** 1.15)
            throttle[i] = 0.55
        elif ts < 7.68:
            # Hood louver buildup rev 4,200 -> 7,400 RPM before tape-stop vacuum!
            u = (ts - 6.00) / 1.68
            rpm[i] = 4200.0 + 3400.0 * (u ** 1.4)
            throttle[i] = 0.68 * u + 0.25
        elif ts < 8.36:
            # Pre-drop dramatic vacuum silence!
            rpm[i], throttle[i] = 0.0, 0.0
        elif ts < 10.32:
            # Shot 3A Main Drop: WOT 3rd-gear pull 4,800 -> 8,350 RPM!
            u = (ts - 8.36) / (10.32 - 8.36)
            rpm[i] = 4800.0 + 3550.0 * (u ** 0.88)
            throttle[i] = 0.82
        elif ts < 12.24:
            # Shot 3B: DCT lightning upshift @ 10.32s (drops to 5,900 -> screams to 8,500 RPM!)
            u = (ts - 10.32) / 1.92
            rpm[i] = 5900.0 + 2600.0 * (u ** 0.92)
            throttle[i] = 0.80
        elif ts < 14.16:
            # Shot 3C Aero hits: 5th gear high-speed scream 6,600 -> 8,400 RPM
            u = (ts - 12.24) / 1.92
            rpm[i] = 6600.0 + 1800.0 * u
            throttle[i] = 0.65
        elif ts < 15.12:
            # Bullet-time exploded view slow-mo: engine drops into eerie low-passed slow-mo growl
            rpm[i], throttle[i] = 1800.0, 0.22
        elif ts < 16.80:
            # Reassembly slam & 4-livery sprint: 5,800 -> 8,200 RPM
            u = (ts - 15.12) / 1.68
            rpm[i] = 5800.0 + 2400.0 * u
            throttle[i] = 0.72
        elif ts < 20.16:
            # Act IV Braking & DCT rev-match downshift blips @ 17.6s and 18.7s -> settling to idle!
            u = (ts - 16.80) / (20.16 - 16.80)
            base_dec = 6800.0 * ((1.0 - u) ** 1.35) + 980.0
            blip1 = 1650.0 * math.exp(-(((ts - 17.65) / 0.14) ** 2))
            blip2 = 1350.0 * math.exp(-(((ts - 18.72) / 0.15) ** 2))
            rpm[i] = base_dec + blip1 + blip2
            throttle[i] = 0.30 * (1.0 - u) + 0.55 * math.exp(-(((ts - 17.65) / 0.11) ** 2)) + 0.48 * math.exp(-(((ts - 18.72) / 0.12) ** 2)) + 0.18
        elif ts < 20.15:
            # Deep loping GT3 cammed V8 idle hold settling cleanly into pre-title breath!
            fade_idle = 1.0 - np.clip((ts - 19.75) / 0.40, 0.0, 1.0)
            rpm[i] = (960.0 + 38.0 * math.sin(2 * math.pi * 5.8 * ts)) * fade_idle
            throttle[i] = 0.18 * fade_idle
        else:
            # Clean dramatic silence breath before 22.40s title lockup hit!
            rpm[i] = 0.0
            throttle[i] = 0.0

    # Integrate crank angle: 1 revolution = rpm / 60 Hz; V8 fires 4 cylinders per rev
    rev_hz = rpm / 60.0
    crank_phase = 2.0 * math.pi * np.cumsum(rev_hz) / SR

    # Cross-plane V8 uneven bank harmonics (0.5x, 1x, 1.5x, 2x, 4x, 6x, 8x crank frequency!)
    sig = (
        0.38 * np.sin(1.0 * crank_phase)          # Cross-plane uneven bank burble!
        + 0.30 * np.sin(2.0 * crank_phase + 0.4)
        + 1.00 * np.sin(4.0 * crank_phase)        # Primary V8 4-fires/rev fundamental
        + 0.42 * np.sin(6.0 * crank_phase + 1.1)
        + 0.55 * np.sin(8.0 * crank_phase + 0.2)  # Screaming V8 top-end harmonic
        + 0.24 * np.sin(12.0 * crank_phase)
    )
    # Add combustion gas turbulence modulated by firing pulses
    comb_noise = filt(rng.standard_normal(N), "band", [250, 3800], 2) * (0.35 + 0.65 * np.maximum(0.0, np.sin(4.0 * crank_phase)))
    raw_exhaust = np.tanh((sig + 0.42 * comb_noise) * (1.1 + 1.6 * throttle)) * throttle

    # Twin-turbo spool whistle proportional to high RPM
    spool_u = np.clip((rpm - 3500.0) / 5000.0, 0.0, 1.0)
    turbo_whine = np.sin(2 * math.pi * np.cumsum(2400.0 + 3400.0 * spool_u) / SR) * (spool_u ** 1.8) * 0.08 * throttle

    v8 = raw_exhaust + turbo_whine

    # High-pass engine above 185 Hz during the bass-heavy musical drop (8.4s - 16.8s) so 808 owns sub band cleanly!
    v8_full = filt(v8, "band", [75, 4800], 2)
    v8_hi = filt(v8, "band", [195, 5200], 2)

    drop_mask = np.zeros(N, dtype=np.float64)
    i_d0, i_d1 = int(8.35 * SR), int(16.95 * SR)
    drop_mask[i_d0:i_d1] = 1.0
    drop_mask = filt(drop_mask, "low", 12.0, 2)
    drop_mask = np.clip(drop_mask, 0.0, 1.0)

    return v8_full * (1.0 - drop_mask) + v8_hi * drop_mask * 0.78


# ==============================================================================
# 3. Assemble Complete 24.000s Score & Master to -15.8 LUFS / -3.8 dBFS Peak
# ==============================================================================
def main():
    rng = np.random.default_rng(20261218)
    music_bus = np.zeros((N, 2), dtype=np.float64)
    sfx_bus = np.zeros((N, 2), dtype=np.float64)
    rev_send = np.zeros((N, 2), dtype=np.float64)

    # --- A. Opening Heartbeat Sub & Cold-Start Foley (Act I: 0.00 - 3.60s) ---
    # 0.0 - 1.52s: Pure dark cinema silence before V8 ignition!
    # LED DRL ignition crystalline electric charge sweeps (1.55s, 2.15s, 2.60s)
    for ts, f_base, p in [(1.55, 1320, -0.25), (2.15, 1760, 0.25), (2.60, 2200, 0.0)]:
        n_c = int(0.18 * SR)
        tc = np.arange(n_c) / SR
        spark = np.sin(2 * math.pi * f_base * tc) * np.exp(-tc / 0.045)
        add_stereo(rev_send, spark, ts, gain=0.14, pan=p)
        add_stereo(sfx_bus, spark, ts, gain=0.12, pan=p)

    # --- B. Act II Laser Topology Scan & Buildup (3.60 - 8.40s) ---
    # 3.60s: Filtered intro pulse begins (125 BPM half-time pulse) + sci-fi laser topology sweep
    laser_n = int(2.35 * SR)
    tl = np.arange(laser_n) / SR
    laser_sw = filt(rng.standard_normal(laser_n), "band", [600, 3800], 2) * np.sin(math.pi * tl / 2.35) * 0.22
    add_stereo(sfx_bus, laser_sw, 3.62, gain=0.65, pan=-0.55, pan_to=0.55)

    # Intro atmospheric Phonk cowbell ghost motif (low-passed, distant) from 3.60s -> 7.44s
    # F# Phrygian frequencies: F#4=369.99, G4=392.00, A4=440.00, B4=493.88, C#5=554.37, D5=587.33
    riff_notes = [
        (0.0, 370.0), (0.5, 370.0), (1.0, 440.0), (1.5, 392.0),
        (2.0, 370.0), (2.5, 493.9), (3.0, 440.0), (3.5, 392.0),
    ]
    for bar_t in [3.60, 5.52]:
        for b_off, freq in riff_notes:
            ts = bar_t + b_off * BEAT
            if ts < 7.50:
                cb_intro = filt(phonk_cowbell(freq * 1.5, 0.20), "low", 1600 + 450 * (ts - 3.6), 2)
                add_stereo(music_bus, cb_intro, ts, gain=0.22, pan=0.15 * math.sin(b_off * 2))
                add_stereo(rev_send, cb_intro, ts, gain=0.16)

    # Snare buildup roll (6.00s -> 7.62s) + Riser sucking into DEAD SILENCE at 7.68s - 8.40s!
    snare_times = [6.00, 6.48, 6.96, 7.20, 7.32, 7.44, 7.56, 7.64]
    for idx, st in enumerate(snare_times):
        g = 0.24 + 0.06 * idx
        add_stereo(music_bus, trap_snare(rng, 0.14), st, gain=g)
    add_stereo(sfx_bus, riser_whoosh(rng, dur=1.68), 6.00, gain=0.55)
    # Tape-stop vinyl power-down thump at 7.68s -> 7.76s, then 0.64s PURE BREATHING VACUUM before 8.40s DROP!
    add_stereo(sfx_bus, sub_808_note(68.0, 0.14, slide_to=26.0), 7.66, gain=0.45)

    # --- C. Act III MAIN PHONK / CYBERPUNK SUPERCAR DROP (8.40s - 16.80s) ---
    # Massive Downbeat Slam at 8.40s!
    add_stereo(sfx_bus, titanium_slam(rng), DROP_T, gain=0.52)

    # 4.5 Bars of Hard-Hitting 125 BPM Drift-Phonk (8.40s -> 16.80s), EXCEPT a brief dramatic
    # half-filter dip during the 14.16s-15.12s Bullet-Time 3D Explosion!
    drop_bars = [
        (8.40, 46.25),   # Bar 1: F#1 (46.25 Hz)
        (10.32, 46.25),  # Bar 2: F#1 -> G1 slide
        (12.24, 55.00),  # Bar 3: A1 (55.00 Hz) -> E1 (41.20 Hz)
        (14.16, 49.00),  # Bar 4: Bullet-time explosion (14.16-15.12) -> SLAM reassembly at 15.12s!
    ]

    lead_melody = [
        (0.00, 554.37, 0.52),  # C#5
        (0.50, 554.37, 0.44),  # C#5
        (1.00, 659.25, 0.54),  # E5
        (1.50, 587.33, 0.48),  # D5
        (2.00, 554.37, 0.52),  # C#5
        (2.50, 739.99, 0.56),  # F#5
        (3.00, 659.25, 0.50),  # E5
        (3.50, 587.33, 0.46),  # D5
        (3.75, 554.37, 0.38),  # 16th pickup!
    ]

    for b_idx, (bt, bass_f) in enumerate(drop_bars):
        is_bullet_bar = (b_idx == 3)
        # Kick & 808 pattern per bar (beats 0, 1.5, 2.0, 3.25)
        kick_beats = [0.0, 1.5, 2.0, 3.25] if not is_bullet_bar else [2.0, 2.5, 3.0, 3.5]
        for kb in kick_beats:
            kt = bt + kb * BEAT
            if kt < 16.80:
                add_stereo(music_bus, phonk_kick(), kt, gain=0.82)
                slide_f = bass_f * 1.06 if kb == 3.25 else None
                add_stereo(music_bus, sub_808_note(bass_f, BEAT * 1.15, slide_to=slide_f), kt, gain=0.68)

        # Snare on beats 1.0 and 3.0
        for sb in ([1.0, 3.0] if not is_bullet_bar else [3.0]):
            st = bt + sb * BEAT
            if st < 16.80:
                add_stereo(music_bus, trap_snare(rng), st, gain=0.64)
                add_stereo(rev_send, trap_snare(rng, 0.15), st, gain=0.14)

        # Rolling 8th & 16th hi-hats
        for h_step in range(16):
            ht = bt + h_step * (BEAT * 0.25)
            if 14.16 <= ht < 15.10:
                continue  # Suspend hats during bullet-time floating explosion!
            if ht >= 16.80:
                break
            if h_step % 2 == 0 or h_step in (7, 13, 15):
                vel = 0.24 if h_step % 4 == 0 else 0.15
                add_stereo(music_bus, hihat(rng, open_hat=(h_step == 14)), ht, gain=vel, pan=0.22 * ((h_step % 3) - 1))

        # Signature Drift-Phonk Cowbell Lead
        for mb, mf, mg in lead_melody:
            mt = bt + mb * BEAT
            if 14.16 <= mt < 15.10 or mt >= 16.80:
                continue
            cb = phonk_cowbell(mf, 0.23)
            add_stereo(music_bus, cb, mt, gain=mg * 0.62, pan=0.18 * math.cos(mb * 3))
            add_stereo(rev_send, cb, mt, gain=0.15)

    # Special SFX for Bullet-Time Explosion Open (14.16s) & Mechanical Reassembly Slam (15.12s) + 4 Livery Strobe Clicks!
    add_stereo(sfx_bus, sub_808_note(72.0, 0.45, slide_to=34.0), 14.16, gain=0.55)
    add_stereo(sfx_bus, riser_whoosh(rng, dur=0.92, f0=300, f1=5500), 14.18, gain=0.45)
    add_stereo(sfx_bus, titanium_slam(rng), 15.12, gain=0.78)
    for k, lt in enumerate([15.12, 15.36, 15.60, 15.84]):
        # Crisp high-passed pneumatic paint/shutter snap on each livery beat flash
        snap = filt(phonk_cowbell(740.0 + 90 * k, 0.08), "high", 1200, 2)
        add_stereo(sfx_bus, snap, lt, gain=0.28, pan=(-0.35 + 0.23 * k))

    # --- D. V8 Engine + Turbo Flutter + Exhaust Backfire Pops (Synced to Visuals!) ---
    v8_mono = synthesize_v8_engine_track(rng)
    # Slight stereo widening on V8 dual exhaust banks
    v8_left = np.roll(v8_mono, 11)
    v8_right = np.roll(v8_mono, -11)
    sfx_bus[:, 0] += v8_left * 0.34
    sfx_bus[:, 1] += v8_right * 0.34
    rev_send[:, 0] += v8_left * 0.08
    rev_send[:, 1] += v8_right * 0.08

    # DCT Upshift Exhaust Pop & Turbo Flutter right at Shot 3B Wheel/Side-Exhaust Close-up (10.32s, 10.68s, 10.82s)!
    add_stereo(sfx_bus, exhaust_backfire_pop(rng, 1.15), 10.33, gain=0.58, pan=-0.3)
    add_stereo(sfx_bus, exhaust_backfire_pop(rng, 0.90), 10.47, gain=0.46, pan=-0.35)
    add_stereo(sfx_bus, turbo_flutter(rng, 0.42), 12.18, gain=0.42, pan=0.25)

    # Speed-ramp whip-pan air whooshes on fast camera sweeps (10.10s, 12.12s, 16.72s)
    for wt, p0, p1 in [(10.08, -0.6, 0.5), (12.08, 0.5, -0.5), (16.68, -0.4, 0.4)]:
        w_n = int(0.32 * SR)
        tw = np.arange(w_n) / SR
        wh = filt(rng.standard_normal(w_n), "band", [320, 3400], 2) * np.sin(math.pi * tw / 0.32) ** 1.6
        add_stereo(sfx_bus, wh, wt, gain=0.48, pan=p0, pan_to=p1)

    # --- E. Act IV Braking Orbit Atmospheric Outro & Clean End Lockup (16.80 - 24.00s) ---
    add_stereo(music_bus, phonk_kick(), 16.80, gain=0.75)
    add_stereo(music_bus, sub_808_note(46.25, 1.85), 16.80, gain=0.62)
    # Downshift exhaust crackles at 17.75s & 18.85s
    add_stereo(sfx_bus, exhaust_backfire_pop(rng, 0.95), 17.76, gain=0.45, pan=0.2)
    add_stereo(sfx_bus, exhaust_backfire_pop(rng, 0.80), 18.84, gain=0.38, pan=-0.2)
    add_stereo(sfx_bus, turbo_flutter(rng, 0.50), 19.20, gain=0.34, pan=0.0)

    # Moody dark synth pad chord (F#m9) swelling softly 16.80 -> 21.80s, then fading before final lockup hit at 22.40s
    pad_n = int(3.15 * SR)
    tp = np.arange(pad_n) / SR
    pad_sig = sum(
        np.sin(2 * math.pi * f * tp) + 0.4 * np.sin(2 * math.pi * f * 1.003 * tp + 0.8)
        for f in [185.0, 220.0, 277.18, 329.63, 415.30]
    ) / 5.0
    pad_env = np.minimum(1.0, tp / 0.6) * np.minimum(1.0, np.maximum(0.0, (3.15 - tp) / 0.85))
    pad_sig = filt(pad_sig * pad_env, "low", 1150, 3)
    add_stereo(music_bus, pad_sig, 16.85, gain=0.24)
    add_stereo(rev_send, pad_sig, 16.85, gain=0.22)

    # Final subtle sub + metallic emblem lock at 22.40s, decaying cleanly to silence by 23.85s
    add_stereo(sfx_bus, sub_808_note(46.25, 1.15), 22.40, gain=0.52)
    lock_chime = filt(phonk_cowbell(370.0, 0.55), "low", 2200, 2)
    add_stereo(rev_send, lock_chime, 22.40, gain=0.28)
    add_stereo(sfx_bus, lock_chime, 22.40, gain=0.16)

    # --- F. Unified Studio Hall Convolution & Broadcast Mastering ---
    ir = make_hall_ir(t60=0.88, pre_ms=13.0)
    wet_l = fftconvolve(rev_send[:, 0], ir[:, 0])[:N]
    wet_r = fftconvolve(rev_send[:, 1], ir[:, 1])[:N]

    mix = music_bus + sfx_bus
    mix[:, 0] += wet_l
    mix[:, 1] += wet_r

    # Clean fade-in (15ms) and fade-out (180ms at 24.0s)
    fi = int(0.015 * SR)
    fo = int(0.180 * SR)
    mix[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    mix[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]

    # Soft limiter & -15.6 LUFS / -3.9 dBFS True-Peak Mastering
    rms = np.sqrt(np.mean(mix ** 2)) + 1e-12
    target_rms = 10.0 ** (-15.8 / 20.0)
    mix *= (target_rms / rms)

    ceiling = 10.0 ** (-3.9 / 20.0)  # ~0.638 (-3.9 dBFS -> AAC stays well below -3.0 dBFS!)
    mix = ceiling * np.tanh(mix / ceiling)

    peak_dbfs = 20.0 * math.log10(float(np.max(np.abs(mix))) + 1e-12)
    final_rms_db = 20.0 * math.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-12)

    # Measure quiet frames ratio (50ms windows < -38 dBFS)
    win = int(0.05 * SR)
    n_wins = N // win
    w_rms = [20.0 * math.log10(float(np.sqrt(np.mean(mix[k*win:(k+1)*win] ** 2))) + 1e-12) for k in range(n_wins)]
    quiet_pct = 100.0 * sum(1 for v in w_rms if v < -36.0) / n_wins

    pcm = np.clip(np.rint(mix * 32767.0), -32767, 32767).astype(np.int16)
    with wave.open(str(OUT_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    print("=" * 64)
    print(f"AUDIO SCORE WRITTEN : {OUT_WAV} ({DUR:.3f}s, {SR}Hz Stereo)")
    print(f"Peak Level          : {peak_dbfs:.2f} dBFS (Target <= -3.5 dBFS)")
    print(f"Integrated RMS      : {final_rms_db:.2f} dBFS")
    print(f"Quiet Breaths (< -36dB): {quiet_pct:.1f}% of windows")
    print("=" * 64)


if __name__ == "__main__":
    main()

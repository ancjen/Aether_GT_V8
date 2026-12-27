"""
True Motion-Matched REAL-RECORDED 4.0L V8 Supercar Soundscape Assembler (v3.7)
for Aether GT-V8 45.000s Director's Cut ('assemble_real_v8_soundtrack.py').

Strict physical & cinematic alignment rules:
  1. STARTUP = REAL STARTUP (B00-B01): Unmistakable mechanical starter crank (0.22-0.96s)
     -> explosive V8 cold-start ignition bark right at 0.97s (DRL flash!) -> continuous deep idle.
  2. NON-DRIVING CAD VISUALS = SILENT (B02 Wireframe Scan & B12 143-Part Exploded View).
  3. PARKED EXHAUST CLOSE-UP = 1 CRISP PARKED REV (B03a, speed=0 m/s).
  4. PULLING AWAY = ROLLING LOW-GEAR LOAD (B03b-B04, 0->16->6 m/s, zero neutral rev!).
  5. HIGH-SPEED CHASE = CONTINUOUS UNBROKEN ONBOARD/TRACK FULL-THROTTLE V8 FLYING (B05-B11
     & B13-B17): ZERO roadside Doppler fade-outs, ZERO parked parking-lot revs while flying at 280 km/h!
     B05-B11 uses ONE unbroken 15.2s continuous 4.0L Twin-Turbo V8 multi-gear high-speed run
     with smooth camera-proximity EQ/gain sculpting.
  6. HEAVY BRAKING = REAL ON-TRACK DECEL DOWNSHIFTS -> FULL STOP @ 41.725s -> CALM IDLE
     -> REAL V8 ENGINE KEY-OFF SHUTDOWN @ 44.30s IN B20 LIGHTS-OUT!
"""

import math
import subprocess
import wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfiltfilt, sosfilt

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
RAW_DIR = PROJECT_DIR / "web" / "audio" / "raw_v8"
OUT_WAV = PROJECT_DIR / "web" / "audio" / "v8_exhaust_45s.wav"
OUT_MP3 = PROJECT_DIR / "web" / "audio" / "v8_exhaust_45s.mp3"
FFMPEG_EXE = Path(r"C:\Users\Administrator\nodejs\ffmpeg.exe")

SR = 48000
DUR = 45.000
N_SAMPLES = int(round(DUR * SR))

BPM = 111.3571
BEAT = 60.0 / BPM
BAR = 4.0 * BEAT       # 2.155228 s
T_BAR0 = 0.1290


def bt(b: float) -> float:
    return T_BAR0 + b * BAR


_CACHE = {}


def load_wav(name: str) -> np.ndarray:
    if name in _CACHE:
        return _CACHE[name]
    p = RAW_DIR / name
    with wave.open(str(p), "rb") as w:
        assert w.getframerate() == SR, f"{name} SR={w.getframerate()} != {SR}"
        ch = w.getnchannels()
        raw = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    arr = np.stack([raw, raw], axis=1) if ch == 1 else raw.reshape(-1, ch)[:, :2].copy()
    _CACHE[name] = arr
    return arr


def db_to_lin(db: float) -> float:
    return 10.0 ** (db / 20.0)


def normalize_rms(seg: np.ndarray, target_dbfs: float = -15.0, max_gain_db: float = 16.0) -> np.ndarray:
    rms = float(np.sqrt(np.mean(seg ** 2) + 1e-12))
    cur_db = 20.0 * math.log10(rms + 1e-12)
    gain_db = max(-20.0, min(max_gain_db, target_dbfs - cur_db))
    return seg * db_to_lin(gain_db)


def apply_eq(seg: np.ndarray, hp_hz: float = 34.0, lp_hz: float = 0.0, low_boost_db: float = 0.0) -> np.ndarray:
    out = seg.astype(np.float64)
    if hp_hz > 10.0:
        sos_hp = butter(2, hp_hz, btype="highpass", fs=SR, output="sos")
        out = sosfiltfilt(sos_hp, out, axis=0)
    if 200.0 < lp_hz < SR * 0.45:
        sos_lp = butter(2, lp_hz, btype="lowpass", fs=SR, output="sos")
        out = sosfiltfilt(sos_lp, out, axis=0)
    if abs(low_boost_db) > 0.1:
        sos_sub = butter(2, 165.0, btype="lowpass", fs=SR, output="sos")
        low_band = sosfiltfilt(sos_sub, out, axis=0)
        out = out + low_band * (db_to_lin(low_boost_db) - 1.0)
    return out.astype(np.float32)


def add_room_reflections(seg: np.ndarray, space: str) -> np.ndarray:
    if space == "open":
        return seg
    if space == "hangar":
        taps = [(0.013, 0.15, 0.08), (0.024, 0.08, 0.13), (0.041, 0.08, 0.06)]
        damp_hz = 2900.0
    elif space == "viaduct":
        taps = [(0.018, 0.10, 0.06), (0.035, 0.05, 0.09)]
        damp_hz = 3600.0
    elif space == "pavilion":
        taps = [(0.025, 0.13, 0.08), (0.047, 0.07, 0.11)]
        damp_hz = 4400.0
    else:
        return seg
    wet = np.zeros_like(seg, dtype=np.float32)
    n = len(seg)
    for d_sec, g_l, g_r in taps:
        d = int(round(d_sec * SR))
        if d < n:
            wet[d:, 0] += seg[: n - d, 0] * g_l + seg[: n - d, 1] * (g_l * 0.35)
            wet[d:, 1] += seg[: n - d, 1] * g_r + seg[: n - d, 0] * (g_r * 0.35)
    sos = butter(2, damp_hz, btype="lowpass", fs=SR, output="sos")
    wet = sosfilt(sos, wet, axis=0).astype(np.float32)
    return seg + wet


def raised_cosine_env(n: int, fade_in_s: float, fade_out_s: float) -> np.ndarray:
    env = np.ones(n, dtype=np.float32)
    ni = min(n // 2, int(round(fade_in_s * SR)))
    no = min(n // 2, int(round(fade_out_s * SR)))
    if ni > 0:
        t = np.linspace(0.0, math.pi, ni, dtype=np.float32)
        env[:ni] *= 0.5 * (1.0 - np.cos(t))
    if no > 0:
        t = np.linspace(0.0, math.pi, no, dtype=np.float32)
        env[-no:] *= 0.5 * (1.0 + np.cos(t))
    return env


def place_clip(
    canvas: np.ndarray,
    wav_name: str,
    src_t0: float,
    dur_s: float,
    dst_t0: float,
    target_db: float = -15.0,
    fade_in: float = 0.12,
    fade_out: float = 0.18,
    hp_hz: float = 34.0,
    lp_hz: float = 0.0,
    low_boost_db: float = 0.0,
    space: str = "open",
    gain_curve=None,
    label: str = "",
):
    src = load_wav(wav_name)
    i0 = int(round(src_t0 * SR))
    n = min(int(round(dur_s * SR)), len(src) - i0)
    seg = src[i0 : i0 + n].copy()

    seg = normalize_rms(seg, target_dbfs=target_db)
    seg = apply_eq(seg, hp_hz=hp_hz, lp_hz=lp_hz, low_boost_db=low_boost_db)
    seg = add_room_reflections(seg, space=space)

    env = raised_cosine_env(len(seg), fade_in, fade_out)
    if gain_curve is not None:
        t_rel = np.linspace(0.0, dur_s, len(seg), dtype=np.float32)
        env = env * gain_curve(t_rel).astype(np.float32)
    seg *= env[:, None]

    d0 = int(round(dst_t0 * SR))
    d1 = d0 + len(seg)
    s0 = 0
    if d0 < 0:
        s0 = -d0
        d0 = 0
    if d1 > N_SAMPLES:
        seg = seg[: N_SAMPLES - d0 + s0]
        d1 = N_SAMPLES
    if d0 < d1:
        canvas[d0:d1] += seg[s0 : s0 + (d1 - d0)]
        print(f"  [CUE] {dst_t0:5.2f}s -> {dst_t0 + dur_s:5.2f}s | {wav_name:22s} [{src_t0:6.2f}..{src_t0+dur_s:6.2f}s] | {target_db:5.1f} dB | {label}")


def soft_limit_master(x: np.ndarray, ceiling_db: float = -1.0) -> np.ndarray:
    sos_hp = butter(2, 28.0, btype="highpass", fs=SR, output="sos")
    y = sosfiltfilt(sos_hp, x.astype(np.float64), axis=0)
    active = y[np.abs(y).max(axis=1) > 0.015]
    if len(active) > 0:
        cur_rms_db = 20.0 * math.log10(float(np.sqrt(np.mean(active ** 2) + 1e-12)))
        y *= db_to_lin(-14.6 - cur_rms_db)
    ceil = db_to_lin(ceiling_db)
    knee = 0.72 * ceil
    mag = np.abs(y)
    over = mag > knee
    if np.any(over):
        excess = (mag[over] - knee) / (ceil - knee)
        y[over] = np.sign(y[over]) * (knee + (ceil - knee) * np.tanh(excess))
    return np.clip(y, -ceil, ceil).astype(np.float32)


def build_real_v8_soundtrack():
    print("=" * 88)
    print("ASSEMBLING v3.7 MOTION-MATCHED REAL-RECORDED V8 SOUNDTRACK (TRUE STARTUP + CONTINUOUS CHASE!)")
    print("=" * 88)
    mix = np.zeros((N_SAMPLES, 2), dtype=np.float32)

    # -------------------------------------------------------------------------
    # ACT I: PIT HANGAR — TRUE COLD-START -> IDLE -> WIREFRAME SILENCE -> REV -> ROLLING LAUNCH
    # -------------------------------------------------------------------------
    # B00-B01 (0.22 - 4.48s): UNMISTAKABLE V8 STARTER CRANK (0.22-0.95s) -> EXPLOSIVE COLD-START BARK @ 0.97s
    # RIGHT ON HEADLIGHT IGNITION (u=0.42 -> 0.96s) -> CONTINUOUS DEEP PARKED IDLE THROUGH B01!
    # corvette_c7_arm: starter crank 11.75..12.48s, ignition bark 12.50s, steady idle 13.3..16.0s!
    def startup_env(t_rel):
        # Lift quiet mechanical starter crank (+8 dB) so cranking is crystal clear right before ignition bark!
        # Keep ignition bark full punch (0.72..1.65s), then tuck parked idle gently during B01 headlight dive!
        g = np.ones_like(t_rel)
        crank = t_rel < 0.72
        g[crank] = 2.45
        idle_zone = t_rel > 1.85
        g[idle_zone] = 0.85 - 0.30 * np.clip((t_rel[idle_zone] - 1.85) / 1.5, 0.0, 1.0)
        return g

    place_clip(
        mix, "corvette_c7_arm.wav", src_t0=11.75, dur_s=4.26, dst_t0=0.22,
        target_db=-14.2, fade_in=0.05, fade_out=0.30,
        hp_hz=32.0, lp_hz=9500.0, low_boost_db=2.2, space="hangar",
        gain_curve=startup_env,
        label="B00-B01 True V8 Starter Crank -> Cold-Start Bark @ 0.97s (DRL ON!) -> Parked Idle",
    )

    # B02 (4.44 - 6.59s): Wireframe CAD Laser Scan -> 100% SILENT (4.48 - 6.26s)!
    place_clip(
        mix, "corvette_c7_arm.wav", src_t0=15.80, dur_s=0.45, dst_t0=6.24,
        target_db=-20.5, fade_in=0.28, fade_out=0.10,
        hp_hz=34.0, lp_hz=3200.0, low_boost_db=1.5, space="hangar",
        label="B02 End: Wireframe Solidifies -> Idle Returns",
    )

    # B03a (6.59 - 7.67s): Parked (0 m/s), macro whip RIGHT ONTO TITANIUM SIDE EXHAUST -> 1 crisp parked throttle blip!
    place_clip(
        mix, "corvette_c7_arm.wav", src_t0=17.42, dur_s=1.22, dst_t0=6.55,
        target_db=-12.8, fade_in=0.05, fade_out=0.22,
        hp_hz=34.0, lp_hz=11000.0, low_boost_db=2.5, space="hangar",
        label="B03a Side-Exhaust Macro (Parked 0 m/s): Crisp Close-Mic Exhaust Rev!",
    )

    # B03b - B04 (7.67 - 10.95s): Front Wheel Starts Spinning (0 -> 16 m/s) -> Slow Rolling Forward (6 m/s)
    # Continuous low-gear rolling acceleration load building smoothly straight into Drop 1 (ZERO neutral parking-lot rev!)
    place_clip(
        mix, "mclaren_720s.wav", src_t0=31.15, dur_s=3.45, dst_t0=7.60,
        target_db=-16.5, fade_in=0.22, fade_out=0.24,
        hp_hz=34.0, lp_hz=6200.0, low_boost_db=2.2, space="hangar",
        gain_curve=lambda t: 0.72 + 0.50 * np.clip(t / 3.45, 0.0, 1.0) ** 1.4,
        label="B03b-B04 Wheels Roll & Pull Away -> Low-Gear Building Acceleration Into Drop 1!",
    )

    # -------------------------------------------------------------------------
    # ACT II: TOKYO WANGAN C1 RAINY NIGHT EXPRESSWAY (B05 - B11, CONTINUOUS 280 km/h CHASE!)
    # ONE SINGLE UNBROKEN 15.22-SECOND CONTINUOUS 4.0L TWIN-TURBO V8 FULL-THROTTLE RUN!!
    # ZERO roadside Doppler fade-outs! ZERO stationary rev blips!
    # -------------------------------------------------------------------------
    def wangan_chase_perspective(t_rel):
        """
        Smooth camera-proximity gain sculpting over the unbroken 15.22s chase run (dst 10.85..26.07s):
          - B05 (0.0..2.2s, Drop 1 launch): full punch 1.08
          - B06 (2.2..4.4s, 22cm low side-exhaust whip): close-mic boost 1.18
          - B07 (4.4..6.5s, high crane roll): wider exterior pullback 0.82
          - B08 (6.5..8.7s, triptych): tight punch 1.02
          - B09 (8.7..10.8s, rear orbit): building 1.06
          - B10 (10.8..13.0s, diving RIGHT behind twin titanium tailpipes!): peak proximity 1.24
          - B11 (13.0..15.2s, 90-deg bird's-eye top-down): overhead highway howl 0.80
        """
        knots_t = np.array([0.0, 1.5, 2.5, 4.1, 4.7, 6.2, 6.8, 8.5, 9.2, 10.8, 12.2, 13.1, 13.6, 15.22], dtype=np.float32)
        knots_g = np.array([1.08, 1.08, 1.18, 1.16, 0.82, 0.84, 1.02, 1.02, 1.04, 1.18, 1.24, 1.05, 0.80, 0.78], dtype=np.float32)
        return np.interp(t_rel, knots_t, knots_g)

    place_clip(
        mix, "mclaren_720s.wav", src_t0=34.50, dur_s=15.22, dst_t0=10.85,
        target_db=-13.0, fade_in=0.14, fade_out=0.14,
        hp_hz=32.0, lp_hz=11800.0, low_boost_db=2.2, space="viaduct",
        gain_curve=wangan_chase_perspective,
        label="B05-B11 UNBROKEN 15.2s Continuous 280 km/h WOT Multi-Gear V8 Chase Run!",
    )

    # -------------------------------------------------------------------------
    # ACT III: EXPLODED CAD SILENCE -> CONTINUOUS HIGH-SPEED PAVILION/BRIDGE -> REAL BRAKING STOP -> KEY-OFF!
    # -------------------------------------------------------------------------
    # B12 (25.99 - 28.15s): Zero-G 143-Part Exploded CAD -> 100% SILENT (26.07 - 27.80s)!
    # Last 0.35s as all 143 pieces slam violently together -> throttle catch straight into Drop 2!
    place_clip(
        mix, "mclaren_720s.wav", src_t0=56.10, dur_s=0.45, dst_t0=27.80,
        target_db=-14.2, fade_in=0.08, fade_out=0.14,
        hp_hz=36.0, lp_hz=10000.0, low_boost_db=1.8, space="hangar",
        gain_curve=lambda t: 0.55 + 0.65 * (t / 0.45),
        label="B12 End (27.80s): 143 Parts Slam Together -> Engine Catch Into Drop 2!",
    )

    # B13 - B15 (28.15 - 34.61s): DROP 2 Sunlit Pavilion -> Golden Sunset Bridge (52 m/s CONTINUOUS FULL-THROTTLE!)
    # ONE unbroken 6.65s continuous on-track 4.0L V8 full-throttle multi-gear scream!
    place_clip(
        mix, "mclaren_720s.wav", src_t0=56.55, dur_s=6.65, dst_t0=28.10,
        target_db=-12.8, fade_in=0.12, fade_out=0.25,
        hp_hz=34.0, lp_hz=11800.0, low_boost_db=2.0, space="pavilion",
        label="B13-B15 DROP 2 Continuous 6.65s High-Speed WOT V8 Pull (Pavilion -> Sunset Bridge!)",
    )

    # B16 (34.61 - 36.77s): Golden Sunset Bridge — GLOWING RED-HOT BRAKE ROTORS WHILE MOVING AT HIGH SPEED!
    # Real on-track HIGH-SPEED braking downshift rev-matches (ZERO stationary neutral revving!)
    place_clip(
        mix, "mclaren_720s.wav", src_t0=102.45, dur_s=2.45, dst_t0=34.50,
        target_db=-13.2, fade_in=0.22, fade_out=0.25,
        hp_hz=34.0, lp_hz=11500.0, low_boost_db=2.2, space="open",
        label="B16 Glowing Rotors (Moving!): Real High-Speed On-Track Braking Downshift Rev-Match!",
    )

    # B17 (36.77 - 38.92s): Dual Split-Screen Sunset Broadside x Twilight Rear Chase (52 m/s FULL-THROTTLE!)
    place_clip(
        mix, "mclaren_720s.wav", src_t0=97.60, dur_s=2.48, dst_t0=36.68,
        target_db=-12.8, fade_in=0.22, fade_out=0.26,
        hp_hz=34.0, lp_hz=11800.0, low_boost_db=2.2, space="open",
        label="B17 Dual Split-Screen: Continuous Top-Gear 280 km/h Twilight V8 Scream!",
    )

    # B18 - B19a (38.92 - 41.725s): HEAVY MOLTEN-ROTOR BRAKING 52 m/s -> COMPLETE STOP @ 41.725s!
    # Real high-speed on-track deceleration downshifts winding RPM smoothly down to 0 km/h!
    place_clip(
        mix, "mclaren_720s.wav", src_t0=105.35, dur_s=3.00, dst_t0=38.88,
        target_db=-13.6, fade_in=0.22, fade_out=0.40,
        hp_hz=34.0, lp_hz=10500.0, low_boost_db=2.2, space="open",
        gain_curve=lambda t: 1.05 * ((1.0 - 0.62 * np.clip(t / 3.00, 0.0, 1.0)) ** 0.85),
        label="B18-B19a Molten-Rotor Heavy Braking (52->0 m/s): High-Speed Downshifts Winding Down!",
    )
    # Subtle real exhaust deceleration overrun burble underneath heavy braking (tucked -7 dB)
    place_clip(
        mix, "aston_vantage_fi.wav", src_t0=144.80, dur_s=2.65, dst_t0=39.10,
        target_db=-20.5, fade_in=0.25, fade_out=0.45,
        hp_hz=42.0, lp_hz=7200.0, low_boost_db=1.5, space="open",
        gain_curve=lambda t: 1.0 - 0.55 * (t / 2.65),
        label="B18-B19a Subtle Overrun Pop-Burble Layer During Heavy Braking",
    )

    # B19b - B20 (41.725 - 44.95s): COMPLETE STOP @ 41.725s -> CALM DEEP IDLE -> REAL V8 ENGINE KEY-OFF @ 44.30s!
    # corvette_c7_arm [32.75..36.05s]: calm idle 32.75..35.35s, real mechanical engine shutoff at 35.40s -> dst 44.30s!
    place_clip(
        mix, "corvette_c7_arm.wav", src_t0=32.75, dur_s=3.25, dst_t0=41.65,
        target_db=-19.5, fade_in=0.40, fade_out=0.25,
        hp_hz=32.0, lp_hz=3400.0, low_boost_db=2.0, space="hangar",
        label="B19b-B20 Full Stop @ 41.72s -> Calm Deep V8 Idle -> Real Key-Off Engine Shutdown @ 44.30s!",
    )

    master = soft_limit_master(mix, ceiling_db=-1.0)

    OUT_WAV.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(np.round(master * 32767.0), -32768, 32767).astype(np.int16)
    with wave.open(str(OUT_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    subprocess.run(
        [
            str(FFMPEG_EXE), "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(OUT_WAV), "-ar", str(SR), "-ac", "2", "-b:a", "320k", str(OUT_MP3),
        ],
        check=True,
    )

    pk_db = 20.0 * math.log10(float(np.max(np.abs(master)) + 1e-12))
    rms_db = 20.0 * math.log10(float(np.sqrt(np.mean(master ** 2) + 1e-12)))
    print("=" * 88)
    print(f"[OK] WAV : {OUT_WAV} ({OUT_WAV.stat().st_size / (1024*1024):.2f} MB)")
    print(f"[OK] MP3 : {OUT_MP3} ({OUT_MP3.stat().st_size / (1024*1024):.2f} MB)")
    print(f"[OK] Peak: {pk_db:.2f} dBFS | Integrated RMS: {rms_db:.2f} dBFS | Duration: {DUR:.3f} s")
    print("=" * 88)


if __name__ == "__main__":
    build_real_v8_soundtrack()

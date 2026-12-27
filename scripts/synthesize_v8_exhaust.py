"""
Physically Modeled 4.0L Cross-Plane Twin-Turbo V8 GT3 Exhaust Soundscape Synthesizer
for Aether GT-V8 (45.000s @ 48kHz Stereo, synced 1:1 to Director's Cut v3.5 21-Bar Beat Grid!).

Acoustic Architecture (Inspired by Toyota GR GT3 / Mercedes-AMG GT3 4.0L Cross-Plane V8):
  1. True 90-deg Cross-Plane Dual-Bank Firing Order (1-8-4-3-6-5-7-2):
       - Left Bank  firing angles: [0, 90, 360, 630] deg (uneven 90-270-270-90 intervals!)
       - Right Bank firing angles: [180, 270, 450, 540] deg
     Combined with per-cylinder runner phase offsets & stochastic cycle-to-cycle jitter
     (+-1.6 deg timing, +-11% combustion energy) -> authentic lumpy, chest-thumping V8 rumble!
  2. Asymmetric Combustion Blowdown Pulses + Exhaust-Modulated Turbulent Gas Jet Noise
     (real exhaust is ~35% pulsed supersonic gas flow, eliminating synthetic "oscillator buzz"!).
  3. Resonant Twin-Turbo + Titanium Side-Exit Exhaust Pipe Filter Bank:
       - Deep sub-chest resonance (62-135 Hz)
       - Muscular throaty midrange bark (210-580 Hz)
       - Load-gated titanium snarl (850-1900 Hz)
       - Hot-V turbine acoustic dampening roll-off above 3.0 kHz (smooth, powerful, zero harshness!)
  4. Full 45s Motorsport Performance Choreography:
       - B00: Starter crank -> explosive cold-start ignition bark -> deep 820 RPM lopey idle
       - B01-B03: Menacing idle -> double stationary rev blips over side-exhaust close-up + crackles
       - B04: Launch Control 2-Step anti-lag RPM build into Drop 1
       - B05-B11: 280 km/h Tokyo Wangan WOT Gears 2->6 with 48ms sequential ignition-cut upshift pops
       - B12: Filtered sub-bass CAD break -> explosive B13 Drop 2 re-engagement
       - B13-B17: Pavilion concrete roar -> Coastal Bridge top-gear scream + subtle turbo spool/flutter
       - B18-B19: 3 rapid paddle downshift rev-match blips (6->5->4->3) + aggressive overrun pops & bangs
       - B20: Deep idle settling smoothly into the final fade-out!
"""

import math
import os
import subprocess
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
OUT_DIR = PROJECT_DIR / "web" / "audio"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SR = 48000
DUR = 45.000
N = int(round(DUR * SR))

BPM = 111.3571
BEAT = 60.0 / BPM      # 0.538807 s
BAR = 4.0 * BEAT       # 2.155228 s
T_BAR0 = 0.1290


def bt(b: float) -> float:
    return T_BAR0 + b * BAR


def smoothstep(x):
    u = np.clip(x, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def build_telemetry_curves():
    """
    Constructs smooth, motorsport-authentic 45s RPM(t), Throttle(t), Boost(t),
    IgnitionCut(t), UpshiftPop events, DownshiftBlip events, OverrunCrackle density,
    and RoomMix (hangar/tunnel/open) arrays strictly synced to the 21-bar timeline.
    """
    t = np.arange(N, dtype=np.float64) / SR
    rpm = np.full(N, 820.0, dtype=np.float64)
    throttle = np.full(N, 0.10, dtype=np.float64)
    master_env = np.ones(N, dtype=np.float64)
    crackle_prob = np.zeros(N, dtype=np.float64)
    room_wet = np.full(N, 0.28, dtype=np.float64)

    # List of (t_sec, intensity, kind) for upshift bangs / backfire pops / starter
    pop_events = []

    def set_seg(t0, t1, r0, r1, th0, th1, curve="smooth"):
        i0 = max(0, int(t0 * SR))
        i1 = min(N, int(t1 * SR))
        if i1 <= i0:
            return
        u = np.linspace(0.0, 1.0, i1 - i0)
        if curve == "smooth":
            w = smoothstep(u)
        elif curve == "accel":
            w = u ** 0.78  # Strong low-end V8 torque pull!
        elif curve == "exp_decay":
            w = 1.0 - np.exp(-4.2 * u)
        else:
            w = u
        rpm[i0:i1] = r0 + (r1 - r0) * w
        throttle[i0:i1] = th0 + (th1 - th0) * w

    # --- ACT I: PIT HANGAR (B00 - B04) ---
    # Silence / fuel-pump tension before starter crank at t=0.68s
    i_crank0 = int(0.68 * SR)
    i_ign = int(1.02 * SR)
    master_env[:i_crank0] = 0.0
    rpm[:i_ign] = 280.0
    throttle[:i_ign] = 0.0

    # Explosive cold-start ignition flare (t=1.02s -> 1.24s -> settles to deep 820 RPM idle!)
    set_seg(1.02, 1.26, 900.0, 2950.0, 0.75, 0.85, "accel")
    set_seg(1.26, 2.35, 2950.0, 840.0, 0.25, 0.10, "exp_decay")
    pop_events.append((1.03, 0.85, "ignition"))
    room_wet[:int(bt(5.0) * SR)] = 0.44  # Cavernous concrete GT3 pit hangar!

    # B01 (2.28s - 4.44s): Menacing idle -> quick subtle warning blip into Headlight Iris Dive
    set_seg(bt(1.0), bt(1.52), 840.0, 870.0, 0.11, 0.13, "linear")
    set_seg(bt(1.52), bt(1.74), 870.0, 3900.0, 0.72, 0.82, "accel")
    set_seg(bt(1.74), bt(2.05), 3900.0, 960.0, 0.06, 0.10, "exp_decay")
    crackle_prob[int(bt(1.76) * SR):int(bt(2.05) * SR)] = 0.45

    # B02 (4.44s - 6.59s): Deep muscular idle rumble during Cyan Wireframe Laser Scan
    set_seg(bt(2.05), bt(3.0), 920.0, 1020.0, 0.12, 0.16, "smooth")

    # B03 (6.59s - 8.75s): Exhaust -> Wheel Whip! Aggressive Double Stationary Rev Blip!
    set_seg(bt(3.00), bt(3.26), 1020.0, 4850.0, 0.88, 0.96, "accel")
    set_seg(bt(3.26), bt(3.52), 4850.0, 1750.0, 0.04, 0.08, "exp_decay")
    crackle_prob[int(bt(3.28) * SR):int(bt(3.54) * SR)] = 0.92
    pop_events.append((bt(3.31), 0.78, "overrun"))
    pop_events.append((bt(3.41), 0.62, "overrun"))

    set_seg(bt(3.52), bt(3.80), 1750.0, 5650.0, 0.94, 1.00, "accel")
    set_seg(bt(3.80), bt(4.02), 5650.0, 2400.0, 0.05, 0.12, "exp_decay")
    crackle_prob[int(bt(3.82) * SR):int(bt(4.02) * SR)] = 0.85
    pop_events.append((bt(3.85), 0.82, "overrun"))

    # B04 (8.75s - 10.90s): Vertigo Dolly-Zoom — Launch Control 2-Step Build!
    set_seg(bt(4.02), bt(4.55), 2400.0, 3850.0, 0.55, 0.82, "smooth")
    set_seg(bt(4.55), bt(4.98), 3850.0, 4050.0, 0.85, 0.92, "linear")
    # 2-Step anti-lag rhythmic bass pulses on the final 2 beats before Drop 1!
    for k in range(10):
        tp = bt(4.52) + k * 0.095
        if tp < bt(4.97):
            pop_events.append((tp, 0.56 + 0.03 * k, "antilag"))

    # --- ACT II: TOKYO WANGAN C1 RAIN VIADUCT (B05 - B11, 280 km/h Deep 4.0L Cross-Plane V8 WOT!) ---
    i_w0, i_w1 = int(bt(5.0) * SR), int(bt(12.0) * SR)
    room_wet[i_w0:i_w1] = 0.34  # Concrete expressway retaining-wall acoustic slap-back!

    # Gear 2 Launch Pull (B05: 5.0 -> 6.0) — deep baritone cross-plane V8 torque band (2900 -> 6150 RPM)!
    set_seg(bt(5.00), bt(5.98), 2950.0, 6150.0, 1.00, 1.00, "accel")
    pop_events.append((bt(5.00), 1.00, "launch"))
    # Upshift 2 -> 3 right on B06 downbeat!
    pop_events.append((bt(6.00), 0.98, "upshift"))
    set_seg(bt(6.00), bt(7.00), 4150.0, 6350.0, 0.98, 1.00, "accel")
    # Upshift 3 -> 4 right on B07 downbeat!
    pop_events.append((bt(7.00), 0.96, "upshift"))
    set_seg(bt(7.00), bt(8.25), 4350.0, 6250.0, 0.96, 1.00, "accel")
    # B08 Triptych beat-synced upshift 4 -> 5 on Beat 4 Fuse!
    set_seg(bt(8.25), bt(8.74), 6250.0, 6450.0, 0.92, 0.98, "linear")
    pop_events.append((bt(8.75), 0.96, "upshift"))
    set_seg(bt(8.75), bt(10.00), 4500.0, 6200.0, 0.96, 1.00, "accel")
    # Upshift 5 -> 6 on B10 Dive!
    pop_events.append((bt(10.00), 0.95, "upshift"))
    set_seg(bt(10.00), bt(11.00), 4650.0, 6450.0, 0.98, 1.00, "accel")
    # B11 Top-Down 90-deg Spin: deep 6th gear sustained thunder + quick lift at end into Break 2!
    set_seg(bt(11.00), bt(11.78), 5550.0, 6150.0, 0.92, 0.95, "smooth")
    set_seg(bt(11.78), bt(12.00), 6150.0, 3200.0, 0.08, 0.05, "exp_decay")
    crackle_prob[int(bt(11.80) * SR):int(bt(12.00) * SR)] = 0.85
    pop_events.append((bt(11.84), 0.74, "overrun"))

    # --- ACT III: BREAK 2 EXPLODED CAD (B12) ---
    i_b12a, i_b12b = int(bt(12.00) * SR), int(bt(13.00) * SR)
    set_seg(bt(12.00), bt(12.82), 1650.0, 1100.0, 0.14, 0.10, "smooth")
    set_seg(bt(12.82), bt(13.00), 1100.0, 3750.0, 0.55, 0.96, "accel")
    u12 = np.linspace(0.0, 1.0, i_b12b - i_b12a)
    master_env[i_b12a:i_b12b] = 1.0 - 0.74 * np.sin(np.pi * np.clip(u12 / 0.88, 0.0, 1.0)) ** 0.7
    room_wet[i_b12a:i_b12b] = 0.50

    # --- DROP 2: SUNLIT ARCHITECTURAL PAVILION (B13 - B14) ---
    i_p0, i_p1 = int(bt(13.0) * SR), int(bt(15.0) * SR)
    room_wet[i_p0:i_p1] = 0.36  # Warm concrete & reflecting-pool courtyard reverb!
    pop_events.append((bt(13.00), 0.98, "launch"))
    set_seg(bt(13.00), bt(14.12), 3450.0, 6050.0, 0.98, 1.00, "accel")
    pop_events.append((bt(14.12), 0.94, "upshift"))
    set_seg(bt(14.12), bt(15.00), 4100.0, 5950.0, 0.94, 0.98, "accel")

    # --- SUNSET -> TWILIGHT COASTAL SUSPENSION BRIDGE (B15 - B19) ---
    i_br0, i_br1 = int(bt(15.0) * SR), int(bt(20.0) * SR)
    room_wet[i_br0:i_br1] = 0.16  # Wide open coastal air!

    # B15 Staccato Burst + B16 Hot-Rotor Match-Cut + B17 Dual Split: Deep 4th -> 5th -> 6th V8 Pull!
    pop_events.append((bt(15.00), 0.96, "upshift"))
    set_seg(bt(15.00), bt(16.00), 4250.0, 6250.0, 0.98, 1.00, "accel")
    pop_events.append((bt(16.00), 0.94, "upshift"))
    set_seg(bt(16.00), bt(17.00), 4450.0, 6400.0, 0.98, 1.00, "accel")
    pop_events.append((bt(17.00), 0.98, "upshift"))
    set_seg(bt(17.00), bt(18.00), 4700.0, 6550.0, 1.00, 1.00, "accel")

    # B18 - B19: Molten-Rotor Heavy Braking -> 3 Ferocious Sequential Downshift Rev-Match Blips + Overrun Crackles!
    set_seg(bt(18.00), bt(18.28), 6550.0, 4400.0, 0.04, 0.04, "exp_decay")
    # Downshift 6 -> 5 blip!
    set_seg(bt(18.28), bt(18.40), 4400.0, 5750.0, 0.94, 0.94, "accel")
    set_seg(bt(18.40), bt(18.76), 5750.0, 3550.0, 0.04, 0.04, "exp_decay")
    # Downshift 5 -> 4 blip!
    set_seg(bt(18.76), bt(18.88), 3550.0, 5050.0, 0.92, 0.92, "accel")
    set_seg(bt(18.88), bt(19.22), 5050.0, 2650.0, 0.04, 0.04, "exp_decay")
    # Downshift 4 -> 3 blip!
    set_seg(bt(19.22), bt(19.34), 2650.0, 4200.0, 0.88, 0.88, "accel")
    set_seg(bt(19.34), bt(20.00), 4200.0, 880.0, 0.04, 0.10, "exp_decay")

    # Rich cascading overrun exhaust crackles & pops during molten braking!
    crackle_prob[int(bt(18.04) * SR):int(bt(19.72) * SR)] = 0.95
    for tp_b, inten in [
        (18.06, 0.78), (18.43, 0.86), (18.54, 0.65),
        (18.91, 0.84), (19.04, 0.62), (19.37, 0.76), (19.50, 0.56),
    ]:
        pop_events.append((bt(tp_b), inten, "overrun"))

    # --- B20: HANGAR LIGHTS-OUT FINALE ---
    room_wet[int(bt(20.0) * SR):] = 0.44
    set_seg(bt(20.00), DUR, 900.0, 800.0, 0.11, 0.08, "smooth")

    # Smooth fade-out matching exact user MP3 ending (43.2s -> 45.0s)
    i_f0 = int((DUR - 2.2) * SR)
    master_env[i_f0:] *= (1.0 - smoothstep(np.linspace(0.0, 1.0, N - i_f0)))

    # Add subtle organic engine idle lope / RPM micro-fluctuation (+-18 RPM at idle!)
    idle_weight = np.clip((1600.0 - rpm) / 800.0, 0.0, 1.0)
    rpm += idle_weight * (22.0 * np.sin(2.0 * np.pi * 4.7 * t) + 14.0 * np.sin(2.0 * np.pi * 7.3 * t + 1.1))

    # Build ignition-cut mute envelope (48ms brief dip right before each upshift pop -> iconic sequential gearbox bark!)
    ign_gate = np.ones(N, dtype=np.float64)
    for tp, inten, kind in pop_events:
        if kind == "upshift":
            i0 = max(0, int((tp - 0.046) * SR))
            i1 = min(N, int(tp * SR))
            if i1 > i0:
                ign_gate[i0:i1] = 0.12
        elif kind == "antilag":
            i0 = max(0, int((tp - 0.022) * SR))
            i1 = min(N, int(tp * SR))
            if i1 > i0:
                ign_gate[i0:i1] = 0.28

    # Smooth throttle slightly to avoid zipper noise
    b_lp, a_lp = signal.butter(2, 18.0 / (0.5 * SR), btype="low")
    throttle = np.clip(signal.filtfilt(b_lp, a_lp, throttle), 0.0, 1.0)
    ign_gate = signal.filtfilt(b_lp, a_lp, ign_gate)

    return t, rpm, throttle, master_env, ign_gate, crackle_prob, room_wet, pop_events


def synthesize_crossplane_v8_bank(theta_deg: np.ndarray, rpm: np.ndarray, throttle: np.ndarray, firing_angles: list, rng: np.random.Generator):
    """
    Generates an authentic asymmetric 90-deg cross-plane V8 cylinder bank exhaust pressure train.
    Each cylinder firing triggers a shaped physical pressure blowdown pulse with natural cycle-to-cycle
    timing & pressure variance plus per-runner acoustic dispersion!
    """
    out = np.zeros(N, dtype=np.float64)
    # Track cumulative 720-deg four-stroke cycle crossings for each cylinder in this bank
    # Distinct runner acoustic weights make individual cylinders subtly unique (just like real unequal headers!)
    runner_gains = [1.06, 0.94, 1.03, 0.97]
    runner_widths = [1.00, 1.08, 0.95, 1.05]

    for c_idx, ang_deg in enumerate(firing_angles):
        # Find exact sample indices where (theta_deg - ang_deg) crosses multiples of 720 deg
        shifted = (theta_deg - ang_deg) / 720.0
        cycles = np.floor(shifted)
        cross_idx = np.flatnonzero(np.diff(cycles) > 0) + 1
        if len(cross_idx) == 0:
            continue

        # Organic combustion variance (+-18% pressure, +-10 samples jitter -> raw gravelly mechanical thunder, ZERO organ buzz!)
        jitter_amp = rng.uniform(0.80, 1.20, size=len(cross_idx)) * runner_gains[c_idx]
        jitter_samp = rng.integers(-11, 12, size=len(cross_idx))
        fire_idx = np.clip(cross_idx + jitter_samp, 0, N - 1)

        for k_idx, s_pos in enumerate(fire_idx):
            r_loc = rpm[s_pos]
            th_loc = throttle[s_pos]
            amp = jitter_amp[k_idx] * (0.58 + 0.65 * th_loc) * (0.78 + 0.30 * min(1.0, r_loc / 5200.0))

            # Broader, deeper exhaust pulse duration (11.5ms at idle -> 5.4ms at 6500 RPM) for massive bass weight!
            dur_ms = (11.5 - 6.0 * min(1.0, max(0.0, (r_loc - 800.0) / 5800.0))) * runner_widths[c_idx]
            plen = max(64, int(dur_ms * SR / 1000.0))
            end_pos = min(N, s_pos + plen)
            m = end_pos - s_pos
            if m <= 8:
                continue

            u = np.linspace(0.0, 1.0, m, dtype=np.float64)
            # Raw jagged exhaust blowdown impulse: fast shock front + heavy low-frequency surge + irregular micro-roughness!
            sharp = 1.4 + 2.2 * th_loc
            attack = 1.0 - np.exp(-u * (14.0 * sharp))
            decay = np.exp(-u * 3.8)
            wave = (
                1.10 * np.sin(np.pi * (u ** 0.62))
                - 0.52 * np.sin(1.85 * np.pi * u) * np.exp(-u * 1.9)
                + (0.34 * th_loc) * np.sin(3.1 * np.pi * u) * np.exp(-u * 2.8)
            )
            out[s_pos:end_pos] += amp * attack * decay * wave

    return out


def add_starter_crank(left: np.ndarray, right: np.ndarray, rng: np.random.Generator):
    """Synthesizes an authentic high-torque V8 starter motor + 4 compression strokes (0.68s -> 1.02s)."""
    t0 = 0.68
    for k in range(4):
        tk = t0 + k * 0.082
        i0 = int(tk * SR)
        plen = int(0.075 * SR)
        u = np.linspace(0.0, 1.0, plen)
        env = np.sin(np.pi * u) ** 1.4
        # Mechanical starter gear whine (~260 Hz) + heavy compression chug (~58 Hz)
        chug = 0.42 * np.sin(2.0 * np.pi * 58.0 * u * 0.075) + 0.16 * np.sin(2.0 * np.pi * 245.0 * u * 0.075)
        grit = rng.normal(0, 0.08, plen)
        sig = (chug + grit) * env * 0.55
        left[i0:i0 + plen] += sig
        right[i0:i0 + plen] += sig * 0.96


def add_exhaust_pops_and_crackles(left: np.ndarray, right: np.ndarray, pop_events: list, crackle_prob: np.ndarray, rng: np.random.Generator):
    """Adds concussive sequential upshift bangs, launch barks, anti-lag pulses, and overrun exhaust crackles."""
    # 1. Explicit choreographed upshift / launch / ignition / overrun bangs
    for tp, inten, kind in pop_events:
        i0 = int(tp * SR)
        if i0 < 0 or i0 >= N - 4000:
            continue
        if kind in ("upshift", "launch", "ignition"):
            plen = int(0.145 * SR)
            u = np.linspace(0.0, 1.0, plen)
            # Concussive chest-thumping exhaust detonation (78 Hz sub-punch + mid-bark + filtered noise burst!)
            sub_thump = np.sin(2.0 * np.pi * (95.0 - 42.0 * u) * (u * 0.145)) * np.exp(-u * 13.0)
            crack_noise = rng.normal(0, 1.0, plen) * np.exp(-u * 26.0)
            b_bp, a_bp = signal.butter(2, [180.0 / (0.5 * SR), 1950.0 / (0.5 * SR)], btype="band")
            crack_noise = signal.lfilter(b_bp, a_bp, crack_noise)
            bang = inten * (1.25 * sub_thump + 1.15 * crack_noise)
            # Slight stereo bank arrival asymmetry (1.2ms) for live outdoor width
            left[i0:i0 + plen] += bang
            d_s = 56
            right[i0 + d_s:i0 + d_s + plen] += bang * 0.94
        elif kind in ("overrun", "antilag"):
            plen = int(0.085 * SR)
            u = np.linspace(0.0, 1.0, plen)
            thump = np.sin(2.0 * np.pi * (120.0 - 50.0 * u) * (u * 0.085)) * np.exp(-u * 18.0)
            snap = rng.normal(0, 1.0, plen) * np.exp(-u * 38.0)
            b_bp, a_bp = signal.butter(2, [240.0 / (0.5 * SR), 2200.0 / (0.5 * SR)], btype="band")
            snap = signal.lfilter(b_bp, a_bp, snap)
            pop = inten * (0.72 * thump + 0.95 * snap)
            pan = rng.uniform(0.65, 1.0)
            left[i0:i0 + plen] += pop * pan
            right[i0:i0 + plen] += pop * (1.65 - pan)

    # 2. Stochastic gravelly exhaust overrun crackles on deceleration lift-offs!
    step = int(0.032 * SR)  # Check every 32ms
    b_cr, a_cr = signal.butter(2, [220.0 / (0.5 * SR), 2100.0 / (0.5 * SR)], btype="band")
    for idx in range(0, N - 3000, step):
        p = crackle_prob[idx]
        if p > 0.05 and rng.random() < (p * 0.58):
            offset = rng.integers(0, step)
            s0 = min(N - 2500, idx + offset)
            plen = int(rng.uniform(0.025, 0.055) * SR)
            u = np.linspace(0.0, 1.0, plen)
            burst = signal.lfilter(b_cr, a_cr, rng.normal(0, 1.0, plen)) * np.exp(-u * rng.uniform(22.0, 40.0))
            thud = np.sin(2.0 * np.pi * rng.uniform(85.0, 130.0) * (u * plen / SR)) * np.exp(-u * 16.0)
            lvl = rng.uniform(0.28, 0.72) * p
            sig = lvl * (0.55 * thud + 0.85 * burst)
            if rng.random() < 0.5:
                left[s0:s0 + plen] += sig
                right[s0:s0 + plen] += sig * 0.65
            else:
                right[s0:s0 + plen] += sig
                left[s0:s0 + plen] += sig * 0.65


def shape_gt3_exhaust_tone(raw_bank: np.ndarray, throttle: np.ndarray, rpm: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """
    Passes raw cross-plane pulse train through a physical GT3 exhaust pipe & hot-V turbo acoustic resonator,
    adds combustion-modulated turbulent exhaust gas roar, and applies warm multi-band tube/air saturation.
    """
    nyq = 0.5 * SR

    # 1. Deep Sub-Chest Exhaust Manifold Boom (44-155 Hz) — heavy baritone 4.0L V8 punch!
    b_sub, a_sub = signal.butter(3, [42.0 / nyq, 165.0 / nyq], btype="band")
    sub_band = signal.lfilter(b_sub, a_sub, raw_bank)

    # 2. Throaty Cross-Plane V8 Core Growl (160-520 Hz)
    b_mid, a_mid = signal.butter(2, [160.0 / nyq, 540.0 / nyq], btype="band")
    mid_band = signal.lfilter(b_mid, a_mid, raw_bank)

    # 3. Titanium Side-Exit Snarl (540-1550 Hz) — kept warm & rugged, ZERO shrill siren buzz!
    b_hi, a_hi = signal.butter(2, [540.0 / nyq, 1550.0 / nyq], btype="band")
    hi_band = signal.lfilter(b_hi, a_hi, raw_bank)

    # 4. Heavy Pulsed Supersonic Exhaust Gas Roar (50% turbulent airflow modulated by cylinder blowdown!)
    white = rng.normal(0.0, 1.0, N)
    b_gas_lo, a_gas_lo = signal.butter(2, [70.0 / nyq, 420.0 / nyq], btype="band")
    b_gas_hi, a_gas_hi = signal.butter(2, [420.0 / nyq, 1850.0 / nyq], btype="band")
    gas_lo = signal.lfilter(b_gas_lo, a_gas_lo, white)
    gas_hi = signal.lfilter(b_gas_hi, a_gas_hi, white)
    b_env, a_env = signal.butter(2, 65.0 / nyq, btype="low")
    pulse_env = np.clip(signal.lfilter(b_env, a_env, np.abs(raw_bank)), 0.0, 3.0)
    gas_roar = (1.35 * gas_lo + 0.72 * gas_hi) * (0.35 + 1.35 * pulse_env) * (0.20 + 0.80 * throttle)

    # 5. Pure Aerodynamic Twin-Turbo Intake Whoosh (100% filtered airflow — ZERO synthetic sine whistle!)
    boost = np.clip((rpm - 3100.0) / 3400.0, 0.0, 1.0) * np.clip((throttle - 0.35) / 0.65, 0.0, 1.0)
    b_tn, a_tn = signal.butter(2, [1300.0 / nyq, 3200.0 / nyq], btype="band")
    turbo_air = signal.lfilter(b_tn, a_tn, rng.normal(0.0, 1.0, N)) * 0.18 * (boost ** 1.3)

    # Mix with massive chest-thumping low/mid foundation!
    load_hi = 0.20 + 0.92 * (throttle ** 0.90)
    combined = (
        2.35 * sub_band
        + 1.55 * mid_band
        + (0.70 * load_hi) * hi_band
        + 1.05 * gas_roar
        + turbo_air
    )

    # Warm asymmetric tube/air saturation (creates visceral gritty GT3 exhaust texture!)
    drive = 1.45 + 1.35 * throttle
    sat = np.tanh(combined * drive + 0.16 * (combined ** 2) * throttle) / np.tanh(1.6)

    # Smooth Hot-V turbine roll-off above 2.6 kHz + subsonic cleanup below 32 Hz!
    b_fin, a_fin = signal.butter(3, [32.0 / nyq, 2650.0 / nyq], btype="band")
    shaped = signal.lfilter(b_fin, a_fin, sat)
    return shaped


def apply_acoustic_space(left: np.ndarray, right: np.ndarray, room_wet: np.ndarray, rng: np.random.Generator):
    """Applies physical early-reflection concrete garage/viaduct reverb via FFT convolution."""
    ir_len = int(0.42 * SR)
    u = np.arange(ir_len, dtype=np.float64) / SR
    ir_l = np.zeros(ir_len, dtype=np.float64)
    ir_r = np.zeros(ir_len, dtype=np.float64)

    # Early concrete wall & floor slap-back reflections (creates huge physical scale in Pit Hangar & Wangan!)
    taps = [
        (0.011, 0.42, 0.34), (0.019, 0.31, 0.39), (0.031, 0.28, 0.22),
        (0.047, 0.22, 0.26), (0.072, 0.17, 0.15), (0.108, 0.13, 0.14),
        (0.152, 0.09, 0.10),
    ]
    for dt, gl, gr in taps:
        idx = int(dt * SR)
        ir_l[idx] += gl
        ir_r[idx] += gr

    # Warm low-passed diffuse tail (concrete walls absorb highs above 1.8 kHz!)
    tail_l = rng.normal(0.0, 1.0, ir_len) * np.exp(-u * 10.5) * 0.16
    tail_r = rng.normal(0.0, 1.0, ir_len) * np.exp(-u * 10.5) * 0.16
    b_t, a_t = signal.butter(2, 1650.0 / (0.5 * SR), btype="low")
    ir_l += signal.lfilter(b_t, a_t, tail_l)
    ir_r += signal.lfilter(b_t, a_t, tail_r)

    wet_l = signal.fftconvolve(left, ir_l, mode="full")[:N]
    wet_r = signal.fftconvolve(right, ir_r, mode="full")[:N]

    out_l = left * (1.0 - 0.25 * room_wet) + wet_l * room_wet
    out_r = right * (1.0 - 0.25 * room_wet) + wet_r * room_wet
    return out_l, out_r


def main():
    rng = np.random.default_rng(20261219)
    t, rpm, throttle, master_env, ign_gate, crackle_prob, room_wet, pop_events = build_telemetry_curves()

    # Integrate exact continuous crankshaft angle in degrees (1 rev = 360 deg)
    theta_deg = np.cumsum((rpm / 60.0) * 360.0 / SR)

    # True 90-deg Cross-Plane V8 Dual Banks (1-8-4-3-6-5-7-2)!
    # Left Bank uneven spacing [0, 90, 360, 630]; Right Bank [180, 270, 450, 540]!
    bank_l = synthesize_crossplane_v8_bank(theta_deg, rpm, throttle, [0.0, 90.0, 360.0, 630.0], rng)
    bank_r = synthesize_crossplane_v8_bank(theta_deg, rpm, throttle, [180.0, 270.0, 450.0, 540.0], rng)

    # Apply brief sequential gearbox ignition-cut mute right before upshifts!
    bank_l *= ign_gate
    bank_r *= ign_gate

    # Physical GT3 exhaust pipe + hot-V turbo acoustic tone shaping!
    sig_l = shape_gt3_exhaust_tone(bank_l, throttle, rpm, rng)
    sig_r = shape_gt3_exhaust_tone(bank_r, throttle, rpm, rng)

    # Natural stereo cross-bleed (two side-exit pipes heard in open air -> 68% same side, 32% opposite bank!)
    st_l = 0.68 * sig_l + 0.32 * sig_r
    st_r = 0.68 * sig_r + 0.32 * sig_l

    # Add cold-start starter crank + upshift bangs + overrun exhaust crackles!
    add_starter_crank(st_l, st_r, rng)
    add_exhaust_pops_and_crackles(st_l, st_r, pop_events, crackle_prob, rng)

    # Apply scene-accurate concrete hangar / viaduct / pavilion / coastal acoustic space!
    st_l, st_r = apply_acoustic_space(st_l, st_r, room_wet, rng)

    # Apply master scene envelope (silence before crank, Break 2 dip, smooth fade-out)
    st_l *= master_env
    st_r *= master_env

    # Normalize & soft-limit cleanly to -1.5 dBFS peak with thick, punchy motorsport RMS!
    stereo = np.stack([st_l, st_r], axis=1)
    rms = np.sqrt(np.mean(stereo ** 2))
    target_rms = 0.195  # Rich, weighty, chest-thumping level (~-14.2 dBFS RMS)
    stereo *= (target_rms / max(1e-6, rms))
    # Transparent mastering soft-clipper so bangs punch hard without ever clipping
    stereo = 0.89 * np.tanh(stereo / 0.89)

    # Quantitative spectral balance check (verify heavy deep bass/mid, smooth >3.5 kHz!)
    mono = 0.5 * (stereo[:, 0] + stereo[:, 1])
    freqs, psd = signal.welch(mono, fs=SR, nperseg=8192)
    def band_db(f0, f1):
        m = (freqs >= f0) & (freqs < f1)
        return 10.0 * math.log10(max(1e-12, float(np.trapezoid(psd[m], freqs[m]))))
    print(f"[SPECTRAL] Sub-Bass (40-150Hz): {band_db(40,150):+.1f} dB | "
          f"Throaty Mid (150-600Hz): {band_db(150,600):+.1f} dB | "
          f"Snarl (600-2200Hz): {band_db(600,2200):+.1f} dB | "
          f"Highs (>3500Hz): {band_db(3500,12000):+.1f} dB")
    print(f"[LEVELS]   Peak: {20*math.log10(np.max(np.abs(stereo))):+.2f} dBFS | "
          f"RMS: {20*math.log10(np.sqrt(np.mean(stereo**2))):+.2f} dBFS")

    # Save 48kHz 16-bit PCM WAV + 320kbps stereo MP3 for web streaming!
    wav_path = OUT_DIR / "v8_exhaust_45s.wav"
    mp3_path = OUT_DIR / "v8_exhaust_45s.mp3"
    pcm16 = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    wavfile.write(str(wav_path), SR, pcm16)

    ffmpeg = r"C:\Users\Administrator\nodejs\ffmpeg.exe"
    if not os.path.exists(ffmpeg):
        ffmpeg = "ffmpeg"
    subprocess.run(
        [ffmpeg, "-y", "-v", "error", "-i", str(wav_path), "-c:a", "libmp3lame", "-b:a", "320k", "-ar", "48000", str(mp3_path)],
        check=True,
    )
    print(f"[SAVED]    {wav_path} ({wav_path.stat().st_size / 1e6:.2f} MB)")
    print(f"[SAVED]    {mp3_path} ({mp3_path.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()

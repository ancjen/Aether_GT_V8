"""
Aether GT-V8 Concept — Director's Cut v3.4 (4 Modeled 3D Architectural Worlds)
100% Blender 5.3 Cycles OptiX (AgX) Raytraced 4/4 Beat-Synced 45.000s Cinema Film.

1:1 Choreography, Timing, Transitions & Audio Parity with Approved Web Previz (previz_v3.html?v=340):
  - 45.000s @ 24 fps = 1,080 frames, 1920x804 (2.39:1 Anamorphic CinemaScope)
  - Exact User MP3 (25.0s -> 70.0s, faded, 111.3571 BPM, BAR = 2.155228s, T_BAR0 = 0.1290s)
  - 143-Part Sealed-Headlight & Full-Interior Aether GT-V8 Supercar
  - 4 Blender-Modeled 3D Environments bound with Poly Haven CC0 1K PBR Maps & 5 CC0 HDRIs:
      * World 1 (B00-B04, B12, B20): Le Mans / GT3 Wind-Tunnel & Hex-Light Pit Hangar
      * World 2 (B05-B11):           Rainy Cyberpunk Tokyo Wangan C1 Night Viaduct (5 scrolling 24m tiles)
      * World 3 (B13-B14):           Sunlit Tadao Ando Concrete + Cedar + Mirror Pools Museum
      * World 4 (B15-B19):           Golden-Hour -> Electric-Twilight Coastal Cable-Stayed Bridge (5 scrolling 36m spans)
  - All 12 Zero-Repetition Transitions rendered natively in Cycles OptiX:
      B00 Light Sweep | B01 Headlight Iris Dive | B02 Pure-Quad Cyan Wireframe Laser Wipe |
      B03 2+2 Exhaust->Wheel Whip | B04 Vertigo Dolly-Zoom | B05 Drop 1 Wangan Speed-Ramp |
      B06 22cm Side Whip-Pan | B07 Crane Whip-Roll | B08 3-Column Beat Triptych (3x 640x804) |
      B09-B10 2-Bar One-Take Dive | B11 90-deg Bird's-Eye Top-Down Spin | B12 143-Part Exploded CAD |
      B13 Drop 2 Sunlit Pavilion World-Flip + Crimson | B14 Real Cycles Livery Wipe (Crimson->Stealth) |
      B15 4x1-Beat Staccato Macro Burst | B16 2+2 Axial Hot-Rotor Match-Cut |
      B17 Dual Horizontal Split-Screen (2x 1920x402 Sunset x Twilight) |
      B18-B19 2-Bar Braking-to-Crane Climax | B20 Hangar Lights-Out Fade-Out!

Usage:
  # 1. Pre-batch verification (9 key frames covering all 4 worlds & special transitions + speed benchmark):
  blender --background --python-exit-code 1 --python cycles_film_v3/render_cycles_v3_film.py -- --preview

  # 2. Full 45.000s 1080-frame render (resumable: skips already rendered PNG frames!) + FFmpeg MP4 mux:
  blender --background --python-exit-code 1 --python cycles_film_v3/render_cycles_v3_film.py -- --samples 36
"""

import argparse
import json
import math
import os
import struct
import subprocess
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
V3_BLEND = PROJECT_DIR / "futuristic_v8_gt_supercar_v3_scenes.blend"
AUDIO_MIXED = SCRIPT_DIR / "audio_v396_mixed.wav"
AUDIO_FADED = PROJECT_DIR / "cycles_film" / "audio" / "bgm_25_70_faded.wav"
PH_DIR = PROJECT_DIR / "web" / "assets" / "polyhaven"
WEB_MODELS = PROJECT_DIR / "web" / "models"
FRAMES_DIR = SCRIPT_DIR / "frames_v396"
PREVIEW_DIR = SCRIPT_DIR / "preview_stills_v396"
TMP_DIR = SCRIPT_DIR / "tmp_passes_v396"
DEFAULT_OUT_MP4 = PROJECT_DIR / "aether_gt_v8_v396_cycles_45s.mp4"

# ==============================================================================
# 1. Exact Measured Music Grid & Curves (100% Identical to previz_v3.js)
# ==============================================================================
DUR = 45.000
BPM = 111.3571
BEAT = 60.0 / BPM          # 0.538807 s
BAR = 4.0 * BEAT           # 2.155228 s
T_BAR0 = 0.1290
SENSOR_H_MM = 36.0 / (1920.0 / 804.0)  # 15.075 mm -> matches Three.js vertical FOV across ALL aspect ratios!


def bar_time(b: float) -> float:
    return T_BAR0 + b * BAR


def clamp(x: float, a: float, b: float) -> float:
    return max(a, min(b, x))


def clamp01(x: float) -> float:
    return clamp(x, 0.0, 1.0)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerpB(a: tuple, b: tuple, t: float) -> tuple:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))


def smoothstep(t: float) -> float:
    u = clamp01(t)
    return u * u * (3.0 - 2.0 * u)


def expo_out(t: float) -> float:
    u = clamp01(t)
    return 1.0 if u >= 1.0 else 1.0 - (2.0 ** (-9.0 * u))


def expo_in(t: float) -> float:
    u = clamp01(t)
    return 0.0 if u <= 0.0 else (2.0 ** (9.0 * (u - 1.0)))


def expo_in_out(t: float) -> float:
    u = clamp01(t)
    if u <= 0.0 or u >= 1.0:
        return u
    return (2.0 ** (16.0 * u - 8.0)) / 2.0 if u < 0.5 else (2.0 - (2.0 ** (-16.0 * u + 8.0))) / 2.0


def speed_ramp(u: float, s_in: float = 0.24, s_out: float = 0.24) -> float:
    """Supports linear extrapolation slightly outside [0, 1] for artifact-free sub-frame motion blur."""
    if u < 0.0:
        return s_in * u
    if u > 1.0:
        return 1.0 + s_out * (u - 1.0)
    if u < 0.34:
        return s_in * u
    if u > 0.68:
        return 1.0 - s_out * (1.0 - u)
    return lerp(s_in * 0.34, 1.0 - s_out * 0.32, expo_in_out((u - 0.34) / 0.34))


def whip_end(u: float, hold: float = 0.45) -> float:
    if u < 0.0:
        return hold * u
    if u > 1.0:
        return 1.0 + 2.0 * (u - 1.0)
    if u <= 0.74:
        return hold * u
    w = (u - 0.74) / 0.26
    return lerp(hold * 0.74, 1.0, w * w * (2.2 - 1.2 * w))


# ==============================================================================
# 2. Pre-Integrated Vehicle Speed, Burnout Spin, Suspension & FH6 Chase Physics
# ==============================================================================
WHEELBASE_M = 2.740


def speed_at(t: float) -> float:
    if t < bar_time(3.5):
        return 0.0
    if t < bar_time(4.0):
        return 16.0 * smoothstep((t - bar_time(3.5)) / (0.5 * BAR))
    if t < bar_time(5.0):
        return 0.0   # B04 parked in Pit Hangar for Vertigo Dolly-Zoom (zero wheel spin!)
    if t < bar_time(12.0):
        return 46.0  # B05-B11 Tokyo Wangan Rainy Night (scrolling 312m viaduct!)
    if t < bar_time(15.0):
        return 0.0   # B12 Zero-G Exploded CAD (0 spin!) & B13-B14 Pavilion RWD Standing Burnout (front locked!)
    if t < bar_time(18.0):
        return 52.0  # B15-B17 Sunset/Twilight Bridge
    if t < bar_time(19.3):
        return 52.0 * ((1.0 - clamp01((t - bar_time(18.0)) / (1.3 * BAR))) ** 1.5)
    return 0.0


def get_burnout_rear_angle(t: float) -> float:
    """Cumulative rear-wheel RWD standing burnout spin angle (rad) exclusively during B13-B14!"""
    t0 = bar_time(13.0)
    t1 = bar_time(15.0)
    if t <= t0:
        return 0.0
    dt = min(t, t1) - t0
    omega = 68.0
    ramp = 0.25
    if dt < ramp:
        return omega * (0.5 * dt * dt / ramp)
    return omega * (0.5 * ramp + (dt - ramp))


def s_noise(t: float, seed: float = 0.0) -> float:
    return (
        0.50 * math.sin(t * 1.00 + seed * 1.71) +
        0.27 * math.sin(t * 2.13 + seed * 3.19 + 0.8) +
        0.15 * math.sin(t * 3.77 + seed * 5.03 + 2.1) +
        0.08 * math.sin(t * 6.41 + seed * 7.61 + 4.3)
    )


def hf_buzz(t: float, seed: float = 0.0) -> float:
    """Crisp 14.5-25.5 Hz aerodynamic & asphalt micro-tremor (strictly above 2-6Hz nausea wobble!)."""
    return (
        0.46 * math.sin(t * 91.1  + seed * 1.73) +
        0.34 * math.sin(t * 123.7 + seed * 3.11 + 1.1) +
        0.20 * math.sin(t * 158.3 + seed * 5.47 + 2.4)
    )


def shift_surge_impulse(t: float, t_shift: float) -> float:
    dt = t - t_shift
    if dt <= 0.0 or dt > 0.72:
        return 0.0
    return math.sin(min(math.pi, dt * 11.5)) * math.exp(-5.4 * dt)


def coilover_impulse(tau: float, amp: float) -> float:
    if tau <= 0.0 or tau > 0.75:
        return 0.0
    return amp * math.exp(-6.8 * tau) * math.sin(15.6 * tau)


def eval_suspension_physics(t: float, bar_idx: int, dist: float, speed: float) -> dict:
    """1:1 port of v3.96 GT3 coilover suspension dynamics (heave_z, pitch_rad [+ = nose down], roll_rad, joint_kick)."""
    if bar_idx == 2 or bar_idx == 12:
        return {"heave_z": 0.0, "pitch_rad": 0.0, "roll_rad": 0.0, "joint_kick": 0.0}

    heave_z = 0.0
    pitch_rad = 0.0
    roll_rad = 0.0
    joint_kick = 0.0

    # 1. High-speed aerodynamic downforce squat (up to -15mm)
    v_ratio = clamp01(speed / 52.0)
    heave_z += -0.015 * v_ratio * v_ratio

    # 2. Longitudinal V8 crankshaft torque reaction when parked (cold-start @ 0.96s & side-exhaust rev @ 6.56s)
    dt_ign = t - 0.96
    if 0.0 < dt_ign < 0.75:
        roll_rad += 0.0115 * math.exp(-6.2 * dt_ign) * math.sin(25.0 * dt_ign)
        heave_z  += 0.0022 * math.exp(-7.5 * dt_ign) * math.sin(32.0 * dt_ign)
    dt_rev = t - 6.56
    if 0.0 < dt_rev < 0.85:
        roll_rad += 0.0135 * math.exp(-6.5 * dt_rev) * math.sin(27.0 * dt_rev)
        heave_z  += 0.0026 * math.exp(-7.2 * dt_rev) * math.sin(34.0 * dt_rev)

    # 3. Longitudinal weight transfer (pull-away, Drop 1 launch, B13-B14 burnout hop, B16/B18 brake dive + 41.725s rebound!)
    if bar_time(3.5) <= t < bar_time(4.25):
        dt_pull = t - bar_time(3.5)
        pull_env = smoothstep(dt_pull / 0.25) * (1.0 - smoothstep((t - bar_time(3.95)) / 0.45))
        pitch_rad += -0.0085 * pull_env

    dt_d1 = t - bar_time(5.0)
    if 0.0 < dt_d1 < 1.15:
        pitch_rad += -0.0175 * math.exp(-3.8 * dt_d1) * math.sin(min(math.pi, dt_d1 * 7.8))
        heave_z   += -0.0050 * math.exp(-4.2 * dt_d1) * math.sin(min(math.pi, dt_d1 * 7.8))

    if bar_idx in (13, 14):
        dt_b = t - bar_time(13.0)
        burn_env = smoothstep(dt_b / 0.22)
        pitch_rad += (0.0075 + 0.0042 * s_noise(t * 18.5, 41.2)) * burn_env
        roll_rad  += (0.0095 + 0.0052 * s_noise(t * 21.0, 47.6)) * burn_env
        heave_z   += (-0.0065 + 0.0048 * s_noise(t * 24.5, 53.1)) * burn_env
        if 0.0 < dt_b < 0.85:
            pitch_rad += -0.012 * math.exp(-5.0 * dt_b) * math.sin(dt_b * 14.0)
            roll_rad  +=  0.010 * math.exp(-4.5 * dt_b) * math.sin(dt_b * 16.0)

    if bar_idx == 16:
        u16 = clamp01((t - bar_time(16.0)) / BAR)
        dive16 = math.sin(math.pi * u16) ** 0.75
        pitch_rad += 0.0135 * dive16
        heave_z   += -0.0045 * dive16

    t_brake0 = bar_time(18.0)
    t_stop = bar_time(19.3)
    if t_brake0 <= t < t_stop:
        ub = clamp01((t - t_brake0) / (t_stop - t_brake0))
        load = smoothstep(ub / 0.14) * (1.0 - 0.18 * ub)
        pitch_rad += 0.0215 * load
        heave_z   += -0.0065 * load
    elif t_stop <= t < t_stop + 1.35:
        dt_stop = t - t_stop
        reb = math.exp(-4.8 * dt_stop) * math.cos(13.2 * dt_stop)
        pitch_rad += 0.0180 * reb
        heave_z   += -0.0060 * reb

    # 4. Physical Road Expansion-Joint Impulse (48m Wangan viaduct spans & 36m Bridge spans, exact L/v delay!)
    if speed > 2.5:
        is_wangan = (5 <= bar_idx <= 11)
        is_bridge = (15 <= bar_idx <= 19)
        v_safe = max(4.0, speed)
        if is_wangan or is_bridge:
            tile_len = (WANGAN_TILE_LEN * 2.0) if is_wangan else BRIDGE_TILE_LEN
            joint_phase = 18.0 if is_wangan else (BRIDGE_PHASE + 18.0)
            amp = 0.0088 if is_wangan else 0.0110
            d_f = (dist + joint_phase) % tile_len
            d_r = (dist - WHEELBASE_M + joint_phase) % tile_len
            h_f = coilover_impulse(d_f / v_safe, amp)
            h_r = coilover_impulse(d_r / v_safe, amp)
            heave_z   += 0.5 * (h_f + h_r)
            pitch_rad += -(h_f - h_r) / WHEELBASE_M
            joint_kick = 0.65 * h_f + 0.35 * h_r

        spd_env = smoothstep(speed / 12.0)
        road_l = (
            0.50 * math.sin(dist * (2.0 * math.pi / 7.3)  + 0.4) +
            0.32 * math.sin(dist * (2.0 * math.pi / 14.9) + 1.9) +
            0.18 * math.sin(dist * (2.0 * math.pi / 29.3) + 3.7)
        )
        road_r = (
            0.50 * math.sin(dist * (2.0 * math.pi / 7.3)  + 1.55) +
            0.32 * math.sin(dist * (2.0 * math.pi / 14.9) + 0.65) +
            0.18 * math.sin(dist * (2.0 * math.pi / 29.3) + 4.85)
        )
        heave_z  += 0.0052 * spd_env * 0.5 * (road_l + road_r)
        roll_rad += 0.0058 * spd_env * (road_r - road_l)

    return {
        "heave_z": clamp(heave_z, -0.024, 0.020),
        "pitch_rad": clamp(pitch_rad, -0.028, 0.028),
        "roll_rad": clamp(roll_rad, -0.022, 0.022),
        "joint_kick": joint_kick,
    }


def eval_camera_shake(t: float, bar_idx: int, speed: float, joint_kick: float) -> dict:
    """
    1:1 FH6 / NFS Dual-Band High-Speed Chase Camera Model separated into:
      - Smooth low-freq float + elastic upshift pull-back + FOV stretch (sub-frame keyframed for clean motion blur)
      - Crisp parallel 14.5-25.5 Hz high-speed micro-tremor (held constant per frame so 24fps shutter never smudges car edges!)
    """
    zero = {
        "fl_x": 0.0, "fl_y": 0.0, "fl_z": 0.0,
        "lfl_x": 0.0, "lfl_y": 0.0, "lfl_z": 0.0,
        "bz_x": 0.0, "bz_y": 0.0, "bz_z": 0.0,
        "lbz_x": 0.0, "lbz_y": 0.0, "lbz_z": 0.0,
        "roll_deg": 0.0, "fov_delta_deg": 0.0, "pull_back_m": 0.0,
    }
    is_burnout = bar_idx in (13, 14)
    is_driving = (speed > 0.5) and (5 <= bar_idx <= 19) and (bar_idx not in (11, 12))
    if not is_driving and not is_burnout:
        return zero

    res = dict(zero)
    if is_driving:
        v_norm = clamp01(speed / 50.0)
        v_sq = v_norm * v_norm
        is_wangan_chase = (5 <= bar_idx <= 10)

        gains = {
            5:  (0.88, 0.92, 1.05),
            6:  (0.68, 1.08, 0.90),
            7:  (0.50, 0.55, 0.65),
            8:  (0.28, 0.45, 0.30),
            9:  (0.95, 0.96, 1.15),
            10: (0.80, 1.12, 1.25),
            15: (0.55, 0.75, 0.75),
            16: (0.55, 0.75, 0.75),
            17: (0.32, 0.48, 0.35),
            18: (0.62, 0.92, 0.50),
            19: (0.48, 0.72, 0.35),
        }
        float_g, buzz_g, fov_g = gains.get(bar_idx, (0.75, 0.85, 1.0))

        # Band A: Slow Weighted Chase-Rig Float (0.45-0.80 Hz)
        fl_x = (0.024 * math.sin(t * 2.95 + 0.6) + 0.011 * math.cos(t * 4.45 + 1.9)) * float_g * v_norm
        fl_y = (0.016 * math.sin(t * 2.50 + 2.3)) * float_g * v_norm
        fl_z = (0.014 * math.sin(t * 3.70 + 1.1) + 0.006 * math.cos(t * 5.10 + 3.4)) * float_g * v_norm
        res["fl_x"], res["fl_y"], res["fl_z"] = fl_x, fl_y, fl_z
        res["lfl_x"], res["lfl_y"], res["lfl_z"] = fl_x * 0.18, fl_y * 0.18, fl_z * 0.18

        # Band B: Crisp Parallel Aero/Tarmac Micro-Tremor (eye == look -> ZERO distant horizon whip!)
        bz_x = 0.0021 * buzz_g * v_sq * hf_buzz(t, 11.3)
        bz_y = 0.0014 * buzz_g * v_sq * hf_buzz(t, 17.9)
        bz_z = 0.0036 * buzz_g * v_sq * hf_buzz(t, 23.7) + joint_kick * 0.08 * buzz_g
        res["bz_x"], res["bz_y"], res["bz_z"] = bz_x, bz_y, bz_z
        res["lbz_x"], res["lbz_y"], res["lbz_z"] = bz_x, bz_y, bz_z
        res["roll_deg"] += 0.035 * buzz_g * v_sq * hf_buzz(t, 31.1)

        # Band C: Dynamic Speed-FOV Stretch + Elastic Upshift Pull-Back
        if is_wangan_chase or (15 <= bar_idx <= 17):
            shift_kick = (
                1.15 * shift_surge_impulse(t, bar_time(5.0)) +
                0.80 * shift_surge_impulse(t, 13.45) +
                0.75 * shift_surge_impulse(t, 16.05) +
                0.95 * shift_surge_impulse(t, 19.35) +
                1.10 * shift_surge_impulse(t, 21.70)
            )
            res["fov_delta_deg"] += (2.4 * v_sq + 1.5 * shift_kick) * fov_g
            res["pull_back_m"]   += (0.14 * v_sq + 0.22 * shift_kick) * fov_g
            sj = 0.0022 * shift_kick * buzz_g * hf_buzz(t, 43.3)
            res["bz_z"]  += sj
            res["lbz_z"] += sj

    if is_burnout:
        burn_env = smoothstep((t - bar_time(13.0)) / 0.22)
        res["fl_x"]  += 0.0055 * s_noise(t * 7.6, 61.3) * burn_env
        res["fl_y"]  += 0.0038 * s_noise(t * 7.0, 67.9) * burn_env
        res["fl_z"]  += 0.0068 * s_noise(t * 8.2, 71.1) * burn_env
        res["lfl_x"] += res["fl_x"] * 0.65
        res["lfl_y"] += res["fl_y"] * 0.65
        res["lfl_z"] += res["fl_z"] * 0.65
        res["bz_x"]  += 0.0032 * hf_buzz(t, 79.3) * burn_env
        res["bz_z"]  += 0.0044 * hf_buzz(t, 83.9) * burn_env
        res["lbz_x"] += res["bz_x"] * 0.70
        res["lbz_z"] += res["bz_z"] * 0.70
        res["roll_deg"] += (0.11 * s_noise(t * 6.6, 73.7) + 0.055 * hf_buzz(t, 89.1)) * burn_env

    return res


SIM_N = 18000
DIST_LUT = [0.0] * (SIM_N + 1)
for _i in range(SIM_N):
    _t0 = _i * DUR / SIM_N
    _t1 = (_i + 1) * DUR / SIM_N
    DIST_LUT[_i + 1] = DIST_LUT[_i] + 0.5 * (speed_at(_t0) + speed_at(_t1)) * (_t1 - _t0)


def get_dist(t: float) -> float:
    if t <= 0.0:
        return 0.0
    if t >= DUR:
        return DIST_LUT[-1]
    f = (t / DUR) * SIM_N
    i = min(SIM_N - 1, int(f))
    return lerp(DIST_LUT[i], DIST_LUT[i + 1], f - i)


WANGAN_TILE_LEN = 24.0
BRIDGE_TILE_LEN = 36.0
FINAL_STOP_DIST = get_dist(bar_time(19.3))
# Aligns monumental A-frame bridge pylon cleanly at Y_blender = +13.5m behind rear wing on B19 finale!
BRIDGE_PHASE = (13.5 - FINAL_STOP_DIST) % BRIDGE_TILE_LEN

# ==============================================================================
# 3. Pure-Quad Wireframe Loader (Exact 143-Part Edges for B02 Laser Wipe & B12 CAD!)
# ==============================================================================
def load_pure_quad_wires() -> list:
    """Loads crisp 100% pure-quad control-cage edges from web/models/quad_wires.bin in Blender Z-up space."""
    meta = json.loads((WEB_MODELS / "model_metadata.json").read_text(encoding="utf-8"))
    raw = np.fromfile(str(WEB_MODELS / "quad_wires.bin"), dtype=np.float32)
    parts = []
    for p in meta["parts"]:
        cnt = p.get("cageFloatCount", 0)
        off = p.get("cageFloatOffset", 0)
        if cnt <= 0:
            cnt = p.get("subdFloatCount", 0)
            off = p.get("subdFloatOffset", 0)
        if cnt <= 0:
            continue
        pts_gl = raw[off:off + cnt].reshape(-1, 2, 3)  # (N_edges, 2, 3) in Three.js Y-up
        # Inverse b2gl: (x_gl, y_gl, z_gl) -> Blender Z-up (x_gl, -z_gl, y_gl)
        pts_b = np.empty_like(pts_gl)
        pts_b[:, :, 0] = pts_gl[:, :, 0]
        pts_b[:, :, 1] = -pts_gl[:, :, 2]
        pts_b[:, :, 2] = pts_gl[:, :, 1]

        # Match build_explode_table() 1:1 for Wheel_* subcollections so exploded wheel wireframes align perfectly!
        sub_col = p.get("subCollection", "")
        if sub_col.startswith("Wheel_"):
            s = -1.0 if sub_col.endswith(("FL", "RL")) else 1.0
            if p["name"].startswith("Brake_Caliper"):
                ex_b = np.array([s * 0.42, 0.0, 0.02], dtype=np.float32)
            else:
                ex_b = np.array([s * 0.92, 0.0, 0.03], dtype=np.float32)
        else:
            ex_gl = p["explodeOffset"]
            ex_b = np.array([ex_gl[0], -ex_gl[2], ex_gl[1]], dtype=np.float32)
        parts.append((p["name"], pts_b, ex_b))
    return parts


def _box_blur_3x3(arr: np.ndarray, passes: int = 2) -> np.ndarray:
    """Fast vectorized separable 3x3 Gaussian-like bloom blur in pure NumPy."""
    out = arr
    for _ in range(passes):
        # Horizontal
        p = np.pad(out, ((0, 0), (1, 1)), mode="edge")
        out = (p[:, :-2] + 2.0 * p[:, 1:-1] + p[:, 2:]) * 0.25
        # Vertical
        p = np.pad(out, ((1, 1), (0, 0)), mode="edge")
        out = (p[:-2, :] + 2.0 * p[1:-1, :] + p[2:, :]) * 0.25
    return out


def render_wireframe_overlay_rgba(
    wire_parts: list,
    cam_obj: bpy.types.Object,
    w: int,
    h: int,
    explode_amt: float = 0.0,
    clip_y_min: float = None,
    clip_y_max: float = None,
    line_rgb=(56, 205, 255),
    alpha_scale: float = 0.85,
) -> np.ndarray:
    """Projects exact 100% pure-quad 3D edges through Blender's active camera in pure vectorized NumPy."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    cam_mw = cam_obj.matrix_world.inverted()
    proj_m = cam_obj.calc_matrix_camera(depsgraph, x=w, y=h, scale_x=1.0, scale_y=1.0)
    mvp = np.array(proj_m @ cam_mw, dtype=np.float32)

    mask_f = np.zeros((h, w), dtype=np.float32)
    seg_list = []

    for _, pts_b, ex_b in wire_parts:
        p = pts_b if explode_amt == 0.0 else (pts_b + ex_b * explode_amt)
        if clip_y_min is not None or clip_y_max is not None:
            ymid = 0.5 * (p[:, 0, 1] + p[:, 1, 1])
            m = np.ones(len(ymid), dtype=bool)
            if clip_y_min is not None:
                m &= (ymid >= clip_y_min)
            if clip_y_max is not None:
                m &= (ymid <= clip_y_max)
            p = p[m]
            if len(p) == 0:
                continue

        flat = p.reshape(-1, 3)
        ones = np.ones((len(flat), 1), dtype=np.float32)
        hom = np.concatenate([flat, ones], axis=1) @ mvp.T
        w_comp = hom[:, 3]
        ndc = hom[:, :2] / np.where(np.abs(w_comp[:, None]) < 1e-5, 1e-5, w_comp[:, None])
        ndc = ndc.reshape(-1, 2, 2)
        w2 = w_comp.reshape(-1, 2)

        valid = (w2[:, 0] > 0.05) & (w2[:, 1] > 0.05)
        valid &= (np.abs(ndc[:, 0, 0]) < 1.2) | (np.abs(ndc[:, 1, 0]) < 1.2)
        valid &= (np.abs(ndc[:, 0, 1]) < 1.2) | (np.abs(ndc[:, 1, 1]) < 1.2)
        ndc = ndc[valid]
        if len(ndc) > 0:
            seg_list.append(ndc)

    if seg_list:
        all_ndc = np.concatenate(seg_list, axis=0)
        x0 = (all_ndc[:, 0, 0] * 0.5 + 0.5) * (w - 1)
        y0 = (0.5 - all_ndc[:, 0, 1] * 0.5) * (h - 1)
        x1 = (all_ndc[:, 1, 0] * 0.5 + 0.5) * (w - 1)
        y1 = (0.5 - all_ndc[:, 1, 1] * 0.5) * (h - 1)
        # Rasterize every edge cleanly in parallel chunks via fixed-step DDA (28 samples for crisp continuous cage lines)
        ts = np.linspace(0.0, 1.0, 28, dtype=np.float32)[None, :]
        xs = np.rint(x0[:, None] + (x1 - x0)[:, None] * ts).astype(np.int32)
        ys = np.rint(y0[:, None] + (y1 - y0)[:, None] * ts).astype(np.int32)
        in_b = (xs >= 0) & (xs < w) & (ys >= 0) & (ys < h)
        mask_f[ys[in_b], xs[in_b]] = 1.0

    glow = _box_blur_3x3(mask_f, passes=1)
    combined_a = np.clip((mask_f * 0.90 + glow * 0.35) * clamp01(alpha_scale), 0.0, 1.0)
    rgba = np.zeros((h, w, 4), dtype=np.float32)
    rgba[:, :, 0] = line_rgb[0]
    rgba[:, :, 1] = line_rgb[1]
    rgba[:, :, 2] = line_rgb[2]
    rgba[:, :, 3] = combined_a * 255.0
    return rgba


# ==============================================================================
# 4. Scene Setup: Cycles OptiX, Compositor Bloom, 2-Level Wheel Rigs, Tile Pools
# ==============================================================================
def configure_cycles_optix(scene: bpy.types.Scene, samples: int, res_x: int, res_y: int):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type in ("OPTIX", "CUDA"))

    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.028       # Strictly inside 0.02-0.03!
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.denoising_use_gpu = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.volume_bounces = 0               # Exact spec: Volume Bounces = 0!
    scene.cycles.volume_step_rate = 1.2
    scene.cycles.volume_max_steps = 96
    scene.cycles.sample_clamp_indirect = 6.0      # Strictly inside 5.0-10.0!
    scene.render.use_persistent_data = True

    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.45       # Strictly inside 0.4-0.5!
    scene.render.motion_blur_position = "CENTER"

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.0

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 65


def setup_compositor_bloom(scene: bpy.types.Scene):
    """Blender 5.3 Compositor Fog Glow Glare (Type='Fog Glow', Threshold=1.6, Size=0.78 -> legacy Size 7-8)."""
    nt = bpy.data.node_groups.new("Aether_V3_Cinema_Comp", "CompositorNodeTree")
    nt.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = nt
    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.inputs["Type"].default_value = "Fog Glow"
    glare.inputs["Quality"].default_value = "High"
    glare.inputs["Threshold"].default_value = 1.80  # Strictly inside 1.2-2.0!
    glare.inputs["Strength"].default_value = 0.24
    glare.inputs["Size"].default_value = 0.78       # Blender 5.3 equivalent of Size 7-8!
    out = nt.nodes.new("NodeGroupOutput")
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], out.inputs["Image"])


def disable_studio_collection():
    """Hides studio meshes/lights AND WebGL-only low-poly mountain ring so Cycles uses real Poly Haven HDRI horizons!"""
    studio_col = bpy.data.collections.get("06_Studio_Cameras_Lights")
    if studio_col:
        for obj in studio_col.objects:
            if obj.type in ("MESH", "LIGHT"):
                obj.hide_render = True
                obj.hide_viewport = True
    # Hide WebGL-only flat mountain/harbor cutout in Env_04 so Cycles shows genuine 1K sunset/twilight HDRI + ocean!
    for obj_name in ("BridgeStatic_mountain", "BridgeStatic_harbor"):
        obj = bpy.data.objects.get(obj_name)
        if obj:
            obj.hide_render = True
            obj.hide_viewport = True


def setup_world_hdri_rig(scene: bpy.types.Scene) -> dict:
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("V3_Film_World")
        scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    hdris = {}
    for key, fname in [
        ("dark", "aerodynamics_workshop_1k.hdr"),
        ("neon", "qwantani_night_puresky_1k.hdr"),
        ("white", "kiara_6_afternoon_1k.hdr"),
        ("gold", "belfast_sunset_puresky_1k.hdr"),
        ("twilight", "night_bridge_1k.hdr"),
    ]:
        img = bpy.data.images.load(str(PH_DIR / "hdris" / fname), check_existing=True)
        img.colorspace_settings.name = "Linear Rec.709"
        hdris[key] = img

    # Key directional Sun light (used for sunlit Pavilion, golden sunset Bridge & subtle twilight rim)
    sun_data = bpy.data.lights.new("V3_Film_Sun", type="SUN")
    sun_data.angle = math.radians(1.6)
    sun_obj = bpy.data.objects.new("V3_Film_Sun", sun_data)
    scene.collection.objects.link(sun_obj)

    # Moving Overhead Hangar Awakening Sweep Light (B00 only!)
    sweep_data = bpy.data.lights.new("V3_B00_Sweep", type="AREA")
    sweep_data.shape = "RECTANGLE"
    sweep_data.size = 4.6
    sweep_data.size_y = 0.45
    sweep_data.energy = 0.0
    sweep_data.color = (0.86, 0.94, 1.0)
    sweep_obj = bpy.data.objects.new("V3_B00_Sweep", sweep_data)
    sweep_obj.location = Vector((0.0, -2.5, 4.6))
    scene.collection.objects.link(sweep_obj)

    # Subtle hidden interior cockpit bounce light (keeps GT3 interior legible through clear Fresnel glass!)
    cab_data = bpy.data.lights.new("V3_Cockpit_Bounce", type="AREA")
    cab_data.shape = "RECTANGLE"
    cab_data.size = 0.45
    cab_data.size_y = 0.35
    cab_data.energy = 3.5
    cab_data.color = (0.88, 0.94, 1.0)
    cab_obj = bpy.data.objects.new("V3_Cockpit_Bounce", cab_data)
    cab_obj.location = Vector((-0.05, 0.08, 0.94))
    cab_obj.visible_camera = False
    cab_obj.visible_glossy = False
    scene.collection.objects.link(cab_obj)

    # Physical Glowing Cyan Laser Scanner Bar for B02 (casts real cyan Cycles reflections on Hangar floor & car!)
    bm_bar = bpy.data.meshes.new("LaserBar_Mesh")
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((2.75, 0.028, 0.028, 1.0)))
    bm.to_mesh(bm_bar)
    bm.free()
    laser_mat = bpy.data.materials.new("Mat_V3_LaserCyan")
    laser_mat.use_nodes = True
    lnt = laser_mat.node_tree
    lbsdf = next(n for n in lnt.nodes if n.type == "BSDF_PRINCIPLED")
    lbsdf.inputs["Base Color"].default_value = (0.15, 0.85, 1.0, 1.0)
    lbsdf.inputs["Emission Color"].default_value = (0.10, 0.82, 1.0, 1.0)
    lbsdf.inputs["Emission Strength"].default_value = 32.0
    bm_bar.materials.append(laser_mat)
    laser_bar = bpy.data.objects.new("V3_LaserScan_Bar", bm_bar)
    laser_bar.location = Vector((0.0, 0.0, 1.38))
    laser_bar.hide_render = True
    scene.collection.objects.link(laser_bar)

    # Collect Hangar LED & Bridge Tower LED materials for dynamic mood control
    hangar_leds = []
    for mname in [
        "Mat_Env_LED_IceWhite", "Mat_Env_LED_IceCyan", "Mat_Env_LED_WarmAmber",
        "Mat_Env_LED_Crimson", "Mat_Env_Hangar_TelemetryScreen",
    ]:
        m = bpy.data.materials.get(mname)
        if m and m.use_nodes:
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf and "Emission Strength" in bsdf.inputs:
                hangar_leds.append((bsdf, float(bsdf.inputs["Emission Strength"].default_value)))

    bridge_led_bsdf = None
    bm_t = bpy.data.materials.get("Mat_Env_Bridge_TowerLED")
    if bm_t and bm_t.use_nodes:
        bridge_led_bsdf = next((n for n in bm_t.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)

    return {
        "env_node": env,
        "map_node": mp,
        "bg_node": bg,
        "hdris": hdris,
        "sun_obj": sun_obj,
        "sun_data": sun_data,
        "sweep_obj": sweep_obj,
        "sweep_data": sweep_data,
        "cab_data": cab_data,
        "laser_bar": laser_bar,
        "hangar_leds": hangar_leds,
        "bridge_led_bsdf": bridge_led_bsdf,
    }


def setup_scrolling_tile_pools() -> dict:
    """Builds 13 Wangan (312m) and 9 Bridge (324m) linked tile pools so distant guardrails NEVER pop in on forward chases!"""
    pools = {}
    for key, col_name, root_name, count in [
        ("wangan", "Env_02_Wangan_Expressway", "Wangan_Tile", 13),
        ("bridge", "Env_04_Sunset_Bridge", "Bridge_Tile", 9),
    ]:
        col = bpy.data.collections.get(col_name)
        orig_root = bpy.data.objects.get(root_name)
        if not col or not orig_root:
            pools[key] = []
            continue
        orig_children = [o for o in col.objects if o.parent == orig_root]
        tile_roots = [orig_root]
        for idx in range(1, count):
            dup_root = bpy.data.objects.new(f"{root_name}_Clone_{idx}", None)
            col.objects.link(dup_root)
            for ch in orig_children:
                dup_ch = ch.copy()
                dup_ch.parent = dup_root
                col.objects.link(dup_ch)
            tile_roots.append(dup_root)
        pools[key] = tile_roots
    return pools


def setup_spinning_wheel_rigs() -> dict:
    """Two-level cambered axle Empty rigs (WheelCamberMount + WheelSpinRig pure local-X Euler + motion_steps=5)."""
    wheel_specs = {
        "FL": (Vector((-0.848, -1.440, 0.340)), -1.0, 1.8, 0.342),
        "FR": (Vector((0.848, -1.440, 0.340)),  1.0, 1.8, 0.342),
        "RL": (Vector((-0.858,  1.300, 0.358)), -1.0, 2.0, 0.360),
        "RR": (Vector((0.858,  1.300, 0.358)),  1.0, 2.0, 0.360),
    }
    rigs = {}
    for corner, (pos, side_sign, camber_deg, radius) in wheel_specs.items():
        wcol = bpy.data.collections.get(f"Wheel_{corner}")
        if not wcol:
            continue
        mount = bpy.data.objects.new(f"WheelCamberMount_{corner}", None)
        wcol.objects.link(mount)
        mount.location = pos.copy()
        base_eul = Euler((0.0, math.radians(camber_deg), math.pi), "XYZ") if side_sign < 0.0 else Euler((0.0, math.radians(-camber_deg), 0.0), "XYZ")
        mount.rotation_euler = base_eul.copy()

        spin = bpy.data.objects.new(f"WheelSpinRig_{corner}", None)
        wcol.objects.link(spin)
        spin.parent = mount
        spin.location = Vector((0.0, 0.0, 0.0))
        spin.rotation_mode = "XYZ"
        spin.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        bpy.context.view_layer.update()

        inv_spin = spin.matrix_world.inverted()
        for obj in list(wcol.objects):
            if obj.type != "MESH" or obj.name.startswith("Brake_Caliper"):
                continue
            mw = obj.matrix_world.copy()
            obj.parent = spin
            obj.matrix_parent_inverse = inv_spin
            obj.matrix_world = mw
            obj.cycles.motion_steps = 5

        rigs[corner] = {
            "mount": mount,
            "spin": spin,
            "base_pos": pos.copy(),
            "side_sign": side_sign,
            "radius": radius,
            "is_rear": corner in ("RL", "RR"),
        }
    return rigs


def setup_sprung_chassis_rig(scene: bpy.types.Scene, rig: dict) -> bpy.types.Object:
    """
    Creates SprungChassisRig Empty at wheelbase CG (0, -0.07, 0.42 in Blender Z-up) and parents
    01_Bodywork + 02_Cabin + 03_Aero_Kit + 04_Lights_LED + V3_Cockpit_Bounce so the sprung chassis
    physically heaves, squats, dives, and rolls while 05_Wheels_Tires stay 100% planted on the tarmac!
    """
    sprung = bpy.data.objects.new("SprungChassisRig", None)
    scene.collection.objects.link(sprung)
    sprung.location = Vector((0.0, -0.07, 0.42))
    sprung.rotation_mode = "XYZ"
    sprung.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    bpy.context.view_layer.update()

    inv_sprung = sprung.matrix_world.inverted()
    for cname in ["01_Bodywork", "02_Cabin", "03_Aero_Kit", "04_Lights_LED"]:
        col = bpy.data.collections.get(cname)
        if not col:
            continue
        for obj in list(col.objects):
            if obj.type != "MESH" or obj.parent is not None:
                continue
            mw = obj.matrix_world.copy()
            obj.parent = sprung
            obj.matrix_parent_inverse = inv_sprung
            obj.matrix_world = mw

    # Keep interior bounce light + Wangan real headlight/taillight lights riding with cockpit/chassis!
    for l_name in ("V3_Cockpit_Bounce", "Wangan_Headlight_Spot_L", "Wangan_Headlight_Spot_R", "Wangan_Taillight_Area"):
        l_obj = bpy.data.objects.get(l_name)
        if l_obj and l_obj.parent is None:
            mw = l_obj.matrix_world.copy()
            l_obj.parent = sprung
            l_obj.matrix_parent_inverse = inv_sprung
            l_obj.matrix_world = mw

    return sprung


def setup_wangan_lookdev_rig() -> dict:
    """Collects the persistent FX_Wangan_Rain_Lookdev objects (local fog, spots, tire spray, 3D glass rain, DOF target)."""
    fx_col = bpy.data.collections.get("FX_Wangan_Rain_Lookdev")
    spray_mat = bpy.data.materials.get("Mat_Wangan_TireSpray_Vol")
    spray_map = spray_mat.node_tree.nodes.get("Spray_Scroll_Mapping") if (spray_mat and spray_mat.node_tree) else None
    return {
        "col": fx_col,
        "lamp_rig": bpy.data.objects.get("Wangan_Streetlamp_Rig"),
        "rain_near": bpy.data.objects.get("Wangan_3D_Rain_Near"),
        "rain_wide": bpy.data.objects.get("Wangan_3D_Rain_Wide"),
        "dof_target": bpy.data.objects.get("Wangan_DOF_Target"),
        "spray_map": spray_map,
    }


def setup_burnout_smoke_rig(scene: bpy.types.Scene) -> dict:
    """
    True 3D Cycles Volumetric RWD Standing Burnout Smoke Rig (exclusively visible in B13-B14 Sunlit Pavilion!).
    42 organic billowing Principled Volume clouds curling out of rear wheel wells & drifting past the rear wing,
    casting real sunlit shadows and naturally occluding around the rear fenders & spoiler!
    """
    import bmesh

    smoke_col = bpy.data.collections.new("FX_Burnout_Smoke")
    scene.collection.children.link(smoke_col)

    # Procedural wispy sunlit white tire-smoke Principled Volume material (radial soft falloff * 3D fBM noise!)
    mat = bpy.data.materials.new("Mat_Burnout_Smoke_Vol")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.93, 0.92, 0.90, 1.0)
    vol.inputs["Anisotropy"].default_value = 0.40

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Radial distance from object center [0..1]
    vlen = nt.nodes.new("ShaderNodeVectorMath")
    vlen.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], vlen.inputs[0])

    # Smooth spherical edge falloff (1 at center -> 0 at radius 0.96 -> ZERO hard sphere borders!)
    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.clamp = True
    rmap.interpolation_type = "SMOOTHSTEP"
    rmap.inputs["From Min"].default_value = 0.12
    rmap.inputs["From Max"].default_value = 0.96
    rmap.inputs["To Min"].default_value = 1.0
    rmap.inputs["To Max"].default_value = 0.0
    nt.links.new(vlen.outputs["Value"], rmap.inputs["Value"])

    # 3D multi-octave turbulent billowy noise in world/object space (Detail=3.0 -> 3x faster OptiX volume marching!)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.4
    noise.inputs["Detail"].default_value = 3.0
    noise.inputs["Roughness"].default_value = 0.60
    noise.inputs["Distortion"].default_value = 0.40
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    nmap = nt.nodes.new("ShaderNodeMapRange")
    nmap.clamp = True
    nmap.inputs["From Min"].default_value = 0.34
    nmap.inputs["From Max"].default_value = 0.78
    nmap.inputs["To Min"].default_value = 0.0
    nmap.inputs["To Max"].default_value = 1.0
    nt.links.new(noise.outputs["Fac"], nmap.inputs["Value"])

    mul_d = nt.nodes.new("ShaderNodeMath")
    mul_d.operation = "MULTIPLY"
    nt.links.new(rmap.outputs["Result"], mul_d.inputs[0])
    nt.links.new(nmap.outputs["Result"], mul_d.inputs[1])

    # Per-object lifecycle density fade via Object Info -> Color.R (updated deterministically per puff per frame!)
    oinfo = nt.nodes.new("ShaderNodeObjectInfo")
    sep_c = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(oinfo.outputs["Color"], sep_c.inputs["Color"])

    mul_life = nt.nodes.new("ShaderNodeMath")
    mul_life.operation = "MULTIPLY"
    nt.links.new(mul_d.outputs["Value"], mul_life.inputs[0])
    nt.links.new(sep_c.outputs["Red"], mul_life.inputs[1])

    scale_d = nt.nodes.new("ShaderNodeMath")
    scale_d.operation = "MULTIPLY"
    scale_d.inputs[1].default_value = 2.35  # rich sunlit billowing tire smoke density!
    nt.links.new(mul_life.outputs["Value"], scale_d.inputs[0])
    nt.links.new(scale_d.outputs["Value"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

    # Shared low-poly unit icosphere mesh (1.0m radius)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    mesh = bpy.data.meshes.new("BurnoutPuff_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)

    # Deterministic LCG matching previz_v3.js burnout puff seeds
    seed = 777123
    def rnd():
        nonlocal seed
        seed = (seed * 16807) % 2147483647
        return (seed - 1) / 2147483646.0

    puffs = []
    n_puffs = 22
    for i in range(n_puffs):
        side = -1.0 if (i % 2 == 0) else 1.0
        ph = i / float(n_puffs)
        sp_x = (rnd() - 0.5) * 0.72
        rise = 0.70 + rnd() * 0.65
        curl = rnd() * 6.283185
        is_arch = (i % 3 == 0)
        obj = bpy.data.objects.new(f"BurnoutPuff_{i:02d}", mesh)
        smoke_col.objects.link(obj)
        puffs.append({
            "obj": obj, "side": side, "ph": ph, "sp_x": sp_x, "rise": rise, "curl": curl, "is_arch": is_arch,
        })

    smoke_col.hide_render = True
    smoke_col.hide_viewport = True
    return {"col": smoke_col, "puffs": puffs}


def update_burnout_smoke_rig(burnout_rig: dict, t: float, active: bool):
    col = burnout_rig["col"]
    col.hide_render = not active
    col.hide_viewport = not active
    if not active:
        return
    t_since = max(0.0, t - bar_time(13.0))
    ramp_env = smoothstep(t_since / 0.35)
    cycle_sec = 1.45
    for p in burnout_rig["puffs"]:
        u = (p["ph"] + t_since / cycle_sec) % 1.0
        grow = u ** 0.72
        swirl_x = 0.24 * math.sin(u * 5.2 + p["curl"]) * grow
        swirl_z = 0.16 * math.cos(u * 4.5 + p["curl"]) * grow
        # Blender Z-up: Rear axle at Y = +1.30, X = +-0.92; smoke curls out of rear wheel wells & billows back (+Y, +Z)!
        x = p["side"] * (0.94 + (0.85 if p["is_arch"] else 1.22) * grow) + p["sp_x"] * (0.20 + 0.55 * grow) + swirl_x
        z = max(0.16, 0.14 + (1.05 if p["is_arch"] else 1.68) * grow * p["rise"] + swirl_z)
        if p["is_arch"]:
            y = 1.24 - 0.45 * math.sin(u * math.pi * 0.85) + 1.35 * grow
        else:
            y = 1.32 + 4.35 * (u ** 0.84) + 0.28 * math.cos(p["curl"]) * (1.0 - grow)
        rad = lerp(0.32, 1.12, grow)
        alpha_env = smoothstep(u / 0.12) * (1.0 - smoothstep((u - 0.58) / 0.42)) * ramp_env
        obj = p["obj"]
        obj.location = Vector((x, y, z))
        obj.scale = Vector((rad * 1.05, rad * 1.22, rad * 0.88))
        obj.rotation_euler = Euler((p["curl"] * 0.5 + u * 1.4, p["curl"] * 0.3, p["curl"] + u * 1.8), "XYZ")
        obj.color = (alpha_env, 1.0, 1.0, 1.0)


def build_wangan_rain_data() -> dict:
    """Deterministic 3D Rainy-Night Tokyo Wangan rain streaks & crimson-lit rear-tire spray particles (B05-B11)."""
    seed = 314159
    def rnd():
        nonlocal seed
        seed = (seed * 16807) % 2147483647
        return (seed - 1) / 2147483646.0

    n_rain = 1500
    rain_base = np.zeros((n_rain, 4), dtype=np.float32)  # x0, y0, z0, speed_fac (Blender Z-up!)
    rain_col = np.zeros((n_rain, 3), dtype=np.float32)
    palette = [
        (216.0, 241.0, 255.0),
        (124.0, 216.0, 255.0),
        (255.0, 201.0, 136.0),
        (255.0, 148.0, 204.0),
    ]
    for i in range(n_rain):
        rain_base[i, 0] = (rnd() - 0.5) * 18.0
        rain_base[i, 1] = (rnd() - 0.5) * 24.0
        rain_base[i, 2] = rnd() * 7.8
        rain_base[i, 3] = 0.80 + rnd() * 0.45
        roll = rnd()
        c = palette[0] if roll < 0.52 else (palette[1] if roll < 0.76 else (palette[2] if roll < 0.90 else palette[3]))
        br = 0.50 + rnd() * 0.45
        rain_col[i, 0] = c[0] * br
        rain_col[i, 1] = c[1] * br
        rain_col[i, 2] = c[2] * br

    n_spray = 180
    spray_base = np.zeros((n_spray, 4), dtype=np.float32)
    for i in range(n_spray):
        spray_base[i, 0] = 0.0 if (i % 5 == 0) else (-1.0 if i % 2 == 0 else 1.0)
        spray_base[i, 1] = rnd()
        spray_base[i, 2] = (rnd() - 0.5) * 2.0
        spray_base[i, 3] = rnd()

    return {"rain_base": rain_base, "rain_col": rain_col, "spray_base": spray_base}


def overlay_wangan_rain_fx(img: np.ndarray, rain_data: dict, cam_obj: bpy.types.Object, t: float, speed: float) -> np.ndarray:
    """Projects 3D slanted falling rain streaks & ruby-taillight-illuminated rear-tire spray through Blender's camera."""
    h, w = img.shape[:2]
    depsgraph = bpy.context.evaluated_depsgraph_get()
    cam_mw = cam_obj.matrix_world.inverted()
    proj_m = cam_obj.calc_matrix_camera(depsgraph, x=w, y=h, scale_x=1.0, scale_y=1.0)
    mvp = np.array(proj_m @ cam_mw, dtype=np.float32)

    rb = rain_data["rain_base"]
    rc = rain_data["rain_col"]
    v_f = rb[:, 3]
    # Blender Z-up: car moves toward -Y, so rain whips backward (+Y) and falls downward (-Z)!
    rx = rb[:, 0]
    ry = ((rb[:, 1] + t * (speed * 0.72 + 4.0) * v_f + 12.0) % 24.0) - 12.0
    rz = (rb[:, 2] - t * 15.5 * v_f) % 7.8
    # Velocity-slanted raindrop tail
    tail_y = -(0.52 + speed * 0.022) * v_f
    tail_z = 0.42 * v_f
    p0 = np.stack([rx, ry, rz], axis=1)
    p1 = np.stack([rx, ry + tail_y, rz + tail_z], axis=1)

    pts = np.concatenate([p0, p1], axis=0)
    ones = np.ones((len(pts), 1), dtype=np.float32)
    hom = np.concatenate([pts, ones], axis=1) @ mvp.T
    wc = hom[:, 3]
    ndc = hom[:, :2] / np.where(np.abs(wc[:, None]) < 1e-5, 1e-5, wc[:, None])
    n = len(p0)
    w0, w1 = wc[:n], wc[n:]
    n0, n1 = ndc[:n], ndc[n:]

    valid = (w0 > 0.35) & (w1 > 0.35) & (w0 < 24.0)
    valid &= ((np.abs(n0[:, 0]) < 1.15) | (np.abs(n1[:, 0]) < 1.15))
    valid &= ((np.abs(n0[:, 1]) < 1.15) | (np.abs(n1[:, 1]) < 1.15))

    acc = np.zeros((h, w, 3), dtype=np.float32)
    if np.any(valid):
        x0 = (n0[valid, 0] * 0.5 + 0.5) * (w - 1)
        y0 = (0.5 - n0[valid, 1] * 0.5) * (h - 1)
        x1 = (n1[valid, 0] * 0.5 + 0.5) * (w - 1)
        y1 = (0.5 - n1[valid, 1] * 0.5) * (h - 1)
        # Clamp screen-space streak length <= 150px and use 160 DDA steps -> 100% solid continuous rain streaks (zero dots!)
        dx_s = x1 - x0
        dy_s = y1 - y0
        slen = np.sqrt(dx_s * dx_s + dy_s * dy_s)
        cap = np.where(slen > 150.0, 150.0 / np.maximum(slen, 1e-4), 1.0)
        dx_s = dx_s * cap
        dy_s = dy_s * cap
        cols = rc[valid] * np.clip(1.0 - w0[valid, None] / 22.0, 0.22, 1.0) * 0.58
        ts = np.linspace(0.0, 1.0, 160, dtype=np.float32)[None, :]
        fade = (1.0 - 0.82 * ts)[..., None]  # head bright -> tail fades smoothly!
        xs = np.rint(x0[:, None] + dx_s[:, None] * ts).astype(np.int32)
        ys = np.rint(y0[:, None] + dy_s[:, None] * ts).astype(np.int32)
        c_exp = np.broadcast_to(cols[:, None, :], (len(x0), 160, 3)) * fade
        for ox in (0, 1):
            xx = xs + ox
            in_b = (xx >= 0) & (xx < w) & (ys >= 0) & (ys < h)
            np.add.at(acc, (ys[in_b], xx[in_b]), c_exp[in_b] * (0.65 if ox == 0 else 0.35))
        for ch in range(3):
            acc[:, :, ch] = acc[:, :, ch] * 0.65 + _box_blur_3x3(acc[:, :, ch], passes=1) * 0.45

    # Soft rear-tire crimson taillight spray rooster-tail puffs!
    sb = rain_data["spray_base"]
    if speed > 8.0:
        lane = sb[:, 0]
        age = (sb[:, 1] + t * (1.25 + speed * 0.028)) % 1.0
        sx = lane * 0.88 + sb[:, 2] * (0.16 + age * 0.72)
        sy = 1.48 + age * (3.2 + speed * 0.13)
        sz = 0.09 + (age ** 0.72) * (0.95 + sb[:, 3] * 0.70)
        sp_pts = np.stack([sx, sy, sz], axis=1)
        s_hom = np.concatenate([sp_pts, np.ones((len(sp_pts), 1), dtype=np.float32)], axis=1) @ mvp.T
        sw = s_hom[:, 3]
        s_ndc = s_hom[:, :2] / np.where(np.abs(sw[:, None]) < 1e-5, 1e-5, sw[:, None])
        sv = (sw > 0.6) & (sw < 18.0) & (np.abs(s_ndc[:, 0]) < 1.1) & (np.abs(s_ndc[:, 1]) < 1.1)
        if np.any(sv):
            spray_buf = np.zeros((h // 4, w // 4, 3), dtype=np.float32)
            px = np.rint((s_ndc[sv, 0] * 0.5 + 0.5) * (w // 4 - 1)).astype(np.int32)
            py = np.rint((0.5 - s_ndc[sv, 1] * 0.5) * (h // 4 - 1)).astype(np.int32)
            a_v = age[sv]
            env = np.clip(a_v / 0.14, 0.0, 1.0) * (1.0 - np.clip((a_v - 0.35) / 0.65, 0.0, 1.0))
            red_glow = np.exp(-a_v * 3.1)
            sc = np.stack([
                (255.0 * red_glow + 88.0 * (1.0 - red_glow)) * env * 0.45,
                (38.0 * red_glow + 112.0 * (1.0 - red_glow)) * env * 0.45,
                (55.0 * red_glow + 148.0 * (1.0 - red_glow)) * env * 0.45,
            ], axis=1)
            ok = (px >= 0) & (px < w // 4) & (py >= 0) & (py < h // 4)
            np.add.at(spray_buf, (py[ok], px[ok]), sc[ok])
            # Blur low-res spray mist softly and upsample cleanly!
            for ch in range(3):
                spray_buf[:, :, ch] = _box_blur_3x3(spray_buf[:, :, ch], passes=6)
            spray_up = np.repeat(np.repeat(spray_buf, 4, axis=0), 4, axis=1)[:h, :w, :]
            acc += spray_up * 2.2

    return np.clip(img + acc, 0.0, 255.0)


def build_explode_table(wheel_rigs: dict) -> list:
    """Maps ALL 143 car parts into exact Blender Z-up exploded offsets matching model_metadata.json!"""
    meta = json.loads((WEB_MODELS / "model_metadata.json").read_text(encoding="utf-8"))
    offset_map = {}
    for p in meta["parts"]:
        dx, dy, dz = p["explodeOffset"]
        # Three.js Y-up -> Blender Z-up: (dx, -dz, dy)
        offset_map[p["name"]] = Vector((dx, -dz, dy))

    entries = []
    for corner, rig in wheel_rigs.items():
        s = rig["side_sign"]
        entries.append((rig["mount"], rig["base_pos"].copy(), Vector((s * 0.92, 0.0, 0.03))))
        wcol = bpy.data.collections.get(f"Wheel_{corner}")
        if wcol:
            for obj in wcol.objects:
                if obj.type == "MESH" and obj.name.startswith("Brake_Caliper"):
                    entries.append((obj, obj.location.copy(), Vector((s * 0.42, 0.0, 0.02))))

    for cname in ["01_Bodywork", "02_Cabin", "03_Aero_Kit", "04_Lights_LED"]:
        col = bpy.data.collections.get(cname)
        if not col:
            continue
        for obj in col.objects:
            if obj.type != "MESH":
                continue
            off = offset_map.get(obj.name, Vector((0.0, 0.0, 0.0)))
            entries.append((obj, obj.location.copy(), off))
    return entries


def install_y_clip_on_car_materials() -> bpy.types.Node:
    """
    Injects a clean world-Y clip switch onto all car materials so Bar 02's laser scan cleanly
    clips solid PBR metal along Y > scan_y while cyan pure-quad wireframe fills the unbuilt half!
    Returns a shared Value node `ClipY_Threshold` (set to +100.0 when inactive).
    """
    # Create a tiny node group with a shared global value we can animate/set cleanly!
    ng = bpy.data.node_groups.new("Car_LaserClip_Value", "ShaderNodeTree")
    ng.interface.new_socket(name="ClipY", in_out="OUTPUT", socket_type="NodeSocketFloat")
    val_node = ng.nodes.new("ShaderNodeValue")
    val_node.outputs[0].default_value = 100.0
    g_out = ng.nodes.new("NodeGroupOutput")
    ng.links.new(val_node.outputs[0], g_out.inputs["ClipY"])

    car_mats = set()
    for cname in ["01_Bodywork", "02_Cabin", "03_Aero_Kit", "04_Lights_LED", "05_Wheels_Tires"]:
        col = bpy.data.collections.get(cname)
        if not col:
            continue
        objs = list(col.objects)
        for ch in col.children:
            objs.extend(ch.objects)
        for o in objs:
            if o.type == "MESH":
                for m in o.data.materials:
                    if m:
                        car_mats.add(m)

    for mat in car_mats:
        if not mat.use_nodes:
            continue
        nt = mat.node_tree
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if not out or not out.inputs["Surface"].is_linked:
            continue
        orig_sock = out.inputs["Surface"].links[0].from_socket
        nt.links.remove(out.inputs["Surface"].links[0])

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        grp = nt.nodes.new("ShaderNodeGroup")
        grp.node_tree = ng
        gt = nt.nodes.new("ShaderNodeMath")
        gt.operation = "GREATER_THAN"
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        mix_sh = nt.nodes.new("ShaderNodeMixShader")

        nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Y"], gt.inputs[0])
        nt.links.new(grp.outputs["ClipY"], gt.inputs[1])
        nt.links.new(gt.outputs["Value"], mix_sh.inputs["Fac"])
        nt.links.new(orig_sock, mix_sh.inputs[1])
        nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
        nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    return val_node


def collect_car_shader_handles() -> dict:
    handles = {
        "paint_ramp": None,
        "rotor_bsdf": None,
        "rotor_heat": None,
        "drl_bsdf": None,
        "amber_bsdf": None,
        "tail_bsdf": None,
    }
    mp = bpy.data.materials.get("Mat_CarPaint_Metallic")
    if mp and mp.use_nodes:
        handles["paint_ramp"] = next((n for n in mp.node_tree.nodes if n.type == "VALTORGB"), None)
    for k, mname in [
        ("rotor_bsdf", "Mat_Brake_CarbonCeramic"),
        ("drl_bsdf", "Mat_LED_Front_White"),
        ("amber_bsdf", "Mat_LED_Front_Amber"),
        ("tail_bsdf", "Mat_LED_Rear_Crimson"),
    ]:
        m = bpy.data.materials.get(mname)
        if m and m.use_nodes:
            handles[k] = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)

    # Upgrade Mat_Brake_CarbonCeramic with physically authentic Le Mans radial molten-ember friction-ring glow:
    # Inner aluminum bell hat (r < 0.112m) stays dark gunmetal (0 emission); swept carbon-ceramic track
    # (0.115m -> 0.215m) glows deep incandescent volcanic cherry-red -> orange core with concentric thermal grooves!
    m_rot = bpy.data.materials.get("Mat_Brake_CarbonCeramic")
    bsdf = handles["rotor_bsdf"]
    if m_rot and m_rot.use_nodes and bsdf is not None:
        nt = m_rot.node_tree
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

        # r = sqrt(y^2 + z^2) in wheel-local coordinates
        y2 = nt.nodes.new("ShaderNodeMath"); y2.operation = "MULTIPLY"
        z2 = nt.nodes.new("ShaderNodeMath"); z2.operation = "MULTIPLY"
        r2 = nt.nodes.new("ShaderNodeMath"); r2.operation = "ADD"
        r_len = nt.nodes.new("ShaderNodeMath"); r_len.operation = "SQRT"
        nt.links.new(sep.outputs["Y"], y2.inputs[0]); nt.links.new(sep.outputs["Y"], y2.inputs[1])
        nt.links.new(sep.outputs["Z"], z2.inputs[0]); nt.links.new(sep.outputs["Z"], z2.inputs[1])
        nt.links.new(y2.outputs["Value"], r2.inputs[0]); nt.links.new(z2.outputs["Value"], r2.inputs[1])
        nt.links.new(r2.outputs["Value"], r_len.inputs[0])

        # Normalize r across [0.105m .. 0.220m] -> [0..1]
        rmap = nt.nodes.new("ShaderNodeMapRange")
        rmap.clamp = True
        rmap.inputs["From Min"].default_value = 0.105
        rmap.inputs["From Max"].default_value = 0.222
        nt.links.new(r_len.outputs["Value"], rmap.inputs["Value"])

        # Radial profile ramp: 0 on dark inner bell hat, molten peak across swept brake pad track, cooler outer lip
        mask_ramp = nt.nodes.new("ShaderNodeValToRGB")
        cr_m = mask_ramp.color_ramp
        cr_m.interpolation = "B_SPLINE"
        cr_m.elements[0].position = 0.00; cr_m.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        cr_m.elements[1].position = 0.10; cr_m.elements[1].color = (0.0, 0.0, 0.0, 1.0)
        e2 = cr_m.elements.new(0.26); e2.color = (0.55, 0.55, 0.55, 1.0)
        e3 = cr_m.elements.new(0.56); e3.color = (1.00, 1.00, 1.00, 1.0)
        e4 = cr_m.elements.new(0.86); e4.color = (0.68, 0.68, 0.68, 1.0)
        e5 = cr_m.elements.new(1.00); e5.color = (0.22, 0.22, 0.22, 1.0)
        nt.links.new(rmap.outputs["Result"], mask_ramp.inputs["Fac"])

        # Concentric thermal wear striations (high-frequency radial wave -> real turned carbon-ceramic rotor look!)
        freq = nt.nodes.new("ShaderNodeMath"); freq.operation = "MULTIPLY"
        freq.inputs[1].default_value = 290.0
        w_sin = nt.nodes.new("ShaderNodeMath"); w_sin.operation = "SINE"
        w_map = nt.nodes.new("ShaderNodeMapRange")
        w_map.inputs["From Min"].default_value = -1.0; w_map.inputs["From Max"].default_value = 1.0
        w_map.inputs["To Min"].default_value = 0.72; w_map.inputs["To Max"].default_value = 1.08
        nt.links.new(r_len.outputs["Value"], freq.inputs[0])
        nt.links.new(freq.outputs["Value"], w_sin.inputs[0])
        nt.links.new(w_sin.outputs["Value"], w_map.inputs["Value"])

        # Combine radial mask * thermal grooves -> heat factor
        band = nt.nodes.new("ShaderNodeMath"); band.operation = "MULTIPLY"
        nt.links.new(mask_ramp.outputs["Color"], band.inputs[0])
        nt.links.new(w_map.outputs["Result"], band.inputs[1])

        # Physically rich volcanic cherry-red -> glowing orange blackbody color ramp (stays deeply saturated under AgX!)
        col_ramp = nt.nodes.new("ShaderNodeValToRGB")
        cr_c = col_ramp.color_ramp
        cr_c.elements[0].position = 0.00; cr_c.elements[0].color = (0.18, 0.002, 0.000, 1.0)
        cr_c.elements[1].position = 0.45; cr_c.elements[1].color = (0.85, 0.014, 0.001, 1.0)
        ec2 = cr_c.elements.new(0.82); ec2.color = (1.00, 0.055, 0.003, 1.0)
        ec3 = cr_c.elements.new(1.00); ec3.color = (1.00, 0.140, 0.010, 1.0)
        nt.links.new(band.outputs["Value"], col_ramp.inputs["Fac"])

        # Master heat intensity Value node driven per-frame (0.0 normally, ~1.25 peak on B16/B18!)
        heat_val = nt.nodes.new("ShaderNodeValue")
        heat_val.outputs[0].default_value = 0.0
        str_mul = nt.nodes.new("ShaderNodeMath"); str_mul.operation = "MULTIPLY"
        nt.links.new(band.outputs["Value"], str_mul.inputs[0])
        nt.links.new(heat_val.outputs[0], str_mul.inputs[1])

        nt.links.new(col_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        nt.links.new(str_mul.outputs["Value"], bsdf.inputs["Emission Strength"])
        handles["rotor_heat"] = heat_val

    return handles


LIVERIES = {
    "silver":        ((0.054, 0.062, 0.076, 1.0), (0.022, 0.026, 0.034, 1.0)),  # Deep Dual-Clearcoat Metallic Slate (V=0.034-0.076, NO chrome!)
    "silver_bright": ((0.136, 0.152, 0.178, 1.0), (0.168, 0.186, 0.216, 1.0)),
    "crimson":       ((0.240, 0.009, 0.014, 1.0), (0.480, 0.018, 0.025, 1.0)),
    "stealth":       ((0.008, 0.009, 0.012, 1.0), (0.020, 0.023, 0.029, 1.0)),
    "pearl":         ((0.680, 0.710, 0.750, 1.0), (0.880, 0.905, 0.935, 1.0)),
}


def set_livery(handles: dict, name: str):
    ramp = handles["paint_ramp"]
    if ramp is None:
        return
    c0, c1 = LIVERIES.get(name, LIVERIES["silver"])
    ramp.color_ramp.elements[0].color = c0
    ramp.color_ramp.elements[1].color = c1


def apply_world_mood(scene: bpy.types.Scene, rig: dict, mood: str, studio_scale: float = 1.0):
    active_map = {
        "dark": "Env_01_PitHangar",
        "neon": "Env_02_Wangan_Expressway",
        "white": "Env_03_Architectural_Pavilion",
        "gold": "Env_04_Sunset_Bridge",
        "twilight": "Env_04_Sunset_Bridge",
    }
    target_col = active_map[mood]
    for cn in ["Env_01_PitHangar", "Env_02_Wangan_Expressway", "Env_03_Architectural_Pavilion", "Env_04_Sunset_Bridge"]:
        c = bpy.data.collections.get(cn)
        if c:
            vis = (cn == target_col)
            c.hide_render = not vis
            c.hide_viewport = not vis

    rig["env_node"].image = rig["hdris"][mood]
    rig["sweep_data"].energy = 0.0

    if mood == "dark":
        rig["map_node"].inputs["Rotation"].default_value = (0.0, 0.0, math.radians(20.0))
        rig["bg_node"].inputs["Strength"].default_value = 0.28 * clamp(studio_scale, 0.02, 1.25)
        rig["sun_data"].energy = 0.0
        rig["cab_data"].energy = 3.5 * clamp(studio_scale, 0.05, 1.2)
        scene.view_settings.exposure = 0.25
        for bsdf, base_e in rig["hangar_leds"]:
            bsdf.inputs["Emission Strength"].default_value = base_e * clamp(studio_scale, 0.01, 1.25)
    elif mood == "neon":
        # Rotate bright horizon haze away from forward -Y chase direction & keep Tokyo midnight sky deeply dark!
        rig["map_node"].inputs["Rotation"].default_value = (0.0, 0.0, math.radians(175.0))
        rig["bg_node"].inputs["Strength"].default_value = 0.085 * studio_scale
        rig["sun_data"].energy = 0.0
        rig["cab_data"].energy = 2.8
        scene.view_settings.exposure = 0.28
        for bsdf, base_e in rig["hangar_leds"]:
            bsdf.inputs["Emission Strength"].default_value = base_e
    elif mood == "white":
        rig["map_node"].inputs["Rotation"].default_value = (0.0, 0.0, math.radians(55.0))
        rig["bg_node"].inputs["Strength"].default_value = 0.85
        rig["sun_data"].energy = 3.6
        rig["sun_data"].color = (1.0, 0.94, 0.84)
        rig["sun_obj"].rotation_euler = (0.88, -0.42, 0.65)
        rig["cab_data"].energy = 4.0
        scene.view_settings.exposure = -0.15
    elif mood == "gold":
        rig["map_node"].inputs["Rotation"].default_value = (0.0, 0.0, math.radians(72.0))
        rig["bg_node"].inputs["Strength"].default_value = 0.78 * studio_scale
        rig["sun_data"].energy = 5.2 * studio_scale
        rig["sun_data"].color = (1.0, 0.46, 0.14)
        rig["sun_obj"].rotation_euler = (1.38, 0.12, 1.35)
        rig["cab_data"].energy = 2.5
        scene.view_settings.exposure = -0.25
        if rig["bridge_led_bsdf"]:
            rig["bridge_led_bsdf"].inputs["Emission Color"].default_value = (1.0, 0.62, 0.20, 1.0)
            rig["bridge_led_bsdf"].inputs["Emission Strength"].default_value = 3.6
    else:  # twilight
        rig["map_node"].inputs["Rotation"].default_value = (0.0, 0.0, math.radians(22.0))
        rig["bg_node"].inputs["Strength"].default_value = 0.52 * studio_scale
        rig["sun_data"].energy = 0.95 * studio_scale
        rig["sun_data"].color = (0.58, 0.56, 1.0)
        rig["sun_obj"].rotation_euler = (1.28, -0.22, -0.75)
        rig["cab_data"].energy = 3.0
        scene.view_settings.exposure = 0.15
        if rig["bridge_led_bsdf"]:
            rig["bridge_led_bsdf"].inputs["Emission Color"].default_value = (0.10, 0.78, 1.0, 1.0)
            rig["bridge_led_bsdf"].inputs["Emission Strength"].default_value = 7.5


def point_camera_with_roll(
    cam_obj: bpy.types.Object,
    eye_t: tuple,
    look_t: tuple,
    lens_mm: float,
    roll_deg: float,
    fov_delta_deg: float = 0.0,
    pull_back_m: float = 0.0,
):
    eye = Vector(eye_t)
    look = Vector(look_t)
    if abs(pull_back_m) > 1e-4:
        back_dir = (eye - look).normalized()
        eye = eye + back_dir * pull_back_m
    cam_obj.location = eye
    direction = (look - eye).normalized()
    # Handle near-vertical 90-degree bird's-eye top-down cleanly (B11)!
    if abs(direction.z) > 0.990:
        # Blender's default camera already looks straight down (-Z); rotating 180 deg around Z aligns
        # top of frame (+Y_cam) along car nose (-Y_world) while keeping -Z_cam pointing straight down at the car!
        quat = Euler((0.0, 0.0, math.pi), "XYZ").to_quaternion()
    else:
        quat = direction.to_track_quat("-Z", "Y")
    if abs(roll_deg) > 1e-4:
        # Match Three.js camera.up.applyAxisAngle(dir, +roll) -> rotate camera around local +Z by -roll
        roll_q = Euler((0.0, 0.0, math.radians(-roll_deg)), "XYZ").to_quaternion()
        quat = quat @ roll_q
    cam_obj.rotation_mode = "QUATERNION"
    cam_obj.rotation_quaternion = quat
    if abs(fov_delta_deg) > 1e-4:
        base_fov_deg = 2.0 * math.degrees(math.atan(SENSOR_H_MM / (2.0 * lens_mm)))
        eff_fov_rad = math.radians(clamp(base_fov_deg + fov_delta_deg, 8.0, 120.0))
        cam_obj.data.lens = SENSOR_H_MM / (2.0 * math.tan(0.5 * eff_fov_rad))
    else:
        cam_obj.data.lens = lens_mm


# ==============================================================================
# 5. Sub-Frame Motion-Blur Evaluation & Keyframing Engine (Zero Cross-Cut Smear!)
# ==============================================================================
def eval_single_cam(bar_idx: int, u: float, t: float, sub_panel: str = "full") -> tuple:
    """
    Returns (eye_b, look_b, lens_mm, roll_deg) strictly matching previz_v3.js for any u (including slightly outside [0,1]).
    """
    if bar_idx == 0:
        return (lerpB((-5.7, -6.9, 1.08), (-6.2, -7.2, 1.18), u), (0.0, -0.1, 0.48), 62.0, 0.0)
    if bar_idx == 1:
        dive = expo_in((u - 0.72) / 0.28) if u > 0.72 else 0.0
        glide = smoothstep(min(1.0, u / 0.72)) if u >= 0.0 else 0.0
        eye_base = lerpB((-1.95, -3.50, 0.34), (-1.35, -3.15, 0.34), glide)
        eye_fin = lerpB(eye_base, (-0.72, -2.28, 0.31), dive)
        return (eye_fin, (-0.62, -2.14, 0.30), lerp(64.0, 38.0, dive), lerp(-2.0, 5.0, dive))
    if bar_idx == 2:
        s = smoothstep(u) if 0.0 <= u <= 1.0 else clamp(u, -0.05, 1.05)
        return (lerpB((-4.2, -4.4, 1.45), (-4.8, 1.2, 1.55), s), (0.0, -0.2, 0.56), 52.0, lerp(-2.0, 2.0, u))
    if bar_idx == 3:
        if sub_panel == "B03_A":
            ul = u / 0.50
            whip = expo_out(ul)
            return (lerpB((-2.4, -0.90, 1.35), (-2.15, -0.90, 0.24), whip), (-0.88, -0.90, 0.22), 66.0, lerp(-6.0, 2.0, whip))
        ul = (u - 0.50) / 0.50
        sr = whip_end(ul, 0.45)
        ang = lerp(-0.35, 0.35, sr)
        return ((-0.848 - 1.85 * math.cos(ang), -1.44 - 1.85 * math.sin(ang), 0.36), (-0.848, -1.44, 0.34), 66.0, 0.0)
    if bar_idx == 4:
        uz = smoothstep(u) if 0.0 <= u <= 1.0 else u
        dist_z = lerp(2.55, 6.45, uz)
        return ((0.0, -2.35 - dist_z, lerp(0.34, 0.48, uz)), (0.0, -1.65, 0.36), lerp(32.0, 84.0, uz), 0.0)
    if bar_idx == 5:
        sr = speed_ramp(u, 0.22, 0.22)
        ang = lerp(-0.74, -0.44, sr)
        rad = lerp(5.75, 5.15, sr)
        return ((rad * math.sin(ang), -rad * math.cos(ang), lerp(0.54, 0.86, sr)), (0.18, 0.65, 0.68), 35.0, lerp(-5.0, -1.5, sr))
    if bar_idx == 6:
        sr = speed_ramp(u, 0.25, 0.22)
        return (lerpB((-3.1, -1.95, 0.28), (-3.3, 1.55, 0.48), sr), lerpB((-0.88, -1.2, 0.28), (-0.88, 1.2, 0.46), sr), 42.0, lerp(4.0, -3.5, sr))
    if bar_idx == 7:
        sr = whip_end(u, 0.50)
        ang = lerp(-0.85, -2.35, sr)
        rad = lerp(5.6, 5.0, sr)
        return ((rad * math.sin(ang), -rad * math.cos(ang), lerp(2.75, 1.25, sr)), (0.0, 0.35, 0.64), 38.0, lerp(-12.0, 14.0, sr))
    if bar_idx == 8:
        if sub_panel == "P1":
            return (lerpB((-1.85, -3.55, 0.36), (-1.55, -3.45, 0.38), u), (-0.62, -2.14, 0.30), 42.0, -3.0)
        if sub_panel == "P2":
            return (lerpB((2.15, 3.35, 1.48), (1.85, 3.05, 1.28), u), (0.15, 2.08, 1.08), 42.0, 3.0)
        if sub_panel == "P3":
            return (lerpB((-0.8, 4.8, 0.32), (0.8, 4.6, 0.38), u), (0.0, 2.25, 0.44), 38.0, 0.0)
        return ((4.6, 5.2, 0.88), (0.0, 0.25, 0.52), 52.0, 4.0)
    if bar_idx in (9, 10):
        u2 = (t - bar_time(9.0)) / (2.0 * BAR)
        if u2 < 0.50:
            s = smoothstep(u2 / 0.50)
            ang = lerp(0.68, 0.06, s)
            rad = lerp(5.45, 4.60, s)
            return ((rad * math.sin(ang), rad * math.cos(ang) + 0.35, lerp(0.96, 0.56, s)), (0.0, 1.25, 0.64), 36.0, lerp(2.5, 0.0, s))
        s = speed_ramp((u2 - 0.50) / 0.50, 0.20, 0.18)
        return (lerpB((0.34, 4.95, 0.56), (-0.90, 3.60, 0.50), s), (0.0, 2.20, 0.52), lerp(36.0, 48.0, s), lerp(0.0, -3.2, s))
    if bar_idx == 11:
        sr = whip_end(u, 0.55)
        return ((0.001, -0.05, lerp(8.2, 7.2, sr)), (0.0, -0.05, 0.45), 50.0, lerp(0.0, 90.0, sr))
    if bar_idx == 12:
        ang = lerp(-0.92, -0.48, u)
        rad = lerp(8.2, 7.5, u)
        return ((rad * math.sin(ang), -rad * math.cos(ang), lerp(2.1, 1.55, u)), (0.0, 0.0, 0.65), 48.0, lerp(-2.0, 2.0, u))
    if bar_idx == 13:
        sr = speed_ramp(u, 0.22, 0.22)
        ang = lerp(0.55, 0.90, sr)
        rad = lerp(6.7, 6.0, sr)
        return ((rad * math.sin(ang), -rad * math.cos(ang), lerp(0.48, 0.88, sr)), (0.0, -0.15, 0.48), 52.0, lerp(5.0, 1.5, sr))
    if bar_idx == 14:
        sr = smoothstep(u) if 0.0 <= u <= 1.0 else u
        ang = lerp(-0.95, -0.52, sr)
        rad = lerp(7.2, 6.2, sr)
        return ((rad * math.sin(ang), -rad * math.cos(ang), lerp(2.55, 1.05, sr)), (0.0, -0.10, 0.48), 52.0, lerp(-4.0, 1.0, sr))
    if bar_idx == 15:
        sub = int(sub_panel[-1])
        su = u * 4.0 - sub
        if sub == 0:
            return (lerpB((-1.85, -3.45, 0.35), (-1.55, -3.35, 0.38), su), (-0.55, -2.18, 0.30), 62.0, -4.0)
        if sub == 1:
            return (lerpB((-1.55, -2.25, 1.15), (-1.25, -1.45, 1.25), su), (0.0, -1.25, 0.68), 60.0, 4.0)
        if sub == 2:
            return (lerpB((2.1, 3.2, 1.45), (1.8, 2.8, 1.22), su), (0.15, 2.08, 1.06), 62.0, -4.0)
        return (lerpB((-1.0, 4.9, 0.30), (0.8, 4.7, 0.36), su), (0.0, 2.25, 0.44), 54.0, 3.0)
    if bar_idx == 16:
        if sub_panel == "B16_A":
            ul = u / 0.50
            return (lerpB((-2.55, -1.62, 0.35), (-2.42, -1.28, 0.37), ul), (-0.848, -1.44, 0.34), 64.0, -3.0)
        ul = (u - 0.50) / 0.50
        return (lerpB((-2.65, 1.12, 0.37), (-2.52, 1.46, 0.39), ul), (-0.858, 1.30, 0.36), 64.0, 3.0)
    if bar_idx == 17:
        if sub_panel == "TOP":
            return (lerpB((-11.2, -0.75, 0.56), (-11.2, 0.75, 0.62), u), (0.0, 0.0, 0.50), 54.0, 0.0)
        ang = lerp(0.55, 0.85, u)
        rad = lerp(7.4, 6.6, u)
        return ((rad * math.sin(ang), rad * math.cos(ang), lerp(0.55, 0.88, u)), (0.0, 0.25, 0.52), 42.0, 4.0)
    if bar_idx in (18, 19):
        u2 = (t - bar_time(18.0)) / (2.0 * BAR)
        if u2 < 0.50:
            s = smoothstep(u2 / 0.50)
            ang = lerp(2.2, 0.75, s)
            rad = lerp(7.1, 6.6, s)
            return ((rad * math.sin(ang), -rad * math.cos(ang), lerp(0.68, 0.95, s)), (0.0, 0.0, 0.48), 54.0, lerp(3.5, 0.0, s))
        s = smoothstep((u2 - 0.50) / 0.50)
        ang = lerp(-0.56, -0.74, s)
        rad = lerp(6.6, 7.5, s)
        return ((rad * math.sin(ang), -rad * math.cos(ang), lerp(0.65, 1.48, s)), (0.0, -0.06, 0.48), 58.0, 0.0)
    # Bar 20
    s = smoothstep(u) if 0.0 <= u <= 1.0 else u
    return (lerpB((0.0, -6.5, 0.60), (0.0, -7.1, 0.66), s), (0.0, -0.65, 0.44), 66.0, 0.0)


def keyframe_subframe_motion(
    scene: bpy.types.Scene,
    cam_obj: bpy.types.Object,
    sprung_rig: bpy.types.Object,
    wheel_rigs: dict,
    tile_pools: dict,
    explode_entries: list,
    bar_idx: int,
    t0: float,
    t1: float,
    t_mid: float,
    fps: float,
    sub_panel: str,
    explode_fn=None,
    wangan_fx: dict = None,
):
    """
    Keys clean continuous 3-frame motion (frames 1, 2, 3; renders at frame 2) for camera (with FH6/NFS
    dual-band physics + Camera DOF), SprungChassisRig GT3 suspension, 2-level Euler wheels,
    scrolling modular tiles + overhead streetlamp spots, true 3D refractive rain clouds (motion-blurred!),
    time-scrolling volumetric tire spray, and optional exploded parts!
    """
    dt = 1.0 / fps
    dist_mid = get_dist(t_mid)
    speed_mid = speed_at(t_mid)
    susp_mid = eval_suspension_physics(t_mid, bar_idx, dist_mid, speed_mid)
    # High-freq parallel aero micro-tremor evaluated once at t_mid so 24fps shutter blur never smudges car edges!
    shake_mid = eval_camera_shake(t_mid, bar_idx, speed_mid, susp_mid["joint_kick"])
    base_wangan = dist_mid % WANGAN_TILE_LEN
    base_bridge = (dist_mid + BRIDGE_PHASE) % BRIDGE_TILE_LEN

    is_wangan_bar = (5 <= bar_idx <= 11)
    # Clear previous keyframes cleanly
    clear_objs = [cam_obj, sprung_rig] + [r["spin"] for r in wheel_rigs.values()] + tile_pools.get("wangan", []) + tile_pools.get("bridge", [])
    if wangan_fx:
        for k in ("lamp_rig", "rain_near", "rain_wide"):
            if wangan_fx.get(k):
                clear_objs.append(wangan_fx[k])
    for obj in clear_objs:
        if obj.animation_data:
            obj.animation_data_clear()
    if cam_obj.data.animation_data:
        cam_obj.data.animation_data_clear()

    # Smooth modulo-wrapped base positions for 3D refractive rain clouds (zero wrap-jump inside 3-frame shutter!)
    rain_near_base_y = (dist_mid * 0.55) % 8.0 - 4.0
    rain_near_base_z = -(t_mid * 13.5) % 2.4 + 1.2
    rain_wide_base_y = (dist_mid * 0.62) % 12.0 - 6.0
    rain_wide_base_z = -(t_mid * 15.0) % 3.6 + 1.8

    # Scroll volumetric tire-spray 3D noise backward along reverse car travel direction (+Y -> -Y in object texture)!
    if wangan_fx and wangan_fx.get("spray_map") is not None and is_wangan_bar:
        wangan_fx["spray_map"].inputs["Location"].default_value = (0.0, -dist_mid * 0.85, 0.0)

    span = max(1e-4, t1 - t0)
    look_mid_dof = (0.0, 0.0, 0.55)
    for kf, d_t in [(1, -dt), (2, 0.0), (3, dt)]:
        t_k = t_mid + d_t
        t_clamped = clamp(t_k, 0.0, DUR)
        u_k = (t_k - t0) / span
        dist_k = get_dist(t_clamped)
        speed_k = speed_at(t_clamped)
        susp_k = eval_suspension_physics(t_clamped, bar_idx, dist_k, speed_k)
        sh_k = eval_camera_shake(t_clamped, bar_idx, speed_k, susp_k["joint_kick"])

        # Camera trajectory + smooth Band A chase float + constant-per-frame Band B parallel aero micro-tremor!
        eye0, look0, lens, roll = eval_single_cam(bar_idx, u_k, t_k, sub_panel=sub_panel)
        if kf == 2:
            look_mid_dof = look0
        eye = (
            eye0[0] + sh_k["fl_x"] + shake_mid["bz_x"],
            eye0[1] + sh_k["fl_y"] + shake_mid["bz_y"],
            eye0[2] + sh_k["fl_z"] + shake_mid["bz_z"],
        )
        look = (
            look0[0] + sh_k["lfl_x"] + shake_mid["lbz_x"],
            look0[1] + sh_k["lfl_y"] + shake_mid["lbz_y"],
            look0[2] + sh_k["lfl_z"] + shake_mid["lbz_z"],
        )
        point_camera_with_roll(
            cam_obj, eye, look, lens, roll + shake_mid["roll_deg"],
            fov_delta_deg=sh_k["fov_delta_deg"], pull_back_m=sh_k["pull_back_m"],
        )
        cam_obj.keyframe_insert("location", frame=kf)
        cam_obj.keyframe_insert("rotation_quaternion", frame=kf)
        cam_obj.data.keyframe_insert("lens", frame=kf)

        # Sprung Chassis Suspension Rig (01_Bodywork + 02_Cabin + 03_Aero_Kit + 04_Lights_LED + Real Headlight/Taillight Lights!)
        sprung_rig.location = Vector((0.0, -0.07, 0.42 + susp_k["heave_z"]))
        sprung_rig.rotation_euler = Euler((susp_k["pitch_rad"], -susp_k["roll_rad"], 0.0), "XYZ")
        sprung_rig.keyframe_insert("location", frame=kf)
        sprung_rig.keyframe_insert("rotation_euler", frame=kf)

        # Front wheels roll strictly with dist_k (0 in B04/B12/B13/B14); Rear wheels add fierce RWD burnout spin in B13-B14!
        delta_dist = dist_k - dist_mid
        burn_theta = get_burnout_rear_angle(t_clamped) * 0.24  # crisp spoke motion blur at 24fps!
        for rig in wheel_rigs.values():
            theta = (dist_k * 0.145) / rig["radius"]
            if rig["is_rear"]:
                theta += burn_theta
            rig["spin"].rotation_euler = Euler((rig["side_sign"] * theta, 0.0, 0.0), "XYZ")
            rig["spin"].keyframe_insert("rotation_euler", frame=kf)

        # Seamless continuous scrolling of 13 Wangan (-204m..+108m) & 9 Bridge (-198m..+126m) tiles (ZERO pop-in!)
        w_shift = base_wangan + delta_dist
        for idx, tr in enumerate(tile_pools.get("wangan", [])):
            tr.location.y = (idx - 8) * WANGAN_TILE_LEN + w_shift
            tr.keyframe_insert("location", frame=kf)

        # Scroll overhead streetlamp spots & animate 3D refractive glass raindrop clouds across sub-frames for true Motion Blur!
        if wangan_fx and is_wangan_bar:
            if wangan_fx.get("lamp_rig"):
                wangan_fx["lamp_rig"].location = Vector((0.0, w_shift, 0.0))
                wangan_fx["lamp_rig"].keyframe_insert("location", frame=kf)
            if wangan_fx.get("rain_near"):
                wangan_fx["rain_near"].location = Vector((0.0, rain_near_base_y + delta_dist * 0.55, rain_near_base_z - 13.5 * d_t))
                wangan_fx["rain_near"].keyframe_insert("location", frame=kf)
            if wangan_fx.get("rain_wide"):
                wangan_fx["rain_wide"].location = Vector((0.0, rain_wide_base_y + delta_dist * 0.62, rain_wide_base_z - 15.0 * d_t))
                wangan_fx["rain_wide"].keyframe_insert("location", frame=kf)

        b_shift = base_bridge + delta_dist
        for idx, tr in enumerate(tile_pools.get("bridge", [])):
            tr.location.y = (idx - 5) * BRIDGE_TILE_LEN + b_shift
            tr.keyframe_insert("location", frame=kf)

    # Camera Depth of Field during B05-B11: locks sharp focus onto car body (F-Stop 2.2 -> creamy bokeh on distant towers!)
    if wangan_fx and is_wangan_bar and wangan_fx.get("dof_target"):
        dof_t = wangan_fx["dof_target"]
        if bar_idx == 8 and sub_panel in ("P1", "P2", "P3"):
            dof_t.location = Vector(look_mid_dof)
        elif bar_idx in (9, 10):
            dof_t.location = Vector((0.0, 1.55, 0.54))  # Pin rear haunches, OLED tailbar & AETHER wordmark tack-sharp!
        elif bar_idx == 5:
            dof_t.location = Vector((-0.35, -0.65, 0.50))  # Pin front 3/4 fender, side flank & headlights tack-sharp!
        else:
            dof_t.location = Vector((0.0, 0.0, 0.52))
        cam_obj.data.dof.use_dof = True
        cam_obj.data.dof.focus_object = dof_t
        cam_obj.data.dof.aperture_fstop = 2.2  # Strictly inside 1.8-2.8!
    else:
        cam_obj.data.dof.use_dof = False

    # Exploded displacement (keyed on Bar 12 only so Bar 12's slam reassembly gets crisp motion blur!)
    if explode_fn is not None:
        for obj, base_pos, off in explode_entries:
            if obj.animation_data:
                obj.animation_data_clear()
        for kf, d_t in [(1, -dt), (2, 0.0), (3, dt)]:
            u_k = clamp01((t_mid + d_t - t0) / span)
            amt = explode_fn(u_k)
            for obj, base_pos, off in explode_entries:
                obj.location = base_pos + off * amt
                obj.keyframe_insert("location", frame=kf)
    else:
        for obj, base_pos, _ in explode_entries:
            if obj.animation_data:
                obj.animation_data_clear()
            obj.location = base_pos

    scene.frame_set(2)


def load_png_rgb_float(path: Path) -> np.ndarray:
    """Reads PNG into top-to-bottom (H, W, 3) float32 [0..255] via built-in bpy.data.images."""
    img = bpy.data.images.load(str(path), check_existing=False)
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    arr = buf.reshape((h, w, 4))[::-1, :, :3] * 255.0
    return arr


def save_png_rgb_float(arr_top_down: np.ndarray, out_path: Path):
    """Saves top-to-bottom (H, W, 3) float32 [0..255] cleanly to sRGB PNG via built-in bpy.data.images."""
    h, w = arr_top_down.shape[:2]
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(arr_top_down[::-1, :, :] / 255.0, 0.0, 1.0)
    bimg = bpy.data.images.new("_tmp_save_img", width=w, height=h, alpha=False)
    bimg.colorspace_settings.name = "sRGB"
    bimg.pixels.foreach_set(rgba.ravel())
    bimg.filepath_raw = str(out_path)
    bimg.file_format = "PNG"
    bimg.save()
    bpy.data.images.remove(bimg)


def render_pass_rgb(scene: bpy.types.Scene, w: int, h: int, tmp_path: Path) -> np.ndarray:
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.filepath = str(tmp_path)
    bpy.ops.render.render(write_still=True)
    return load_png_rgb_float(tmp_path)


def composite_alpha_over(bg_rgb: np.ndarray, fg_rgba: np.ndarray) -> np.ndarray:
    a = (fg_rgba[:, :, 3:4].astype(np.float32) / 255.0)
    fg = fg_rgba[:, :, :3].astype(np.float32)
    return bg_rgb * (1.0 - a) + fg * a


# ==============================================================================
# 6. Master Per-Frame Director Renderer (All 21 Bars & All 12 Transitions!)
# ==============================================================================
def render_film_frame(
    frame_idx: int,
    fps: float,
    res_x: int,
    res_y: int,
    scene: bpy.types.Scene,
    cam_obj: bpy.types.Object,
    rig: dict,
    handles: dict,
    sprung_rig: bpy.types.Object,
    burnout_rig: dict,
    wangan_fx: dict,
    wheel_rigs: dict,
    tile_pools: dict,
    explode_entries: list,
    clip_y_val: bpy.types.Node,
    wire_parts: list,
    out_path: Path,
):
    t = clamp((frame_idx + 0.5) / fps, 0.0, DUR)
    bar_float = 0.0 if t < T_BAR0 else (t - T_BAR0) / BAR
    bar_idx = int(clamp(math.floor(bar_float), 0, 20))
    t0 = 0.0 if bar_idx == 0 else bar_time(bar_idx)
    t1 = DUR if bar_idx == 20 else bar_time(bar_idx + 1)
    u = clamp01((t - t0) / max(1e-4, t1 - t0))

    # Reset per-frame defaults
    clip_y_val.outputs[0].default_value = 100.0
    rig["laser_bar"].hide_render = True
    update_burnout_smoke_rig(burnout_rig, t, active=(bar_idx in (13, 14)))
    is_wangan_bar = (5 <= bar_idx <= 11)
    if wangan_fx and wangan_fx.get("col"):
        wangan_fx["col"].hide_render = not is_wangan_bar
        wangan_fx["col"].hide_viewport = not is_wangan_bar
    set_livery(handles, "silver" if is_wangan_bar else "silver_bright")
    if handles["rotor_heat"]:
        handles["rotor_heat"].outputs[0].default_value = 0.0
    elif handles["rotor_bsdf"]:
        handles["rotor_bsdf"].inputs["Emission Strength"].default_value = 0.0
    if handles["drl_bsdf"]:
        handles["drl_bsdf"].inputs["Emission Strength"].default_value = 18.0
    if handles["amber_bsdf"]:
        handles["amber_bsdf"].inputs["Emission Strength"].default_value = 14.0
    if handles["tail_bsdf"]:
        handles["tail_bsdf"].inputs["Emission Strength"].default_value = 22.0

    flash_op = 0.0
    flash_rgb = np.array([255.0, 255.0, 255.0], dtype=np.float32)
    tmp_p = TMP_DIR / "current_pass.png"
    spd = speed_at(t)

    # --- Dispatch Exact Bar Choreography ---
    if bar_idx == 0:
        apply_world_mood(scene, rig, "dark", 0.22 + 0.68 * smoothstep(u))
        rig["sweep_data"].energy = 520.0 * smoothstep(u)
        rig["sweep_obj"].location = Vector((0.0, lerp(-2.8, 2.4, u), 4.6))
        drl = smoothstep((u - 0.42) / 0.25)
        if handles["drl_bsdf"]:
            handles["drl_bsdf"].inputs["Emission Strength"].default_value = 19.0 * drl
        if handles["amber_bsdf"]:
            handles["amber_bsdf"].inputs["Emission Strength"].default_value = 14.0 * smoothstep((u - 0.62) / 0.22)
        keyframe_subframe_motion(scene, cam_obj, sprung_rig, wheel_rigs, tile_pools, explode_entries, 0, t0, t1, t, fps, "full")
        img = render_pass_rgb(scene, res_x, res_y, tmp_p)

    elif bar_idx == 1:
        apply_world_mood(scene, rig, "dark", 0.90)
        dive = expo_in((u - 0.72) / 0.28) if u > 0.72 else 0.0
        flash_op = (dive ** 1.6) * 0.96
        keyframe_subframe_motion(scene, cam_obj, sprung_rig, wheel_rigs, tile_pools, explode_entries, 1, t0, t1, t, fps, "full")
        img = render_pass_rgb(scene, res_x, res_y, tmp_p)

    elif bar_idx == 2:
        # Diagonal Cyan Pure-Quad Wireframe Laser Wipe!
        apply_world_mood(scene, rig, "dark", 0.95)
        flash_op = ((1.0 - clamp01(u / 0.16)) ** 2.0) * 0.85
        scan_y = lerp(-2.65, 2.65, smoothstep(u))  # Nose (-2.65) -> Tail (+2.65) in Blender Y!
        clip_y_val.outputs[0].default_value = scan_y
        rig["laser_bar"].hide_render = not (0.02 < u < 0.96)
        rig["laser_bar"].location = Vector((0.0, scan_y, 1.38))
        keyframe_subframe_motion(scene, cam_obj, sprung_rig, wheel_rigs, tile_pools, explode_entries, 2, t0, t1, t, fps, "full")
        img = render_pass_rgb(scene, res_x, res_y, tmp_p)
        wire_rgba = render_wireframe_overlay_rgba(wire_parts, cam_obj, res_x, res_y, explode_amt=0.0, clip_y_min=scan_y - 0.05, alpha_scale=0.78)
        img = composite_alpha_over(img, wire_rgba)

    elif bar_idx == 3:
        apply_world_mood(scene, rig, "dark", 0.98)
        sub_p = "B03_A" if u < 0.50 else "B03_B"
        keyframe_subframe_motion(scene, cam_obj, sprung_rig, wheel_rigs, tile_pools, explode_entries, 3, t0, t1, t, fps, sub_p)
        img = render_pass_rgb(scene, res_x, res_y, tmp_p)

    elif bar_idx == 4:
        apply_world_mood(scene, rig, "dark", lerp(0.85, 0.25, u))
        keyframe_subframe_motion(scene, cam_obj, sprung_rig, wheel_rigs, tile_pools, explode_entries, 4, t0, t1, t, fps, "full")
        img = render_pass_rgb(scene, res_x, res_y, tmp_p)

    elif bar_idx in (5, 6, 7):
        apply_world_mood(scene, rig, "neon", 1.0)
        if bar_idx == 5:
            flash_op = ((1.0 - clamp01(u / 0.14)) ** 2.2) * 0.65
        keyframe_subframe_motion(scene, cam_obj, sprung_rig, wheel_rigs, tile_pools, explode_entries, bar_idx, t0, t1, t, fps, "full", wangan_fx=wangan_fx)
        img = render_pass_rgb(scene, res_x, res_y, tmp_p)

    elif bar_idx == 8:
        # Bilibili 3-Column Beat Triptych -> Beat 4 Fuses Full Widescreen!
        apply_world_mood(scene, rig, "neon", 1.0)
        beat_num = int(u * 4.0)
        if beat_num < 3:
            col_w = res_x // 3
            img = np.full((res_y, res_x, 3), 5.0, dtype=np.float32)
            keyframe_subframe_motion(scene, cam_obj, sprung_rig, wheel_rigs, tile_pools, explode_entries, 8, t0, t1, t, fps, "P1", wangan_fx=wangan_fx)
            img[:, 0:col_w, :] = render_pass_rgb(scene, col_w, res_y, tmp_p)
            if beat_num >= 1:
                keyframe_subframe_motion(scene, cam_obj, sprung_rig, wheel_rigs, tile_pools, explode_entries, 8, t0, t1, t, fps, "P2", wangan_fx=wangan_fx)
                img[:, col_w:col_w * 2, :] = render_pass_rgb(scene, col_w, res_y, tmp_p)
            if beat_num >= 2:
                w3 = res_x - col_w * 2
                keyframe_subframe_motion(scene, cam_obj, sprung_rig, wheel_rigs, tile_pools, explode_entries, 8, t0, t1, t, fps, "P3", wangan_fx=wangan_fx)
                img[:, col_w * 2:res_x, :] = render_pass_rgb(scene, w3, res_y, tmp_p)
            img[:, col_w - 2:col_w + 2, :] = 6.0
            img[:, col_w * 2 - 2:col_w * 2 + 2, :] = 6.0
        else:
            flash_op = ((1.0 - clamp01((u - 0.75) / 0.12)) ** 2.0) * 0.45
            keyframe_subframe_motion(scene, cam_obj, sprung_rig, wheel_rigs, tile_pools, explode_entries, 8, t0, t1, t, fps, "FULL", wangan_fx=wangan_fx)
            img = render_pass_rgb(scene, res_x, res_y, tmp_p)

    elif bar_idx in (9, 10):
        apply_world_mood(scene, rig, "neon", 1.0)
        u2 = clamp01((t - bar_time(9.0)) / (2.0 * BAR))
        if u2 > 0.90:
            flash_rgb = np.array([255.0, 20.0, 40.0], dtype=np.float32)
            flash_op = smoothstep((u2 - 0.90) / 0.10) * 0.65
        keyframe_subframe_motion(scene, cam_obj, sprung_rig, wheel_rigs, tile_pools, explode_entries, bar_idx, bar_time(9.0), bar_time(11.0), t, fps, "full", wangan_fx=wangan_fx)
        img = render_pass_rgb(scene, res_x, res_y, tmp_p)

    elif bar_idx == 11:
        # 90-Degree True Bird's-Eye Top-Down Spin (strictly 0-shake, clear below Wangan gantry!)
        apply_world_mood(scene, rig, "neon", 1.0)
        flash_rgb = np.array([255.0, 20.0, 40.0], dtype=np.float32)
        flash_op = ((1.0 - clamp01(u / 0.12)) ** 2.0) * 0.45
        keyframe_subframe_motion(scene, cam_obj, sprung_rig, wheel_rigs, tile_pools, explode_entries, 11, t0, t1, t, fps, "full", wangan_fx=wangan_fx)
        img = render_pass_rgb(scene, res_x, res_y, tmp_p)

    elif bar_idx == 12:
        # BREAK 2: 152-Part Zero-G Exploded CAD (0 wheel spin!) + Pure-Quad Cyan Blueprint Overlay -> Slam Reassembly!
        apply_world_mood(scene, rig, "dark", 1.05)
        exp_fn = lambda ux: (0.72 * expo_out(ux / 0.72)) if ux < 0.84 else (0.72 * (1.0 - smoothstep((ux - 0.84) / 0.16)))
        exp_amt = exp_fn(u)
        keyframe_subframe_motion(scene, cam_obj, sprung_rig, wheel_rigs, tile_pools, explode_entries, 12, t0, t1, t, fps, "full", explode_fn=exp_fn)
        img = render_pass_rgb(scene, res_x, res_y, tmp_p)
        wire_op = 0.34 * math.sin(math.pi * u)
        if wire_op > 0.03:
            wire_rgba = render_wireframe_overlay_rgba(wire_parts, cam_obj, res_x, res_y, explode_amt=exp_amt, alpha_scale=wire_op)
            img = composite_alpha_over(img, wire_rgba)

    elif bar_idx == 13:
        # DROP 2: Sunlit Tadao Ando Architectural Pavilion + Gazoo Crimson Livery + Volumetric RWD Burnout Smoke!
        apply_world_mood(scene, rig, "white", 1.0)
        set_livery(handles, "crimson")
        flash_op = ((1.0 - clamp01(u / 0.16)) ** 2.0) * 0.88
        keyframe_subframe_motion(scene, cam_obj, sprung_rig, wheel_rigs, tile_pools, explode_entries, 13, t0, t1, t, fps, "full")
        img = render_pass_rgb(scene, res_x, res_y, tmp_p)

    elif bar_idx == 14:
        # Sunlit Pavilion Real Cycles Livery Wipe (Crimson Red -> Stealth Obsidian Black) + Volumetric RWD Burnout Smoke!
        apply_world_mood(scene, rig, "white", 1.0)
        keyframe_subframe_motion(scene, cam_obj, sprung_rig, wheel_rigs, tile_pools, explode_entries, 14, t0, t1, t, fps, "full")
        split_x = int(res_x * smoothstep((u - 0.12) / 0.72))
        if split_x <= 0:
            set_livery(handles, "crimson")
            img = render_pass_rgb(scene, res_x, res_y, tmp_p)
        elif split_x >= res_x:
            set_livery(handles, "stealth")
            img = render_pass_rgb(scene, res_x, res_y, tmp_p)
        else:
            set_livery(handles, "stealth")
            img_s = render_pass_rgb(scene, res_x, res_y, tmp_p)
            set_livery(handles, "crimson")
            img_c = render_pass_rgb(scene, res_x, res_y, tmp_p)
            img = img_c.copy()
            img[:, 0:split_x, :] = img_s[:, 0:split_x, :]
            x0, x1 = max(0, split_x - 3), min(res_x, split_x + 3)
            img[:, x0:x1, :] = np.clip(img[:, x0:x1, :] + 145.0, 0.0, 255.0)

    elif bar_idx == 15:
        # 4x 1-Beat Staccato Macro Burst on Golden-Hour Coastal Suspension Bridge!
        apply_world_mood(scene, rig, "gold", 1.0)
        sub = min(3, int(u * 4.0))
        su = u * 4.0 - sub
        flash_rgb = np.array([255.0, 223.0, 176.0], dtype=np.float32)
        flash_op = ((1.0 - clamp01(su / 0.22)) ** 2.0) * 0.28
        keyframe_subframe_motion(scene, cam_obj, sprung_rig, wheel_rigs, tile_pools, explode_entries, 15, t0, t1, t, fps, f"S{sub}")
        img = render_pass_rgb(scene, res_x, res_y, tmp_p)

    elif bar_idx == 16:
        # 2+2 Beat Axial Wheel-Hub Match-Cut with Glowing Incandescent Carbon-Ceramic Rotors!
        apply_world_mood(scene, rig, "gold", 1.0)
        if handles["rotor_heat"]:
            handles["rotor_heat"].outputs[0].default_value = 1.45
        elif handles["rotor_bsdf"]:
            handles["rotor_bsdf"].inputs["Emission Strength"].default_value = 1.45
        sub_p = "B16_A" if u < 0.50 else "B16_B"
        if u >= 0.50:
            ul = (u - 0.50) / 0.50
            flash_op = ((1.0 - clamp01(ul / 0.16)) ** 2.0) * 0.32
        keyframe_subframe_motion(scene, cam_obj, sprung_rig, wheel_rigs, tile_pools, explode_entries, 16, t0, t1, t, fps, sub_p)
        img = render_pass_rgb(scene, res_x, res_y, tmp_p)

    elif bar_idx == 17:
        # Dual Horizontal Split-Screen: Top (Sunset Bridge + Pearl White) | Bottom (Twilight Bridge + Silver)!
        half_h = res_y // 2
        img = np.zeros((res_y, res_x, 3), dtype=np.float32)
        apply_world_mood(scene, rig, "gold", 1.0)
        set_livery(handles, "pearl")
        keyframe_subframe_motion(scene, cam_obj, sprung_rig, wheel_rigs, tile_pools, explode_entries, 17, t0, t1, t, fps, "TOP")
        img[0:half_h, :, :] = render_pass_rgb(scene, res_x, half_h, tmp_p)
        apply_world_mood(scene, rig, "twilight", 1.05)
        set_livery(handles, "silver")
        keyframe_subframe_motion(scene, cam_obj, sprung_rig, wheel_rigs, tile_pools, explode_entries, 17, t0, t1, t, fps, "BOT")
        img[half_h:res_y, :, :] = render_pass_rgb(scene, res_x, res_y - half_h, tmp_p)
        img[half_h - 2:half_h + 2, :, :] = 6.0

    elif bar_idx in (18, 19):
        # 2-Bar Grand Finale on Electric-Indigo Twilight Bridge: Braking Hot Rotors -> Rising Hero Crane!
        apply_world_mood(scene, rig, "twilight", 1.05)
        u2 = clamp01((t - bar_time(18.0)) / (2.0 * BAR))
        glow = 1.65 * math.sin(math.pi * (u2 / 0.65)) if u2 < 0.65 else 0.0
        if handles["rotor_heat"]:
            handles["rotor_heat"].outputs[0].default_value = glow
        elif handles["rotor_bsdf"]:
            handles["rotor_bsdf"].inputs["Emission Strength"].default_value = glow
        keyframe_subframe_motion(scene, cam_obj, sprung_rig, wheel_rigs, tile_pools, explode_entries, bar_idx, bar_time(18.0), bar_time(20.0), t, fps, "full")
        img = render_pass_rgb(scene, res_x, res_y, tmp_p)

    else:
        # Bar 20: Pit Hangar Predator Silhouette Hold & Smooth Lights-Out Fade-Out!
        dim = 1.0 - smoothstep((u - 0.15) / 0.72)
        apply_world_mood(scene, rig, "dark", 0.58 * dim)
        led_dim = 1.0 - smoothstep((u - 0.72) / 0.26)
        if handles["drl_bsdf"]:
            handles["drl_bsdf"].inputs["Emission Strength"].default_value = 18.0 * led_dim
        if handles["amber_bsdf"]:
            handles["amber_bsdf"].inputs["Emission Strength"].default_value = 14.0 * led_dim
        keyframe_subframe_motion(scene, cam_obj, sprung_rig, wheel_rigs, tile_pools, explode_entries, 20, t0, t1, t, fps, "full")
        img = render_pass_rgb(scene, res_x, res_y, tmp_p)

    # Apply Impact / Iris Flash Overlay
    if flash_op > 0.002:
        op = clamp01(flash_op)
        img = img * (1.0 - op) + flash_rgb * op

    # Apply Audio-Synced Smooth Fade-In (0.0-1.15s) & Fade-Out (43.45-45.0s)
    fade_op = 0.0
    if t < 1.15:
        fade_op = 1.0 - smoothstep(t / 1.15)
    elif t > DUR - 1.55:
        fade_op = smoothstep((t - (DUR - 1.55)) / 1.55)
    if fade_op > 0.002:
        img = img * (1.0 - clamp01(fade_op))

    save_png_rgb_float(img, out_path)


def mux_mp4(frames_dir: Path, fps: int, out_mp4: Path):
    ffmpeg = r"C:\Users\Administrator\nodejs\ffmpeg.exe"
    if not os.path.exists(ffmpeg):
        ffmpeg = "ffmpeg"
    audio_src = AUDIO_MIXED if AUDIO_MIXED.exists() else AUDIO_FADED
    cmd = [
        ffmpeg, "-y",
        "-framerate", str(fps),
        "-i", str(frames_dir / "frame_%04d.png"),
        "-i", str(audio_src),
        "-c:v", "libx264", "-preset", "slow", "-crf", "16",
        "-pix_fmt", "yuv420p", "-profile:v", "high", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "320k", "-ar", "48000",
        "-shortest",
        str(out_mp4),
    ]
    print("[FFMPEG]", " ".join(cmd))
    subprocess.run(cmd, check=True)
    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"[DONE] Encoded {out_mp4} ({size_mb:.2f} MB) using audio {audio_src.name}")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="Render 10 key verification frames across all 4 worlds & special transitions")
    ap.add_argument("--wangan-preview", action="store_true", help="Render 12s, 20s, 22.2s, 24s Wangan Rainy-Night Cycles lookdev self-check stills")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--samples", type=int, default=128)
    ap.add_argument("--res-x", type=int, default=1920)
    ap.add_argument("--res-y", type=int, default=804)
    ap.add_argument("--start-frame", type=int, default=0)
    ap.add_argument("--end-frame", type=int, default=-1)
    ap.add_argument("--frames-dir", type=str, default=str(FRAMES_DIR))
    ap.add_argument("--out", type=str, default=str(DEFAULT_OUT_MP4))
    args = ap.parse_args(argv)

    frames_dir = Path(args.frames_dir)
    frames_dir.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.open_mainfile(filepath=str(V3_BLEND))
    scene = bpy.context.scene
    configure_cycles_optix(scene, samples=args.samples, res_x=args.res_x, res_y=args.res_y)
    setup_compositor_bloom(scene)
    disable_studio_collection()

    # Master Cinema Camera with VERTICAL sensor_height=15.075mm for 100% FOV parity on full, triptych & dual-split!
    cam_data = bpy.data.cameras.new("V3_MasterCam")
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = SENSOR_H_MM
    cam_data.clip_start = 0.05
    cam_data.clip_end = 520.0
    cam_obj = bpy.data.objects.new("V3_MasterCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    rig = setup_world_hdri_rig(scene)
    tile_pools = setup_scrolling_tile_pools()
    wheel_rigs = setup_spinning_wheel_rigs()
    sprung_rig = setup_sprung_chassis_rig(scene, rig)
    burnout_rig = setup_burnout_smoke_rig(scene)
    wangan_fx = setup_wangan_lookdev_rig()
    explode_entries = build_explode_table(wheel_rigs)
    clip_y_val = install_y_clip_on_car_materials()
    handles = collect_car_shader_handles()
    wire_parts = load_pure_quad_wires()

    total_frames = int(round(DUR * args.fps))

    if args.wangan_preview:
        wdir = SCRIPT_DIR / "wangan_preview_v4"
        wdir.mkdir(parents=True, exist_ok=True)
        # User-requested 12s, 20s, 24s keyframe self-check + 22.2s B10 rear-diffuser spray close-up!
        w_checks = [
            ("W01_12s_B05_WanganFront3Q",  12.00),
            ("W02_20s_B09_RearChaseSpray", 20.00),
            ("W03_22s_B10_DiffuserSpray",  22.20),
            ("W04_24s_B11_TopDownRain",    24.00),
        ]
        t_start = time.time()
        for label, ts in w_checks:
            fidx = int(round(ts * args.fps))
            out_png = wdir / f"{label}_f{fidx:04d}.png"
            t0_f = time.time()
            render_film_frame(
                fidx, args.fps, args.res_x, args.res_y, scene, cam_obj, rig, handles,
                sprung_rig, burnout_rig, wangan_fx, wheel_rigs, tile_pools, explode_entries,
                clip_y_val, wire_parts, out_png,
            )
            dt_f = time.time() - t0_f
            print(f"  [WANGAN PREVIEW] {out_png.name:36s} | {dt_f:5.2f}s", flush=True)
        avg = (time.time() - t_start) / len(w_checks)
        print(f"=== Wangan Preview Done | Avg = {avg:.2f}s/frame | Est 362 Wangan frames (B05-B11) = {avg * 362 / 60:.1f} min ===", flush=True)
        return

    if args.preview:
        # 10 curated frames testing EVERY world + Rainy Wangan + FH6 Rear Chase + Volumetric Burnout + 152-Part Explode!
        preview_times = [
            ("P01_B02_LaserWireWipe",    bar_time(2.50)),
            ("P02_B05_WanganRainDrop1",  bar_time(5.45)),
            ("P03_B08_Triptych3Col",     bar_time(8.62)),
            ("P04_B09_FH6RearChase",     bar_time(9.45)),
            ("P05_B11_TopDown90",        bar_time(11.45)),
            ("P06_B12_Exploded152",      bar_time(12.50)),
            ("P07_B13_BurnoutCrimson",   bar_time(13.55)),
            ("P08_B14_BurnoutLiveryWipe",bar_time(14.48)),
            ("P09_B17_DualSplitBridge",  bar_time(17.50)),
            ("P10_B19_TwilightFinale",   bar_time(19.65)),
        ]
        t_start = time.time()
        for label, ts in preview_times:
            fidx = int(round(ts * args.fps))
            out_png = PREVIEW_DIR / f"{label}_f{fidx:04d}.png"
            t0_f = time.time()
            render_film_frame(
                fidx, args.fps, args.res_x, args.res_y, scene, cam_obj, rig, handles,
                sprung_rig, burnout_rig, wangan_fx, wheel_rigs, tile_pools, explode_entries,
                clip_y_val, wire_parts, out_png,
            )
            dt_f = time.time() - t0_f
            print(f"  [PREVIEW] {out_png.name:36s} | {dt_f:5.2f}s", flush=True)
        avg = (time.time() - t_start) / len(preview_times)
        print(f"=== Preview Done | Avg = {avg:.2f}s/frame | Est 1080 frames = {avg * 1080 / 60:.1f} min ===", flush=True)
        return

    f_start = max(0, args.start_frame)
    f_end = total_frames if args.end_frame < 0 else min(total_frames, args.end_frame)
    t_begin = time.time()
    rendered_now = 0
    for fidx in range(f_start, f_end):
        out_png = frames_dir / f"frame_{fidx:04d}.png"
        if out_png.exists() and out_png.stat().st_size > 8192:
            continue
        t0_f = time.time()
        render_film_frame(
            fidx, args.fps, args.res_x, args.res_y, scene, cam_obj, rig, handles,
            sprung_rig, burnout_rig, wangan_fx, wheel_rigs, tile_pools, explode_entries,
            clip_y_val, wire_parts, out_png,
        )
        rendered_now += 1
        dt_f = time.time() - t0_f
        if rendered_now <= 5 or rendered_now % 20 == 0 or fidx == f_end - 1:
            elapsed = time.time() - t_begin
            avg = elapsed / rendered_now
            rem = (f_end - 1 - fidx) * avg
            print(
                f"  [FRAME {fidx + 1:4d}/{total_frames}] {dt_f:5.2f}s | avg {avg:5.2f}s/f | ETA {rem / 60.0:5.1f} min",
                flush=True,
            )

    # Verify all frames exist before encoding MP4
    missing = [i for i in range(total_frames) if not (frames_dir / f"frame_{i:04d}.png").exists()]
    if missing:
        print(f"[WARN] Missing {len(missing)} frames (first 10: {missing[:10]}); skipping MP4 mux.")
        return
    mux_mp4(frames_dir, args.fps, Path(args.out))


if __name__ == "__main__":
    main()

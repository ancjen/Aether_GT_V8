"""
Aether GT-V8 Concept — 100% Blender 5.3 Cycles OptiX Raytraced 4/4 Beat-Synced Car Film.

Synced to the user's MP3 (25.0s -> 70.0s, exact 45.000s, measured BPM = 111.3571,
1 beat = 0.538807s, 1 4/4 bar = 2.155228s, 21 choreographed 4/4-bar shots!).

Features:
- 100% Cycles OptiX GPU raytracing with AgX High Contrast + Compositor Bloom Glare
- Upgraded Wet Dark Obsidian Tarmac Studio Floor with scrolling specular puddle streaks
- Streaming overhead softbox reflection ribs + flush crimson runway strips
- Cambered spinning 20-spoke wheel rigs with true 3D physical Cycles Motion Blur
- Per-shot isolated sub-frame motion-blur keying (zero blur smearing across all 20 hard cuts!)
- Real optical Depth of Field (DOF), Hitchcock dolly-zoom, Bilibili Speed-Ramp curves,
  Bar-12 zero-gravity 80-part exploded view -> Bar-13 slam reassembly, multi-livery beat cuts,
  and glowing incandescent carbon-ceramic brake rotors!

Usage:
  # Preview 8 curated hero frames across all acts + benchmark RTX 4070 SUPER speed:
  blender --background --python cycles_film/render_cycles_film.py -- --preview

  # Render full 45.0s cinema film (resumable: skips already rendered PNG frames!):
  blender --background --python cycles_film/render_cycles_film.py -- --fps 24 --samples 48
"""

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
BLEND_PATH = PROJECT_DIR / "futuristic_v8_gt_supercar.blend"
AUDIO_FADED = SCRIPT_DIR / "audio" / "bgm_25_70_faded.wav"
FRAMES_DIR = SCRIPT_DIR / "frames"
PREVIEW_DIR = SCRIPT_DIR / "preview_stills"
DEFAULT_OUT_MP4 = PROJECT_DIR / "aether_gt_v8_cycles_raytraced_45s.mp4"

# ==============================================================================
# 1. Exact Measured Music Grid (111.3571 BPM, Std Err = 1.03 ms across 60 kicks)
# ==============================================================================
DUR = 45.000
BPM = 111.3571
BEAT = 60.0 / BPM          # 0.538807 s
BAR = 4.0 * BEAT           # 2.155228 s
T_BAR0 = 0.1290            # Bar 0 downbeat; Bar 5 (Drop 1) = 10.9052s; Bar 13 (Drop 2) = 28.1470s


def bar_time(bar_idx: float) -> float:
    return T_BAR0 + bar_idx * BAR


# 22 Beat-Synced Shots covering all 21 4/4 bars (Bar 16 splits into two 2-beat half-bar match-cuts!)
SHOT_DEFS = [
    # (shot_id, t_start, t_end, label)
    ("S00_Intro_Awaken",       0.0000,         bar_time(1.0),  "Bar 00: Dark Awakening + Overhead Light Sweep"),
    ("S01_Macro_Headlight",    bar_time(1.0),  bar_time(2.0),  "Bar 01: Cyber-Hook DRL & Carbon Splitter Macro"),
    ("S02_Macro_HoodV8",       bar_time(2.0),  bar_time(3.0),  "Bar 02: V8 Hot-V Hood Louvers & Canopy Rack Focus"),
    ("S03_Macro_WheelSpin",    bar_time(3.0),  bar_time(4.0),  "Bar 03: 20-Spoke Rim & 6-Piston Caliper Start"),
    ("S04_Break1_DollyZoom",   bar_time(4.0),  bar_time(5.0),  "Bar 04: BREAK 1 Vertigo Dolly-Zoom Predator Stare"),

    ("S05_Drop1_LowHero",      bar_time(5.0),  bar_time(6.0),  "Bar 05: DROP 1 Ultra-Low Rolling Front 3/4 Speed-Ramp"),
    ("S06_Side_GroundSkim",    bar_time(6.0),  bar_time(7.0),  "Bar 06: 22cm Ground-Skim Flank, Side Exhaust & Haunch"),
    ("S07_Crane_CanopySwoop",  bar_time(7.0),  bar_time(8.0),  "Bar 07: Overhead Crane Swoop Over Glass Canopy & Buttress"),
    ("S08_Rear3Q_Hero",        bar_time(8.0),  bar_time(9.0),  "Bar 08: Rear 3/4 Hero Swan-Neck Wing & Crimson Tailbar"),
    ("S09_Macro_SwanNeck",     bar_time(9.0),  bar_time(10.0), "Bar 09: Swan-Neck Pylon & Carbon Dual-Airfoil Tracking"),
    ("S10_Low_Diffuser",       bar_time(10.0), bar_time(11.0), "Bar 10: Ultra-Low 6-Fin Diffuser, FIA Rainlight & Titanium"),
    ("S11_SpeedRamp_Orbit",    bar_time(11.0), bar_time(12.0), "Bar 11: Wide Reverse-Orbit Speed-Ramp Into Break 2"),

    ("S12_Break2_Exploded",    bar_time(12.0), bar_time(13.0), "Bar 12: BREAK 2 Zero-G 80-Part Exploded Slow-Mo Orbit"),
    ("S13_Drop2_Crimson",      bar_time(13.0), bar_time(14.0), "Bar 13: DROP 2 Reassembly SLAM + Gazoo Crimson Livery"),
    ("S14_Livery_PearlWhite",  bar_time(14.0), bar_time(15.0), "Bar 14: Frozen Pearl White High-Dive Front-Left Sweep"),
    ("S15_Livery_Obsidian",    bar_time(15.0), bar_time(16.0), "Bar 15: Obsidian Stealth Rear-Left Midnight Predator Stalk"),
    ("S16A_Match_FrontWheel",  bar_time(16.0), bar_time(16.5), "Bar 16A (2 beats): 200km/h Front Wheel + Red-Hot Rotor"),
    ("S16B_Match_RearWheel",   bar_time(16.5), bar_time(17.0), "Bar 16B (2 beats): Shape-Match Rear Wheel & Haunch"),
    ("S17_SideProfile_Silver", bar_time(17.0), bar_time(18.0), "Bar 17: Liquid Titanium Signature Full Side-Profile Pan"),
    ("S18_Braking_Orbit",      bar_time(18.0), bar_time(19.0), "Bar 18: Hard Braking Rear-to-Side Sweep + Glowing Discs"),
    ("S19_Rising_HeroCrane",   bar_time(19.0), bar_time(20.0), "Bar 19: Grand Slow-Mo Rising Front-3/4 Press Reveal"),
    ("S20_Outro_Silhouette",   bar_time(20.0), DUR,            "Bar 20: Final Symmetry Silhouette Hold & Fade-Out"),
]


# ==============================================================================
# 2. Curve & Speed-Ramp Utilities
# ==============================================================================
def clamp(x: float, a: float, b: float) -> float:
    return max(a, min(b, x))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp3(a: tuple, b: tuple, t: float) -> Vector:
    return Vector((lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)))


def smoothstep(t: float) -> float:
    u = clamp(t, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def expo_out(t: float) -> float:
    u = clamp(t, 0.0, 1.0)
    return 1.0 if u >= 1.0 else 1.0 - (2.0 ** (-9.0 * u))


def expo_in_out(t: float) -> float:
    u = clamp(t, 0.0, 1.0)
    if u <= 0.0:
        return 0.0
    if u >= 1.0:
        return 1.0
    return (2.0 ** (16.0 * u - 8.0)) / 2.0 if u < 0.5 else (2.0 - (2.0 ** (-16.0 * u + 8.0))) / 2.0


def speed_ramp_curve(u: float, slow_in: float = 0.24, slow_out: float = 0.24) -> float:
    """
    Signature Bilibili car-edit Bezier Speed Ramp (supports smooth linear extrapolation
    for u < 0 or u > 1 so Cycles sub-frame motion blur stays continuous at cut boundaries!).
    """
    if u < 0.0:
        return slow_in * u
    if u > 1.0:
        return 1.0 + slow_out * (u - 1.0)
    if u < 0.34:
        return slow_in * u
    if u > 0.68:
        return 1.0 - slow_out * (1.0 - u)
    mid = (u - 0.34) / 0.34
    y0 = slow_in * 0.34
    y1 = 1.0 - slow_out * 0.32
    return lerp(y0, y1, expo_in_out(mid))


def whip_end_curve(u: float, hold_slope: float = 0.48) -> float:
    """Steady cinematic glide followed by a fast whip acceleration on the final beat (0.76..1.0)!"""
    if u < 0.0:
        return hold_slope * u
    if u > 1.0:
        return 1.0 + 2.2 * (u - 1.0)
    if u <= 0.76:
        return hold_slope * u
    w = (u - 0.76) / 0.24
    y0 = hold_slope * 0.76
    return lerp(y0, 1.0, w * w * (2.2 - 1.2 * w))


# ==============================================================================
# 3. Vehicle Speed Profile & Pre-Integrated Road Travel Distance S(t)
# ==============================================================================
def car_speed_mps(t: float) -> float:
    """Rolling vehicle speed in meters/second (0 in dark studio intro & outro, ~55 m/s = 198 km/h in drops!)."""
    if t < bar_time(3.75):
        return 0.0
    if t < bar_time(4.0):
        # Wheel begins spinning on final beat of Bar 3!
        return 14.0 * smoothstep((t - bar_time(3.75)) / (0.25 * BAR))
    if t < bar_time(5.0):
        return 8.0  # Slow tense crawl during Dolly-Zoom Break 1
    if t < bar_time(12.0):
        return 52.0  # Drop 1: 187 km/h rolling sprint!
    if t < bar_time(13.0):
        return 4.5   # Break 2: Bullet-time zero-G slow motion!
    if t < bar_time(18.0):
        return 58.0  # Drop 2 Ultimate Climax: 208 km/h!
    if t < bar_time(19.35):
        # Hard braking deceleration from 208 km/h -> 0 km/h!
        u = clamp((t - bar_time(18.0)) / (1.35 * BAR), 0.0, 1.0)
        return 58.0 * ((1.0 - u) ** 1.55)
    return 0.0


SIM_HZ = 240
SIM_N = int(math.ceil((DUR + 1.0) * SIM_HZ)) + 4
ROAD_DIST = [0.0] * SIM_N
for _i in range(1, SIM_N):
    _ts = (_i - 0.5) / SIM_HZ
    ROAD_DIST[_i] = ROAD_DIST[_i - 1] + car_speed_mps(_ts) / SIM_HZ


def get_road_dist(t: float) -> float:
    f = clamp(t * SIM_HZ, 0.0, SIM_N - 1.001)
    i0 = int(f)
    return lerp(ROAD_DIST[i0], ROAD_DIST[i0 + 1], f - i0)


# ==============================================================================
# 4. Upgrade Blender Scene to Extreme Cycles Photorealism
# ==============================================================================
def setup_compositor_bloom(scene: bpy.types.Scene):
    """Configures Blender 5.3 Compositor Bloom Glare for cinematic LED & hot-rotor halation."""
    nt = bpy.data.node_groups.new("Aether_Cinema_Comp", "CompositorNodeTree")
    nt.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = nt

    rl = nt.nodes.new("CompositorNodeRLayers")
    rl.location = (-320, 0)

    glare = nt.nodes.new("CompositorNodeGlare")
    glare.location = (0, 0)
    glare.inputs["Type"].default_value = "Bloom"
    glare.inputs["Quality"].default_value = "High"
    glare.inputs["Threshold"].default_value = 3.20
    glare.inputs["Strength"].default_value = 0.22
    glare.inputs["Size"].default_value = 0.62

    out = nt.nodes.new("NodeGroupOutput")
    out.location = (320, 0)

    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], out.inputs["Image"])


def upgrade_wet_studio_floor() -> bpy.types.Node:
    """
    Upgrades Mat_Studio_Cyclorama to a photorealistic Wet Dark Obsidian Slate / Track-Tarmac
    surface with animated scrolling roughness streaks & fine micro-aggregate bump!
    Returns the Mapping node so we can scroll Location.Y in lockstep with car speed!
    """
    mat = bpy.data.materials.get("Mat_Studio_Cyclorama")
    if mat is None:
        return None
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (650, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-660, 0)
    mapping.inputs["Scale"].default_value = (1.0, 0.35, 1.0)  # Longitudinal wet road streaks!
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    # Large wet-puddle roughness variation (0.04 mirror-wet -> 0.25 damp slate!)
    noise_wet = nt.nodes.new("ShaderNodeTexNoise")
    noise_wet.location = (-400, 140)
    noise_wet.inputs["Scale"].default_value = 0.68
    noise_wet.inputs["Detail"].default_value = 6.0
    noise_wet.inputs["Roughness"].default_value = 0.58
    nt.links.new(mapping.outputs["Vector"], noise_wet.inputs["Vector"])

    ramp_rough = nt.nodes.new("ShaderNodeMapRange")
    ramp_rough.location = (-120, 140)
    ramp_rough.inputs["From Min"].default_value = 0.34
    ramp_rough.inputs["From Max"].default_value = 0.66
    ramp_rough.inputs["To Min"].default_value = 0.042
    ramp_rough.inputs["To Max"].default_value = 0.255
    nt.links.new(noise_wet.outputs["Fac"], ramp_rough.inputs["Value"])
    nt.links.new(ramp_rough.outputs["Result"], bsdf.inputs["Roughness"])

    # Subtle micro-aggregate grain normal
    noise_grain = nt.nodes.new("ShaderNodeTexNoise")
    noise_grain.location = (-400, -140)
    noise_grain.inputs["Scale"].default_value = 34.0
    noise_grain.inputs["Detail"].default_value = 5.0
    nt.links.new(mapping.outputs["Vector"], noise_grain.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-80, -140)
    bump.inputs["Strength"].default_value = 0.032
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(noise_grain.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Base Color"].default_value = (0.011, 0.012, 0.015, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.08
    bsdf.inputs["Specular IOR Level"].default_value = 0.55
    bsdf.inputs["Coat Weight"].default_value = 0.35
    bsdf.inputs["Coat Roughness"].default_value = 0.055
    return mapping


def create_streaming_light_ribs(studio_col: bpy.types.Collection) -> dict:
    """
    Creates:
    - 1 animated sweeping overhead softbox bar for Bar 0 studio reveal
    - 7 streaming overhead tunnel ceiling light ribs + flush crimson runway accent strips
      (gliding along +Y as the car drives forward along -Y -> insane moving reflections on clearcoat!)
    """
    # Emissive White Ceiling Rib Material
    mat_ceil = bpy.data.materials.new("Mat_Cinema_Ceiling_Rib")
    nt = mat_ceil.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.94, 0.97, 1.0, 1.0)
    bsdf.inputs["Emission Color"].default_value = (0.90, 0.95, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 26.0

    # Emissive Crimson Flush Runway Strip Material
    mat_runway = bpy.data.materials.new("Mat_Cinema_Runway_Crimson")
    nt_r = mat_runway.node_tree
    bsdf_r = nt_r.nodes["Principled BSDF"]
    bsdf_r.inputs["Base Color"].default_value = (1.0, 0.03, 0.05, 1.0)
    bsdf_r.inputs["Emission Color"].default_value = (1.0, 0.02, 0.04, 1.0)
    bsdf_r.inputs["Emission Strength"].default_value = 12.0

    # Sweeping Hero Awakening Softbox Area Light (Bar 0)
    sw_data = bpy.data.lights.new("Light_Sweep_Awaken_Data", type="AREA")
    sw_data.shape = "RECTANGLE"
    sw_data.size = 3.2
    sw_data.size_y = 0.45
    sw_data.energy = 0.0
    sw_data.color = (0.95, 0.98, 1.0)
    if hasattr(sw_data, "spread"):
        sw_data.spread = math.radians(70.0)
    sw_obj = bpy.data.objects.new("Light_Sweep_Awaken", sw_data)
    studio_col.objects.link(sw_obj)
    sw_obj.location = Vector((0.0, -3.2, 2.35))
    sw_obj.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")

    ribs = []
    for k in range(7):
        parent = bpy.data.objects.new(f"Tunnel_Rib_{k}", None)
        studio_col.objects.link(parent)

        # Ceiling light bar (Z = 3.25m, X = 5.4m wide, Y = 0.14m long)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 3.25))
        bar = bpy.context.active_object
        bar.name = f"Tunnel_CeilBar_{k}"
        bar.scale = (5.4, 0.14, 0.03)
        bar.data.materials.append(mat_ceil)
        for c in list(bar.users_collection):
            c.objects.unlink(bar)
        studio_col.objects.link(bar)
        bar.parent = parent

        # Left & Right Flush Runway Strips on the wet floor (X = +-2.55m, Z = 0.008m, Y = 2.0m long)
        for side_lbl, sx in [("L", -2.55), ("R", 2.55)]:
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0.0, 0.008))
            strip = bpy.context.active_object
            strip.name = f"Tunnel_Runway_{k}_{side_lbl}"
            strip.scale = (0.045, 2.1, 0.012)
            strip.data.materials.append(mat_runway)
            for c in list(strip.users_collection):
                c.objects.unlink(strip)
            studio_col.objects.link(strip)
            strip.parent = parent

        ribs.append(parent)

    return {
        "sweep_light": sw_obj,
        "ribs": ribs,
        "mat_ceil_bsdf": bsdf,
        "mat_runway_bsdf": bsdf_r,
    }


def setup_spinning_wheel_rigs() -> dict:
    """
    Creates two-level cambered axle Empty rigs for FL, FR, RL, RR:
    - WheelCamberMount_{corner}: holds exact world position & static camber rotation
    - WheelSpinRig_{corner} (child): pure local-X Euler spin ONLY!
    Combined with Cycles motion_steps=5, vertices travel on true circular arcs with
    zero quaternion shortest-path flipping or radial squishing!
    """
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
        if side_sign < 0.0:
            base_eul = Euler((0.0, math.radians(camber_deg), math.pi), "XYZ")
        else:
            base_eul = Euler((0.0, math.radians(-camber_deg), 0.0), "XYZ")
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
            "empty": spin,
            "base_pos": pos.copy(),
            "base_eul": base_eul.copy(),
            "side_sign": side_sign,
            "radius": radius,
        }
    return rigs


def build_explode_table(wheel_rigs: dict) -> list:
    """
    Computes clean Blender Z-up exploded displacement vectors for all top-level car objects
    (and wheel rigs) for Bar 12's zero-gravity CAD breakdown -> Bar 13 slam reassembly!
    """
    entries = []
    # Wheel mounts & stationary brake calipers
    for corner, rig in wheel_rigs.items():
        s = rig["side_sign"]
        entries.append((rig["mount"], rig["base_pos"].copy(), Vector((s * 0.65, 0.0, 0.03))))
        cal = bpy.data.objects.get(f"Brake_Caliper_{corner}")
        if cal:
            entries.append((cal, cal.location.copy(), Vector((s * 0.30, 0.0, 0.02))))

    car_cols = ["01_Bodywork", "02_Cabin", "03_Aero_Kit", "04_Lights_LED"]
    for cname in car_cols:
        col = bpy.data.collections.get(cname)
        if not col:
            continue
        for obj in col.objects:
            if obj.type != "MESH":
                continue
            n = obj.name
            off = Vector((0.0, 0.0, 0.0))
            if cname == "02_Cabin":
                if any(k in n for k in ("Glass", "Roof", "Pillars", "Wiper")):
                    off = Vector((0.0, -0.04, 0.68))
                elif "Mirror" in n:
                    off = Vector((0.0, -0.06, 0.34))
                else:
                    off = Vector((0.0, 0.0, 0.18))
            elif cname == "04_Lights_LED":
                off = Vector((0.0, -0.78, 0.12)) if "Front" in n else Vector((0.0, 0.78, 0.14))
            elif cname == "03_Aero_Kit":
                if "Front_Splitter" in n or "Front_Canard" in n:
                    off = Vector((0.0, -0.82, -0.10))
                elif "Hood" in n:
                    off = Vector((0.0, -0.34, 0.62))
                elif "Fender" in n:
                    off = Vector((0.0, -0.15, 0.44))
                elif "Side_Skirt" in n or "Side_Intake" in n:
                    off = Vector((0.0, 0.0, -0.14))
                elif "Rear_Wing" in n or "Dorsal" in n:
                    off = Vector((0.0, 0.56, 0.66))
                elif "Diffuser" in n or "Rear_Titanium" in n:
                    off = Vector((0.0, 0.78, -0.08))
            elif cname == "01_Bodywork":
                if "Hood" in n:
                    off = Vector((0.0, -0.34, 0.50))
                elif "Front_" in n:
                    off = Vector((0.0, -0.58, 0.05))
                elif "Flying_Buttress" in n:
                    off = Vector((0.0, 0.16, 0.44))
                elif "Rear_Deck" in n:
                    off = Vector((0.0, 0.24, 0.38))
                elif "Rear_Tail" in n or "Rear_Vent" in n:
                    off = Vector((0.0, 0.48, 0.06))
                elif "Underfloor" in n:
                    off = Vector((0.0, 0.0, -0.34))
                elif "Aero_Side_Flank" in n:
                    off = Vector((0.0, 0.0, 0.12))
            entries.append((obj, obj.location.copy(), off))
    return entries


# ==============================================================================
# 5. Master 21-Bar Shot Director (Camera, Speed-Ramps, DOF, Livery, Lighting)
# ==============================================================================
LIVERIES = {
    "silver":  ((0.105, 0.118, 0.138, 1.0), (0.205, 0.228, 0.262, 1.0)),  # Signature Liquid Titanium Silver
    "crimson": ((0.220, 0.008, 0.014, 1.0), (0.520, 0.018, 0.026, 1.0)),  # Gazoo Racing Metallic Crimson Red
    "pearl":   ((0.680, 0.710, 0.750, 1.0), (0.900, 0.925, 0.955, 1.0)),  # Frozen Pearl White Metallic
    "stealth": ((0.009, 0.010, 0.013, 1.0), (0.026, 0.029, 0.036, 1.0)),  # Stealth Obsidian Black Metallic
}


def eval_shot_state(shot_id: str, u: float, t_abs: float) -> dict:
    """
    Evaluates complete camera + optical + material + lighting state strictly from shot_id
    and normalized progress u = (t - t0) / (t1 - t0).
    Supports u slightly outside [0, 1] for artifact-free Cycles sub-frame motion blur!
    """
    # Defaults
    eye = Vector((-5.5, -6.5, 1.15))
    look = Vector((0.0, -0.05, 0.48))
    lens = 65.0
    roll_deg = 0.0
    fstop = 4.0
    livery = "silver"
    explode = 0.0
    studio_scale = 1.0
    rib_intensity = 1.0
    runway_intensity = 1.0
    sweep_y = None
    sweep_energy = 0.0
    drl_scale = 1.0
    amber_scale = 1.0
    tail_scale = 1.0
    rotor_glow = 0.0
    exposure_boost = 0.0

    # --- ACT I: DARK STUDIO AWAKENING & MACRO BUILD (Bars 0-4) ---
    if shot_id == "S00_Intro_Awaken":
        # Bar 0: Wide 2.39:1 studio silhouette awakening as overhead softbox sweeps nose -> tail; DRL ignites!
        us = clamp(u, -0.1, 1.1)
        eye = lerp3((-5.75, -6.95, 1.10), (-6.25, -7.25, 1.20), us)
        look = Vector((0.0, -0.10, 0.48))
        lens = 64.0
        fstop = 4.5
        studio_scale = 0.04 + 0.16 * smoothstep(u)
        rib_intensity = 0.0
        runway_intensity = 0.0
        sweep_y = lerp(-2.75, 1.85, u)
        sweep_energy = 420.0 * smoothstep(u * 2.2)
        drl_scale = smoothstep((u - 0.42) / 0.25)
        amber_scale = smoothstep((u - 0.62) / 0.22)
        tail_scale = smoothstep((u - 0.50) / 0.25)

    elif shot_id == "S01_Macro_Headlight":
        # Bar 1: Crisp macro glide framing Cyber-Hook DRL, carbon splitter dive-planes & front nose brow!
        sr = whip_end_curve(u, 0.55)
        eye = lerp3((-1.95, -3.55, 0.34), (-1.42, -3.72, 0.42), sr)
        look = lerp3((-0.62, -2.14, 0.28), (-0.42, -2.24, 0.29), sr)
        lens = 64.0
        fstop = 2.4
        roll_deg = lerp(-2.5, 1.5, sr)
        studio_scale = 0.48
        rib_intensity = 0.25
        runway_intensity = 0.20

    elif shot_id == "S02_Macro_HoodV8":
        # Bar 2: Low grazing sweep across twin V8 hot-V hood extractor louvers & fender gills
        sr = speed_ramp_curve(u, 0.30, 0.30)
        eye = lerp3((-1.65, -2.45, 1.12), (-1.25, -0.95, 1.28), sr)
        look = lerp3((-0.18, -1.42, 0.63), (0.05, -0.20, 0.88), sr)
        lens = 62.0
        fstop = 2.4
        roll_deg = lerp(3.0, -2.0, sr)
        studio_scale = 0.58
        rib_intensity = 0.45
        runway_intensity = 0.15

    elif shot_id == "S03_Macro_WheelSpin":
        # Bar 3: Tight orbit on 20-spoke forged champagne wheel, red center-lock & 6-piston caliper!
        sr = whip_end_curve(u, 0.50)
        ang = lerp(-0.55, 0.35, sr)
        rad = lerp(1.92, 1.72, sr)
        eye = Vector((-0.848 - rad * math.cos(ang), -1.440 - rad * math.sin(ang), lerp(0.32, 0.44, sr)))
        look = Vector((-0.848, -1.440, 0.34))
        lens = 64.0
        fstop = 2.4
        studio_scale = 0.68
        rib_intensity = 0.50
        runway_intensity = 0.40

    elif shot_id == "S04_Break1_DollyZoom":
        # Bar 4: BREAK 1 Vertigo Hitchcock Dolly-Zoom! Camera pulls back while zooming 34mm -> 78mm!
        uz = smoothstep(u) if 0.0 <= u <= 1.0 else u
        dist = lerp(2.85, 6.25, uz)
        eye = Vector((0.0, -2.35 - dist, lerp(0.34, 0.48, uz)))
        look = Vector((0.0, -1.65, 0.36))
        lens = lerp(34.0, 78.0, uz)
        fstop = 3.5
        studio_scale = lerp(0.42, 0.14, clamp(u, 0.0, 1.0))
        rib_intensity = 0.35
        runway_intensity = 0.75

    # --- ACT II: FIRST MASSIVE 4/4 STOMP DROP (Bars 5-11) ---
    elif shot_id == "S05_Drop1_LowHero":
        # Bar 5: DROP 1 HERO! Ultra-low "贴地飞行" rolling Front-3/4 Speed-Ramp (-5 deg Dutch tilt!)
        sr = speed_ramp_curve(u, 0.24, 0.24)
        ang = lerp(-0.78, -0.48, sr)
        rad = lerp(7.05, 6.25, sr)
        eye = Vector((rad * math.sin(ang), -rad * math.cos(ang) - 0.10, lerp(0.44, 0.72, sr)))
        look = Vector((0.0, -0.15, 0.48))
        lens = 52.0
        roll_deg = lerp(-5.5, -2.0, sr)
        fstop = 4.2
        studio_scale = 0.76
        rib_intensity = 0.90
        runway_intensity = 1.15
        exposure_boost = 0.18 * max(0.0, 1.0 - clamp(u, 0.0, 1.0) * 6.0)

    elif shot_id == "S06_Side_GroundSkim":
        # Bar 6: Low side tracking glide past spinning front wheel, side titanium exhausts & wide haunch!
        sr = speed_ramp_curve(u, 0.26, 0.22)
        eye = lerp3((-3.15, -1.85, 0.30), (-3.35, 1.45, 0.48), sr)
        look = lerp3((-0.88, -1.15, 0.28), (-0.88, 1.15, 0.46), sr)
        lens = 52.0
        roll_deg = lerp(3.5, -3.0, sr)
        fstop = 2.8
        studio_scale = 0.74
        rib_intensity = 0.85
        runway_intensity = 1.10

    elif shot_id == "S07_Crane_CanopySwoop":
        # Bar 7: High sweeping crane swoop over dark glass teardrop canopy, V8 hood & flying buttresses!
        sr = speed_ramp_curve(u, 0.25, 0.25)
        ang = lerp(-0.85, -2.15, sr)
        rad = lerp(6.35, 5.95, sr)
        eye = Vector((rad * math.sin(ang), -rad * math.cos(ang), lerp(3.15, 2.55, sr)))
        look = Vector((0.0, 0.10, 0.56))
        lens = 52.0
        roll_deg = lerp(-2.5, 4.0, sr)
        fstop = 4.5
        studio_scale = 0.78
        rib_intensity = 0.90

    elif shot_id == "S08_Rear3Q_Hero":
        # Bar 8: Iconic Rear-Right 3/4 Rolling Hero (Full Swan-Neck Wing + Ruby-Crimson Horizon Lightbar!)
        sr = speed_ramp_curve(u, 0.24, 0.24)
        ang = lerp(0.58, 0.86, sr)
        rad = lerp(6.95, 6.25, sr)
        eye = Vector((rad * math.sin(ang), rad * math.cos(ang) + 0.15, lerp(0.62, 1.05, sr)))
        look = Vector((0.0, 0.20, 0.54))
        lens = 52.0
        roll_deg = lerp(5.0, 1.5, sr)
        fstop = 4.2
        studio_scale = 0.75
        rib_intensity = 0.85
        runway_intensity = 1.25

    elif shot_id == "S09_Macro_SwanNeck":
        # Bar 9: Razor-sharp macro speed-ramp tracking along Swan-Neck pylon & dual carbon airfoil!
        sr = whip_end_curve(u, 0.45)
        eye = lerp3((2.15, 3.35, 1.48), (1.75, 2.95, 1.22), sr)
        look = lerp3((0.20, 2.05, 1.08), (-0.15, 2.15, 1.02), sr)
        lens = 64.0
        fstop = 2.4
        roll_deg = lerp(-3.5, 2.5, sr)
        studio_scale = 0.78
        rib_intensity = 0.80

    elif shot_id == "S10_Low_Diffuser":
        # Bar 10: Ultra-low 6-fin carbon diffuser tunnel, FIA rain-light, rear titanium exhausts & crimson tailbar!
        sr = speed_ramp_curve(u, 0.28, 0.28)
        eye = lerp3((-1.25, 5.15, 0.30), (1.25, 4.95, 0.42), sr)
        look = Vector((0.0, 2.25, 0.44))
        lens = 52.0
        roll_deg = lerp(-3.0, 3.0, sr)
        fstop = 3.2
        studio_scale = 0.72
        tail_scale = 1.15
        runway_intensity = 1.25

    elif shot_id == "S11_SpeedRamp_Orbit":
        # Bar 11: Wide reverse-orbit Speed-Ramp whipping from rear-left toward front-left into Break 2!
        sr = whip_end_curve(u, 0.42)
        ang = lerp(-2.35, -1.05, sr)
        rad = lerp(7.25, 6.65, sr)
        eye = Vector((rad * math.sin(ang), -rad * math.cos(ang), lerp(0.88, 1.32, sr)))
        look = Vector((0.0, 0.0, 0.50))
        lens = 52.0
        roll_deg = lerp(3.5, -4.0, sr)
        fstop = 4.5
        studio_scale = 0.76

    # --- ACT III: BREAK 2 EXPLODED VIEW & ULTIMATE CLIMAX DROP (Bars 12-20) ---
    elif shot_id == "S12_Break2_Exploded":
        # Bar 12: Zero-Gravity 80-Part CAD Exploded Orbit! Full silhouette visible from splitter to lifted canopy!
        uc = clamp(u, 0.0, 1.0)
        if uc < 0.84:
            explode = 0.72 * expo_out(uc / 0.72)
        else:
            explode = 0.72 * (1.0 - smoothstep((uc - 0.84) / 0.16))
        ang = lerp(-0.92, -0.48, u)
        rad = lerp(8.45, 7.75, u)
        eye = Vector((rad * math.sin(ang), -rad * math.cos(ang), lerp(2.15, 1.65, u)))
        look = Vector((0.0, 0.0, 0.65))
        lens = 48.0
        roll_deg = lerp(-2.0, 2.0, u)
        fstop = 5.6
        studio_scale = 0.76
        rib_intensity = 0.45
        runway_intensity = 0.40

    elif shot_id == "S13_Drop2_Crimson":
        # Bar 13: ULTIMATE DROP 2! SLAM reassembly into GAZOO RACING METALLIC CRIMSON RED!
        livery = "crimson"
        sr = speed_ramp_curve(u, 0.24, 0.24)
        ang = lerp(0.55, 0.88, sr)
        rad = lerp(6.75, 6.15, sr)
        eye = Vector((rad * math.sin(ang), -rad * math.cos(ang) - 0.10, lerp(0.46, 0.85, sr)))
        look = Vector((0.0, -0.15, 0.48))
        lens = 52.0
        roll_deg = lerp(5.0, 1.5, sr)
        fstop = 4.2
        studio_scale = 0.80
        rib_intensity = 0.90
        runway_intensity = 1.25
        exposure_boost = 0.20 * max(0.0, 1.0 - clamp(u, 0.0, 1.0) * 6.0)

    elif shot_id == "S14_Livery_PearlWhite":
        # Bar 14: Beat-Sync Livery Cut -> FROZEN PEARL WHITE METALLIC! High-angle downward dive!
        livery = "pearl"
        sr = speed_ramp_curve(u, 0.25, 0.25)
        ang = lerp(-0.98, -0.54, sr)
        rad = lerp(7.35, 6.25, sr)
        eye = Vector((rad * math.sin(ang), -rad * math.cos(ang), lerp(2.85, 1.05, sr)))
        look = Vector((0.0, -0.10, 0.48))
        lens = 52.0
        roll_deg = lerp(-4.5, 1.0, sr)
        fstop = 4.5
        studio_scale = 0.68
        rib_intensity = 0.75
        runway_intensity = 1.00

    elif shot_id == "S15_Livery_Obsidian":
        # Bar 15: Beat-Sync Livery Cut -> STEALTH OBSIDIAN BLACK! Low rear-left midnight stalk!
        livery = "stealth"
        sr = speed_ramp_curve(u, 0.24, 0.24)
        ang = lerp(-0.56, -0.90, sr)
        rad = lerp(6.75, 6.05, sr)
        eye = Vector((rad * math.sin(ang), rad * math.cos(ang) + 0.15, lerp(0.52, 0.96, sr)))
        look = Vector((0.0, 0.20, 0.52))
        lens = 52.0
        roll_deg = lerp(-5.0, -1.5, sr)
        fstop = 4.0
        studio_scale = 0.88
        rib_intensity = 1.15
        runway_intensity = 1.35
        tail_scale = 1.15

    elif shot_id == "S16A_Match_FrontWheel":
        # Bar 16A (2 beats): Rapid shape-match macro — Front wheel spinning smoothly + deep ember glowing rotor!
        eye = lerp3((-2.55, -1.68, 0.35), (-2.42, -1.25, 0.38), u)
        look = Vector((-0.848, -1.440, 0.34))
        lens = 64.0
        fstop = 2.4
        roll_deg = -2.5
        rotor_glow = 1.45
        studio_scale = 0.72

    elif shot_id == "S16B_Match_RearWheel":
        # Bar 16B (2 beats): Shape-match cut straight to Rear widebody wheel + deep ember rotor + haunch!
        eye = lerp3((-2.65, 1.05, 0.38), (-2.52, 1.52, 0.42), u)
        look = Vector((-0.858, 1.300, 0.36))
        lens = 64.0
        fstop = 2.4
        roll_deg = 2.5
        rotor_glow = 1.45
        studio_scale = 0.72

    elif shot_id == "S17_SideProfile_Silver":
        # Bar 17: Return to Signature Liquid Titanium Silver — Full Side-Profile 82mm High-Speed Pan!
        livery = "silver"
        sr = speed_ramp_curve(u, 0.32, 0.32)
        eye = lerp3((-9.85, -0.55, 0.58), (-9.85, 0.45, 0.66), sr)
        look = lerp3((0.0, -0.25, 0.48), (0.0, 0.15, 0.48), sr)
        lens = 78.0
        fstop = 4.5
        studio_scale = 0.78
        rib_intensity = 0.90
        runway_intensity = 1.10

    elif shot_id == "S18_Braking_Orbit":
        # Bar 18: Hard braking deceleration sweep from Rear-Right around Right Flank with glowing ember discs!
        sr = smoothstep(u) if 0.0 <= u <= 1.0 else u
        ang = lerp(2.25, 0.92, sr)
        rad = lerp(7.25, 6.75, sr)
        eye = Vector((rad * math.sin(ang), -rad * math.cos(ang), lerp(0.72, 1.05, sr)))
        look = Vector((0.0, 0.0, 0.48))
        lens = 54.0
        roll_deg = lerp(3.5, 0.0, sr)
        fstop = 4.2
        rotor_glow = 1.65 * math.sin(math.pi * clamp(u, 0.0, 1.0))
        studio_scale = 0.76
        rib_intensity = 0.80

    elif shot_id == "S19_Rising_HeroCrane":
        # Bar 19: Car glides to a poised stop; majestic rising crane reveal to Front-Left 3/4 Press Hero!
        us = smoothstep(u) if 0.0 <= u <= 1.0 else u
        ang = lerp(-0.58, -0.74, us)
        rad = lerp(6.75, 7.65, us)
        eye = Vector((rad * math.sin(ang), -rad * math.cos(ang), lerp(0.68, 1.48, us)))
        look = Vector((0.0, -0.06, 0.48))
        lens = 58.0
        fstop = 4.5
        rotor_glow = 1.8 * max(0.0, 1.0 - clamp(u, 0.0, 1.0) * 1.5)
        studio_scale = 0.78
        rib_intensity = lerp(0.65, 0.15, clamp(u, 0.0, 1.0))
        runway_intensity = lerp(0.65, 0.10, clamp(u, 0.0, 1.0))

    elif shot_id == "S20_Outro_Silhouette":
        # Bar 20: Final dead-centered predator silhouette settle + smooth lights-out fade with audio!
        us = clamp(u, 0.0, 1.0)
        eye = lerp3((0.0, -6.55, 0.62), (0.0, -7.15, 0.68), smoothstep(us))
        look = Vector((0.0, -0.65, 0.44))
        lens = 68.0
        fstop = 4.5
        dim = 1.0 - smoothstep((us - 0.15) / 0.72)
        studio_scale = 0.36 * dim
        rib_intensity = 0.0
        runway_intensity = 0.0
        drl_scale = 1.0 - smoothstep((us - 0.70) / 0.28)
        amber_scale = 1.0 - smoothstep((us - 0.60) / 0.28)
        tail_scale = drl_scale

    return {
        "eye": eye,
        "look": look,
        "lens": lens,
        "roll_deg": roll_deg,
        "fstop": fstop,
        "livery": livery,
        "explode": explode,
        "studio_scale": studio_scale,
        "rib_intensity": rib_intensity,
        "runway_intensity": runway_intensity,
        "sweep_y": sweep_y,
        "sweep_energy": sweep_energy,
        "drl_scale": drl_scale,
        "amber_scale": amber_scale,
        "tail_scale": tail_scale,
        "rotor_glow": rotor_glow,
        "exposure_boost": exposure_boost,
    }


def aim_camera(cam_obj: bpy.types.Object, eye: Vector, look: Vector, roll_deg: float):
    cam_obj.location = eye
    direction = (look - eye).normalized()
    q = direction.to_track_quat("-Z", "Y")
    if abs(roll_deg) > 1e-4:
        q = Matrix.Rotation(math.radians(roll_deg), 3, direction).to_quaternion() @ q
    cam_obj.rotation_mode = "QUATERNION"
    cam_obj.rotation_quaternion = q


def apply_scene_state(
    state: dict,
    t_eval: float,
    cam_obj: bpy.types.Object,
    wheel_rigs: dict,
    explode_entries: list,
    floor_mapping,
    stage_lights: dict,
    base_lights: list,
    mat_handles: dict,
    frame_key: int = None,
    do_keyframe: bool = False,
):
    # 1. Camera transform, lens, DOF focus distance & f-stop
    aim_camera(cam_obj, state["eye"], state["look"], state["roll_deg"])
    cam_obj.data.lens = state["lens"]
    cam_obj.data.dof.use_dof = True
    cam_obj.data.dof.focus_distance = (state["look"] - state["eye"]).length
    cam_obj.data.dof.aperture_fstop = state["fstop"]

    # 2. Road travel distance -> Wet floor UV scroll, overhead light ribs & spinning wheels
    dist = get_road_dist(t_eval)
    if floor_mapping is not None:
        # Car drives toward -Y -> road & light ribs stream backward toward +Y!
        floor_mapping.inputs["Location"].default_value[1] = -dist * 0.35

    ribs = stage_lights["ribs"]
    rib_spacing = 4.5
    total_span = len(ribs) * rib_spacing
    shift = dist % rib_spacing
    rib_vis = state["rib_intensity"] > 0.01 or state["runway_intensity"] > 0.01
    for idx, r_obj in enumerate(ribs):
        r_obj.hide_render = not rib_vis
        for ch in r_obj.children:
            ch.hide_render = not rib_vis
        py = -13.5 + idx * rib_spacing + shift
        if py > total_span * 0.55:
            py -= total_span
        r_obj.location = Vector((0.0, py, 0.0))

    # 3. Exploded view positions + spinning wheel rigs
    exp_amt = state["explode"]
    for obj, base_loc, off_vec in explode_entries:
        obj.location = base_loc + off_vec * exp_amt

    for corner, rig in wheel_rigs.items():
        emp = rig["empty"]
        # Scale visual wheel spin cleanly (~0.42 rad/frame @ 58 m/s) so Cycles curved motion_steps=5
        # creates silky circular golden-spoke blur with ZERO >180 deg aliasing or radial distortion!
        theta = (dist * 0.145) / rig["radius"]
        local_spin = theta if rig["side_sign"] < 0.0 else -theta
        emp.rotation_mode = "XYZ"
        emp.rotation_euler = Euler((local_spin, 0.0, 0.0), "XYZ")

    # 4. Keyframe moving transforms when requested (for exact Cycles 3D sub-frame motion blur!)
    if do_keyframe and frame_key is not None:
        cam_obj.keyframe_insert("location", frame=frame_key)
        cam_obj.keyframe_insert("rotation_quaternion", frame=frame_key)
        cam_obj.data.keyframe_insert("lens", frame=frame_key)
        for corner, rig in wheel_rigs.items():
            rig["mount"].keyframe_insert("location", frame=frame_key)
            rig["empty"].keyframe_insert("rotation_euler", frame=frame_key)
        for r_obj in ribs:
            r_obj.keyframe_insert("location", frame=frame_key)
        if exp_amt > 1e-4 or state["livery"] == "crimson":
            for obj, _, _ in explode_entries:
                obj.keyframe_insert("location", frame=frame_key)
        return

    # 5. Non-motion-blurred material, livery & studio lighting updates (applied at center frame f)
    # Subtle 4/4 kick-reactive rim light pulse (gentle 10% energy breathe on every beat!)
    beat_phase = ((t_eval - T_BAR0) / BEAT) % 1.0
    kick_pulse = 1.0 + 0.14 * math.exp(-beat_phase * 8.0) if t_eval >= bar_time(5.0) and t_eval < bar_time(19.5) else 1.0

    for lobj, base_e in base_lights:
        lobj.data.energy = base_e * state["studio_scale"] * kick_pulse

    sw = stage_lights["sweep_light"]
    if state["sweep_y"] is not None:
        sw.location = Vector((0.0, state["sweep_y"], 2.30))
        sw.data.energy = state["sweep_energy"]
    else:
        sw.data.energy = 0.0

    stage_lights["mat_ceil_bsdf"].inputs["Emission Strength"].default_value = 26.0 * state["rib_intensity"]
    stage_lights["mat_runway_bsdf"].inputs["Emission Strength"].default_value = 12.0 * state["runway_intensity"]

    # Livery Metallic Clearcoat Color Switch
    c0, c1 = LIVERIES[state["livery"]]
    if mat_handles["paint_ramp"] is not None:
        mat_handles["paint_ramp"].color_ramp.elements[0].color = c0
        mat_handles["paint_ramp"].color_ramp.elements[1].color = c1

    # LED Emissions & Incandescent Brake Rotor Thermal Glow
    if mat_handles["led_white"]:
        mat_handles["led_white"].inputs["Emission Strength"].default_value = 20.0 * state["drl_scale"]
    if mat_handles["led_amber"]:
        mat_handles["led_amber"].inputs["Emission Strength"].default_value = 15.0 * state["amber_scale"]
    if mat_handles["led_red"]:
        mat_handles["led_red"].inputs["Emission Strength"].default_value = 24.0 * state["tail_scale"]
    if mat_handles["rotor"]:
        mat_handles["rotor"].inputs["Emission Color"].default_value = (1.0, 0.075, 0.004, 1.0)
        mat_handles["rotor"].inputs["Emission Strength"].default_value = state["rotor_glow"]

    bpy.context.scene.view_settings.exposure = -0.08 + state["exposure_boost"]


def clear_all_animation_data(objects: list):
    for obj in objects:
        if obj.animation_data:
            obj.animation_data_clear()
        if hasattr(obj, "data") and obj.data and getattr(obj.data, "animation_data", None):
            obj.data.animation_data_clear()


# ==============================================================================
# 6. Main Render Pipeline (Preview Benchmark OR Full 45s Cycles OptiX Master)
# ==============================================================================
def configure_cycles_render(scene: bpy.types.Scene, samples: int, res_x: int, res_y: int, fps: int):
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 15

    # Real 3D physical Cycles Motion Blur (120 deg cinema automotive shutter for crisp yet silky wheel blur!)
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.35
    scene.render.motion_blur_position = "CENTER"
    scene.render.use_persistent_data = True

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - High Contrast"
    scene.view_settings.exposure = -0.10

    c = scene.cycles
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.028
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    if hasattr(c, "denoising_use_gpu"):
        c.denoising_use_gpu = True
    c.max_bounces = 6
    c.diffuse_bounces = 2
    c.glossy_bounces = 4
    c.transmission_bounces = 5
    c.transparent_max_bounces = 4
    c.sample_clamp_indirect = 8.0

    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.refresh_devices()
    prefs.compute_device_type = "OPTIX"
    for d in prefs.devices:
        d.use = (d.type == "OPTIX")
    c.device = "GPU"


def render_single_shot_frame(
    f_idx: int,
    shot_id: str,
    t0: float,
    t1: float,
    fps: int,
    out_path: Path,
    ctx: dict,
):
    """
    Renders frame `f_idx` with 100% physically accurate, cut-isolated 3D Cycles motion blur
    by keying ONLY frames (f_idx-1, f_idx, f_idx+1) along the current shot's continuous curve!
    """
    scene = ctx["scene"]
    cam_obj = ctx["cam"]
    anim_objs = ctx["anim_objs"]
    clear_all_animation_data(anim_objs)

    shot_dur = max(1e-4, t1 - t0)
    t_center = f_idx / float(fps)

    for df in (-1, 0, 1):
        fk = f_idx + df
        tk = fk / float(fps)
        uk = (tk - t0) / shot_dur
        st = eval_shot_state(shot_id, uk, tk)
        apply_scene_state(
            st,
            tk,
            cam_obj,
            ctx["wheel_rigs"],
            ctx["explode_entries"],
            ctx["floor_mapping"],
            ctx["stage_lights"],
            ctx["base_lights"],
            ctx["mat_handles"],
            frame_key=fk,
            do_keyframe=True,
        )

    # Apply materials & lights cleanly at center timestamp t_center
    st_c = eval_shot_state(shot_id, (t_center - t0) / shot_dur, t_center)
    apply_scene_state(
        st_c,
        t_center,
        cam_obj,
        ctx["wheel_rigs"],
        ctx["explode_entries"],
        ctx["floor_mapping"],
        ctx["stage_lights"],
        ctx["base_lights"],
        ctx["mat_handles"],
        frame_key=f_idx,
        do_keyframe=False,
    )

    scene.frame_set(f_idx)
    scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)


def assemble_video_ffmpeg(frames_dir: Path, out_mp4: Path, fps: int, total_frames: int):
    """
    Encodes the 1920x804 active Cycles frames into a crisp 1920x1080 2.39:1 cinema-scope
    H.264 MP4 with clean black cinema bars, subtle fade-in/fade-out synced to the MP3,
    and zero audio distortion (pure user MP3 25s-70s faded track!).
    """
    ffmpeg = shutil.which("ffmpeg") or r"C:\Users\Administrator\nodejs\ffmpeg.exe"
    vf = (
        "pad=1920:1080:0:138:black,"
        "fade=t=in:st=0:d=1.2,"
        f"fade=t=out:st={DUR - 1.8:.2f}:d=1.8"
    )
    cmd = [
        ffmpeg, "-y", "-v", "warning",
        "-framerate", str(fps),
        "-i", str(frames_dir / "f_%04d.png"),
        "-i", str(AUDIO_FADED),
        "-vf", vf,
        "-c:v", "libx264", "-preset", "slow", "-crf", "15",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
        "-t", f"{DUR:.3f}",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)
    mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"CYCLES MASTER MP4 ENCODED: {out_mp4} ({mb:.2f} MB, {total_frames} frames @ {fps}fps)", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="Render 8 key shot stills + speed benchmark")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--start-frame", type=int, default=0)
    ap.add_argument("--end-frame", type=int, default=-1)
    ap.add_argument("--encode-only", action="store_true")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT_MP4)
    args = ap.parse_args(argv)

    total_frames = int(round(DUR * args.fps))
    if args.encode_only:
        assemble_video_ffmpeg(FRAMES_DIR, args.out, args.fps, total_frames)
        return

    bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))
    scene = bpy.context.scene

    # Active 2.39:1 cinema-scope resolution (1920x804) -> padded to 1920x1080 in FFmpeg!
    # Saves 26% GPU rays while preserving full 1920px crisp horizontal sharpness!
    configure_cycles_render(scene, samples=args.samples, res_x=1920, res_y=804, fps=args.fps)
    setup_compositor_bloom(scene)

    studio_col = bpy.data.collections.get("06_Studio_Cameras_Lights")
    floor_mapping = upgrade_wet_studio_floor()
    stage_lights = create_streaming_light_ribs(studio_col)
    wheel_rigs = setup_spinning_wheel_rigs()
    explode_entries = build_explode_table(wheel_rigs)

    # Create dedicated animated Cinema Camera
    cam_data = bpy.data.cameras.new("Cam_Cinema_Master_Data")
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.05
    cam_data.clip_end = 200.0
    cam_obj = bpy.data.objects.new("Cam_Cinema_Master", cam_data)
    studio_col.objects.link(cam_obj)
    scene.camera = cam_obj

    # Collect original studio softbox area lights & their baseline energies
    base_lights = []
    for obj in studio_col.objects:
        if obj.type == "LIGHT" and obj.name != "Light_Sweep_Awaken":
            base_lights.append((obj, obj.data.energy))

    # Material node handles for fast live livery & LED/rotor updates
    paint_mat = bpy.data.materials.get("Mat_CarPaint_Metallic")
    paint_ramp = next((n for n in paint_mat.node_tree.nodes if n.type == "VALTORGB"), None) if paint_mat else None

    def get_bsdf(mname):
        m = bpy.data.materials.get(mname)
        return next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m else None

    mat_handles = {
        "paint_ramp": paint_ramp,
        "led_white": get_bsdf("Mat_LED_Front_White"),
        "led_amber": get_bsdf("Mat_LED_Front_Amber"),
        "led_red": get_bsdf("Mat_LED_Rear_Crimson"),
        "rotor": get_bsdf("Mat_Brake_CarbonCeramic"),
    }

    anim_objs = (
        [cam_obj]
        + [r["mount"] for r in wheel_rigs.values()]
        + [r["empty"] for r in wheel_rigs.values()]
        + stage_lights["ribs"]
        + [e[0] for e in explode_entries]
    )
    ctx = {
        "scene": scene,
        "cam": cam_obj,
        "wheel_rigs": wheel_rigs,
        "explode_entries": explode_entries,
        "floor_mapping": floor_mapping,
        "stage_lights": stage_lights,
        "base_lights": base_lights,
        "mat_handles": mat_handles,
        "anim_objs": anim_objs,
    }

    # --- MODE A: 8-FRAME PREVIEW & RTX 4070 SUPER BENCHMARK ---
    if args.preview:
        PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
        preview_picks = [
            ("01_bar00_awaken",     "S00_Intro_Awaken",       0.72),
            ("02_bar01_headlight",  "S01_Macro_Headlight",    0.45),
            ("03_bar05_drop1_hero", "S05_Drop1_LowHero",      0.50),
            ("04_bar08_rear3q",     "S08_Rear3Q_Hero",        0.52),
            ("05_bar10_diffuser",   "S10_Low_Diffuser",       0.48),
            ("06_bar12_exploded",   "S12_Break2_Exploded",    0.58),
            ("07_bar13_crimson",    "S13_Drop2_Crimson",      0.50),
            ("08_bar16_hotrotor",   "S16A_Match_FrontWheel",  0.50),
        ]
        shot_lookup = {s[0]: (s[1], s[2]) for s in SHOT_DEFS}
        times_sec = []
        for tag, sid, u_pick in preview_picks:
            t0, t1 = shot_lookup[sid]
            f_pick = int(round(lerp(t0, t1, u_pick) * args.fps))
            out_p = PREVIEW_DIR / f"{tag}.png"
            ts0 = time.time()
            render_single_shot_frame(f_pick, sid, t0, t1, args.fps, out_p, ctx)
            dt = time.time() - ts0
            times_sec.append(dt)
            print(f"[PREVIEW] {tag} ({sid} f={f_pick}) -> {dt:.2f}s | {out_p}", flush=True)

        avg_steady = sum(times_sec[1:]) / max(1, len(times_sec) - 1)
        print("=" * 68, flush=True)
        print(f"BENCHMARK ({args.samples} OptiX samples @ 1920x804, persistent GPU data):", flush=True)
        print(f"  Frame 1 (with BVH init) : {times_sec[0]:.2f}s", flush=True)
        print(f"  Steady avg per frame    : {avg_steady:.2f}s", flush=True)
        print(f"  Est 45s @ 24fps (1080f) : {avg_steady * 1080 / 60:.1f} min", flush=True)
        print(f"  Est 45s @ 30fps (1350f) : {avg_steady * 1350 / 60:.1f} min", flush=True)
        print("=" * 68, flush=True)
        return

    # --- MODE B: FULL 45.0s RESUMABLE CYCLES OPTIX RENDER ---
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    f_lo = max(0, args.start_frame)
    f_hi = total_frames if args.end_frame < 0 else min(total_frames, args.end_frame)

    # Map every frame index cleanly to its exact 4/4-bar shot!
    frame_to_shot = []
    for f in range(total_frames):
        tc = f / float(args.fps)
        matched = SHOT_DEFS[-1]
        for s in SHOT_DEFS:
            if s[1] <= tc < s[2]:
                matched = s
                break
        frame_to_shot.append(matched)

    t_all = time.time()
    rendered_now = 0
    skipped = 0
    for f in range(f_lo, f_hi):
        out_p = FRAMES_DIR / f"f_{f:04d}.png"
        if out_p.exists() and out_p.stat().st_size > 20000:
            skipped += 1
            continue
        sid, t0, t1, _ = frame_to_shot[f]
        render_single_shot_frame(f, sid, t0, t1, args.fps, out_p, ctx)
        rendered_now += 1
        if rendered_now % 20 == 0 or f == f_hi - 1:
            el = time.time() - t_all
            rate = rendered_now / max(el, 0.1)
            rem = (f_hi - 1 - f) / max(rate, 0.01)
            print(
                f"[CYCLES OPTIX] f={f+1:4d}/{total_frames} ({100*(f+1)/total_frames:5.1f}%) | "
                f"{sid:<22} | {1.0/max(rate,1e-4):.2f}s/f | ETA {rem/60:.1f}m",
                flush=True,
            )

    # Save beat sheet log & encode final MP4 if all frames exist
    existing = sum(1 for f in range(total_frames) if (FRAMES_DIR / f"f_{f:04d}.png").exists())
    print(f"RENDER PASS FINISHED: rendered={rendered_now}, skipped={skipped}, total_ready={existing}/{total_frames}", flush=True)
    if existing == total_frames:
        assemble_video_ffmpeg(FRAMES_DIR, args.out, args.fps, total_frames)


if __name__ == "__main__":
    main()

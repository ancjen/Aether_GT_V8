"""
Refined Streamlined Cabin ('02_Cabin'), Aerodynamic Kit ('03_Aero_Kit'), and
Futuristic Front & Rear LED Lighting ('04_Lights_LED') for the Aether GT-V8 Supercar.
"""

import math
import bmesh
import bpy
from mathutils import Vector

from mesh_utils import (
    add_grid_flanges,
    catmull_rom_1d,
    create_bmesh_object,
    create_quad_grid_object,
    lerp,
    smooth_step,
)


# ==============================================================================
# 02_CABIN: Teardrop Glass Canopy, Roof Panel, Wing Mirrors, Strictly Bounded Cockpit
# ==============================================================================

def _canopy_sill_x(v: float) -> float:
    pts = [
        (0.00, 0.624),
        (0.22, 0.628),
        (0.50, 0.615),
        (0.78, 0.465),
        (1.00, 0.195),
    ]
    return catmull_rom_1d(pts, v)


def _canopy_center_z(y: float) -> float:
    pts = [
        (-0.560, 0.738),
        (-0.220, 0.960),
        (0.180, 1.132),
        (0.680, 1.074),
        (1.150, 0.940),
        (1.540, 0.808),
    ]
    return catmull_rom_1d(pts, y)


def _canopy_sill_z(y: float) -> float:
    pts = [
        (-0.560, 0.744),
        (-0.250, 0.755),
        (0.250, 0.774),
        (0.750, 0.804),
        (1.200, 0.814),
        (1.540, 0.798),
    ]
    return catmull_rom_1d(pts, y)


def build_cabin(col: bpy.types.Collection, mats: dict):
    # 1. Streamlined Wraparound Teardrop Dark Glass Canopy (matches hood cowl wrap 0.214!)
    nu = 18
    nv = 26
    glass_grid = []
    for i in range(nu):
        u = i / (nu - 1)
        u_pos = 0.35 * (u * u) + 0.65 * u if i == 1 else u
        row = []
        for j in range(nv):
            v = j / (nv - 1)
            cowl_wrap = 0.214 * (u_pos ** 1.75) * (1.0 - smooth_step(v / 0.42))
            y = lerp(-0.558, 1.540, v) + cowl_wrap

            xs = _canopy_sill_x(v)
            x = xs * u_pos

            zc = _canopy_center_z(y)
            zs = _canopy_sill_z(y)
            arch_power = lerp(1.95, 2.25, v)
            z = lerp(zc, zs, u_pos ** arch_power)
            row.append(Vector((x, y, z)))
        glass_grid.append(row)

    create_quad_grid_object(
        "Cabin_Glass_Canopy",
        glass_grid,
        col,
        material=mats["glass"],
        outward_hint=Vector((0.3, -0.2, 1.0)),
        mirror_x=True,
        solidify_thickness=0.005,
    )

    # 2. Sleek Obsidian Metallic Roof Crown Panel
    roof_grid = []
    for i in range(12):
        u = i / 11
        u_pos = (0.35 * u * u + 0.65 * u if i == 1 else u) * 0.74
        row = []
        for j in range(14):
            v = lerp(0.28, 0.74, j / 13)
            cowl_wrap = 0.214 * (u_pos ** 1.75) * (1.0 - smooth_step(v / 0.42))
            y = lerp(-0.558, 1.540, v) + cowl_wrap
            xs = _canopy_sill_x(v)
            x = xs * u_pos
            zc = _canopy_center_z(y) + 0.004
            zs = _canopy_sill_z(y) + 0.004
            z = lerp(zc, zs, u_pos ** lerp(1.95, 2.25, v))
            row.append(Vector((x, y, z)))
        roof_grid.append(row)

    roof_grid = add_grid_flanges(
        roof_grid,
        outward_hint=Vector((0.0, 0.0, 1.0)),
        u_start_depth=0.0,
        u_end_depth=0.006,
        v_start_depth=0.006,
        v_end_depth=0.006,
    )
    create_quad_grid_object(
        "Cabin_Roof_Panel",
        roof_grid,
        col,
        material=mats["obsidian"],
        outward_hint=Vector((0.0, 0.0, 1.0)),
        mirror_x=True,
    )

    # A-Pillar & Window Sill Trim Rail (tucked flush at front cowl without protruding sharp tip!)
    rail_grid = []
    for i in range(6):
        tu = i / 5
        u_pos = lerp(0.92, 1.002, tu)
        row = []
        for j in range(24):
            v = lerp(0.03, 0.98, j / 23)
            cowl_wrap = 0.214 * (u_pos ** 1.75) * (1.0 - smooth_step(v / 0.42))
            y = lerp(-0.558, 1.540, v) + cowl_wrap
            xs = _canopy_sill_x(v)
            x = xs * u_pos
            zc = _canopy_center_z(y) + 0.001
            zs = _canopy_sill_z(y) + 0.001
            z = lerp(zc, zs, min(1.01, u_pos) ** lerp(1.95, 2.25, v))
            row.append(Vector((x, y, z)))
        rail_grid.append(row)

    create_quad_grid_object(
        "Cabin_Pillars_Trim",
        rail_grid,
        col,
        material=mats["obsidian"],
        outward_hint=Vector((0.8, 0.0, 0.6)),
        mirror_x=True,
        solidify_thickness=0.007,
    )

    # 3. Aerodynamic Wing-Stalk Side Mirrors
    stalk_grid = []
    for i in range(10):
        u = i / 9
        cx = lerp(0.835, 0.990, u)
        cy = lerp(-0.320, -0.265, smooth_step(u))
        cz = lerp(0.748, 0.832, smooth_step(u))
        row = []
        for j in range(10):
            ang = 2.0 * math.pi * j / 10
            ly = 0.028 * math.cos(ang)
            lz = 0.0065 * math.sin(ang)
            row.append(Vector((cx, cy + ly, cz + lz)))
        stalk_grid.append(row)
    create_quad_grid_object(
        "Cabin_Mirror_Stalks",
        stalk_grid,
        col,
        material=mats["carbon"],
        outward_hint=Vector((0.0, 0.0, 1.0)),
        mirror_x=True,
        cyclic_v=True,
    )

    pod_grid = []
    for i in range(10):
        u = i / 9
        x = lerp(0.955, 1.080, u)
        scale = math.sin(math.pi * (0.12 + 0.82 * u)) ** 0.65
        row = []
        for j in range(12):
            ang = 2.0 * math.pi * j / 12
            dy = 0.055 * scale * math.cos(ang)
            if dy > 0.016:
                dy = 0.016
            dz = 0.026 * scale * math.sin(ang)
            cy = -0.260 + 0.026 * u
            cz = 0.836 + 0.009 * u
            row.append(Vector((x, cy + dy, cz + dz)))
        pod_grid.append(row)
    create_quad_grid_object(
        "Cabin_Aero_Mirror_Pods",
        pod_grid,
        col,
        material=mats["carbon"],
        outward_hint=Vector((1.0, -0.5, 0.5)),
        mirror_x=True,
        cyclic_v=True,
    )

    mg_grid = []
    for i in range(6):
        u = lerp(0.14, 0.88, i / 5)
        x = lerp(0.955, 1.080, u)
        scale = math.sin(math.pi * (0.12 + 0.82 * u)) ** 0.65
        row = []
        for j in range(6):
            v = lerp(-0.72, 0.72, j / 5)
            cy = -0.260 + 0.026 * u + 0.018 * scale
            cz = 0.836 + 0.009 * u + 0.021 * scale * v
            row.append(Vector((x, cy, cz)))
        mg_grid.append(row)
    create_quad_grid_object(
        "Cabin_Mirror_Glass",
        mg_grid,
        col,
        material=mats["mirror"],
        outward_hint=Vector((0.0, 1.0, 0.0)),
        mirror_x=True,
    )

    # 4. Strictly Bounded Racing Cockpit Interior Tub, Bucket Seats & Steering Yoke
    # Every vertex is strictly clamped >= 45mm below the glass canopy and body sills!
    tub_grid = []
    for i in range(10):
        u = i / 9
        row = []
        for j in range(14):
            v = j / 13
            y = lerp(-0.34, 0.85, v)
            x = 0.48 * u
            dash = 0.30 * smooth_step(((-0.08) - y) / 0.24) * (1.0 - 0.35 * (u ** 2))
            bulkhead = 0.32 * smooth_step((y - 0.52) / 0.30)
            tunnel = 0.12 * math.exp(-((x / 0.11) ** 2))
            z = min(0.685, 0.36 + max(dash, bulkhead) + tunnel)
            row.append(Vector((x, y, z)))
        tub_grid.append(row)
    create_quad_grid_object(
        "Cabin_Cockpit_Tub_Dash",
        tub_grid,
        col,
        material=mats["alcantara"],
        outward_hint=Vector((0.0, 0.0, 1.0)),
        mirror_x=True,
    )

    # Twin Exposed-Carbon FIA GT3 Monocoque Bucket Seats with Winged Head-Restraint Halo Ears
    # (X centered at +-0.235, strictly bounded inside canopy: max Z=0.875, max |X|=0.405!)
    seat_grid = []
    for i in range(13):
        u = lerp(-1.0, 1.0, i / 12)
        row = []
        for j in range(16):
            v = j / 15
            if v < 0.40:
                tl = v / 0.40
                y = lerp(-0.04, 0.29, tl)
                z = lerp(0.435, 0.378, smooth_step(tl))
                bolster_z = 0.052 * (u ** 4)
                bolster_y = 0.0
                half_w = lerp(0.158, 0.164, tl)
            else:
                tl = (v - 0.40) / 0.60
                y = lerp(0.29, 0.485, tl)
                z = lerp(0.378, 0.872, tl)
                # Deep shoulder/rib containment wings + iconic FIA winged side head-restraint halo ears at tl > 0.68!
                rib_wing = 0.056 * (u ** 4) * math.sin(math.pi * min(1.0, tl * 1.15))
                halo_ear = 0.072 * smooth_step((tl - 0.66) / 0.24) * (1.0 - 0.35 * smooth_step((tl - 0.90) / 0.10)) * (u ** 4)
                bolster_y = -(rib_wing + halo_ear)
                bolster_z = 0.012 * (u ** 2) * (1.0 - tl)
                # Waist narrows slightly mid-back, flares cleanly at shoulders & halo head wings!
                w_shoulder = 0.168 * (1.0 - 0.28 * smooth_step((tl - 0.55) / 0.45)) + 0.036 * smooth_step((tl - 0.68) / 0.22) * (1.0 - 0.45 * smooth_step((tl - 0.90) / 0.10))
                half_w = w_shoulder
            x = 0.235 + half_w * u
            row.append(Vector((x, y + bolster_y, z + bolster_z)))
        seat_grid.append(row)
    create_quad_grid_object(
        "Cabin_GT3_Bucket_Seats",
        seat_grid,
        col,
        material=mats["carbon"],
        outward_hint=Vector((0.0, -0.6, 0.8)),
        mirror_x=True,
        solidify_thickness=0.014,
    )

    # Segmented Ribbed Contrast-Alcantara GT3 Seat Cushion Pads (thigh, lumbar, shoulder & headrest inserts!)
    bm_pads = bmesh.new()
    # 1. Thigh & Seat-Bottom Ribbed Alcantara Cushion Pads (3 segmented transverse bolster ribs)
    for k_rib in range(3):
        ty = k_rib / 2.0
        cy = lerp(0.015, 0.225, ty)
        cz = lerp(0.434, 0.398, ty)
        bmesh.ops.create_cube(bm_pads, size=1.0)
        for v in bm_pads.verts[-8:]:
            v.co = Vector((
                0.235 + v.co.x * 0.215,
                cy + v.co.y * 0.078,
                cz + v.co.z * 0.022 + 0.008 * (abs(v.co.x) ** 2),
            ))
    # 2. Lumbar, Mid-Back & Headrest Contoured Alcantara Backrest Pads
    for cy, cz, pw, ph in [
        (0.322, 0.485, 0.210, 0.095),
        (0.368, 0.595, 0.218, 0.105),
        (0.415, 0.705, 0.195, 0.088),
        (0.452, 0.818, 0.135, 0.078),
    ]:
        bmesh.ops.create_cube(bm_pads, size=1.0)
        for v in bm_pads.verts[-8:]:
            v.co = Vector((
                0.235 + v.co.x * pw,
                cy + v.co.y * 0.022 + v.co.z * 0.032,
                cz + v.co.z * ph,
            ))
    # 3. Slim Padded Side Head-Halo Inner Cheek Cushions (tucked flush inside FIA carbon halo ears)
    for sx_ear in (-0.106, 0.106):
        bmesh.ops.create_cube(bm_pads, size=1.0)
        for v in bm_pads.verts[-8:]:
            v.co = Vector((
                0.235 + sx_ear + v.co.x * 0.010,
                0.422 + v.co.y * 0.054,
                0.816 + v.co.z * 0.052,
            ))
    create_bmesh_object(
        "Cabin_GT3_Seat_Cushions",
        bm_pads,
        col,
        material=mats["alcantara_pad"],
        mirror_x=True,
        subsurf_levels=2,
        subsurf_render=2,
        crease_all_sharp_angle=52.0,
    )

    # Sculpted Multi-Part FIA GT3 Butterfly Carbon Steering Wheel (carbon plate + ergonomic Alcantara grips + billet hub!)
    bm_yoke = bmesh.new()
    # Sculpted carbon butterfly main faceplate + upper/lower flat D-bridges + side thumb-spoke cutouts
    for gx, gz, w_bar, h_bar, d_bar in [
        (0.0,    0.678, 0.145, 0.068, 0.018),  # central carbon telemetry faceplate
        (0.0,    0.736, 0.206, 0.018, 0.019),  # top flat motorsport bridge
        (0.0,    0.620, 0.194, 0.018, 0.019),  # bottom flat bridge
        (-0.082, 0.684, 0.048, 0.024, 0.016),  # left thumb spoke
        ( 0.082, 0.684, 0.048, 0.024, 0.016),  # right thumb spoke
    ]:
        bmesh.ops.create_cube(bm_yoke, size=1.0)
        for v in bm_yoke.verts[-8:]:
            v.co = Vector((
                -0.235 + gx + v.co.x * w_bar,
                -0.072 + v.co.y * d_bar + (gz - 0.678) * 0.22,
                gz + v.co.z * h_bar,
            ))
    # Steering column shaft + quick-release splines connecting back into dash binnacle
    bmesh.ops.create_cube(bm_yoke, size=1.0)
    for v in bm_yoke.verts[-8:]:
        v.co = Vector((-0.235 + v.co.x * 0.036, -0.145 + v.co.y * 0.130, 0.672 + v.co.z * 0.036))
    create_bmesh_object(
        "Cabin_GT3_Steering_Yoke",
        bm_yoke,
        col,
        material=mats["carbon"],
        mirror_x=False,
        subsurf_levels=2,
        subsurf_render=2,
        crease_all_sharp_angle=48.0,
    )

    # Ergonomic Continuous Lofted Alcantara Steering-Wheel Handgrips (smooth curved oval tubes, zero beads!)
    bm_grips = bmesh.new()
    n_g_len = 13
    n_g_ring = 10
    for sx_g in (-1.0, 1.0):
        g_rings = []
        for s_i in range(n_g_len):
            tg = s_i / (n_g_len - 1)
            gz = lerp(0.616, 0.740, tg)
            # Sweeps smoothly inward at top/bottom to meet carbon D-bridges, bulges ergonomically at thumb rests!
            gx = sx_g * (0.094 + 0.025 * math.sin(math.pi * tg) ** 0.65)
            gy = -0.068 + (gz - 0.678) * 0.22
            # Smoothly taper tips at tg=0 & tg=1 into the carbon bridge
            taper = 0.78 + 0.22 * math.sin(math.pi * tg)
            rx = 0.0135 * taper
            ry = 0.0165 * taper
            ring_v = []
            for j in range(n_g_ring):
                a = 2.0 * math.pi * j / n_g_ring
                ring_v.append(bm_grips.verts.new(Vector((
                    -0.235 + gx + rx * math.cos(a),
                    gy + ry * math.sin(a),
                    gz,
                ))))
            g_rings.append(ring_v)
        for s_i in range(n_g_len - 1):
            for j in range(n_g_ring):
                jn = (j + 1) % n_g_ring
                bm_grips.faces.new((g_rings[s_i][j], g_rings[s_i][jn], g_rings[s_i + 1][jn], g_rings[s_i + 1][j]))
        # Clean quad end-caps using center pinch ring (100% pure quad!)
        for end_ring, dz_cap in [(g_rings[0], -0.004), (g_rings[-1], +0.004)]:
            c_pt = sum((v.co for v in end_ring), Vector()) / n_g_ring + Vector((0.0, 0.0, dz_cap))
            in_ring = [bm_grips.verts.new(v.co.lerp(c_pt, 0.85)) for v in end_ring]
            for j in range(n_g_ring):
                jn = (j + 1) % n_g_ring
                if dz_cap < 0:
                    bm_grips.faces.new((end_ring[j], in_ring[j], in_ring[jn], end_ring[jn]))
                else:
                    bm_grips.faces.new((end_ring[j], end_ring[jn], in_ring[jn], in_ring[j]))
    create_bmesh_object(
        "Cabin_Steering_Wheel_Grips",
        bm_grips,
        col,
        material=mats["alcantara_pad"],
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=2,
    )

    bm_wiper = bmesh.new()
    bmesh.ops.create_cube(bm_wiper, size=1.0)
    for v in bm_wiper.verts:
        t = v.co.y + 0.5
        wy = lerp(-0.54, -0.08, t)
        wz = _canopy_center_z(wy) + 0.008
        v.co.x *= 0.014
        v.co.y = wy
        v.co.z = wz + v.co.z * 0.006
    create_bmesh_object(
        "Cabin_Center_Wiper",
        bm_wiper,
        col,
        material=mats["satin_black"],
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=2,
    )


# ==============================================================================
# 03_AERO_KIT: Splitter, Sleek Canards, Louvers, Side Skirts, Side Scoop, Wing, Diffuser
# ==============================================================================

def build_aero_kit(col: bpy.types.Collection, mats: dict):
    # 1. Front Carbon GT3 Splitter + Integrated Outer Vortex Endplates
    nu = 24
    nv = 10
    sp_grid = []
    for i in range(nu):
        u = i / (nu - 1)
        u_pos = 0.35 * (u * u) + 0.65 * u if i == 1 else u
        row = []
        for j in range(nv):
            v = j / (nv - 1)
            if u_pos <= 0.90:
                tu = u_pos / 0.90
                x = 0.995 * tu
                y_front = -2.465 + 0.600 * (tu ** 1.68)
                y_rear = -2.200 + 0.390 * (tu ** 1.50)
                y = lerp(y_front, y_rear, v)
                throat = 0.022 * math.exp(-((tu / 0.22) ** 4)) * (1.0 - 0.35 * v)
                z = 0.072 + throat + 0.005 * v
            else:
                te = (u_pos - 0.90) / 0.10
                x = 0.995 + 0.006 * te
                y_front = -1.865 + 0.030 * te
                y_rear = -1.805
                y = lerp(y_front, y_rear, v)
                z = 0.074 + 0.135 * (te ** 0.85) * (0.50 + 0.50 * v)
            row.append(Vector((x, y, z)))
        sp_grid.append(row)

    create_quad_grid_object(
        "Aero_Front_Splitter",
        sp_grid,
        col,
        material=mats["carbon"],
        outward_hint=Vector((0.0, 0.0, 1.0)),
        mirror_x=True,
        solidify_thickness=0.009,
    )

    # Razor-Sleek Twin Front Carbon Dive-Planes (Canards)
    for idx, (z_base, y_off, span_x) in enumerate([(0.165, 0.0, 0.036), (0.225, -0.025, 0.030)]):
        can_grid = []
        for i in range(10):
            u = i / 9
            row = []
            for j in range(8):
                v = j / 7
                y_in = lerp(-2.06 + y_off, -1.83, v)
                x_in = lerp(0.885, 0.972, v)
                x = x_in + (span_x + 0.018 * (1.0 - v)) * smooth_step(u)
                y = y_in + 0.025 * u
                winglet = 0.028 * (max(0.0, (u - 0.68) / 0.32) ** 1.6)
                z = z_base + 0.022 * v + 0.008 * u + winglet
                row.append(Vector((x, y, z)))
            can_grid.append(row)
        create_quad_grid_object(
            f"Aero_Front_Canard_{idx + 1}",
            can_grid,
            col,
            material=mats["carbon"],
            outward_hint=Vector((0.2, -0.2, 1.0)),
            mirror_x=True,
            solidify_thickness=0.0035,
        )

    # 2. Carbon V8 Hood Extractor Louvers & Front Fender Top GT3 Louvers
    bm_hl = bmesh.new()
    for ly in [-1.66, -1.49, -1.32, -1.15]:
        bmesh.ops.create_cube(bm_hl, size=1.0)
        hz = catmull_rom_1d(
            [(-2.24, 0.415), (-1.44, 0.635), (-0.56, 0.740)], ly
        ) - 0.032
        for v in bm_hl.verts[-8:]:
            tx = v.co.x + 0.5
            ty = v.co.y
            v.co.x = lerp(0.15, 0.34, tx)
            v.co.y = ly + ty * 0.068 + 0.032 * tx
            v.co.z = hz + ty * 0.015 + v.co.z * 0.0035
    create_bmesh_object(
        "Aero_Hood_V8_Louvers",
        bm_hl,
        col,
        material=mats["carbon"],
        mirror_x=True,
        subsurf_levels=1,
        subsurf_render=2,
        crease_all_sharp_angle=50.0,
    )

    bm_fl = bmesh.new()
    for k in range(5):
        ly = lerp(-1.56, -1.28, k / 4)
        bmesh.ops.create_cube(bm_fl, size=1.0)
        for v in bm_fl.verts[-8:]:
            tx = v.co.x + 0.5
            ty = v.co.y
            v.co.x = lerp(0.75, 0.88, tx)
            v.co.y = ly + ty * 0.032 + 0.015 * tx
            v.co.z = 0.728 - 0.008 * abs(k - 2) + ty * 0.010 + v.co.z * 0.003
    create_bmesh_object(
        "Aero_Fender_GT3_Louvers",
        bm_fl,
        col,
        material=mats["carbon"],
        mirror_x=True,
        subsurf_levels=1,
        subsurf_render=2,
        crease_all_sharp_angle=50.0,
    )

    # 3. Exposed Carbon Ground-Effect Side Skirts + Rear Shark-Fin Bargeboard + Side Intake Blade
    sk_grid = []
    for i in range(12):
        u = i / 11
        row = []
        for j in range(18):
            v = j / 17
            y = lerp(-1.03, 0.900, v)
            if u <= 0.82:
                tu = u / 0.82
                x = lerp(0.80, 0.998, tu)
                z = 0.075 + 0.007 * (1.0 - tu)
            else:
                tf = (u - 0.82) / 0.18
                fin_h = lerp(0.024, 0.215, smooth_step((v - 0.72) / 0.28))
                x = 0.998 + 0.006 * tf
                z = 0.075 + fin_h * tf
            row.append(Vector((x, y, z)))
        sk_grid.append(row)
    create_quad_grid_object(
        "Aero_Side_Skirts",
        sk_grid,
        col,
        material=mats["carbon"],
        outward_hint=Vector((0.3, 0.0, 1.0)),
        mirror_x=True,
        solidify_thickness=0.008,
    )

    # (Side intake aero shroud is built surface-conformed via raycast in details.py so it hugs Body_Aero_Side_Flank with zero clipping!)

    # 4. Central Carbon Dorsal Aero Spine Fin
    fin_grid = []
    for i in range(8):
        u = i / 7
        row = []
        for j in range(12):
            v = j / 11
            y = lerp(0.98, 1.90, v)
            z_base = lerp(0.955, 0.755, v)
            z_top = lerp(0.982, 0.865, smooth_step(v))
            if u > 0.6 and v > 0.85:
                y -= 0.045 * (u - 0.6) * (v - 0.85) / 0.15
            z = lerp(z_base, z_top, u)
            row.append(Vector((0.0, y, z)))
        fin_grid.append(row)
    create_quad_grid_object(
        "Aero_Dorsal_Spine_Fin",
        fin_grid,
        col,
        material=mats["carbon"],
        outward_hint=Vector((1.0, 0.0, 0.0)),
        mirror_x=False,
        solidify_thickness=0.007,
    )

    # 5. Low-Slung FIA GT3 Swan-Neck Dual-Element Rear Wing (flush with 1.132m roofline!)
    nw_u = 18
    nw_v = 16
    wing_grid = []
    for i in range(nw_u):
        u = i / (nw_u - 1)
        u_pos = 0.35 * (u * u) + 0.65 * u if i == 1 else u
        x = 0.960 * u_pos

        # Clean taut GT3 mainplane height (~1.115m center rising softly to 1.130m, subtle sweep!)
        wing_z = 1.115 + 0.016 * smooth_step(min(1.0, u_pos / 0.50)) - 0.008 * (u_pos ** 3)
        sweep_y = 2.145 + 0.068 * (u_pos ** 1.75)
        chord = lerp(0.295, 0.250, u_pos ** 1.3)
        aoa = math.radians(-10.0)

        row = []
        for j in range(nw_v):
            ang = 2.0 * math.pi * j / nw_v
            c_t = 0.5 * (1.0 - math.cos(ang))
            thick = 0.12 * chord * math.sin(ang) * (1.0 - 0.45 * c_t)
            camber = -0.052 * chord * math.sin(math.pi * c_t)
            ly = (c_t - 0.45) * chord
            lz = camber + thick
            ry = ly * math.cos(aoa) - lz * math.sin(aoa)
            rz = ly * math.sin(aoa) + lz * math.cos(aoa)
            row.append(Vector((x, sweep_y + ry, wing_z + rz)))
        wing_grid.append(row)

    create_quad_grid_object(
        "Aero_Rear_Wing_Mainplane",
        wing_grid,
        col,
        material=mats["carbon"],
        outward_hint=Vector((0.0, 0.0, 1.0)),
        mirror_x=True,
        cyclic_v=True,
    )

    # Secondary Slotted Upper Flap
    flap_grid = []
    for i in range(nw_u):
        u = i / (nw_u - 1)
        u_pos = 0.35 * (u * u) + 0.65 * u if i == 1 else u
        x = 0.956 * u_pos
        wing_z = 1.156 + 0.016 * smooth_step(min(1.0, u_pos / 0.50)) - 0.008 * (u_pos ** 3)
        sweep_y = 2.310 + 0.062 * (u_pos ** 1.75)
        chord = lerp(0.100, 0.085, u_pos)
        aoa = math.radians(-22.0)
        row = []
        for j in range(12):
            ang = 2.0 * math.pi * j / 12
            c_t = 0.5 * (1.0 - math.cos(ang))
            thick = 0.13 * chord * math.sin(ang) * (1.0 - 0.4 * c_t)
            camber = -0.055 * chord * math.sin(math.pi * c_t)
            ly = (c_t - 0.35) * chord
            lz = camber + thick
            ry = ly * math.cos(aoa) - lz * math.sin(aoa)
            rz = ly * math.sin(aoa) + lz * math.cos(aoa)
            row.append(Vector((x, sweep_y + ry, wing_z + rz)))
        flap_grid.append(row)

    create_quad_grid_object(
        "Aero_Rear_Wing_UpperFlap",
        flap_grid,
        col,
        material=mats["carbon"],
        outward_hint=Vector((0.0, 0.2, 1.0)),
        mirror_x=True,
        cyclic_v=True,
    )

    # True Swan-Neck Top-Mounted Pylons (tapered closed ends, hooking cleanly onto wing upper surface!)
    swan_spine = [
        (0.00, 1.84, 0.755, 0.17),
        (0.28, 1.94, 0.920, 0.13),
        (0.56, 2.01, 1.095, 0.10),
        (0.78, 2.04, 1.188, 0.088),  # Swan-neck hook apex above mainplane!
        (0.92, 2.11, 1.170, 0.082),
        (1.00, 2.15, 1.124, 0.085),  # Embedded cleanly into top of mainplane!
    ]
    pylon_grid = []
    np_u = 20
    np_v = 12
    for i in range(np_u):
        u = i / (np_u - 1)
        cy = catmull_rom_1d([(p[0], p[1]) for p in swan_spine], u)
        cz = catmull_rom_1d([(p[0], p[2]) for p in swan_spine], u)
        ch = catmull_rom_1d([(p[0], p[3]) for p in swan_spine], u)
        cx = lerp(0.310, 0.335, smooth_step(u))
        cap = (math.sin(math.pi * min(0.98, max(0.02, u))) ** 0.15)
        row = []
        for j in range(np_v):
            ang = 2.0 * math.pi * j / np_v
            lx = 0.010 * math.sin(ang) * cap
            ly = 0.5 * ch * math.cos(ang) * cap
            row.append(Vector((cx + lx, cy + ly, cz)))
        pylon_grid.append(row)

    create_quad_grid_object(
        "Aero_Rear_Wing_SwanNeck_Pylons",
        pylon_grid,
        col,
        material=mats["obsidian"],
        outward_hint=Vector((1.0, 0.0, 0.0)),
        mirror_x=True,
        cyclic_v=True,
    )

    # Sculpted Swept GT3 Wing Endplates
    ep_grid = []
    for i in range(10):
        u = i / 9
        row = []
        for j in range(10):
            v = j / 9
            z = lerp(0.895, 1.225, u)
            y_lead = lerp(2.15, 1.99, smooth_step(u))
            y_trail = lerp(2.42, 2.39, u)
            y = lerp(y_lead, y_trail, v)
            inward_tuck = -0.020 * ((1.0 - smooth_step(u / 0.45)) ** 1.5)
            x = 0.962 + inward_tuck
            row.append(Vector((x, y, z)))
        ep_grid.append(row)

    create_quad_grid_object(
        "Aero_Rear_Wing_Endplates",
        ep_grid,
        col,
        material=mats["carbon"],
        outward_hint=Vector((1.0, 0.0, 0.0)),
        mirror_x=True,
        solidify_thickness=0.007,
    )

    # 6. Tucked Multi-Tunnel Ground-Effect Rear Diffuser (X <= 0.92 inside rear fascia!) + 6 Strakes
    nd_u = 24
    nd_v = 14
    diff_grid = []
    for i in range(nd_u):
        u = i / (nd_u - 1)
        u_pos = 0.35 * (u * u) + 0.65 * u if i == 1 else u
        row = []
        for j in range(nd_v):
            v = j / (nd_v - 1)
            if u_pos <= 0.92:
                tu = u_pos / 0.92
                x = 0.915 * tu
                keel_tuck = 0.045 * math.exp(-((tu / 0.12) ** 2)) * smooth_step(v)
                y = lerp(1.54, 2.375 - 0.065 * (tu ** 2), v) - keel_tuck
                base_ramp = lerp(0.084, 0.340, v ** 1.25)
                keel_dip = -0.082 * math.exp(-((tu / 0.09) ** 2)) * smooth_step(v)
                tunnel_arch = 0.038 * (math.sin(2.0 * math.pi * min(0.5, abs(tu - 0.48))) ** 2) * smooth_step(v)
                z = base_ramp + keel_dip + tunnel_arch
            else:
                tw = (u_pos - 0.92) / 0.08
                x = 0.915 + 0.010 * tw
                y = lerp(1.68, 2.310, v)
                z_top = lerp(0.11, 0.340, v ** 1.25)
                z = lerp(z_top, 0.100, tw)
            row.append(Vector((x, y, z)))
        diff_grid.append(row)

    create_quad_grid_object(
        "Aero_Rear_Diffuser_Tunnel",
        diff_grid,
        col,
        material=mats["carbon"],
        outward_hint=Vector((0.0, 0.3, -1.0)),
        mirror_x=True,
        solidify_thickness=0.009,
    )

    for idx, sx in enumerate([0.160, 0.395, 0.640]):
        st_grid = []
        for i in range(8):
            u = i / 7
            row = []
            for j in range(12):
                v = j / 11
                y = lerp(1.68, 2.355 - 0.035 * idx, v)
                tv = (y - 1.54) / (2.375 - 1.54)
                z_roof = lerp(0.084, 0.335, max(0.0, min(1.0, tv)) ** 1.25)
                z_bot = lerp(0.084, 0.110 + 0.016 * idx, smooth_step(v))
                y_cut = y - 0.035 * (1.0 - u) * smooth_step((v - 0.7) / 0.3)
                z = lerp(z_bot, z_roof, u)
                row.append(Vector((sx, y_cut, z)))
            st_grid.append(row)
        create_quad_grid_object(
            f"Aero_Diffuser_Strake_{idx + 1}",
            st_grid,
            col,
            material=mats["carbon"],
            outward_hint=Vector((1.0, 0.0, 0.0)),
            mirror_x=True,
            solidify_thickness=0.008,
        )

    ex_grid = []
    for i in range(10):
        tu = i / 9
        row = []
        for j in range(20):
            ang = 2.0 * math.pi * j / 20
            rad = lerp(0.042, 0.048, smooth_step(tu))
            px = 0.240 + rad * math.cos(ang) * 1.12
            py = lerp(2.14, 2.300, tu) - 0.012 * math.sin(ang) * tu
            pz = 0.435 + rad * math.sin(ang) * 0.92
            row.append(Vector((px, py, pz)))
        ex_grid.append(row)
    create_quad_grid_object(
        "Aero_Rear_Titanium_Exhausts",
        ex_grid,
        col,
        material=mats["titanium"],
        outward_hint=Vector((0.0, 1.0, 0.0)),
        mirror_x=True,
        cyclic_v=True,
        solidify_thickness=0.004,
    )


# ==============================================================================
# 04_LIGHTS_LED: Front Cyber-Hook DRL & Matrix Pods + Rear Horizon LED Lightbar
# ==============================================================================

def build_lights(col: bpy.types.Collection, mats: dict):
    # 1. Front Cyber-Hook Continuous LED DRL Blade (strictly bounded INSIDE polycarbonate lens X in [0.492, 0.892] — ZERO grille poke-out!)
    drl_spine = [
        (0.00, 0.492, -2.288, 0.328),
        (0.26, 0.625, -2.228, 0.336),
        (0.52, 0.775, -2.148, 0.336),
        (0.70, 0.888, -2.062, 0.316),
        (0.82, 0.884, -2.064, 0.268),
        (1.00, 0.630, -2.182, 0.256),
    ]
    nd_u = 28
    nd_v = 8
    drl_grid = []
    for i in range(nd_u):
        u = i / (nd_u - 1)
        cx = catmull_rom_1d([(p[0], p[1]) for p in drl_spine], u)
        cy = catmull_rom_1d([(p[0], p[2]) for p in drl_spine], u)
        cz = catmull_rom_1d([(p[0], p[3]) for p in drl_spine], u)
        row = []
        for j in range(nd_v):
            ang = 2.0 * math.pi * j / nd_v
            ly = 0.013 * math.cos(ang)
            lz = 0.0065 * math.sin(ang)
            row.append(Vector((cx, cy + ly, cz + lz)))
        drl_grid.append(row)

    create_quad_grid_object(
        "Lights_Front_DRL_CyberHook",
        drl_grid,
        col,
        material=mats["led_white"],
        outward_hint=Vector((0.2, -1.0, 0.0)),
        mirror_x=True,
        cyclic_v=True,
    )

    # 2. Triple Matrix LED Projector Cubes + Dark Bezel Housing
    bm_proj = bmesh.new()
    for px, py, pz in [
        (0.555, -2.195, 0.296),
        (0.662, -2.132, 0.300),
        (0.768, -2.062, 0.302),
    ]:
        bmesh.ops.create_cube(bm_proj, size=1.0)
        for v in bm_proj.verts[-8:]:
            v.co.x = px + v.co.x * 0.055 + v.co.y * 0.012
            v.co.y = py + v.co.y * 0.030 + v.co.x * 0.008
            v.co.z = pz + v.co.z * 0.022
    create_bmesh_object(
        "Lights_Front_Matrix_Projectors",
        bm_proj,
        col,
        material=mats["led_white"],
        mirror_x=True,
        subsurf_levels=1,
        subsurf_render=2,
        crease_all_sharp_angle=45.0,
    )

    # 2b. Machined CNC Silver Projector Shroud Rings framing each Matrix LED Projector Cube
    bm_shroud = bmesh.new()
    for px, py, pz in [
        (0.555, -2.195, 0.296),
        (0.662, -2.132, 0.300),
        (0.768, -2.062, 0.302),
    ]:
        # Outer rectangular CNC housing frame around each projector lens
        for dz_s in (-0.015, 0.015):
            bmesh.ops.create_cube(bm_shroud, size=1.0)
            for v in bm_shroud.verts[-8:]:
                v.co = Vector((px + v.co.x * 0.068, py - 0.008 + v.co.y * 0.026, pz + dz_s + v.co.z * 0.005))
        for dx_s in (-0.032, 0.032):
            bmesh.ops.create_cube(bm_shroud, size=1.0)
            for v in bm_shroud.verts[-8:]:
                v.co = Vector((px + dx_s + v.co.x * 0.006, py - 0.008 + v.co.y * 0.026, pz + v.co.z * 0.032))
    create_bmesh_object(
        "Lights_Front_Projector_Shrouds",
        bm_shroud,
        col,
        material=mats["cnc_silver"],
        mirror_x=True,
        subsurf_levels=1,
        subsurf_render=2,
        crease_all_sharp_angle=45.0,
    )

    # Deep Sealed 3D Carbon Optical Headlight Bucket (top + back + floor wrap — ZERO see-through gap!)
    hz_grid = []
    for i in range(14):
        u = i / 13
        row = []
        for j in range(10):
            v = j / 9
            x = lerp(0.35, 0.918, u)
            y_base = lerp(-2.275, -1.945, u ** 1.32)
            # v in [0..0.2] = lower recessed floor; [0.2..0.8] = deep rear reflector wall; [0.8..1.0] = upper roof seal under brow!
            if v < 0.2:
                t = v / 0.2
                z = 0.236
                y = lerp(y_base - 0.045, y_base + 0.040, t)
            elif v <= 0.8:
                t = (v - 0.2) / 0.6
                z = lerp(0.236, 0.435 - 0.095 * (u ** 1.4), t)
                y = y_base + 0.040 + 0.022 * math.sin(math.pi * t)
            else:
                t = (v - 0.8) / 0.2
                z = lerp(0.435 - 0.095 * (u ** 1.4), 0.362 - 0.088 * (u ** 1.5), t)
                y = lerp(y_base + 0.040, y_base - 0.050, t)
            row.append(Vector((x, y, z)))
        hz_grid.append(row)
    create_quad_grid_object(
        "Lights_Front_Optical_Housing",
        hz_grid,
        col,
        material=mats["carbon"],
        outward_hint=Vector((0.2, -1.0, 0.0)),
        mirror_x=True,
        solidify_thickness=0.010,
    )

    # Flush Curved Clear Smoked Polycarbonate Outer Headlight Lens Cover (terminates flush at carbon intake divider X=0.468!)
    def _lens_pt(u_frac: float, v_frac: float) -> Vector:
        x = lerp(0.468, 0.902, u_frac)
        t_full = (x - 0.375) / (0.905 - 0.375)
        y_front = -2.352 + 0.312 * (t_full ** 1.45)
        z_bot = lerp(0.248, 0.246, t_full)
        z_top = lerp(0.336, 0.374, math.sin(math.pi * min(0.86, t_full))) - 0.072 * smooth_step((t_full - 0.74) / 0.26)
        z = lerp(z_bot, z_top, v_frac)
        y = y_front + 0.018 * (v_frac ** 1.3) - 0.010 * math.sin(math.pi * v_frac)
        return Vector((x, y, z))

    lens_grid = []
    for i in range(14):
        u = i / 13
        row = [_lens_pt(u, j / 7) for j in range(8)]
        lens_grid.append(row)
    create_quad_grid_object(
        "Lights_Front_Lens_Cover",
        lens_grid,
        col,
        material=mats["headlight_lens"],
        outward_hint=Vector((0.2, -1.0, 0.2)),
        mirror_x=True,
        solidify_thickness=0.004,
    )

    # Sealed Matte-Rubber Perimeter Headlight Gasket Bezel locking lens flush to brow, divider & lower cheek!
    perim_pts = []
    for k in range(12):
        perim_pts.append(_lens_pt(k / 11.0, 0.0))
    for k in range(1, 6):
        perim_pts.append(_lens_pt(1.0, k / 5.0))
    for k in range(1, 12):
        perim_pts.append(_lens_pt(1.0 - k / 11.0, 1.0))
    for k in range(1, 6):
        perim_pts.append(_lens_pt(0.0, 1.0 - k / 5.0))
    seal_grid = []
    n_sp = len(perim_pts)
    for i in range(n_sp):
        p_cur = perim_pts[i]
        p_prev = perim_pts[(i - 1) % n_sp]
        p_next = perim_pts[(i + 1) % n_sp]
        tang = (p_next - p_prev).normalized()
        ref = Vector((0.0, -1.0, 0.0)) if abs(tang.y) < 0.9 else Vector((0.0, 0.0, 1.0))
        u_ax = tang.cross(ref).normalized()
        v_ax = tang.cross(u_ax).normalized()
        row = []
        for j in range(8):
            ang = 2.0 * math.pi * j / 8
            row.append(p_cur + u_ax * (0.0095 * math.cos(ang)) + v_ax * (0.0095 * math.sin(ang)))
        seal_grid.append(row)
    create_quad_grid_object(
        "Lights_Front_Seal_Bezel",
        seal_grid,
        col,
        material=mats["satin_black"],
        outward_hint=Vector((0.2, -1.0, 0.2)),
        mirror_x=True,
        cyclic_u=True,
        cyclic_v=True,
        subsurf_levels=1,
        subsurf_render=2,
    )

    # 3. GT3 Endurance Amber Fog / Corner LED Blades
    bm_amb = bmesh.new()
    bmesh.ops.create_cube(bm_amb, size=1.0)
    for v in bm_amb.verts:
        tx = v.co.x + 0.5
        v.co.x = lerp(0.64, 0.83, tx)
        v.co.y = lerp(-2.14, -2.02, tx) + v.co.y * 0.015
        v.co.z = lerp(0.152, 0.172, tx) + v.co.z * 0.008
    create_bmesh_object(
        "Lights_Front_GT3_Amber_Accents",
        bm_amb,
        col,
        material=mats["led_amber"],
        mirror_x=True,
        subsurf_levels=1,
        subsurf_render=2,
    )

    # 4. Full-Width Rear Floating 3D Ruby-Crimson Horizon Light Bar (X = 0..0.942)
    bar_grid = []
    nb_u = 24
    nb_v = 8
    for i in range(nb_u):
        u = i / (nb_u - 1)
        u_pos = 0.35 * (u * u) + 0.65 * u if i == 1 else u
        x = 0.942 * u_pos
        cy = 2.268 - 0.048 * (u_pos ** 2)
        cz = 0.682 - 0.014 * math.exp(-((u_pos / 0.07) ** 2)) + 0.010 * (u_pos ** 2)
        row = []
        for j in range(nb_v):
            ang = 2.0 * math.pi * j / nb_v
            ly = 0.015 * math.cos(ang)
            lz = 0.006 * math.sin(ang)
            row.append(Vector((x, cy + ly, cz + lz)))
        bar_grid.append(row)

    create_quad_grid_object(
        "Lights_Rear_Horizon_Lightbar",
        bar_grid,
        col,
        material=mats["led_red"],
        outward_hint=Vector((0.0, 1.0, 0.0)),
        mirror_x=True,
        cyclic_v=True,
    )

    # 5. Outer Rear Widebody 3D Triple Aero-Claw LED Blades
    bm_claw = bmesh.new()
    for k, z_off in enumerate([0.642, 0.606, 0.570]):
        bmesh.ops.create_cube(bm_claw, size=1.0)
        x_in = 0.62 + 0.045 * k
        for v in bm_claw.verts[-8:]:
            tx = v.co.x + 0.5
            px = lerp(x_in, 0.938, tx)
            py = 2.265 - 0.048 * ((px / 0.942) ** 2) + v.co.y * 0.020
            pz = z_off + 0.015 * tx + v.co.z * 0.005
            v.co = Vector((px, py, pz))
    create_bmesh_object(
        "Lights_Rear_Aero_Claw_Blades",
        bm_claw,
        col,
        material=mats["led_red"],
        mirror_x=True,
        subsurf_levels=1,
        subsurf_render=2,
        crease_all_sharp_angle=45.0,
    )

    # 6. Central FIA GT3 Diffuser Rain / Strobe Matrix LED Cluster
    bm_rain = bmesh.new()
    for rz in [0.172, 0.200, 0.228, 0.256]:
        for rx in [-0.015, 0.015]:
            bmesh.ops.create_cube(bm_rain, size=1.0)
            for v in bm_rain.verts[-8:]:
                v.co.x = rx + v.co.x * 0.017
                v.co.y = 2.332 + v.co.y * 0.012
                v.co.z = rz + v.co.z * 0.015
    create_bmesh_object(
        "Lights_Rear_FIA_RainLight",
        bm_rain,
        col,
        material=mats["led_red"],
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=2,
    )

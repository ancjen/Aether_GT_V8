"""
Refined Subdivision Surface Aerodynamic Bodywork ('01_Bodywork') for the
Original Front-Mid V8 Futuristic GT3 Supercar ('Aether GT-V8').

Features:
- Continuous 76x20 radial-fanning pure-quad Aero Body Flank ('Body_Aero_Side_Flank')
  delivering unbroken liquid reflection lines across front widebody wheel arches,
  deep GT3 Venturi door coves, and 2.09m widebody rear haunches.
- Wrap-around cowl-matched Front-Mid V8 Hood with twin recessed hot-V extractor ducts.
- Taut Shark-Nose Front Brow & Lower GT3 Aero Splitter Fascia.
- Organically integrated, closed-tip Sculpted Flying-Buttress C-Pillars.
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
    lerp_vec,
    smooth_step,
    smoother_step,
)

Y_FRONT_AXLE = -1.440
Z_FRONT_AXLE = 0.340
R_FRONT_ARCH = 0.380

Y_REAR_AXLE = 1.300
Z_REAR_AXLE = 0.358
R_REAR_ARCH = 0.398


def upper_seam_x(y: float) -> float:
    """Continuous upper inner shutline X(y) from nose (-2.24) -> cabin sill -> rear deck (+2.31)."""
    pts = [
        (-2.24, 0.375),
        (-1.92, 0.515),
        (-1.44, 0.615),
        (-0.85, 0.630),
        (-0.34, 0.626),
        (0.45, 0.624),
        (0.95, 0.610),
        (1.40, 0.586),
        (1.90, 0.564),
        (2.31, 0.542),
    ]
    return catmull_rom_1d(pts, y)


def upper_seam_z(y: float) -> float:
    """Continuous upper inner shutline Z(y) from nose (-2.24) -> cabin sill -> rear deck (+2.31)."""
    pts = [
        (-2.24, 0.428),
        (-1.88, 0.558),
        (-1.44, 0.670),
        (-0.90, 0.728),
        (-0.34, 0.756),
        (0.25, 0.775),
        (0.75, 0.806),
        (1.30, 0.836),
        (1.85, 0.796),
        (2.31, 0.772),
    ]
    return catmull_rom_1d(pts, y)


def hood_center_z(y: float) -> float:
    pts = [
        (-2.24, 0.402),
        (-1.88, 0.520),
        (-1.44, 0.625),
        (-0.95, 0.695),
        (-0.56, 0.738),
    ]
    return catmull_rom_1d(pts, y)


def _build_hood(col, mats):
    """
    Long front-mid V8 hood matching the wraparound windshield cowl at its rear edge,
    with twin recessed hot-V heat-extractor channels.
    """
    nu = 20
    nv = 26
    grid = []
    for i in range(nu):
        u = i / (nu - 1)
        u_pos = 0.35 * (u * u) + 0.65 * u if i == 1 else u
        row = []
        for j in range(nv):
            v = j / (nv - 1)
            # Rear edge wraps smoothly backward from y=-0.562 at center to y=-0.348 at outer A-pillar!
            y_end = -0.562 + 0.214 * (u_pos ** 1.75)
            y = lerp(-2.240, y_end, v)

            xs = upper_seam_x(y) - 0.0018
            zs = upper_seam_z(y)
            zc = hood_center_z(min(-0.560, y))

            x = xs * u_pos
            dome = smooth_step(u_pos)
            spine = 0.011 * math.exp(-((u_pos / 0.10) ** 2)) * smooth_step((v - 0.08) / 0.25)
            z = lerp(zc, zs, dome) + spine

            # Twin V8 Hot-V Aero Extractor Vent Recess
            vent_u = math.exp(-(((u_pos - 0.42) / 0.18) ** 4))
            if -1.92 < y < -0.82:
                vy_norm = (y - (-1.37)) / 0.44
                vent_v = math.exp(-(vy_norm ** 4))
                ramp_profile = 1.0 - 0.45 * smooth_step((y - (-1.66)) / 0.78)
                z -= 0.062 * vent_u * vent_v * ramp_profile

            row.append(Vector((x, y, z)))
        grid.append(row)

    grid = add_grid_flanges(
        grid,
        outward_hint=Vector((0.0, -0.15, 1.0)),
        u_start_depth=0.0,
        u_end_depth=0.012,
        v_start_depth=0.012,
        v_end_depth=0.014,
    )
    return create_quad_grid_object(
        "Body_Hood_V8",
        grid,
        col,
        material=mats["paint"],
        outward_hint=Vector((0.0, 0.0, 1.0)),
        mirror_x=True,
    )


def _build_continuous_side_flank(col, mats):
    """
    Unified 76x20 pure-quad radial-fanning Side Body Flank ('Body_Aero_Side_Flank').
    Flows unbroken from front headlight corner over the radial front wheel arch,
    sculpted GT3 front-fender exit channel, deep Venturi door undercut, radial
    widebody rear haunch, to the integrated ducktail Kamm-tail rear fascia!
    """
    bot_pts = []
    top_y_list = []

    # Segment A (8 pts): Front bumper cheek ahead of front wheel arch
    for k in range(8):
        t = k / 8.0
        y_b = lerp(-2.120, -1.805, smooth_step(t))
        z_b = lerp(0.245, 0.096, smooth_step(t))
        x_b = lerp(0.905, 0.976, smooth_step(t))
        bot_pts.append(Vector((x_b, y_b, z_b)))
        top_y_list.append(lerp(-2.240, -1.930, smooth_step(t)))

    # Segment B (22 pts): Radial Front Wheel Arch Semicircle
    n_fa = 22
    for k in range(n_fa):
        t = k / (n_fa - 1)
        ang = lerp(-0.69, math.pi + 0.69, t)
        y_b = Y_FRONT_AXLE - R_FRONT_ARCH * math.cos(ang)
        z_b = max(0.095, (Z_FRONT_AXLE + 0.004) + R_FRONT_ARCH * math.sin(ang))
        arch_crown = math.sin(math.pi * t) ** 0.75
        x_b = 0.976 + 0.042 * arch_crown
        bot_pts.append(Vector((x_b, y_b, z_b)))
        top_y_list.append(lerp(-1.895, -0.855, t))

    # Segment C (16 pts): Lower Door Rocker Sill between front and rear wheel arches
    n_door = 16
    for k in range(1, n_door + 1):
        t = k / (n_door + 1)
        y_b = lerp(-1.050, 0.905, t)
        z_b = 0.095
        x_b = lerp(0.935, 0.998, smooth_step(t))
        bot_pts.append(Vector((x_b, y_b, z_b)))
        top_y_list.append(lerp(-0.805, 0.700, t))

    # Segment D (22 pts): Radial Rear Widebody Wheel Arch Semicircle
    n_ra = 22
    for k in range(n_ra):
        t = k / (n_ra - 1)
        ang = lerp(-0.70, math.pi + 0.64, t)
        y_b = Y_REAR_AXLE - R_REAR_ARCH * math.cos(ang)
        z_b = max(0.095 if t < 0.5 else 0.132, (Z_REAR_AXLE + 0.005) + R_REAR_ARCH * math.sin(ang))
        arch_crown = math.sin(math.pi * t) ** 0.72
        x_b = 1.004 + 0.043 * arch_crown
        bot_pts.append(Vector((x_b, y_b, z_b)))
        top_y_list.append(lerp(0.745, 2.000, t))

    # Segment E (8 pts): Rear Bumper & Recessed Tail Channel Outer Frame
    for k in range(1, 9):
        t = k / 8.0
        y_b = lerp(1.690, 2.255, smooth_step(t))
        z_b = lerp(0.145, 0.595, t ** 0.92)
        x_b = lerp(1.004, 0.955, smooth_step(t))
        bot_pts.append(Vector((x_b, y_b, z_b)))
        top_y_list.append(lerp(2.040, 2.310, t))

    nu = len(bot_pts)  # 76 columns
    nv = 20            # 20 transverse rows (plus smooth inward lower return flange)

    raw_grid = []
    for i in range(nu):
        pb = bot_pts[i]
        yt = top_y_list[i]
        pt = Vector((upper_seam_x(yt) + 0.0018, yt, upper_seam_z(yt)))

        col_pts = []
        for j in range(nv):
            v = j / (nv - 1)  # 0 = lower arch/rocker edge, 1 = upper hood/cabin/deck shutline
            y = lerp(pb.y, pt.y, smoother_step(v))

            # Longitudinal zone masks (wide C2 smooth envelopes for Class-A reflection flow)
            front_arch_w = math.exp(-(((y - Y_FRONT_AXLE) / 0.46) ** 2))
            rear_arch_w = math.exp(-(((y - Y_REAR_AXLE) / 0.52) ** 2))
            door_zone_w = smooth_step((y - (-1.12)) / 0.44) * (1.0 - smooth_step((y - 0.52) / 0.44))

            z_sh_pts = [
                (-2.24, 0.432),
                (-1.95, 0.605),
                (-1.44, 0.736),
                (-0.85, 0.742),
                (-0.15, 0.754),
                (0.65, 0.806),
                (1.30, 0.864),
                (1.90, 0.818),
                (2.31, 0.770),
            ]
            x_sh_pts = [
                (-2.24, 0.620),
                (-1.95, 0.825),
                (-1.44, 0.880),
                (-0.85, 0.885),
                (-0.10, 0.892),
                (0.65, 0.932),
                (1.30, 0.935),
                (1.90, 0.912),
                (2.31, 0.885),
            ]

            if v <= 0.78:
                tv = v / 0.78
                z_shoulder = catmull_rom_1d(z_sh_pts, y)
                x_shoulder = catmull_rom_1d(x_sh_pts, y)

                z = lerp(pb.z, z_shoulder, tv ** 0.88)

                x_base = lerp(pb.x, x_shoulder, smoother_step(max(0.0, (tv - 0.08) / 0.92)))
                arch_blister = (0.024 * front_arch_w + 0.030 * rear_arch_w) * math.sin(math.pi * min(1.0, tv * 1.25))

                # Smooth Class-A GT3 Venturi Aero Door Cove
                cove_z_center = lerp(0.33, 0.50, max(0.0, min(1.0, (y - (-0.95)) / 1.65)))
                cove_vert = math.exp(-(((z - cove_z_center) / 0.22) ** 2))
                cove_inward = 0.095 * door_zone_w * cove_vert

                ridge_z = lerp(0.48, 0.65, max(0.0, min(1.0, (y - (-0.90)) / 1.60)))
                ridge_out = 0.014 * door_zone_w * math.exp(-(((z - ridge_z) / 0.058) ** 2))

                x = x_base + arch_blister - cove_inward + ridge_out
            else:
                tv = (v - 0.78) / 0.22
                y_sh = lerp(pb.y, pt.y, smoother_step(0.78))
                z_sh = catmull_rom_1d(z_sh_pts, y_sh)
                x_sh = catmull_rom_1d(x_sh_pts, y_sh)
                x = lerp(x_sh, pt.x, smooth_step(tv))
                crown = (0.013 + 0.014 * front_arch_w + 0.015 * rear_arch_w) * math.sin(math.pi * tv)
                z = lerp(z_sh, pt.z, smooth_step(tv)) + crown

                louver_y = math.exp(-(((y - (-1.42)) / 0.19) ** 4))
                louver_t = math.exp(-(((tv - 0.32) / 0.24) ** 4))
                z -= 0.018 * louver_y * louver_t

            col_pts.append(Vector((x, y, z)))

        # Prepend smooth inward wheel-arch / rocker lip return (along -X) WITHOUT orthogonal flange collisions!
        p0 = col_pts[0]
        p1 = col_pts[1]
        bevel_0 = lerp_vec(p0, p1, 0.18)
        flange_in = Vector((p0.x - 0.024, p0.y, p0.z + 0.003))
        # Append downward shutline flange at upper seam (v=1)
        pn = col_pts[-1]
        pn_prev = col_pts[-2]
        bevel_n = lerp_vec(pn, pn_prev, 0.18)
        flange_top = Vector((pn.x - 0.002, pn.y, pn.z - 0.012))

        full_col = [flange_in, p0, bevel_0] + col_pts[1:-1] + [bevel_n, pn, flange_top]
        raw_grid.append(full_col)

    # Extract exact leading edge of front fender (ordered from top hood seam -> bottom bumper cheek)
    # so Body_Front_Nose_Brow stitches onto it with a tight 2mm automotive shutline (ZERO headlight cutout gap!)
    front_edge_top_to_bot = list(reversed(raw_grid[0][1:-1]))
    # Remove the extra bevel helper points at indices 1 and -2 so parameter spacing is smooth
    clean_front_edge = [raw_grid[0][1]] + raw_grid[0][3:-3] + [raw_grid[0][-2]]
    clean_front_edge = list(reversed(clean_front_edge))

    obj = create_quad_grid_object(
        "Body_Aero_Side_Flank",
        raw_grid,
        col,
        material=mats["paint"],
        outward_hint=Vector((1.0, 0.0, 0.35)),
        mirror_x=True,
    )
    return obj, clean_front_edge


def _sample_polyline(pts: list, t: float) -> Vector:
    tc = max(0.0, min(1.0, t)) * (len(pts) - 1)
    idx = min(len(pts) - 2, int(tc))
    frac = tc - idx
    return lerp_vec(pts[idx], pts[idx + 1], frac)


def _build_front_fascia(col, mats, flank_front_edge):
    """
    Taut Shark-Nose Upper Brow (100% flush-stitched to front fender leading edge — ZERO headlight cutout!)
    + Angular GT3 Lower Intake Bumper Fascia + Carbon Intake Dividers.
    """
    # 1. Shark-Nose Upper Brow (seamlessly sealed onto front fender leading edge!)
    nu = 24
    nv = 14
    brow_grid = []
    for i in range(nu):
        u = i / (nu - 1)
        u_pos = 0.35 * (u * u) + 0.65 * u if i == 1 else u
        row = []
        for j in range(nv):
            v = j / (nv - 1)
            if u_pos <= 0.44:
                th = u_pos / 0.44
                x_rear = lerp(0.0, upper_seam_x(-2.240), th)
                y_rear = -2.240
                z_rear = lerp(hood_center_z(-2.240), upper_seam_z(-2.240), smooth_step(th)) - 0.001
            else:
                tf = (u_pos - 0.44) / 0.56
                pf = _sample_polyline(flank_front_edge, tf)
                x_rear = pf.x
                y_rear = pf.y - 0.0025  # Tight 2.5mm factory panel shutline — zero hollow gap!
                z_rear = pf.z

            x_front = x_rear * (0.955 + 0.045 * u_pos)
            y_front = -2.412 + 0.340 * (u_pos ** 1.55)
            # Sculpted aerodynamic headlight hood arch sitting cleanly over Cyber-Hook DRL
            led_brow = 0.048 * math.exp(-(((u_pos - 0.66) / 0.21) ** 2))
            cheek_drop = smooth_step((u_pos - 0.80) / 0.20)
            z_front = lerp(0.312 + 0.018 * u_pos + led_brow, 0.246, cheek_drop)

            x = lerp(x_front, x_rear, v)
            y = lerp(y_front, y_rear, v ** 0.86) - 0.015 * math.sin(math.pi * v) * (1.0 - 0.45 * u_pos)
            z = lerp(z_front, z_rear, smooth_step(v)) + 0.014 * math.sin(math.pi * v)
            row.append(Vector((x, y, z)))
        brow_grid.append(row)

    brow_grid = add_grid_flanges(
        brow_grid,
        outward_hint=Vector((0.2, -1.0, 0.6)),
        u_start_depth=0.0,
        u_end_depth=0.010,
        v_start_depth=0.020,
        v_end_depth=0.011,
    )
    create_quad_grid_object(
        "Body_Front_Nose_Brow",
        brow_grid,
        col,
        material=mats["paint"],
        outward_hint=Vector((0.2, -1.0, 0.6)),
        mirror_x=True,
    )

    # 2. Clean Lower Bumper Chin & Outer Intake Frame (no lumpy middle wave; separate sharp carbon intake struts!)
    nu_c = 20
    nv_c = 8
    chin_grid = []
    for i in range(nu_c):
        u = i / (nu_c - 1)
        u_pos = 0.35 * (u * u) + 0.65 * u if i == 1 else u
        row = []
        for j in range(nv_c):
            v = j / (nv_c - 1)
            x = lerp(0.0, 0.978, u_pos)
            y_base = -2.385 + 0.582 * (u_pos ** 1.72)
            cheek_rise = smooth_step((u_pos - 0.82) / 0.18)
            z_top = 0.122 + 0.165 * cheek_rise
            z_bot = 0.088
            z = lerp(z_bot, z_top, v)
            y = y_base - 0.015 * math.sin(math.pi * v) + 0.025 * v * (1.0 - cheek_rise)
            row.append(Vector((x, y, z)))
        chin_grid.append(row)

    chin_grid = add_grid_flanges(
        chin_grid,
        outward_hint=Vector((0.3, -1.0, 0.2)),
        u_start_depth=0.0,
        u_end_depth=0.014,
        v_start_depth=0.012,
        v_end_depth=0.022,
    )
    create_quad_grid_object(
        "Body_Front_Lower_Fascia",
        chin_grid,
        col,
        material=mats["paint"],
        outward_hint=Vector((0.3, -1.0, 0.2)),
        mirror_x=True,
    )

    # Angular Carbon Intake Divider Struts separating central radiator mouth from outer brake ducts
    strut_grid = []
    for i in range(8):
        u = i / 7  # vertical from z=0.115 to z=0.325
        row = []
        for j in range(6):
            v = j / 5  # depth from front edge to grille bulkhead
            x = lerp(0.505, 0.445, u)
            y_front = -2.285 + 0.035 * u
            y = lerp(y_front, y_front + 0.11, v)
            z = lerp(0.115, 0.328, u)
            row.append(Vector((x, y, z)))
        strut_grid.append(row)
    create_quad_grid_object(
        "Body_Front_Intake_Dividers",
        strut_grid,
        col,
        material=mats["carbon"],
        outward_hint=Vector((1.0, -0.3, 0.0)),
        mirror_x=True,
        solidify_thickness=0.016,
    )


def _build_rear_deck_and_buttress(col, mats):
    """
    Fastback Rear Aero Deck ('Body_Rear_Deck_Spine') + Organically Integrated
    Closed-Tip Sculpted Flying-Buttress C-Pillars.
    """
    nu = 16
    nv = 22
    deck_grid = []
    for i in range(nu):
        u = i / (nu - 1)
        u_pos = 0.35 * (u * u) + 0.65 * u if i == 1 else u
        row = []
        for j in range(nv):
            v = j / (nv - 1)
            y = lerp(0.540, 2.312, v)
            xs = upper_seam_x(y) - 0.0018
            zs = upper_seam_z(y)

            zc = catmull_rom_1d(
                [
                    (0.54, 0.832),
                    (1.05, 0.826),
                    (1.55, 0.782),
                    (2.05, 0.748),
                    (2.312, 0.768),
                ],
                y,
            )
            x = xs * u_pos
            z = lerp(zc, zs, smooth_step(u_pos))

            if 1.02 < y < 2.02:
                lu = math.exp(-(((u_pos - 0.40) / 0.18) ** 4))
                lv = math.exp(-(((y - 1.52) / 0.38) ** 4))
                z -= 0.030 * lu * lv

            row.append(Vector((x, y, z)))
        deck_grid.append(row)

    deck_grid = add_grid_flanges(
        deck_grid,
        outward_hint=Vector((0.0, 0.2, 1.0)),
        u_start_depth=0.0,
        u_end_depth=0.011,
        v_start_depth=0.010,
        v_end_depth=0.020,
    )
    create_quad_grid_object(
        "Body_Rear_Deck_Spine",
        deck_grid,
        col,
        material=mats["paint"],
        outward_hint=Vector((0.0, 0.2, 1.0)),
        mirror_x=True,
    )

    # Sculpted Wide Airfoil Flying-Buttress C-Pillar:
    # Root (u=0) tapers closed & embeds cleanly INSIDE roof crown at (X=0.31, Y=0.25, Z=1.025 < canopy 1.045!)
    # Rear tip (u=1) tapers closed & embeds cleanly INSIDE rear haunch at (X=0.58, Y=1.82, Z=0.788 < haunch 0.80!)
    nb_u = 20
    nb_v = 12
    butt_grid = []
    for i in range(nb_u):
        u = i / (nb_u - 1)
        cy = lerp(0.25, 1.82, u)
        cx = lerp(0.315, 0.585, smooth_step(u))
        # Smooth arch bridging cleanly from roof crown down into rear haunch
        cz = catmull_rom_1d(
            [
                (0.00, 1.022),
                (0.18, 1.048),
                (0.50, 0.985),
                (0.82, 0.875),
                (1.00, 0.786),
            ],
            u,
        )

        # Taper closed to near-zero radius at u=0 and u=1 so zero open pipe ends exist!
        end_cap_taper = math.sin(math.pi * u) ** 0.32
        half_w = lerp(0.048, 0.064, u) * end_cap_taper + 0.001
        half_h = lerp(0.015, 0.013, u) * end_cap_taper + 0.001
        tilt = lerp(-0.48, -0.16, u)

        row = []
        for j in range(nb_v):
            ang = 2.0 * math.pi * j / nb_v
            lx = half_w * math.cos(ang)
            lz = half_h * math.sin(ang)
            rx = lx * math.cos(tilt) - lz * math.sin(tilt)
            rz = lx * math.sin(tilt) + lz * math.cos(tilt)
            row.append(Vector((cx + rx, cy, cz + rz)))
        butt_grid.append(row)

    create_quad_grid_object(
        "Body_Flying_Buttress",
        butt_grid,
        col,
        material=mats["paint"],
        outward_hint=Vector((0.5, 0.0, 1.0)),
        mirror_x=True,
        cyclic_v=True,
    )


def _build_underfloor_liners_and_grilles(col, mats):
    # 1. Flat Ground-Effect Underfloor Chassis Tub + Windshield Cowl Seal
    nu = 12
    nv = 24
    floor_grid = []
    for i in range(nu):
        u = i / (nu - 1)
        row = []
        for j in range(nv):
            v = j / (nv - 1)
            y = lerp(-2.36, 2.22, v)
            fw_dip = 0.34 * math.exp(-(((y - Y_FRONT_AXLE) / 0.44) ** 4))
            rw_dip = 0.36 * math.exp(-(((y - Y_REAR_AXLE) / 0.46) ** 4))
            # Tuck cleanly 6cm inboard of curved door rocker so underfloor never pokes through lower door!
            max_x = 0.845 - fw_dip - rw_dip
            x = max_x * u

            diff_rise = 0.250 * smooth_step((y - 1.52) / 0.70)
            side_lip = 0.020 * (u ** 4)
            z = 0.086 + diff_rise + side_lip
            row.append(Vector((x, y, z)))
        floor_grid.append(row)

    create_quad_grid_object(
        "Body_Underfloor_Chassis",
        floor_grid,
        col,
        material=mats["satin_black"],
        outward_hint=Vector((0.0, 0.0, -1.0)),
        mirror_x=True,
        solidify_thickness=0.012,
    )

    # Satin-Black Windshield Cowl Trim Deck beneath hood-to-glass seam
    cowl_grid = []
    for i in range(10):
        u = i / 9
        row = []
        for j in range(6):
            v = j / 5
            x = 0.625 * u
            yc = -0.562 + 0.214 * (u ** 1.75)
            y = lerp(yc - 0.06, yc + 0.06, v)
            z = lerp(0.722, 0.742, u) - 0.006
            row.append(Vector((x, y, z)))
        cowl_grid.append(row)
    create_quad_grid_object(
        "Body_Windshield_Cowl_Trim",
        cowl_grid,
        col,
        material=mats["satin_black"],
        outward_hint=Vector((0.0, 0.0, 1.0)),
        mirror_x=True,
    )

    # 2. Front & Rear Inner Wheelhouse Tubs
    for label, cy, cz, rad, x_in, x_out in [
        ("Body_Wheelhouse_Front", Y_FRONT_AXLE, Z_FRONT_AXLE, R_FRONT_ARCH - 0.007, 0.50, 0.990),
        ("Body_Wheelhouse_Rear", Y_REAR_AXLE, Z_REAR_AXLE, R_REAR_ARCH - 0.007, 0.48, 1.015),
    ]:
        wh_grid = []
        na = 22
        nx = 8
        for i in range(nx):
            tx = i / (nx - 1)
            row = []
            for j in range(na):
                ta = j / (na - 1)
                ang = lerp(-0.62, math.pi + 0.52, ta)
                r_local = rad * (1.0 - 0.14 * (1.0 - smooth_step(tx)))
                y = cy - r_local * math.cos(ang)
                z = max(0.088, cz + r_local * math.sin(ang))
                x = lerp(x_in, x_out, tx)
                if i == 0:
                    r_local *= 0.25
                    y = cy - r_local * math.cos(ang)
                    z = max(0.090, cz + 0.35 * r_local * math.sin(ang))
                row.append(Vector((x, y, z)))
            wh_grid.append(row)

        create_quad_grid_object(
            label,
            wh_grid,
            col,
            material=mats["satin_black"],
            outward_hint=Vector((1.0, 0.0, -0.5)),
            mirror_x=True,
        )

    # 3. Full-Height Sealed Front Intake Backing Bulkhead + Aluminum Intercooler Core + Carbon Grille Slats
    fg_grid = []
    for i in range(14):
        u = i / 13
        row = []
        for j in range(10):
            v = j / 9
            x = 0.945 * u
            z = lerp(0.092, 0.468, v)
            y = -2.205 + 0.325 * (u ** 1.65) + 0.055 * v
            row.append(Vector((x, y, z)))
        fg_grid.append(row)
    create_quad_grid_object(
        "Body_Front_Grille_Cavity",
        fg_grid,
        col,
        material=mats["satin_black"],
        outward_hint=Vector((0.0, -1.0, 0.0)),
        mirror_x=True,
    )

    # Brushed Aluminum Intercooler / Radiator Cooling Fin Core tucked right behind horizontal grille slats!
    bm_rad = bmesh.new()
    for rz in [0.125, 0.155, 0.185, 0.215, 0.245, 0.275]:
        bmesh.ops.create_cube(bm_rad, size=1.0)
        for v in bm_rad.verts[-8:]:
            v.co.x = (v.co.x + 0.5) * 0.42
            v.co.y = -2.235 + v.co.y * 0.014 + 0.04 * ((v.co.x / 0.42) ** 2)
            v.co.z = rz + v.co.z * 0.009
    for rx in [0.06, 0.14, 0.22, 0.30, 0.38]:
        bmesh.ops.create_cube(bm_rad, size=1.0)
        for v in bm_rad.verts[-8:]:
            v.co.x = rx + v.co.x * 0.008
            v.co.y = -2.230 + v.co.y * 0.012 + 0.04 * ((rx / 0.42) ** 2)
            v.co.z = 0.200 + v.co.z * 0.175
    create_bmesh_object(
        "Body_Front_Radiator_Core",
        bm_rad,
        col,
        material=mats["radiator_alu"],
        mirror_x=True,
        subsurf_levels=1,
        subsurf_render=1,
        crease_all_sharp_angle=45.0,
    )

    bm = bmesh.new()
    for sz in [0.145, 0.185, 0.225, 0.265]:
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts[-8:]:
            v.co.x = (v.co.x + 0.5) * 0.45
            v.co.y = -2.31 + v.co.y * 0.040 + 0.05 * ((v.co.x / 0.45) ** 2)
            v.co.z = sz + v.co.z * 0.006
    create_bmesh_object(
        "Body_Front_Grille_Slats",
        bm,
        col,
        material=mats["carbon"],
        mirror_x=True,
        subsurf_levels=1,
        subsurf_render=2,
        crease_all_sharp_angle=45.0,
    )

    # Rear Recessed Tail Fascia Panel + Horizontal Carbon Rear Grille Slats
    rf_grid = []
    for i in range(16):
        u = i / 15
        row = []
        for j in range(10):
            v = j / 9
            x = 0.945 * u
            z = lerp(0.245, 0.758, v)
            cove_recess = -0.095 * math.sin(math.pi * v)
            y = 2.255 - 0.048 * (u ** 2) + cove_recess
            row.append(Vector((x, y, z)))
        rf_grid.append(row)
    create_quad_grid_object(
        "Body_Rear_Tail_Cavity",
        rf_grid,
        col,
        material=mats["obsidian"],
        outward_hint=Vector((0.0, 1.0, 0.0)),
        mirror_x=True,
    )

    bm_rg = bmesh.new()
    for r_z in [0.39, 0.435, 0.48, 0.525]:
        bmesh.ops.create_cube(bm_rg, size=1.0)
        for v in bm_rg.verts[-8:]:
            tx = v.co.x + 0.5
            px = lerp(0.36, 0.88, tx)
            py = 2.215 - 0.045 * ((px / 0.94) ** 2) + v.co.y * 0.025
            pz = r_z + v.co.z * 0.006
            v.co = Vector((px, py, pz))
    create_bmesh_object(
        "Body_Rear_Vent_Louvers",
        bm_rg,
        col,
        material=mats["carbon"],
        mirror_x=True,
        subsurf_levels=1,
        subsurf_render=2,
        crease_all_sharp_angle=45.0,
    )

    # 4. GT3 Side-Exit Twin Titanium Exhausts + Dark Carbon Surround Bezels
    for idx, y_pipe in enumerate([-0.940, -0.850]):
        pipe_grid = []
        for i in range(8):
            tu = i / 7
            row = []
            for j in range(16):
                ang = 2.0 * math.pi * j / 16
                rad = lerp(0.027, 0.031, smooth_step(tu))
                px = lerp(0.84, 0.972, tu) + 0.010 * math.cos(ang) * tu
                py = y_pipe + rad * math.cos(ang) + 0.022 * tu
                pz = 0.142 + rad * math.sin(ang)
                row.append(Vector((px, py, pz)))
            pipe_grid.append(row)
        create_quad_grid_object(
            f"Body_Side_Exhaust_Pipe_{idx + 1}",
            pipe_grid,
            col,
            material=mats["titanium"],
            outward_hint=Vector((1.0, 0.3, 0.0)),
            mirror_x=True,
            cyclic_v=True,
            solidify_thickness=0.003,
        )

    # Clean sculpted carbon side-exhaust surround bezel (tucked cleanly into lower rocker, zero overlapping plate!)
    bm_eb = bmesh.new()
    bmesh.ops.create_cube(bm_eb, size=1.0)
    for v in bm_eb.verts:
        tx = v.co.x + 0.5  # 0=inboard (0.880), 1=outboard (0.946)
        # Taper outer surround smoothly around pipes so outer edge never pokes awkwardly past rocker curve
        taper = lerp(1.04, 0.94, tx)
        v.co.x = lerp(0.880, 0.946, tx)
        v.co.y = -0.892 + v.co.y * 0.205 * taper
        v.co.z = 0.142 + v.co.z * 0.080 * taper
    create_bmesh_object(
        "Body_Side_Exhaust_Bezel",
        bm_eb,
        col,
        material=mats["carbon"],
        mirror_x=True,
        subsurf_levels=2,
        subsurf_render=2,
        crease_all_sharp_angle=48.0,
    )


def build_bodywork(col: bpy.types.Collection, mats: dict):
    _build_hood(col, mats)
    _, flank_front_edge = _build_continuous_side_flank(col, mats)
    _build_front_fascia(col, mats, flank_front_edge)
    _build_rear_deck_and_buttress(col, mats)
    _build_underfloor_liners_and_grilles(col, mats)

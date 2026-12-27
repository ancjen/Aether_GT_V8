"""
High-Precision Motorsport & Supercar Geometric Details ('details.py') for Aether GT-V8:
Adds 100% pure-quad SubD engineering assemblies cleanly into existing collections:
- 01_Bodywork: Hot-V 4.0L Twin-Turbo V8 Engine Bay (crimson cam covers, carbon plenums,
  titanium hot-V turbo crossover, carbon X-brace strut bar), CNC front & rear emblems,
  flush aero door handles, right-side FIA endurance fuel filler cap, front & rear red tow hooks,
  and brushed titanium side-exhaust heat shields.
- 02_Cabin: Full FIA GT3 tubular roll-cage, glowing cyan motorsport telemetry dash screen,
  and roof-mounted carbon telemetry shark-fin + CNC pitot sensor probe.
- 03_Aero_Kit: CNC billet front splitter tie-rods, anodized racing-red aero pinstripes along
  front splitter / side skirts / rear diffuser, swan-neck CNC mounting clamps + central DRS
  actuator pod + rear wing Gurney flap, and front-fender rear exit aero guide vanes.
"""

import math
import bmesh
import bpy
from mathutils import Vector

from mesh_utils import (
    create_bmesh_object,
    create_quad_grid_object,
    lerp,
    smooth_step,
)


def _tube_along_points(pts: list, radius: float, n_ring: int = 10) -> list:
    """Sweeps a clean pure-quad cyclic circular tube along a 3D polyline."""
    grid = []
    n_pts = len(pts)
    for i, p in enumerate(pts):
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == n_pts - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()
        up_ref = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        u_axis = tang.cross(up_ref).normalized()
        v_axis = tang.cross(u_axis).normalized()
        row = []
        for j in range(n_ring):
            ang = 2.0 * math.pi * j / n_ring
            offset = u_axis * (radius * math.cos(ang)) + v_axis * (radius * math.sin(ang))
            row.append(p + offset)
        grid.append(row)
    return grid


# ==============================================================================
# 1. BODYWORK DETAILS (V8 Engine Bay, Emblems, Fuel Cap, Handles, Tow Hooks)
# ==============================================================================
def _build_bodywork_details(col: bpy.types.Collection, mats: dict):
    # 1a. Front-Mid 4.0L Hot-V Twin-Turbo V8 Engine Assembly (strictly below hood Z < 0.56!)
    # Twin 45-degree Crimson Anodized V8 Valve / Cam Covers (Y = -1.38 .. -0.74, X = +-0.16..0.33)
    bm_cam = bmesh.new()
    bmesh.ops.create_cube(bm_cam, size=1.0)
    for v in bm_cam.verts:
        lx = v.co.x * 0.145
        ly = v.co.y * 0.620
        lz = v.co.z * 0.068
        # Tilt cylinder bank outward by 36 degrees (classic 90-deg V8 cylinder bank angle!)
        ang = math.radians(-36.0)
        rx = lx * math.cos(ang) - lz * math.sin(ang)
        rz = lx * math.sin(ang) + lz * math.cos(ang)
        v.co = Vector((0.225 + rx, -1.06 + ly, 0.435 + rz))
    # Add 4 raised fin ribs along top of each cam cover
    for ky in [-1.26, -1.13, -0.99, -0.86]:
        bmesh.ops.create_cube(bm_cam, size=1.0)
        for v in bm_cam.verts[-8:]:
            lx = v.co.x * 0.11
            ly = v.co.y * 0.022
            lz = v.co.z * 0.014
            ang = math.radians(-36.0)
            rx = lx * math.cos(ang) - lz * math.sin(ang)
            rz = lx * math.sin(ang) + lz * math.cos(ang)
            v.co = Vector((0.242 + rx, ky + ly, 0.468 + rz))
    create_bmesh_object(
        "Body_Engine_V8_CamCovers",
        bm_cam,
        col,
        material=mats["caliper_red"],
        mirror_x=True,
        subsurf_levels=1,
        subsurf_render=2,
        crease_all_sharp_angle=48.0,
    )

    # Twin Sculpted Carbon-Fiber V8 Airbox Intake Plenums
    bm_plenum = bmesh.new()
    bmesh.ops.create_cube(bm_plenum, size=1.0)
    for v in bm_plenum.verts:
        ty = v.co.y + 0.5
        taper = lerp(0.75, 1.05, ty)
        v.co = Vector((
            0.165 + v.co.x * 0.115 * taper,
            -1.10 + v.co.y * 0.56,
            0.500 + v.co.z * 0.052 + 0.022 * ty,
        ))
    create_bmesh_object(
        "Body_Engine_V8_CarbonPlenums",
        bm_plenum,
        col,
        material=mats["carbon"],
        mirror_x=True,
        subsurf_levels=2,
        subsurf_render=2,
        crease_all_sharp_angle=55.0,
    )

    # Central Hot-V Twin Titanium Turbochargers + Crossover Charge Pipes + Engine Block Core
    bm_hotv = bmesh.new()
    # Central dark engine valley block core
    bmesh.ops.create_cube(bm_hotv, size=1.0)
    for v in bm_hotv.verts[-8:]:
        v.co = Vector((v.co.x * 0.36, -1.06 + v.co.y * 0.66, 0.32 + v.co.z * 0.22))
    # Twin Hot-V Turbo Snails nestled in the central V-valley (Y = -1.20 & -0.94)
    for ty_c in (-1.21, -0.92):
        bmesh.ops.create_cube(bm_hotv, size=1.0)
        for v in bm_hotv.verts[-8:]:
            v.co = Vector((0.052 + v.co.x * 0.088, ty_c + v.co.y * 0.125, 0.478 + v.co.z * 0.095))
    create_bmesh_object(
        "Body_Engine_V8_HotV_Turbos",
        bm_hotv,
        col,
        material=mats["titanium"],
        mirror_x=True,
        subsurf_levels=2,
        subsurf_render=2,
    )

    # Carbon-Fiber Front-Mid Engine Bay X-Brace Strut Bar
    brace_pts = [
        Vector((0.46, -1.42, 0.535)),
        Vector((0.24, -1.14, 0.560)),
        Vector((0.00, -0.94, 0.568)),
    ]
    create_quad_grid_object(
        "Body_Engine_Carbon_XBrace",
        _tube_along_points(brace_pts, 0.015, n_ring=8),
        col,
        material=mats["carbon"],
        outward_hint=Vector((0.0, 0.0, 1.0)),
        mirror_x=True,
        cyclic_v=True,
    )

    # 1b. Front Sculpted Crest, Rear Wordmark & Fender Badges are built in branding.py
    # 1c. Flush Door Handles & Side-Intake Aero Shroud are built surface-conformed via raycast in _build_conformal_side_attachments()
    #     so every door-panel attachment hugs the evaluated SubD Body_Aero_Side_Flank with ZERO clipping!

    # 1d. Right-Side FIA Endurance Quick-Fill Titanium Fuel Cap (asymmetric motorsport detail!)
    fuel_grid = []
    n_c = 20
    # Flat machined flange + slightly recessed quick-fill neck seated flush on right rear haunch shoulder
    # Haunch surface at X=0.77, Y=1.08 is Z~0.842, tilted slightly outward (~12 deg)
    cx_f, cy_f, cz_f = 0.765, 1.080, 0.842
    tilt_f = math.radians(-12.0)
    for r_val, h_val in [(0.048, -0.006), (0.048, 0.005), (0.034, 0.006), (0.030, -0.002), (0.016, 0.003), (0.003, 0.003)]:
        row = []
        for j in range(n_c):
            a = 2.0 * math.pi * j / n_c
            lx = r_val * math.cos(a)
            ly = r_val * math.sin(a)
            lz = h_val
            rx = lx * math.cos(tilt_f) - lz * math.sin(tilt_f)
            rz = lx * math.sin(tilt_f) + lz * math.cos(tilt_f)
            row.append(Vector((cx_f + rx, cy_f + ly, cz_f + rz)))
        fuel_grid.append(row)
    create_quad_grid_object(
        "Body_Endurance_FuelCap",
        fuel_grid,
        col,
        material=mats["cnc_silver"],
        outward_hint=Vector((0.2, 0.0, 1.0)),
        mirror_x=False,
        cyclic_v=True,
        subsurf_levels=1,
        subsurf_render=2,
    )

    # 1e. Front & Rear Anodized Crimson FIA Racing Tow Hooks (asymmetric like real FIA GT3!)
    for label, center, yaw_deg in [
        ("Body_FIA_TowHook_Front", Vector((0.365, -2.355, 0.195)), 0.0),
        ("Body_FIA_TowHook_Rear",  Vector((-0.515, 2.345, 0.305)), 180.0),
    ]:
        hook_pts = []
        n_loop = 18
        for k in range(n_loop + 1):
            a = 2.0 * math.pi * k / n_loop
            lx = 0.036 * math.cos(a)
            ly = -0.042 * (1.0 - math.sin(a)) * 0.55
            if yaw_deg > 90.0:
                ly = -ly
            hook_pts.append(center + Vector((lx, ly, 0.0)))
        create_quad_grid_object(
            label,
            _tube_along_points(hook_pts, 0.0075, n_ring=8),
            col,
            material=mats["racing_red"],
            outward_hint=Vector((0.0, 0.0, 1.0)),
            mirror_x=False,
            cyclic_v=True,
            subsurf_levels=1,
            subsurf_render=2,
        )

    # (Side exhaust heat-shield merged cleanly into Body_Side_Exhaust_Bezel in bodywork.py to eliminate overlapping plate clipping!)

    # 1g. Flush AeroCatch Motorsport Quick-Release Hood Pins (carbon housing + CNC latch pin on hood shoulders)
    bm_hpin_base = bmesh.new()
    bmesh.ops.create_cube(bm_hpin_base, size=1.0)
    for v in bm_hpin_base.verts:
        v.co = Vector((0.465 + v.co.x * 0.036, -1.945 + v.co.y * 0.095, 0.548 + v.co.z * 0.008 + v.co.y * 0.015))
    create_bmesh_object(
        "Body_Hood_AeroCatch_Bezels",
        bm_hpin_base,
        col,
        material=mats["carbon"],
        mirror_x=True,
        subsurf_levels=1,
        subsurf_render=2,
        crease_all_sharp_angle=45.0,
    )
    bm_hpin_latch = bmesh.new()
    bmesh.ops.create_cube(bm_hpin_latch, size=1.0)
    for v in bm_hpin_latch.verts:
        v.co = Vector((0.465 + v.co.x * 0.014, -1.945 + v.co.y * 0.058, 0.553 + v.co.z * 0.005 + v.co.y * 0.015))
    create_bmesh_object(
        "Body_Hood_AeroCatch_Pins",
        bm_hpin_latch,
        col,
        material=mats["cnc_silver"],
        mirror_x=True,
        subsurf_levels=1,
        subsurf_render=2,
        crease_all_sharp_angle=45.0,
    )


# ==============================================================================
# 2. CABIN DETAILS (FIA GT3 Tubular Roll-Cage, Telemetry Display, Roof Sensor)
# ==============================================================================
def _build_cabin_details(col: bpy.types.Collection, mats: dict):
    # 2a. FIA GT3 Tubular Roll-Cage (strictly inset inside the tinted glass canopy!)
    # Side A-pillar -> roof -> B-pillar hoop (mirrored X)
    side_hoop = [
        Vector((0.46, -0.32, 0.56)),
        Vector((0.44, -0.18, 0.84)),
        Vector((0.39,  0.16, 1.01)),
        Vector((0.37,  0.54, 0.99)),
        Vector((0.43,  0.64, 0.56)),
    ]
    create_quad_grid_object(
        "Cabin_GT3_RollCage_Hoops",
        _tube_along_points(side_hoop, 0.019, n_ring=10),
        col,
        material=mats["satin_black"],
        outward_hint=Vector((1.0, 0.0, 0.5)),
        mirror_x=True,
        cyclic_v=True,
        subsurf_levels=1,
        subsurf_render=2,
    )

    # Main roof crossbars + diagonal rear X-brace behind GT3 bucket seats
    cross_top = [Vector((-0.37, 0.54, 0.99)), Vector((0.0, 0.54, 1.02)), Vector((0.37, 0.54, 0.99))]
    create_quad_grid_object(
        "Cabin_GT3_RollCage_MainBar",
        _tube_along_points(cross_top, 0.019, n_ring=10),
        col,
        material=mats["satin_black"],
        outward_hint=Vector((0.0, 0.0, 1.0)),
        mirror_x=False,
        cyclic_v=True,
        subsurf_levels=1,
        subsurf_render=2,
    )

    diag_rear = [Vector((0.36, 0.55, 0.96)), Vector((0.0, 0.61, 0.78)), Vector((-0.38, 0.65, 0.58))]
    create_quad_grid_object(
        "Cabin_GT3_RollCage_XBrace",
        _tube_along_points(diag_rear, 0.016, n_ring=8),
        col,
        material=mats["satin_black"],
        outward_hint=Vector((0.0, 1.0, 0.0)),
        mirror_x=True,
        cyclic_v=True,
        subsurf_levels=1,
        subsurf_render=2,
    )

    # Horizontal Behind-Seat FIA Harness Bar (6-point shoulder belts loop directly over this tube!)
    hbar_pts = [Vector((-0.41, 0.57, 0.725)), Vector((0.0, 0.57, 0.725)), Vector((0.41, 0.57, 0.725))]
    create_quad_grid_object(
        "Cabin_GT3_RollCage_HarnessBar",
        _tube_along_points(hbar_pts, 0.016, n_ring=10),
        col,
        material=mats["satin_black"],
        outward_hint=Vector((0.0, 0.0, 1.0)),
        mirror_x=False,
        cyclic_v=True,
        subsurf_levels=1,
        subsurf_render=2,
    )

    # Angled Side Door-Intrusion FIA Safety Bars (mirrored L & R, tucked strictly inside sill X = +-0.438!)
    door_bar = [Vector((0.435, 0.60, 0.675)), Vector((0.440, 0.14, 0.545)), Vector((0.435, -0.26, 0.445))]
    create_quad_grid_object(
        "Cabin_GT3_RollCage_DoorBars",
        _tube_along_points(door_bar, 0.015, n_ring=8),
        col,
        material=mats["satin_black"],
        outward_hint=Vector((1.0, 0.0, 0.0)),
        mirror_x=True,
        cyclic_v=True,
        subsurf_levels=1,
        subsurf_render=2,
    )

    # Helper to build a crisp [0..1] UV-mapped emissive display quad facing rear/driver (+Y)
    def _create_hud_panel(name: str, center: Vector, w_x: float, h_z: float, tilt_back_deg: float, mat):
        bm_s = bmesh.new()
        uv_layer = bm_s.loops.layers.uv.new("UVMap")
        ang = math.radians(tilt_back_deg)
        hw, hh = w_x * 0.5, h_z * 0.5
        # Car faces -Y (front) with +Z up -> driver looking forward (-Y) has screen-LEFT = +X (u=0) and screen-RIGHT = -X (u=1)!
        # Winding (BL=+hw,-hh -> BR=-hw,-hh -> TR=-hw,+hh -> TL=+hw,+hh) gives exact (+Y, +Z) normal facing the driver!
        corners = [
            ( hw, -hh),  # bottom-left (u=0, v=0)
            (-hw, -hh),  # bottom-right (u=1, v=0)
            (-hw,  hh),  # top-right (u=1, v=1)
            ( hw,  hh),  # top-left (u=0, v=1)
        ]
        verts = []
        for lx, lz in corners:
            wy = center.y - lz * math.sin(ang)
            wz = center.z + lz * math.cos(ang)
            verts.append(bm_s.verts.new(Vector((center.x + lx, wy, wz))))
        f = bm_s.faces.new(tuple(verts))
        for loop, uv in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
            loop[uv_layer].uv = uv
        mesh = bpy.data.meshes.new(f"{name}_Mesh")
        bm_s.to_mesh(mesh)
        bm_s.free()
        obj = bpy.data.objects.new(name, mesh)
        col.objects.link(obj)
        obj.data.materials.append(mat)
        return obj

    # 2b. UV-Mapped MoTeC GT3 Digital Instrument Cluster + Floating Central Telemetry Screen + Digital Rearview Mirror!
    _create_hud_panel("Cabin_Telemetry_Display", Vector((-0.235, -0.164, 0.718)), 0.198, 0.094, 15.0, mats["dash_screen"])
    _create_hud_panel("Cabin_Center_Telemetry_Screen", Vector((0.0, -0.168, 0.734)), 0.162, 0.080, 14.0, mats["center_screen"])
    _create_hud_panel("Cabin_Rearview_Digital_Screen", Vector((0.0, -0.125, 0.968)), 0.122, 0.030, 5.0, mats["telemetry_led"])

    # 2c. High-Detail FIA GT3 Cockpit Architecture: Multi-Tier Carbon Dashboard, Center Console, Door Cards & Ambient Line
    bm_con = bmesh.new()
    # Sculpted Carbon Center Console Spine + Angled Race Switch Panel
    bmesh.ops.create_cube(bm_con, size=1.0)
    for v in bm_con.verts[-8:]:
        ty = v.co.y + 0.5
        v.co = Vector((
            v.co.x * lerp(0.162, 0.122, ty),
            lerp(-0.255, 0.52, ty),
            lerp(0.585, 0.488, ty) + v.co.z * lerp(0.118, 0.110, ty),
        ))
    # Floating Carbon Center Display Bezel Housing + Slim Pedestal Neck framing Cabin_Center_Telemetry_Screen ABOVE console!
    bmesh.ops.create_cube(bm_con, size=1.0)
    for v in bm_con.verts[-8:]:
        v.co = Vector((v.co.x * 0.174, -0.178 + v.co.y * 0.016 - v.co.z * 0.022, 0.734 + v.co.z * 0.090))
    bmesh.ops.create_cube(bm_con, size=1.0)
    for v in bm_con.verts[-8:]:
        v.co = Vector((v.co.x * 0.044, -0.184 + v.co.y * 0.020, 0.678 + v.co.z * 0.036))
    # Sculpted Full-Width Carbon Lower Dashboard Fascia + Passenger Grab-Bar Bridge
    bmesh.ops.create_cube(bm_con, size=1.0)
    for v in bm_con.verts[-8:]:
        v.co = Vector((v.co.x * 0.89, -0.228 + v.co.y * 0.125, 0.668 + v.co.z * 0.055))
    # Sculpted Carbon Gauge Binnacle Visor Hood arching cleanly over MoTeC dash cluster
    bmesh.ops.create_cube(bm_con, size=1.0)
    for v in bm_con.verts[-8:]:
        v.co = Vector((-0.235 + v.co.x * 0.238, -0.185 + v.co.y * 0.110, 0.772 + v.co.z * 0.018))
    # Left & Right Gauge Binnacle Side Cheeks
    for sx_ch in (-0.114, 0.114):
        bmesh.ops.create_cube(bm_con, size=1.0)
        for v in bm_con.verts[-8:]:
            v.co = Vector((-0.235 + sx_ch + v.co.x * 0.014, -0.184 + v.co.y * 0.095, 0.722 + v.co.z * 0.098))
    # Passenger-Side Carbon Sculpted Grab Handle + Plaque Trim
    bmesh.ops.create_cube(bm_con, size=1.0)
    for v in bm_con.verts[-8:]:
        v.co = Vector((0.235 + v.co.x * 0.225, -0.155 + v.co.y * 0.024, 0.685 + v.co.z * 0.022))
    # Interior Roof-Mounted Digital Rearview Camera Mirror Pod + Slim Roof Stalk
    bmesh.ops.create_cube(bm_con, size=1.0)
    for v in bm_con.verts[-8:]:
        v.co = Vector((v.co.x * 0.138, -0.142 + v.co.y * 0.024, 0.968 + v.co.z * 0.040))
    bmesh.ops.create_cube(bm_con, size=1.0)
    for v in bm_con.verts[-8:]:
        v.co = Vector((v.co.x * 0.018, -0.148 + v.co.y * 0.018, 0.995 + v.co.z * 0.036))
    # Twin Sculpted Carbon Interior Door Cards lining cockpit walls
    for sx_d in (-1.0, 1.0):
        bmesh.ops.create_cube(bm_con, size=1.0)
        for v in bm_con.verts[-8:]:
            v.co = Vector((sx_d * 0.464 + v.co.x * 0.018, 0.11 + v.co.y * 0.66, 0.555 + v.co.z * 0.20))
    # Carbon Driver Footwell Ribbed Heel Plate
    bmesh.ops.create_cube(bm_con, size=1.0)
    for v in bm_con.verts[-8:]:
        v.co = Vector((-0.235 + v.co.x * 0.25, -0.165 + v.co.y * 0.20, 0.372 + v.co.z * 0.010))
    create_bmesh_object(
        "Cabin_Center_Console_And_Trim",
        bm_con,
        col,
        material=mats["carbon"],
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=2,
        crease_all_sharp_angle=45.0,
    )

    # Padded Contrast-Alcantara Door Armrests & Center Console Knee-Bolster Pads
    bm_arm = bmesh.new()
    for sx_d in (-1.0, 1.0):
        bmesh.ops.create_cube(bm_arm, size=1.0)
        for v in bm_arm.verts[-8:]:
            v.co = Vector((sx_d * 0.442 + v.co.x * 0.032, 0.12 + v.co.y * 0.44, 0.562 + v.co.z * 0.036))
        # Center console padded knee bolsters on both sides of tunnel
        bmesh.ops.create_cube(bm_arm, size=1.0)
        for v in bm_arm.verts[-8:]:
            v.co = Vector((sx_d * 0.082 + v.co.x * 0.018, -0.08 + v.co.y * 0.28, 0.565 + v.co.z * 0.055))
    create_bmesh_object(
        "Cabin_Door_Armrests_Alcantara",
        bm_arm,
        col,
        material=mats["alcantara_pad"],
        mirror_x=False,
        subsurf_levels=2,
        subsurf_render=2,
    )

    # Subtle Recessed Ice-Cyan Cockpit Ambient Accent Hairline under Dashboard Brow & Console Edge
    bm_amb = bmesh.new()
    bmesh.ops.create_cube(bm_amb, size=1.0)
    for v in bm_amb.verts[-8:]:
        v.co = Vector((0.22 + v.co.x * 0.34, -0.162 + v.co.y * 0.006, 0.706 + v.co.z * 0.005))
    for sx_c in (-0.072, 0.072):
        bmesh.ops.create_cube(bm_amb, size=1.0)
        for v in bm_amb.verts[-8:]:
            ty = v.co.y + 0.5
            v.co = Vector((sx_c + v.co.x * 0.005, lerp(-0.10, 0.38, ty), lerp(0.618, 0.556, ty) + v.co.z * 0.005))
    create_bmesh_object(
        "Cabin_Ambient_Accent_Line",
        bm_amb,
        col,
        material=mats["telemetry_led"],
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=1,
    )

    # Helper for 100% pure-quad turned cylindrical billet / lathe motorsport parts (shifter, handbrake, dials, start button!)
    def _add_lathe_z(bm_t, cx, cy, z_r_profile, n_seg=14, tilt_y_deg=0.0, z_pivot=None):
        ang = math.radians(tilt_y_deg)
        zp = z_r_profile[0][0] if z_pivot is None else z_pivot
        rings = []
        for z_val, r_val in z_r_profile:
            dz = z_val - zp
            ry_off = dz * math.sin(ang)
            rz_val = zp + dz * math.cos(ang)
            ring = []
            for j in range(n_seg):
                a = 2.0 * math.pi * j / n_seg
                ring.append(bm_t.verts.new(Vector((
                    cx + r_val * math.cos(a),
                    cy + ry_off + r_val * math.sin(a) * math.cos(ang),
                    rz_val - r_val * math.sin(a) * math.sin(ang),
                ))))
            rings.append(ring)
        for k in range(len(rings) - 1):
            for j in range(n_seg):
                jn = (j + 1) % n_seg
                bm_t.faces.new((rings[k][j], rings[k][jn], rings[k + 1][jn], rings[k + 1][j]))

    # 1. Matte Woven Nomex Crimson 6-Point Racing Harnesses (separate fabric material — zero plastic gloss!)
    #    Routes continuously from lap buckle -> chest -> RIGHT THROUGH upper shoulder grommets (Y=0.432, Z=0.742) -> rear harness bar!
    bm_har = bmesh.new()
    for sx_seat in (-0.235, 0.235):
        for dx_strap in (-0.064, 0.064):
            ribbon_pts = [
                (sx_seat + dx_strap * 0.34, 0.220, 0.456),
                (sx_seat + dx_strap * 0.62, 0.285, 0.538),
                (sx_seat + dx_strap * 0.86, 0.342, 0.638),
                (sx_seat + dx_strap * 0.98, 0.395, 0.728),
                (sx_seat + dx_strap * 1.00, 0.432, 0.744),  # threads cleanly through the aluminum grommet!
                (sx_seat + dx_strap * 0.96, 0.562, 0.743),  # spans back cleanly over rear roll-cage harness bar!
                (sx_seat + dx_strap * 0.96, 0.585, 0.718),
            ]
            hw = 0.020
            ht = 0.0040
            rings = []
            for p_idx, (px, py, pz) in enumerate(ribbon_pts):
                p_cur = Vector((px, py, pz))
                if p_idx == 0:
                    tang = (Vector(ribbon_pts[1]) - p_cur).normalized()
                elif p_idx == len(ribbon_pts) - 1:
                    tang = (p_cur - Vector(ribbon_pts[-2])).normalized()
                else:
                    tang = (Vector(ribbon_pts[p_idx + 1]) - Vector(ribbon_pts[p_idx - 1])).normalized()
                side_v = Vector((1.0, 0.0, 0.0))
                norm_v = tang.cross(side_v).normalized()
                if norm_v.z < 0 and p_idx >= 4:
                    norm_v = -norm_v
                v0 = bm_har.verts.new(p_cur - side_v * hw - norm_v * ht)
                v1 = bm_har.verts.new(p_cur + side_v * hw - norm_v * ht)
                v2 = bm_har.verts.new(p_cur + side_v * hw + norm_v * ht)
                v3 = bm_har.verts.new(p_cur - side_v * hw + norm_v * ht)
                rings.append((v0, v1, v2, v3))
            for k in range(len(rings) - 1):
                a0, a1, a2, a3 = rings[k]
                b0, b1, b2, b3 = rings[k + 1]
                bm_har.faces.new((a0, a1, b1, b0))
                bm_har.faces.new((a1, a2, b2, b1))
                bm_har.faces.new((a2, a3, b3, b2))
                bm_har.faces.new((a3, a0, b0, b3))
            bm_har.faces.new((rings[0][0], rings[0][3], rings[0][2], rings[0][1]))
            bm_har.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))

        # Lap & Anti-Submarine Straps anchoring cleanly into central cam-lock buckle
        bmesh.ops.create_cube(bm_har, size=1.0)
        for v in bm_har.verts[-8:]:
            v.co = Vector((sx_seat + v.co.x * 0.24, 0.212 + v.co.y * 0.036, 0.436 + v.co.z * 0.011))
        bmesh.ops.create_cube(bm_har, size=1.0)
        for v in bm_har.verts[-8:]:
            v.co = Vector((sx_seat + v.co.x * 0.036, 0.145 + v.co.y * 0.115, 0.422 + v.co.z * 0.011))

    # Door fabric red pull-straps (matte woven nylon too!)
    for sx_p in (-0.450, 0.450):
        bmesh.ops.create_cube(bm_har, size=1.0)
        for v in bm_har.verts[-8:]:
            v.co = Vector((sx_p + v.co.x * 0.010, -0.020 + v.co.y * 0.095, 0.592 + v.co.z * 0.020))

    create_bmesh_object(
        "Cabin_Racing_Harness_And_RedTrim",
        bm_har,
        col,
        material=mats["harness_red"],
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=2,
        crease_all_sharp_angle=45.0,
    )

    # 2. Glossy Anodized Racing-Red Metal Cockpit Hardware:
    #    Passenger FIA Fire-Extinguisher Bottle, Round Push-Start Button, Toggle Safety Covers, Wheel 12-o'clock Band & PIT/DRS Buttons!
    bm_red_int = bmesh.new()
    n_c = 14
    ext_rings = []
    for k_x, (lx, rad) in enumerate([(-0.125, 0.004), (-0.115, 0.044), (0.095, 0.044), (0.118, 0.022), (0.132, 0.004)]):
        r_v = []
        for j in range(n_c):
            a = 2.0 * math.pi * j / n_c
            r_v.append(bm_red_int.verts.new(Vector((0.245 + lx, -0.145 + rad * math.cos(a), 0.415 + rad * math.sin(a)))))
        ext_rings.append(r_v)
    for k in range(len(ext_rings) - 1):
        for j in range(n_c):
            jn = (j + 1) % n_c
            bm_red_int.faces.new((ext_rings[k][j], ext_rings[k + 1][j], ext_rings[k + 1][jn], ext_rings[k][jn]))

    # Round Lathe Red Engine Start Push-Button on center console!
    _add_lathe_z(bm_red_int, -0.036, -0.098, [
        (0.620, 0.013), (0.632, 0.013), (0.635, 0.011), (0.635, 0.002),
    ], n_seg=16)

    # Toggle Safety Covers, Wheel 12-o'clock Centering Band & PIT/DRS Thumb Buttons
    for cx_r, cy_r, cz_r, sx_r, sy_r, sz_r in [
        (-0.042, -0.045, 0.622, 0.011, 0.022, 0.014),  # Safety toggle guard 1
        (-0.018, -0.045, 0.622, 0.011, 0.022, 0.014),  # Safety toggle guard 2
        ( 0.006, -0.045, 0.622, 0.011, 0.022, 0.014),  # Safety toggle guard 3
        (-0.235, -0.058, 0.736, 0.015, 0.021, 0.021),  # Steering-wheel 12-o'clock crimson center band!
        (-0.305, -0.060, 0.692, 0.012, 0.011, 0.012),  # Wheel PIT button
        (-0.165, -0.060, 0.692, 0.012, 0.011, 0.012),  # Wheel DRS button
    ]:
        bmesh.ops.create_cube(bm_red_int, size=1.0)
        for v in bm_red_int.verts[-8:]:
            v.co = Vector((cx_r + v.co.x * sx_r, cy_r + v.co.y * sy_r, cz_r + v.co.z * sz_r))

    create_bmesh_object(
        "Cabin_Red_Anodized_Hardware",
        bm_red_int,
        col,
        material=mats["racing_red"],
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=2,
        crease_all_sharp_angle=45.0,
    )

    # Machined CNC Billet Cockpit Hardware:
    # 4 Circular Turbine Air-Vents, Turned Billet Sequential Shifter + Gate, Turned Hydraulic Handbrake, 6 Toggle Switches,
    # 4 Round Knurled Rotary Dials, Dual Shift + Clutch Paddles, Seat Brackets/Rails, Harness Grommets, Cam-Lock Buckles, 3-Pedal Box & Fire-Bottle Clamps!
    bm_cnc_int = bmesh.new()

    # 1. Four Precision Circular CNC-Bezeled Turbine Air-Vents across the dashboard!
    for vx, vy, vz, vr in [
        (-0.395, -0.165, 0.688, 0.028),
        (-0.058, -0.172, 0.658, 0.021),
        ( 0.058, -0.172, 0.658, 0.021),
        ( 0.395, -0.165, 0.688, 0.028),
    ]:
        n_v = 16
        r_out, r_in = vr, vr * 0.76
        f_o, f_i, b_o, b_i = [], [], [], []
        for j in range(n_v):
            a = 2.0 * math.pi * j / n_v
            ca, sa = math.cos(a), math.sin(a)
            f_o.append(bm_cnc_int.verts.new(Vector((vx + r_out * ca, vy + 0.010, vz + r_out * sa))))
            f_i.append(bm_cnc_int.verts.new(Vector((vx + r_in * ca,  vy + 0.010, vz + r_in * sa))))
            b_o.append(bm_cnc_int.verts.new(Vector((vx + r_out * ca, vy - 0.012, vz + r_out * sa))))
            b_i.append(bm_cnc_int.verts.new(Vector((vx + r_in * ca,  vy - 0.012, vz + r_in * sa))))
        for j in range(n_v):
            jn = (j + 1) % n_v
            bm_cnc_int.faces.new((f_o[j], f_o[jn], f_i[jn], f_i[j]))
            bm_cnc_int.faces.new((b_o[j], b_o[jn], f_o[jn], f_o[j]))
            bm_cnc_int.faces.new((f_i[j], f_i[jn], b_i[jn], b_i[j]))
        # Central turbine hub vane bar
        bmesh.ops.create_cube(bm_cnc_int, size=1.0)
        for v in bm_cnc_int.verts[-8:]:
            v.co = Vector((vx + v.co.x * (vr * 1.45), vy + 0.002 + v.co.y * 0.008, vz + v.co.z * 0.004))

    # 2. Turned Cylindrical Billet Sequential Shifter Tower + Hydraulic Handbrake Lever (true motorsport lathe geometry!)
    _add_lathe_z(bm_cnc_int, 0.024, 0.022, [
        (0.585, 0.018), (0.600, 0.015), (0.608, 0.0075),  # machined gimbal collar
        (0.715, 0.0062), (0.728, 0.0095),                  # tapered titanium shaft
        (0.742, 0.0145), (0.768, 0.0155), (0.782, 0.0115), (0.788, 0.002),  # ergonomic GT3 cylindrical shift knob!
    ], n_seg=16, tilt_y_deg=5.0, z_pivot=0.595)

    _add_lathe_z(bm_cnc_int, -0.028, 0.048, [
        (0.582, 0.014), (0.596, 0.011), (0.602, 0.0060),
        (0.678, 0.0055), (0.690, 0.0105),
        (0.728, 0.0115), (0.738, 0.0085), (0.742, 0.002),  # sleek hydraulic drift handbrake grip!
    ], n_seg=14, tilt_y_deg=11.0, z_pivot=0.590)

    # Slotted CNC shift-gate baseplate, round start-button CNC collar & passenger Aether plaque trim
    for cx_b, cy_b, cz_b, sx_b, sy_b, sz_b in [
        ( 0.024,  0.022, 0.594, 0.054, 0.084, 0.010),  # Slotted CNC shift-gate baseplate
        ( 0.235, -0.152, 0.685, 0.140, 0.006, 0.012),  # Passenger CNC Aether dash plaque trim
    ]:
        bmesh.ops.create_cube(bm_cnc_int, size=1.0)
        for v in bm_cnc_int.verts[-8:]:
            v.co = Vector((cx_b + v.co.x * sx_b, cy_b + v.co.y * sy_b, cz_b + v.co.z * sz_b))
    # Round CNC outer bezel ring around Engine Start Push-Button
    _add_lathe_z(bm_cnc_int, -0.036, -0.098, [
        (0.616, 0.0165), (0.629, 0.0165), (0.631, 0.014), (0.622, 0.0135),
    ], n_seg=16)

    # 3. Four Round Knurled CNC Rotary GT3 Traction/ABS/Brake-Bias Dials + 6 Billet Toggle Switches on Console
    for ky in (-0.118, -0.074):
        for kx in (0.014, 0.044):
            _add_lathe_z(bm_cnc_int, kx, ky, [
                (0.618, 0.0095), (0.633, 0.0095), (0.636, 0.0078), (0.636, 0.002),
            ], n_seg=14)
    for k_tog in range(6):
        tx = -0.045 + k_tog * 0.018
        _add_lathe_z(bm_cnc_int, tx, -0.016, [
            (0.606, 0.0038), (0.612, 0.0038), (0.614, 0.0020), (0.628, 0.0026), (0.630, 0.0010),
        ], n_seg=10, tilt_y_deg=-10.0, z_pivot=0.610)

    # 4. Twin CNC Billet Steering-Wheel Shift Paddles + Lower Dual-Clutch Paddles + Quick-Release Hub Ring
    for px_pad in (-0.318, -0.152):
        bmesh.ops.create_cube(bm_cnc_int, size=1.0)
        for v in bm_cnc_int.verts[-8:]:
            v.co = Vector((px_pad + v.co.x * 0.030, -0.102 + v.co.y * 0.008, 0.694 + v.co.z * 0.064))
        bmesh.ops.create_cube(bm_cnc_int, size=1.0)
        for v in bm_cnc_int.verts[-8:]:
            v.co = Vector((px_pad * 0.96 - 0.010 + v.co.x * 0.022, -0.102 + v.co.y * 0.007, 0.642 + v.co.z * 0.034))
    # Wheel thumb rotary dials (left & right billet encoders)
    for px_d in (-0.285, -0.185):
        bmesh.ops.create_cube(bm_cnc_int, size=1.0)
        for v in bm_cnc_int.verts[-8:]:
            v.co = Vector((px_d + v.co.x * 0.014, -0.060 + v.co.y * 0.012, 0.664 + v.co.z * 0.014))

    # 5. Harness Pass-Through Grommet Bezels, Cam-Lock Buckles, Seat Billet Side-Mount Brackets & Floor Rails
    for sx_seat in (-0.235, 0.235):
        # Central rotary harness cam-lock buckle
        bmesh.ops.create_cube(bm_cnc_int, size=1.0)
        for v in bm_cnc_int.verts[-8:]:
            v.co = Vector((sx_seat + v.co.x * 0.048, 0.215 + v.co.y * 0.038, 0.452 + v.co.z * 0.018))
        # Twin upper shoulder harness pass-through CNC grommets
        for dx_g in (-0.064, 0.064):
            bmesh.ops.create_cube(bm_cnc_int, size=1.0)
            for v in bm_cnc_int.verts[-8:]:
                v.co = Vector((sx_seat + dx_g + v.co.x * 0.048, 0.432 + v.co.y * 0.018, 0.742 + v.co.z * 0.022))
        # Left & Right CNC billet seat side-mount brackets & floor rails
        for dx_r in (-0.152, 0.152):
            bmesh.ops.create_cube(bm_cnc_int, size=1.0)
            for v in bm_cnc_int.verts[-8:]:
                v.co = Vector((sx_seat + dx_r + v.co.x * 0.012, 0.15 + v.co.y * 0.34, 0.382 + v.co.z * 0.046))

    # 6. Dual Billet Clamps strapping Passenger Fire-Extinguisher Bottle + Nozzle Valve Head
    for cx_cl in (0.185, 0.295):
        bmesh.ops.create_cube(bm_cnc_int, size=1.0)
        for v in bm_cnc_int.verts[-8:]:
            v.co = Vector((cx_cl + v.co.x * 0.012, -0.145 + v.co.y * 0.095, 0.415 + v.co.z * 0.095))
    bmesh.ops.create_cube(bm_cnc_int, size=1.0)
    for v in bm_cnc_int.verts[-8:]:
        v.co = Vector((0.382 + v.co.x * 0.026, -0.145 + v.co.y * 0.028, 0.422 + v.co.z * 0.038))

    # 7. Floor-Mounted Billet Aluminum 3-Pedal Racing Pedal Box + Dead-Pedal Footrest + Door Speaker Rings
    for px_p, pw_p, ph_p in [(-0.365, 0.034, 0.115), (-0.305, 0.038, 0.098), (-0.238, 0.044, 0.096), (-0.172, 0.036, 0.105)]:
        bmesh.ops.create_cube(bm_cnc_int, size=1.0)
        for v in bm_cnc_int.verts[-8:]:
            v.co = Vector((px_p + v.co.x * pw_p, -0.295 + v.co.y * 0.012 + v.co.z * 0.026, 0.445 + v.co.z * ph_p))
    for sx_d in (-1.0, 1.0):
        bmesh.ops.create_cube(bm_cnc_int, size=1.0)
        for v in bm_cnc_int.verts[-8:]:
            v.co = Vector((sx_d * 0.452 + v.co.x * 0.008, -0.14 + v.co.y * 0.085, 0.505 + v.co.z * 0.062))

    create_bmesh_object(
        "Cabin_CNC_Shifter_Paddles_Pedals",
        bm_cnc_int,
        col,
        material=mats["cnc_silver"],
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=2,
        crease_all_sharp_angle=45.0,
    )

    # 7-Segment Glowing RPM Shift-Light Strip across top of Butterfly Steering Wheel + Mini Wheel OLED
    bm_rpm = bmesh.new()
    for idx_r in range(7):
        rx = -0.304 + idx_r * 0.023
        bmesh.ops.create_cube(bm_rpm, size=1.0)
        for v in bm_rpm.verts[-8:]:
            v.co = Vector((rx + v.co.x * 0.015, -0.058 + v.co.y * 0.010, 0.746 + v.co.z * 0.008))
    create_bmesh_object(
        "Cabin_Wheel_RPM_ShiftLEDs",
        bm_rpm,
        col,
        material=mats["rpm_green"],
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=1,
    )

    # 2d. Roof-Mounted Carbon FIA Telemetry Shark-Fin Antenna & CNC Pitot Speed Sensor
    fin_grid = []
    for i in range(6):
        u = i / 5
        row = []
        for j in range(10):
            v = j / 9
            y = lerp(0.46, 0.72, v)
            z_base = lerp(1.112, 1.062, v)
            z_top = lerp(1.122, 1.158, smooth_step(v))
            x = (1.0 - 0.75 * u) * 0.014 * math.sin(math.pi * v)
            if u > 0.5 and v > 0.85:
                y -= 0.025 * (u - 0.5) * (v - 0.85) / 0.15
            row.append(Vector((x, y, lerp(z_base, z_top, u))))
        fin_grid.append(row)
    create_quad_grid_object(
        "Cabin_Roof_Telemetry_SharkFin",
        fin_grid,
        col,
        material=mats["carbon"],
        outward_hint=Vector((1.0, 0.0, 0.5)),
        mirror_x=True,
        subsurf_levels=1,
        subsurf_render=2,
    )

    # Tiny CNC Silver Pitot Tube Mast ahead of shark-fin (classic GT3 roof telemetry mast!)
    pitot_pts = [
        Vector((0.0, 0.34, 1.120)),
        Vector((0.0, 0.35, 1.185)),
        Vector((0.0, 0.25, 1.188)),
    ]
    create_quad_grid_object(
        "Cabin_Roof_Pitot_Probe",
        _tube_along_points(pitot_pts, 0.0042, n_ring=8),
        col,
        material=mats["cnc_silver"],
        outward_hint=Vector((0.0, 0.0, 1.0)),
        mirror_x=False,
        cyclic_v=True,
        subsurf_levels=1,
        subsurf_render=2,
    )


# ==============================================================================
# 3. AERO KIT DETAILS (Splitter Tie-Rods, Red Racing Pinstripes, Wing CNC, Vanes)
# ==============================================================================
def _build_aero_details(col: bpy.types.Collection, mats: dict):
    # 3a. Machined Billet Titanium Front Splitter Tension Tie-Rods (flanking central radiator grille at X = +-0.265, 100% clear of DRLs!)
    rod_pts = [
        Vector((0.275, -2.410, 0.095)),
        Vector((0.268, -2.382, 0.205)),
        Vector((0.262, -2.352, 0.312)),
    ]
    create_quad_grid_object(
        "Aero_Splitter_TieRods",
        _tube_along_points(rod_pts, 0.0068, n_ring=10),
        col,
        material=mats["cnc_silver"],
        outward_hint=Vector((0.0, -1.0, 0.0)),
        mirror_x=True,
        cyclic_v=True,
        subsurf_levels=1,
        subsurf_render=2,
    )

    # 3b. Signature Anodized Crimson Motorsport Pinstripe Trim on Front Splitter, Side Skirts & Diffuser!
    # Front Splitter Leading Edge Crimson Pinstripe
    sp_pin = []
    for k in range(22):
        tu = k / 21.0
        x = 0.992 * tu
        y = -2.470 + 0.600 * (tu ** 1.68)
        throat = 0.022 * math.exp(-((tu / 0.22) ** 4))
        z = 0.072 + throat
        sp_pin.append(Vector((x, y, z)))
    create_quad_grid_object(
        "Aero_Splitter_RedPinstripe",
        _tube_along_points(sp_pin, 0.0048, n_ring=6),
        col,
        material=mats["racing_red"],
        outward_hint=Vector((0.0, -1.0, 0.0)),
        mirror_x=True,
        cyclic_v=True,
        subsurf_levels=1,
        subsurf_render=2,
    )

    # Side-Skirt Outer Razor Edge Crimson Pinstripe
    sk_pin = [Vector((1.006, lerp(-1.02, 0.89, k / 14.0), 0.078)) for k in range(15)]
    create_quad_grid_object(
        "Aero_Skirt_RedPinstripe",
        _tube_along_points(sk_pin, 0.0046, n_ring=6),
        col,
        material=mats["racing_red"],
        outward_hint=Vector((1.0, 0.0, 0.0)),
        mirror_x=True,
        cyclic_v=True,
        subsurf_levels=1,
        subsurf_render=2,
    )

    # Rear Diffuser Trailing Edge Crimson Pinstripe (hugs twin Venturi tunnel waves & central keel!)
    df_pin = []
    for k in range(22):
        tu = k / 21.0
        x = 0.912 * tu
        keel_tuck = 0.045 * math.exp(-((tu / 0.12) ** 2))
        y = 2.382 - 0.065 * (tu ** 2) - keel_tuck
        keel_dip = -0.082 * math.exp(-((tu / 0.09) ** 2))
        tunnel_arch = 0.038 * (math.sin(2.0 * math.pi * min(0.5, abs(tu - 0.48))) ** 2)
        z = 0.340 + keel_dip + tunnel_arch
        df_pin.append(Vector((x, y, z)))
    create_quad_grid_object(
        "Aero_Diffuser_RedPinstripe",
        _tube_along_points(df_pin, 0.0050, n_ring=6),
        col,
        material=mats["racing_red"],
        outward_hint=Vector((0.0, 1.0, 0.0)),
        mirror_x=True,
        cyclic_v=True,
        subsurf_levels=1,
        subsurf_render=2,
    )

    # 3c. Swan-Neck CNC Machined Billet Wing Clamps, Pivot Bolts & Central DRS Actuator Pod
    bm_wclamp = bmesh.new()
    # Top CNC shoe clamping swan-neck pylon onto carbon mainplane (X = 0.335, Y = 2.15, Z = 1.13)
    bmesh.ops.create_cube(bm_wclamp, size=1.0)
    for v in bm_wclamp.verts[-8:]:
        v.co = Vector((0.335 + v.co.x * 0.034, 2.145 + v.co.y * 0.120, 1.132 + v.co.z * 0.030))
    # Endplate outer CNC angle-adjuster bolt pins (at X = 0.968)
    for by, bz in [(2.12, 1.11), (2.26, 1.14), (2.34, 1.19)]:
        bmesh.ops.create_cube(bm_wclamp, size=1.0)
        for v in bm_wclamp.verts[-8:]:
            v.co = Vector((0.966 + v.co.x * 0.014, by + v.co.y * 0.016, bz + v.co.z * 0.016))
    create_bmesh_object(
        "Aero_Wing_CNC_Hardware",
        bm_wclamp,
        col,
        material=mats["cnc_silver"],
        mirror_x=True,
        subsurf_levels=1,
        subsurf_render=2,
        crease_all_sharp_angle=45.0,
    )

    # Central Carbon DRS Hydraulic Actuator Pod bridging mainplane & upper slotted flap
    bm_drs = bmesh.new()
    bmesh.ops.create_cube(bm_drs, size=1.0)
    for v in bm_drs.verts:
        v.co = Vector((v.co.x * 0.032, 2.265 + v.co.y * 0.115, 1.148 + v.co.z * 0.044))
    create_bmesh_object(
        "Aero_Wing_DRS_Pod",
        bm_drs,
        col,
        material=mats["carbon"],
        mirror_x=False,
        subsurf_levels=2,
        subsurf_render=2,
    )

    # (Removed non-conformal Aero_Fender_Exit_Vanes & Aero_Side_Intake_Strakes that clipped through Body_Aero_Side_Flank;
    #  replaced with clean raycast-conformed Aero_Side_Intake_Shroud in _build_conformal_side_attachments!)

    # 3f. Rear Diffuser Recessed Exhaust Thermal Backing Shroud (tucked cleanly behind exhaust tips!)
    bm_rhs = bmesh.new()
    bmesh.ops.create_cube(bm_rhs, size=1.0)
    for v in bm_rhs.verts:
        v.co = Vector((v.co.x * 0.46, 2.208 + v.co.y * 0.010, 0.435 + v.co.z * 0.095))
    create_bmesh_object(
        "Aero_Rear_Diffuser_HeatShield",
        bm_rhs,
        col,
        material=mats["carbon"],
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=2,
        crease_all_sharp_angle=45.0,
    )


def _build_light_details(col: bpy.types.Collection, mats: dict):
    # 4a. Wing-Mirror Leading-Edge Amber Micro Turn-Signal LED Blades
    bm_mled = bmesh.new()
    bmesh.ops.create_cube(bm_mled, size=1.0)
    for v in bm_mled.verts:
        v.co = Vector((1.018 + v.co.x * 0.072, -0.304 + v.co.y * 0.008, 0.839 + v.co.z * 0.006))
    create_bmesh_object(
        "Lights_Mirror_Turn_LEDs",
        bm_mled,
        col,
        material=mats["led_amber"],
        mirror_x=True,
        subsurf_levels=1,
        subsurf_render=2,
    )

    # 4b. Endurance GT3 Front Amber & Rear Crimson Fender Side-Marker Reflectors
    bm_smf = bmesh.new()
    bmesh.ops.create_cube(bm_smf, size=1.0)
    for v in bm_smf.verts:
        v.co = Vector((0.968 + v.co.x * 0.010, -1.875 + v.co.y * 0.078, 0.285 + v.co.z * 0.014))
    create_bmesh_object(
        "Lights_Front_SideMarkers_Amber",
        bm_smf,
        col,
        material=mats["led_amber"],
        mirror_x=True,
        subsurf_levels=1,
        subsurf_render=2,
    )
    bm_smr = bmesh.new()
    bmesh.ops.create_cube(bm_smr, size=1.0)
    for v in bm_smr.verts:
        v.co = Vector((0.992 + v.co.x * 0.010, 1.835 + v.co.y * 0.078, 0.425 + v.co.z * 0.014))
    create_bmesh_object(
        "Lights_Rear_SideMarkers_Red",
        bm_smr,
        col,
        material=mats["led_red"],
        mirror_x=True,
        subsurf_levels=1,
        subsurf_render=2,
    )


def _raycast_flank_right(eval_flank: bpy.types.Object, y: float, z: float):
    """Raycasts inward from +X against evaluated Body_Aero_Side_Flank -> (world_pos, world_normal)."""
    inv_m = eval_flank.matrix_world.inverted()
    o_loc = inv_m @ Vector((1.55, y, z))
    d_loc = (inv_m.to_3x3() @ Vector((-1.0, 0.0, 0.0))).normalized()
    hit, loc, norm, _ = eval_flank.ray_cast(o_loc, d_loc, distance=1.2)
    if not hit:
        return Vector((0.885, y, z)), Vector((1.0, 0.0, 0.0))
    w_loc = eval_flank.matrix_world @ loc
    w_norm = (eval_flank.matrix_world.to_3x3().inverted().transposed() @ norm).normalized()
    if w_norm.x < 0.0:
        w_norm = -w_norm
    return w_loc, w_norm


def _build_conformal_side_attachments(collections: dict, mats: dict):
    """
    Builds door-panel attachments conformed strictly via raycast onto evaluated Body_Aero_Side_Flank
    (mirror_x=True -> symmetric L & R with ZERO clipping, ZERO uneven gaps, ZERO stabbing fins!):
      1. Body_Door_Handles_Flush : sleek flush-mounted obsidian/carbon aero door handle hugging exact curve
      2. Aero_Side_Intake_Blade  : sculpted carbon air-intake scoop bezel + recessed dark throat ahead of rear haunch
    """
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    flank_raw = bpy.data.objects.get("Body_Aero_Side_Flank")
    if flank_raw is None:
        return
    flank = flank_raw.evaluated_get(dg)

    # 1. Flush Surface-Conformed Aero Door Handle (Y = 0.14..0.28, Z = 0.655..0.676)
    # Built as a smooth multi-ring pure-quad pill conformed directly to local flank surface & normal!
    nu, nv = 12, 8
    hdl_grid = []
    for i in range(nu):
        tu = i / (nu - 1)
        u_s = 2.0 * tu - 1.0  # -1..+1 along door length
        row = []
        for j in range(nv):
            tv = j / (nv - 1)
            v_s = 2.0 * tv - 1.0  # -1..+1 vertically
            # Rounded capsule perimeter in (u_s, v_s)
            r_cap = math.sqrt(max(0.0, 1.0 - 0.65 * (u_s ** 4)))
            y = 0.215 + 0.068 * u_s
            z = 0.664 + 0.008 * u_s + 0.0115 * v_s * r_cap
            p, n = _raycast_flank_right(flank, y, z)
            # Crown rises cleanly +3.8mm proud at center and seats flush (-1.2mm) around perimeter!
            dome = math.sin(math.pi * tu) * math.sin(math.pi * tv)
            h = lerp(-0.0014, 0.0042, dome ** 0.55)
            row.append(p + n * h)
        hdl_grid.append(row)
    create_quad_grid_object(
        "Body_Door_Handles_Flush",
        hdl_grid,
        collections["body"],
        material=mats["obsidian"],
        outward_hint=Vector((1.0, 0.0, 0.0)),
        mirror_x=True,
        subsurf_levels=2,
        subsurf_render=2,
    )

    # 2. Razor-Crisp Flush Dark-Carbon Side Venturi Intake Bezel + Slim Trailing Aero Lip (Y = 0.56..0.72, Z = 0.27..0.71)
    # Tightly surface-conformed to Body_Aero_Side_Flank: sleek dark satin-black intake throat (+1.8mm flush)
    # framed cleanly by a razor-thin (+8mm) sculpted carbon trailing aero lip — ZERO blobby bump, ZERO clipping!
    nu_s, nv_s = 12, 16
    throat_grid = []
    lip_grid = []
    for i in range(nu_s):
        tu = i / (nu_s - 1)
        row_t = []
        row_l = []
        for j in range(nv_s):
            tv = j / (nv_s - 1)
            z = lerp(0.275, 0.715, tv)
            curve_y = 0.068 * ((tv - 0.45) ** 2) - 0.022 * tv
            # Flush dark intake throat recessed appearance (sits cleanly 0..2.2mm proud, feathered edges -0.8mm)
            y_t = lerp(0.575 + curve_y, 0.695 + curve_y, tu)
            pt, nt = _raycast_flank_right(flank, y_t, z)
            edge_env = (math.sin(math.pi * tu) ** 0.35) * (math.sin(math.pi * tv) ** 0.35)
            row_t.append(pt + nt * lerp(-0.0008, 0.0022, edge_env))

            # Crisp slim vertical carbon trailing lip framing ONLY the rear edge of the intake (38mm wide, +9mm razor crest!)
            y_l = lerp(0.678 + curve_y, 0.718 + curve_y, tu)
            pl, nl = _raycast_flank_right(flank, y_l, z)
            v_env = math.sin(math.pi * tv) ** 0.50
            u_env = math.sin(math.pi * tu) ** 0.55
            row_l.append(pl + nl * lerp(-0.0010, 0.0095 * v_env, u_env))
        throat_grid.append(row_t)
        lip_grid.append(row_l)

    create_quad_grid_object(
        "Aero_Side_Intake_Throat",
        throat_grid,
        collections["aero"],
        material=mats["satin_black"],
        outward_hint=Vector((1.0, -0.2, 0.0)),
        mirror_x=True,
        subsurf_levels=1,
        subsurf_render=2,
    )
    create_quad_grid_object(
        "Aero_Side_Intake_Blade",
        lip_grid,
        collections["aero"],
        material=mats["carbon"],
        outward_hint=Vector((1.0, -0.2, 0.0)),
        mirror_x=True,
        subsurf_levels=1,
        subsurf_render=2,
    )


def build_extra_details(collections: dict, mats: dict):
    _build_bodywork_details(collections["body"], mats)
    _build_cabin_details(collections["cabin"], mats)
    _build_aero_details(collections["aero"], mats)
    if "lights" in collections:
        _build_light_details(collections["lights"], mats)
    _build_conformal_side_attachments(collections, mats)

"""
Multi-Spoke Concave Forged GT3 Wheels, Semi-Slick Wide Tires & Carbon-Ceramic
Brake Assemblies ('05_Wheels_Tires') for the Aether GT-V8 Supercar.
"""

import math
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from mesh_utils import (
    create_bmesh_object,
    create_quad_grid_object,
    ensure_collection,
    lerp,
    smooth_step,
)


def _lathe_quad_grid(profile_xz: list, n_circ: int = 56) -> list:
    """
    Revolves a list of (x_axial, r_radial) points around the X axis to produce
    a 100% pure-quad cyclic Nu x Nv grid in local wheel space (+X = outboard).
    """
    grid = []
    for x_ax, rad in profile_xz:
        row = []
        for j in range(n_circ):
            ang = 2.0 * math.pi * j / n_circ
            row.append(Vector((x_ax, rad * math.cos(ang), rad * math.sin(ang))))
        grid.append(row)
    return grid


def _apply_wheel_transform(obj: bpy.types.Object, pos: Vector, side_sign: float, camber_deg: float):
    """
    Orthonormal transform from local wheel space (+X = outboard) to world space.
    side_sign = +1.0 for Right (+X), -1.0 for Left (-X).
    """
    obj.location = pos
    if side_sign < 0.0:
        # Rotate 180 deg around Z so local +X points toward -X (outboard Left), then apply camber around Y
        eul = Euler((0.0, math.radians(camber_deg), math.pi), "XYZ")
    else:
        eul = Euler((0.0, math.radians(-camber_deg), 0.0), "XYZ")
    obj.rotation_euler = eul


def _build_single_wheel(
    corner: str,
    parent_col: bpy.types.Collection,
    mats: dict,
    pos: Vector,
    side_sign: float,
    r_tire: float,
    r_rim: float,
    width: float,
    camber_deg: float,
    caliper_angle_rad: float,
):
    w_col = ensure_collection(f"Wheel_{corner}", parent=parent_col)
    hw = 0.5 * width

    # 1. Semi-Slick Motorsport Tire (SubD cyclic toroidal quad grid with 3 rain grooves)
    # Profile from inner bead (-hw*0.90, r_rim) -> inner sidewall -> tread with 3 grooves -> outer shoulder -> outer bead
    tread_hw = hw * 0.84
    tire_prof = [
        (-hw * 0.88, r_rim - 0.004),
        (-hw * 0.94, r_rim + 0.014),
        (-hw * 0.99, lerp(r_rim, r_tire, 0.48)),
        (-hw * 0.96, lerp(r_rim, r_tire, 0.84)),
        (-tread_hw, r_tire - 0.008),
        (-tread_hw * 0.65, r_tire - 0.001),
        (-tread_hw * 0.44, r_tire),
        (-tread_hw * 0.39, r_tire - 0.0045),  # Groove 1
        (-tread_hw * 0.34, r_tire),
        (-tread_hw * 0.05, r_tire + 0.001),
        (0.00, r_tire - 0.0045),              # Center groove
        (tread_hw * 0.05, r_tire + 0.001),
        (tread_hw * 0.34, r_tire),
        (tread_hw * 0.39, r_tire - 0.0045),   # Groove 3
        (tread_hw * 0.44, r_tire),
        (tread_hw * 0.68, r_tire - 0.001),
        (tread_hw, r_tire - 0.009),
        (hw * 0.97, lerp(r_rim, r_tire, 0.84)),
        (hw * 1.00, lerp(r_rim, r_tire, 0.46)),
        (hw * 0.95, r_rim + 0.018),           # Rim protector lip
        (hw * 0.91, r_rim + 0.006),
        (hw * 0.88, r_rim - 0.004),
    ]
    tire_grid = _lathe_quad_grid(tire_prof, n_circ=56)
    tire_obj = create_quad_grid_object(
        f"Tire_{corner}",
        tire_grid,
        w_col,
        material=mats["tire"],
        outward_hint=None,
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=2,
        cyclic_u=False,
        cyclic_v=True,
    )
    _apply_wheel_transform(tire_obj, pos, side_sign, camber_deg)

    # 2. Forged Alloy Rim Barrel + Center Bowl (stepped motorsport lip)
    x_lip_out = hw * 0.90
    x_hub_face = hw * 0.38  # Deep 75-85mm concave dish!
    rim_prof = [
        (-hw * 0.88, r_rim + 0.006),
        (-hw * 0.84, r_rim - 0.010),
        (-hw * 0.25, r_rim - 0.016),
        (x_hub_face - 0.035, r_rim - 0.014),
        (x_hub_face + 0.020, r_rim - 0.010),
        (x_lip_out - 0.018, r_rim - 0.004),
        (x_lip_out, r_rim + 0.007),          # Outer machined rim flange
        (x_lip_out + 0.004, r_rim + 0.004),
        (x_lip_out - 0.008, r_rim - 0.012),
        (x_lip_out - 0.022, r_rim - 0.020),  # Outer spoke landing shelf
        (x_hub_face - 0.028, r_rim - 0.024),
        (-hw * 0.82, r_rim - 0.022),
    ]
    rim_barrel_grid = _lathe_quad_grid(rim_prof, n_circ=56)
    barrel_obj = create_quad_grid_object(
        f"Rim_Barrel_{corner}",
        rim_barrel_grid,
        w_col,
        material=mats["rim"],
        outward_hint=None,
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=2,
        cyclic_v=True,
    )
    _apply_wheel_transform(barrel_obj, pos, side_sign, camber_deg)

    # Central Forged Hub Bowl
    hub_prof = [
        (x_hub_face - 0.030, 0.036),
        (x_hub_face + 0.006, 0.044),
        (x_hub_face + 0.012, 0.068),
        (x_hub_face + 0.002, 0.086),
        (x_hub_face - 0.032, 0.082),
        (x_hub_face - 0.038, 0.036),
    ]
    hub_obj = create_quad_grid_object(
        f"Rim_CenterHub_{corner}",
        _lathe_quad_grid(hub_prof, n_circ=40),
        w_col,
        material=mats["rim"],
        outward_hint=None,
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=2,
        cyclic_v=True,
    )
    _apply_wheel_transform(hub_obj, pos, side_sign, camber_deg)

    # 3. 10-Twin-Spoke (20 Sculpted Concave Y-Spokes!) Forged Motorsport Wheel Face
    bm_spokes = bmesh.new()
    n_pairs = 10
    r_in = 0.072
    r_out = r_rim - 0.013
    n_seg = 9

    for p_idx in range(n_pairs):
        base_ang = 2.0 * math.pi * p_idx / n_pairs
        for branch_sign in (-1.0, 1.0):
            # Build each sculpted concave Y-spoke as a clean lofted quad tube (n_seg x 8 cyclic verts)
            ring_verts = []
            for s_i in range(n_seg):
                t = s_i / (n_seg - 1)
                rad = lerp(r_in, r_out, t)
                # Y-fork splits smoothly from narrow twin root (+/-4.5 deg) out to wide outer landing (+/-11.5 deg)!
                ang_off = branch_sign * math.radians(lerp(4.6, 11.8, smooth_step(t)))
                ang = base_ang + ang_off

                # Deep concave S-curve from recessed center hub out to rim barrel lip!
                cx = lerp(x_hub_face + 0.004, x_lip_out - 0.014, t ** 0.72)
                cy = rad * math.cos(ang)
                cz = rad * math.sin(ang)

                # Spoke cross-section tapers neatly toward middle then flares slightly at barrel root
                spoke_half_tang = lerp(0.0078, 0.0056, math.sin(math.pi * 0.75 * t))
                spoke_half_axial = lerp(0.014, 0.0085, t)

                tang_dir = Vector((0.0, -math.sin(ang), math.cos(ang)))
                ring = []
                for c_j in range(8):
                    ca = 2.0 * math.pi * c_j / 8
                    # Chamfered rectangular / octagonal forged beam cross-section
                    dx = spoke_half_axial * math.cos(ca)
                    dt = spoke_half_tang * math.sin(ca)
                    pt = Vector((cx + dx, cy, cz)) + tang_dir * dt
                    ring.append(bm_spokes.verts.new(pt))
                ring_verts.append(ring)

            # Connect longitudinal quads & end caps
            for s_i in range(n_seg - 1):
                for c_j in range(8):
                    cn = (c_j + 1) % 8
                    bm_spokes.faces.new(
                        (
                            ring_verts[s_i][c_j],
                            ring_verts[s_i + 1][c_j],
                            ring_verts[s_i + 1][cn],
                            ring_verts[s_i][cn],
                        )
                    )

    spokes_obj = create_bmesh_object(
        f"Rim_MultiSpokes_{corner}",
        bm_spokes,
        w_col,
        material=mats["rim"],
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=2,
        crease_all_sharp_angle=52.0,
    )
    _apply_wheel_transform(spokes_obj, pos, side_sign, camber_deg)

    # 4. Anodized GT3 Center-Lock Nut (Red on Left FL/RL, Blue on Right FR/RR)
    lock_prof = [
        (x_hub_face + 0.004, 0.016),
        (x_hub_face + 0.028, 0.020),
        (x_hub_face + 0.032, 0.033),
        (x_hub_face + 0.022, 0.038),
        (x_hub_face + 0.004, 0.038),
    ]
    lock_mat = mats["caliper_red"] if side_sign < 0.0 else mats["lock_blue"]
    lock_obj = create_quad_grid_object(
        f"CenterLock_Nut_{corner}",
        _lathe_quad_grid(lock_prof, n_circ=12),  # 12-point splined motorsport locknut!
        w_col,
        material=lock_mat,
        outward_hint=None,
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=2,
        cyclic_v=True,
    )
    _apply_wheel_transform(lock_obj, pos, side_sign, camber_deg)

    # 5. Carbon-Ceramic Brake Rotor & Bell Hat
    r_rotor = r_rim - 0.036
    x_rotor = x_hub_face - 0.052
    rotor_prof = [
        (x_rotor + 0.018, 0.065),
        (x_rotor + 0.018, 0.098),
        (x_rotor + 0.010, 0.105),
        (x_rotor + 0.010, r_rotor),
        (x_rotor - 0.012, r_rotor),
        (x_rotor - 0.012, 0.105),
        (x_rotor + 0.006, 0.096),
        (x_rotor + 0.006, 0.065),
    ]
    rotor_obj = create_quad_grid_object(
        f"Brake_Rotor_{corner}",
        _lathe_quad_grid(rotor_prof, n_circ=48),
        w_col,
        material=mats["rotor"],
        outward_hint=None,
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=2,
        cyclic_v=True,
    )
    _apply_wheel_transform(rotor_obj, pos, side_sign, camber_deg)

    # 6. 6-Piston Monoblock Racing Brake Caliper (curved quad grid hugging rotor arc!)
    # Note: because Left wheels rotate 180 around Z (flipping local +Y -> world -Y),
    # adjust local caliper angle sign so both Left and Right calipers sit on the INBOARD-facing side of the axle!
    local_cal_ang = caliper_angle_rad if side_sign > 0.0 else (math.pi - caliper_angle_rad)
    cal_span = math.radians(58.0)
    cal_grid = []
    # Closed cyclic cross-section around caliper body swept along rotor arc
    for i in range(10):
        u = i / 9
        ang = local_cal_ang + lerp(-0.5 * cal_span, 0.5 * cal_span, u)
        taper = 1.0 - 0.20 * ((2.0 * u - 1.0) ** 4)
        row = []
        for j in range(12):
            ca = 2.0 * math.pi * j / 12
            lx = x_rotor + 0.036 * math.cos(ca) * taper
            lr = (r_rotor - 0.022) + 0.042 * math.sin(ca) * taper
            row.append(Vector((lx, lr * math.cos(ang), lr * math.sin(ang))))
        cal_grid.append(row)

    cal_obj = create_quad_grid_object(
        f"Brake_Caliper_{corner}",
        cal_grid,
        w_col,
        material=mats["caliper_red"],
        outward_hint=None,
        mirror_x=False,
        subsurf_levels=2,
        subsurf_render=2,
        cyclic_v=True,
    )
    _apply_wheel_transform(cal_obj, pos, side_sign, camber_deg)

    # 7. Machined CNC Silver Caliper Bridge Bolts & Rib Fins (stays stationary with Brake_Caliper!)
    bm_cbolts = bmesh.new()
    for b_u in (0.20, 0.50, 0.80):
        ang = local_cal_ang + lerp(-0.46 * cal_span, 0.46 * cal_span, b_u)
        rb = r_rotor - 0.018
        for side_r in (-0.014, 0.014):
            rad_pt = rb + side_r
            bmesh.ops.create_cube(bm_cbolts, size=1.0)
            for v in bm_cbolts.verts[-8:]:
                lx = x_rotor + 0.036 + v.co.x * 0.008
                ly = rad_pt * math.cos(ang) + v.co.y * 0.008
                lz = rad_pt * math.sin(ang) + v.co.z * 0.008
                v.co = Vector((lx, ly, lz))
    cbolt_obj = create_bmesh_object(
        f"Brake_Caliper_Hardware_{corner}",
        bm_cbolts,
        w_col,
        material=mats["cnc_silver"],
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=2,
        crease_all_sharp_angle=45.0,
    )
    _apply_wheel_transform(cbolt_obj, pos, side_sign, camber_deg)

    # 8. 10 Floating Carbon-Ceramic Rotor Hat Titanium Bobbins + 12 Slotted Cooling Channels (rotates with rotor!)
    bm_bob = bmesh.new()
    for k in range(10):
        ang = 2.0 * math.pi * k / 10.0
        rb = 0.102
        bmesh.ops.create_cube(bm_bob, size=1.0)
        for v in bm_bob.verts[-8:]:
            lx = x_rotor + 0.015 + v.co.x * 0.009
            ly = rb * math.cos(ang) + v.co.y * 0.011
            lz = rb * math.sin(ang) + v.co.z * 0.011
            v.co = Vector((lx, ly, lz))
    bob_obj = create_bmesh_object(
        f"Brake_Rotor_Bobbins_{corner}",
        bm_bob,
        w_col,
        material=mats["cnc_silver"],
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=2,
    )
    _apply_wheel_transform(bob_obj, pos, side_sign, camber_deg)

    bm_slots = bmesh.new()
    for k in range(12):
        ang0 = 2.0 * math.pi * k / 12.0
        bmesh.ops.create_cube(bm_slots, size=1.0)
        for v in bm_slots.verts[-8:]:
            tr = v.co.y + 0.5  # 0..1 along swept radial slot
            rad_s = lerp(0.118, r_rotor - 0.012, tr)
            ang_s = ang0 + 0.24 * tr + v.co.z * 0.012
            lx = x_rotor + 0.0105 + v.co.x * 0.002
            v.co = Vector((lx, rad_s * math.cos(ang_s), rad_s * math.sin(ang_s)))
    slots_obj = create_bmesh_object(
        f"Brake_Rotor_Slots_{corner}",
        bm_slots,
        w_col,
        material=mats["satin_black"],
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=1,
    )
    _apply_wheel_transform(slots_obj, pos, side_sign, camber_deg)

    # 9. CNC Billet Rim Valve Stem on outer barrel shelf
    bm_valve = bmesh.new()
    bmesh.ops.create_cube(bm_valve, size=1.0)
    for v in bm_valve.verts:
        rad_v = (r_rim - 0.022) - (v.co.z + 0.5) * 0.022
        lx = x_lip_out - 0.028 + v.co.x * 0.007
        ly = v.co.y * 0.007
        v.co = Vector((lx, ly, rad_v))
    valve_obj = create_bmesh_object(
        f"Rim_ValveStem_{corner}",
        bm_valve,
        w_col,
        material=mats["cnc_silver"],
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=2,
    )
    _apply_wheel_transform(valve_obj, pos, side_sign, camber_deg)

    # 10. Understated OEM Matte Tire Sidewall Lettering ('PILOT SPORT · GT3', zero red stripes!)
    for mat_key, suffix, arc_angles, r_lo_f, r_hi_f, half_deg in [
        ("decal_tire", "Stencil", (0.0, math.pi), 0.28, 0.64, 42.0),
    ]:
        bm_st = bmesh.new()
        uv_layer = bm_st.loops.layers.uv.new("UVMap")
        r_lo = lerp(r_rim, r_tire, r_lo_f)
        r_hi = lerp(r_rim, r_tire, r_hi_f)
        n_arc = 22 if mat_key == "decal_tire" else 12
        half_span = math.radians(half_deg)
        for center_a in arc_angles:
            ring_in = []
            ring_out = []
            for k in range(n_arc):
                ta = k / (n_arc - 1)
                # Traverse clockwise around wheel face so lettering reads cleanly left-to-right across the top!
                a = center_a + lerp(half_span, -half_span, ta)
                x_sw = hw * 0.999 + 0.0018
                ring_in.append(bm_st.verts.new(Vector((x_sw, r_lo * math.cos(a), r_lo * math.sin(a)))))
                ring_out.append(bm_st.verts.new(Vector((x_sw, r_hi * math.cos(a), r_hi * math.sin(a)))))
            for k in range(n_arc - 1):
                u0 = k / (n_arc - 1)
                u1 = (k + 1) / (n_arc - 1)
                f = bm_st.faces.new((ring_in[k], ring_out[k], ring_out[k + 1], ring_in[k + 1]))
                for loop, uv in zip(f.loops, [(u0, 0.0), (u0, 1.0), (u1, 1.0), (u1, 0.0)]):
                    loop[uv_layer].uv = uv
        st_obj = create_bmesh_object(
            f"Tire_Sidewall_{suffix}_{corner}",
            bm_st,
            w_col,
            material=mats[mat_key],
            mirror_x=False,
            subsurf_levels=1,
            subsurf_render=2,
        )
        _apply_wheel_transform(st_obj, pos, side_sign, camber_deg)


def build_wheels_and_tires(col: bpy.types.Collection, mats: dict):
    # Front 305/30 R20 GT3 Racing Slicks (Y = -1.440, R_tire = 0.342, Z_center = 0.340 -> 2mm contact patch!)
    # Calipers mounted trailing behind front axle (angle = +0.25 rad toward +Y)
    _build_single_wheel(
        corner="FL",
        parent_col=col,
        mats=mats,
        pos=Vector((-0.848, -1.440, 0.340)),
        side_sign=-1.0,
        r_tire=0.342,
        r_rim=0.252,
        width=0.305,
        camber_deg=1.8,
        caliper_angle_rad=0.24,
    )
    _build_single_wheel(
        corner="FR",
        parent_col=col,
        mats=mats,
        pos=Vector((0.848, -1.440, 0.340)),
        side_sign=1.0,
        r_tire=0.342,
        r_rim=0.252,
        width=0.305,
        camber_deg=1.8,
        caliper_angle_rad=0.24,
    )

    # Rear 340/30 R21 Widebody GT3 Racing Slicks (Y = +1.300, R_tire = 0.360, Z_center = 0.358)
    # Calipers mounted leading ahead of rear axle (angle = pi - 0.24 rad toward -Y)
    _build_single_wheel(
        corner="RL",
        parent_col=col,
        mats=mats,
        pos=Vector((-0.858, 1.300, 0.358)),
        side_sign=-1.0,
        r_tire=0.360,
        r_rim=0.266,
        width=0.340,
        camber_deg=2.0,
        caliper_angle_rad=math.pi - 0.24,
    )
    _build_single_wheel(
        corner="RR",
        parent_col=col,
        mats=mats,
        pos=Vector((0.858, 1.300, 0.358)),
        side_sign=1.0,
        r_tire=0.360,
        r_rim=0.266,
        width=0.340,
        camber_deg=2.0,
        caliper_angle_rad=math.pi - 0.24,
    )

"""
Restrained Luxury OEM Supercar Emblems & Real Vector Cast-Metal Typography ('branding.py')
for Aether GT-V8 Concept.

Design philosophy (Porsche GT3 RS / Aston Martin Valkyrie / Polestar / Lexus LFA restraint):
  - ZERO door sticker bombing, ZERO windshield visor banners, ZERO wing endplate text walls,
    ZERO stick-figure block fonts!
  - Only 4 subtle, jewel-like factory OEM identifiers conformed flush onto evaluated SubD bodywork:
      1. Front Nose Architectural Monolith Emblem (44mm x 52mm obsidian chamfered shield + split titanium Λ)
      2. Rear Fascia Wide-Tracked Cast-Platinum 'A E T H E R' Wordmark (native beveled vector FONT mesh)
      3. Discreet Front-Fender Cast-Platinum 'V8' Emblem + micro anodized crimson slash (L & R, forward-reading)
      4. Understated Rear Carbon Wing Mainplane Satin-Silver 'A E T H E R' Wordmark
"""

import os
import bmesh
import bpy
from mathutils import Vector

from mesh_utils import create_bmesh_object, lerp

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\HarmonyOS_Sans_SC_Medium.ttf",
    r"C:\Windows\Fonts\HarmonyOS_Sans_SC_Regular.ttf",
    r"C:\Windows\Fonts\bahnschrift.ttf",
    r"C:\Windows\Fonts\segoeui.ttf",
]


def _get_vector_font():
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            return bpy.data.fonts.load(path, check_existing=True)
    return None


def _raycast_target(eval_obj: bpy.types.Object, origin: Vector, direction: Vector, max_dist: float = 2.0):
    """Raycasts in world space against a single evaluated Blender mesh object."""
    inv_m = eval_obj.matrix_world.inverted()
    o_loc = inv_m @ origin
    d_loc = (inv_m.to_3x3() @ direction).normalized()
    hit, loc, norm, _ = eval_obj.ray_cast(o_loc, d_loc, distance=max_dist)
    if not hit:
        return None, None
    w_loc = eval_obj.matrix_world @ loc
    w_norm = (eval_obj.matrix_world.to_3x3().inverted().transposed() @ norm).normalized()
    return w_loc, w_norm


def _build_conformal_font_mesh(
    name: str,
    text: str,
    col: bpy.types.Collection,
    material: bpy.types.Material,
    map_fn,
    font_size: float,
    space_character: float = 1.0,
    depth: float = 0.0026,
    bevel_depth: float = 0.00045,
    embed_depth: float = 0.0007,
) -> bpy.types.Object:
    """
    Generates a true vector beveled typography mesh via Blender's native FONT curve
    engine and conforms every vertex onto curved SubD bodywork using map_fn(u, v) -> (pos, normal).
    """
    curve = bpy.data.curves.new(name=f"{name}_TmpFontCurve", type="FONT")
    curve.body = text
    curve.size = font_size
    curve.space_character = space_character
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.resolution_u = 6
    curve.extrude = depth * 0.5
    curve.bevel_depth = bevel_depth
    curve.bevel_resolution = 1
    curve.fill_mode = "BOTH"

    vfont = _get_vector_font()
    if vfont is not None:
        curve.font = vfont

    tmp_obj = bpy.data.objects.new(f"{name}_TmpFontObj", curve)
    bpy.context.scene.collection.objects.link(tmp_obj)
    bpy.context.view_layer.update()

    dg = bpy.context.evaluated_depsgraph_get()
    eval_tmp = tmp_obj.evaluated_get(dg)
    raw_mesh = bpy.data.meshes.new_from_object(eval_tmp, preserve_all_data_layers=False, depsgraph=dg)

    # Remove temporary font object & curve datablock
    bpy.data.objects.remove(tmp_obj, do_unlink=True)
    bpy.data.curves.remove(curve, do_unlink=True)

    # Process in BMesh: clean duplicate verts, convert clean coplanar tris -> quads, and conform to bodywork!
    bm = bmesh.new()
    bm.from_mesh(raw_mesh)
    bpy.data.meshes.remove(raw_mesh, do_unlink=True)

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)

    # Compute exact local bounding box so lettering sits centered and flush at z_min = -embed_depth
    if len(bm.verts) > 0:
        xs = [v.co.x for v in bm.verts]
        ys = [v.co.y for v in bm.verts]
        zs = [v.co.z for v in bm.verts]
        cx = 0.5 * (min(xs) + max(xs))
        cy = 0.5 * (min(ys) + max(ys))
        z_min = min(zs)
        for v in bm.verts:
            u = v.co.x - cx
            v_coord = v.co.y - cy
            h = (v.co.z - z_min) - embed_depth
            p, n = map_fn(u, v_coord)
            v.co = p + n * h

    # Join coplanar triangles into clean quads where possible (cleaner wireframe & shading)
    bmesh.ops.join_triangles(
        bm,
        faces=bm.faces,
        angle_face_threshold=0.18,
        angle_shape_threshold=0.45,
    )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Smooth-shade bevel sides while keeping flat caps crisp
    for f in bm.faces:
        f.smooth = False

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.data.materials.append(material)
    return obj


def _add_extruded_poly_2d(
    bm: bmesh.types.BMesh,
    pts_2d: list,
    map_fn,
    z_bot: float,
    z_top: float,
    taper_top: float = 0.92,
):
    """Builds a crisp chamfered 3D pure-quad prism from a 4-point convex quad in (u, v) surface space."""
    assert len(pts_2d) == 4
    cu = sum(p[0] for p in pts_2d) * 0.25
    cv = sum(p[1] for p in pts_2d) * 0.25
    b_verts = []
    t_verts = []
    for u, v in pts_2d:
        pb, nb = map_fn(u, v)
        ut = cu + (u - cu) * taper_top
        vt = cv + (v - cv) * taper_top
        pt, nt = map_fn(ut, vt)
        b_verts.append(bm.verts.new(pb + nb * z_bot))
        t_verts.append(bm.verts.new(pt + nt * z_top))

    bm.faces.new((b_verts[0], b_verts[3], b_verts[2], b_verts[1]))
    bm.faces.new((t_verts[0], t_verts[1], t_verts[2], t_verts[3]))
    for k in range(4):
        kn = (k + 1) % 4
        bm.faces.new((b_verts[k], b_verts[kn], t_verts[kn], t_verts[k]))


def _create_uv_quad_grid(
    name: str,
    grid: list,
    col: bpy.types.Collection,
    material: bpy.types.Material,
) -> bpy.types.Object:
    """Creates a strictly 100% pure-quad UV-mapped decal mesh conforming cleanly to a surface."""
    nu = len(grid)
    nv = len(grid[0])
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    vgrid = [[bm.verts.new(grid[i][j]) for j in range(nv)] for i in range(nu)]
    for i in range(nu - 1):
        u0 = i / (nu - 1)
        u1 = (i + 1) / (nu - 1)
        for j in range(nv - 1):
            v0 = j / (nv - 1)
            v1 = (j + 1) / (nv - 1)
            f = bm.faces.new((vgrid[i][j], vgrid[i + 1][j], vgrid[i + 1][j + 1], vgrid[i][j + 1]))
            f.smooth = True
            for loop, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                loop[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.data.materials.append(material)
    sub = obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    sub.boundary_smooth = "PRESERVE_CORNERS"
    return obj


# ==============================================================================
# 1. Front Nose Architectural Jewel Crest (44mm x 52mm Minimalist Monolith)
# ==============================================================================
def _build_front_nose_crest(col: bpy.types.Collection, mats: dict, depsgraph):
    """
    Ultra-minimalist luxury OEM front nose jewel emblem (44mm wide x 52mm tall):
      - Recessed dark-obsidian chamfered pentagon shield base flush with nose ridge
      - Razor-thin brushed platinum-titanium outer bezel ring + architectural split-chevron monolith (Λ)
      - ZERO cartoon wings, ZERO red gem clutter!
    """
    brow_raw = bpy.data.objects.get("Body_Front_Nose_Brow")
    brow = brow_raw.evaluated_get(depsgraph) if brow_raw else None

    def nose_map(u_x: float, v_y: float):
        # Viewed from front-above looking along +Y: +u_x = +X (viewer's right), +v_y = +Y (up toward hood)
        y_base = -2.326 + v_y
        if brow is not None:
            p, n = _raycast_target(brow, Vector((u_x, y_base - 0.16, 0.85)), Vector((0.0, 0.35, -0.94)), max_dist=1.5)
            if p is not None:
                return p, n
        return Vector((u_x, y_base, 0.365 + v_y * 0.34)), Vector((0.0, -0.35, 0.94)).normalized()

    # Refined architectural 8-point shield silhouette (44mm wide x 52mm tall!)
    outer_ring = [
        ( 0.000,  0.025),
        ( 0.017,  0.021),
        ( 0.022,  0.007),
        ( 0.015, -0.014),
        ( 0.000, -0.027),
        (-0.015, -0.014),
        (-0.022,  0.007),
        (-0.017,  0.021),
    ]

    # A) Dark Obsidian Recessed Shield Base (100% pure quads, sits flush -1mm to +2.2mm)
    bm_base = bmesh.new()
    bot_out, top_out, top_in = [], [], []
    for sx, sy in outer_ring:
        po, no = nose_map(sx, sy)
        pi, ni = nose_map(sx * 0.82, sy * 0.82)
        bot_out.append(bm_base.verts.new(po - no * 0.0012))
        top_out.append(bm_base.verts.new(po + no * 0.0020))
        top_in.append(bm_base.verts.new(pi + ni * 0.0022))

    n_r = len(outer_ring)
    for k in range(n_r):
        kn = (k + 1) % n_r
        bm_base.faces.new((bot_out[k], bot_out[kn], top_out[kn], top_out[k]))
        bm_base.faces.new((top_out[k], top_out[kn], top_in[kn], top_in[k]))
    bm_base.faces.new((top_in[0], top_in[1], top_in[2], top_in[7]))
    bm_base.faces.new((top_in[2], top_in[3], top_in[6], top_in[7]))
    bm_base.faces.new((top_in[3], top_in[4], top_in[5], top_in[6]))

    create_bmesh_object(
        "Body_Emblem_Front_Base",
        bm_base,
        col,
        material=mats["obsidian"],
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=2,
        crease_all_sharp_angle=40.0,
    )

    # B) Brushed Platinum-Titanium Outer Hairline Bezel + Minimalist Split-Chevron Monolith (Λ)
    bm_metal = bmesh.new()

    # 1. Hairline metallic outer bevel ring (1.6mm wide, raised +2.8mm)
    b_o, b_i, t_o, t_i = [], [], [], []
    for sx, sy in outer_ring:
        po, no = nose_map(sx * 1.01, sy * 1.01)
        pi, ni = nose_map(sx * 0.87, sy * 0.87)
        b_o.append(bm_metal.verts.new(po + no * 0.0012))
        b_i.append(bm_metal.verts.new(pi + ni * 0.0012))
        t_o.append(bm_metal.verts.new(po + no * 0.0028))
        t_i.append(bm_metal.verts.new(pi + ni * 0.0030))
    for k in range(n_r):
        kn = (k + 1) % n_r
        bm_metal.faces.new((b_o[k], b_o[kn], t_o[kn], t_o[k]))
        bm_metal.faces.new((t_o[k], t_o[kn], t_i[kn], t_i[k]))
        bm_metal.faces.new((t_i[k], t_i[kn], b_i[kn], b_i[k]))
        bm_metal.faces.new((b_i[k], b_i[kn], b_o[kn], b_o[k]))

    # 2. Architectural Split-Chevron Monolith (two razor-sharp symmetrical tapered blades)
    for sx in (-1.0, 1.0):
        # Outer tapered chevron wing-blade (meets at narrow 1.4mm precision gap along centerline!)
        blade_pts = [
            (sx * 0.0011,  0.0155),
            (sx * 0.0128, -0.0095),
            (sx * 0.0076, -0.0135),
            (sx * 0.0011,  0.0055),
        ]
        if sx < 0.0:
            blade_pts = list(reversed(blade_pts))
        _add_extruded_poly_2d(bm_metal, blade_pts, nose_map, z_bot=0.0016, z_top=0.0038, taper_top=0.86)

        # Lower tiny precision horizontal crossbar wedge forming a sleek subtle 'A'
        bar_pts = [
            (sx * 0.0012, -0.0042),
            (sx * 0.0068, -0.0042),
            (sx * 0.0054, -0.0074),
            (sx * 0.0012, -0.0074),
        ]
        if sx < 0.0:
            bar_pts = list(reversed(bar_pts))
        _add_extruded_poly_2d(bm_metal, bar_pts, nose_map, z_bot=0.0016, z_top=0.0035, taper_top=0.88)

    create_bmesh_object(
        "Body_Emblem_Front_Crest",
        bm_metal,
        col,
        material=mats["cnc_silver"],
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=2,
        crease_all_sharp_angle=35.0,
    )


# ==============================================================================
# 2. Rear Tail Fascia Wide-Tracked Cast-Platinum 'A E T H E R' Wordmark
# ==============================================================================
def _build_rear_wordmark(col: bpy.types.Collection, mats: dict, depsgraph):
    """
    True beveled vector OEM wordmark 'A E T H E R' (slim 19mm cap height, wide luxury tracking)
    conformed flush across the rear tail fascia below the crimson lightbar. ZERO red clutter below!
    """
    tail_raw = bpy.data.objects.get("Body_Rear_Tail_Fascia")
    tail = tail_raw.evaluated_get(depsgraph) if tail_raw else None

    def rear_map(u_m: float, v_m: float):
        # Viewed from behind (+Y looking -Y): screen-left is +X, screen-right is -X!
        x = -u_m
        z = 0.606 + v_m
        if tail is not None:
            p, n = _raycast_target(tail, Vector((x, 2.65, z)), Vector((0.0, -1.0, 0.0)), max_dist=1.0)
            if p is not None:
                return p, n
        return Vector((x, 2.256, z)), Vector((0.0, 1.0, 0.0))

    _build_conformal_font_mesh(
        name="Body_Emblem_Rear_Wordmark",
        text="AETHER",
        col=col,
        material=mats["cnc_silver"],
        map_fn=rear_map,
        font_size=0.027,
        space_character=2.25,
        depth=0.0028,
        bevel_depth=0.00045,
        embed_depth=0.0008,
    )


# ==============================================================================
# 3. Discreet OEM Front-Fender Cast-Platinum 'V8' Emblem (+ Micro Crimson Slash)
# ==============================================================================
def _build_fender_side_badges(col: bpy.types.Collection, mats: dict, depsgraph):
    """
    Minimalist luxury OEM cast-platinum 'V8' emblem (14mm tall) + one whisper-thin 2.2mm slanted
    crimson micro-slash behind each front wheel arch, oriented forward left-to-right on BOTH sides!
    """
    flank_raw = bpy.data.objects.get("Body_Aero_Side_Flank")
    flank = flank_raw.evaluated_get(depsgraph) if flank_raw else None
    if flank is None:
        return

    for side_tag, sx in [("L", -1.0), ("R", 1.0)]:
        # Viewed from Left (-X looking +X): screen-right is -Y (u_to_y = -1).
        # Viewed from Right (+X looking -X): screen-right is +Y (u_to_y = +1).
        y_center = -0.825
        z_center = 0.648
        u_to_y = -1.0 if sx < 0.0 else 1.0

        def fender_map(u_m: float, v_m: float):
            y = y_center + u_m * u_to_y
            z = z_center + v_m
            p, n = _raycast_target(flank, Vector((sx * 1.45, y, z)), Vector((-sx, 0.0, 0.0)), max_dist=1.0)
            if p is not None:
                return p, n
            return Vector((sx * 0.915, y, z)), Vector((sx, 0.0, 0.0))

        _build_conformal_font_mesh(
            name=f"Body_Badge_Fender_V8_{side_tag}",
            text="V8",
            col=col,
            material=mats["cnc_silver"],
            map_fn=fender_map,
            font_size=0.020,
            space_character=1.12,
            depth=0.0022,
            bevel_depth=0.00035,
            embed_depth=0.0006,
        )

        # Single refined 2.2mm x 13mm forward-slanted anodized crimson micro-accent slash beside 'V8'
        bm_slash = bmesh.new()
        slash_pts = [
            (0.0185, -0.0068),
            (0.0212, -0.0068),
            (0.0252,  0.0068),
            (0.0225,  0.0068),
        ]
        _add_extruded_poly_2d(bm_slash, slash_pts, fender_map, z_bot=-0.0006, z_top=0.0021, taper_top=0.88)
        create_bmesh_object(
            f"Body_Badge_Fender_Accent_{side_tag}",
            bm_slash,
            col,
            material=mats["racing_red"],
            mirror_x=False,
            subsurf_levels=1,
            subsurf_render=1,
            crease_all_sharp_angle=40.0,
        )


# ==============================================================================
# 4. Understated Rear Carbon Wing Mainplane Satin-Silver Wordmark
# ==============================================================================
def _build_wing_mainplane_wordmark(col: bpy.types.Collection, mats: dict, depsgraph):
    """Restrained satin-silver 'A E T H E R' hugging the upper exposed-carbon rear wing mainplane."""
    wing_raw = bpy.data.objects.get("Aero_Rear_Wing_Mainplane")
    wing = wing_raw.evaluated_get(depsgraph) if wing_raw else None
    if wing is None:
        return

    nu, nv = 24, 6
    grid = []
    # Viewed from rear/above looking forward (-Y): screen-left is +X (u=0), screen-right is -X (u=1)
    for i in range(nu):
        tu = i / (nu - 1)
        x = lerp(0.72, -0.72, tu)
        u_abs = abs(x) / 0.960
        sweep_y = 2.145 + 0.068 * (u_abs ** 1.75)
        chord = lerp(0.295, 0.250, u_abs ** 1.3)
        row = []
        for j in range(nv):
            tv = j / (nv - 1)
            y = sweep_y + lerp(0.40 * chord, -0.32 * chord, tv)
            p, n = _raycast_target(wing, Vector((x, y, 1.55)), Vector((0.0, 0.0, -1.0)), max_dist=0.8)
            if p is not None:
                row.append(p + n * 0.0020)
            else:
                row.append(Vector((x, y, 1.145)))
        grid.append(row)
    _create_uv_quad_grid("Aero_Rear_Wing_Decal", grid, col, mats["decal_wing"])


def build_branding_and_typography(collections: dict, mats: dict):
    """Entry point called after all primary car geometry is built and depsgraph is updated."""
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()

    _build_front_nose_crest(collections["body"], mats, depsgraph)
    _build_rear_wordmark(collections["body"], mats, depsgraph)
    _build_fender_side_badges(collections["body"], mats, depsgraph)
    _build_wing_mainplane_wordmark(collections["aero"], mats, depsgraph)

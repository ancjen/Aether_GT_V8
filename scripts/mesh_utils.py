"""
Clean Subdivision Surface Quad-Mesh Utilities for Blender 5.3.
Provides:
- Collection hierarchy creation
- Pure-quad structured grid -> bmesh -> Object conversion with automatic outward normal check
- Edge crease assignment via Blender 4+/5+ 'crease_edge' float attribute
- Folded automotive panel flanges (preserving 100% quad grid topology!)
- Live Mirror + Subdivision Surface modifier setup
"""

import math
import bpy
import bmesh
from mathutils import Vector


def ensure_collection(name: str, parent=None) -> bpy.types.Collection:
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
    target_parent = parent if parent is not None else bpy.context.scene.collection
    if col.name not in target_parent.children:
        target_parent.children.link(col)
    return col


def link_exclusively(obj: bpy.types.Object, col: bpy.types.Collection):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def smooth_step(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def smoother_step(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_vec(a: Vector, b: Vector, t: float) -> Vector:
    return a + (b - a) * t


def catmull_rom_1d(pts: list, t: float) -> float:
    """Smooth piecewise Catmull-Rom interpolation over list of (x_param, val) pairs."""
    if t <= pts[0][0]:
        return pts[0][1]
    if t >= pts[-1][0]:
        return pts[-1][1]
    n = len(pts)
    idx = 0
    for k in range(n - 1):
        if pts[k][0] <= t <= pts[k + 1][0]:
            idx = k
            break
    x0, y0 = pts[max(0, idx - 1)]
    x1, y1 = pts[idx]
    x2, y2 = pts[idx + 1]
    x3, y3 = pts[min(n - 1, idx + 2)]

    h = max(1e-6, x2 - x1)
    u = (t - x1) / h

    m1 = (y2 - y0) / max(1e-6, x2 - x0) * h
    m2 = (y3 - y1) / max(1e-6, x3 - x1) * h

    u2 = u * u
    u3 = u2 * u
    h00 = 2 * u3 - 3 * u2 + 1
    h10 = u3 - 2 * u2 + u
    h01 = -2 * u3 + 3 * u2
    h11 = u3 - u2
    return h00 * y1 + h10 * m1 + h01 * y2 + h11 * m2


def _grid_normals(grid: list) -> list:
    """Compute approximate unit surface normals at every (i, j) of a Nu x Nv Vector grid."""
    nu = len(grid)
    nv = len(grid[0])
    norms = [[Vector((0.0, 0.0, 1.0)) for _ in range(nv)] for _ in range(nu)]
    for i in range(nu):
        i0 = max(0, i - 1)
        i1 = min(nu - 1, i + 1)
        for j in range(nv):
            j0 = max(0, j - 1)
            j1 = min(nv - 1, j + 1)
            du = grid[i1][j] - grid[i0][j]
            dv = grid[i][j1] - grid[i][j0]
            n = du.cross(dv)
            if n.length > 1e-8:
                n.normalize()
            else:
                n = Vector((0.0, 0.0, 1.0))
            norms[i][j] = n
    return norms


def orient_normals_toward(norms: list, hint: Vector) -> list:
    acc = Vector((0.0, 0.0, 0.0))
    for row in norms:
        for n in row:
            acc += n
    if acc.dot(hint) < 0.0:
        return [[(-n) for n in row] for row in norms]
    return norms


def add_grid_flanges(
    grid: list,
    outward_hint: Vector,
    u_start_depth: float = 0.0,
    u_end_depth: float = 0.0,
    v_start_depth: float = 0.0,
    v_end_depth: float = 0.0,
    bevel_frac: float = 0.16,
) -> list:
    """
    Folds selected outer edges of a structured Vector grid inward along -normal
    with a tight bevel support loop so Catmull-Clark SubD produces crisp automotive
    panel shutlines while keeping 100% pure rectangular quad-grid topology!
    """
    g = [[p.copy() for p in row] for row in grid]

    if u_start_depth > 0.0:
        norms = orient_normals_toward(_grid_normals(g), outward_hint)
        bevel_row = [lerp_vec(g[0][j], g[1][j], bevel_frac) for j in range(len(g[0]))]
        flange_row = [
            g[0][j] - norms[0][j] * u_start_depth for j in range(len(g[0]))
        ]
        g = [flange_row, g[0], bevel_row] + g[1:]

    if u_end_depth > 0.0:
        norms = orient_normals_toward(_grid_normals(g), outward_hint)
        bevel_row = [lerp_vec(g[-1][j], g[-2][j], bevel_frac) for j in range(len(g[0]))]
        flange_row = [
            g[-1][j] - norms[-1][j] * u_end_depth for j in range(len(g[0]))
        ]
        g = g[:-1] + [bevel_row, g[-1], flange_row]

    if v_start_depth > 0.0:
        norms = orient_normals_toward(_grid_normals(g), outward_hint)
        new_g = []
        for i, row in enumerate(g):
            bevel_pt = lerp_vec(row[0], row[1], bevel_frac)
            flange_pt = row[0] - norms[i][0] * v_start_depth
            new_g.append([flange_pt, row[0], bevel_pt] + row[1:])
        g = new_g

    if v_end_depth > 0.0:
        norms = orient_normals_toward(_grid_normals(g), outward_hint)
        new_g = []
        for i, row in enumerate(g):
            bevel_pt = lerp_vec(row[-1], row[-2], bevel_frac)
            flange_pt = row[-1] - norms[i][-1] * v_end_depth
            new_g.append(row[:-1] + [bevel_pt, row[-1], flange_pt])
        g = new_g

    return g


def create_quad_grid_object(
    name: str,
    grid: list,
    collection: bpy.types.Collection,
    material: bpy.types.Material = None,
    outward_hint: Vector = Vector((0.0, 0.0, 1.0)),
    mirror_x: bool = True,
    subsurf_levels: int = 2,
    subsurf_render: int = 3,
    cyclic_u: bool = False,
    cyclic_v: bool = False,
    crease_u_rows: dict = None,
    crease_v_cols: dict = None,
    solidify_thickness: float = 0.0,
) -> bpy.types.Object:
    """Builds a 100% pure-quad mesh object with live Mirror & Subdivision Surface modifiers."""
    nu = len(grid)
    nv = len(grid[0])

    bm = bmesh.new()
    verts = [[None] * nv for _ in range(nu)]
    for i in range(nu):
        for j in range(nv):
            p = grid[i][j]
            if mirror_x and abs(p.x) < 1e-4:
                p = Vector((0.0, p.y, p.z))
            verts[i][j] = bm.verts.new(p)

    bm.verts.ensure_lookup_table()

    i_max = nu if cyclic_u else nu - 1
    j_max = nv if cyclic_v else nv - 1

    for i in range(i_max):
        inext = (i + 1) % nu
        for j in range(j_max):
            jnext = (j + 1) % nv
            v00 = verts[i][j]
            v10 = verts[inext][j]
            v11 = verts[inext][jnext]
            v01 = verts[i][jnext]
            if len({v00, v10, v11, v01}) == 4:
                bm.faces.new((v00, v10, v11, v01))

    bm.faces.ensure_lookup_table()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    if outward_hint is not None and len(bm.faces) > 0:
        avg_n = Vector((0.0, 0.0, 0.0))
        for f in bm.faces:
            avg_n += f.normal
        if avg_n.dot(outward_hint) < 0.0:
            for f in bm.faces:
                f.normal_flip()

    if crease_u_rows or crease_v_cols:
        bm.edges.ensure_lookup_table()
        cl = bm.edges.layers.float.get("crease_edge") or bm.edges.layers.float.new("crease_edge")
        if crease_u_rows:
            for r_idx, val in crease_u_rows.items():
                ii = r_idx % nu
                for j in range(j_max):
                    jn = (j + 1) % nv
                    e = bm.edges.get((verts[ii][j], verts[ii][jn]))
                    if e is not None:
                        e[cl] = val
        if crease_v_cols:
            for c_idx, val in crease_v_cols.items():
                jj = c_idx % nv
                for i in range(i_max):
                    inext = (i + 1) % nu
                    e = bm.edges.get((verts[i][jj], verts[inext][jj]))
                    if e is not None:
                        e[cl] = val

    for f in bm.faces:
        f.smooth = True

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    link_exclusively(obj, collection)

    if material is not None:
        obj.data.materials.append(material)

    if mirror_x:
        mir = obj.modifiers.new(name="Mirror_X", type="MIRROR")
        mir.use_axis[0] = True
        mir.use_clip = True
        mir.use_mirror_merge = True
        mir.merge_threshold = 0.0012

    if solidify_thickness != 0.0:
        sol = obj.modifiers.new(name="Panel_Thickness", type="SOLIDIFY")
        sol.thickness = solidify_thickness
        sol.offset = -1.0
        sol.use_even_offset = True
        sol.use_rim = True

    if subsurf_levels > 0:
        sub = obj.modifiers.new(name="Subdivision", type="SUBSURF")
        sub.levels = subsurf_levels
        sub.render_levels = subsurf_render
        sub.uv_smooth = "PRESERVE_BOUNDARIES"
        sub.boundary_smooth = "ALL"

    return obj


def create_bmesh_object(
    name: str,
    bm: bmesh.types.BMesh,
    collection: bpy.types.Collection,
    material: bpy.types.Material = None,
    mirror_x: bool = False,
    subsurf_levels: int = 2,
    subsurf_render: int = 3,
    crease_all_sharp_angle: float = None,
) -> bpy.types.Object:
    bm.faces.ensure_lookup_table()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    if crease_all_sharp_angle is not None:
        bm.edges.ensure_lookup_table()
        cl = bm.edges.layers.float.get("crease_edge") or bm.edges.layers.float.new("crease_edge")
        cos_thresh = math.cos(math.radians(crease_all_sharp_angle))
        for e in bm.edges:
            if len(e.link_faces) == 2:
                n0, n1 = e.link_faces[0].normal, e.link_faces[1].normal
                if n0.dot(n1) < cos_thresh:
                    e[cl] = 0.65

    for f in bm.faces:
        f.smooth = True

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    link_exclusively(obj, collection)

    if material is not None:
        obj.data.materials.append(material)

    if mirror_x:
        mir = obj.modifiers.new(name="Mirror_X", type="MIRROR")
        mir.use_axis[0] = True
        mir.use_clip = True
        mir.use_mirror_merge = True
        mir.merge_threshold = 0.001

    if subsurf_levels > 0:
        sub = obj.modifiers.new(name="Subdivision", type="SUBSURF")
        sub.levels = subsurf_levels
        sub.render_levels = subsurf_render

    return obj

"""
Modular 3D Architectural & Cinematic Environments v3.2 for Aether GT-V8 Director's Cut.
Enriched architectural geometry + physically accurate PBR materials (zero plastic-gloss roads,
authentic board-formed concrete, warm Japanese cedar accents, hexagonal GT3 garage canopy,
parallel Tokyo C1 overpass + distant Tokyo lattice tower, coastal harbor lights & bridge cable anchors).

All 4 worlds strictly preserve verified camera clearances across all 21 bars (B00-B20):
  1. Env_01_PitHangar             (B00-B04, B12, B20): Le Mans / GT3 Wind-Tunnel & Hex-Light Pit Hangar
  2. Env_02_Wangan_Expressway     (B05-B11):           Rainy Cyberpunk Tokyo Wangan C1 Night Viaduct
  3. Env_03_Architectural_Pavilion(B13-B14):           Sunlit Tadao Ando Concrete + Cedar + Mirror Pools Museum
  4. Env_04_Sunset_Bridge         (B15-B19):           Golden-Hour -> Electric-Twilight Coastal Cable-Stayed Bridge
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


# =============================================================================
# 1. Material & Collection Utilities (Physically Grounded Cycles + glTF 2.0 PBR)
# =============================================================================
def get_or_create_collection(name: str, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        if parent is None:
            bpy.context.scene.collection.children.link(col)
        else:
            parent.children.link(col)
    return col


def make_env_mat(
    name: str,
    base_color=(0.1, 0.1, 0.1, 1.0),
    metallic=0.0,
    roughness=0.5,
    coat=0.0,
    coat_rough=0.1,
    emission=None,
    emission_strength=0.0,
    alpha=1.0,
):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if alpha < 0.999:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    return mat


def build_env_materials() -> dict:
    return {
        # --- World 1: GT3 Pit & Wind-Tunnel Hangar (Authentic Matte Concrete + Satin Epoxy + Gunmetal Steel) ---
        "hangar_floor": make_env_mat("Mat_Env_Hangar_EpoxyFloor", (0.032, 0.036, 0.044, 1.0), 0.04, 0.28, coat=0.48, coat_rough=0.12),
        "hangar_concrete": make_env_mat("Mat_Env_Hangar_Concrete", (0.072, 0.078, 0.088, 1.0), 0.0, 0.80),
        "hangar_steel": make_env_mat("Mat_Env_Hangar_Steel", (0.062, 0.068, 0.080, 1.0), 0.86, 0.36),
        "hangar_chrome": make_env_mat("Mat_Env_Hangar_BrushedSteel", (0.44, 0.47, 0.52, 1.0), 0.95, 0.28),
        "hangar_glass": make_env_mat("Mat_Env_Hangar_BoothGlass", (0.05, 0.09, 0.14, 1.0), 0.05, 0.06, coat=1.0, coat_rough=0.02, alpha=0.38),
        "pit_red": make_env_mat("Mat_Env_PitCabinet_Red", (0.50, 0.025, 0.04, 1.0), 0.35, 0.30, coat=0.45),
        "pit_rubber": make_env_mat("Mat_Env_PitTire_Rubber", (0.016, 0.017, 0.019, 1.0), 0.0, 0.84),
        "safety_amber": make_env_mat("Mat_Env_Safety_Amber", (0.82, 0.54, 0.04, 1.0), 0.0, 0.48),
        "lane_white": make_env_mat("Mat_Env_Lane_White", (0.76, 0.78, 0.82, 1.0), 0.0, 0.52),
        "led_ice": make_env_mat("Mat_Env_LED_IceWhite", (0.92, 0.96, 1.0, 1.0), 0.0, 0.15, emission=(0.86, 0.94, 1.0, 1.0), emission_strength=6.2),
        "led_cyan": make_env_mat("Mat_Env_LED_IceCyan", (0.10, 0.78, 1.0, 1.0), 0.0, 0.15, emission=(0.08, 0.76, 1.0, 1.0), emission_strength=5.4),
        "led_amber": make_env_mat("Mat_Env_LED_WarmAmber", (1.0, 0.58, 0.12, 1.0), 0.0, 0.18, emission=(1.0, 0.52, 0.08, 1.0), emission_strength=5.8),
        "led_crimson": make_env_mat("Mat_Env_LED_Crimson", (1.0, 0.08, 0.16, 1.0), 0.0, 0.18, emission=(1.0, 0.06, 0.14, 1.0), emission_strength=6.8),
        "led_magenta": make_env_mat("Mat_Env_LED_Magenta", (1.0, 0.10, 0.65, 1.0), 0.0, 0.18, emission=(1.0, 0.08, 0.60, 1.0), emission_strength=6.2),
        "hangar_telemetry": make_env_mat("Mat_Env_Hangar_TelemetryScreen", (0.08, 0.16, 0.24, 1.0), 0.0, 0.15, emission=(0.12, 0.72, 1.0, 1.0), emission_strength=2.2),

        # --- World 2: Cyberpunk Tokyo Wangan C1 Expressway (Deep Rain-Slick Obsidian Asphalt + Precast Concrete) ---
        "asphalt_wet": make_env_mat("Mat_Env_Asphalt_Wet", (0.012, 0.014, 0.019, 1.0), 0.04, 0.17, coat=0.85, coat_rough=0.05),
        "jersey_concrete": make_env_mat("Mat_Env_Wangan_Concrete", (0.10, 0.108, 0.120, 1.0), 0.0, 0.84),
        "noise_glass": make_env_mat("Mat_Env_Wangan_NoiseGlass", (0.06, 0.14, 0.24, 1.0), 0.08, 0.06, alpha=0.22),
        "wangan_green": make_env_mat("Mat_Env_Wangan_SignGreen", (0.014, 0.30, 0.15, 1.0), 0.05, 0.28, emission=(0.01, 0.24, 0.12, 1.0), emission_strength=1.5),
        "wangan_etc": make_env_mat("Mat_Env_Wangan_SignETC", (0.04, 0.04, 0.05, 1.0), 0.15, 0.24, emission=(1.0, 0.58, 0.08, 1.0), emission_strength=2.2),
        "wangan_neon_sign": make_env_mat("Mat_Env_Wangan_NeonKanji", (0.08, 0.12, 0.18, 1.0), 0.05, 0.20, emission=(0.15, 0.82, 1.0, 1.0), emission_strength=2.4),
        "tower_dark": make_env_mat("Mat_Env_Tokyo_TowerBody", (0.018, 0.024, 0.038, 1.0), 0.38, 0.42),
        "tower_win_warm": make_env_mat("Mat_Env_Tokyo_WinWarm", (1.0, 0.78, 0.48, 1.0), 0.0, 0.22, emission=(1.0, 0.74, 0.38, 1.0), emission_strength=3.6),
        "tower_win_cool": make_env_mat("Mat_Env_Tokyo_WinCool", (0.65, 0.86, 1.0, 1.0), 0.0, 0.22, emission=(0.52, 0.82, 1.0, 1.0), emission_strength=3.4),
        "tokyo_tower_red": make_env_mat("Mat_Env_Tokyo_LatticeRed", (0.55, 0.04, 0.03, 1.0), 0.35, 0.38, emission=(0.72, 0.06, 0.04, 1.0), emission_strength=1.7),

        # --- World 3: Sunlit Tadao Ando Architectural Pavilion (Veined Travertine + Board Concrete + Warm Cedar!) ---
        "travertine": make_env_mat("Mat_Env_Travertine_Light", (0.76, 0.72, 0.65, 1.0), 0.0, 0.46),
        "travertine_seam": make_env_mat("Mat_Env_Travertine_Seam", (0.26, 0.24, 0.21, 1.0), 0.0, 0.72),
        "ando_concrete": make_env_mat("Mat_Env_Ando_Concrete", (0.66, 0.67, 0.68, 1.0), 0.0, 0.72),
        "warm_cedar": make_env_mat("Mat_Env_Warm_Cedar", (0.34, 0.18, 0.085, 1.0), 0.0, 0.58),
        "ando_bronze": make_env_mat("Mat_Env_Ando_DarkBronze", (0.14, 0.115, 0.095, 1.0), 0.88, 0.30),
        "mirror_water": make_env_mat("Mat_Env_Mirror_Water", (0.08, 0.22, 0.26, 1.0), 0.12, 0.04, coat=1.0, coat_rough=0.015),
        "sunlit_slit": make_env_mat("Mat_Env_Sunlit_Alabaster", (1.0, 0.96, 0.88, 1.0), 0.0, 0.20, emission=(1.0, 0.94, 0.84, 1.0), emission_strength=2.2),
        "cypress_foliage": make_env_mat("Mat_Env_Cypress_Olive", (0.065, 0.145, 0.072, 1.0), 0.0, 0.82),
        "kyoto_hill": make_env_mat("Mat_Env_Kyoto_Hills", (0.20, 0.28, 0.26, 1.0), 0.0, 0.92),

        # --- World 4: Golden-Hour -> Electric-Twilight Coastal Cable-Stayed Bridge (TRUE MATTE DARK TARMAC!) ---
        "bridge_asphalt": make_env_mat("Mat_Env_Bridge_Asphalt", (0.036, 0.038, 0.044, 1.0), 0.0, 0.82),
        "bridge_pylon": make_env_mat("Mat_Env_Bridge_Pylon", (0.58, 0.59, 0.62, 1.0), 0.0, 0.70),
        "bridge_steel": make_env_mat("Mat_Env_Bridge_Steel", (0.32, 0.35, 0.40, 1.0), 0.88, 0.30),
        "bridge_cable": make_env_mat("Mat_Env_Bridge_Cable", (0.76, 0.78, 0.82, 1.0), 0.94, 0.22),
        "bridge_tower_led": make_env_mat("Mat_Env_Bridge_TowerLED", (1.0, 0.68, 0.26, 1.0), 0.0, 0.2, emission=(1.0, 0.62, 0.20, 1.0), emission_strength=4.8),
        "ocean_water": make_env_mat("Mat_Env_Ocean_Water", (0.025, 0.065, 0.115, 1.0), 0.12, 0.12, coat=0.9, coat_rough=0.06),
        "coastal_mountain": make_env_mat("Mat_Env_Coastal_Mountain", (0.26, 0.16, 0.17, 1.0), 0.0, 0.94),
        "sunset_sun": make_env_mat("Mat_Env_Sunset_SunDisc", (1.0, 0.74, 0.34, 1.0), 0.0, 0.1, emission=(1.0, 0.66, 0.24, 1.0), emission_strength=10.0),
        "harbor_light": make_env_mat("Mat_Env_Harbor_Lights", (1.0, 0.78, 0.42, 1.0), 0.0, 0.2, emission=(1.0, 0.72, 0.32, 1.0), emission_strength=6.0),
    }


# =============================================================================
# 2. Fast Watertight BMesh Geometry Helpers (With Clean Box-Projected UVs!)
# =============================================================================
def assign_world_box_uvs(bm, uv_scale=0.25):
    """Generates clean world-space tri-planar box UVs so tiled architectural PBR textures never stretch."""
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * uv_scale, co.y * uv_scale
            elif ax >= ay and ax >= az:
                u, v = co.y * uv_scale, co.z * uv_scale
            else:
                u, v = co.x * uv_scale, co.z * uv_scale
            loop[uv_layer].uv = (u, v)


class BatchMeshBuilder:
    def __init__(self, prefix: str, collection, parent_obj=None):
        self.prefix = prefix
        self.collection = collection
        self.parent_obj = parent_obj
        self._bms = {}   # mat_key -> (bmesh, material, uv_scale)

    def _get_bm(self, mat_key: str, mat, uv_scale=0.25):
        if mat_key not in self._bms:
            self._bms[mat_key] = (bmesh.new(), mat, uv_scale)
        return self._bms[mat_key][0]

    def add_box(self, mat_key: str, mat, center, size, rot_euler=(0.0, 0.0, 0.0), uv_scale=0.25):
        bm = self._get_bm(mat_key, mat, uv_scale)
        sx, sy, sz = size
        m_scale = Matrix.Diagonal((sx, sy, sz, 1.0))
        m_rot = Matrix.Identity(4)
        if any(abs(a) > 1e-6 for a in rot_euler):
            m_rot = (
                Matrix.Rotation(rot_euler[2], 4, "Z")
                @ Matrix.Rotation(rot_euler[1], 4, "Y")
                @ Matrix.Rotation(rot_euler[0], 4, "X")
            )
        m_loc = Matrix.Translation(Vector(center))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m_loc @ m_rot @ m_scale)

    def add_uv_panel(self, mat_key: str, mat, center, width_x, height_z, y_thick=0.06, facing_neg_y=True):
        """Creates a dedicated signboard panel with exact [0..1] front/back UVs for crisp graphics."""
        bm = self._get_bm(mat_key, mat, uv_scale=0.0)
        uv_layer = bm.loops.layers.uv.verify()
        cx, cy, cz = center
        hw, hh, ht = width_x * 0.5, height_z * 0.5, y_thick * 0.5
        # Front face (facing -Y) and back face (facing +Y) both mapped cleanly 0..1!
        for sy_face, flip in [(-ht, False), (ht, True)]:
            v0 = bm.verts.new((cx - hw, cy + sy_face, cz - hh))
            v1 = bm.verts.new((cx + hw, cy + sy_face, cz - hh))
            v2 = bm.verts.new((cx + hw, cy + sy_face, cz + hh))
            v3 = bm.verts.new((cx - hw, cy + sy_face, cz + hh))
            f = bm.faces.new((v0, v1, v2, v3) if not flip else (v1, v0, v3, v2))
            uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    def add_uv_panel_x(self, mat_key: str, mat, center, width_y, height_z, x_thick=0.06):
        """Creates a signboard panel facing ±X (facing straight toward the highway) with exact [0..1] UVs."""
        bm = self._get_bm(mat_key, mat, uv_scale=0.0)
        uv_layer = bm.loops.layers.uv.verify()
        cx, cy, cz = center
        hw, hh, ht = width_y * 0.5, height_z * 0.5, x_thick * 0.5
        for sx_face, flip in [(-ht, False), (ht, True)]:
            v0 = bm.verts.new((cx + sx_face, cy - hw, cz - hh))
            v1 = bm.verts.new((cx + sx_face, cy + hw, cz - hh))
            v2 = bm.verts.new((cx + sx_face, cy + hw, cz + hh))
            v3 = bm.verts.new((cx + sx_face, cy - hw, cz + hh))
            f = bm.faces.new((v0, v1, v2, v3) if not flip else (v1, v0, v3, v2))
            for loop, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
                loop[uv_layer].uv = uv

    def add_beam(self, mat_key: str, mat, p0, p1, radius_x, radius_y=None):
        if radius_y is None:
            radius_y = radius_x
        v0 = Vector(p0)
        v1 = Vector(p1)
        delta = v1 - v0
        length = delta.length
        if length < 1e-5:
            return
        mid = (v0 + v1) * 0.5
        z_axis = delta.normalized()
        up = Vector((0, 0, 1)) if abs(z_axis.z) < 0.98 else Vector((1, 0, 0))
        x_axis = up.cross(z_axis).normalized()
        y_axis = z_axis.cross(x_axis).normalized()
        rot_m = Matrix((
            (x_axis.x, y_axis.x, z_axis.x, 0.0),
            (x_axis.y, y_axis.y, z_axis.y, 0.0),
            (x_axis.z, y_axis.z, z_axis.z, 0.0),
            (0.0, 0.0, 0.0, 1.0),
        ))
        scale_m = Matrix.Diagonal((radius_x * 2.0, radius_y * 2.0, length, 1.0))
        bm = self._get_bm(mat_key, mat)
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(mid) @ rot_m @ scale_m)

    def add_cylinder(self, mat_key: str, mat, center, radius, depth, segments=16, rot_euler=(0.0, 0.0, 0.0)):
        bm = self._get_bm(mat_key, mat)
        m_rot = Matrix.Identity(4)
        if any(abs(a) > 1e-6 for a in rot_euler):
            m_rot = (
                Matrix.Rotation(rot_euler[2], 4, "Z")
                @ Matrix.Rotation(rot_euler[1], 4, "Y")
                @ Matrix.Rotation(rot_euler[0], 4, "X")
            )
        m_loc = Matrix.Translation(Vector(center))
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segments,
            radius1=radius, radius2=radius, depth=depth, matrix=m_loc @ m_rot,
        )

    def add_hex_ring(self, mat_key: str, mat, center, radius, tube_r=0.032):
        cx, cy, cz = center
        pts = [
            Vector((cx + radius * math.cos(math.radians(60 * k + 30)),
                    cy + radius * math.sin(math.radians(60 * k + 30)), cz))
            for k in range(6)
        ]
        for k in range(6):
            self.add_beam(mat_key, mat, pts[k], pts[(k + 1) % 6], tube_r, tube_r * 0.75)

    def add_curved_wall(self, mat_key: str, mat, center_xy, radius, height, ang_start, ang_end, thickness=0.45, segs=24, z_base=0.0):
        bm = self._get_bm(mat_key, mat, uv_scale=0.18)
        cx, cy = center_xy
        r_in = radius - thickness * 0.5
        r_out = radius + thickness * 0.5
        rings = []
        for i in range(segs + 1):
            a = ang_start + (ang_end - ang_start) * (i / segs)
            ca, sa = math.cos(a), math.sin(a)
            v0 = bm.verts.new((cx + r_in * ca, cy + r_in * sa, z_base))
            v1 = bm.verts.new((cx + r_out * ca, cy + r_out * sa, z_base))
            v2 = bm.verts.new((cx + r_out * ca, cy + r_out * sa, z_base + height))
            v3 = bm.verts.new((cx + r_in * ca, cy + r_in * sa, z_base + height))
            rings.append((v0, v1, v2, v3))
        for i in range(segs):
            a0, a1, a2, a3 = rings[i]
            b0, b1, b2, b3 = rings[i + 1]
            bm.faces.new((a0, b0, b3, a3))
            bm.faces.new((a1, a2, b2, b1))
            bm.faces.new((a3, b3, b2, a2))
            bm.faces.new((a0, a1, b1, b0))
        bm.faces.new((rings[0][0], rings[0][3], rings[0][2], rings[0][1]))
        bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))

    def add_mountain_ridge(self, mat_key: str, mat, radius, z_base, peak_fn, segs=72, thickness=16.0):
        bm = self._get_bm(mat_key, mat, uv_scale=0.05)
        r_in = radius
        r_out = radius + thickness
        cols = []
        for i in range(segs + 1):
            a = -math.pi + 2.0 * math.pi * (i / segs)
            h = max(0.5, peak_fn(a))
            ca, sa = math.cos(a), math.sin(a)
            v0 = bm.verts.new((r_in * ca, r_in * sa, z_base))
            v1 = bm.verts.new((r_out * ca, r_out * sa, z_base))
            v2 = bm.verts.new(((r_in + thickness * 0.45) * ca, (r_in + thickness * 0.45) * sa, z_base + h))
            cols.append((v0, v1, v2))
        for i in range(segs):
            a0, a1, a2 = cols[i]
            b0, b1, b2 = cols[i + 1]
            bm.faces.new((a0, b0, b2, a2))
            bm.faces.new((a2, b2, b1, a1))

    def finalize(self) -> list:
        objs = []
        for mat_key, (bm, mat, uv_scale) in self._bms.items():
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            if uv_scale > 0.0:
                assign_world_box_uvs(bm, uv_scale=uv_scale)
            mesh = bpy.data.meshes.new(f"{self.prefix}_{mat_key}_Mesh")
            bm.to_mesh(mesh)
            bm.free()
            obj = bpy.data.objects.new(f"{self.prefix}_{mat_key}", mesh)
            obj.data.materials.append(mat)
            self.collection.objects.link(obj)
            if self.parent_obj is not None:
                obj.parent = self.parent_obj
            objs.append(obj)
        return objs


def make_empty(name: str, collection, parent=None):
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type = "PLAIN_AXES"
    collection.objects.link(emp)
    if parent is not None:
        emp.parent = parent
    return emp


# =============================================================================
# 3. WORLD 1: Env_01_PitHangar (Le Mans / GT3 Wind-Tunnel & Hex-Light Pit Bay)
#    Clearance: |X| < 10.2m, Y in [-13.5, +12.5], Z < 5.3m
# =============================================================================
def build_env_01_pit_hangar(mats: dict):
    col = get_or_create_collection("Env_01_PitHangar")
    root = make_empty("Hangar_Root", col)
    b = BatchMeshBuilder("Hangar", col, root)

    # 1. Satin Motorsport Epoxy Pit Floor + Concrete Aprons + Recessed Hydraulic Lift Plates
    b.add_box("floor", mats["hangar_floor"], (0.0, -0.5, -0.054), (24.0, 32.0, 0.10), uv_scale=0.18)

    # Recessed flush brushed-steel pit hydraulic lift rails & floor drainage channels
    for sx in (-1.0, 1.0):
        b.add_box("chrome", mats["hangar_chrome"], (sx * 1.95, -0.05, 0.001), (0.24, 4.6, 0.005))
        b.add_box("safety", mats["safety_amber"], (sx * 3.55, 0.0, 0.002), (0.09, 9.4, 0.006))
        b.add_box("steel", mats["hangar_steel"], (sx * 4.05, 0.0, 0.001), (0.30, 22.0, 0.006))
        b.add_box("cyan", mats["led_cyan"], (sx * 4.35, 0.0, 0.003), (0.045, 18.0, 0.006))
        # Red pit-stop wheel-alignment markers
        for wy in (-1.44, 1.30):
            b.add_box("red_mark", mats["pit_red"], (sx * 2.38, wy, 0.002), (0.72, 0.14, 0.006))
    for sy in (-1.0, 1.0):
        b.add_box("safety", mats["safety_amber"], (0.0, sy * 4.70, 0.002), (7.20, 0.09, 0.006))
        for sx in (-1.0, 1.0):
            b.add_box("white", mats["lane_white"], (sx * 3.15, sy * 4.25, 0.002), (0.68, 0.06, 0.006))
            b.add_box("white", mats["lane_white"], (sx * 3.45, sy * 3.95, 0.002), (0.06, 0.68, 0.006))

    # 2. Structural Steel Portal Frames, Ribbed Acoustic Side Walls & Overhead Trusses (X = ±10.6m)
    bay_ys = [-12.0, -7.2, -2.4, 2.4, 7.2, 12.0]
    for y in bay_ys:
        for sx in (-1.0, 1.0):
            b.add_box("steel", mats["hangar_steel"], (sx * 10.65, y, 3.2), (0.44, 0.44, 6.4))
            b.add_beam("steel", mats["hangar_steel"], (sx * 10.45, y, 4.35), (sx * 8.55, y, 5.80), 0.12)
            # Warm amber + cool ice vertical bay architectural lighting columns
            b.add_box("amber", mats["led_amber"], (sx * 10.40, y + 0.36, 2.55), (0.05, 0.06, 3.9))
            b.add_box("steel", mats["hangar_steel"], (sx * 10.40, y - 0.36, 2.55), (0.08, 0.08, 3.9))
        b.add_box("steel", mats["hangar_steel"], (0.0, y, 5.95), (21.6, 0.28, 0.32))
        b.add_box("steel", mats["hangar_steel"], (0.0, y, 6.55), (21.6, 0.24, 0.24))
        for tx in range(-9, 10, 3):
            b.add_beam("steel", mats["hangar_steel"], (tx, y, 5.95), (tx + 1.5, y, 6.55), 0.055)
            b.add_beam("steel", mats["hangar_steel"], (tx + 1.5, y, 6.55), (tx + 3.0, y, 5.95), 0.055)

    for sx in (-1.0, 1.0):
        b.add_box("concrete", mats["hangar_concrete"], (sx * 11.15, -0.5, 3.3), (0.55, 31.0, 6.8), uv_scale=0.22)
        for rz in (0.85, 1.65, 2.45, 3.25, 4.05):
            b.add_box("steel", mats["hangar_steel"], (sx * 10.82, -0.5, rz), (0.12, 28.0, 0.10))
        b.add_cylinder("chrome", mats["hangar_chrome"], (sx * 9.85, -0.5, 4.85), 0.12, 28.0, 12, (math.pi / 2, 0, 0))
        b.add_cylinder("chrome", mats["hangar_chrome"], (sx * 9.42, -0.5, 5.05), 0.08, 28.0, 12, (math.pi / 2, 0, 0))
        # Overhead Pit Air-Hose & Telemetry Swing Booms extending cleanly from side walls at Z=4.4m
        for by_boom in (-3.6, 3.6):
            b.add_beam("steel", mats["hangar_steel"], (sx * 10.4, by_boom, 4.45), (sx * 7.8, by_boom, 4.45), 0.06)
            b.add_box("crimson", mats["led_crimson"], (sx * 7.85, by_boom, 4.40), (0.28, 0.10, 0.06))
    b.add_box("concrete", mats["hangar_concrete"], (0.0, -0.5, 6.90), (24.0, 32.0, 0.35), uv_scale=0.18)

    # 3. Signature Supercar Hexagonal LED Detailing Ceiling Canopy (Z = 5.42m — iconic reflections on car!)
    hex_r = 1.05
    dx_hex = hex_r * math.sqrt(3.0)
    dy_hex = hex_r * 1.5
    for row_i in range(-3, 4):
        for col_i in range(-2, 3):
            hx = col_i * dx_hex + (0.5 * dx_hex if (row_i % 2 != 0) else 0.0)
            hy = row_i * dy_hex
            if abs(hx) <= 3.9 and abs(hy) <= 5.4:
                b.add_hex_ring("steel", mats["hangar_steel"], (hx, hy, 5.48), hex_r, tube_r=0.045)
                b.add_hex_ring("ice", mats["led_ice"], (hx, hy, 5.42), hex_r * 0.96, tube_r=0.032)
    # Crimson perimeter frame around hexagonal light canopy
    for sx in (-1.0, 1.0):
        b.add_box("crimson", mats["led_crimson"], (sx * 4.55, 0.0, 5.46), (0.05, 11.4, 0.05))

    # 4. Rear Pit Wall & Enlarged Elevated Glass Telemetry Control Gallery (Y = +13.0m)
    b.add_box("concrete", mats["hangar_concrete"], (0.0, 13.6, 3.3), (22.6, 0.60, 6.8), uv_scale=0.22)
    b.add_box("steel", mats["hangar_steel"], (0.0, 13.15, 0.98), (8.6, 0.25, 1.96))
    for sz in (0.32, 0.64, 0.96, 1.28, 1.60):
        b.add_box("chrome", mats["hangar_chrome"], (0.0, 13.00, sz), (8.4, 0.05, 0.04))

    # Elevated Glass Control Room (Z = 2.05..4.45m, prominent in low hero shots!)
    b.add_box("steel", mats["hangar_steel"], (0.0, 12.60, 2.02), (16.4, 1.5, 0.18))
    b.add_box("steel", mats["hangar_steel"], (0.0, 12.60, 4.50), (16.4, 1.5, 0.20))
    b.add_box("glass", mats["hangar_glass"], (0.0, 11.95, 3.26), (15.8, 0.06, 2.30))
    for mx in (-7.9, -5.2, -2.6, 0.0, 2.6, 5.2, 7.9):
        b.add_box("steel", mats["hangar_steel"], (mx, 11.92, 3.26), (0.10, 0.12, 2.42))

    # Multi-Color Glowing Telemetry Displays inside control booth (exact [0..1] UVs for crisp HUD charts!)
    for idx, sx in enumerate([-6.2, -4.1, -2.0, 0.0, 2.0, 4.1, 6.2]):
        b.add_box("steel", mats["hangar_steel"], (sx, 13.10, 3.25), (1.72, 0.08, 1.05))
        b.add_uv_panel("telemetry", mats["hangar_telemetry"], (sx, 13.04, 3.25), 1.56, 0.88, y_thick=0.04)
    b.add_box("crimson", mats["led_crimson"], (-4.5, 11.84, 2.02), (6.4, 0.05, 0.06))
    b.add_box("cyan", mats["led_cyan"], (4.5, 11.84, 2.02), (6.4, 0.05, 0.06))

    # 5. Pit Garage Equipment Props (tucked cleanly along rear flanks X = ±7.2..±9.5m, Y = +7.5..+11.5m)
    for sx in (-1.0, 1.0):
        # Rolling red pit tool cabinet with chrome drawer pulls
        b.add_box("pit_red", mats["pit_red"], (sx * 8.4, 10.6, 0.58), (1.70, 0.74, 1.12))
        for dz_d in (0.36, 0.62, 0.88):
            b.add_box("chrome", mats["hangar_chrome"], (sx * 8.4, 10.21, dz_d), (1.50, 0.04, 0.05))
        # Stacked motorsport slick tire towers (3 stacks of 4 tires per side)
        for ty in (8.2, 9.0, 9.8):
            for tz in (0.16, 0.48, 0.80, 1.12):
                b.add_cylinder("tire", mats["pit_rubber"], (sx * 9.35, ty, tz), 0.35, 0.29, 18)
                b.add_cylinder("chrome", mats["hangar_chrome"], (sx * 9.35, ty, tz), 0.20, 0.30, 14)
        # Carbon Pit-Wall Timing Cart & Glowing Telemetry Lap Screen (UV-mapped graphic HUD!)
        b.add_box("steel", mats["hangar_steel"], (sx * 7.6, 7.6, 0.65), (0.85, 1.35, 1.30))
        b.add_uv_panel("telemetry", mats["hangar_telemetry"], (sx * 7.6, 6.91, 1.02), 0.72, 0.46, y_thick=0.04)
        # Brushed aluminum endurance quick-fill fuel churns
        for fy in (11.3, 11.8):
            b.add_cylinder("chrome", mats["hangar_chrome"], (sx * 7.2, fy, 0.42), 0.16, 0.82, 14)

    # 6. Front Wind-Tunnel Turbine Collector Ring & Radial Stator Vanes (Y = -14.8m — enriches metallic hood reflections!)
    b.add_box("concrete", mats["hangar_concrete"], (0.0, -15.0, 3.3), (22.6, 0.60, 6.8), uv_scale=0.22)
    for k in range(16):
        ang = 2.0 * math.pi * k / 16
        b.add_beam("steel", mats["hangar_steel"], (0.0, -14.45, 3.2), (3.8 * math.cos(ang), -14.45, 3.2 + 2.4 * math.sin(ang)), 0.09)
    for k in range(16):
        a0 = 2.0 * math.pi * k / 16
        a1 = 2.0 * math.pi * (k + 1) / 16
        b.add_beam("cyan", mats["led_cyan"],
                   (3.8 * math.cos(a0), -14.32, 3.2 + 2.4 * math.sin(a0)),
                   (3.8 * math.cos(a1), -14.32, 3.2 + 2.4 * math.sin(a1)), 0.05)

    b.finalize()
    return col


# =============================================================================
# 4. WORLD 2: Env_02_Wangan_Expressway (GT7 / Wangan Midnight Tokyo C1 Rain Viaduct)
#    Modular 24.0m scrolling tile + Distant Tokyo Tower & Illuminated Rainbow Bridge Bay Horizon!
#    Clearance: Barriers at X = ±8.2m; Overhead gantry bottom = Z 9.40m (strictly ABOVE B11 Z = 8.2m!)
# =============================================================================
def build_env_02_wangan_expressway(mats: dict):
    col = get_or_create_collection("Env_02_Wangan_Expressway")
    static_root = make_empty("Wangan_Static", col)
    tile_root = make_empty("Wangan_Tile", col)

    # --- A. Static Horizon Backdrop: Dark Midnight Tokyo Bay Water + Tokyo Tower + Illuminated Rainbow Bridge! ---
    bs = BatchMeshBuilder("WanganStatic", col, static_root)
    # Midnight Tokyo Bay glossy dark water + lower waterfront city apron
    bs.add_box("bay_water", mats["ocean_water"], (0.0, 40.0, -10.5), (380.0, 380.0, 0.6), uv_scale=0.04)

    # 1. Iconic Tokyo Tower Crimson-White Illuminated Lattice Spire (right-ahead skyline X=+48, Y=+78)
    tx_tt, ty_tt = 48.0, 78.0
    levels = [(0.0, 13.5), (26.0, 6.8), (52.0, 3.8), (78.0, 2.0), (104.0, 0.50)]
    for li in range(len(levels) - 1):
        z0, r0 = levels[li]
        z1, r1 = levels[li + 1]
        mk_tt = "tokyo_red" if li % 2 == 0 else "ice"
        mat_tt = mats["tokyo_tower_red"] if li % 2 == 0 else mats["led_ice"]
        for c in range(4):
            ang = math.radians(45 + 90 * c)
            ang_n = math.radians(45 + 90 * ((c + 1) % 4))
            p0 = (tx_tt + r0 * math.cos(ang), ty_tt + r0 * math.sin(ang), z0 - 9.0)
            p1 = (tx_tt + r1 * math.cos(ang), ty_tt + r1 * math.sin(ang), z1 - 9.0)
            p0n = (tx_tt + r0 * math.cos(ang_n), ty_tt + r0 * math.sin(ang_n), z0 - 9.0)
            p1n = (tx_tt + r1 * math.cos(ang_n), ty_tt + r1 * math.sin(ang_n), z1 - 9.0)
            bs.add_beam(mk_tt, mat_tt, p0, p1, 0.45)
            bs.add_beam(mk_tt, mat_tt, p0, p1n, 0.22)
            bs.add_beam(mk_tt, mat_tt, p1, p0n, 0.22)
            bs.add_beam(mk_tt, mat_tt, p1, p1n, 0.30)
    bs.add_box("amber", mats["led_amber"], (tx_tt, ty_tt, 42.0), (9.0, 9.0, 2.6))
    bs.add_box("ice", mats["led_ice"], (tx_tt, ty_tt, 68.0), (5.0, 5.0, 2.0))
    bs.add_box("crimson", mats["led_crimson"], (tx_tt, ty_tt, 98.0), (1.1, 1.1, 7.5))

    # 2. Iconic Tokyo Bay Rainbow Bridge Illuminated Suspension Silhouette across far horizon (Y = +135m)!
    y_rb = 135.0
    # Bridge illuminated twin-deck beam spanning X = -125..+125m
    bs.add_box("steel", mats["hangar_steel"], (0.0, y_rb, 16.5), (250.0, 4.5, 3.2))
    bs.add_box("ice", mats["led_ice"], (0.0, y_rb - 2.3, 17.8), (240.0, 0.35, 0.55))
    bs.add_box("amber", mats["led_amber"], (0.0, y_rb - 2.3, 15.2), (240.0, 0.35, 0.45))
    # Twin illuminated H-frame suspension towers at X = -58m and X = +58m
    for px_rb in (-58.0, 58.0):
        for dx_leg in (-3.2, 3.2):
            bs.add_box("tower_ice", mats["bridge_pylon"], (px_rb + dx_leg, y_rb, 24.0), (2.2, 2.8, 68.0))
            bs.add_box("ice", mats["led_ice"], (px_rb + dx_leg, y_rb - 1.5, 28.0), (0.45, 0.25, 56.0))
        for cz_rb in (32.0, 54.0):
            bs.add_box("tower_ice", mats["bridge_pylon"], (px_rb, y_rb, cz_rb), (8.4, 2.4, 2.2))
        bs.add_box("crimson", mats["led_crimson"], (px_rb, y_rb, 59.0), (1.0, 1.0, 1.4))
    # Illuminated catenary suspension main cable pearl-arc between the twin Rainbow Bridge towers!
    n_rb = 24
    for k in range(n_rb):
        u0, u1 = k / n_rb, (k + 1) / n_rb
        x0, x1 = lerp(-58.0, 58.0, u0), lerp(-58.0, 58.0, u1)
        z0 = 19.5 + 37.5 * ((2.0 * u0 - 1.0) ** 2)
        z1 = 19.5 + 37.5 * ((2.0 * u1 - 1.0) ** 2)
        bs.add_beam("ice", mats["led_ice"], (x0, y_rb, z0), (x1, y_rb, z1), 0.34)
        if k % 2 == 1:
            bs.add_beam("chrome", mats["hangar_chrome"], (x0, y_rb, z0), (x0, y_rb, 17.8), 0.14)

    # 3. Distant Waterfront Minato-ku / Odaiba Glowing Skyline Silhouette Ring (Y = +110..+155m, X = -120..-18 & +18..+120)
    far_skyline = [
        (-86.0, 118.0, 16.0, 16.0, 68.0, "win_cool", "cyan"),
        (-62.0, 112.0, 14.0, 14.0, 82.0, "win_warm", "amber"),
        (-38.0, 116.0, 13.0, 13.0, 56.0, "win_cool", "magenta"),
        ( 26.0, 118.0, 14.0, 14.0, 64.0, "win_warm", "cyan"),
        ( 74.0, 114.0, 16.0, 16.0, 88.0, "win_cool", "crimson"),
        ( 98.0, 122.0, 18.0, 16.0, 72.0, "win_warm", "amber"),
    ]
    for fx, fy, fwx, fdy, fhz, fwkey, fnkey in far_skyline:
        bs.add_box("tower", mats["tower_dark"], (fx, fy, -10.0 + (fhz + 10.0) * 0.5), (fwx, fdy, fhz + 10.0), uv_scale=0.08)
        bs.add_box(fwkey, mats[f"tower_{fwkey}"], (fx, fy - fdy * 0.5 - 0.15, fhz * 0.48), (fwx * 0.86, 0.2, fhz * 0.86), uv_scale=0.10)
        bs.add_box(fnkey, mats[f"led_{fnkey}"], (fx, fy - fdy * 0.5 - 0.25, fhz - 0.8), (fwx * 0.92, 0.3, 0.7))
        bs.add_box("crimson", mats["led_crimson"], (fx, fy, fhz + 3.5), (0.9, 0.9, 0.9))

    bs.finalize()

    # --- B. Repeating 24.0m GT7 / Shutoko C1 Rainy Night Viaduct Module (Y in [-12.0, +12.0]) ---
    bt = BatchMeshBuilder("WanganTile", col, tile_root)
    L = 24.0

    # 1. Deep Rain-Slick 3-Lane Expressway Asphalt Deck + Expansion Joint Steel Teeth + Road Studs
    bt.add_box("asphalt", mats["asphalt_wet"], (0.0, 0.0, -0.184), (17.2, L, 0.36), uv_scale=0.14)
    # Concrete viaduct structural box-girder underside & central highway pier (visible from low & bridge angles!)
    bt.add_box("concrete", mats["jersey_concrete"], (0.0, 0.0, -1.15), (14.6, L, 1.55), uv_scale=0.18)
    bt.add_box("concrete", mats["jersey_concrete"], (0.0, 0.0, -5.8), (3.4, 2.2, 8.2), uv_scale=0.18)
    # Steel viaduct expansion joint plate with twin rubber strips at tile seam
    bt.add_box("chrome", mats["hangar_chrome"], (0.0, -11.94, 0.002), (16.2, 0.18, 0.006))
    bt.add_box("steel", mats["hangar_steel"], (0.0, -11.94, 0.003), (16.2, 0.05, 0.007))

    # Crisp Shutoko lane markings: solid amber-yellow outer shoulder lines, crisp dashed lane dividers, cat's-eye studs
    for sx in (-1.0, 1.0):
        bt.add_box("amber_line", mats["safety_amber"], (sx * 6.55, 0.0, 0.002), (0.16, L, 0.006))
        bt.add_box("white", mats["lane_white"], (sx * 7.45, 0.0, 0.002), (0.10, L, 0.006))
        for dy in (-8.0, 0.0, 8.0):
            bt.add_box("white", mats["lane_white"], (sx * 2.30, dy, 0.002), (0.13, 3.9, 0.006))
        for ry in (-10.0, -6.0, -2.0, 2.0, 6.0, 10.0):
            bt.add_box("stud_ice", mats["led_ice"], (sx * 2.30, ry, 0.012), (0.09, 0.16, 0.022))
            bt.add_box("stud_amber", mats["led_amber"], (sx * 6.55, ry, 0.014), (0.10, 0.18, 0.024))

    # 2. Multi-Tier Tokyo Shutoko Crash Barrier:
    #    Beveled Concrete Jersey Base + Double Corrugated Steel W-Beam Guardrails + Inward-Curving Acoustic Sound Wall!
    for sx in (-1.0, 1.0):
        # Lower beveled concrete Jersey base + lower kick curb (Z = 0..0.72m)
        bt.add_box("concrete", mats["jersey_concrete"], (sx * 8.18, 0.0, 0.14), (0.48, L, 0.28), uv_scale=0.30)
        bt.add_box("concrete", mats["jersey_concrete"], (sx * 8.38, 0.0, 0.42), (0.46, L, 0.56), uv_scale=0.30)
        # Double Galvanized Corrugated Steel W-Beam Box Guardrails mounted proud on steel stanchions (Z = 0.78m & 1.04m)!
        bt.add_box("chrome", mats["hangar_chrome"], (sx * 8.02, 0.0, 0.76), (0.08, L, 0.14))
        bt.add_box("chrome", mats["hangar_chrome"], (sx * 8.04, 0.0, 1.02), (0.07, L, 0.12))
        bt.add_box("steel", mats["hangar_steel"], (sx * 8.12, 0.0, 0.89), (0.08, L, 0.06))
        # Steel guardrail stanchion posts & glowing amber/crimson Shutoko delineator reflector paddles every 2.0m!
        for gy in range(-12, 12, 2):
            bt.add_box("steel", mats["hangar_steel"], (sx * 8.22, gy + 0.5, 0.88), (0.12, 0.10, 0.48))
            if gy % 4 == 0:
                bt.add_box("amber", mats["led_amber"], (sx * 7.97, gy + 0.5, 0.90), (0.04, 0.28, 0.09))
                bt.add_box("crimson", mats["led_crimson"], (sx * 7.97, gy + 2.5, 0.62), (0.04, 0.22, 0.07))

        # Iconic Inward-Curving Tokyo Shutoko Transparent Acoustic Sound Wall (Z = 1.08m -> 3.42m):
        # 100% translucent tinted acoustic glass across ALL tiers so towering Tokyo neon Kanji skyscrapers
        # & illuminated city skyline shine crisply THROUGH the curved steel structural ribs!
        wall_prof = [
            (8.48, 1.08),
            (8.52, 1.85),
            (8.40, 2.55),
            (8.16, 3.08),
            (7.84, 3.45),
        ]
        for seg_i in range(len(wall_prof) - 1):
            x0w, z0w = wall_prof[seg_i]
            x1w, z1w = wall_prof[seg_i + 1]
            xm, zm = 0.5 * (x0w + x1w), 0.5 * (z0w + z1w)
            seg_h = math.hypot(x1w - x0w, z1w - z0w)
            tilt_y = math.atan2(sx * (x1w - x0w), z1w - z0w)
            bt.add_box("glass", mats["noise_glass"], (sx * xm, 0.0, zm), (0.04, L, seg_h), rot_euler=(0.0, tilt_y, 0.0))
            bt.add_box("steel", mats["hangar_steel"], (sx * x1w, 0.0, z1w), (0.12, L, 0.085))

        # Continuous luminous cyan/amber Shutoko speed-tunnel handrail LED ribbon mounted proudly on INNER face!
        nk_rail = "cyan" if sx < 0 else "amber"
        bt.add_box(nk_rail, mats[f"led_{nk_rail}"], (sx * 8.28, 0.0, 1.85), (0.09, L, 0.11))
        bt.add_box("amber" if sx < 0 else "cyan", mats["led_amber" if sx < 0 else "led_cyan"], (sx * 7.76, 0.0, 3.38), (0.08, L, 0.08))

        # Curved Vertical H-Beam Structural Ribs every 3.0m hugging the curved sound wall!
        for py in range(-12, 12, 3):
            for seg_i in range(len(wall_prof) - 1):
                x0w, z0w = wall_prof[seg_i]
                x1w, z1w = wall_prof[seg_i + 1]
                bt.add_beam("steel", mats["hangar_steel"], (sx * x0w, py, z0w), (sx * x1w, py, z1w), 0.075, 0.065)

    # 3. Graceful Parabolic Curved Tokyo Cobra-Head Highway Streetlamps (every 12.0m, arcing smoothly to X=±5.35m!)
    for sy_pole in (-6.0, 6.0):
        for sx in (-1.0, 1.0):
            # Sleek multi-segment curved galvanized steel mast arching cleanly over the sound wall
            arch_pts = [
                (sx * 8.68, sy_pole, 0.70),
                (sx * 8.68, sy_pole, 4.35),
                (sx * 8.42, sy_pole, 5.75),
                (sx * 7.68, sy_pole, 6.72),
                (sx * 6.55, sy_pole, 7.22),
                (sx * 5.35, sy_pole, 7.36),
            ]
            for k in range(len(arch_pts) - 1):
                r_p = lerp(0.11, 0.065, k / (len(arch_pts) - 2))
                bt.add_beam("chrome", mats["hangar_chrome"], arch_pts[k], arch_pts[k + 1], r_p)
            # Sculpted aerodynamic cobra-head luminaire housing + bright warm-sodium / cool-LED emitter
            bt.add_box("steel", mats["hangar_steel"], (sx * 5.20, sy_pole, 7.38), (0.86, 0.34, 0.12))
            mk_lamp = "amber" if sy_pole < 0 else "ice"
            bt.add_box(mk_lamp, mats[f"led_{mk_lamp}"], (sx * 5.20, sy_pole, 7.29), (0.74, 0.25, 0.06))

    # 4. Monumental Tokyo Shutoko C1 Steel Lattice Sign Gantry + Green Direction Boards + Amber ETC Matrix (Z = 9.45m!)
    for sx in (-1.0, 1.0):
        bt.add_box("steel", mats["hangar_steel"], (sx * 9.15, 0.0, 5.65), (0.56, 0.56, 11.3))
        bt.add_box("steel", mats["hangar_steel"], (sx * 9.15, 0.0, 1.15), (0.85, 0.85, 1.40))
        bt.add_beam("steel", mats["hangar_steel"], (sx * 8.95, 0.0, 7.80), (sx * 7.45, 0.0, 9.45), 0.14)
        bt.add_box("cyan", mats["led_cyan"], (sx * 8.84, 0.0, 5.40), (0.06, 0.14, 3.8))
        # Twin highway tunnel-ventilation jet-fan drums slung outside B11 camera cone (X = ±6.9m, Z = 8.45m)
        bt.add_cylinder("steel", mats["hangar_steel"], (sx * 6.95, 0.0, 8.45), 0.48, 2.10, 16, (math.pi / 2, 0, 0))
        bt.add_cylinder("chrome", mats["hangar_chrome"], (sx * 6.95, 0.0, 8.45), 0.38, 2.16, 16, (math.pi / 2, 0, 0))
    # Twin horizontal box truss chords + 3D lattice diagonal bracing + maintenance catwalk handrail!
    for gz in (9.45, 10.95):
        bt.add_box("steel", mats["hangar_steel"], (0.0, -0.32, gz), (18.8, 0.26, 0.24))
        bt.add_box("steel", mats["hangar_steel"], (0.0,  0.32, gz), (18.8, 0.26, 0.24))
    bt.add_box("chrome", mats["hangar_chrome"], (0.0, -0.58, 9.25), (17.8, 0.06, 0.06))
    for gx in range(-8, 8, 2):
        bt.add_beam("steel", mats["hangar_steel"], (gx, -0.32, 9.45), (gx + 1.0, -0.32, 10.95), 0.055)
        bt.add_beam("steel", mats["hangar_steel"], (gx + 1.0, -0.32, 10.95), (gx + 2.0, -0.32, 9.45), 0.055)
        bt.add_beam("steel", mats["hangar_steel"], (gx, 0.32, 9.45), (gx + 1.0, 0.32, 10.95), 0.055)
        bt.add_beam("steel", mats["hangar_steel"], (gx + 1.0, 0.32, 10.95), (gx + 2.0, 0.32, 9.45), 0.055)

    # Twin Emerald-Green Shutoko C1 Direction Boards + Center Glowing Amber Electronic ETC / Speed Matrix Sign!
    for sx_sign in (-4.45, 4.45):
        bt.add_box("steel", mats["hangar_steel"], (sx_sign, 0.0, 10.20), (5.05, 0.22, 1.98))
        bt.add_uv_panel("wangan_green", mats["wangan_green"], (sx_sign, 0.0, 10.20), 4.88, 1.82, y_thick=0.28)
        # Overhead signboard floodlight visor bar
        bt.add_box("ice", mats["led_ice"], (sx_sign, -0.45, 11.24), (3.8, 0.08, 0.07))
    # Central Electronic LED Matrix Board ('ETC · C1 湾岸線 · 60')
    bt.add_box("steel", mats["hangar_steel"], (0.0, 0.0, 10.15), (3.15, 0.24, 1.48))
    bt.add_uv_panel("wangan_etc", mats["wangan_etc"], (0.0, 0.0, 10.15), 2.98, 1.32, y_thick=0.30)

    # 5. Lower-Deck Parallel Tokyo Shutoko JCT Collector Ramps (tucked BELOW main viaduct deck at Z = -2.2m / -2.8m
    #    so ZERO concrete slab ever blocks the neon Kanji skyscrapers, Tokyo Tower, or Rainbow Bridge behind the glass wall!)
    for sx, x_ramp, z_ramp in [(-1.0, -14.8, -2.2), (1.0, 14.8, -2.6)]:
        bt.add_box("concrete", mats["jersey_concrete"], (x_ramp, 0.0, z_ramp), (5.2, L, 0.95), uv_scale=0.20)
        bt.add_box("concrete", mats["jersey_concrete"], (x_ramp, 0.0, z_ramp - 5.2), (1.65, 1.95, 9.8), uv_scale=0.20)
        for d_edge in (-2.4, 2.4):
            bt.add_box("concrete", mats["jersey_concrete"], (x_ramp + d_edge, 0.0, z_ramp + 0.72), (0.36, L, 0.65), uv_scale=0.28)
            bt.add_box("chrome", mats["hangar_chrome"], (x_ramp + d_edge, 0.0, z_ramp + 1.15), (0.08, L, 0.08))
        # Long-exposure crimson taillight & warm-white headlight speed-streaks rushing along lower expressway lanes!
        bt.add_box("crimson", mats["led_crimson"], (x_ramp - sx * 1.25, -4.0, z_ramp + 0.98), (0.08, 13.5, 0.08))
        bt.add_box("crimson", mats["led_crimson"], (x_ramp - sx * 0.65, -4.0, z_ramp + 0.98), (0.08, 13.5, 0.08))
        bt.add_box("ice", mats["led_ice"], (x_ramp + sx * 0.95, 5.2, z_ramp + 0.98), (0.08, 10.0, 0.08))

    # 6. High-Density Articulated Tokyo Shiodome / Minato-ku / Bayshore Cyberpunk Skyscrapers (10 towers per 24m!)
    #    Front-row neon Kanji skyscrapers brought right along X = ±19.2m with luminous signs starting at Z = 3.2m
    #    so glowing Tokyo city skyline & neon signs tower directly behind the transparent curved sound wall!
    tower_specs = [
        # (tx, ty, wx, dy, hz, neon_key, win_key, has_kanji)
        (-19.5, -8.5,  8.2,  9.2, 34.0, "cyan",    "win_cool", True),
        (-20.8,  3.8,  8.8, 10.2, 48.0, "magenta", "win_warm", True),
        (-31.5, -3.0, 12.0, 13.5, 66.0, "crimson", "win_cool", False),
        (-34.0,  9.2, 11.0, 10.5, 52.0, "amber",   "win_warm", False),
        (-46.0,  0.5, 14.0, 15.0, 82.0, "cyan",    "win_cool", False),
        ( 19.6, -7.2,  8.2,  9.5, 42.0, "crimson", "win_warm", True),
        ( 21.0,  5.5,  8.8,  9.8, 36.0, "cyan",    "win_cool", True),
        ( 32.0, -1.0, 12.4, 13.8, 70.0, "magenta", "win_warm", False),
        ( 34.5,  9.5, 10.8, 10.0, 56.0, "amber",   "win_cool", False),
        ( 46.5, -4.5, 14.5, 15.5, 86.0, "crimson", "win_warm", False),
    ]
    for idx_t, (tx, ty, wx, dy, hz, nkey, wkey, has_kanji) in enumerate(tower_specs):
        h_lower = hz * 0.74
        bt.add_box("tower", mats["tower_dark"], (tx, ty, -10.0 + (h_lower + 10.0) * 0.5), (wx, dy, h_lower + 10.0), uv_scale=0.10)
        bt.add_box("tower", mats["tower_dark"], (tx, ty, h_lower + (hz - h_lower) * 0.5), (wx * 0.80, dy * 0.80, hz - h_lower), uv_scale=0.10)
        bt.add_box("tower", mats["tower_dark"], (tx, ty, hz + 2.2), (wx * 0.52, dy * 0.52, 4.4), uv_scale=0.10)
        bt.add_box("chrome", mats["hangar_chrome"], (tx - wx * 0.14, ty, hz + 7.2), (0.24, 0.24, 6.2))
        bt.add_box("chrome", mats["hangar_chrome"], (tx + wx * 0.14, ty, hz + 6.0), (0.18, 0.18, 3.8))
        bt.add_box("crimson", mats["led_crimson"], (tx - wx * 0.14, ty, hz + 10.5), (0.65, 0.65, 0.65))

        inward = 1.0 if tx < 0 else -1.0
        fx = tx + inward * (wx * 0.5 + 0.08)
        fx_up = tx + inward * (wx * 0.40 + 0.08)
        mat_w = mats["tower_win_warm"] if wkey == "win_warm" else mats["tower_win_cool"]
        bt.add_box(wkey, mat_w, (fx, ty, 0.5 + (h_lower - 2.0) * 0.5), (0.12, dy * 0.86, h_lower - 2.0), uv_scale=0.14)
        bt.add_box(wkey, mat_w, (fx_up, ty, h_lower + (hz - h_lower) * 0.5), (0.12, dy * 0.66, (hz - h_lower) * 0.84), uv_scale=0.14)
        for m_off in (-0.36, 0.0, 0.36):
            bt.add_box("steel", mats["hangar_steel"], (fx + inward * 0.12, ty + dy * m_off, h_lower * 0.5), (0.16, 0.26, h_lower))

        mat_n = mats[f"led_{nkey}"]
        bt.add_box(nkey, mat_n, (fx, ty, h_lower - 0.35), (0.20, dy * 0.94, 0.36))
        bt.add_box(nkey, mat_n, (fx_up, ty, hz - 0.35), (0.20, dy * 0.78, 0.34))

        # Iconic Tokyo Vertical Hanging Neon Kanji Blade Signboards (BOTH road-axis & highway-facing!)
        if has_kanji:
            sy_sign = ty - dy * 0.36 if idx_t % 2 == 0 else ty + dy * 0.36
            sx_sign = fx + inward * 1.55
            sign_h = min(14.5, h_lower * 0.46)
            sign_z = 3.2 + sign_h * 0.50
            for bz in (sign_z - sign_h * 0.35, sign_z + sign_h * 0.35):
                bt.add_beam("steel", mats["hangar_steel"], (fx, sy_sign, bz), (sx_sign, sy_sign, bz), 0.14)
            bt.add_box("steel", mats["hangar_steel"], (sx_sign, sy_sign, sign_z), (2.35, 0.26, sign_h))
            bt.add_uv_panel("wangan_neon_sign", mats["wangan_neon_sign"], (sx_sign, sy_sign, sign_z), 2.18, sign_h - 0.35, y_thick=0.34)
            bt.add_box(nkey, mat_n, (sx_sign + inward * 1.22, sy_sign, sign_z), (0.16, 0.34, sign_h))
            # Highway-facing (±X-facing) luminous vertical Tokyo Kanji neon facade panel visible cleanly in 3/4 & side shots!
            sy_face = ty + (dy * 0.22 if idx_t % 2 == 0 else -dy * 0.22)
            bt.add_uv_panel_x("wangan_neon_sign", mats["wangan_neon_sign"], (fx + inward * 0.36, sy_face, sign_z - 0.8), 2.8, sign_h * 0.92, x_thick=0.22)
            bt.add_box(nkey, mat_n, (fx + inward * 0.32, sy_face - 1.52, sign_z - 0.8), (0.16, 0.14, sign_h * 0.95))
            bt.add_box(nkey, mat_n, (fx + inward * 0.32, sy_face + 1.52, sign_z - 0.8), (0.16, 0.14, sign_h * 0.95))

    bt.finalize()
    return col


# =============================================================================
# 5. WORLD 3: Env_03_Architectural_Pavilion (Sunlit Tadao Ando Concrete + Cedar + Mirror Pools)
#    Clearance: |X| < 10.2m, |Y| < 12.0m, Z < 6.8m
# =============================================================================
def build_env_03_architectural_pavilion(mats: dict):
    col = get_or_create_collection("Env_03_Architectural_Pavilion")
    root = make_empty("Pavilion_Root", col)
    b = BatchMeshBuilder("Pavilion", col, root)

    # 1. Elevated Honed Large-Format Warm Travertine Stone Causeway (large architectural uv_scale=0.12, zero tiny tile repeat!)
    b.add_box("travertine", mats["travertine"], (0.0, -0.8, -0.054), (6.1, 27.0, 0.10), uv_scale=0.12)
    for sy in range(-12, 13, 3):
        b.add_box("seam", mats["travertine_seam"], (0.0, float(sy), 0.001), (6.0, 0.035, 0.004))
    for sx in (-1.52, 0.0, 1.52):
        b.add_box("seam", mats["travertine_seam"], (sx, -0.8, 0.001), (0.035, 26.8, 0.004))
    for sx in (-1.0, 1.0):
        b.add_box("bronze", mats["ando_bronze"], (sx * 3.07, -0.8, -0.01), (0.16, 27.0, 0.09))

    # 2. Twin Wide Turquoise Mirror Reflecting Pools + Stepped Stone Water Weirs
    for sx in (-1.0, 1.0):
        b.add_box("water", mats["mirror_water"], (sx * 7.10, -0.8, -0.055), (7.95, 27.6, 0.04), uv_scale=0.22)
        b.add_box("concrete", mats["ando_concrete"], (sx * 11.2, -0.8, 0.14), (0.55, 28.0, 0.44), uv_scale=0.22)
        # Floating minimalist travertine stepping stones & bronze architectural water monoliths
        for py in (-5.2, 3.6):
            b.add_box("travertine", mats["travertine"], (sx * 5.8, py, -0.012), (1.45, 2.25, 0.07), uv_scale=0.35)
        b.add_box("bronze", mats["ando_bronze"], (sx * 8.4, 7.2, 1.15), (0.18, 0.95, 2.35))
        b.add_box("bronze", mats["ando_bronze"], (sx * 8.4, 7.2, 2.32), (0.18, 1.55, 0.18))

    # 3. Monumental Board-Formed Concrete Colonnade + Warm Japanese Cedar Timber Louver Screens (X = ±10.9m)
    col_ys = [-12.0, -8.0, -4.0, 0.0, 4.0, 8.0, 12.0]
    for sx in (-1.0, 1.0):
        b.add_box("concrete", mats["ando_concrete"], (sx * 10.9, 0.0, 7.25), (0.95, 27.5, 0.85), uv_scale=0.20)
        b.add_box("bronze", mats["ando_bronze"], (sx * 10.42, 0.0, 6.84), (0.06, 27.5, 0.08))
        for cy in col_ys:
            b.add_box("concrete", mats["ando_concrete"], (sx * 10.9, cy, 3.50), (0.85, 0.90, 7.0), uv_scale=0.22)
            b.add_box("bronze", mats["ando_bronze"], (sx * 10.46, cy, 3.50), (0.05, 0.14, 6.8))
        # Warm Cedar Vertical Architectural Timber Fins inset between alternate colonnade bays (breaks monochrome!)
        for by_cedar in (-6.0, 2.0, 10.0):
            for fi in range(-4, 5):
                b.add_box("cedar", mats["warm_cedar"], (sx * 11.25, by_cedar + fi * 0.34, 3.45), (0.09, 0.14, 6.5), uv_scale=0.45)

    # 4. Overhead Floating Concrete Pergola + Warm Cedar Soffit Slats (Z = 7.35m)
    for py in range(-11, 12, 2):
        b.add_box("concrete", mats["ando_concrete"], (0.0, float(py), 7.35), (21.6, 0.26, 0.48), uv_scale=0.20)
        b.add_box("cedar", mats["warm_cedar"], (0.0, float(py), 7.09), (20.4, 0.18, 0.05), uv_scale=0.40)

    # 5. Monumental Curved Tadao Ando Feature Wall + Warm Cedar Accent Niche + Glowing Light Slits (Y = +12.8m)
    b.add_curved_wall("concrete", mats["ando_concrete"], (0.0, 1.2), 11.9, 7.6, math.radians(38), math.radians(78), thickness=0.65, segs=16)
    b.add_curved_wall("concrete", mats["ando_concrete"], (0.0, 1.2), 11.9, 7.6, math.radians(102), math.radians(142), thickness=0.65, segs=16)
    b.add_box("concrete", mats["ando_concrete"], (0.0, 12.9, 6.85), (6.2, 0.72, 1.6), uv_scale=0.20)
    for sx_fin in (-2.4, -1.2, 1.2, 2.4):
        b.add_box("concrete", mats["ando_concrete"], (sx_fin, 12.9, 3.40), (0.48, 0.78, 6.8), uv_scale=0.20)
    b.add_box("slit", mats["sunlit_slit"], (0.0, 13.45, 3.40), (4.6, 0.12, 6.4))

    # Matching front-behind-camera pavilion wall (gives bright architectural reflections on crimson hood!)
    b.add_box("concrete", mats["ando_concrete"], (0.0, -14.4, 3.8), (22.6, 0.60, 7.6), uv_scale=0.20)
    for rx in (-6.0, -2.0, 2.0, 6.0):
        b.add_box("slit", mats["sunlit_slit"], (rx, -14.05, 3.6), (1.2, 0.08, 6.2))

    # 6. Refined Minimalist Zen Architectural Bronze Portal Sculptures & Cedar Slatted Courtyard Screens!
    for sx in (-1.0, 1.0):
        for cy in (-2.0, 6.5, 11.0):
            # Stepped honed travertine museum sculpture plinth
            b.add_box("travertine", mats["travertine"], (sx * 13.6, cy, 0.36), (2.2, 2.2, 0.72), uv_scale=0.35)
            b.add_box("bronze", mats["ando_bronze"], (sx * 13.6, cy, 0.75), (1.85, 1.85, 0.08))
            # Tall minimalist Japanese cedar & bronze architectural Zen screen rods (clean, zero low-poly foliage!)
            for ri in range(-2, 3):
                h_rod = 3.2 + 0.45 * (2 - abs(ri))
                b.add_box("cedar", mats["warm_cedar"], (sx * 13.6, cy + ri * 0.32, 0.78 + h_rod * 0.5), (0.10, 0.10, h_rod), uv_scale=0.50)
            b.add_box("bronze", mats["ando_bronze"], (sx * 13.6, cy, 4.45), (0.16, 1.75, 0.12))

    # Gentle sunlit distant Kyoto hillside ring beyond pavilion walls
    b.add_mountain_ridge(
        "hills", mats["kyoto_hill"], radius=95.0, z_base=-4.0,
        peak_fn=lambda a: 14.0 + 7.0 * math.sin(a * 3.0 + 0.5) + 4.5 * math.cos(a * 5.0),
        segs=56, thickness=14.0,
    )

    b.finalize()
    return col


# =============================================================================
# 6. WORLD 4: Env_04_Sunset_Bridge (Golden-Hour -> Electric-Twilight Coastal Bridge)
#    Modular 36.0m scrolling tile!
#    Clearance: 27.6m wide 6-lane tarmac deck (parapets/pylons at X = ±13.65m, 100% clear of B17 X = -11.2m!)
# =============================================================================
def build_env_04_sunset_bridge(mats: dict):
    col = get_or_create_collection("Env_04_Sunset_Bridge")
    static_root = make_empty("Bridge_Static", col)
    tile_root = make_empty("Bridge_Tile", col)

    # --- A. Static Vast Rippled Ocean, Coastal Mountain Headlands, Harbor Lights & Refined Sun ---
    bs = BatchMeshBuilder("BridgeStatic", col, static_root)
    bs.add_box("ocean", mats["ocean_water"], (0.0, 0.0, -16.5), (420.0, 420.0, 1.0), uv_scale=0.06)

    def peak_fn(ang):
        base = 12.0 + 11.5 * math.sin(ang * 3.0 + 0.6) + 7.8 * math.cos(ang * 5.0 - 0.8) + 4.5 * math.sin(ang * 9.0)
        sun_dip = 1.0 - 0.68 * math.exp(-((ang - 0.16) ** 2) / 0.12)
        return max(4.0, (base + 14.5) * sun_dip)

    bs.add_mountain_ridge("mountain", mats["coastal_mountain"], radius=134.0, z_base=-16.0, peak_fn=peak_fn, segs=72, thickness=18.0)

    # Twinkling distant coastal harbor / waterfront town lights nestled along the mountain shoreline!
    for hi in range(38):
        ang = lerp(-1.35, 1.35, hi / 37.0)
        r_h = 127.0 + (hi % 3) * 1.8
        hx, hy = r_h * math.cos(ang), r_h * math.sin(ang)
        hz = -14.2 + (hi % 4) * 1.4
        bs.add_box("harbor", mats["harbor_light"], (hx, hy, hz), (0.95, 0.95, 0.65))

    # Note: Sunset sun glow is handled authentically by the pure-sky HDRI (Cycles) & atmospheric Mie SkyDome (WebGL)
    # so zero hard white geometric sphere ever floats over the horizon!

    bs.finalize()

    # --- B. Repeating 36.0m Cable-Stayed Bridge Span (Y in [-18.0, +18.0]) ---
    bt = BatchMeshBuilder("BridgeTile", col, tile_root)
    L = 36.0

    # 1. Wide 6-Lane Matte Aggregate Coastal Highway Tarmac Deck (zero plastic mirror glare!)
    bt.add_box("asphalt", mats["bridge_asphalt"], (0.0, 0.0, -0.354), (27.6, L, 0.70), uv_scale=0.14)
    for sx in (-1.0, 1.0):
        # Structural steel edge deck box-girder + diagonal truss fascia
        bt.add_box("steel", mats["bridge_steel"], (sx * 13.80, 0.0, -0.62), (0.68, L, 1.25), uv_scale=0.25)
    bt.add_box("steel", mats["bridge_steel"], (0.0, -17.95, 0.002), (26.8, 0.14, 0.006))

    # Crisp 6-lane highway markings + reflective amber solar cat's-eye studs
    for sx in (-1.0, 1.0):
        bt.add_box("amber_line", mats["safety_amber"], (sx * 12.65, 0.0, 0.002), (0.16, L, 0.006))
        for lx in (2.28, 6.45, 10.20):
            for dy in (-13.5, -4.5, 4.5, 13.5):
                bt.add_box("white", mats["lane_white"], (sx * lx, dy, 0.002), (0.12, 4.2, 0.006))
        for sy_s in (-15.0, -9.0, -3.0, 3.0, 9.0, 15.0):
            bt.add_box("tower_led", mats["bridge_tower_led"], (sx * 12.65, sy_s, 0.015), (0.10, 0.16, 0.024))

    # 2. Architectural Low-Profile Steel Bridge Parapets, Cable Anchor Dampeners & Light Poles (X = ±13.65m)
    for sx in (-1.0, 1.0):
        bt.add_box("pylon", mats["bridge_pylon"], (sx * 13.62, 0.0, 0.18), (0.46, L, 0.36), uv_scale=0.25)
        bt.add_box("steel", mats["bridge_steel"], (sx * 13.62, 0.0, 0.68), (0.10, L, 0.08))
        bt.add_box("steel", mats["bridge_steel"], (sx * 13.62, 0.0, 1.08), (0.12, L, 0.09))
        for ry in range(-18, 18, 3):
            bt.add_box("steel", mats["bridge_steel"], (sx * 13.62, float(ry), 0.72), (0.12, 0.10, 0.80))
        for ly in (-15.0, -9.0, -3.0, 3.0, 9.0, 15.0):
            bt.add_box("tower_led", mats["bridge_tower_led"], (sx * 13.38, ly, 0.38), (0.06, 0.68, 0.06))
        for py_lamp in (-12.0, 12.0):
            bt.add_beam("steel", mats["bridge_steel"], (sx * 13.80, py_lamp, 0.34), (sx * 13.80, py_lamp, 7.6), 0.095)
            bt.add_beam("steel", mats["bridge_steel"], (sx * 13.80, py_lamp, 7.55), (sx * 12.1, py_lamp, 7.95), 0.072)
            bt.add_box("tower_led", mats["bridge_tower_led"], (sx * 12.05, py_lamp, 7.88), (0.58, 0.22, 0.06))

    # 3. Monumental A-Frame Cable-Stayed Bridge Pylon Tower + Diagonal Cross-Bracing + Cable Anchor Dampeners!
    for sx in (-1.0, 1.0):
        bt.add_box("pylon", mats["bridge_pylon"], (sx * 14.3, 0.0, -8.5), (1.9, 2.5, 16.0), uv_scale=0.14)
        bt.add_beam("pylon", mats["bridge_pylon"], (sx * 14.2, 0.0, 0.0), (sx * 13.5, 0.0, 15.0), 0.70, 0.98)
        bt.add_beam("pylon", mats["bridge_pylon"], (sx * 13.5, 0.0, 15.0), (sx * 9.8, 0.0, 33.5), 0.58, 0.82)
        bt.add_beam("tower_led", mats["bridge_tower_led"], (sx * 13.45, 0.0, 1.2), (sx * 12.82, 0.0, 14.8), 0.10, 0.14)
        bt.add_beam("tower_led", mats["bridge_tower_led"], (sx * 12.82, 0.0, 15.2), (sx * 9.28, 0.0, 32.8), 0.09, 0.12)
        bt.add_box("crimson", mats["led_crimson"], (sx * 9.8, 0.0, 34.4), (0.65, 0.65, 0.65))

        # 12 Taut Fan Stay-Cables per side with machined Stainless Anchor Dampener Sleeves at deck level!
        for ci in range(1, 7):
            frac = ci / 6.0
            z_top = 18.5 + frac * 13.8
            x_top = 13.5 - ((z_top - 15.0) / 18.5) * 3.7
            y_deck = 3.2 + ci * 2.45
            for sy_dir in (-1.0, 1.0):
                p_top = Vector((sx * x_top, 0.0, z_top))
                p_bot = Vector((sx * 13.55, sy_dir * y_deck, 0.35))
                bt.add_beam("cable", mats["bridge_cable"], p_top, p_bot, 0.048)
                # Stainless steel dampener collar sleeve along lower 1.6m of each stay-cable!
                p_collar = p_bot.lerp(p_top, 1.65 / max(1.0, (p_top - p_bot).length))
                bt.add_beam("steel", mats["bridge_steel"], p_bot, p_collar, 0.095)

    # Monumental Horizontal Crossbeams + Structural X-Brace Struts between upper pylon legs!
    bt.add_box("pylon", mats["bridge_pylon"], (0.0, 0.0, 14.8), (27.6, 1.25, 1.35), uv_scale=0.14)
    bt.add_box("pylon", mats["bridge_pylon"], (0.0, 0.0, 32.8), (20.4, 1.15, 1.45), uv_scale=0.14)
    bt.add_beam("steel", mats["bridge_steel"], (-13.2, 0.0, 15.2), (10.4, 0.0, 32.2), 0.18)
    bt.add_beam("steel", mats["bridge_steel"], (13.2, 0.0, 15.2), (-10.4, 0.0, 32.2), 0.18)
    bt.add_box("tower_led", mats["bridge_tower_led"], (0.0, -0.66, 14.8), (25.5, 0.08, 0.14))
    bt.add_box("tower_led", mats["bridge_tower_led"], (0.0, 0.66, 14.8), (25.5, 0.08, 0.14))

    bt.finalize()
    return col


def build_all_v3_environments():
    mats = build_env_materials()
    c1 = build_env_01_pit_hangar(mats)
    c2 = build_env_02_wangan_expressway(mats)
    c3 = build_env_03_architectural_pavilion(mats)
    c4 = build_env_04_sunset_bridge(mats)
    return [c1, c2, c3, c4]


if __name__ == "__main__":
    import os
    import sys
    script_dir = os.path.dirname(os.path.abspath(__file__))
    proj_dir = os.path.dirname(script_dir)
    base_blend = os.path.join(proj_dir, "futuristic_v8_gt_supercar.blend")
    v3_blend = os.path.join(proj_dir, "futuristic_v8_gt_supercar_v3_scenes.blend")

    bpy.ops.wm.open_mainfile(filepath=base_blend)
    cols = build_all_v3_environments()

    # Automatically bind all Poly Haven CC0 1K PBR packs & custom graphics onto v3_scenes.blend!
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    from render_v3_skill_checks import bind_all_polyhaven_materials
    bind_all_polyhaven_materials()

    for col in cols:
        n_objs = len(col.objects)
        n_verts = sum(len(o.data.vertices) for o in col.objects if o.type == "MESH")
        n_faces = sum(len(o.data.polygons) for o in col.objects if o.type == "MESH")
        print(f"  [OK] {col.name:30s}: {n_objs:2d} objs | {n_verts:6d} verts | {n_faces:6d} faces")

    bpy.ops.wm.save_as_mainfile(filepath=v3_blend)
    print(f"[SAVED] {v3_blend}")

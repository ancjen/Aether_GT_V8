"""
Upgrades futuristic_v8_gt_supercar_v3_scenes.blend with Poly Haven CC0 1K PBR Texture Nodes,
custom graphic textures (skyscraper window curtain walls, Tokyo C1 route signboards, GT3 telemetry
monitors), and CC0 HDRIs. Disables ALL studio softbox lights from 06_Studio_Cameras_Lights during
real-world renders so lighting & glass reflections are 100% physically grounded!
"""

import math
import os
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJ_DIR = os.path.dirname(SCRIPT_DIR)
V3_BLEND = os.path.join(PROJ_DIR, "futuristic_v8_gt_supercar_v3_scenes.blend")
PH_DIR = os.path.join(PROJ_DIR, "web", "assets", "polyhaven")
CUSTOM_DIR = os.path.join(PH_DIR, "custom")
RENDERS_DIR = os.path.join(PROJ_DIR, "renders")


def load_image_cached(path: str, colorspace="sRGB"):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def bind_pbr_pack(mat_name: str, pack_name: str, tint_rgb=None, rough_mult=1.0, normal_str=0.6, metallic=0.0, coat=0.0):
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return

    tdir = os.path.join(PH_DIR, "textures", pack_name)
    diff_p = os.path.join(tdir, f"{pack_name}_diff.jpg")
    nor_p = os.path.join(tdir, f"{pack_name}_nor_gl.jpg")
    rough_p = os.path.join(tdir, f"{pack_name}_rough.jpg")

    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat

    if os.path.exists(diff_p):
        tex_d = nt.nodes.new("ShaderNodeTexImage")
        tex_d.image = load_image_cached(diff_p, "sRGB")
        if tint_rgb is not None:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs[7].default_value = (*tint_rgb, 1.0)
            nt.links.new(tex_d.outputs["Color"], mix.inputs[6])
            nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        else:
            nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])

    if os.path.exists(rough_p):
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = load_image_cached(rough_p, "Non-Color")
        math_r = nt.nodes.new("ShaderNodeMath")
        math_r.operation = "MULTIPLY"
        math_r.use_clamp = True
        math_r.inputs[1].default_value = rough_mult
        nt.links.new(tex_r.outputs["Color"], math_r.inputs[0])
        nt.links.new(math_r.outputs["Value"], bsdf.inputs["Roughness"])

    if os.path.exists(nor_p):
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = load_image_cached(nor_p, "Non-Color")
        n_map = nt.nodes.new("ShaderNodeNormalMap")
        n_map.inputs["Strength"].default_value = normal_str
        nt.links.new(tex_n.outputs["Color"], n_map.inputs["Color"])
        nt.links.new(n_map.outputs["Normal"], bsdf.inputs["Normal"])


def bind_emissive_graphic(mat_name: str, img_file: str, emission_strength: float, roughness=0.14, base_scale=0.15):
    """Binds a crisp graphic PNG to Base Color & Emission so dark pixels stay dark reflective glass!"""
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        return
    path = os.path.join(CUSTOM_DIR, img_file)
    if not os.path.exists(path):
        return
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_image_cached(path, "sRGB")

    # Dark glass base multiplied down so unlit window panes remain dark reflective midnight glass!
    mix_base = nt.nodes.new("ShaderNodeMix")
    mix_base.data_type = "RGBA"
    mix_base.blend_type = "MULTIPLY"
    mix_base.inputs["Factor"].default_value = 1.0
    mix_base.inputs[7].default_value = (base_scale, base_scale, base_scale, 1.0)
    nt.links.new(tex.outputs["Color"], mix_base.inputs[6])
    nt.links.new(mix_base.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.12
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = emission_strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def bind_all_polyhaven_materials():
    # World 1: GT3 Pit Hangar (smooth concrete walls + satin painted epoxy floor + real telemetry monitors!)
    bind_pbr_pack("Mat_Env_Hangar_EpoxyFloor", "concrete_floor_painted", tint_rgb=(0.16, 0.18, 0.22), rough_mult=0.52, normal_str=0.30, metallic=0.03, coat=0.45)
    bind_pbr_pack("Mat_Env_Hangar_Concrete", "concrete_wall_008", tint_rgb=(0.24, 0.26, 0.30), rough_mult=0.98, normal_str=0.35, metallic=0.0)
    bind_pbr_pack("Mat_Env_Hangar_Steel", "metal_plate_02", tint_rgb=(0.25, 0.28, 0.34), rough_mult=0.72, normal_str=0.40, metallic=0.86)
    bind_emissive_graphic("Mat_Env_Hangar_TelemetryScreen", "hangar_telemetry_screen.png", emission_strength=2.6, roughness=0.10, base_scale=0.12)

    # World 2: Rainy Cyberpunk Tokyo Wangan C1 (deep mirror-wet rain tarmac + real window curtain walls + C1/ETC/Neon signs!)
    bind_pbr_pack("Mat_Env_Asphalt_Wet", "asphalt_pit_lane", tint_rgb=(0.085, 0.095, 0.125), rough_mult=0.20, normal_str=0.80, metallic=0.04, coat=0.85)
    bind_pbr_pack("Mat_Env_Wangan_Concrete", "concrete_wall_008", tint_rgb=(0.24, 0.26, 0.30), rough_mult=1.02, normal_str=0.45, metallic=0.0)
    bind_emissive_graphic("Mat_Env_Tokyo_WinWarm", "tokyo_win_warm.png", emission_strength=2.6, roughness=0.08, base_scale=0.08)
    bind_emissive_graphic("Mat_Env_Tokyo_WinCool", "tokyo_win_cool.png", emission_strength=2.4, roughness=0.08, base_scale=0.08)
    bind_emissive_graphic("Mat_Env_Wangan_SignGreen", "tokyo_c1_sign.png", emission_strength=2.2, roughness=0.22, base_scale=0.45)
    bind_emissive_graphic("Mat_Env_Wangan_SignETC", "tokyo_etc_sign.png", emission_strength=2.8, roughness=0.18, base_scale=0.25)
    bind_emissive_graphic("Mat_Env_Wangan_NeonKanji", "tokyo_neon_blade.png", emission_strength=2.9, roughness=0.15, base_scale=0.18)

    # World 3: Sunlit Tadao Ando Pavilion (Smooth cast concrete + large-format honed limestone + warm cedar!)
    bind_pbr_pack("Mat_Env_Ando_Concrete", "concrete_wall_008", tint_rgb=(0.86, 0.87, 0.88), rough_mult=0.92, normal_str=0.50, metallic=0.0)
    # Use smooth honed concrete_wall_008 warm cream tint so ZERO tiny square tile repetition fights model seams!
    bind_pbr_pack("Mat_Env_Travertine_Light", "concrete_wall_008", tint_rgb=(0.94, 0.89, 0.81), rough_mult=0.76, normal_str=0.35, metallic=0.0)
    bind_pbr_pack("Mat_Env_Warm_Cedar", "oak_veneer_01", tint_rgb=(0.72, 0.44, 0.24), rough_mult=0.88, normal_str=0.50, metallic=0.0)

    # World 4: Coastal Cable-Stayed Bridge (TRUE MATTE DARK TARMAC + Smooth Architectural Pylon Concrete!)
    bind_pbr_pack("Mat_Env_Bridge_Asphalt", "asphalt_02", tint_rgb=(0.30, 0.32, 0.36), rough_mult=1.08, normal_str=0.90, metallic=0.0, coat=0.0)
    bind_pbr_pack("Mat_Env_Bridge_Pylon", "concrete_wall_008", tint_rgb=(0.76, 0.78, 0.82), rough_mult=0.92, normal_str=0.45, metallic=0.0)
    bind_pbr_pack("Mat_Env_Bridge_Steel", "metal_plate_02", tint_rgb=(0.55, 0.58, 0.64), rough_mult=0.68, normal_str=0.40, metallic=0.88)


def set_hdri_world(hdr_name: str, strength: float, rot_z_deg=0.0):
    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("V3_HDRI_World")
        bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(rot_z_deg))
    hdr_path = os.path.join(PH_DIR, "hdris", f"{hdr_name}_1k.hdr")
    env.image = load_image_cached(hdr_path, "Linear Rec.709")
    bg.inputs["Strength"].default_value = strength
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def point_cam(cam_obj, eye, target, lens):
    cam_obj.location = Vector(eye)
    direction = Vector(target) - Vector(eye)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens


def set_env_visible(active_col: str):
    for cn in ["Env_01_PitHangar", "Env_02_Wangan_Expressway", "Env_03_Architectural_Pavilion", "Env_04_Sunset_Bridge"]:
        c = bpy.data.collections.get(cn)
        if c:
            vis = (cn == active_col)
            c.hide_render = not vis
            c.hide_viewport = not vis


def instance_scroll_tiles(col_name: str, tile_empty_name: str, base_y_shift: float, extra_offsets: list):
    col = bpy.data.collections.get(col_name)
    root = bpy.data.objects.get(tile_empty_name)
    if not col or not root:
        return
    children = [o for o in col.objects if o.parent == root]
    if abs(base_y_shift) > 1e-4:
        for ch in children:
            ch.location.y += base_y_shift
    for dy in extra_offsets:
        for ch in children:
            dup = ch.copy()
            dup.location = ch.location + Vector((0.0, dy, 0.0))
            col.objects.link(dup)


def main():
    bpy.ops.wm.open_mainfile(filepath=V3_BLEND)
    bind_all_polyhaven_materials()
    # Save clean single-tile Cycles-ready v3_scenes.blend!
    bpy.ops.wm.save_as_mainfile(filepath=V3_BLEND)
    print(f"[SAVED] Poly Haven + Custom Graphic PBR-bound {V3_BLEND}")

    # Instance continuous highway & bridge spans (Bridge shifted +13.0m so pylon frames behind wing, ZERO roof collision!)
    instance_scroll_tiles("Env_02_Wangan_Expressway", "Wangan_Tile", 10.0, [-48.0, -24.0, 24.0, 48.0])
    instance_scroll_tiles("Env_04_Sunset_Bridge", "Bridge_Tile", 13.0, [-36.0, 36.0])

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.denoising_use_gpu = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.0
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 536
    scene.render.image_settings.file_format = "PNG"

    # BLOCKER 1 FIX: Hide ALL studio MESHES AND ALL 6 STUDIO AREA LIGHTS so real-world lighting is 100% pure!
    studio_col = bpy.data.collections.get("06_Studio_Cameras_Lights")
    if studio_col:
        for obj in studio_col.objects:
            if obj.type in ("MESH", "LIGHT"):
                obj.hide_render = True
                obj.hide_viewport = True

    cam_data = bpy.data.cameras.new("V3_SkillCheckCam")
    cam_data.clip_end = 520.0
    cam_obj = bpy.data.objects.new("V3_SkillCheckCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    sun_data = bpy.data.lights.new("V3_KeySun", type="SUN")
    sun_data.angle = math.radians(1.6)
    sun_obj = bpy.data.objects.new("V3_KeySun", sun_data)
    scene.collection.objects.link(sun_obj)

    # Subtle interior cockpit dash/dome instrument bounce light (for clear interior visibility through Fresnel glass!)
    cab_light_data = bpy.data.lights.new("V3_CockpitBounce", type="AREA")
    cab_light_data.shape = "RECTANGLE"
    cab_light_data.size = 0.45
    cab_light_data.size_y = 0.35
    cab_light_data.energy = 0.0
    cab_light_data.color = (0.88, 0.94, 1.0)
    cab_light_obj = bpy.data.objects.new("V3_CockpitBounce", cab_light_data)
    cab_light_obj.location = Vector((-0.05, 0.08, 0.94))
    cab_light_obj.visible_camera = False
    cab_light_obj.visible_glossy = False
    scene.collection.objects.link(cab_light_obj)

    shots = [
        # 1. Macro Headlight Close-Up (sealed rubber bezel, DRL strictly inside lens, zero grille poke-out, fine metallic flake!)
        ("Env_01_PitHangar", "v3_check_headlight.png",
         (-1.62, -3.28, 0.44), (-0.54, -2.14, 0.30), 72.0,
         "aerodynamics_workshop", 0.55, 25.0, 0.0, (0, 0, 0), (1, 1, 1), 0.0, 0.15),
        # 2. Cockpit Interior Close-Up through Zero-Haze Optical Fresnel Glass (NO white studio softbox blocking windshield!)
        ("Env_01_PitHangar", "v3_check_cockpit.png",
         (-1.42, -1.18, 1.34), (-0.08, 0.12, 0.62), 68.0,
         "aerodynamics_workshop", 0.35, 65.0, 0.0, (0, 0, 0), (1, 1, 1), 16.0, 0.20),
        # 3. World 1: GT3 Pit Hangar lit purely by hexagonal ceiling light canopy, telemetry screens & bay LEDs!
        ("Env_01_PitHangar", "v3_env01_hangar.png",
         (-5.7, -6.9, 1.12), (0.0, 0.25, 0.56), 54.0,
         "aerodynamics_workshop", 0.28, 20.0, 0.0, (0, 0, 0), (1, 1, 1), 3.0, 0.25),
        # 4. World 2: True Dark Rainy Cyberpunk Tokyo Wangan C1 Night (C1 green overhead gantry + dark window skyscrapers + wet neon tarmac!)
        ("Env_02_Wangan_Expressway", "v3_env02_wangan.png",
         (-5.8, -6.2, 0.88), (0.2, 1.6, 1.15), 34.0,
         "qwantani_night_puresky", 0.16, 40.0, 0.0, (0, 0, 0), (1, 1, 1), 2.5, 0.25),
        # 5. World 3: Tadao Ando Sunlit Pavilion (full car + turquoise mirror pool + large honed limestone + smooth concrete + cedar!)
        ("Env_03_Architectural_Pavilion", "v3_env03_pavilion.png",
         (5.7, -6.1, 1.24), (0.0, 0.15, 0.48), 38.0,
         "kiara_6_afternoon", 0.85, 55.0, 3.6, (0.88, -0.42, 0.65), (1.0, 0.94, 0.84), 4.0, -0.15),
        # 6. World 4: True Golden-Hour Sunset Coastal Suspension Bridge (offset pylon behind wing, golden sunset light, ocean & matte tarmac!)
        ("Env_04_Sunset_Bridge", "v3_env04_bridge.png",
         (-11.4, -1.8, 1.38), (0.0, 0.35, 0.44), 40.0,
         "belfast_sunset_puresky", 0.78, 72.0, 5.2, (1.38, 0.12, 1.35), (1.0, 0.46, 0.14), 2.5, -0.25),
    ]

    for col_name, out_png, eye, tgt, lens, hdr, hstr, hrot, sun_e, sun_rot, sun_col, cab_e, exp_ev in shots:
        set_env_visible(col_name)
        set_hdri_world(hdr, hstr, hrot)
        sun_data.energy = sun_e
        sun_data.color = sun_col
        sun_obj.rotation_euler = sun_rot
        cab_light_data.energy = cab_e
        scene.view_settings.exposure = exp_ev
        point_cam(cam_obj, eye, tgt, lens)
        scene.render.filepath = os.path.join(RENDERS_DIR, out_png)
        bpy.ops.render.render(write_still=True)
        print(f"  [CYCLES OK] {out_png}")


if __name__ == "__main__":
    main()

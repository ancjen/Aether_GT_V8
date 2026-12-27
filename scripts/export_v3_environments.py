"""
Exports the 4 Blender-modeled 3D architectural environments from
futuristic_v8_gt_supercar_v3_scenes.blend to compact GLB assets under web/models/
AND renders 4 quick Cycles OptiX sanity-check previews (one per world) to verify
geometry, scale, materials, and camera clearances.
"""

import math
import os
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJ_DIR = os.path.dirname(SCRIPT_DIR)
V3_BLEND = os.path.join(PROJ_DIR, "futuristic_v8_gt_supercar_v3_scenes.blend")
MODELS_DIR = os.path.join(PROJ_DIR, "web", "models")
RENDERS_DIR = os.path.join(PROJ_DIR, "renders")

ENV_EXPORTS = [
    ("Env_01_PitHangar", "env_01_hangar.glb"),
    ("Env_02_Wangan_Expressway", "env_02_wangan.glb"),
    ("Env_03_Architectural_Pavilion", "env_03_pavilion.glb"),
    ("Env_04_Sunset_Bridge", "env_04_bridge.glb"),
]


def export_collection_glb(col_name: str, out_path: str):
    col = bpy.data.collections.get(col_name)
    if col is None:
        raise RuntimeError(f"Collection not found: {col_name}")

    bpy.ops.object.select_all(action="DESELECT")
    for obj in col.objects:
        obj.hide_viewport = False
        obj.hide_render = False
        obj.select_set(True)

    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_materials="EXPORT",
        export_normals=True,
        export_yup=True,
        export_lights=False,
        export_cameras=False,
    )
    size_kb = os.path.getsize(out_path) / 1024.0
    print(f"  [GLB] {os.path.basename(out_path):24s} -> {size_kb:7.1f} KB ({len(col.objects)} objs)")


def set_world_bg(color_rgb, strength):
    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("V3_World")
        bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (*color_rgb, 1.0)
    bg.inputs["Strength"].default_value = strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def point_cam(cam_obj, eye, target, lens):
    cam_obj.location = Vector(eye)
    direction = Vector(target) - Vector(eye)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens


def render_quick_world_checks():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 28
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.denoising_use_gpu = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 536
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    # Hide original studio cyclorama/floor & studio lights that conflict with outdoor environments
    studio_col = bpy.data.collections.get("06_Studio_Cameras_Lights")
    if studio_col:
        for obj in studio_col.objects:
            if obj.type == "MESH":
                obj.hide_render = True
                obj.hide_viewport = True

    # Create a clean preview camera & directional sun light
    cam_data = bpy.data.cameras.new("V3_CheckCam")
    cam_data.clip_end = 400.0
    cam_obj = bpy.data.objects.new("V3_CheckCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    sun_data = bpy.data.lights.new("V3_Sun", type="SUN")
    sun_obj = bpy.data.objects.new("V3_Sun", sun_data)
    scene.collection.objects.link(sun_obj)

    all_env_names = [c for c, _ in ENV_EXPORTS]
    shots = [
        (
            "Env_01_PitHangar",
            "v3_env01_hangar.png",
            (-5.8, -6.9, 1.15), (0.0, 0.2, 0.55), 55.0,
            (0.015, 0.022, 0.035), 0.35,
            0.0, (0, 0, 0), (1, 1, 1),
        ),
        (
            "Env_02_Wangan_Expressway",
            "v3_env02_wangan.png",
            (-4.9, -5.0, 0.58), (0.0, 0.2, 0.65), 48.0,
            (0.012, 0.020, 0.048), 0.55,
            0.4, (0.6, -0.4, 0.8), (0.55, 0.78, 1.0),
        ),
        (
            "Env_03_Architectural_Pavilion",
            "v3_env03_pavilion.png",
            (4.4, -5.0, 0.72), (0.0, 0.4, 0.60), 48.0,
            (0.58, 0.74, 0.94), 1.35,
            3.8, (0.85, -0.45, 0.65), (1.0, 0.95, 0.86),
        ),
        (
            "Env_04_Sunset_Bridge",
            "v3_env04_bridge.png",
            (-10.8, -0.2, 0.65), (0.0, 0.2, 0.58), 46.0,
            (0.52, 0.22, 0.09), 1.15,
            4.5, (1.32, 0.18, 1.15), (1.0, 0.58, 0.22),
        ),
    ]

    for col_name, out_png, eye, tgt, lens, bg_rgb, bg_str, sun_e, sun_rot, sun_col in shots:
        for en in all_env_names:
            c = bpy.data.collections.get(en)
            if c:
                vis = (en == col_name)
                c.hide_render = not vis
                c.hide_viewport = not vis
        set_world_bg(bg_rgb, bg_str)
        sun_data.energy = sun_e
        sun_data.color = sun_col
        sun_obj.rotation_euler = sun_rot
        point_cam(cam_obj, eye, tgt, lens)
        scene.render.filepath = os.path.join(RENDERS_DIR, out_png)
        bpy.ops.render.render(write_still=True)
        print(f"  [RENDER] {out_png}")


def main():
    import sys
    glb_only = "--glb-only" in sys.argv
    os.makedirs(MODELS_DIR, exist_ok=True)
    os.makedirs(RENDERS_DIR, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=V3_BLEND)

    print("=== Exporting 4 Modeled 3D Environments to GLB ===")
    for col_name, glb_name in ENV_EXPORTS:
        export_collection_glb(col_name, os.path.join(MODELS_DIR, glb_name))

    if not glb_only:
        print("=== Rendering 4 Quick Cycles OptiX Sanity Previews ===")
        render_quick_world_checks()
    print("=== DONE ===")


if __name__ == "__main__":
    main()

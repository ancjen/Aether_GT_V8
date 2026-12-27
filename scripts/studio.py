"""
Calibrated 360-Degree Seamless Studio Cyclorama, Automotive Softbox Lighting Rig,
Full-Car Studio Cameras ('06_Studio_Cameras_Lights'), and Cycles OptiX / AgX Setup.
"""

import math
import bpy
from mathutils import Vector

from mesh_utils import create_quad_grid_object, link_exclusively


def _aim_object_at(obj: bpy.types.Object, target: Vector):
    direction = (target - obj.location).normalized()
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler("XYZ")


def _create_area_light(
    name: str,
    col: bpy.types.Collection,
    location: tuple,
    target: tuple,
    energy: float,
    size_x: float,
    size_y: float,
    color: tuple = (1.0, 1.0, 1.0),
    spread_deg: float = 100.0,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name=f"{name}_Data", type="AREA")
    ldata.shape = "RECTANGLE"
    ldata.size = size_x
    ldata.size_y = size_y
    ldata.energy = energy
    ldata.color = color
    if hasattr(ldata, "spread"):
        ldata.spread = math.radians(spread_deg)

    lobj = bpy.data.objects.new(name, ldata)
    link_exclusively(lobj, col)
    lobj.location = Vector(location)
    _aim_object_at(lobj, Vector(target))
    return lobj


def _create_camera(
    name: str,
    col: bpy.types.Collection,
    location: tuple,
    target: tuple,
    lens_mm: float = 58.0,
) -> bpy.types.Object:
    cdata = bpy.data.cameras.new(name=f"{name}_Data")
    cdata.lens = lens_mm
    cdata.sensor_width = 36.0
    cdata.clip_start = 0.05
    cdata.clip_end = 200.0

    cobj = bpy.data.objects.new(name, cdata)
    link_exclusively(cobj, col)
    cobj.location = Vector(location)
    _aim_object_at(cobj, Vector(target))
    return cobj


def build_studio_and_cameras(col: bpy.types.Collection, mats: dict) -> dict:
    # 1. 360-Degree Seamless Infinity Cove Studio Cyclorama (Flat floor out to R=16m, cove up to R=34m, Z=14m)
    nr = 24
    na = 64
    cove_grid = []
    for i in range(nr):
        t = i / (nr - 1)
        if t <= 0.48:
            tl = t / 0.48
            rad = 0.001 + 16.0 * (tl ** 1.3)
            z = 0.0
        else:
            tl = (t - 0.48) / 0.52
            ang = 0.5 * math.pi * tl
            rad = 16.0 + 18.0 * math.sin(ang)
            z = 14.0 * (1.0 - math.cos(ang))
        row = []
        for j in range(na):
            az = 2.0 * math.pi * j / na
            row.append(Vector((rad * math.cos(az), rad * math.sin(az), z)))
        cove_grid.append(row)

    create_quad_grid_object(
        "Studio_Infinity_Cyclorama",
        cove_grid,
        col,
        material=mats["studio"],
        outward_hint=Vector((0.0, 0.0, 1.0)),
        mirror_x=False,
        subsurf_levels=1,
        subsurf_render=2,
        cyclic_v=True,
    )

    # 2. Physically Calibrated Automotive Studio Softbox Rig
    # Overhead continuous highlight softbox ribbon
    _create_area_light(
        "Light_Overhead_Softbox",
        col,
        location=(0.0, 0.05, 4.35),
        target=(0.0, 0.05, 0.45),
        energy=290.0,
        size_x=1.8,
        size_y=7.4,
        color=(0.98, 0.99, 1.0),
        spread_deg=90.0,
    )

    # Front-Left Key Softbox
    _create_area_light(
        "Light_Key_FrontLeft",
        col,
        location=(-5.10, -4.70, 2.25),
        target=(0.0, -0.35, 0.48),
        energy=235.0,
        size_x=4.5,
        size_y=2.1,
        color=(1.0, 0.98, 0.95),
        spread_deg=100.0,
    )

    # Rear-Right Cool Rim / Kicker Softbox
    _create_area_light(
        "Light_Rim_RearRight",
        col,
        location=(5.00, 4.90, 2.45),
        target=(0.0, 0.65, 0.55),
        energy=255.0,
        size_x=4.8,
        size_y=1.7,
        color=(0.88, 0.94, 1.0),
        spread_deg=95.0,
    )

    # Low Left Wheel & Carbon Side-Skirt Fill Light
    _create_area_light(
        "Light_Fill_WheelSide",
        col,
        location=(-5.60, 0.15, 0.85),
        target=(0.0, 0.0, 0.36),
        energy=95.0,
        size_x=4.4,
        size_y=1.0,
        color=(0.96, 0.98, 1.0),
        spread_deg=110.0,
    )

    # Front-Right Accent Fill
    _create_area_light(
        "Light_Fill_FrontRight",
        col,
        location=(4.80, -4.50, 1.65),
        target=(0.0, -0.60, 0.44),
        energy=115.0,
        size_x=3.6,
        size_y=1.5,
        color=(0.95, 0.97, 1.0),
        spread_deg=105.0,
    )

    # Low Rear Diffuser Fill
    _create_area_light(
        "Light_Fill_RearDiffuser",
        col,
        location=(-3.60, 5.30, 1.25),
        target=(0.0, 1.80, 0.40),
        energy=105.0,
        size_x=3.5,
        size_y=1.2,
        color=(0.96, 0.97, 1.0),
        spread_deg=105.0,
    )

    # 3. Studio World Shader (Dark Negative Fill for High-Contrast Clearcoat Reflections)
    world = bpy.data.worlds.get("Studio_World")
    if world is None:
        world = bpy.data.worlds.new("Studio_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    w_out = wnt.nodes.new("ShaderNodeOutputWorld")
    w_bg = wnt.nodes.new("ShaderNodeBackground")
    w_bg.inputs["Color"].default_value = (0.012, 0.014, 0.018, 1.0)
    w_bg.inputs["Strength"].default_value = 0.14
    wnt.links.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

    # 4. Full-Car Framed Automotive Studio Cameras (58mm-68mm lenses, zero edge cropping!)
    cams = {}
    cams["hero_front3q"] = _create_camera(
        "Cam_Hero_Front3Q",
        col,
        location=(-6.15, -7.15, 1.22),
        target=(0.0, -0.05, 0.48),
        lens_mm=58.0,
    )
    cams["rear_3q"] = _create_camera(
        "Cam_Rear_3Q",
        col,
        location=(5.95, 7.25, 1.28),
        target=(0.0, 0.05, 0.52),
        lens_mm=58.0,
    )
    cams["side_profile"] = _create_camera(
        "Cam_Side_Profile",
        col,
        location=(-11.60, -0.02, 0.62),
        target=(0.0, -0.02, 0.50),
        lens_mm=66.0,
    )
    cams["top_front3q"] = _create_camera(
        "Cam_Top_Design3Q",
        col,
        location=(-5.85, -6.55, 3.65),
        target=(0.0, 0.02, 0.46),
        lens_mm=56.0,
    )

    bpy.context.scene.camera = cams["hero_front3q"]

    # 5. Cycles OptiX GPU Raytracing + AgX High-Contrast Color Management
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - High Contrast"
    scene.view_settings.exposure = -0.10

    cycles = scene.cycles
    cycles.samples = 192
    cycles.use_denoising = True
    cycles.max_bounces = 10
    cycles.glossy_bounces = 6
    cycles.transmission_bounces = 8

    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.refresh_devices()
        optix_found = any(d.type == "OPTIX" for d in prefs.devices)
        if optix_found:
            prefs.compute_device_type = "OPTIX"
            for d in prefs.devices:
                d.use = d.type == "OPTIX"
            cycles.device = "GPU"
        else:
            prefs.compute_device_type = "CUDA"
            for d in prefs.devices:
                d.use = d.type in ("CUDA", "CPU")
            cycles.device = "GPU"
    except Exception as exc:
        print("GPU setup fallback:", exc)

    return cams

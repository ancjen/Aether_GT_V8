"""
Master Build & Verification Script for the Original Futuristic Front-Mid V8 GT3
Supercar ('Aether GT-V8') in Blender 5.3.

Usage:
  blender.exe --background --python scripts/build_supercar.py
"""

import os
import sys
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from mesh_utils import ensure_collection
from materials import build_materials
from bodywork import build_bodywork
from cabin_lights_aero import build_aero_kit, build_cabin, build_lights
from wheels import build_wheels_and_tires
from details import build_extra_details
from branding import build_branding_and_typography
from studio import build_studio_and_cameras


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    for light in list(bpy.data.lights):
        bpy.data.lights.remove(light)
    for cam in list(bpy.data.cameras):
        bpy.data.cameras.remove(cam)


def verify_model(collections: dict):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    min_pt = Vector((1e9, 1e9, 1e9))
    max_pt = Vector((-1e9, -1e9, -1e9))

    total_base_faces = 0
    quad_base_faces = 0
    subsurf_count = 0
    unassigned_mat_objs = []

    car_cols = [
        collections["body"],
        collections["cabin"],
        collections["aero"],
        collections["lights"],
        collections["wheels"],
    ]

    def gather_objects(col):
        objs = list(col.objects)
        for ch in col.children:
            objs.extend(gather_objects(ch))
        return objs

    car_objs = []
    for c in car_cols:
        car_objs.extend(gather_objects(c))

    for obj in car_objs:
        if obj.type != "MESH":
            continue
        if len(obj.data.materials) == 0:
            unassigned_mat_objs.append(obj.name)
        for poly in obj.data.polygons:
            total_base_faces += 1
            if len(poly.vertices) == 4:
                quad_base_faces += 1
        if any(m.type == "SUBSURF" for m in obj.modifiers):
            subsurf_count += 1

        eval_obj = obj.evaluated_get(depsgraph)
        eval_mesh = eval_obj.to_mesh()
        mw = eval_obj.matrix_world
        for v in eval_mesh.vertices:
            wco = mw @ v.co
            min_pt.x = min(min_pt.x, wco.x)
            min_pt.y = min(min_pt.y, wco.y)
            min_pt.z = min(min_pt.z, wco.z)
            max_pt.x = max(max_pt.x, wco.x)
            max_pt.y = max(max_pt.y, wco.y)
            max_pt.z = max(max_pt.z, wco.z)
        eval_obj.to_mesh_clear()

    dims = max_pt - min_pt
    quad_pct = 100.0 * quad_base_faces / max(1, total_base_faces)

    print("=" * 68)
    print("AETHER GT-V8 SUPERCAR VERIFICATION REPORT")
    print(f"Car Mesh Objects       : {len(car_objs)} (SubSurf enabled: {subsurf_count})")
    print(f"Base Topology          : {quad_base_faces}/{total_base_faces} quads ({quad_pct:.2f}% pure quad)")
    print(f"Bounding Box Min (m)   : ({min_pt.x:.3f}, {min_pt.y:.3f}, {min_pt.z:.3f})")
    print(f"Bounding Box Max (m)   : ({max_pt.x:.3f}, {max_pt.y:.3f}, {max_pt.z:.3f})")
    print(f"Overall L x W x H (m)  : {dims.y:.3f} m x {dims.x:.3f} m x {dims.z:.3f} m")
    print(f"Unassigned Mat Objects : {unassigned_mat_objs}")
    for key, col in collections.items():
        n_direct = len(col.objects)
        n_sub = sum(len(sc.objects) for sc in col.children)
        print(f"Collection [{col.name:<25}] : {n_direct} direct objs, {len(col.children)} sub-cols ({n_sub} sub-objs)")
    print("=" * 68)


def main():
    clear_scene()

    # Organized Component Collections
    collections = {
        "body": ensure_collection("01_Bodywork"),
        "cabin": ensure_collection("02_Cabin"),
        "aero": ensure_collection("03_Aero_Kit"),
        "lights": ensure_collection("04_Lights_LED"),
        "wheels": ensure_collection("05_Wheels_Tires"),
        "studio": ensure_collection("06_Studio_Cameras_Lights"),
    }

    mats = build_materials()

    build_bodywork(collections["body"], mats)
    build_cabin(collections["cabin"], mats)
    build_aero_kit(collections["aero"], mats)
    build_lights(collections["lights"], mats)
    build_wheels_and_tires(collections["wheels"], mats)
    build_extra_details(collections, mats)
    build_branding_and_typography(collections, mats)
    cams = build_studio_and_cameras(collections["studio"], mats)

    bpy.context.view_layer.update()
    verify_model(collections)

    blend_path = os.path.join(PROJECT_DIR, "futuristic_v8_gt_supercar.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved Blender file: {blend_path}")

    # Render 4 validation studio angles
    render_dir = os.path.join(PROJECT_DIR, "renders")
    os.makedirs(render_dir, exist_ok=True)
    scene = bpy.context.scene

    if "--no-renders" not in sys.argv:
        for key in ["hero_front3q", "rear_3q", "side_profile", "top_front3q"]:
            scene.camera = cams[key]
            out_png = os.path.join(render_dir, f"{key}.png")
            scene.render.filepath = out_png
            bpy.ops.render.render(write_still=True)
            print(f"Rendered: {out_png}")

    # Restore Hero Front 3/4 camera as active camera and re-save .blend
    scene.camera = cams["hero_front3q"]
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("Build and studio renders complete!")


if __name__ == "__main__":
    main()

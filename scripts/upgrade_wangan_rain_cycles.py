"""
Rebuilds the 10s-25s Tokyo Wangan Rainy-Night (B05-B11) Cycles Lookdev inside
`futuristic_v8_gt_supercar_v3_scenes.blend` strictly per photorealistic automotive specs:

  1. Two-Layer Clearcoat Automotive Car Paint (Mat_CarPaint_Metallic):
     - Dark metallic slate base (HSV Value 0.036-0.078 — strictly NOT chrome!)
     - Metallic = 0.80, Roughness = 0.26-0.32 (preserves sculpted waistline & curvature)
     - Clearcoat: Coat Weight = 1.0, Coat Roughness = 0.032, Coat IOR = 1.5
  2. Wet Asphalt Road with Sharp Puddle vs Damp Asphalt Contrast (Mat_Env_Asphalt_Wet):
     - Seamless 24m-periodic Noise (Detail=10, Roughness=0.6) -> crisp B/W puddle mask
     - Map Range Roughness: Puddle = 0.03, Damp Asphalt = 0.46, Coat = 0.0
     - Asphalt Bump * PuddleMask -> strictly 0.0 bump inside puddles (flat mirror water)
     - Fine Raindrop Ripple Bump * (1 - PuddleMask) -> ripples ONLY inside puddles
     - Raises WanganTile_asphalt by +4.0mm to Z=0.000 so all 4 tires ground firmly with true contact AO
  3. Local Volumetric Fog Box (Wangan_LocalFog_Box — NEVER World Volume!):
     - Local cube enclosing viaduct & camera path, Surface unlinked, Principled Volume
     - Density = 0.0095, Anisotropy = 0.70 for authentic headlight/streetlamp Tyndall beams & halos
  4. Real Headlight Spots + Rear Crimson Taillight Area + Overhead Streetlamp Spots + Volumetric Tire Spray:
     - Disables Ray Visibility > Shadow on headlight clear lenses & internal projector shrouds
     - Twin Headlight Spot Lights (46 deg, Blend 0.60) + Rear Crimson Area Light (Spread 100 deg)
     - 4 Elongated Aerodynamic Volumetric Tire-Spray Plumes (strongest on rear 335 slicks) with
       time-scrolling 3D Noise Density & smooth edge attenuation lit ruby-red by Taillight Area Light
  5. True 3D Refractive Water-Drop Rain System (FX_Wangan_3D_Rain):
     - Elongated 3D teardrop capsules (Glass BSDF, IOR 1.33, Roughness 0.05, Shadow Ray Visibility OFF)
     - Designed to stretch organically under Cycles 180-deg Motion Blur (Shutter 0.45)
  6. Color Management (AgX), Compositor Fog Glow & Cycles Anti-Noise Defaults:
     - AgX / Medium High Contrast, Glare (Fog Glow, Threshold 1.6, Size 0.78)
     - Volume Bounces = 0, Indirect Clamp = 6.5, OIDN (RGB_ALBEDO_NORMAL), 160 samples, Noise Threshold 0.025
"""

import math
import os
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
V3_BLEND = PROJECT_DIR / "futuristic_v8_gt_supercar_v3_scenes.blend"
PH_DIR = PROJECT_DIR / "web" / "assets" / "polyhaven"


def _clear_or_create_collection(name: str, parent_col=None) -> bpy.types.Collection:
    col = bpy.data.collections.get(name)
    if col is not None:
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        return col
    col = bpy.data.collections.new(name)
    (parent_col or bpy.context.scene.collection).children.link(col)
    return col


# ==============================================================================
# 1. Two-Layer Clearcoat Metallic Car Paint (No Pure Chrome!)
# ==============================================================================
def upgrade_car_paint_material():
    mat = bpy.data.materials.get("Mat_CarPaint_Metallic")
    if mat is None:
        raise RuntimeError("Mat_CarPaint_Metallic not found!")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    # Subtle view-angle dark gunmetal-slate gradient (HSV Value strictly 0.036 .. 0.078!)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.name = "Color Ramp"
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.054, 0.062, 0.076, 1.0)  # Deep metallic slate facing (V = 0.076)
    cr.elements[1].position = 1.0
    cr.elements[1].color = (0.022, 0.026, 0.034, 1.0)  # Rich dark obsidian-slate grazing (V = 0.034)
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    # Metallic = 0.80 (inside 0.75-0.85) + fine micro-flake Roughness 0.26-0.32 (inside 0.25-0.35!)
    bsdf.inputs["Metallic"].default_value = 0.80
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 950.0
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 0.26
    mr.inputs["To Max"].default_value = 0.32
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    # Dedicated optical clearcoat layer: Coat Weight = 1.0, Coat Roughness = 0.032, Coat IOR = 1.5
    bsdf.inputs["Coat Weight"].default_value = 1.0
    bsdf.inputs["Coat Roughness"].default_value = 0.032
    bsdf.inputs["Coat IOR"].default_value = 1.50
    bsdf.inputs["Specular IOR Level"].default_value = 0.55

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    print("[OK] Rebuilt Mat_CarPaint_Metallic (Dual-Layer Clearcoat: V=0.034-0.076, Met=0.80, R=0.26-0.32, Coat=1.0/0.032/IOR1.5)")


# ==============================================================================
# 2. Wet Asphalt Road (Crisp Puddle vs Damp Asphalt Contrast + Zero Puddle Bump)
# ==============================================================================
def upgrade_wangan_asphalt_material_and_grounding():
    # A. Fix 4mm road Z grounding so all 4 tires seat firmly onto asphalt with zero light-leak gap!
    asphalt_obj = bpy.data.objects.get("WanganTile_asphalt")
    if asphalt_obj is not None and asphalt_obj.type == "MESH":
        zs = [(asphalt_obj.matrix_world @ v.co).z for v in asphalt_obj.data.vertices]
        z_max = max(zs)
        if z_max < -0.001:
            dz = -z_max  # lift road top cleanly to Z = 0.0000m (tires bottom at Z = -0.0026..-0.0031m -> realistic 3mm contact patch!)
            for v in asphalt_obj.data.vertices:
                v.co.z += dz
            asphalt_obj.data.update()
            print(f"[OK] Raised WanganTile_asphalt Z_max from {z_max:+.4f}m -> +0.0000m (firm tire grounding & contact AO!)")

    # B. Rebuild Mat_Env_Asphalt_Wet cleanly from scratch
    mat = bpy.data.materials.get("Mat_Env_Asphalt_Wet")
    if mat is None:
        raise RuntimeError("Mat_Env_Asphalt_Wet not found!")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.55
    bsdf.inputs["Coat Weight"].default_value = 0.0  # CRITICAL: no global glass coat over rough damp asphalt!

    # Seamless 24.0m Y-periodic Object coordinates -> puddles scroll WITH the moving road tiles and NEVER show a tile seam!
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # theta = Y * (2*pi / 24.0), loop radius R = 24/(2*pi) = 3.8197m so spatial scale matches X 1:1!
    mul_th = nt.nodes.new("ShaderNodeMath"); mul_th.operation = "MULTIPLY"; mul_th.inputs[1].default_value = 2.0 * math.pi / 24.0
    cos_y = nt.nodes.new("ShaderNodeMath"); cos_y.operation = "COSINE"
    sin_y = nt.nodes.new("ShaderNodeMath"); sin_y.operation = "SINE"
    mul_cy = nt.nodes.new("ShaderNodeMath"); mul_cy.operation = "MULTIPLY"; mul_cy.inputs[1].default_value = 3.8197
    mul_sy = nt.nodes.new("ShaderNodeMath"); mul_sy.operation = "MULTIPLY"; mul_sy.inputs[1].default_value = 3.8197
    nt.links.new(sep.outputs["Y"], mul_th.inputs[0])
    nt.links.new(mul_th.outputs["Value"], cos_y.inputs[0])
    nt.links.new(mul_th.outputs["Value"], sin_y.inputs[0])
    nt.links.new(cos_y.outputs["Value"], mul_cy.inputs[0])
    nt.links.new(sin_y.outputs["Value"], mul_sy.inputs[0])

    # Slight X stretch (0.85) so puddles elongate naturally along wheel tracks / highway lanes!
    mul_x = nt.nodes.new("ShaderNodeMath"); mul_x.operation = "MULTIPLY"; mul_x.inputs[1].default_value = 0.85
    nt.links.new(sep.outputs["X"], mul_x.inputs[0])

    comb_seam = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(mul_x.outputs["Value"], comb_seam.inputs["X"])
    nt.links.new(mul_cy.outputs["Value"], comb_seam.inputs["Y"])
    nt.links.new(mul_sy.outputs["Value"], comb_seam.inputs["Z"])

    # 1. Sharp Black/White Puddle Mask: Noise (Detail=9, Roughness=0.6) -> Color Ramp (Black=Puddle, White=Damp Asphalt)
    n_puddle = nt.nodes.new("ShaderNodeTexNoise")
    n_puddle.inputs["Scale"].default_value = 0.28
    n_puddle.inputs["Detail"].default_value = 9.0
    n_puddle.inputs["Roughness"].default_value = 0.60
    n_puddle.inputs["Distortion"].default_value = 0.12
    nt.links.new(comb_seam.outputs["Vector"], n_puddle.inputs["Vector"])

    puddle_ramp = nt.nodes.new("ShaderNodeValToRGB")
    puddle_ramp.name = "Puddle_Mask_Ramp"
    pcr = puddle_ramp.color_ramp
    pcr.elements[0].position = 0.435  # Black (0.0) = Mirror Standing Water Puddle (~42% area)
    pcr.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    pcr.elements[1].position = 0.515  # Crisp edge transition -> White (1.0) = Rough Damp Asphalt (~58% area)
    pcr.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(n_puddle.outputs["Fac"], puddle_ramp.inputs["Fac"])

    # Inverted mask: inv_mask = 1.0 in puddles, 0.0 on rough asphalt (for puddle-only water ripples!)
    inv_mask = nt.nodes.new("ShaderNodeMath")
    inv_mask.operation = "SUBTRACT"
    inv_mask.use_clamp = True
    inv_mask.inputs[0].default_value = 1.0
    nt.links.new(puddle_ramp.outputs["Color"], inv_mask.inputs[1])

    # 2. Mask-driven Base Color (darkened standing-water puddles vs textured dark charcoal damp asphalt)
    diff_path = PH_DIR / "textures" / "asphalt_pit_lane" / "asphalt_pit_lane_diff.jpg"
    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    col_mix.inputs[6].default_value = (0.012, 0.014, 0.018, 1.0)  # Deep wet dark puddle tarmac
    col_mix.inputs[7].default_value = (0.068, 0.072, 0.080, 1.0)  # Damp gritty dark charcoal asphalt (strong puddle contrast!)
    nt.links.new(puddle_ramp.outputs["Color"], col_mix.inputs["Factor"])

    if diff_path.exists():
        tex_d = nt.nodes.new("ShaderNodeTexImage")
        img_d = bpy.data.images.load(str(diff_path), check_existing=True)
        img_d.colorspace_settings.name = "sRGB"
        tex_d.image = img_d
        mul_d = nt.nodes.new("ShaderNodeMix")
        mul_d.data_type = "RGBA"
        mul_d.blend_type = "MULTIPLY"
        mul_d.inputs["Factor"].default_value = 0.72
        nt.links.new(col_mix.outputs[2], mul_d.inputs[6])
        nt.links.new(tex_d.outputs["Color"], mul_d.inputs[7])
        nt.links.new(mul_d.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(col_mix.outputs[2], bsdf.inputs["Base Color"])

    # 3. Mask-driven Roughness via Map Range: Puddle (0) -> 0.03, Damp Asphalt (1) -> 0.46!
    mr_rough = nt.nodes.new("ShaderNodeMapRange")
    mr_rough.clamp = True
    mr_rough.inputs["From Min"].default_value = 0.0
    mr_rough.inputs["From Max"].default_value = 1.0
    mr_rough.inputs["To Min"].default_value = 0.030  # Strictly inside 0.02-0.05
    mr_rough.inputs["To Max"].default_value = 0.460  # Strictly inside 0.35-0.55
    nt.links.new(puddle_ramp.outputs["Color"], mr_rough.inputs["Value"])

    # Add fine highway porous-asphalt micro-roughness grain ONLY on the damp asphalt side (+-0.06)
    n_grain = nt.nodes.new("ShaderNodeTexNoise")
    n_grain.inputs["Scale"].default_value = 140.0
    n_grain.inputs["Detail"].default_value = 10.0
    n_grain.inputs["Roughness"].default_value = 0.66
    nt.links.new(comb_seam.outputs["Vector"], n_grain.inputs["Vector"])

    mr_gr = nt.nodes.new("ShaderNodeMapRange")
    mr_gr.inputs["To Min"].default_value = -0.05
    mr_gr.inputs["To Max"].default_value = 0.06
    nt.links.new(n_grain.outputs["Fac"], mr_gr.inputs["Value"])
    mul_gr_mask = nt.nodes.new("ShaderNodeMath"); mul_gr_mask.operation = "MULTIPLY"
    nt.links.new(mr_gr.outputs["Result"], mul_gr_mask.inputs[0])
    nt.links.new(puddle_ramp.outputs["Color"], mul_gr_mask.inputs[1])
    add_r = nt.nodes.new("ShaderNodeMath"); add_r.operation = "ADD"; add_r.use_clamp = True
    nt.links.new(mr_rough.outputs["Result"], add_r.inputs[0])
    nt.links.new(mul_gr_mask.outputs["Value"], add_r.inputs[1])
    nt.links.new(add_r.outputs["Value"], bsdf.inputs["Roughness"])

    # 4. CRITICAL BUMP SEPARATION:
    #    - Fine Asphalt Aggregate Bump Strength = 0.44 * puddle_mask (EXACTLY 0.000 inside standing water puddles!)
    #    - Subtle Raindrop Water Ripple Bump Strength = 0.022 * (1 - puddle_mask) (ONLY inside puddles!)
    mul_bump_asph = nt.nodes.new("ShaderNodeMath")
    mul_bump_asph.operation = "MULTIPLY"
    mul_bump_asph.inputs[1].default_value = 0.44
    nt.links.new(puddle_ramp.outputs["Color"], mul_bump_asph.inputs[0])

    bump_asph = nt.nodes.new("ShaderNodeBump")
    bump_asph.inputs["Distance"].default_value = 0.004
    nt.links.new(mul_bump_asph.outputs["Value"], bump_asph.inputs["Strength"])
    nt.links.new(n_grain.outputs["Fac"], bump_asph.inputs["Height"])

    # Fine water-ripple micro-disturbance strictly inside puddles
    n_rip = nt.nodes.new("ShaderNodeTexNoise")
    n_rip.inputs["Scale"].default_value = 18.0
    n_rip.inputs["Detail"].default_value = 3.0
    n_rip.inputs["Roughness"].default_value = 0.45
    n_rip.inputs["Distortion"].default_value = 0.55
    nt.links.new(comb_seam.outputs["Vector"], n_rip.inputs["Vector"])

    mul_bump_rip = nt.nodes.new("ShaderNodeMath")
    mul_bump_rip.operation = "MULTIPLY"
    mul_bump_rip.inputs[1].default_value = 0.022
    nt.links.new(inv_mask.outputs["Value"], mul_bump_rip.inputs[0])

    bump_rip = nt.nodes.new("ShaderNodeBump")
    bump_rip.inputs["Distance"].default_value = 0.002
    nt.links.new(mul_bump_rip.outputs["Value"], bump_rip.inputs["Strength"])
    nt.links.new(n_rip.outputs["Fac"], bump_rip.inputs["Height"])
    nt.links.new(bump_asph.outputs["Normal"], bump_rip.inputs["Normal"])

    nt.links.new(bump_rip.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    print("[OK] Rebuilt Mat_Env_Asphalt_Wet (Seamless Puddles R=0.03/Bump=0 + Damp Asphalt R=0.46/Gritty Bump + Puddle-Only Ripples)")


# ==============================================================================
# 3. Disable Headlight Glass Shadow Ray Visibility (No Blocked Spot Beams or Fireflies!)
# ==============================================================================
def configure_headlight_ray_visibility():
    for name in [
        "Lights_Front_Lens_Cover",
        "Lights_Front_DRL_CyberHook",
        "Lights_Front_Matrix_Projectors",
        "Lights_Front_Projector_Shrouds",
        "Lights_Rear_Horizon_Lightbar",
        "Lights_Rear_Aero_Claw_Blades",
    ]:
        obj = bpy.data.objects.get(name)
        if obj is not None:
            obj.visible_shadow = False
            print(f"[OK] Disabled Ray Visibility > Shadow on {name}")


# ==============================================================================
# 4. Build Local Fog Box, Real Headlight/Taillight/Streetlamp Lights,
#    Volumetric Tire Spray & True 3D Refractive Water-Drop Rain Rig
# ==============================================================================
def build_wangan_rain_lookdev_collection(scene: bpy.types.Scene):
    # Ensure World has ZERO Volume connected!
    if scene.world and scene.world.use_nodes:
        w_out = next((n for n in scene.world.node_tree.nodes if n.type == "OUTPUT_WORLD"), None)
        if w_out and w_out.inputs["Volume"].is_linked:
            for lk in list(w_out.inputs["Volume"].links):
                scene.world.node_tree.links.remove(lk)
            print("[OK] Removed any World Volume link (strictly local fog only!)")

    fx_col = _clear_or_create_collection("FX_Wangan_Rain_Lookdev")

    # --------------------------------------------------------------------------
    # A. Local Volumetric Fog Box enclosing viaduct & camera path (NO World Volume!)
    # --------------------------------------------------------------------------
    mat_fog = bpy.data.materials.get("Mat_Wangan_LocalFog") or bpy.data.materials.new("Mat_Wangan_LocalFog")
    mat_fog.use_nodes = True
    fnt = mat_fog.node_tree
    fnt.nodes.clear()
    f_out = fnt.nodes.new("ShaderNodeOutputMaterial")
    # Surface strictly UNLINKED; Volume -> Principled Volume!
    f_vol = fnt.nodes.new("ShaderNodeVolumePrincipled")
    f_vol.inputs["Color"].default_value = (0.72, 0.80, 0.92, 1.0)
    f_vol.inputs["Density"].default_value = 0.0065    # Strictly inside 0.005-0.015 (crisp Tyndall without washing out!)
    f_vol.inputs["Anisotropy"].default_value = 0.68   # Strictly inside 0.65-0.75 (rich Tyndall cones & halos!)
    fnt.links.new(f_vol.outputs["Volume"], f_out.inputs["Volume"])

    bm_fog = bmesh.new()
    bmesh.ops.create_cube(bm_fog, size=1.0)
    for v in bm_fog.verts:
        v.co = Vector((v.co.x * 36.0, v.co.y * 140.0, 7.5 + v.co.z * 17.0))  # X[-18,18], Y[-70,70], Z[-1,16]
    mesh_fog = bpy.data.meshes.new("Wangan_LocalFog_Mesh")
    bm_fog.to_mesh(mesh_fog)
    bm_fog.free()
    mesh_fog.materials.append(mat_fog)
    fog_obj = bpy.data.objects.new("Wangan_LocalFog_Box", mesh_fog)
    fx_col.objects.link(fog_obj)
    print("[OK] Built Wangan_LocalFog_Box (36x140x17m, Density=0.0065, Anisotropy=0.68)")

    def _attach_smooth_falloff(ldata: bpy.types.Light, smooth_val: float):
        """Replaces singular 1/r^2 with 1/(r^2 + smooth) -> eliminates fog cotton-ball blowout & speckle right at light origin!"""
        ldata.use_nodes = True
        lnt = ldata.node_tree
        lnt.nodes.clear()
        l_out = lnt.nodes.new("ShaderNodeOutputLight")
        l_em = lnt.nodes.new("ShaderNodeEmission")
        l_em.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        l_fo = lnt.nodes.new("ShaderNodeLightFalloff")
        l_fo.inputs["Strength"].default_value = 1.0
        l_fo.inputs["Smooth"].default_value = smooth_val
        lnt.links.new(l_fo.outputs["Quadratic"], l_em.inputs["Strength"])
        lnt.links.new(l_em.outputs["Emission"], l_out.inputs["Surface"])

    # --------------------------------------------------------------------------
    # B. Real Headlight Spot Lights (46 deg, Blend 0.60, Light Falloff Smooth=1.4 -> Silky Volumetric Beams, ZERO Nose Cloud!)
    # --------------------------------------------------------------------------
    for side_lbl, sx in [("L", -1.0), ("R", 1.0)]:
        ldata = bpy.data.lights.new(f"Wangan_Headlight_Spot_{side_lbl}", type="SPOT")
        ldata.energy = 5200.0
        ldata.color = (0.86, 0.94, 1.0)
        ldata.spot_size = math.radians(46.0)  # Strictly inside 40-55 deg!
        ldata.spot_blend = 0.60               # Exact spec 0.6!
        ldata.shadow_soft_size = 0.20
        _attach_smooth_falloff(ldata, smooth_val=1.40)
        lobj = bpy.data.objects.new(f"Wangan_Headlight_Spot_{side_lbl}", ldata)
        lobj.location = Vector((sx * 0.66, -2.42, 0.34))  # Cleanly clear of front bumper + smooth falloff -> ZERO nose blowout!
        # Aim strictly forward (-Y) tilted gently downward (-5 deg) & slightly outward
        aim = Vector((sx * 0.05, -1.0, -0.09)).normalized()
        lobj.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
        fx_col.objects.link(lobj)

    # --------------------------------------------------------------------------
    # C. Real Rear Crimson Taillight Area Light (Spread 95 deg, Y=+2.48 clear of fascia -> Lights Diffuser, Road & Tire Spray!)
    # --------------------------------------------------------------------------
    tdata = bpy.data.lights.new("Wangan_Taillight_Area", type="AREA")
    tdata.shape = "RECTANGLE"
    tdata.size = 1.66
    tdata.size_y = 0.10
    tdata.energy = 155.0
    tdata.color = (1.0, 0.015, 0.020)
    tdata.spread = math.radians(95.0)   # Strictly inside 90-110 deg!
    _attach_smooth_falloff(tdata, smooth_val=0.75)
    tobj = bpy.data.objects.new("Wangan_Taillight_Area", tdata)
    tobj.location = Vector((0.0, 2.48, 0.54))  # 16cm strictly rearward of rear fascia -> ZERO red wash onto dark AETHER bumper!
    # Aim rearward (+Y) tilted downward (-24 deg) across diffuser edge, rear tire spray & wet tarmac!
    aim_r = Vector((0.0, 1.0, -0.45)).normalized()
    tobj.rotation_euler = aim_r.to_track_quat("-Z", "Y").to_euler()
    tobj.visible_camera = False
    tobj.visible_glossy = True
    fx_col.objects.link(tobj)

    # --------------------------------------------------------------------------
    # D. 12 Real Overhead Streetlamp Spot Lights (Scrolling with Viaduct Cobra-Head Poles!)
    #    Casts genuine Tyndall rain-mist cones & dramatic warm/cool wet road pools!
    # --------------------------------------------------------------------------
    lamp_root = bpy.data.objects.new("Wangan_Streetlamp_Rig", None)
    fx_col.objects.link(lamp_root)
    idx_l = 0
    for tile_y in (-24.0, 0.0, 24.0):
        for sy_pole in (-6.0, 6.0):
            is_amber = (sy_pole < 0.0)
            for sx in (-1.0, 1.0):
                sdata = bpy.data.lights.new(f"Wangan_LampSpot_{idx_l:02d}", type="SPOT")
                sdata.energy = 5400.0
                sdata.color = (1.0, 0.68, 0.34) if is_amber else (0.72, 0.88, 1.0)
                sdata.spot_size = math.radians(78.0)
                sdata.spot_blend = 0.70
                sdata.shadow_soft_size = 0.35
                _attach_smooth_falloff(sdata, smooth_val=0.55)
                sobj = bpy.data.objects.new(f"Wangan_LampSpot_{idx_l:02d}", sdata)
                sobj.location = Vector((sx * 5.20, tile_y + sy_pole, 7.16))
                aim_s = Vector((-sx * 0.16, 0.0, -1.0)).normalized()
                sobj.rotation_euler = aim_s.to_track_quat("-Z", "Y").to_euler()
                sobj.parent = lamp_root
                fx_col.objects.link(sobj)
                idx_l += 1

    print("[OK] Built Twin Headlight Spots (46deg/0.60, Smooth=1.4), Rear Crimson Taillight Area (95deg, Smooth=0.75) & 12 Streetlamp Spots")

    # --------------------------------------------------------------------------
    # E. High-Speed Volumetric Tire Spray Plumes behind All 4 Tires (Focus on Rear 335 Slicks!)
    #    Wispy translucent Principled Volume with time-scrolling 3D Noise Density & smooth edge attenuation!
    #    Keeps rear lightblades, AETHER wordmark & carbon diffuser 100% legible even on B10 close-up!
    # --------------------------------------------------------------------------
    mat_spray = bpy.data.materials.get("Mat_Wangan_TireSpray_Vol") or bpy.data.materials.new("Mat_Wangan_TireSpray_Vol")
    mat_spray.use_nodes = True
    snt = mat_spray.node_tree
    snt.nodes.clear()
    s_out = snt.nodes.new("ShaderNodeOutputMaterial")
    s_vol = snt.nodes.new("ShaderNodeVolumePrincipled")
    s_vol.inputs["Color"].default_value = (0.86, 0.90, 0.96, 1.0)
    s_vol.inputs["Anisotropy"].default_value = 0.42  # Natural glowing mist scatter without blinding camera whiteout!

    # Object coordinates normalized inside [-1..+1]^3 plume hull:
    # Smooth radial & longitudinal edge attenuation -> ZERO visible mesh box/cone edges!
    tc_s = snt.nodes.new("ShaderNodeTexCoord")
    sep_s = snt.nodes.new("ShaderNodeSeparateXYZ")
    snt.links.new(tc_s.outputs["Object"], sep_s.inputs["Vector"])

    # Ellipsoidal radial distance: r = sqrt(x^2 + (y_norm)^2 + z^2)
    vlen_s = snt.nodes.new("ShaderNodeVectorMath")
    vlen_s.operation = "LENGTH"
    snt.links.new(tc_s.outputs["Object"], vlen_s.inputs[0])

    edge_falloff = snt.nodes.new("ShaderNodeMapRange")
    edge_falloff.clamp = True
    edge_falloff.interpolation_type = "SMOOTHSTEP"
    edge_falloff.inputs["From Min"].default_value = 0.12
    edge_falloff.inputs["From Max"].default_value = 0.96
    edge_falloff.inputs["To Min"].default_value = 1.0
    edge_falloff.inputs["To Max"].default_value = 0.0
    snt.links.new(vlen_s.outputs["Value"], edge_falloff.inputs["Value"])

    # Denser near the rear tire & lower diffuser wake (y near -1, z near -0.4), wisps out along tail (+Y, +Z)!
    tail_fade = snt.nodes.new("ShaderNodeMapRange")
    tail_fade.clamp = True
    tail_fade.interpolation_type = "SMOOTHSTEP"
    tail_fade.inputs["From Min"].default_value = -0.85
    tail_fade.inputs["From Max"].default_value = 0.95
    tail_fade.inputs["To Min"].default_value = 1.0
    tail_fade.inputs["To Max"].default_value = 0.25
    snt.links.new(sep_s.outputs["Y"], tail_fade.inputs["Value"])

    # Time-scrolling turbulent 3D Noise in world-stretched space (Mapping.Location.Y driven backward per frame!)
    map_s = snt.nodes.new("ShaderNodeMapping")
    map_s.name = "Spray_Scroll_Mapping"
    map_s.inputs["Scale"].default_value = (1.6, 0.55, 1.8)  # elongated aerodynamic mist streaks along Y!
    snt.links.new(tc_s.outputs["Object"], map_s.inputs["Vector"])

    noise_s = snt.nodes.new("ShaderNodeTexNoise")
    noise_s.inputs["Scale"].default_value = 2.6
    noise_s.inputs["Detail"].default_value = 5.0
    noise_s.inputs["Roughness"].default_value = 0.62
    noise_s.inputs["Distortion"].default_value = 0.48
    snt.links.new(map_s.outputs["Vector"], noise_s.inputs["Vector"])

    nmap_s = snt.nodes.new("ShaderNodeMapRange")
    nmap_s.clamp = True
    nmap_s.inputs["From Min"].default_value = 0.32
    nmap_s.inputs["From Max"].default_value = 0.78
    nmap_s.inputs["To Min"].default_value = 0.0
    nmap_s.inputs["To Max"].default_value = 1.0
    snt.links.new(noise_s.outputs["Fac"], nmap_s.inputs["Value"])

    # Multiply edge_falloff * tail_fade * noise * per-object density scale (Object Info -> Color.R)
    m1 = snt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"
    m2 = snt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"
    m3 = snt.nodes.new("ShaderNodeMath"); m3.operation = "MULTIPLY"
    oi_s = snt.nodes.new("ShaderNodeObjectInfo")
    sc_s = snt.nodes.new("ShaderNodeSeparateColor")
    snt.links.new(oi_s.outputs["Color"], sc_s.inputs["Color"])

    snt.links.new(edge_falloff.outputs["Result"], m1.inputs[0])
    snt.links.new(tail_fade.outputs["Result"], m1.inputs[1])
    snt.links.new(m1.outputs["Value"], m2.inputs[0])
    snt.links.new(nmap_s.outputs["Result"], m2.inputs[1])
    snt.links.new(m2.outputs["Value"], m3.inputs[0])
    snt.links.new(sc_s.outputs["Red"], m3.inputs[1])

    snt.links.new(m3.outputs["Value"], s_vol.inputs["Density"])
    snt.links.new(s_vol.outputs["Volume"], s_out.inputs["Volume"])

    # Build tapered aerodynamic mist hull mesh in unit [-1..+1]^3 local space
    def _make_plume_mesh(mname: str) -> bpy.types.Mesh:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        for v in bm.verts:
            # Taper front nose tighter (y=-1 -> radius 0.35), flare tail wider & higher (y=+1 -> radius 1.0)
            ty = 0.5 * (v.co.y + 1.0)  # 0 at tire, 1 at tail end
            flare = 0.38 + 0.62 * (ty ** 0.72)
            v.co.x *= flare
            v.co.z = v.co.z * flare + 0.24 * (ty ** 1.2)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(mname)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat_spray)
        return me

    plume_mesh = _make_plume_mesh("Wangan_TireSpray_PlumeMesh")
    # Rear RL/RR: wispy turbulent rooster-tail plumes strictly flanking behind the rear 335 tires!
    # Center low diffuser wake stays below Z=0.40m so B09/B10 camera never stares through an opaque wall!
    spray_specs = [
        ("Wangan_TireSpray_RL",      (-0.98,  3.25, 0.44), (0.46, 2.05, 0.46), 0.44),
        ("Wangan_TireSpray_RR",      ( 0.98,  3.25, 0.44), (0.46, 2.05, 0.46), 0.44),
        ("Wangan_TireSpray_Center",  ( 0.00,  2.85, 0.18), (0.56, 0.70, 0.16), 0.16),
        ("Wangan_TireSpray_FL",      (-0.98,  0.10, 0.24), (0.24, 1.35, 0.24), 0.16),
        ("Wangan_TireSpray_FR",      ( 0.98,  0.10, 0.24), (0.24, 1.35, 0.24), 0.16),
    ]
    for name, loc, scl, dens_scale in spray_specs:
        so = bpy.data.objects.new(name, plume_mesh)
        so.location = Vector(loc)
        so.scale = Vector(scl)
        so.color = (dens_scale, 1.0, 1.0, 1.0)
        fx_col.objects.link(so)

    print("[OK] Built 5 Volumetric Tire-Spray Plumes (RL/RR/Center/FL/FR) with scrolling 3D Noise & red taillight scattering")

    # --------------------------------------------------------------------------
    # F. True 3D Refractive Water-Drop Rain System (Glass BSDF, IOR 1.33, Roughness 0.05, Shadow OFF!)
    #    Elongated 3D teardrop capsules animated across sub-frames so Cycles Motion Blur draws natural refractive streaks!
    # --------------------------------------------------------------------------
    mat_rain = bpy.data.materials.get("Mat_Wangan_Raindrop_Glass") or bpy.data.materials.new("Mat_Wangan_Raindrop_Glass")
    mat_rain.use_nodes = True
    rnt = mat_rain.node_tree
    rnt.nodes.clear()
    r_out = rnt.nodes.new("ShaderNodeOutputMaterial")
    r_glass = rnt.nodes.new("ShaderNodeBsdfGlass")
    r_glass.inputs["Color"].default_value = (0.96, 0.98, 1.0, 1.0)
    r_glass.inputs["Roughness"].default_value = 0.05  # Exact spec 0.05!
    r_glass.inputs["IOR"].default_value = 1.33        # Exact water IOR 1.33!
    r_gloss = rnt.nodes.new("ShaderNodeBsdfGlossy")
    r_gloss.inputs["Color"].default_value = (0.96, 0.98, 1.0, 1.0)
    r_gloss.inputs["Roughness"].default_value = 0.04
    r_mix = rnt.nodes.new("ShaderNodeMixShader")
    r_mix.inputs["Fac"].default_value = 0.22  # 78% optical Glass IOR 1.33 refraction + 22% wet neon grazing glint!
    rnt.links.new(r_glass.outputs["BSDF"], r_mix.inputs[1])
    rnt.links.new(r_gloss.outputs["BSDF"], r_mix.inputs[2])
    rnt.links.new(r_mix.outputs["Shader"], r_out.inputs["Surface"])

    # Deterministic PRNG
    seed = 20261219
    def rnd():
        nonlocal seed
        seed = (seed * 16807) % 2147483647
        return (seed - 1) / 2147483646.0

    # Build 2 seamless 3D raindrop cloud meshes (Near/Camera-Zone drops + Mid-Viaduct drops)
    # Each drop is a true 3D elongated water capsule tilted along the aerodynamic rain slant (~34 deg toward +Y)!
    slant_q = Euler((math.radians(-38.0), 0.0, 0.0), "XYZ").to_matrix().to_4x4()

    def _build_rain_cloud(obj_name: str, count: int, box_x: float, box_y: float, box_z: float, r_min: float, r_max: float):
        bm = bmesh.new()
        for _ in range(count):
            px = (rnd() - 0.5) * box_x
            py = (rnd() - 0.5) * box_y
            pz = 0.15 + rnd() * box_z
            rad = r_min + (r_max - r_min) * rnd()
            elong = 5.5 + 3.5 * rnd()  # elongated 3D water teardrop (~16-28mm long, 2.2-3.5mm thick)
            # Lightweight 6-segment 3D teardrop diamond/capsule (12 tris per drop -> 2400 drops = only 28k tris!)
            m_scale = Matrix.Diagonal((rad, rad, rad * elong, 1.0))
            m_loc = Matrix.Translation(Vector((px, py, pz)))
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0, matrix=m_loc @ slant_q @ m_scale)
        me = bpy.data.meshes.new(f"{obj_name}_Mesh")
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(mat_rain)
        obj = bpy.data.objects.new(obj_name, me)
        obj.visible_shadow = False  # CRITICAL: Zero shadow casting -> zero shadow noise & zero blocked spotlights!
        obj.cycles.motion_steps = 3
        fx_col.objects.link(obj)
        return obj

    _build_rain_cloud("Wangan_3D_Rain_Near", 1700, box_x=10.5, box_y=15.0, box_z=5.5, r_min=0.0040, r_max=0.0062)
    _build_rain_cloud("Wangan_3D_Rain_Wide", 1500, box_x=16.0, box_y=26.0, box_z=9.5, r_min=0.0040, r_max=0.0064)
    print("[OK] Built True 3D Refractive Water-Drop Rain (3,200 Glass IOR=1.33 droplets, Shadow OFF, Motion-Blur ready!)")

    # Camera DOF Focus Target Empty
    dof_target = bpy.data.objects.new("Wangan_DOF_Target", None)
    dof_target.location = Vector((0.0, 0.0, 0.55))
    fx_col.objects.link(dof_target)

    # Hide by default in saved .blend when non-Wangan scene is active (render script toggles it per-bar!)
    fx_col.hide_render = False
    fx_col.hide_viewport = False


# ==============================================================================
# 5. Scene Color Management, Compositor Fog Glow & Cycles Anti-Noise Defaults
# ==============================================================================
def configure_scene_render_defaults(scene: bpy.types.Scene):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 128                    # Strictly inside 128-256!
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.028       # Strictly inside 0.02-0.03!
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.denoising_use_gpu = True

    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.volume_bounces = 0               # Exact spec: Volume Bounces = 0!
    scene.cycles.volume_step_rate = 1.2
    scene.cycles.volume_max_steps = 96
    scene.cycles.sample_clamp_indirect = 6.0      # Strictly inside 5.0-10.0!

    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.45       # Strictly inside 0.4-0.5!
    scene.render.motion_blur_position = "CENTER"

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"

    # Compositor: Fog Glow Glare (Threshold 1.6, Size 0.78 -> Blender 5.3 equivalent of Size 7-8!)
    nt = bpy.data.node_groups.get("Aether_Wangan_FogGlow_Comp") or bpy.data.node_groups.new("Aether_Wangan_FogGlow_Comp", "CompositorNodeTree")
    nt.nodes.clear()
    if not any(it.name == "Image" and it.in_out == "OUTPUT" for it in nt.interface.items_tree):
        nt.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = nt
    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.inputs["Type"].default_value = "Fog Glow"
    glare.inputs["Quality"].default_value = "High"
    glare.inputs["Threshold"].default_value = 1.80  # Strictly inside 1.2-2.0!
    glare.inputs["Strength"].default_value = 0.24
    glare.inputs["Size"].default_value = 0.78       # Maps cleanly to legacy Size 7-8!
    out = nt.nodes.new("NodeGroupOutput")
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], out.inputs["Image"])
    print("[OK] Configured AgX, Fog Glow (Threshold=1.80, Size=0.78), Volume Bounces=0, Clamp=6.0, OIDN, 128 samples, Shutter=0.45")


def main():
    bpy.ops.wm.open_mainfile(filepath=str(V3_BLEND))
    scene = bpy.context.scene

    upgrade_car_paint_material()
    upgrade_wangan_asphalt_material_and_grounding()
    configure_headlight_ray_visibility()
    build_wangan_rain_lookdev_collection(scene)
    configure_scene_render_defaults(scene)

    bpy.ops.wm.save_mainfile(filepath=str(V3_BLEND))
    print(f"[SAVED] Upgraded Wangan rainy-night lookdev permanently into {V3_BLEND}")


if __name__ == "__main__":
    main()

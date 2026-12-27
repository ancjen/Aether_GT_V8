"""
Calibrated PBR Material Library for Blender 5.3 (Principled BSDF v2 + AgX).
Tuned for realistic automotive studio lighting contrast:
- Deep Liquid Titanium-Silver Metallic Clearcoat Car Paint
- Authentic Dark Twill Carbon Fiber
- Deep Smoky Tinted Laminated Canopy Glass
- Matte Black Motorsport Tire Rubber
- High-Luminance Front Ice-White / Amber & Rear Ruby-Crimson Emissive LEDs
"""

import bpy


def _new_mat(name: str):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (500, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (150, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def build_materials() -> dict:
    mats = {}

    # 1. Metallic Car Paint: Liquid Titanium Gunmetal Silver with Flake & Gloss Clearcoat
    mat, nt, bsdf, _ = _new_mat("Mat_CarPaint_Metallic")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-750, 0)

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-520, 80)
    vor.inputs["Scale"].default_value = 4600.0
    vor.inputs["Randomness"].default_value = 1.0
    nt.links.new(tex_coord.outputs["Object"], vor.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-260, 140)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.136, 0.152, 0.178, 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.168, 0.186, 0.216, 1.0)
    nt.links.new(vor.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    flake_rough = nt.nodes.new("ShaderNodeMapRange")
    flake_rough.location = (-220, -100)
    flake_rough.inputs["From Min"].default_value = 0.0
    flake_rough.inputs["From Max"].default_value = 1.0
    flake_rough.inputs["To Min"].default_value = 0.17
    flake_rough.inputs["To Max"].default_value = 0.22
    nt.links.new(vor.outputs["Distance"], flake_rough.inputs["Value"])
    nt.links.new(flake_rough.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = 0.93
    bsdf.inputs["Specular IOR Level"].default_value = 0.55
    bsdf.inputs["Coat Weight"].default_value = 1.0
    bsdf.inputs["Coat Roughness"].default_value = 0.014
    bsdf.inputs["Coat IOR"].default_value = 1.55
    mats["paint"] = mat

    # 2. Accent Secondary Paint: Deep Obsidian Black Metallic
    mat, nt, bsdf, _ = _new_mat("Mat_Paint_Obsidian_Metallic")
    bsdf.inputs["Base Color"].default_value = (0.010, 0.011, 0.014, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.75
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Coat Weight"].default_value = 0.90
    bsdf.inputs["Coat Roughness"].default_value = 0.025
    bsdf.inputs["Coat IOR"].default_value = 1.52
    mats["obsidian"] = mat

    # 3. Exposed Carbon Fiber (deep dark diagonal twill weave + satin clearcoat)
    mat, nt, bsdf, _ = _new_mat("Mat_Aero_Carbon_Fiber")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-820, 0)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-620, 0)
    mapping.inputs["Scale"].default_value = (150.0, 150.0, 150.0)
    mapping.inputs["Rotation"].default_value = (0.0, 0.0, 0.785398)
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-400, 80)
    wave.wave_type = "BANDS"
    wave.bands_direction = "DIAGONAL"
    wave.inputs["Scale"].default_value = 12.0
    nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])

    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.location = (-180, 140)
    cr.color_ramp.elements[0].color = (0.007, 0.008, 0.010, 1.0)
    cr.color_ramp.elements[1].color = (0.024, 0.026, 0.030, 1.0)
    nt.links.new(wave.outputs["Fac"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-140, -130)
    bump.inputs["Strength"].default_value = 0.09
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = 0.18
    bsdf.inputs["Roughness"].default_value = 0.30
    bsdf.inputs["Anisotropic"].default_value = 0.40
    bsdf.inputs["Coat Weight"].default_value = 0.35
    bsdf.inputs["Coat Roughness"].default_value = 0.12
    mats["carbon"] = mat

    # 4. Crystal-Clear Smoked Automotive Canopy Glass (Zero-Haze Optical Fresnel Shader!)
    # Eliminates milky diffuse fog: front-on clearly reveals GT3 interior, grazing angles show razor sky reflections!
    mat, nt, bsdf, out = _new_mat("Mat_Cabin_Dark_Glass")
    nt.nodes.remove(bsdf)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.48, 0.54, 0.60, 1.0)
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (0.94, 0.97, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = 0.012
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.18
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 0.06
    mr.inputs["To Max"].default_value = 0.88
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mix_sh.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    mats["glass"] = mat

    # 5. Emissive Front LED DRL (Crisp Ice-White)
    mat, nt, bsdf, _ = _new_mat("Mat_LED_Front_White")
    bsdf.inputs["Base Color"].default_value = (0.90, 0.96, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Emission Color"].default_value = (0.85, 0.94, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 18.0
    mats["led_white"] = mat

    # 6. Emissive GT3 Endurance Amber LED Accent
    mat, nt, bsdf, _ = _new_mat("Mat_LED_Front_Amber")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.48, 0.04, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.42, 0.02, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 14.0
    mats["led_amber"] = mat

    # 7. Emissive Rear Horizon Tail LED & Rain Light (Deep Ruby-Crimson)
    mat, nt, bsdf, _ = _new_mat("Mat_LED_Rear_Crimson")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.02, 0.03, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.015, 0.025, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 22.0
    mats["led_red"] = mat

    # 8. Forged Multi-Spoke Rim Alloy (Satin Champagne-Titanium)
    mat, nt, bsdf, _ = _new_mat("Mat_Rim_Forged_Alloy")
    bsdf.inputs["Base Color"].default_value = (0.42, 0.39, 0.34, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Roughness"].default_value = 0.19
    bsdf.inputs["Anisotropic"].default_value = 0.35
    bsdf.inputs["Coat Weight"].default_value = 0.30
    bsdf.inputs["Coat Roughness"].default_value = 0.08
    mats["rim"] = mat

    # 9. Motorsport Semi-Slick Tire Rubber (Deep Matte Vulcanized Black)
    mat, nt, bsdf, _ = _new_mat("Mat_Tire_Rubber")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-620, -60)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-400, -60)
    noise.inputs["Scale"].default_value = 320.0
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-160, -100)
    bump.inputs["Strength"].default_value = 0.05
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Base Color"].default_value = (0.009, 0.009, 0.010, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.72
    bsdf.inputs["Specular IOR Level"].default_value = 0.18
    mats["tire"] = mat

    # 10. Carbon-Ceramic Brake Rotor
    mat, nt, bsdf, _ = _new_mat("Mat_Brake_CarbonCeramic")
    bsdf.inputs["Base Color"].default_value = (0.085, 0.083, 0.080, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.65
    bsdf.inputs["Roughness"].default_value = 0.30
    bsdf.inputs["Anisotropic"].default_value = 0.65
    mats["rotor"] = mat

    # 11. Anodized Racing Crimson Brake Caliper
    mat, nt, bsdf, _ = _new_mat("Mat_Caliper_Crimson")
    bsdf.inputs["Base Color"].default_value = (0.55, 0.018, 0.024, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.84
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Coat Weight"].default_value = 0.85
    bsdf.inputs["Coat Roughness"].default_value = 0.05
    mats["caliper_red"] = mat

    # 12. Anodized Blue Center-Lock Nut
    mat, nt, bsdf, _ = _new_mat("Mat_CenterLock_Blue")
    bsdf.inputs["Base Color"].default_value = (0.025, 0.22, 0.68, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.90
    bsdf.inputs["Roughness"].default_value = 0.20
    mats["lock_blue"] = mat

    # 13. Heat-Tinted Titanium Exhaust
    mat, nt, bsdf, _ = _new_mat("Mat_Exhaust_Titanium")
    bsdf.inputs["Base Color"].default_value = (0.44, 0.40, 0.48, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.98
    bsdf.inputs["Roughness"].default_value = 0.16
    bsdf.inputs["Thin Film Thickness"].default_value = 390.0
    bsdf.inputs["Thin Film IOR"].default_value = 1.65
    mats["titanium"] = mat

    # 14. Satin Black Grille / Chassis / Inner Liner / Trim
    mat, nt, bsdf, _ = _new_mat("Mat_Trim_Satin_Black")
    bsdf.inputs["Base Color"].default_value = (0.006, 0.007, 0.008, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.15
    bsdf.inputs["Roughness"].default_value = 0.52
    mats["satin_black"] = mat

    # 15. Cockpit Alcantara / Interior Tactile Charcoal Suede (deep graphite so interior sculpture reads cleanly!)
    mat, nt, bsdf, _ = _new_mat("Mat_Cockpit_Alcantara")
    bsdf.inputs["Base Color"].default_value = (0.024, 0.026, 0.032, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.86
    bsdf.inputs["Sheen Weight"].default_value = 0.45
    bsdf.inputs["Sheen Roughness"].default_value = 0.60
    mats["alcantara"] = mat

    # 15b. Cockpit Alcantara Contrast Cushion Pad (ribbed GT3 seat pads, wheel grips & armrests!)
    mat, nt, bsdf, _ = _new_mat("Mat_Cockpit_Alcantara_Pad")
    bsdf.inputs["Base Color"].default_value = (0.019, 0.021, 0.026, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Sheen Weight"].default_value = 0.25
    bsdf.inputs["Sheen Roughness"].default_value = 0.65
    mats["alcantara_pad"] = mat

    # 15c. Matte Woven Crimson FIA Nomex Harness Webbing (zero plastic gloss!)
    mat, nt, bsdf, _ = _new_mat("Mat_Harness_Webbing")
    bsdf.inputs["Base Color"].default_value = (0.48, 0.015, 0.020, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.90
    bsdf.inputs["Specular IOR Level"].default_value = 0.15
    bsdf.inputs["Sheen Weight"].default_value = 0.35
    bsdf.inputs["Sheen Roughness"].default_value = 0.65
    mats["harness_red"] = mat

    # 16. Mirror Reflective Chrome Glass
    mat, nt, bsdf, _ = _new_mat("Mat_Mirror_Reflective")
    bsdf.inputs["Base Color"].default_value = (0.86, 0.88, 0.90, 1.0)
    bsdf.inputs["Metallic"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.02
    mats["mirror"] = mat

    # 17. Studio Cyclorama Floor & Cove (Dark Satin Architectural Slate)
    mat, nt, bsdf, _ = _new_mat("Mat_Studio_Cyclorama")
    bsdf.inputs["Base Color"].default_value = (0.015, 0.016, 0.019, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.05
    bsdf.inputs["Roughness"].default_value = 0.24
    bsdf.inputs["Specular IOR Level"].default_value = 0.40
    bsdf.inputs["Coat Weight"].default_value = 0.18
    bsdf.inputs["Coat Roughness"].default_value = 0.18
    mats["studio"] = mat

    # 18. Brushed CNC Billet Aluminum / Machined Titanium Hardware (Tie-Rods, Brackets, Bolts, Badges)
    mat, nt, bsdf, _ = _new_mat("Mat_Hardware_CNC_Silver")
    bsdf.inputs["Base Color"].default_value = (0.76, 0.78, 0.81, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.98
    bsdf.inputs["Roughness"].default_value = 0.16
    bsdf.inputs["Anisotropic"].default_value = 0.55
    mats["cnc_silver"] = mat

    # 19. Anodized Motorsport Pinstripe / Tow-Hook Crimson Accent
    mat, nt, bsdf, _ = _new_mat("Mat_Accent_Racing_Red")
    bsdf.inputs["Base Color"].default_value = (0.72, 0.018, 0.025, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.55
    bsdf.inputs["Roughness"].default_value = 0.18
    bsdf.inputs["Coat Weight"].default_value = 1.0
    bsdf.inputs["Coat Roughness"].default_value = 0.03
    mats["racing_red"] = mat

    # 20. Tire Sidewall White-Silver Motorsport Stencil Lettering Arc
    mat, nt, bsdf, _ = _new_mat("Mat_Tire_Sidewall_Stencil")
    bsdf.inputs["Base Color"].default_value = (0.74, 0.76, 0.79, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.55
    mats["tire_stencil"] = mat

    # 21. Cockpit Digital Telemetry Display (Subtle Cyan-White Emissive)
    mat, nt, bsdf, _ = _new_mat("Mat_Cockpit_Telemetry_LED")
    bsdf.inputs["Base Color"].default_value = (0.12, 0.78, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Emission Color"].default_value = (0.10, 0.72, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 6.0
    mats["telemetry_led"] = mat

    # 22. Ultra-Clear Optical Polycarbonate Headlight Cover Lens (Zero-Haze Fresnel Glass!)
    mat, nt, bsdf, out = _new_mat("Mat_Headlight_ClearLens")
    nt.nodes.remove(bsdf)
    transp_h = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp_h.inputs["Color"].default_value = (0.86, 0.91, 0.96, 1.0)
    glossy_h = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy_h.inputs["Color"].default_value = (0.96, 0.98, 1.0, 1.0)
    glossy_h.inputs["Roughness"].default_value = 0.010
    lw_h = nt.nodes.new("ShaderNodeLayerWeight")
    lw_h.inputs["Blend"].default_value = 0.14
    mr_h = nt.nodes.new("ShaderNodeMapRange")
    mr_h.inputs["To Min"].default_value = 0.05
    mr_h.inputs["To Max"].default_value = 0.72
    mix_h = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw_h.outputs["Facing"], mr_h.inputs["Value"])
    nt.links.new(mr_h.outputs["Result"], mix_h.inputs["Fac"])
    nt.links.new(transp_h.outputs["BSDF"], mix_h.inputs[1])
    nt.links.new(glossy_h.outputs["BSDF"], mix_h.inputs[2])
    nt.links.new(mix_h.outputs["Shader"], out.inputs["Surface"])
    mats["headlight_lens"] = mat

    # 23. Brushed Aluminum Radiator / Intercooler Fin Core
    mat, nt, bsdf, _ = _new_mat("Mat_Radiator_Aluminum")
    bsdf.inputs["Base Color"].default_value = (0.34, 0.36, 0.40, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.92
    bsdf.inputs["Roughness"].default_value = 0.36
    mats["radiator_alu"] = mat

    # 24. Cockpit Steering-Wheel Shift-Light Emerald Green Emissive
    mat, nt, bsdf, _ = _new_mat("Mat_Cockpit_RPM_Green")
    bsdf.inputs["Base Color"].default_value = (0.12, 1.0, 0.35, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Emission Color"].default_value = (0.10, 1.0, 0.32, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 9.0
    mats["rpm_green"] = mat

    # 25-29. High-Res 2K Motorsport Branding & Typography Decals (shared 1:1 Cycles + glTF WebGL!)
    import os
    brand_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web", "assets", "branding")

    def _make_decal_mat(mat_name: str, png_name: str, rough: float = 0.24, coat: float = 0.55, metal: float = 0.12):
        m, mnt, mbsdf, _ = _new_mat(mat_name)
        tex = mnt.nodes.new("ShaderNodeTexImage")
        img_path = os.path.join(brand_dir, png_name)
        if os.path.exists(img_path):
            img = bpy.data.images.load(img_path, check_existing=True)
            img.colorspace_settings.name = "sRGB"
            tex.image = img
        tex.extension = "CLIP"
        mbsdf.inputs["Metallic"].default_value = metal
        mbsdf.inputs["Roughness"].default_value = rough
        mbsdf.inputs["Coat Weight"].default_value = coat
        mbsdf.inputs["Coat Roughness"].default_value = 0.06
        mnt.links.new(tex.outputs["Color"], mbsdf.inputs["Base Color"])
        mnt.links.new(tex.outputs["Alpha"], mbsdf.inputs["Alpha"])
        return m

    mats["decal_wing"] = _make_decal_mat("Mat_Decal_Wing", "wing_mainplane_aether.png", rough=0.26, coat=0.45, metal=0.42)
    mats["decal_tire"] = _make_decal_mat("Mat_Decal_TireSidewall", "tire_sidewall_aether.png", rough=0.72, coat=0.0, metal=0.0)

    # 27-28. Emissive UV-Mapped GT3 MoTeC Digital Instrument Cluster & Center Telemetry Screens (1:1 Cycles + glTF!)
    def _make_hud_screen_mat(mat_name: str, png_name: str, emit_str: float = 3.2):
        m, mnt, mbsdf, _ = _new_mat(mat_name)
        tex = mnt.nodes.new("ShaderNodeTexImage")
        img_path = os.path.join(brand_dir, png_name)
        if os.path.exists(img_path):
            img = bpy.data.images.load(img_path, check_existing=True)
            img.colorspace_settings.name = "sRGB"
            tex.image = img
        mbsdf.inputs["Metallic"].default_value = 0.05
        mbsdf.inputs["Roughness"].default_value = 0.08
        mbsdf.inputs["Coat Weight"].default_value = 0.85
        mbsdf.inputs["Coat Roughness"].default_value = 0.03
        mnt.links.new(tex.outputs["Color"], mbsdf.inputs["Base Color"])
        mnt.links.new(tex.outputs["Color"], mbsdf.inputs["Emission Color"])
        mbsdf.inputs["Emission Strength"].default_value = emit_str
        return m

    mats["dash_screen"] = _make_hud_screen_mat("Mat_Cockpit_Dash_Screen", "cockpit_dash_hud.png", emit_str=3.4)
    mats["center_screen"] = _make_hud_screen_mat("Mat_Cockpit_Center_Screen", "cockpit_center_hud.png", emit_str=2.8)

    return mats

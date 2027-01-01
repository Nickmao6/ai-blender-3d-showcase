# -*- coding: utf-8 -*-
"""
Procedural PBR Materials for 03_丹枫溪谷飞瀑 (Blender 4.5 LTS)
All shaders are 100% procedural and tailored for crisp 4K Cycles rendering.
"""
import bpy
import math


def _new_mat(name):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (900, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (550, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def create_all_materials():
    mats = {}
    mats["maple_leaf"] = build_maple_leaf_mat()
    mats["ginkgo_leaf"] = build_ginkgo_leaf_mat()
    mats["fallen_leaf"] = build_maple_leaf_mat(name="Mat_FallenMapleLeaf", wet=True)
    mats["bark"] = build_bark_mat()
    mats["basalt_moss"] = build_basalt_moss_mat()
    mats["forest_ground"] = build_autumn_forest_ground_mat()
    mats["wet_stone"] = build_wet_stone_mat()
    mats["waterfall"] = build_waterfall_mat()
    mats["foam"] = build_foam_mat()
    mats["lacy_foam"] = build_lacy_water_foam_mat()
    mats["emerald_water"] = build_emerald_water_mat()
    mats["red_wood"] = build_red_lacquer_wood_mat()
    mats["dark_wood"] = build_dark_timber_mat()
    mats["grey_tile"] = build_grey_tile_mat()
    mats["carved_stone"] = build_carved_stone_mat()
    mats["bronze"] = build_bronze_mat()
    mats["lantern_paper"] = build_lantern_glow_mat()
    mats["plaque_wood"] = build_plaque_mat()
    mats["fern"] = build_fern_mat()
    mats["go_black"] = build_simple_stone_mat("Mat_GoBlack", (0.025, 0.028, 0.032), 0.18)
    mats["go_white"] = build_simple_stone_mat("Mat_GoWhite", (0.86, 0.85, 0.81), 0.14, subsurf=0.25)
    mats["celadon"] = build_simple_stone_mat("Mat_Celadon", (0.42, 0.58, 0.49), 0.08, coat=0.8)
    return mats


def build_maple_leaf_mat(name="Mat_MapleLeaf", wet=False):
    """Backlit jewel-translucent crimson/vermilion/amber/gold 5-lobed maple leaf shader."""
    mat, nt, bsdf, out = _new_mat(name)
    links = nt.links

    obj_info = nt.nodes.new("ShaderNodeObjectInfo")
    obj_info.location = (-950, 280)

    attr_rand = nt.nodes.new("ShaderNodeAttribute")
    attr_rand.attribute_name = "leaf_rand"
    attr_rand.location = (-950, 80)

    attr_uv = nt.nodes.new("ShaderNodeAttribute")
    attr_uv.attribute_name = "leaf_vein"
    attr_uv.location = (-950, -140)

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-950, -340)

    # Combine per-cluster ObjectInfo.Random (62%) + per-leaf attribute (38%) + world macro noise
    mix_r1 = nt.nodes.new("ShaderNodeMath")
    mix_r1.operation = 'MULTIPLY'
    mix_r1.inputs[1].default_value = 0.62
    links.new(obj_info.outputs["Random"], mix_r1.inputs[0])

    mix_r2 = nt.nodes.new("ShaderNodeMath")
    mix_r2.operation = 'MULTIPLY'
    mix_r2.inputs[1].default_value = 0.38
    links.new(attr_rand.outputs["Fac"], mix_r2.inputs[0])

    add_r = nt.nodes.new("ShaderNodeMath")
    add_r.operation = 'ADD'
    links.new(mix_r1.outputs["Value"], add_r.inputs[0])
    links.new(mix_r2.outputs["Value"], add_r.inputs[1])

    macro_noise = nt.nodes.new("ShaderNodeTexNoise")
    macro_noise.noise_type = 'FBM'
    macro_noise.inputs["Scale"].default_value = 0.16
    macro_noise.inputs["Detail"].default_value = 3.0
    links.new(tex_coord.outputs["Object"], macro_noise.inputs["Vector"])

    blend_val = nt.nodes.new("ShaderNodeMix")
    blend_val.data_type = 'FLOAT'
    blend_val.inputs["Factor"].default_value = 0.24
    links.new(add_r.outputs["Value"], blend_val.inputs["A"])
    links.new(macro_noise.outputs["Fac"], blend_val.inputs["B"])

    # Luminous autumn maple palette: Ruby Wine -> Rich Crimson -> Vivid Scarlet -> Flame Orange -> Sunlit Amber
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-200, 260)
    elts = ramp.color_ramp.elements
    elts[0].position = 0.00
    elts[0].color = (0.24, 0.016, 0.018, 1.0)   # Deep ruby wine
    elts[1].position = 0.26
    elts[1].color = (0.56, 0.032, 0.018, 1.0)   # Rich ruby crimson
    e2 = ramp.color_ramp.elements.new(0.55)
    e2.color = (0.82, 0.078, 0.018, 1.0)        # Vivid vermilion scarlet
    e3 = ramp.color_ramp.elements.new(0.80)
    e3.color = (0.92, 0.24, 0.024, 1.0)         # Autumn flame orange
    e4 = ramp.color_ramp.elements.new(0.96)
    e4.color = (0.95, 0.54, 0.055, 1.0)         # Sunlit golden amber
    links.new(blend_val.outputs["Result"], ramp.inputs["Fac"])

    # Subtle tip-to-base tint variation using leaf_vein attribute
    tip_mix = nt.nodes.new("ShaderNodeMix")
    tip_mix.data_type = 'RGBA'
    tip_mix.blend_type = 'MULTIPLY'
    tip_mix.inputs["Factor"].default_value = 0.18
    links.new(ramp.outputs["Color"], tip_mix.inputs["A"])

    vein_ramp = nt.nodes.new("ShaderNodeValToRGB")
    vein_ramp.color_ramp.elements[0].color = (0.76, 0.68, 0.58, 1.0)
    vein_ramp.color_ramp.elements[1].color = (1.0, 0.97, 0.93, 1.0)
    links.new(attr_uv.outputs["Fac"], vein_ramp.inputs["Fac"])
    links.new(vein_ramp.outputs["Color"], tip_mix.inputs["B"])

    links.new(tip_mix.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Subsurface Weight"].default_value = 0.35
    bsdf.inputs["Subsurface Scale"].default_value = 0.04
    if "Subsurface Radius" in bsdf.inputs:
        bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.38, 0.14)
    bsdf.inputs["Roughness"].default_value = 0.15 if wet else 0.27
    bsdf.inputs["Specular IOR Level"].default_value = 0.55
    bsdf.inputs["Coat Weight"].default_value = 0.88 if wet else 0.22
    bsdf.inputs["Coat Roughness"].default_value = 0.04 if wet else 0.18

    # Fine leaf surface & vein bump
    micro_noise = nt.nodes.new("ShaderNodeTexNoise")
    micro_noise.inputs["Scale"].default_value = 38.0
    micro_noise.inputs["Detail"].default_value = 5.0
    links.new(tex_coord.outputs["Object"], micro_noise.inputs["Vector"])

    vein_add = nt.nodes.new("ShaderNodeMix")
    vein_add.data_type = 'FLOAT'
    vein_add.inputs["Factor"].default_value = 0.42
    links.new(attr_uv.outputs["Fac"], vein_add.inputs["A"])
    links.new(micro_noise.outputs["Fac"], vein_add.inputs["B"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.15
    bump.inputs["Distance"].default_value = 0.007
    links.new(vein_add.outputs["Result"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # True thin-leaf backlit gem translucency via ShaderNodeBsdfTranslucent!
    translucent = nt.nodes.new("ShaderNodeBsdfTranslucent")
    translucent.location = (550, -260)
    trans_boost = nt.nodes.new("ShaderNodeHueSaturation")
    trans_boost.inputs["Saturation"].default_value = 1.12
    trans_boost.inputs["Value"].default_value = 1.35
    links.new(ramp.outputs["Color"], trans_boost.inputs["Color"])
    links.new(trans_boost.outputs["Color"], translucent.inputs["Color"])
    links.new(bump.outputs["Normal"], translucent.inputs["Normal"])

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (760, 0)
    mix_sh.inputs["Fac"].default_value = 0.16 if wet else 0.32
    links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    links.new(translucent.outputs["BSDF"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    return mat


def build_ginkgo_leaf_mat():
    """Golden autumn ginkgo fan-leaf material with warm glowing backlit amber translucency."""
    mat, nt, bsdf, out = _new_mat("Mat_GinkgoLeaf")
    links = nt.links

    obj_info = nt.nodes.new("ShaderNodeObjectInfo")
    attr_rand = nt.nodes.new("ShaderNodeAttribute")
    attr_rand.attribute_name = "leaf_rand"

    mix_r = nt.nodes.new("ShaderNodeMix")
    mix_r.data_type = 'FLOAT'
    mix_r.inputs["Factor"].default_value = 0.42
    links.new(obj_info.outputs["Random"], mix_r.inputs["A"])
    links.new(attr_rand.outputs["Fac"], mix_r.inputs["B"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elts = ramp.color_ramp.elements
    elts[0].position = 0.0
    elts[0].color = (0.76, 0.44, 0.025, 1.0)    # Rich honey gold
    elts[1].position = 0.52
    elts[1].color = (0.94, 0.66, 0.045, 1.0)    # Vivid ginkgo yellow-gold
    e2 = ramp.color_ramp.elements.new(0.92)
    e2.color = (0.98, 0.80, 0.12, 1.0)          # Sunlit lemon-gold
    links.new(mix_r.outputs["Result"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Subsurface Weight"].default_value = 0.35
    bsdf.inputs["Subsurface Scale"].default_value = 0.04
    bsdf.inputs["Roughness"].default_value = 0.26
    bsdf.inputs["Coat Weight"].default_value = 0.20

    translucent = nt.nodes.new("ShaderNodeBsdfTranslucent")
    links.new(ramp.outputs["Color"], translucent.inputs["Color"])
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.inputs["Fac"].default_value = 0.32
    links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    links.new(translucent.outputs["BSDF"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_bark_mat():
    """Gnarled Japanese maple / ancient ginkgo bark with subtle moss patches."""
    mat, nt, bsdf, _ = _new_mat("Mat_TreeBark")
    links = nt.links

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.2, 2.2, 0.55)
    links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise1 = nt.nodes.new("ShaderNodeTexNoise")
    noise1.noise_type = 'RIDGED_MULTIFRACTAL'
    noise1.inputs["Scale"].default_value = 5.5
    noise1.inputs["Detail"].default_value = 8.0
    noise1.inputs["Roughness"].default_value = 0.6
    links.new(mp.outputs["Vector"], noise1.inputs["Vector"])

    noise2 = nt.nodes.new("ShaderNodeTexNoise")
    noise2.noise_type = 'FBM'
    noise2.inputs["Scale"].default_value = 14.0
    noise2.inputs["Detail"].default_value = 6.0
    links.new(mp.outputs["Vector"], noise2.inputs["Vector"])

    bark_ramp = nt.nodes.new("ShaderNodeValToRGB")
    bark_ramp.color_ramp.elements[0].position = 0.2
    bark_ramp.color_ramp.elements[0].color = (0.055, 0.042, 0.035, 1.0)
    bark_ramp.color_ramp.elements[1].position = 0.8
    bark_ramp.color_ramp.elements[1].color = (0.16, 0.125, 0.098, 1.0)
    links.new(noise1.outputs["Fac"], bark_ramp.inputs["Fac"])

    # Upward normal moss tint on branches
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    links.new(geom.outputs["Normal"], sep.inputs["Vector"])

    moss_mask = nt.nodes.new("ShaderNodeMath")
    moss_mask.operation = 'MULTIPLY'
    links.new(sep.outputs["Z"], moss_mask.inputs[0])
    links.new(noise2.outputs["Fac"], moss_mask.inputs[1])

    moss_ramp = nt.nodes.new("ShaderNodeValToRGB")
    moss_ramp.color_ramp.elements[0].position = 0.42
    moss_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    moss_ramp.color_ramp.elements[1].position = 0.68
    moss_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(moss_mask.outputs["Value"], moss_ramp.inputs["Fac"])

    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = 'RGBA'
    col_mix.inputs["B"].default_value = (0.075, 0.155, 0.045, 1.0)
    links.new(moss_ramp.outputs["Color"], col_mix.inputs["Factor"])
    links.new(bark_ramp.outputs["Color"], col_mix.inputs["A"])
    links.new(col_mix.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.82
    bsdf.inputs["Sheen Weight"].default_value = 0.22

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.025
    links.new(noise1.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_basalt_moss_mat():
    """
    High-frequency realistic columnar basalt cliff & boulder shader:
    - Multi-octave rock fissures (Voronoi DISTANCE_TO_EDGE) + high-frequency volcanic grain (Scale 32 / 128 / 360)
    - Micro-roughness variation + crevice AO darkening so stone never looks smooth or plastic
    - Organic patchy moss creeping along damp lower rock faces, rock crevices & broken patches (NO uniform green lids!)
    """
    mat, nt, bsdf, _ = _new_mat("Mat_BasaltMoss")
    links = nt.links

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    obj_info = nt.nodes.new("ShaderNodeObjectInfo")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    sep_pos = nt.nodes.new("ShaderNodeSeparateXYZ")
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    # 1. Geological Fracture Cracks (distorted Voronoi DISTANCE_TO_EDGE)
    n_warp = nt.nodes.new("ShaderNodeTexNoise")
    n_warp.inputs["Scale"].default_value = 3.2
    n_warp.inputs["Detail"].default_value = 6.0
    links.new(geom.outputs["Position"], n_warp.inputs["Vector"])

    warp_mix = nt.nodes.new("ShaderNodeMix")
    warp_mix.data_type = 'VECTOR'
    warp_mix.inputs["Factor"].default_value = 0.28
    links.new(geom.outputs["Position"], warp_mix.inputs["A"])
    links.new(n_warp.outputs["Color"], warp_mix.inputs["B"])

    vor_crack = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_crack.feature = 'DISTANCE_TO_EDGE'
    vor_crack.inputs["Scale"].default_value = 3.8
    links.new(warp_mix.outputs["Result"], vor_crack.inputs["Vector"])

    crack_ramp = nt.nodes.new("ShaderNodeValToRGB")
    crack_ramp.color_ramp.elements[0].position = 0.00
    crack_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)  # Deep fissure line
    crack_ramp.color_ramp.elements[1].position = 0.14
    crack_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)  # Intact rock face
    links.new(vor_crack.outputs["Distance"], crack_ramp.inputs["Fac"])

    # 2. Multi-Octave High-Frequency Volcanic Rock Grain (Scale 30 / 120 / 350!)
    n_med = nt.nodes.new("ShaderNodeTexNoise")
    n_med.noise_type = 'RIDGED_MULTIFRACTAL'
    n_med.inputs["Scale"].default_value = 28.0
    n_med.inputs["Detail"].default_value = 12.0
    n_med.inputs["Roughness"].default_value = 0.68
    links.new(geom.outputs["Position"], n_med.inputs["Vector"])

    n_hi1 = nt.nodes.new("ShaderNodeTexNoise")
    n_hi1.noise_type = 'FBM'
    n_hi1.inputs["Scale"].default_value = 120.0
    n_hi1.inputs["Detail"].default_value = 8.0
    n_hi1.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], n_hi1.inputs["Vector"])

    n_hi2 = nt.nodes.new("ShaderNodeTexNoise")
    n_hi2.noise_type = 'FBM'
    n_hi2.inputs["Scale"].default_value = 350.0
    n_hi2.inputs["Detail"].default_value = 5.0
    links.new(geom.outputs["Position"], n_hi2.inputs["Vector"])

    # Horizontal cooling strata bands
    mp_strata = nt.nodes.new("ShaderNodeMapping")
    mp_strata.inputs["Scale"].default_value = (0.4, 0.4, 4.5)
    links.new(geom.outputs["Position"], mp_strata.inputs["Vector"])
    n_strata = nt.nodes.new("ShaderNodeTexNoise")
    n_strata.inputs["Scale"].default_value = 2.4
    n_strata.inputs["Detail"].default_value = 6.0
    links.new(mp_strata.outputs["Vector"], n_strata.inputs["Vector"])

    # Combine rock albedo variation + mineral speckles + dark fissure crevices
    g_mix1 = nt.nodes.new("ShaderNodeMix")
    g_mix1.data_type = 'FLOAT'
    g_mix1.inputs["Factor"].default_value = 0.45
    links.new(n_med.outputs["Fac"], g_mix1.inputs["A"])
    links.new(n_hi1.outputs["Fac"], g_mix1.inputs["B"])

    g_mix2 = nt.nodes.new("ShaderNodeMix")
    g_mix2.data_type = 'FLOAT'
    g_mix2.inputs["Factor"].default_value = 0.25
    links.new(g_mix1.outputs["Result"], g_mix2.inputs["A"])
    links.new(n_strata.outputs["Fac"], g_mix2.inputs["B"])

    g_mix3 = nt.nodes.new("ShaderNodeMix")
    g_mix3.data_type = 'FLOAT'
    g_mix3.inputs["Factor"].default_value = 0.22
    links.new(g_mix2.outputs["Result"], g_mix3.inputs["A"])
    links.new(obj_info.outputs["Random"], g_mix3.inputs["B"])

    rock_ramp = nt.nodes.new("ShaderNodeValToRGB")
    rock_ramp.color_ramp.elements[0].position = 0.18
    rock_ramp.color_ramp.elements[0].color = (0.022, 0.023, 0.026, 1.0)  # Dark volcanic basalt
    em_r = rock_ramp.color_ramp.elements.new(0.52)
    em_r.color = (0.065, 0.064, 0.066, 1.0)                              # Textured charcoal slate
    rock_ramp.color_ramp.elements[1].position = 0.84
    rock_ramp.color_ramp.elements[1].color = (0.145, 0.128, 0.108, 1.0)  # Weathered mineral grit & ochre lichen
    links.new(g_mix3.outputs["Result"], rock_ramp.inputs["Fac"])

    # Darken inside rock cracks
    rock_cracked = nt.nodes.new("ShaderNodeMix")
    rock_cracked.data_type = 'RGBA'
    rock_cracked.blend_type = 'MULTIPLY'
    rock_cracked.inputs["Factor"].default_value = 0.78
    links.new(rock_ramp.outputs["Color"], rock_cracked.inputs["A"])
    links.new(crack_ramp.outputs["Color"], rock_cracked.inputs["B"])

    # 3. Organic Patchy Moss Mask: creeps into rock cracks, damp lower vertical splash zones & broken patchy ledges!
    moss_macro = nt.nodes.new("ShaderNodeTexNoise")
    moss_macro.noise_type = 'FBM'
    moss_macro.inputs["Scale"].default_value = 1.15
    moss_macro.inputs["Detail"].default_value = 6.0
    moss_macro.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], moss_macro.inputs["Vector"])

    moss_patch = nt.nodes.new("ShaderNodeTexNoise")
    moss_patch.noise_type = 'FBM'
    moss_patch.inputs["Scale"].default_value = 6.8
    moss_patch.inputs["Detail"].default_value = 8.0
    moss_patch.inputs["Roughness"].default_value = 0.70
    links.new(geom.outputs["Position"], moss_patch.inputs["Vector"])

    # Low Normal.Z weight (0.28) so column tops are NEVER uniform green lids, plus damp splash zone & crack affinity!
    nz_clamp = nt.nodes.new("ShaderNodeMapRange")
    nz_clamp.inputs["From Min"].default_value = -0.1
    nz_clamp.inputs["From Max"].default_value = 1.0
    nz_clamp.inputs["To Min"].default_value = 0.0
    nz_clamp.inputs["To Max"].default_value = 0.28
    links.new(sep_n.outputs["Z"], nz_clamp.inputs["Value"])

    damp_boost = nt.nodes.new("ShaderNodeMapRange")
    damp_boost.inputs["From Min"].default_value = 4.2
    damp_boost.inputs["From Max"].default_value = 0.25
    damp_boost.inputs["To Min"].default_value = 0.0
    damp_boost.inputs["To Max"].default_value = 0.22
    links.new(sep_pos.outputs["Z"], damp_boost.inputs["Value"])

    crevice_moss = nt.nodes.new("ShaderNodeMapRange")
    crevice_moss.inputs["From Min"].default_value = 0.22
    crevice_moss.inputs["From Max"].default_value = 0.01
    crevice_moss.inputs["To Min"].default_value = 0.0
    crevice_moss.inputs["To Max"].default_value = 0.24
    links.new(vor_crack.outputs["Distance"], crevice_moss.inputs["Value"])

    mm_mul = nt.nodes.new("ShaderNodeMath")
    mm_mul.operation = 'MULTIPLY'
    mm_mul.inputs[1].default_value = 0.52
    links.new(moss_macro.outputs["Fac"], mm_mul.inputs[0])

    mp_mul = nt.nodes.new("ShaderNodeMath")
    mp_mul.operation = 'MULTIPLY'
    mp_mul.inputs[1].default_value = 0.36
    links.new(moss_patch.outputs["Fac"], mp_mul.inputs[0])

    ms1 = nt.nodes.new("ShaderNodeMath")
    ms1.operation = 'ADD'
    links.new(nz_clamp.outputs["Result"], ms1.inputs[0])
    links.new(damp_boost.outputs["Result"], ms1.inputs[1])

    ms2 = nt.nodes.new("ShaderNodeMath")
    ms2.operation = 'ADD'
    links.new(ms1.outputs["Value"], ms2.inputs[0])
    links.new(crevice_moss.outputs["Result"], ms2.inputs[1])

    ms3 = nt.nodes.new("ShaderNodeMath")
    ms3.operation = 'ADD'
    links.new(ms2.outputs["Value"], ms3.inputs[0])
    links.new(mm_mul.outputs["Value"], ms3.inputs[1])

    ms4 = nt.nodes.new("ShaderNodeMath")
    ms4.operation = 'ADD'
    links.new(ms3.outputs["Value"], ms4.inputs[0])
    links.new(mp_mul.outputs["Value"], ms4.inputs[1])

    above_water = nt.nodes.new("ShaderNodeMapRange")
    above_water.inputs["From Min"].default_value = 0.0
    above_water.inputs["From Max"].default_value = 0.16
    links.new(sep_pos.outputs["Z"], above_water.inputs["Value"])

    moss_valid = nt.nodes.new("ShaderNodeMath")
    moss_valid.operation = 'MULTIPLY'
    links.new(ms4.outputs["Value"], moss_valid.inputs[0])
    links.new(above_water.outputs["Result"], moss_valid.inputs[1])

    moss_mask = nt.nodes.new("ShaderNodeValToRGB")
    moss_mask.color_ramp.elements[0].position = 0.68
    moss_mask.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    moss_mask.color_ramp.elements[1].position = 0.82
    moss_mask.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(moss_valid.outputs["Value"], moss_mask.inputs["Fac"])

    moss_col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    moss_col_ramp.color_ramp.elements[0].position = 0.15
    moss_col_ramp.color_ramp.elements[0].color = (0.022, 0.068, 0.016, 1.0)
    em1 = moss_col_ramp.color_ramp.elements.new(0.55)
    em1.color = (0.072, 0.158, 0.028, 1.0)
    moss_col_ramp.color_ramp.elements[1].position = 0.90
    moss_col_ramp.color_ramp.elements[1].color = (0.175, 0.225, 0.045, 1.0)
    links.new(n_hi1.outputs["Fac"], moss_col_ramp.inputs["Fac"])

    final_col = nt.nodes.new("ShaderNodeMix")
    final_col.data_type = 'RGBA'
    links.new(moss_mask.outputs["Color"], final_col.inputs["Factor"])
    links.new(rock_cracked.outputs["Result"], final_col.inputs["A"])
    links.new(moss_col_ramp.outputs["Color"], final_col.inputs["B"])
    links.new(final_col.outputs["Result"], bsdf.inputs["Base Color"])

    # High-frequency Roughness micro-variation (0.38..0.76 on rock, 0.90 on velvet moss)
    rock_rough = nt.nodes.new("ShaderNodeMapRange")
    rock_rough.inputs["From Min"].default_value = 0.18
    rock_rough.inputs["From Max"].default_value = 0.82
    rock_rough.inputs["To Min"].default_value = 0.38
    rock_rough.inputs["To Max"].default_value = 0.76
    links.new(g_mix1.outputs["Result"], rock_rough.inputs["Value"])

    rough_mix = nt.nodes.new("ShaderNodeMix")
    rough_mix.data_type = 'FLOAT'
    rough_mix.inputs["B"].default_value = 0.90
    links.new(moss_mask.outputs["Color"], rough_mix.inputs["Factor"])
    links.new(rock_rough.outputs["Result"], rough_mix.inputs["A"])
    links.new(rough_mix.outputs["Result"], bsdf.inputs["Roughness"])

    sheen_mix = nt.nodes.new("ShaderNodeMix")
    sheen_mix.data_type = 'FLOAT'
    sheen_mix.inputs["A"].default_value = 0.0
    sheen_mix.inputs["B"].default_value = 0.55
    links.new(moss_mask.outputs["Color"], sheen_mix.inputs["Factor"])
    links.new(sheen_mix.outputs["Result"], bsdf.inputs["Sheen Weight"])

    # Wet spray gloss strictly near stream & waterfall base (Z < 1.8m)
    wet_zone = nt.nodes.new("ShaderNodeMapRange")
    wet_zone.inputs["From Min"].default_value = 2.0
    wet_zone.inputs["From Max"].default_value = 0.25
    wet_zone.inputs["To Min"].default_value = 0.0
    wet_zone.inputs["To Max"].default_value = 0.68
    links.new(sep_pos.outputs["Z"], wet_zone.inputs["Value"])

    inv_moss = nt.nodes.new("ShaderNodeMath")
    inv_moss.operation = 'SUBTRACT'
    inv_moss.inputs[0].default_value = 1.0
    links.new(moss_mask.outputs["Color"], inv_moss.inputs[1])

    coat_w = nt.nodes.new("ShaderNodeMath")
    coat_w.operation = 'MULTIPLY'
    links.new(wet_zone.outputs["Result"], coat_w.inputs[0])
    links.new(inv_moss.outputs["Value"], coat_w.inputs[1])
    links.new(coat_w.outputs["Value"], bsdf.inputs["Coat Weight"])
    bsdf.inputs["Coat Roughness"].default_value = 0.10

    # Two-stage Cascaded Bump: Stage 1 Deep Fissures & Chiseled Relief -> Stage 2 High-Freq 120/350 Rock Grit!
    macro_h = nt.nodes.new("ShaderNodeMix")
    macro_h.data_type = 'FLOAT'
    macro_h.inputs["Factor"].default_value = 0.52
    links.new(crack_ramp.outputs["Color"], macro_h.inputs["A"])
    links.new(n_med.outputs["Fac"], macro_h.inputs["B"])

    bump_macro = nt.nodes.new("ShaderNodeBump")
    bump_macro.inputs["Strength"].default_value = 0.78
    bump_macro.inputs["Distance"].default_value = 0.085
    links.new(macro_h.outputs["Result"], bump_macro.inputs["Height"])

    micro_h = nt.nodes.new("ShaderNodeMix")
    micro_h.data_type = 'FLOAT'
    micro_h.inputs["Factor"].default_value = 0.42
    links.new(n_hi1.outputs["Fac"], micro_h.inputs["A"])
    links.new(n_hi2.outputs["Fac"], micro_h.inputs["B"])

    bump_micro = nt.nodes.new("ShaderNodeBump")
    bump_micro.inputs["Strength"].default_value = 0.48
    bump_micro.inputs["Distance"].default_value = 0.018
    links.new(micro_h.outputs["Result"], bump_micro.inputs["Height"])
    links.new(bump_macro.outputs["Normal"], bump_micro.inputs["Normal"])
    links.new(bump_micro.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_autumn_forest_ground_mat():
    """
    Rich multi-layered autumn mountain slope material for Canyon_Terrain:
    Breaks up hillside monotony by blending exposed dark craggy bedrock on steeper slopes,
    dappled olive-emerald forest moss, warm earth/humus, and scattered fallen crimson/gold leaf-litter patches!
    """
    mat, nt, bsdf, _ = _new_mat("Mat_AutumnForestGround")
    links = nt.links

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    sep_pos = nt.nodes.new("ShaderNodeSeparateXYZ")
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    n_patch = nt.nodes.new("ShaderNodeTexNoise")
    n_patch.noise_type = 'FBM'
    n_patch.inputs["Scale"].default_value = 1.45
    n_patch.inputs["Detail"].default_value = 8.0
    n_patch.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], n_patch.inputs["Vector"])

    n_med = nt.nodes.new("ShaderNodeTexNoise")
    n_med.noise_type = 'RIDGED_MULTIFRACTAL'
    n_med.inputs["Scale"].default_value = 22.0
    n_med.inputs["Detail"].default_value = 10.0
    links.new(geom.outputs["Position"], n_med.inputs["Vector"])

    n_litter = nt.nodes.new("ShaderNodeTexNoise")
    n_litter.noise_type = 'FBM'
    n_litter.inputs["Scale"].default_value = 65.0
    n_litter.inputs["Detail"].default_value = 8.0
    links.new(geom.outputs["Position"], n_litter.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 240.0
    n_micro.inputs["Detail"].default_value = 5.0
    links.new(geom.outputs["Position"], n_micro.inputs["Vector"])

    # Forest floor palette: Deep Moss -> Olive Turf -> Warm Loam Earth -> Russet/Amber/Crimson Leaf Litter
    floor_mix = nt.nodes.new("ShaderNodeMix")
    floor_mix.data_type = 'FLOAT'
    floor_mix.inputs["Factor"].default_value = 0.42
    links.new(n_patch.outputs["Fac"], floor_mix.inputs["A"])
    links.new(n_litter.outputs["Fac"], floor_mix.inputs["B"])

    ground_ramp = nt.nodes.new("ShaderNodeValToRGB")
    elts = ground_ramp.color_ramp.elements
    elts[0].position = 0.16
    elts[0].color = (0.032, 0.075, 0.022, 1.0)    # Deep woodland moss
    elts[1].position = 0.44
    elts[1].color = (0.088, 0.145, 0.035, 1.0)    # Sunlit olive grass-moss
    e2 = ground_ramp.color_ramp.elements.new(0.64)
    e2.color = (0.145, 0.095, 0.045, 1.0)         # Warm autumn forest soil & twigs
    e3 = ground_ramp.color_ramp.elements.new(0.80)
    e3.color = (0.38, 0.14, 0.032, 1.0)           # Fallen russet-amber leaf litter
    e4 = ground_ramp.color_ramp.elements.new(0.93)
    e4.color = (0.48, 0.065, 0.025, 1.0)          # Scattered crimson fallen maple leaves
    links.new(floor_mix.outputs["Result"], ground_ramp.inputs["Fac"])

    # Exposed craggy fissured bedrock outcrops wherever slope is steeper or underwater (Z < 0.18)
    vor_hill = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_hill.feature = 'DISTANCE_TO_EDGE'
    vor_hill.inputs["Scale"].default_value = 3.2
    links.new(geom.outputs["Position"], vor_hill.inputs["Vector"])

    hill_crack = nt.nodes.new("ShaderNodeValToRGB")
    hill_crack.color_ramp.elements[0].position = 0.0
    hill_crack.color_ramp.elements[0].color = (0.18, 0.18, 0.18, 1.0)
    hill_crack.color_ramp.elements[1].position = 0.15
    hill_crack.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(vor_hill.outputs["Distance"], hill_crack.inputs["Fac"])

    rock_ramp = nt.nodes.new("ShaderNodeValToRGB")
    rock_ramp.color_ramp.elements[0].position = 0.22
    rock_ramp.color_ramp.elements[0].color = (0.025, 0.027, 0.030, 1.0)
    rock_ramp.color_ramp.elements[1].position = 0.80
    rock_ramp.color_ramp.elements[1].color = (0.105, 0.095, 0.082, 1.0)
    links.new(n_med.outputs["Fac"], rock_ramp.inputs["Fac"])

    rock_cracked = nt.nodes.new("ShaderNodeMix")
    rock_cracked.data_type = 'RGBA'
    rock_cracked.blend_type = 'MULTIPLY'
    rock_cracked.inputs["Factor"].default_value = 0.85
    links.new(rock_ramp.outputs["Color"], rock_cracked.inputs["A"])
    links.new(hill_crack.outputs["Color"], rock_cracked.inputs["B"])

    slope_veg = nt.nodes.new("ShaderNodeMath")
    slope_veg.operation = 'ADD'
    links.new(sep_n.outputs["Z"], slope_veg.inputs[0])
    n_off = nt.nodes.new("ShaderNodeMath")
    n_off.operation = 'MULTIPLY'
    n_off.inputs[1].default_value = 0.48
    links.new(n_patch.outputs["Fac"], n_off.inputs[0])
    links.new(n_off.outputs["Value"], slope_veg.inputs[1])

    above_w = nt.nodes.new("ShaderNodeMapRange")
    above_w.inputs["From Min"].default_value = 0.05
    above_w.inputs["From Max"].default_value = 0.35
    links.new(sep_pos.outputs["Z"], above_w.inputs["Value"])

    veg_valid = nt.nodes.new("ShaderNodeMath")
    veg_valid.operation = 'MULTIPLY'
    links.new(slope_veg.outputs["Value"], veg_valid.inputs[0])
    links.new(above_w.outputs["Result"], veg_valid.inputs[1])

    veg_mask = nt.nodes.new("ShaderNodeValToRGB")
    veg_mask.color_ramp.elements[0].position = 0.56
    veg_mask.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    veg_mask.color_ramp.elements[1].position = 0.78
    veg_mask.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(veg_valid.outputs["Value"], veg_mask.inputs["Fac"])

    col_out = nt.nodes.new("ShaderNodeMix")
    col_out.data_type = 'RGBA'
    links.new(veg_mask.outputs["Color"], col_out.inputs["Factor"])
    links.new(rock_cracked.outputs["Result"], col_out.inputs["A"])
    links.new(ground_ramp.outputs["Color"], col_out.inputs["B"])
    links.new(col_out.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Sheen Weight"].default_value = 0.38

    bh1 = nt.nodes.new("ShaderNodeMix")
    bh1.data_type = 'FLOAT'
    bh1.inputs["Factor"].default_value = 0.55
    links.new(hill_crack.outputs["Color"], bh1.inputs["A"])
    links.new(n_med.outputs["Fac"], bh1.inputs["B"])

    bump1 = nt.nodes.new("ShaderNodeBump")
    bump1.inputs["Strength"].default_value = 0.82
    bump1.inputs["Distance"].default_value = 0.11
    links.new(bh1.outputs["Result"], bump1.inputs["Height"])

    bh2 = nt.nodes.new("ShaderNodeMix")
    bh2.data_type = 'FLOAT'
    bh2.inputs["Factor"].default_value = 0.45
    links.new(n_litter.outputs["Fac"], bh2.inputs["A"])
    links.new(n_micro.outputs["Fac"], bh2.inputs["B"])

    bump2 = nt.nodes.new("ShaderNodeBump")
    bump2.inputs["Strength"].default_value = 0.52
    bump2.inputs["Distance"].default_value = 0.024
    links.new(bh2.outputs["Result"], bump2.inputs["Height"])
    links.new(bump1.outputs["Normal"], bump2.inputs["Normal"])
    links.new(bump2.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_wet_stone_mat():
    """High-frequency riverbed cobbles & stepping stones with granite pores, mineral veins & mossy crevices."""
    mat, nt, bsdf, _ = _new_mat("Mat_WetStreamStone")
    links = nt.links

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    obj_info = nt.nodes.new("ShaderNodeObjectInfo")
    sep_pos = nt.nodes.new("ShaderNodeSeparateXYZ")
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    # Multi-frequency stone cracks & granite grain (Scale 5 / 32 / 135 / 360!)
    vor_fiss = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_fiss.feature = 'DISTANCE_TO_EDGE'
    vor_fiss.inputs["Scale"].default_value = 4.8
    links.new(geom.outputs["Position"], vor_fiss.inputs["Vector"])

    n_med = nt.nodes.new("ShaderNodeTexNoise")
    n_med.noise_type = 'RIDGED_MULTIFRACTAL'
    n_med.inputs["Scale"].default_value = 32.0
    n_med.inputs["Detail"].default_value = 11.0
    n_med.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], n_med.inputs["Vector"])

    n_hi = nt.nodes.new("ShaderNodeTexNoise")
    n_hi.noise_type = 'FBM'
    n_hi.inputs["Scale"].default_value = 135.0
    n_hi.inputs["Detail"].default_value = 8.0
    links.new(geom.outputs["Position"], n_hi.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 360.0
    n_micro.inputs["Detail"].default_value = 5.0
    links.new(geom.outputs["Position"], n_micro.inputs["Vector"])

    # Rich natural river-stone speckle & per-rock hue variation
    c_mix1 = nt.nodes.new("ShaderNodeMix")
    c_mix1.data_type = 'FLOAT'
    c_mix1.inputs["Factor"].default_value = 0.45
    links.new(n_med.outputs["Fac"], c_mix1.inputs["A"])
    links.new(n_hi.outputs["Fac"], c_mix1.inputs["B"])

    c_mix2 = nt.nodes.new("ShaderNodeMix")
    c_mix2.data_type = 'FLOAT'
    c_mix2.inputs["Factor"].default_value = 0.38
    links.new(c_mix1.outputs["Result"], c_mix2.inputs["A"])
    links.new(obj_info.outputs["Random"], c_mix2.inputs["B"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.16
    ramp.color_ramp.elements[0].color = (0.032, 0.036, 0.040, 1.0)
    em_s = ramp.color_ramp.elements.new(0.52)
    em_s.color = (0.095, 0.092, 0.086, 1.0)
    ramp.color_ramp.elements[1].position = 0.86
    ramp.color_ramp.elements[1].color = (0.185, 0.172, 0.152, 1.0)
    links.new(c_mix2.outputs["Result"], ramp.inputs["Fac"])

    # Fissure darkening
    fiss_ramp = nt.nodes.new("ShaderNodeValToRGB")
    fiss_ramp.color_ramp.elements[0].position = 0.0
    fiss_ramp.color_ramp.elements[0].color = (0.35, 0.35, 0.35, 1.0)
    fiss_ramp.color_ramp.elements[1].position = 0.12
    fiss_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(vor_fiss.outputs["Distance"], fiss_ramp.inputs["Fac"])

    stone_cracked = nt.nodes.new("ShaderNodeMix")
    stone_cracked.data_type = 'RGBA'
    stone_cracked.blend_type = 'MULTIPLY'
    stone_cracked.inputs["Factor"].default_value = 0.85
    links.new(ramp.outputs["Color"], stone_cracked.inputs["A"])
    links.new(fiss_ramp.outputs["Color"], stone_cracked.inputs["B"])

    # Wet darkening near/below Z = 0.08
    wet_map = nt.nodes.new("ShaderNodeMapRange")
    wet_map.inputs["From Min"].default_value = 0.03
    wet_map.inputs["From Max"].default_value = 0.12
    wet_map.inputs["To Min"].default_value = 0.40
    wet_map.inputs["To Max"].default_value = 1.0
    links.new(sep_pos.outputs["Z"], wet_map.inputs["Value"])

    wet_dark = nt.nodes.new("ShaderNodeMix")
    wet_dark.data_type = 'RGBA'
    wet_dark.blend_type = 'MULTIPLY'
    wet_dark.inputs["Factor"].default_value = 1.0
    links.new(stone_cracked.outputs["Result"], wet_dark.inputs["A"])
    wet_ramp = nt.nodes.new("ShaderNodeValToRGB")
    wet_ramp.color_ramp.elements[0].color = (0.40, 0.40, 0.42, 1.0)
    wet_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(wet_map.outputs["Result"], wet_ramp.inputs["Fac"])
    links.new(wet_ramp.outputs["Color"], wet_dark.inputs["B"])

    # Patchy organic moss along damp rims & rock cracks (never covering entire stepping stone top!)
    moss_n = nt.nodes.new("ShaderNodeTexNoise")
    moss_n.inputs["Scale"].default_value = 4.5
    moss_n.inputs["Detail"].default_value = 8.0
    moss_n.inputs["Roughness"].default_value = 0.68
    links.new(geom.outputs["Position"], moss_n.inputs["Vector"])

    above = nt.nodes.new("ShaderNodeMapRange")
    above.inputs["From Min"].default_value = 0.02
    above.inputs["From Max"].default_value = 0.09
    links.new(sep_pos.outputs["Z"], above.inputs["Value"])

    m_prod = nt.nodes.new("ShaderNodeMath")
    m_prod.operation = 'MULTIPLY'
    links.new(sep_n.outputs["Z"], m_prod.inputs[0])
    links.new(moss_n.outputs["Fac"], m_prod.inputs[1])

    m_prod2 = nt.nodes.new("ShaderNodeMath")
    m_prod2.operation = 'MULTIPLY'
    links.new(m_prod.outputs["Value"], m_prod2.inputs[0])
    links.new(above.outputs["Result"], m_prod2.inputs[1])

    m_ramp = nt.nodes.new("ShaderNodeValToRGB")
    m_ramp.color_ramp.elements[0].position = 0.48
    m_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    m_ramp.color_ramp.elements[1].position = 0.66
    m_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(m_prod2.outputs["Value"], m_ramp.inputs["Fac"])

    out_col = nt.nodes.new("ShaderNodeMix")
    out_col.data_type = 'RGBA'
    out_col.inputs["B"].default_value = (0.058, 0.145, 0.032, 1.0)
    links.new(m_ramp.outputs["Color"], out_col.inputs["Factor"])
    links.new(wet_dark.outputs["Result"], out_col.inputs["A"])
    links.new(out_col.outputs["Result"], bsdf.inputs["Base Color"])

    # Dry stone tops are naturally matte/textured (0.54..0.76), wet waterline is sleek (0.18 + Coat)
    dry_rough = nt.nodes.new("ShaderNodeMapRange")
    dry_rough.inputs["From Min"].default_value = 0.2
    dry_rough.inputs["From Max"].default_value = 0.8
    dry_rough.inputs["To Min"].default_value = 0.52
    dry_rough.inputs["To Max"].default_value = 0.78
    links.new(c_mix1.outputs["Result"], dry_rough.inputs["Value"])

    rough_water = nt.nodes.new("ShaderNodeMix")
    rough_water.data_type = 'FLOAT'
    rough_water.inputs["A"].default_value = 0.22
    links.new(wet_map.outputs["Result"], rough_water.inputs["Factor"])
    links.new(dry_rough.outputs["Result"], rough_water.inputs["B"])
    links.new(rough_water.outputs["Result"], bsdf.inputs["Roughness"])

    coat_map = nt.nodes.new("ShaderNodeMapRange")
    coat_map.inputs["From Min"].default_value = 0.11
    coat_map.inputs["From Max"].default_value = 0.03
    coat_map.inputs["To Min"].default_value = 0.02
    coat_map.inputs["To Max"].default_value = 0.92
    links.new(sep_pos.outputs["Z"], coat_map.inputs["Value"])
    links.new(coat_map.outputs["Result"], bsdf.inputs["Coat Weight"])
    bsdf.inputs["Coat Roughness"].default_value = 0.05
    bsdf.inputs["Sheen Weight"].default_value = 0.25

    # Two-stage high-frequency granite & fissure bump
    b1_h = nt.nodes.new("ShaderNodeMix")
    b1_h.data_type = 'FLOAT'
    b1_h.inputs["Factor"].default_value = 0.65
    links.new(fiss_ramp.outputs["Color"], b1_h.inputs["A"])
    links.new(n_med.outputs["Fac"], b1_h.inputs["B"])

    bump1 = nt.nodes.new("ShaderNodeBump")
    bump1.inputs["Strength"].default_value = 0.62
    bump1.inputs["Distance"].default_value = 0.045
    links.new(b1_h.outputs["Result"], bump1.inputs["Height"])

    b2_h = nt.nodes.new("ShaderNodeMix")
    b2_h.data_type = 'FLOAT'
    b2_h.inputs["Factor"].default_value = 0.45
    links.new(n_hi.outputs["Fac"], b2_h.inputs["A"])
    links.new(n_micro.outputs["Fac"], b2_h.inputs["B"])

    bump2 = nt.nodes.new("ShaderNodeBump")
    bump2.inputs["Strength"].default_value = 0.45
    bump2.inputs["Distance"].default_value = 0.012
    links.new(b2_h.outputs["Result"], bump2.inputs["Height"])
    links.new(bump1.outputs["Normal"], bump2.inputs["Normal"])
    links.new(bump2.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_waterfall_mat():
    """
    Silky multi-tier cascading waterfall material:
    Multi-frequency longitudinal whitewater silk threads & feathered alpha streaks
    blending aerated snow-white water ribbons over wet basalt & emerald pools.
    """
    mat, nt, bsdf, _ = _new_mat("Mat_WaterfallSheet")
    links = nt.links

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # UV.x = width across curtain, UV.y = flow along cascade (0 at crest -> 1 at plunge)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (18.0, 0.95, 1.0)
    links.new(tc.outputs["UV"], mp.inputs["Vector"])

    mp_fine = nt.nodes.new("ShaderNodeMapping")
    mp_fine.inputs["Scale"].default_value = (56.0, 1.85, 1.0)
    links.new(tc.outputs["UV"], mp_fine.inputs["Vector"])

    mp_micro = nt.nodes.new("ShaderNodeMapping")
    mp_micro.inputs["Scale"].default_value = (125.0, 3.2, 1.0)
    links.new(tc.outputs["UV"], mp_micro.inputs["Vector"])

    n_streaks = nt.nodes.new("ShaderNodeTexNoise")
    n_streaks.noise_type = 'RIDGED_MULTIFRACTAL'
    n_streaks.inputs["Scale"].default_value = 1.6
    n_streaks.inputs["Detail"].default_value = 7.0
    n_streaks.inputs["Roughness"].default_value = 0.55
    links.new(mp.outputs["Vector"], n_streaks.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.noise_type = 'FBM'
    n_fine.inputs["Scale"].default_value = 2.0
    n_fine.inputs["Detail"].default_value = 6.0
    links.new(mp_fine.outputs["Vector"], n_fine.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.noise_type = 'FBM'
    n_micro.inputs["Scale"].default_value = 1.8
    n_micro.inputs["Detail"].default_value = 4.0
    links.new(mp_micro.outputs["Vector"], n_micro.inputs["Vector"])

    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])

    plunge_boost = nt.nodes.new("ShaderNodeMapRange")
    plunge_boost.inputs["From Min"].default_value = 0.58
    plunge_boost.inputs["From Max"].default_value = 0.98
    plunge_boost.inputs["To Min"].default_value = 0.0
    plunge_boost.inputs["To Max"].default_value = 0.45
    links.new(sep_uv.outputs["Y"], plunge_boost.inputs["Value"])

    crest_boost = nt.nodes.new("ShaderNodeMapRange")
    crest_boost.inputs["From Min"].default_value = 0.28
    crest_boost.inputs["From Max"].default_value = 0.12
    crest_boost.inputs["To Min"].default_value = 0.0
    crest_boost.inputs["To Max"].default_value = 0.28
    links.new(sep_uv.outputs["Y"], crest_boost.inputs["Value"])

    foam_c1 = nt.nodes.new("ShaderNodeMix")
    foam_c1.data_type = 'FLOAT'
    foam_c1.inputs["Factor"].default_value = 0.42
    links.new(n_streaks.outputs["Fac"], foam_c1.inputs["A"])
    links.new(n_fine.outputs["Fac"], foam_c1.inputs["B"])

    foam_combine = nt.nodes.new("ShaderNodeMix")
    foam_combine.data_type = 'FLOAT'
    foam_combine.inputs["Factor"].default_value = 0.28
    links.new(foam_c1.outputs["Result"], foam_combine.inputs["A"])
    links.new(n_micro.outputs["Fac"], foam_combine.inputs["B"])

    add1 = nt.nodes.new("ShaderNodeMath")
    add1.operation = 'ADD'
    links.new(foam_combine.outputs["Result"], add1.inputs[0])
    links.new(plunge_boost.outputs["Result"], add1.inputs[1])

    add2 = nt.nodes.new("ShaderNodeMath")
    add2.operation = 'ADD'
    links.new(add1.outputs["Value"], add2.inputs[0])
    links.new(crest_boost.outputs["Result"], add2.inputs[1])

    foam_mask = nt.nodes.new("ShaderNodeValToRGB")
    foam_mask.color_ramp.elements[0].position = 0.34
    foam_mask.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    foam_mask.color_ramp.elements[1].position = 0.72
    foam_mask.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(add2.outputs["Value"], foam_mask.inputs["Fac"])

    # Color: clear jade-aqua water -> bright sunlit aerated whitewater silk
    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = 'RGBA'
    col_mix.inputs["A"].default_value = (0.68, 0.90, 0.86, 1.0)
    col_mix.inputs["B"].default_value = (0.98, 0.99, 1.00, 1.0)
    links.new(foam_mask.outputs["Color"], col_mix.inputs["Factor"])
    links.new(col_mix.outputs["Result"], bsdf.inputs["Base Color"])

    # Feathered side edges & delicate ribbon gaps so dark mossy basalt peeks organically through thin water veils!
    edge_dist = nt.nodes.new("ShaderNodeMath")
    edge_dist.operation = 'SUBTRACT'
    edge_dist.inputs[1].default_value = 0.5
    links.new(sep_uv.outputs["X"], edge_dist.inputs[0])
    edge_abs = nt.nodes.new("ShaderNodeMath")
    edge_abs.operation = 'ABSOLUTE'
    links.new(edge_dist.outputs["Value"], edge_abs.inputs[0])
    edge_fade = nt.nodes.new("ShaderNodeMapRange")
    edge_fade.inputs["From Min"].default_value = 0.42
    edge_fade.inputs["From Max"].default_value = 0.50
    edge_fade.inputs["To Min"].default_value = 1.0
    edge_fade.inputs["To Max"].default_value = 0.05
    links.new(edge_abs.outputs["Value"], edge_fade.inputs["Value"])

    alpha_ribbon = nt.nodes.new("ShaderNodeMapRange")
    alpha_ribbon.inputs["From Min"].default_value = 0.22
    alpha_ribbon.inputs["From Max"].default_value = 0.62
    alpha_ribbon.inputs["To Min"].default_value = 0.36
    alpha_ribbon.inputs["To Max"].default_value = 0.96
    links.new(add2.outputs["Value"], alpha_ribbon.inputs["Value"])

    alpha_mul = nt.nodes.new("ShaderNodeMath")
    alpha_mul.operation = 'MULTIPLY'
    links.new(alpha_ribbon.outputs["Result"], alpha_mul.inputs[0])
    links.new(edge_fade.outputs["Result"], alpha_mul.inputs[1])
    links.new(alpha_mul.outputs["Value"], bsdf.inputs["Alpha"])

    trans_mix = nt.nodes.new("ShaderNodeMix")
    trans_mix.data_type = 'FLOAT'
    trans_mix.inputs["A"].default_value = 0.72
    trans_mix.inputs["B"].default_value = 0.12
    links.new(foam_mask.outputs["Color"], trans_mix.inputs["Factor"])
    links.new(trans_mix.outputs["Result"], bsdf.inputs["Transmission Weight"])

    rough_mix = nt.nodes.new("ShaderNodeMix")
    rough_mix.data_type = 'FLOAT'
    rough_mix.inputs["A"].default_value = 0.06
    rough_mix.inputs["B"].default_value = 0.34
    links.new(foam_mask.outputs["Color"], rough_mix.inputs["Factor"])
    links.new(rough_mix.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Subsurface Weight"].default_value = 0.48
    bsdf.inputs["Subsurface Scale"].default_value = 0.08
    bsdf.inputs["Coat Weight"].default_value = 0.45
    bsdf.inputs["Coat Roughness"].default_value = 0.04

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.022
    links.new(foam_combine.outputs["Result"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_foam_mat():
    """Sparkling aerated fine water droplets & micro-splash spray at waterfall impact."""
    mat, nt, bsdf, _ = _new_mat("Mat_ChurningFoam")
    links = nt.links

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.noise_type = 'FBM'
    n1.inputs["Scale"].default_value = 14.0
    n1.inputs["Detail"].default_value = 8.0
    links.new(geom.outputs["Position"], n1.inputs["Vector"])

    bsdf.inputs["Base Color"].default_value = (0.97, 0.99, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.16
    bsdf.inputs["Transmission Weight"].default_value = 0.45
    bsdf.inputs["Subsurface Weight"].default_value = 0.55
    bsdf.inputs["Subsurface Scale"].default_value = 0.06
    bsdf.inputs["Alpha"].default_value = 0.78

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.012
    links.new(n1.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_lacy_water_foam_mat():
    """
    Feathered lacy whitewater foam wake floating on the emerald plunge pools:
    UV.y = 0 at waterfall impact line -> 1 downstream, UV.x = 0..1 across width.
    Dissolves seamlessly into the emerald water via bubbly FBM/Voronoi alpha lace!
    """
    mat, nt, bsdf, _ = _new_mat("Mat_LacyWaterFoam")
    links = nt.links

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])

    # Flow-stretched lacy foam filaments & bubble cells
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (3.2, 1.4, 1.0)
    links.new(geom.outputs["Position"], mp.inputs["Vector"])

    n_fbm = nt.nodes.new("ShaderNodeTexNoise")
    n_fbm.noise_type = 'FBM'
    n_fbm.inputs["Scale"].default_value = 3.8
    n_fbm.inputs["Detail"].default_value = 9.0
    n_fbm.inputs["Roughness"].default_value = 0.62
    links.new(mp.outputs["Vector"], n_fbm.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 16.0
    links.new(mp.outputs["Vector"], vor.inputs["Vector"])

    # Radial/downstream envelope: dense whitewater at UV.y=0..0.28, lacy trails dissolving to 0 by UV.y=1.0
    y_env = nt.nodes.new("ShaderNodeMapRange")
    y_env.inputs["From Min"].default_value = 0.05
    y_env.inputs["From Max"].default_value = 0.98
    y_env.inputs["To Min"].default_value = 1.05
    y_env.inputs["To Max"].default_value = 0.0
    links.new(sep_uv.outputs["Y"], y_env.inputs["Value"])

    # Side envelope across UV.x (0..1 -> peak at 0.5, fade at 0 & 1)
    x_sub = nt.nodes.new("ShaderNodeMath")
    x_sub.operation = 'SUBTRACT'
    x_sub.inputs[1].default_value = 0.5
    links.new(sep_uv.outputs["X"], x_sub.inputs[0])
    x_abs = nt.nodes.new("ShaderNodeMath")
    x_abs.operation = 'ABSOLUTE'
    links.new(x_sub.outputs["Value"], x_abs.inputs[0])
    x_env = nt.nodes.new("ShaderNodeMapRange")
    x_env.inputs["From Min"].default_value = 0.25
    x_env.inputs["From Max"].default_value = 0.50
    x_env.inputs["To Min"].default_value = 1.0
    x_env.inputs["To Max"].default_value = 0.0
    links.new(x_abs.outputs["Value"], x_env.inputs["Value"])

    env_mul = nt.nodes.new("ShaderNodeMath")
    env_mul.operation = 'MULTIPLY'
    links.new(y_env.outputs["Result"], env_mul.inputs[0])
    links.new(x_env.outputs["Result"], env_mul.inputs[1])

    lace_tex = nt.nodes.new("ShaderNodeMix")
    lace_tex.data_type = 'FLOAT'
    lace_tex.inputs["Factor"].default_value = 0.38
    links.new(n_fbm.outputs["Fac"], lace_tex.inputs["A"])
    links.new(vor.outputs["Distance"], lace_tex.inputs["B"])

    foam_density = nt.nodes.new("ShaderNodeMath")
    foam_density.operation = 'MULTIPLY'
    links.new(env_mul.outputs["Value"], foam_density.inputs[0])
    links.new(lace_tex.outputs["Result"], foam_density.inputs[1])

    # Boost core directly under waterfall impact (UV.y < 0.22)
    core_boost = nt.nodes.new("ShaderNodeMapRange")
    core_boost.inputs["From Min"].default_value = 0.26
    core_boost.inputs["From Max"].default_value = 0.02
    core_boost.inputs["To Min"].default_value = 0.0
    core_boost.inputs["To Max"].default_value = 0.52
    links.new(sep_uv.outputs["Y"], core_boost.inputs["Value"])

    core_masked = nt.nodes.new("ShaderNodeMath")
    core_masked.operation = 'MULTIPLY'
    links.new(core_boost.outputs["Result"], core_masked.inputs[0])
    links.new(x_env.outputs["Result"], core_masked.inputs[1])

    total_d = nt.nodes.new("ShaderNodeMath")
    total_d.operation = 'ADD'
    links.new(foam_density.outputs["Value"], total_d.inputs[0])
    links.new(core_masked.outputs["Value"], total_d.inputs[1])

    alpha_ramp = nt.nodes.new("ShaderNodeValToRGB")
    alpha_ramp.color_ramp.elements[0].position = 0.26
    alpha_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    alpha_ramp.color_ramp.elements[1].position = 0.62
    alpha_ramp.color_ramp.elements[1].color = (0.94, 0.94, 0.94, 1.0)
    links.new(total_d.outputs["Value"], alpha_ramp.inputs["Fac"])

    bsdf.inputs["Base Color"].default_value = (0.96, 0.99, 0.99, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.26
    bsdf.inputs["Subsurface Weight"].default_value = 0.55
    bsdf.inputs["Subsurface Scale"].default_value = 0.08
    links.new(alpha_ramp.outputs["Color"], bsdf.inputs["Alpha"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.015
    links.new(lace_tex.outputs["Result"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_emerald_water_mat():
    """
    Crystal-clear emerald plunge pool & shallow mountain stream shader:
    - High refractive clarity (Transmission=0.96, IOR=1.333) so shallow foreground pebbles are razor-sharp
    - Physical Volume Absorption + subtle turquoise-emerald Volume Scatter so the 2.4m deep sunlit plunge pool
      glows like authentic translucent Jiuzhaigou/Kyoto emerald jade while 15cm shallows stay crystal clear!
    """
    mat, nt, bsdf, out = _new_mat("Mat_EmeraldStreamWater")
    links = nt.links

    geom = nt.nodes.new("ShaderNodeNewGeometry")

    bsdf.inputs["Base Color"].default_value = (0.85, 0.98, 0.94, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.018
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Transmission Weight"].default_value = 0.96
    bsdf.inputs["Specular IOR Level"].default_value = 0.54

    # Stretched gentle stream current ripples
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.8, 0.95, 1.0)
    links.new(geom.outputs["Position"], mp.inputs["Vector"])

    n_rip1 = nt.nodes.new("ShaderNodeTexNoise")
    n_rip1.noise_type = 'FBM'
    n_rip1.inputs["Scale"].default_value = 2.6
    n_rip1.inputs["Detail"].default_value = 5.0
    n_rip1.inputs["Roughness"].default_value = 0.45
    links.new(mp.outputs["Vector"], n_rip1.inputs["Vector"])

    n_rip2 = nt.nodes.new("ShaderNodeTexNoise")
    n_rip2.noise_type = 'FBM'
    n_rip2.inputs["Scale"].default_value = 9.5
    n_rip2.inputs["Detail"].default_value = 4.0
    links.new(mp.outputs["Vector"], n_rip2.inputs["Vector"])

    rip_mix = nt.nodes.new("ShaderNodeMix")
    rip_mix.data_type = 'FLOAT'
    rip_mix.inputs["Factor"].default_value = 0.30
    links.new(n_rip1.outputs["Fac"], rip_mix.inputs["A"])
    links.new(n_rip2.outputs["Fac"], rip_mix.inputs["B"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.045
    bump.inputs["Distance"].default_value = 0.010
    links.new(rip_mix.outputs["Result"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Physical Volume Absorption + subtle Jade-Emerald Volume Scatter!
    vol_abs = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol_abs.location = (350, -240)
    vol_abs.inputs["Color"].default_value = (0.14, 0.82, 0.62, 1.0)
    vol_abs.inputs["Density"].default_value = 0.82

    vol_scat = nt.nodes.new("ShaderNodeVolumeScatter")
    vol_scat.location = (350, -400)
    vol_scat.inputs["Color"].default_value = (0.12, 0.78, 0.56, 1.0)
    vol_scat.inputs["Density"].default_value = 0.095
    vol_scat.inputs["Anisotropy"].default_value = 0.55

    vol_add = nt.nodes.new("ShaderNodeAddShader")
    vol_add.location = (620, -300)
    links.new(vol_abs.outputs["Volume"], vol_add.inputs[0])
    links.new(vol_scat.outputs["Volume"], vol_add.inputs[1])
    links.new(vol_add.outputs["Shader"], out.inputs["Volume"])
    return mat


def build_red_lacquer_wood_mat():
    """Classical Chinese cinnabar/vermilion lacquer pillar wood with subtle grain & clear coat."""
    mat, nt, bsdf, _ = _new_mat("Mat_VermilionWood")
    links = nt.links

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (4.0, 4.0, 0.45)
    links.new(tc.outputs["Object"], mp.inputs["Vector"])

    n_grain = nt.nodes.new("ShaderNodeTexNoise")
    n_grain.noise_type = 'FBM'
    n_grain.inputs["Scale"].default_value = 8.0
    n_grain.inputs["Detail"].default_value = 7.0
    links.new(mp.outputs["Vector"], n_grain.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.2
    ramp.color_ramp.elements[0].color = (0.26, 0.022, 0.016, 1.0)  # Aged deep cinnabar
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.48, 0.048, 0.028, 1.0)  # Warm vermilion lacquer
    links.new(n_grain.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Coat Weight"].default_value = 0.45
    bsdf.inputs["Coat Roughness"].default_value = 0.12

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.005
    links.new(n_grain.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_dark_timber_mat():
    """Dark chestnut/nanmu structural brackets (Dougong), beams & rafters."""
    mat, nt, bsdf, _ = _new_mat("Mat_DarkTimber")
    links = nt.links

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_grain = nt.nodes.new("ShaderNodeTexNoise")
    n_grain.inputs["Scale"].default_value = 12.0
    n_grain.inputs["Detail"].default_value = 6.0
    links.new(tc.outputs["Object"], n_grain.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.048, 0.024, 0.014, 1.0)
    ramp.color_ramp.elements[1].color = (0.135, 0.068, 0.036, 1.0)
    links.new(n_grain.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.46
    bsdf.inputs["Coat Weight"].default_value = 0.18
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.006
    links.new(n_grain.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_grey_tile_mat():
    """Classical Chinese curved grey-blue roof tiles (小青瓦) with per-tile subtle hue variation."""
    mat, nt, bsdf, _ = _new_mat("Mat_ClassicalGreyTile")
    links = nt.links

    obj_info = nt.nodes.new("ShaderNodeObjectInfo")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    n_tex = nt.nodes.new("ShaderNodeTexNoise")
    n_tex.inputs["Scale"].default_value = 16.0
    n_tex.inputs["Detail"].default_value = 7.0
    links.new(geom.outputs["Position"], n_tex.inputs["Vector"])

    mix_f = nt.nodes.new("ShaderNodeMix")
    mix_f.data_type = 'FLOAT'
    mix_f.inputs["Factor"].default_value = 0.55
    links.new(n_tex.outputs["Fac"], mix_f.inputs["A"])
    links.new(obj_info.outputs["Random"], mix_f.inputs["B"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.15
    ramp.color_ramp.elements[0].color = (0.045, 0.052, 0.062, 1.0)  # Deep slate blue-grey
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.145, 0.158, 0.172, 1.0)  # Weathered clay grey
    links.new(mix_f.outputs["Result"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.48
    bsdf.inputs["Coat Weight"].default_value = 0.22
    bsdf.inputs["Coat Roughness"].default_value = 0.18

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.008
    links.new(n_tex.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_carved_stone_mat():
    """
    Ancient hand-laid bluestone/granite ashlar masonry shader (青石砌筑须弥座/石阶/栏板):
    - Triplanar staggered cut-stone masonry joints (砌石砖缝与灰缝凹槽) on vertical walls & steps
    - High-frequency chiseled granite pores & micro-grain (Scale 35 / 140 / 380)
    - Weathered moss & lichen creeping naturally along mortar joints and damp stone recesses.
    """
    mat, nt, bsdf, _ = _new_mat("Mat_CarvedBluestone")
    links = nt.links

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_pos = nt.nodes.new("ShaderNodeSeparateXYZ")
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    # Build wrap-around world-space masonry coordinate: u = X + Y (works cleanly across all 6 hex sides & curved stairs!), v = Z
    u_sum = nt.nodes.new("ShaderNodeMath")
    u_sum.operation = 'ADD'
    links.new(sep_pos.outputs["X"], u_sum.inputs[0])
    links.new(sep_pos.outputs["Y"], u_sum.inputs[1])

    # Subtle hand-chiseled irregularity along mortar lines
    n_edge = nt.nodes.new("ShaderNodeTexNoise")
    n_edge.inputs["Scale"].default_value = 18.0
    n_edge.inputs["Detail"].default_value = 5.0
    links.new(geom.outputs["Position"], n_edge.inputs["Vector"])

    edge_wob = nt.nodes.new("ShaderNodeMath")
    edge_wob.operation = 'MULTIPLY'
    edge_wob.inputs[1].default_value = 0.025
    links.new(n_edge.outputs["Fac"], edge_wob.inputs[0])

    u_wob = nt.nodes.new("ShaderNodeMath")
    u_wob.operation = 'ADD'
    links.new(u_sum.outputs["Value"], u_wob.inputs[0])
    links.new(edge_wob.outputs["Value"], u_wob.inputs[1])

    z_wob = nt.nodes.new("ShaderNodeMath")
    z_wob.operation = 'ADD'
    links.new(sep_pos.outputs["Z"], z_wob.inputs[0])
    links.new(edge_wob.outputs["Value"], z_wob.inputs[1])

    comb_uv = nt.nodes.new("ShaderNodeCombineXYZ")
    links.new(u_wob.outputs["Value"], comb_uv.inputs["X"])
    links.new(z_wob.outputs["Value"], comb_uv.inputs["Y"])

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.offset_frequency = 2
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.018
    brick.inputs["Mortar Smooth"].default_value = 0.35
    brick.inputs["Bias"].default_value = 0.0
    brick.inputs["Brick Width"].default_value = 0.68
    brick.inputs["Row Height"].default_value = 0.28
    brick.inputs["Color1"].default_value = (0.17, 0.178, 0.172, 1.0)
    brick.inputs["Color2"].default_value = (0.28, 0.288, 0.276, 1.0)
    brick.inputs["Mortar"].default_value = (0.048, 0.054, 0.046, 1.0)
    links.new(comb_uv.outputs["Vector"], brick.inputs["Vector"])

    # High-frequency chiseled granite grain (Scale 35 / 140 / 380!)
    n_med = nt.nodes.new("ShaderNodeTexNoise")
    n_med.noise_type = 'RIDGED_MULTIFRACTAL'
    n_med.inputs["Scale"].default_value = 35.0
    n_med.inputs["Detail"].default_value = 10.0
    links.new(geom.outputs["Position"], n_med.inputs["Vector"])

    n_hi = nt.nodes.new("ShaderNodeTexNoise")
    n_hi.noise_type = 'FBM'
    n_hi.inputs["Scale"].default_value = 140.0
    n_hi.inputs["Detail"].default_value = 8.0
    links.new(geom.outputs["Position"], n_hi.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 380.0
    n_micro.inputs["Detail"].default_value = 5.0
    links.new(geom.outputs["Position"], n_micro.inputs["Vector"])

    gran_ramp = nt.nodes.new("ShaderNodeValToRGB")
    gran_ramp.color_ramp.elements[0].position = 0.20
    gran_ramp.color_ramp.elements[0].color = (0.62, 0.63, 0.61, 1.0)
    gran_ramp.color_ramp.elements[1].position = 0.82
    gran_ramp.color_ramp.elements[1].color = (1.18, 1.16, 1.12, 1.0)
    links.new(n_hi.outputs["Fac"], gran_ramp.inputs["Fac"])

    stone_base = nt.nodes.new("ShaderNodeMix")
    stone_base.data_type = 'RGBA'
    stone_base.blend_type = 'MULTIPLY'
    stone_base.inputs["Factor"].default_value = 0.85
    links.new(brick.outputs["Color"], stone_base.inputs["A"])
    links.new(gran_ramp.outputs["Color"], stone_base.inputs["B"])

    # Weathered moss patina concentrated in mortar joints (brick Fac > 0.3) & organic patches
    n_patch = nt.nodes.new("ShaderNodeTexNoise")
    n_patch.inputs["Scale"].default_value = 1.9
    n_patch.inputs["Detail"].default_value = 7.0
    n_patch.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], n_patch.inputs["Vector"])

    joint_moss = nt.nodes.new("ShaderNodeMath")
    joint_moss.operation = 'MULTIPLY'
    joint_moss.inputs[1].default_value = 0.38
    links.new(brick.outputs["Fac"], joint_moss.inputs[0])

    moss_sum = nt.nodes.new("ShaderNodeMath")
    moss_sum.operation = 'ADD'
    links.new(n_patch.outputs["Fac"], moss_sum.inputs[0])
    links.new(joint_moss.outputs["Value"], moss_sum.inputs[1])

    moss_r = nt.nodes.new("ShaderNodeValToRGB")
    moss_r.color_ramp.elements[0].position = 0.64
    moss_r.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    moss_r.color_ramp.elements[1].position = 0.86
    moss_r.color_ramp.elements[1].color = (0.78, 0.78, 0.78, 1.0)
    links.new(moss_sum.outputs["Value"], moss_r.inputs["Fac"])

    moss_mix = nt.nodes.new("ShaderNodeMix")
    moss_mix.data_type = 'RGBA'
    moss_mix.inputs["B"].default_value = (0.075, 0.145, 0.038, 1.0)
    links.new(moss_r.outputs["Color"], moss_mix.inputs["Factor"])
    links.new(stone_base.outputs["Result"], moss_mix.inputs["A"])
    links.new(moss_mix.outputs["Result"], bsdf.inputs["Base Color"])

    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.inputs["From Min"].default_value = 0.2
    rough_map.inputs["From Max"].default_value = 0.8
    rough_map.inputs["To Min"].default_value = 0.62
    rough_map.inputs["To Max"].default_value = 0.86
    links.new(n_med.outputs["Fac"], rough_map.inputs["Value"])
    links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

    # Two-stage Bump: Deep Ashlar Mortar Grooves -> High-Frequency Chiseled Granite Grit!
    inv_mortar = nt.nodes.new("ShaderNodeMath")
    inv_mortar.operation = 'SUBTRACT'
    inv_mortar.inputs[0].default_value = 1.0
    links.new(brick.outputs["Fac"], inv_mortar.inputs[1])

    macro_b = nt.nodes.new("ShaderNodeMix")
    macro_b.data_type = 'FLOAT'
    macro_b.inputs["Factor"].default_value = 0.35
    links.new(inv_mortar.outputs["Value"], macro_b.inputs["A"])
    links.new(n_med.outputs["Fac"], macro_b.inputs["B"])

    bump_joints = nt.nodes.new("ShaderNodeBump")
    bump_joints.inputs["Strength"].default_value = 0.82
    bump_joints.inputs["Distance"].default_value = 0.055
    links.new(macro_b.outputs["Result"], bump_joints.inputs["Height"])

    micro_b = nt.nodes.new("ShaderNodeMix")
    micro_b.data_type = 'FLOAT'
    micro_b.inputs["Factor"].default_value = 0.45
    links.new(n_hi.outputs["Fac"], micro_b.inputs["A"])
    links.new(n_micro.outputs["Fac"], micro_b.inputs["B"])

    bump_grit = nt.nodes.new("ShaderNodeBump")
    bump_grit.inputs["Strength"].default_value = 0.46
    bump_grit.inputs["Distance"].default_value = 0.014
    links.new(micro_b.outputs["Result"], bump_grit.inputs["Height"])
    links.new(bump_joints.outputs["Normal"], bump_grit.inputs["Normal"])
    links.new(bump_grit.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_bronze_mat():
    """Gilded antique bronze for roof finial (宝顶) and eave wind-chime bells (铜风铃)."""
    mat, nt, bsdf, _ = _new_mat("Mat_AntiqueBronze")
    links = nt.links

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 6.0
    links.new(geom.outputs["Position"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (0.18, 0.28, 0.21, 1.0)  # Subtle verdigris patina
    e1 = ramp.color_ramp.elements.new(0.45)
    e1.color = (0.62, 0.44, 0.16, 1.0)                           # Warm antique bronze
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.86, 0.66, 0.26, 1.0)  # Gilded brass highlight
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.88
    bsdf.inputs["Roughness"].default_value = 0.26
    return mat


def build_lantern_glow_mat():
    """Warm candlelit oiled-paper glow inside classical stone lanterns."""
    mat, nt, bsdf, _ = _new_mat("Mat_LanternPaperGlow")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.78, 0.42, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.55
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.58, 0.18, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 7.5
    return mat


def build_plaque_mat():
    """Ebony wood plaque with gold-rimmed lacquer sheen."""
    mat, nt, bsdf, _ = _new_mat("Mat_PlaqueEbony")
    bsdf.inputs["Base Color"].default_value = (0.025, 0.020, 0.018, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Coat Weight"].default_value = 0.65
    return mat


def build_fern_mat():
    """Lush mountain fern & streamside foliage."""
    mat, nt, bsdf, _ = _new_mat("Mat_MountainFern")
    links = nt.links
    obj_info = nt.nodes.new("ShaderNodeObjectInfo")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.045, 0.145, 0.028, 1.0)
    ramp.color_ramp.elements[1].color = (0.165, 0.285, 0.045, 1.0)
    links.new(obj_info.outputs["Random"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Subsurface Weight"].default_value = 0.38
    bsdf.inputs["Subsurface Scale"].default_value = 0.04
    bsdf.inputs["Roughness"].default_value = 0.38
    return mat


def build_simple_stone_mat(name, color, roughness, subsurf=0.0, coat=0.0):
    mat, _, bsdf, _ = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Subsurface Weight"].default_value = subsurf
    bsdf.inputs["Coat Weight"].default_value = coat
    return mat

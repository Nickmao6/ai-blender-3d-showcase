# -*- coding: utf-8 -*-
"""
Procedural PBR Materials for 02_雪山冰川圣湖 (Blender 4.5 LTS)
All materials use 100% procedural Cycles shader graphs.
"""
import bpy


def _new_mat(name):
    mat = bpy.data.materials.get(name)
    if mat:
        bpy.data.materials.remove(mat, do_unlink=True)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    return mat, nt, nt.nodes, nt.links


def build_materials():
    mats = {}
    mats["alpine_mountain"] = create_alpine_mountain_mat()
    mats["lake_water"] = create_emerald_water_mat()
    mats["shore_pebble"] = create_shore_pebble_mat()
    mats["granite_boulder"] = create_boulder_snow_mat()
    mats["ice_float"] = create_glacier_ice_mat()
    mats["weathered_log"] = create_wood_mat("Mat_WeatheredLog", (0.17, 0.105, 0.065, 1.0), (0.08, 0.048, 0.028, 1.0), 0.72, scale=6.5)
    mats["pier_plank"] = create_wood_mat("Mat_PierPlank", (0.21, 0.145, 0.095, 1.0), (0.10, 0.072, 0.048, 1.0), 0.66, scale=9.0)
    mats["boat_wood"] = create_wood_mat("Mat_BoatWood", (0.24, 0.13, 0.068, 1.0), (0.11, 0.055, 0.025, 1.0), 0.48, scale=11.0)
    mats["roof_shingle"] = create_wood_mat("Mat_RoofShingle", (0.09, 0.065, 0.048, 1.0), (0.045, 0.032, 0.024, 1.0), 0.82, scale=18.0)
    mats["pure_snow"] = create_pure_snow_mat()
    mats["chimney_stone"] = create_chimney_stone_mat()
    mats["warm_window"] = create_emissive_mat("Mat_WarmWindow", (1.0, 0.54, 0.16, 1.0), 16.5)
    mats["lantern_glow"] = create_emissive_mat("Mat_LanternGlow", (1.0, 0.62, 0.20, 1.0), 26.0)
    mats["dark_iron"] = create_iron_mat()
    mats["hemp_rope"] = create_wood_mat("Mat_HempRope", (0.34, 0.26, 0.15, 1.0), (0.20, 0.14, 0.07, 1.0), 0.88, scale=35.0)
    mats["spruce_trunk"] = create_wood_mat("Mat_SpruceTrunk", (0.11, 0.068, 0.042, 1.0), (0.05, 0.03, 0.018, 1.0), 0.86, scale=12.0)
    mats["spruce_foliage"] = create_spruce_foliage_mat()
    mats["morning_mist"] = create_morning_mist_mat()
    return mats


def create_alpine_mountain_mat():
    """Slope + Elevation + High-Frequency Multi-Scale Granite Crag & Wind-Snow Sastrugi PBR Shader."""
    mat, nt, nodes, links = _new_mat("Mat_AlpineMountain")
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geo = nodes.new("ShaderNodeNewGeometry")
    sep_n = nodes.new("ShaderNodeSeparateXYZ")
    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    links.new(geo.outputs["Normal"], sep_n.inputs["Vector"])
    links.new(geo.outputs["Position"], sep_p.inputs["Vector"])

    tex_coord = nodes.new("ShaderNodeTexCoord")

    # 1. Multi-scale snow/couloir breakup (Generated Scale 35 + 140 + 320 -> sharp jagged rock/snow transition!)
    n_macro = nodes.new("ShaderNodeTexNoise")
    n_macro.noise_type = 'RIDGED_MULTIFRACTAL'
    n_macro.inputs["Scale"].default_value = 36.0
    n_macro.inputs["Detail"].default_value = 12.0
    n_macro.inputs["Roughness"].default_value = 0.62
    links.new(tex_coord.outputs["Generated"], n_macro.inputs["Vector"])

    # Down-slope couloir snow chutes & high-frequency crevice streaks (Generated Scale 135)
    couloir_map = nodes.new("ShaderNodeMapping")
    couloir_map.inputs["Scale"].default_value = (1.6, 0.45, 0.9)
    links.new(tex_coord.outputs["Generated"], couloir_map.inputs["Vector"])

    n_ledge = nodes.new("ShaderNodeTexNoise")
    n_ledge.noise_type = 'RIDGED_MULTIFRACTAL'
    n_ledge.inputs["Scale"].default_value = 135.0
    n_ledge.inputs["Detail"].default_value = 12.0
    n_ledge.inputs["Roughness"].default_value = 0.68
    links.new(couloir_map.outputs["Vector"], n_ledge.inputs["Vector"])

    # Ultra-fine crack snow pockets (Generated Scale 340 -> ~1.5m razor-sharp crevices in Close-up 02!)
    n_crevice = nodes.new("ShaderNodeTexNoise")
    n_crevice.noise_type = 'HYBRID_MULTIFRACTAL'
    n_crevice.inputs["Scale"].default_value = 340.0
    n_crevice.inputs["Detail"].default_value = 10.0
    n_crevice.inputs["Roughness"].default_value = 0.65
    links.new(tex_coord.outputs["Generated"], n_crevice.inputs["Vector"])

    # 2. High-Frequency Tilted Granite Strata & Angular Crag Fractures (Generated Scale 110 ~ 480)
    strata_map = nodes.new("ShaderNodeMapping")
    strata_map.inputs["Rotation"].default_value = (0.32, -0.48, 0.24)
    strata_map.inputs["Scale"].default_value = (1.0, 1.0, 3.6)
    links.new(tex_coord.outputs["Generated"], strata_map.inputs["Vector"])

    n_strata = nodes.new("ShaderNodeTexNoise")
    n_strata.noise_type = 'RIDGED_MULTIFRACTAL'
    n_strata.inputs["Scale"].default_value = 145.0
    n_strata.inputs["Detail"].default_value = 14.0
    n_strata.inputs["Roughness"].default_value = 0.68
    links.new(strata_map.outputs["Vector"], n_strata.inputs["Vector"])

    vor_crag = nodes.new("ShaderNodeTexVoronoi")
    vor_crag.feature = 'DISTANCE_TO_EDGE'
    vor_crag.inputs["Scale"].default_value = 260.0
    links.new(tex_coord.outputs["Generated"], vor_crag.inputs["Vector"])

    # Fine micro-fracture rock grain (Object Scale 3.2 -> ~30cm crisp 4K detail!)
    n_micro_rock = nodes.new("ShaderNodeTexNoise")
    n_micro_rock.noise_type = 'RIDGED_MULTIFRACTAL'
    n_micro_rock.inputs["Scale"].default_value = 3.2
    n_micro_rock.inputs["Detail"].default_value = 10.0
    n_micro_rock.inputs["Roughness"].default_value = 0.65
    links.new(tex_coord.outputs["Object"], n_micro_rock.inputs["Vector"])

    # Wind-carved alpine snow sastrugi ripples (anisotropic wind streaks on snowfields!)
    sastrugi_map = nodes.new("ShaderNodeMapping")
    sastrugi_map.inputs["Rotation"].default_value = (0.0, 0.15, 0.42)
    sastrugi_map.inputs["Scale"].default_value = (0.28, 1.15, 0.65)
    links.new(tex_coord.outputs["Object"], sastrugi_map.inputs["Vector"])

    n_sastrugi = nodes.new("ShaderNodeTexNoise")
    n_sastrugi.noise_type = 'RIDGED_MULTIFRACTAL'
    n_sastrugi.inputs["Scale"].default_value = 1.45
    n_sastrugi.inputs["Detail"].default_value = 10.0
    n_sastrugi.inputs["Roughness"].default_value = 0.58
    links.new(sastrugi_map.outputs["Vector"], n_sastrugi.inputs["Vector"])

    # Combine macro + couloir + fine crevice noise for crisp jagged rock/snow transition (zero smooth blobs!)
    n_c1 = nodes.new("ShaderNodeMix")
    n_c1.data_type = 'FLOAT'
    n_c1.inputs["Factor"].default_value = 0.48
    links.new(n_macro.outputs["Fac"], n_c1.inputs["A"])
    links.new(n_ledge.outputs["Fac"], n_c1.inputs["B"])

    n_comb = nodes.new("ShaderNodeMix")
    n_comb.data_type = 'FLOAT'
    n_comb.inputs["Factor"].default_value = 0.34
    links.new(n_c1.outputs["Result"], n_comb.inputs["A"])
    links.new(n_crevice.outputs["Fac"], n_comb.inputs["B"])

    n_shift = nodes.new("ShaderNodeMapRange")
    n_shift.inputs["From Min"].default_value = 0.0
    n_shift.inputs["From Max"].default_value = 1.0
    n_shift.inputs["To Min"].default_value = -0.20
    n_shift.inputs["To Max"].default_value = 0.20
    links.new(n_comb.outputs["Result"], n_shift.inputs["Value"])

    h_bonus = nodes.new("ShaderNodeMapRange")
    h_bonus.inputs["From Min"].default_value = 4.0
    h_bonus.inputs["From Max"].default_value = 180.0
    h_bonus.inputs["To Min"].default_value = -0.03
    h_bonus.inputs["To Max"].default_value = 0.24
    links.new(sep_p.outputs["Z"], h_bonus.inputs["Value"])

    add1 = nodes.new("ShaderNodeMath")
    add1.operation = 'ADD'
    links.new(sep_n.outputs["Z"], add1.inputs[0])
    links.new(n_shift.outputs["Result"], add1.inputs[1])

    add2 = nodes.new("ShaderNodeMath")
    add2.operation = 'ADD'
    links.new(add1.outputs["Value"], add2.inputs[0])
    links.new(h_bonus.outputs["Result"], add2.inputs[1])

    wet_mask = nodes.new("ShaderNodeMapRange")
    wet_mask.inputs["From Min"].default_value = 0.15
    wet_mask.inputs["From Max"].default_value = 0.90
    wet_mask.inputs["To Min"].default_value = 0.0
    wet_mask.inputs["To Max"].default_value = 1.0
    links.new(sep_p.outputs["Z"], wet_mask.inputs["Value"])

    # Tight crisp transition [0.50, 0.57] so rock-snow boundaries look chiseled & sharp at 4K telephoto!
    snow_ramp = nodes.new("ShaderNodeMapRange")
    snow_ramp.inputs["From Min"].default_value = 0.50
    snow_ramp.inputs["From Max"].default_value = 0.57
    snow_ramp.inputs["To Min"].default_value = 0.0
    snow_ramp.inputs["To Max"].default_value = 1.0
    links.new(add2.outputs["Value"], snow_ramp.inputs["Value"])

    snow_mask = nodes.new("ShaderNodeMath")
    snow_mask.operation = 'MULTIPLY'
    links.new(snow_ramp.outputs["Result"], snow_mask.inputs[0])
    links.new(wet_mask.outputs["Result"], snow_mask.inputs[1])

    # Deep cold charcoal-gneiss granite with crisp fracture crevices & mineral ridges
    rock_tex = nodes.new("ShaderNodeMix")
    rock_tex.data_type = 'FLOAT'
    rock_tex.inputs["Factor"].default_value = 0.44
    links.new(n_strata.outputs["Fac"], rock_tex.inputs["A"])
    links.new(vor_crag.outputs["Distance"], rock_tex.inputs["B"])

    rock_fine = nodes.new("ShaderNodeMix")
    rock_fine.data_type = 'FLOAT'
    rock_fine.inputs["Factor"].default_value = 0.30
    links.new(rock_tex.outputs["Result"], rock_fine.inputs["A"])
    links.new(n_micro_rock.outputs["Fac"], rock_fine.inputs["B"])

    rock_ramp = nodes.new("ShaderNodeValToRGB")
    cr = rock_ramp.color_ramp
    cr.elements[0].position = 0.14
    cr.elements[0].color = (0.028, 0.030, 0.036, 1.0)
    cr.elements[1].position = 0.84
    cr.elements[1].color = (0.175, 0.158, 0.145, 1.0)
    e_mid = cr.elements.new(0.46)
    e_mid.color = (0.082, 0.082, 0.088, 1.0)
    links.new(rock_fine.outputs["Result"], rock_ramp.inputs["Fac"])

    snow_col = nodes.new("ShaderNodeMix")
    snow_col.data_type = 'RGBA'
    snow_col.inputs["A"].default_value = (0.90, 0.92, 0.95, 1.0)
    snow_col.inputs["B"].default_value = (0.98, 0.97, 0.95, 1.0)
    links.new(n_macro.outputs["Fac"], snow_col.inputs["Factor"])

    col_mix = nodes.new("ShaderNodeMix")
    col_mix.data_type = 'RGBA'
    links.new(snow_mask.outputs["Value"], col_mix.inputs["Factor"])
    links.new(rock_ramp.outputs["Color"], col_mix.inputs["A"])
    links.new(snow_col.outputs["Result"], col_mix.inputs["B"])

    shore_dark = nodes.new("ShaderNodeMix")
    shore_dark.data_type = 'RGBA'
    shore_dark.inputs["A"].default_value = (0.055, 0.054, 0.050, 1.0)
    links.new(wet_mask.outputs["Result"], shore_dark.inputs["Factor"])
    links.new(col_mix.outputs["Result"], shore_dark.inputs["B"])
    links.new(shore_dark.outputs["Result"], bsdf.inputs["Base Color"])

    rough_mix = nodes.new("ShaderNodeMix")
    rough_mix.data_type = 'FLOAT'
    rough_mix.inputs["A"].default_value = 0.80
    rough_mix.inputs["B"].default_value = 0.42
    links.new(snow_mask.outputs["Value"], rough_mix.inputs["Factor"])
    links.new(rough_mix.outputs["Result"], bsdf.inputs["Roughness"])

    sss_mul = nodes.new("ShaderNodeMath")
    sss_mul.operation = 'MULTIPLY'
    sss_mul.inputs[1].default_value = 0.30
    links.new(snow_mask.outputs["Value"], sss_mul.inputs[0])
    links.new(sss_mul.outputs["Value"], bsdf.inputs["Subsurface Weight"])
    if "Subsurface Radius" in bsdf.inputs:
        bsdf.inputs["Subsurface Radius"].default_value = (0.85, 0.72, 0.65)
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.08

    # Two-Stage Cascaded High-Frequency Bump Pipeline:
    # Stage 1: Meso granite strata ledges & Voronoi crag cracks (rock) + wind-swept sastrugi ridges (snow)
    meso_h = nodes.new("ShaderNodeMix")
    meso_h.data_type = 'FLOAT'
    links.new(snow_mask.outputs["Value"], meso_h.inputs["Factor"])
    links.new(rock_tex.outputs["Result"], meso_h.inputs["A"])
    links.new(n_sastrugi.outputs["Fac"], meso_h.inputs["B"])

    meso_str = nodes.new("ShaderNodeMix")
    meso_str.data_type = 'FLOAT'
    meso_str.inputs["A"].default_value = 0.88
    meso_str.inputs["B"].default_value = 0.28
    links.new(snow_mask.outputs["Value"], meso_str.inputs["Factor"])

    bump_meso = nodes.new("ShaderNodeBump")
    bump_meso.inputs["Distance"].default_value = 1.45
    links.new(meso_str.outputs["Result"], bump_meso.inputs["Strength"])
    links.new(meso_h.outputs["Result"], bump_meso.inputs["Height"])

    # Stage 2: High-frequency micro-crag rock grain & powder snow crust chained onto Stage 1 Normal!
    micro_str = nodes.new("ShaderNodeMix")
    micro_str.data_type = 'FLOAT'
    micro_str.inputs["A"].default_value = 0.58
    micro_str.inputs["B"].default_value = 0.18
    links.new(snow_mask.outputs["Value"], micro_str.inputs["Factor"])

    bump_micro = nodes.new("ShaderNodeBump")
    bump_micro.inputs["Distance"].default_value = 0.35
    links.new(micro_str.outputs["Result"], bump_micro.inputs["Strength"])
    links.new(n_micro_rock.outputs["Fac"], bump_micro.inputs["Height"])
    links.new(bump_meso.outputs["Normal"], bump_micro.inputs["Normal"])
    links.new(bump_micro.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def create_emerald_water_mat():
    """Crystal-clear shallow water with rich glacial rock-flour emerald scatter & mirror reflection."""
    mat, nt, nodes, links = _new_mat("Mat_EmeraldLakeWater")
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.72, 0.96, 0.91, 1.0)
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Transmission Weight"].default_value = 0.96
    bsdf.inputs["Specular IOR Level"].default_value = 0.55
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex = nodes.new("ShaderNodeTexCoord")
    map_band = nodes.new("ShaderNodeMapping")
    map_band.inputs["Scale"].default_value = (0.012, 0.045, 0.02)
    links.new(tex.outputs["Object"], map_band.inputs["Vector"])

    n_band = nodes.new("ShaderNodeTexNoise")
    n_band.inputs["Scale"].default_value = 1.5
    n_band.inputs["Detail"].default_value = 3.0
    links.new(map_band.outputs["Vector"], n_band.inputs["Vector"])

    band_mask = nodes.new("ShaderNodeMapRange")
    band_mask.inputs["From Min"].default_value = 0.46
    band_mask.inputs["From Max"].default_value = 0.70
    band_mask.inputs["To Min"].default_value = 0.003
    band_mask.inputs["To Max"].default_value = 0.036
    links.new(n_band.outputs["Fac"], band_mask.inputs["Value"])
    links.new(band_mask.outputs["Result"], bsdf.inputs["Roughness"])

    map_rip = nodes.new("ShaderNodeMapping")
    map_rip.inputs["Scale"].default_value = (0.55, 1.45, 0.5)
    links.new(tex.outputs["Object"], map_rip.inputs["Vector"])

    n_rip = nodes.new("ShaderNodeTexNoise")
    n_rip.inputs["Scale"].default_value = 2.4
    n_rip.inputs["Detail"].default_value = 5.0
    n_rip.inputs["Roughness"].default_value = 0.45
    links.new(map_rip.outputs["Vector"], n_rip.inputs["Vector"])

    rip_str = nodes.new("ShaderNodeMapRange")
    rip_str.inputs["From Min"].default_value = 0.003
    rip_str.inputs["From Max"].default_value = 0.036
    rip_str.inputs["To Min"].default_value = 0.004
    rip_str.inputs["To Max"].default_value = 0.026
    links.new(band_mask.outputs["Result"], rip_str.inputs["Value"])

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.05
    links.new(rip_str.outputs["Result"], bump.inputs["Strength"])
    links.new(n_rip.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Depth-dependent Emerald Glacial Absorption + Rock-Flour Turquoise Tyndall Scatter!
    # At 0.2-0.6m depth: crystal clear showing underwater pebbles; at 3-11m depth: luminous emerald-jade!
    vol_abs = nodes.new("ShaderNodeVolumeAbsorption")
    vol_abs.inputs["Color"].default_value = (0.09, 0.68, 0.58, 1.0)
    vol_abs.inputs["Density"].default_value = 0.48

    vol_scat = nodes.new("ShaderNodeVolumeScatter")
    vol_scat.inputs["Color"].default_value = (0.08, 0.86, 0.70, 1.0)
    vol_scat.inputs["Density"].default_value = 0.088
    vol_scat.inputs["Anisotropy"].default_value = 0.42

    add_vol = nodes.new("ShaderNodeAddShader")
    links.new(vol_abs.outputs["Volume"], add_vol.inputs[0])
    links.new(vol_scat.outputs["Volume"], add_vol.inputs[1])
    links.new(add_vol.outputs["Shader"], out.inputs["Volume"])
    return mat


def create_shore_pebble_mat():
    """Lakebed & shoreline wet/dry multi-colored granite pebbles & cobbles."""
    mat, nt, nodes, links = _new_mat("Mat_ShorePebble")
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geo = nodes.new("ShaderNodeNewGeometry")
    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    links.new(geo.outputs["Position"], sep_p.inputs["Vector"])

    tex = nodes.new("ShaderNodeTexCoord")
    vor = nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 9.5
    links.new(tex.outputs["Object"], vor.inputs["Vector"])

    ramp = nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.08
    cr.elements[0].color = (0.12, 0.11, 0.10, 1.0)
    cr.elements[1].position = 0.92
    cr.elements[1].color = (0.44, 0.38, 0.31, 1.0)
    e1 = cr.elements.new(0.38)
    e1.color = (0.23, 0.25, 0.27, 1.0)
    e2 = cr.elements.new(0.68)
    e2.color = (0.35, 0.27, 0.20, 1.0)
    links.new(vor.outputs["Color"], ramp.inputs["Fac"])

    wet = nodes.new("ShaderNodeMapRange")
    wet.inputs["From Min"].default_value = 0.01
    wet.inputs["From Max"].default_value = 0.18
    wet.inputs["To Min"].default_value = 0.0
    wet.inputs["To Max"].default_value = 1.0
    links.new(sep_p.outputs["Z"], wet.inputs["Value"])

    # Keep underwater pebbles richly colored (not black!) so they gleam clearly under shallow water!
    col_wet = nodes.new("ShaderNodeMix")
    col_wet.data_type = 'RGBA'
    links.new(wet.outputs["Result"], col_wet.inputs["Factor"])
    # Slightly saturated dark-wet tint vs dry tint
    wet_tint = nodes.new("ShaderNodeMix")
    wet_tint.data_type = 'RGBA'
    wet_tint.inputs["Factor"].default_value = 0.28
    wet_tint.inputs["B"].default_value = (0.08, 0.10, 0.09, 1.0)
    links.new(ramp.outputs["Color"], wet_tint.inputs["A"])

    links.new(wet_tint.outputs["Result"], col_wet.inputs["A"])
    links.new(ramp.outputs["Color"], col_wet.inputs["B"])
    links.new(col_wet.outputs["Result"], bsdf.inputs["Base Color"])

    r_mix = nodes.new("ShaderNodeMix")
    r_mix.data_type = 'FLOAT'
    r_mix.inputs["A"].default_value = 0.14
    r_mix.inputs["B"].default_value = 0.66
    links.new(wet.outputs["Result"], r_mix.inputs["Factor"])
    links.new(r_mix.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.09
    links.new(vor.outputs["Distance"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def create_boulder_snow_mat():
    """Angular granite shoreline boulders & underwater cobbles with organic noise-broken snow cap."""
    mat, nt, nodes, links = _new_mat("Mat_BoulderSnow")
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geo = nodes.new("ShaderNodeNewGeometry")
    sep_n = nodes.new("ShaderNodeSeparateXYZ")
    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    links.new(geo.outputs["Normal"], sep_n.inputs["Vector"])
    links.new(geo.outputs["Position"], sep_p.inputs["Vector"])

    obj_info = nodes.new("ShaderNodeObjectInfo")
    tex = nodes.new("ShaderNodeTexCoord")

    noise = nodes.new("ShaderNodeTexNoise")
    noise.noise_type = 'RIDGED_MULTIFRACTAL'
    noise.inputs["Scale"].default_value = 3.8
    noise.inputs["Detail"].default_value = 10.0
    noise.inputs["Roughness"].default_value = 0.62
    links.new(tex.outputs["Object"], noise.inputs["Vector"])

    vor = nodes.new("ShaderNodeTexVoronoi")
    vor.feature = 'DISTANCE_TO_EDGE'
    vor.inputs["Scale"].default_value = 4.2
    links.new(tex.outputs["Object"], vor.inputs["Vector"])

    above_w = nodes.new("ShaderNodeMapRange")
    above_w.inputs["From Min"].default_value = 0.10
    above_w.inputs["From Max"].default_value = 0.28
    links.new(sep_p.outputs["Z"], above_w.inputs["Value"])

    # Break up snow rim organically with 3D noise so it never looks like a smooth painted line!
    n_jit = nodes.new("ShaderNodeMapRange")
    n_jit.inputs["To Min"].default_value = -0.18
    n_jit.inputs["To Max"].default_value = 0.16
    links.new(noise.outputs["Fac"], n_jit.inputs["Value"])

    nz_pert = nodes.new("ShaderNodeMath")
    nz_pert.operation = 'ADD'
    links.new(sep_n.outputs["Z"], nz_pert.inputs[0])
    links.new(n_jit.outputs["Result"], nz_pert.inputs[1])

    up_m = nodes.new("ShaderNodeMapRange")
    up_m.inputs["From Min"].default_value = 0.62
    up_m.inputs["From Max"].default_value = 0.76
    links.new(nz_pert.outputs["Value"], up_m.inputs["Value"])

    snow_f = nodes.new("ShaderNodeMath")
    snow_f.operation = 'MULTIPLY'
    links.new(above_w.outputs["Result"], snow_f.inputs[0])
    links.new(up_m.outputs["Result"], snow_f.inputs[1])

    # Vary granite & river-cobble mineral hue per stone instance (slate, quartz-cream, warm ochre-granite)
    stone_hue = nodes.new("ShaderNodeValToRGB")
    sh = stone_hue.color_ramp
    sh.elements[0].position = 0.05
    sh.elements[0].color = (0.16, 0.17, 0.20, 1.0)
    sh.elements[1].position = 0.95
    sh.elements[1].color = (0.48, 0.39, 0.29, 1.0)
    e_s = sh.elements.new(0.52)
    e_s.color = (0.31, 0.32, 0.34, 1.0)
    links.new(obj_info.outputs["Random"], stone_hue.inputs["Fac"])

    rock_c = nodes.new("ShaderNodeMix")
    rock_c.data_type = 'RGBA'
    rock_c.inputs["A"].default_value = (0.075, 0.075, 0.082, 1.0)
    links.new(noise.outputs["Fac"], rock_c.inputs["Factor"])
    links.new(stone_hue.outputs["Color"], rock_c.inputs["B"])

    final_c = nodes.new("ShaderNodeMix")
    final_c.data_type = 'RGBA'
    final_c.inputs["B"].default_value = (0.93, 0.95, 0.98, 1.0)
    links.new(snow_f.outputs["Value"], final_c.inputs["Factor"])
    links.new(rock_c.outputs["Result"], final_c.inputs["A"])
    links.new(final_c.outputs["Result"], bsdf.inputs["Base Color"])

    # Wet low-roughness sheen on underwater/waterline cobbles, matte on dry granite, crisp on snow
    dry_r = nodes.new("ShaderNodeMix")
    dry_r.data_type = 'FLOAT'
    dry_r.inputs["A"].default_value = 0.16
    dry_r.inputs["B"].default_value = 0.72
    links.new(above_w.outputs["Result"], dry_r.inputs["Factor"])

    rm = nodes.new("ShaderNodeMix")
    rm.data_type = 'FLOAT'
    rm.inputs["B"].default_value = 0.38
    links.new(snow_f.outputs["Value"], rm.inputs["Factor"])
    links.new(dry_r.outputs["Result"], rm.inputs["A"])
    links.new(rm.outputs["Result"], bsdf.inputs["Roughness"])

    sss = nodes.new("ShaderNodeMath")
    sss.operation = 'MULTIPLY'
    sss.inputs[1].default_value = 0.32
    links.new(snow_f.outputs["Value"], sss.inputs[0])
    links.new(sss.outputs["Value"], bsdf.inputs["Subsurface Weight"])

    b_mix = nodes.new("ShaderNodeMix")
    b_mix.data_type = 'FLOAT'
    b_mix.inputs["Factor"].default_value = 0.4
    links.new(noise.outputs["Fac"], b_mix.inputs["A"])
    links.new(vor.outputs["Distance"], b_mix.inputs["B"])

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.48
    bump.inputs["Distance"].default_value = 0.10
    links.new(b_mix.outputs["Result"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def create_glacier_ice_mat():
    mat, nt, nodes, links = _new_mat("Mat_GlacierIce")
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.78, 0.92, 0.98, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.12
    bsdf.inputs["IOR"].default_value = 1.31
    bsdf.inputs["Transmission Weight"].default_value = 0.86
    bsdf.inputs["Subsurface Weight"].default_value = 0.25
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex = nodes.new("ShaderNodeTexCoord")
    n = nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 8.0
    n.inputs["Detail"].default_value = 6.0
    links.new(tex.outputs["Object"], n.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.04
    links.new(n.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def create_wood_mat(name, col_a, col_b, roughness=0.72, scale=8.0):
    mat, nt, nodes, links = _new_mat(name)
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex = nodes.new("ShaderNodeTexCoord")
    mp = nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 6.5, 1.0)
    links.new(tex.outputs["Generated"], mp.inputs["Vector"])

    n = nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 10.0
    n.inputs["Distortion"].default_value = 1.2
    links.new(mp.outputs["Vector"], n.inputs["Vector"])

    mix = nodes.new("ShaderNodeMix")
    mix.data_type = 'RGBA'
    mix.inputs["A"].default_value = col_a
    mix.inputs["B"].default_value = col_b
    links.new(n.outputs["Fac"], mix.inputs["Factor"])
    links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.32
    bump.inputs["Distance"].default_value = 0.03
    links.new(n.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def create_pure_snow_mat():
    mat, nt, nodes, links = _new_mat("Mat_PureSnow")
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.94, 0.96, 0.99, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.38
    bsdf.inputs["Subsurface Weight"].default_value = 0.36
    if "Subsurface Radius" in bsdf.inputs:
        bsdf.inputs["Subsurface Radius"].default_value = (0.45, 0.65, 0.95)
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.08
    bsdf.inputs["Coat Weight"].default_value = 0.12
    bsdf.inputs["Coat Roughness"].default_value = 0.24
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex = nodes.new("ShaderNodeTexCoord")
    n = nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 28.0
    n.inputs["Detail"].default_value = 6.0
    links.new(tex.outputs["Object"], n.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.02
    links.new(n.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def create_chimney_stone_mat():
    mat, nt, nodes, links = _new_mat("Mat_ChimneyStone")
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.84
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex = nodes.new("ShaderNodeTexCoord")
    n = nodes.new("ShaderNodeTexNoise")
    n.noise_type = 'HYBRID_MULTIFRACTAL'
    n.inputs["Scale"].default_value = 11.0
    n.inputs["Detail"].default_value = 10.0
    links.new(tex.outputs["Object"], n.inputs["Vector"])

    mix = nodes.new("ShaderNodeMix")
    mix.data_type = 'RGBA'
    mix.inputs["A"].default_value = (0.09, 0.085, 0.082, 1.0)
    mix.inputs["B"].default_value = (0.25, 0.23, 0.21, 1.0)
    links.new(n.outputs["Fac"], mix.inputs["Factor"])
    links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.45
    bump.inputs["Distance"].default_value = 0.03
    links.new(n.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def create_emissive_mat(name, color, strength):
    mat, nt, nodes, links = _new_mat(name)
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Emission Color"].default_value = color
    bsdf.inputs["Emission Strength"].default_value = strength
    bsdf.inputs["Roughness"].default_value = 0.15
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_iron_mat():
    mat, nt, nodes, links = _new_mat("Mat_DarkIron")
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.045, 0.045, 0.05, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.88
    bsdf.inputs["Roughness"].default_value = 0.42
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_spruce_foliage_mat():
    """Deep alpine spruce pine needles with automatic upper-surface snow dusting."""
    mat, nt, nodes, links = _new_mat("Mat_SpruceFoliage")
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geo = nodes.new("ShaderNodeNewGeometry")
    sep_n = nodes.new("ShaderNodeSeparateXYZ")
    links.new(geo.outputs["Normal"], sep_n.inputs["Vector"])

    obj_info = nodes.new("ShaderNodeObjectInfo")
    tex = nodes.new("ShaderNodeTexCoord")
    n = nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 12.0
    n.inputs["Detail"].default_value = 6.0
    links.new(tex.outputs["Object"], n.inputs["Vector"])

    pine_mix = nodes.new("ShaderNodeMix")
    pine_mix.data_type = 'RGBA'
    pine_mix.inputs["A"].default_value = (0.018, 0.058, 0.032, 1.0)
    pine_mix.inputs["B"].default_value = (0.042, 0.095, 0.048, 1.0)
    links.new(obj_info.outputs["Random"], pine_mix.inputs["Factor"])

    add_n = nodes.new("ShaderNodeMath")
    add_n.operation = 'ADD'
    links.new(sep_n.outputs["Z"], add_n.inputs[0])

    n_off = nodes.new("ShaderNodeMapRange")
    n_off.inputs["To Min"].default_value = -0.22
    n_off.inputs["To Max"].default_value = 0.22
    links.new(n.outputs["Fac"], n_off.inputs["Value"])
    links.new(n_off.outputs["Result"], add_n.inputs[1])

    snow_m = nodes.new("ShaderNodeMapRange")
    snow_m.inputs["From Min"].default_value = 0.42
    snow_m.inputs["From Max"].default_value = 0.62
    links.new(add_n.outputs["Value"], snow_m.inputs["Value"])

    col = nodes.new("ShaderNodeMix")
    col.data_type = 'RGBA'
    col.inputs["B"].default_value = (0.91, 0.94, 0.98, 1.0)
    links.new(snow_m.outputs["Result"], col.inputs["Factor"])
    links.new(pine_mix.outputs["Result"], col.inputs["A"])
    links.new(col.outputs["Result"], bsdf.inputs["Base Color"])

    rm = nodes.new("ShaderNodeMix")
    rm.data_type = 'FLOAT'
    rm.inputs["A"].default_value = 0.58
    rm.inputs["B"].default_value = 0.38
    links.new(snow_m.outputs["Result"], rm.inputs["Factor"])
    links.new(rm.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Subsurface Weight"].default_value = 0.18
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.04
    links.new(n.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def create_morning_mist_mat():
    """Ultra-thin low-lying lake surface mist (strictly Z = 0..4.4m, zero peak hazing)."""
    mat, nt, nodes, links = _new_mat("Mat_LakeMorningMist")
    out = nodes.new("ShaderNodeOutputMaterial")
    vol = nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.96, 0.91, 0.88, 1.0)
    vol.inputs["Anisotropy"].default_value = 0.62

    tex = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tex.outputs["Generated"], sep.inputs["Vector"])

    z_fade = nodes.new("ShaderNodeMapRange")
    z_fade.inputs["From Min"].default_value = 0.12
    z_fade.inputs["From Max"].default_value = 0.95
    z_fade.inputs["To Min"].default_value = 0.0028
    z_fade.inputs["To Max"].default_value = 0.0
    links.new(sep.outputs["Z"], z_fade.inputs["Value"])

    n = nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 3.5
    n.inputs["Detail"].default_value = 4.0
    links.new(tex.outputs["Generated"], n.inputs["Vector"])

    wisp = nodes.new("ShaderNodeMapRange")
    wisp.inputs["From Min"].default_value = 0.36
    wisp.inputs["From Max"].default_value = 0.72
    wisp.inputs["To Min"].default_value = 0.08
    wisp.inputs["To Max"].default_value = 1.0
    links.new(n.outputs["Fac"], wisp.inputs["Value"])

    dens = nodes.new("ShaderNodeMath")
    dens.operation = 'MULTIPLY'
    links.new(z_fade.outputs["Result"], dens.inputs[0])
    links.new(wisp.outputs["Result"], dens.inputs[1])
    links.new(dens.outputs["Value"], vol.inputs["Density"])

    links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat

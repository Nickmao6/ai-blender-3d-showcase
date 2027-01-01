# -*- coding: utf-8 -*-
"""
Procedural PBR Materials for 01_江南烟雨古镇 (Blender 4.5 LTS Compliant)
All shaders are 100% node-based with rain-wetness coatings, moss gradients, and per-instance variation.
"""
import math
import bpy


def _new_mat(name):
    mat = bpy.data.materials.get(name)
    if mat:
        bpy.data.materials.remove(mat, do_unlink=True)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (900, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (560, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _mix_rgba(nt, fac, col_a, col_b, blend_type="MIX", clamp=True, loc=(0, 0)):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    n.blend_type = blend_type
    n.clamp_result = clamp
    n.location = loc
    if isinstance(fac, (int, float)):
        n.inputs["Factor"].default_value = float(fac)
    else:
        nt.links.new(fac, n.inputs["Factor"])
    if isinstance(col_a, tuple):
        n.inputs["A"].default_value = col_a
    else:
        nt.links.new(col_a, n.inputs["A"])
    if isinstance(col_b, tuple):
        n.inputs["B"].default_value = col_b
    else:
        nt.links.new(col_b, n.inputs["B"])
    return n.outputs["Result"]


def _mix_float(nt, fac, val_a, val_b, clamp=True, loc=(0, 0)):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "FLOAT"
    n.clamp_result = clamp
    n.location = loc
    if isinstance(fac, (int, float)):
        n.inputs["Factor"].default_value = float(fac)
    else:
        nt.links.new(fac, n.inputs["Factor"])
    if isinstance(val_a, (int, float)):
        n.inputs["A"].default_value = float(val_a)
    else:
        nt.links.new(val_a, n.inputs["A"])
    if isinstance(val_b, (int, float)):
        n.inputs["B"].default_value = float(val_b)
    else:
        nt.links.new(val_b, n.inputs["B"])
    return n.outputs["Result"]


def _world_pos_and_z(nt, loc=(-900, 0)):
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    geo.location = loc
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (loc[0] + 180, loc[1] - 120)
    nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])
    return geo.outputs["Position"], sep.outputs["X"], sep.outputs["Y"], sep.outputs["Z"], geo.outputs["Normal"]


def _map_range(nt, val, fmin, fmax, tmin, tmax, clamp=True, loc=(0, 0)):
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = clamp
    mr.location = loc
    nt.links.new(val, mr.inputs["Value"])
    mr.inputs["From Min"].default_value = fmin
    mr.inputs["From Max"].default_value = fmax
    mr.inputs["To Min"].default_value = tmin
    mr.inputs["To Max"].default_value = tmax
    return mr.outputs["Result"]


def build_all_materials():
    mats = {}

    # 1. White Lime Plaster Wall (白墙灰塑：斑驳石灰粉墙 + 雨水流痕 + 墙根青苔湿润渐变)
    mat, nt, bsdf, _ = _new_mat("Mat_WhiteWall")
    pos, wx, wy, wz, _ = _world_pos_and_z(nt, (-1100, 200))
    obj_info = nt.nodes.new("ShaderNodeObjectInfo")
    obj_info.location = (-1100, -150)

    # Large blotchy weathering noise
    n_mottle = nt.nodes.new("ShaderNodeTexNoise")
    n_mottle.noise_type = "FBM"
    n_mottle.inputs["Scale"].default_value = 1.15
    n_mottle.inputs["Detail"].default_value = 6.0
    n_mottle.inputs["Roughness"].default_value = 0.62
    n_mottle.location = (-820, 320)
    nt.links.new(pos, n_mottle.inputs["Vector"])

    # Vertical rainwater drip streaks (stretched in Z, compressed in X/Y)
    mp_drip = nt.nodes.new("ShaderNodeMapping")
    mp_drip.inputs["Scale"].default_value = (4.8, 4.8, 0.38)
    mp_drip.location = (-880, 80)
    nt.links.new(pos, mp_drip.inputs["Vector"])

    n_drip = nt.nodes.new("ShaderNodeTexNoise")
    n_drip.noise_type = "HYBRID_MULTIFRACTAL"
    n_drip.inputs["Scale"].default_value = 2.6
    n_drip.inputs["Detail"].default_value = 7.0
    n_drip.inputs["Roughness"].default_value = 0.55
    n_drip.location = (-680, 80)
    nt.links.new(mp_drip.outputs["Vector"], n_drip.inputs["Vector"])

    # Fine plaster grain for micro-bump
    n_grain = nt.nodes.new("ShaderNodeTexNoise")
    n_grain.noise_type = "FBM"
    n_grain.inputs["Scale"].default_value = 42.0
    n_grain.inputs["Detail"].default_value = 5.0
    n_grain.location = (-680, -180)
    nt.links.new(pos, n_grain.inputs["Vector"])

    # Base warm chalk-white mixed with aged grey-beige mottle
    col_clean = (0.76, 0.75, 0.71, 1.0)
    col_aged = (0.48, 0.47, 0.43, 1.0)
    col_streak = (0.28, 0.29, 0.26, 1.0)
    col_moss = (0.09, 0.14, 0.07, 1.0)

    mottle_fac = _map_range(nt, n_mottle.outputs["Fac"], 0.34, 0.74, 0.0, 0.78, loc=(-520, 300))
    base1 = _mix_rgba(nt, mottle_fac, col_clean, col_aged, loc=(-320, 280))

    drip_fac = _map_range(nt, n_drip.outputs["Fac"], 0.48, 0.88, 0.0, 0.58, loc=(-460, 80))
    base2 = _mix_rgba(nt, drip_fac, base1, col_streak, loc=(-140, 200))

    # Damp & mossy base near water/ground (Z < 1.55m perturbed by mottle noise)
    z_perturbed = _mix_float(nt, 0.35, wz, n_mottle.outputs["Fac"], clamp=False, loc=(-520, -60))
    moss_fac = _map_range(nt, z_perturbed, 1.35, 0.25, 0.0, 0.88, loc=(-320, -60))
    final_col = _mix_rgba(nt, moss_fac, base2, col_moss, loc=(120, 160))

    nt.links.new(final_col, bsdf.inputs["Base Color"])
    rough = _mix_float(nt, moss_fac, 0.82, 0.42, loc=(140, -20))
    nt.links.new(rough, bsdf.inputs["Roughness"])
    coat_w = _mix_float(nt, moss_fac, 0.12, 0.65, loc=(140, -140))
    nt.links.new(coat_w, bsdf.inputs["Coat Weight"])
    bsdf.inputs["Coat Roughness"].default_value = 0.06

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.20
    bump.inputs["Distance"].default_value = 0.008
    bump.location = (300, -240)
    bump_h = _mix_float(nt, 0.45, n_grain.outputs["Fac"], n_mottle.outputs["Fac"], loc=(80, -260))
    nt.links.new(bump_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["white_wall"] = mat

    # 2. Wet Jiangnan Bluestone (青石板/拱券石/驳岸石：岩石肌理 + 积水清漆层 + 水线青苔 + 实例随机色差)
    mat, nt, bsdf, _ = _new_mat("Mat_BluestoneWet")
    pos, wx, wy, wz, wnrm = _world_pos_and_z(nt, (-1150, 220))
    obj_info = nt.nodes.new("ShaderNodeObjectInfo")
    obj_info.location = (-1150, -140)
    sep_nrm = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_nrm.location = (-920, -280)
    nt.links.new(wnrm, sep_nrm.inputs["Vector"])

    n_rock = nt.nodes.new("ShaderNodeTexNoise")
    n_rock.noise_type = "HETERO_TERRAIN"
    n_rock.inputs["Scale"].default_value = 3.8
    n_rock.inputs["Detail"].default_value = 8.0
    n_rock.inputs["Roughness"].default_value = 0.58
    n_rock.location = (-820, 280)
    nt.links.new(pos, n_rock.inputs["Vector"])

    n_puddle = nt.nodes.new("ShaderNodeTexNoise")
    n_puddle.noise_type = "FBM"
    n_puddle.inputs["Scale"].default_value = 1.45
    n_puddle.inputs["Detail"].default_value = 4.0
    n_puddle.location = (-820, 40)
    nt.links.new(pos, n_puddle.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.noise_type = "FBM"
    n_fine.inputs["Scale"].default_value = 28.0
    n_fine.inputs["Detail"].default_value = 6.0
    n_fine.location = (-820, -160)
    nt.links.new(pos, n_fine.inputs["Vector"])

    # Combine rock tone + per-instance stone variation
    stone_light = (0.23, 0.26, 0.28, 1.0)
    stone_dark = (0.10, 0.12, 0.14, 1.0)
    stone_warm = (0.20, 0.19, 0.17, 1.0)
    moss_col = (0.06, 0.13, 0.05, 1.0)

    rock_fac = _map_range(nt, n_rock.outputs["Fac"], 0.15, 0.85, 0.0, 1.0, loc=(-560, 280))
    c_stone = _mix_rgba(nt, rock_fac, stone_dark, stone_light, loc=(-360, 280))
    rand_fac = _map_range(nt, obj_info.outputs["Random"], 0.0, 1.0, 0.0, 0.42, loc=(-560, 120))
    c_stone2 = _mix_rgba(nt, rand_fac, c_stone, stone_warm, loc=(-160, 240))

    # Wet darkening in puddles (strictly on upward-facing stone surfaces; vertical faces get soft damp sheen only)
    puddle_mask = _map_range(nt, n_puddle.outputs["Fac"], 0.40, 0.72, 0.15, 1.0, loc=(-560, -20))
    up_facing = _map_range(nt, sep_nrm.outputs["Z"], 0.48, 0.92, 0.10, 1.0, loc=(-560, -260))
    m_wet_mul = nt.nodes.new("ShaderNodeMath")
    m_wet_mul.operation = "MULTIPLY"
    m_wet_mul.location = (-320, -80)
    nt.links.new(up_facing, m_wet_mul.inputs[0])
    nt.links.new(puddle_mask, m_wet_mul.inputs[1])
    wet_mask = m_wet_mul.outputs["Value"]

    # Waterline moss for Z < 0.85m
    z_moss = _map_range(nt, wz, 0.95, 0.08, 0.0, 0.78, loc=(-560, -140))
    moss_patch = _mix_float(nt, rock_fac, z_moss, 0.0, loc=(-320, -180))

    c_wet_dark = _mix_rgba(nt, wet_mask, c_stone2, (0.062, 0.075, 0.086, 1.0), loc=(40, 220))
    c_final = _mix_rgba(nt, moss_patch, c_wet_dark, moss_col, loc=(240, 200))
    nt.links.new(c_final, bsdf.inputs["Base Color"])

    rough_out = _mix_float(nt, wet_mask, 0.54, 0.20, loc=(180, 20))
    nt.links.new(rough_out, bsdf.inputs["Roughness"])

    coat_out = _mix_float(nt, wet_mask, 0.14, 0.82, loc=(180, -80))
    nt.links.new(coat_out, bsdf.inputs["Coat Weight"])
    bsdf.inputs["Coat Roughness"].default_value = 0.14

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.30
    bump.inputs["Distance"].default_value = 0.012
    bump.location = (320, -220)
    h_mix = _mix_float(nt, 0.35, n_rock.outputs["Fac"], n_fine.outputs["Fac"], loc=(80, -220))
    nt.links.new(h_mix, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["bluestone_wet"] = mat

    # 3. Grey Brick & Horse-Head Wall Coping (青砖黛线)
    mat, nt, bsdf, _ = _new_mat("Mat_GreyBrick")
    pos, _, _, wz, _ = _world_pos_and_z(nt, (-950, 150))
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.inputs["Scale"].default_value = 6.5
    brick.inputs["Mortar Size"].default_value = 0.018
    brick.inputs["Mortar Smooth"].default_value = 0.25
    brick.inputs["Color1"].default_value = (0.14, 0.16, 0.18, 1.0)
    brick.inputs["Color2"].default_value = (0.09, 0.11, 0.13, 1.0)
    brick.inputs["Mortar"].default_value = (0.34, 0.34, 0.31, 1.0)
    brick.location = (-600, 200)
    mp_b = nt.nodes.new("ShaderNodeMapping")
    mp_b.inputs["Scale"].default_value = (1.0, 1.0, 2.2)
    mp_b.location = (-780, 200)
    nt.links.new(pos, mp_b.inputs["Vector"])
    nt.links.new(mp_b.outputs["Vector"], brick.inputs["Vector"])

    n_b = nt.nodes.new("ShaderNodeTexNoise")
    n_b.inputs["Scale"].default_value = 14.0
    n_b.inputs["Detail"].default_value = 5.0
    n_b.location = (-600, -60)
    nt.links.new(pos, n_b.inputs["Vector"])

    c_b = _mix_rgba(nt, 0.25, brick.outputs["Color"], (0.08, 0.10, 0.11, 1.0), loc=(-250, 180))
    nt.links.new(c_b, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Coat Weight"].default_value = 0.45
    bsdf.inputs["Coat Roughness"].default_value = 0.04
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.26
    bump.inputs["Distance"].default_value = 0.01
    bump.location = (260, -160)
    bh = _mix_float(nt, 0.35, brick.outputs["Fac"], n_b.outputs["Fac"], loc=(20, -160))
    nt.links.new(bh, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["grey_brick"] = mat

    # 4. Jiangnan Clay Roof Tile (黛瓦/小青瓦：逐片属性色差 + 雨后油亮水膜 + 微细陶土肌理)
    mat, nt, bsdf, _ = _new_mat("Mat_RoofTile")
    pos, _, _, _, _ = _world_pos_and_z(nt, (-1100, 180))
    obj_info = nt.nodes.new("ShaderNodeObjectInfo")
    obj_info.location = (-1100, -40)
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "tile_rand"
    attr.location = (-1100, -220)

    # Combine per-tile vertex color attribute + object random via pingpong
    m_add = nt.nodes.new("ShaderNodeMath")
    m_add.operation = "ADD"
    m_add.location = (-840, -120)
    nt.links.new(obj_info.outputs["Random"], m_add.inputs[0])
    nt.links.new(attr.outputs["Fac"], m_add.inputs[1])

    m_mod = nt.nodes.new("ShaderNodeMath")
    m_mod.operation = "PINGPONG"
    m_mod.inputs[1].default_value = 1.0
    m_mod.location = (-660, -120)
    nt.links.new(m_add.outputs["Value"], m_mod.inputs[0])

    n_clay = nt.nodes.new("ShaderNodeTexNoise")
    n_clay.noise_type = "FBM"
    n_clay.inputs["Scale"].default_value = 26.0
    n_clay.inputs["Detail"].default_value = 5.0
    n_clay.location = (-820, 180)
    nt.links.new(pos, n_clay.inputs["Vector"])

    n_lichen = nt.nodes.new("ShaderNodeTexNoise")
    n_lichen.noise_type = "FBM"
    n_lichen.inputs["Scale"].default_value = 2.4
    n_lichen.inputs["Detail"].default_value = 4.0
    n_lichen.location = (-820, 360)
    nt.links.new(pos, n_lichen.inputs["Vector"])

    tile_dark = (0.038, 0.048, 0.062, 1.0)
    tile_slate = (0.085, 0.102, 0.125, 1.0)
    tile_moss = (0.065, 0.095, 0.058, 1.0)

    c_t1 = _mix_rgba(nt, m_mod.outputs["Value"], tile_dark, tile_slate, loc=(-360, 80))
    lich_fac = _map_range(nt, n_lichen.outputs["Fac"], 0.62, 0.86, 0.0, 0.45, loc=(-420, 300))
    c_t2 = _mix_rgba(nt, lich_fac, c_t1, tile_moss, loc=(-120, 160))
    nt.links.new(c_t2, bsdf.inputs["Base Color"])

    t_rough = _mix_float(nt, m_mod.outputs["Value"], 0.24, 0.40, loc=(140, 20))
    nt.links.new(t_rough, bsdf.inputs["Roughness"])
    bsdf.inputs["Coat Weight"].default_value = 0.68
    bsdf.inputs["Coat Roughness"].default_value = 0.035

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.005
    bump.location = (280, -160)
    nt.links.new(n_clay.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["roof_tile"] = mat

    # 5. Aged Structural Timber (老榆木/楠木柱梁/美人靠)
    mat, nt, bsdf, _ = _new_mat("Mat_AgedWood")
    pos, _, _, wz, _ = _world_pos_and_z(nt, (-1050, 150))
    obj_info = nt.nodes.new("ShaderNodeObjectInfo")
    obj_info.location = (-1050, -120)

    mp_w = nt.nodes.new("ShaderNodeMapping")
    mp_w.inputs["Scale"].default_value = (9.0, 9.0, 1.35)
    mp_w.location = (-840, 150)
    nt.links.new(pos, mp_w.inputs["Vector"])

    n_wood = nt.nodes.new("ShaderNodeTexNoise")
    n_wood.noise_type = "RIDGED_MULTIFRACTAL"
    n_wood.inputs["Scale"].default_value = 3.2
    n_wood.inputs["Detail"].default_value = 6.0
    n_wood.location = (-640, 150)
    nt.links.new(mp_w.outputs["Vector"], n_wood.inputs["Vector"])

    w_dark = (0.045, 0.024, 0.014, 1.0)
    w_mid = (0.125, 0.068, 0.036, 1.0)
    grain_fac = _map_range(nt, n_wood.outputs["Fac"], 0.15, 0.85, 0.0, 1.0, loc=(-420, 150))
    cw = _mix_rgba(nt, grain_fac, w_dark, w_mid, loc=(-180, 150))
    cw2 = _mix_rgba(nt, _map_range(nt, obj_info.outputs["Random"], 0, 1, 0, 0.25, loc=(-420, -40)),
                    cw, (0.08, 0.045, 0.025, 1.0), loc=(60, 140))
    nt.links.new(cw2, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.44
    bsdf.inputs["Coat Weight"].default_value = 0.32
    bsdf.inputs["Coat Roughness"].default_value = 0.06

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.006
    bump.location = (280, -140)
    nt.links.new(n_wood.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["aged_wood"] = mat

    # 6. Carved Lattice Wood & Boat Hull Lacquered Wood (雕花格栅木/乌篷船漆木)
    mat, nt, bsdf, _ = _new_mat("Mat_CarvedWood")
    pos, _, _, _, _ = _world_pos_and_z(nt, (-950, 120))
    mp_cw = nt.nodes.new("ShaderNodeMapping")
    mp_cw.inputs["Scale"].default_value = (12.0, 2.5, 12.0)
    mp_cw.location = (-760, 120)
    nt.links.new(pos, mp_cw.inputs["Vector"])
    n_cw = nt.nodes.new("ShaderNodeTexNoise")
    n_cw.inputs["Scale"].default_value = 4.5
    n_cw.inputs["Detail"].default_value = 5.0
    n_cw.location = (-560, 120)
    nt.links.new(mp_cw.outputs["Vector"], n_cw.inputs["Vector"])

    c_cw = _mix_rgba(nt, n_cw.outputs["Fac"], (0.075, 0.036, 0.016, 1.0), (0.18, 0.092, 0.042, 1.0), loc=(-220, 120))
    nt.links.new(c_cw, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.34
    bsdf.inputs["Coat Weight"].default_value = 0.48
    bsdf.inputs["Coat Roughness"].default_value = 0.045
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.004
    bump.location = (260, -120)
    nt.links.new(n_cw.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["carved_wood"] = mat

    # 7. Warm Translucent Xuan-Paper Window Materials (室内暖光宣纸窗 4种冷暖亮度变化 + 1种微暗内室)
    window_specs = [
        ("Mat_WinWarm_A", (1.00, 0.50, 0.14, 1.0), 2.15),  # Rich 2500K amber
        ("Mat_WinWarm_B", (1.00, 0.60, 0.22, 1.0), 1.75),  # Soft 2750K warm gold
        ("Mat_WinWarm_C", (1.00, 0.42, 0.10, 1.0), 2.45),  # Deep 2350K oil-lamp orange
        ("Mat_WinWarm_D", (1.00, 0.68, 0.30, 1.0), 1.40),  # Gentle 2950K warm cream
        ("Mat_WinDim_E",  (0.55, 0.34, 0.15, 1.0), 0.35),  # Quiet dim upstairs room
    ]
    mats["windows"] = []
    for wname, ecol, estr in window_specs:
        mat, nt, bsdf, _ = _new_mat(wname)
        pos, _, _, _, _ = _world_pos_and_z(nt, (-900, 120))
        n_pap = nt.nodes.new("ShaderNodeTexNoise")
        n_pap.inputs["Scale"].default_value = 32.0
        n_pap.inputs["Detail"].default_value = 5.0
        n_pap.location = (-620, 160)
        nt.links.new(pos, n_pap.inputs["Vector"])

        # Subtle indoor silhouette modulation so each window has painterly depth
        n_room = nt.nodes.new("ShaderNodeTexNoise")
        n_room.inputs["Scale"].default_value = 1.85
        n_room.inputs["Detail"].default_value = 3.0
        n_room.location = (-620, -40)
        nt.links.new(pos, n_room.inputs["Vector"])

        pap_tint = _mix_rgba(nt, n_pap.outputs["Fac"], (0.82, 0.66, 0.45, 1.0), (0.94, 0.80, 0.60, 1.0), loc=(-320, 160))
        nt.links.new(pap_tint, bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.68
        bsdf.inputs["Subsurface Weight"].default_value = 0.45
        bsdf.inputs["Emission Color"].default_value = ecol
        mod_str = _map_range(nt, n_room.outputs["Fac"], 0.22, 0.80, estr * 0.42, estr * 1.12, loc=(-240, -40))
        nt.links.new(mod_str, bsdf.inputs["Emission Strength"])
        mats["windows"].append(mat)

    # 8. Red Silk Palace Lantern (红绸透光宫灯：浓郁中国红丝绸 + 12道瓜棱暗骨 + 2150K暖红内透核心，绝不泛白过曝)
    mat, nt, bsdf, _ = _new_mat("Mat_RedSilkLantern")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-980, 150)
    sep_gen = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_gen.location = (-760, 60)
    nt.links.new(tex_coord.outputs["Generated"], sep_gen.inputs["Vector"])
    sep_obj = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_obj.location = (-760, 260)
    nt.links.new(tex_coord.outputs["Object"], sep_obj.inputs["Vector"])

    # Radial angle around Z for crisp 12-rib melon frame shadows on every lantern
    m_atan = nt.nodes.new("ShaderNodeMath")
    m_atan.operation = "ARCTAN2"
    m_atan.location = (-560, 260)
    nt.links.new(sep_obj.outputs["Y"], m_atan.inputs[0])
    nt.links.new(sep_obj.outputs["X"], m_atan.inputs[1])

    m_rib_freq = nt.nodes.new("ShaderNodeMath")
    m_rib_freq.operation = "MULTIPLY"
    m_rib_freq.inputs[1].default_value = 12.0
    m_rib_freq.location = (-380, 260)
    nt.links.new(m_atan.outputs["Value"], m_rib_freq.inputs[0])

    m_rib_cos = nt.nodes.new("ShaderNodeMath")
    m_rib_cos.operation = "COSINE"
    m_rib_cos.location = (-210, 260)
    nt.links.new(m_rib_freq.outputs["Value"], m_rib_cos.inputs[0])

    rib_mod = _map_range(nt, m_rib_cos.outputs["Value"], -1.0, 1.0, 1.05, 0.42, loc=(-30, 260))

    # Brightest warm crimson-vermilion core near middle Z=0.5, deep ruby silk toward top/bottom collars
    m_dist = nt.nodes.new("ShaderNodeMath")
    m_dist.operation = "SUBTRACT"
    m_dist.inputs[1].default_value = 0.5
    m_dist.location = (-560, 40)
    nt.links.new(sep_gen.outputs["Z"], m_dist.inputs[0])

    m_abs = nt.nodes.new("ShaderNodeMath")
    m_abs.operation = "ABSOLUTE"
    m_abs.location = (-380, 40)
    nt.links.new(m_dist.outputs["Value"], m_abs.inputs[0])

    core_falloff = _map_range(nt, m_abs.outputs["Value"], 0.0, 0.46, 1.0, 0.18, loc=(-180, 40))

    m_mul = nt.nodes.new("ShaderNodeMath")
    m_mul.operation = "MULTIPLY"
    m_mul.location = (120, 120)
    nt.links.new(core_falloff, m_mul.inputs[0])
    nt.links.new(rib_mod, m_mul.inputs[1])

    bsdf.inputs["Base Color"].default_value = (0.46, 0.014, 0.010, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.45
    bsdf.inputs["Sheen Weight"].default_value = 0.85
    bsdf.inputs["Sheen Roughness"].default_value = 0.35
    bsdf.inputs["Subsurface Weight"].default_value = 0.45
    bsdf.inputs["Transmission Weight"].default_value = 0.12

    emit_col = _mix_rgba(nt, core_falloff, (0.78, 0.018, 0.006, 1.0), (1.0, 0.18, 0.022, 1.0), loc=(260, 260))
    nt.links.new(emit_col, bsdf.inputs["Emission Color"])
    emit_str = _map_range(nt, m_mul.outputs["Value"], 0.08, 1.05, 0.75, 2.75, loc=(300, 80))
    nt.links.new(emit_str, bsdf.inputs["Emission Strength"])
    mats["red_lantern"] = mat

    # 9. Boat Warm Wind-Lantern Core (船头暖黄风灯发光芯 2300K，暖金烛芯不死白)
    mat, nt, bsdf, _ = _new_mat("Mat_WindLanternGlow")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.68, 0.28, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.18
    bsdf.inputs["Transmission Weight"].default_value = 0.55
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.44, 0.09, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 4.2
    mats["wind_lantern_glow"] = mat

    # 10. Gold / Antique Brass & Dark Wrought Iron
    mat, nt, bsdf, _ = _new_mat("Mat_GoldBrass")
    bsdf.inputs["Base Color"].default_value = (0.76, 0.53, 0.18, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.92
    bsdf.inputs["Roughness"].default_value = 0.28
    mats["gold_brass"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_RedTassel")
    bsdf.inputs["Base Color"].default_value = (0.58, 0.035, 0.02, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.52
    bsdf.inputs["Sheen Weight"].default_value = 0.90
    bsdf.inputs["Emission Color"].default_value = (0.65, 0.06, 0.015, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.45
    mats["red_tassel"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_WroughtIron")
    bsdf.inputs["Base Color"].default_value = (0.06, 0.058, 0.055, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.85
    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Coat Weight"].default_value = 0.45
    bsdf.inputs["Coat Roughness"].default_value = 0.06
    mats["iron"] = mat

    # 11. Woven Split-Bamboo Canopy (竹编乌篷肌理：经纬交织篾席 + 烟熏桐油包浆 + 雨润光泽)
    mat, nt, bsdf, _ = _new_mat("Mat_BambooWeave")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1000, 150)

    w_u = nt.nodes.new("ShaderNodeTexWave")
    w_u.wave_type = "BANDS"
    w_u.bands_direction = "X"
    w_u.inputs["Scale"].default_value = 28.0
    w_u.inputs["Distortion"].default_value = 0.6
    w_u.location = (-740, 260)
    nt.links.new(tc.outputs["Object"], w_u.inputs["Vector"])

    w_v = nt.nodes.new("ShaderNodeTexWave")
    w_v.wave_type = "BANDS"
    w_v.bands_direction = "Y"
    w_v.inputs["Scale"].default_value = 34.0
    w_v.inputs["Distortion"].default_value = 0.6
    w_v.location = (-740, 20)
    nt.links.new(tc.outputs["Object"], w_v.inputs["Vector"])

    checker = nt.nodes.new("ShaderNodeTexChecker")
    checker.inputs["Scale"].default_value = 46.0
    checker.location = (-740, -180)
    nt.links.new(tc.outputs["Object"], checker.inputs["Vector"])

    weave_h = _mix_float(nt, checker.outputs["Fac"], w_u.outputs["Fac"], w_v.outputs["Fac"], loc=(-420, 120))
    c_bam = _mix_rgba(nt, weave_h, (0.085, 0.052, 0.024, 1.0), (0.24, 0.155, 0.072, 1.0), loc=(-160, 160))
    nt.links.new(c_bam, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.38
    bsdf.inputs["Coat Weight"].default_value = 0.52
    bsdf.inputs["Coat Roughness"].default_value = 0.05

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.008
    bump.location = (260, -120)
    nt.links.new(weave_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["bamboo_weave"] = mat

    # 12. Jiangnan Canal Water (深青碧茶色水面 + 高反射Fresnel + 微风细浪与雨滴同心涟漪)
    mat, nt, bsdf, _ = _new_mat("Mat_CanalWater")
    pos, _, _, _, _ = _world_pos_and_z(nt, (-1100, 120))

    # Gentle anisotropic breeze ripples stretched slightly across canal
    mp_w1 = nt.nodes.new("ShaderNodeMapping")
    mp_w1.inputs["Scale"].default_value = (1.6, 0.85, 1.0)
    mp_w1.location = (-880, 240)
    nt.links.new(pos, mp_w1.inputs["Vector"])

    n_wave1 = nt.nodes.new("ShaderNodeTexNoise")
    n_wave1.noise_type = "FBM"
    n_wave1.inputs["Scale"].default_value = 2.4
    n_wave1.inputs["Detail"].default_value = 4.5
    n_wave1.inputs["Roughness"].default_value = 0.45
    n_wave1.location = (-680, 240)
    nt.links.new(mp_w1.outputs["Vector"], n_wave1.inputs["Vector"])

    n_wave2 = nt.nodes.new("ShaderNodeTexNoise")
    n_wave2.noise_type = "FBM"
    n_wave2.inputs["Scale"].default_value = 9.5
    n_wave2.inputs["Detail"].default_value = 3.0
    n_wave2.location = (-680, 20)
    nt.links.new(mp_w1.outputs["Vector"], n_wave2.inputs["Vector"])

    # Subtle post-rain concentric ring ripples masked sparsely
    ring1 = nt.nodes.new("ShaderNodeTexWave")
    ring1.wave_type = "RINGS"
    ring1.rings_direction = "Z"
    ring1.inputs["Scale"].default_value = 6.5
    ring1.inputs["Distortion"].default_value = 1.2
    ring1.location = (-680, -200)
    nt.links.new(pos, ring1.inputs["Vector"])

    n_rmask = nt.nodes.new("ShaderNodeTexNoise")
    n_rmask.inputs["Scale"].default_value = 0.55
    n_rmask.location = (-680, -380)
    nt.links.new(pos, n_rmask.inputs["Vector"])
    rmask = _map_range(nt, n_rmask.outputs["Fac"], 0.58, 0.82, 0.0, 0.22, loc=(-440, -320))

    h_waves = _mix_float(nt, 0.28, n_wave1.outputs["Fac"], n_wave2.outputs["Fac"], loc=(-380, 120))
    h_total = _mix_float(nt, rmask, h_waves, ring1.outputs["Fac"], loc=(-140, 40))

    # Deep dark jade-tea canal color so surface reflection dominates cleanly via Fresnel
    bsdf.inputs["Base Color"].default_value = (0.008, 0.024, 0.023, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.020
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Specular IOR Level"].default_value = 0.58
    bsdf.inputs["Transmission Weight"].default_value = 0.10
    bsdf.inputs["Coat Weight"].default_value = 0.50
    bsdf.inputs["Coat Roughness"].default_value = 0.010

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.072
    bump.inputs["Distance"].default_value = 0.016
    bump.location = (260, -100)
    nt.links.new(h_total, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["water"] = mat

    # 13. Riverbed Silt
    mat, nt, bsdf, _ = _new_mat("Mat_Riverbed")
    bsdf.inputs["Base Color"].default_value = (0.018, 0.025, 0.020, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    mats["riverbed"] = mat

    # 14. Willow Bark & Tender Rain-Washed Willow Leaves (苍老深褐纵裂垂柳树皮与细长柳叶)
    mat, nt, bsdf, _ = _new_mat("Mat_WillowBark")
    pos, _, _, wz, _ = _world_pos_and_z(nt, (-960, 120))
    mp_bk = nt.nodes.new("ShaderNodeMapping")
    mp_bk.inputs["Scale"].default_value = (11.0, 11.0, 1.65)
    mp_bk.location = (-740, 160)
    nt.links.new(pos, mp_bk.inputs["Vector"])
    n_bk = nt.nodes.new("ShaderNodeTexNoise")
    n_bk.noise_type = "RIDGED_MULTIFRACTAL"
    n_bk.inputs["Scale"].default_value = 6.2
    n_bk.inputs["Detail"].default_value = 8.0
    n_bk.inputs["Roughness"].default_value = 0.62
    n_bk.location = (-540, 160)
    nt.links.new(mp_bk.outputs["Vector"], n_bk.inputs["Vector"])

    n_bk_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_bk_fine.noise_type = "FBM"
    n_bk_fine.inputs["Scale"].default_value = 28.0
    n_bk_fine.inputs["Detail"].default_value = 5.0
    n_bk_fine.location = (-540, -60)
    nt.links.new(pos, n_bk_fine.inputs["Vector"])

    bark_fac = _map_range(nt, n_bk.outputs["Fac"], 0.18, 0.82, 0.0, 1.0, loc=(-320, 160))
    cbk_base = _mix_rgba(nt, bark_fac, (0.048, 0.028, 0.016, 1.0), (0.155, 0.102, 0.058, 1.0), loc=(-120, 160))
    # Subtle damp green moss near root flare (Z < 1.35m)
    root_moss = _map_range(nt, wz, 1.42, 0.95, 0.0, 0.48, loc=(-320, -60))
    cbk = _mix_rgba(nt, root_moss, cbk_base, (0.055, 0.095, 0.038, 1.0), loc=(80, 140))
    nt.links.new(cbk, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.78
    bsdf.inputs["Coat Weight"].default_value = 0.12
    bsdf.inputs["Coat Roughness"].default_value = 0.18
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.48
    bump.inputs["Distance"].default_value = 0.018
    bump.location = (280, -120)
    bk_h = _mix_float(nt, 0.30, n_bk.outputs["Fac"], n_bk_fine.outputs["Fac"], loc=(60, -120))
    nt.links.new(bk_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["willow_bark"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_WillowLeaf")
    obj_info = nt.nodes.new("ShaderNodeObjectInfo")
    obj_info.location = (-700, 120)
    c_lf = _mix_rgba(
        nt,
        obj_info.outputs["Random"],
        (0.055, 0.135, 0.042, 1.0),
        (0.115, 0.215, 0.068, 1.0),
        loc=(-260, 120),
    )
    nt.links.new(c_lf, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Subsurface Weight"].default_value = 0.42
    bsdf.inputs["Coat Weight"].default_value = 0.48
    bsdf.inputs["Coat Roughness"].default_value = 0.05
    mats["willow_leaf"] = mat

    # 15. Ceramic Wine Jar, Indigo Cloth Tavern Banner, Plaque Gold, Distant Mountain & Fog
    mat, nt, bsdf, _ = _new_mat("Mat_CeramicJar")
    bsdf.inputs["Base Color"].default_value = (0.11, 0.055, 0.028, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.20
    bsdf.inputs["Coat Weight"].default_value = 0.75
    bsdf.inputs["Coat Roughness"].default_value = 0.03
    mats["ceramic_jar"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_IndigoBanner")
    tc_b = nt.nodes.new("ShaderNodeTexCoord")
    tc_b.location = (-860, 120)
    n_cloth = nt.nodes.new("ShaderNodeTexNoise")
    n_cloth.inputs["Scale"].default_value = 65.0
    n_cloth.inputs["Detail"].default_value = 4.0
    n_cloth.location = (-600, 120)
    nt.links.new(tc_b.outputs["Object"], n_cloth.inputs["Vector"])
    sep_bn = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_bn.location = (-600, -80)
    nt.links.new(tc_b.outputs["Generated"], sep_bn.inputs["Vector"])
    # Subtle cream-indigo border stripe near edges of the tavern banner
    edge_x = _map_range(nt, sep_bn.outputs["X"], 0.12, 0.16, 1.0, 0.0, loc=(-360, -80))
    c_ind = _mix_rgba(nt, edge_x, (0.032, 0.072, 0.175, 1.0), (0.62, 0.58, 0.46, 1.0), loc=(-120, 40))
    nt.links.new(c_ind, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.82
    bsdf.inputs["Sheen Weight"].default_value = 0.75
    bump_b = nt.nodes.new("ShaderNodeBump")
    bump_b.inputs["Strength"].default_value = 0.16
    bump_b.inputs["Distance"].default_value = 0.004
    bump_b.location = (240, -120)
    nt.links.new(n_cloth.outputs["Fac"], bump_b.inputs["Height"])
    nt.links.new(bump_b.outputs["Normal"], bsdf.inputs["Normal"])
    mats["indigo_banner"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_PlaqueBlack")
    bsdf.inputs["Base Color"].default_value = (0.025, 0.022, 0.020, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.24
    bsdf.inputs["Coat Weight"].default_value = 0.60
    mats["plaque_black"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_DistantMountain")
    pos, _, _, wz, _ = _world_pos_and_z(nt, (-800, 120))
    n_mt = nt.nodes.new("ShaderNodeTexNoise")
    n_mt.noise_type = "HETERO_TERRAIN"
    n_mt.inputs["Scale"].default_value = 0.08
    n_mt.inputs["Detail"].default_value = 6.0
    n_mt.location = (-520, 120)
    nt.links.new(pos, n_mt.inputs["Vector"])
    mt_fac = _map_range(nt, wz, 2.0, 42.0, 0.0, 1.0, loc=(-280, -40))
    c_mt = _mix_rgba(nt, mt_fac, (0.035, 0.055, 0.072, 1.0), (0.068, 0.095, 0.125, 1.0), loc=(-40, 80))
    nt.links.new(c_mt, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.88
    mats["mountain"] = mat

    # Distant Volumetric Mist (Strictly >= 34m away from main camera: soft twilight rain-mist separation)
    fog_mat = bpy.data.materials.new("Mat_DistantMistVolume")
    fog_mat.use_nodes = True
    fnt = fog_mat.node_tree
    fnt.nodes.clear()
    fout = fnt.nodes.new("ShaderNodeOutputMaterial")
    fout.location = (400, 0)
    fvol = fnt.nodes.new("ShaderNodeVolumePrincipled")
    fvol.location = (100, 0)
    fvol.inputs["Color"].default_value = (0.58, 0.70, 0.86, 1.0)
    fvol.inputs["Density"].default_value = 0.0038
    fvol.inputs["Anisotropy"].default_value = 0.62
    fvol.inputs["Emission Color"].default_value = (0.16, 0.24, 0.36, 1.0)
    fvol.inputs["Emission Strength"].default_value = 0.018
    fnt.links.new(fvol.outputs["Volume"], fout.inputs["Volume"])
    mats["distant_fog"] = fog_mat

    return mats

# -*- coding: utf-8 -*-
"""
Procedural Space PBR Materials & Crisp Starfield World for Blender 4.5 LTS.
Zero global volume fog — pure vacuum optical clarity, 3D tri-planar spacecraft hull plating,
and physically consistent LEO Earth terminator + Rayleigh limb.
"""
import bpy
import math
from mathutils import Vector

# Shared low-elevation orbital sunrise vector (points FROM scene TOWARD the sun).
# Rakes across Kunlun's faceted wedge bow & starboard camera-facing flank while placing
# a sweeping diagonal day/night terminator right across the curved Earth horizon below!
SUN_VEC = Vector((0.865, -0.455, 0.210)).normalized()


def _new_mat(name):
    mat = bpy.data.materials.get(name)
    if mat:
        bpy.data.materials.remove(mat, do_unlink=True)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1100, 0)
    return mat, nt, out


def _add_ramp(nt, stops, loc=(0, 0)):
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.location = loc
    elems = cr.color_ramp.elements
    while len(elems) > len(stops):
        elems.remove(elems[-1])
    while len(elems) < len(stops):
        elems.new(0.5)
    for idx, (pos, col) in enumerate(stops):
        elems[idx].position = pos
        elems[idx].color = col
    return cr


def _make_triplanar_brick(nt, tc_obj, geom_node, scale, col1, col2, mortar_col, mortar_size=0.012, bw=0.68, rh=0.30, bias=0.12):
    """True 3D Object-space tri-planar Brick projection (XY, XZ, YZ) — zero vertical barcode stretching!"""
    links = nt.links
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc_obj, sep_p.inputs["Vector"])

    # Transform World normal into Object space so rotated instances keep locked hull panel axes
    vtrans = nt.nodes.new("ShaderNodeVectorTransform")
    vtrans.vector_type = 'NORMAL'
    vtrans.convert_from = 'WORLD'
    vtrans.convert_to = 'OBJECT'
    links.new(geom_node.outputs["Normal"], vtrans.inputs["Vector"])

    abs_n = nt.nodes.new("ShaderNodeVectorMath")
    abs_n.operation = 'ABSOLUTE'
    links.new(vtrans.outputs["Vector"], abs_n.inputs[0])

    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    links.new(abs_n.outputs["Vector"], sep_n.inputs["Vector"])

    def _plane_brick(a_out, b_out, offset_val):
        cmb = nt.nodes.new("ShaderNodeCombineXYZ")
        links.new(a_out, cmb.inputs["X"])
        links.new(b_out, cmb.inputs["Y"])
        cmb.inputs["Z"].default_value = offset_val
        brk = nt.nodes.new("ShaderNodeTexBrick")
        brk.offset = 0.5
        brk.inputs["Scale"].default_value = scale
        brk.inputs["Mortar Size"].default_value = mortar_size
        brk.inputs["Mortar Smooth"].default_value = 0.10
        brk.inputs["Bias"].default_value = bias
        brk.inputs["Brick Width"].default_value = bw
        brk.inputs["Row Height"].default_value = rh
        brk.inputs["Color1"].default_value = col1
        brk.inputs["Color2"].default_value = col2
        brk.inputs["Mortar"].default_value = mortar_col
        links.new(cmb.outputs["Vector"], brk.inputs["Vector"])
        return brk

    brk_xy = _plane_brick(sep_p.outputs["X"], sep_p.outputs["Y"], 0.0)   # Z-facing (decks)
    brk_xz = _plane_brick(sep_p.outputs["X"], sep_p.outputs["Z"], 3.7)   # Y-facing (port/starboard flanks)
    brk_yz = _plane_brick(sep_p.outputs["Y"], sep_p.outputs["Z"], 7.3)   # X-facing (fore/aft bulkheads)

    # Sharp tri-planar weights: compare |Ny| vs |Nx| first, then blend with |Nz|
    gt_yx = nt.nodes.new("ShaderNodeMath")
    gt_yx.operation = 'GREATER_THAN'
    links.new(sep_n.outputs["Y"], gt_yx.inputs[0])
    links.new(sep_n.outputs["X"], gt_yx.inputs[1])

    max_xy = nt.nodes.new("ShaderNodeMath")
    max_xy.operation = 'MAXIMUM'
    links.new(sep_n.outputs["X"], max_xy.inputs[0])
    links.new(sep_n.outputs["Y"], max_xy.inputs[1])

    gt_z = nt.nodes.new("ShaderNodeMath")
    gt_z.operation = 'GREATER_THAN'
    links.new(sep_n.outputs["Z"], gt_z.inputs[0])
    links.new(max_xy.outputs["Value"], gt_z.inputs[1])

    mix_col_xy = nt.nodes.new("ShaderNodeMixRGB")
    links.new(gt_yx.outputs["Value"], mix_col_xy.inputs["Fac"])
    links.new(brk_yz.outputs["Color"], mix_col_xy.inputs[1])
    links.new(brk_xz.outputs["Color"], mix_col_xy.inputs[2])

    mix_col_all = nt.nodes.new("ShaderNodeMixRGB")
    links.new(gt_z.outputs["Value"], mix_col_all.inputs["Fac"])
    links.new(mix_col_xy.outputs["Color"], mix_col_all.inputs[1])
    links.new(brk_xy.outputs["Color"], mix_col_all.inputs[2])

    mix_fac_xy = nt.nodes.new("ShaderNodeMixRGB")
    links.new(gt_yx.outputs["Value"], mix_fac_xy.inputs["Fac"])
    links.new(brk_yz.outputs["Fac"], mix_fac_xy.inputs[1])
    links.new(brk_xz.outputs["Fac"], mix_fac_xy.inputs[2])

    mix_fac_all = nt.nodes.new("ShaderNodeMixRGB")
    links.new(gt_z.outputs["Value"], mix_fac_all.inputs["Fac"])
    links.new(mix_fac_xy.outputs["Color"], mix_fac_all.inputs[1])
    links.new(brk_xy.outputs["Fac"], mix_fac_all.inputs[2])

    return mix_col_all.outputs["Color"], mix_fac_all.outputs["Color"]


def build_starfield_world():
    """Pinpoint multi-temperature stars + ultra-dark vacuum space (never gray!)."""
    world = bpy.data.worlds.get("DeepSpaceWorld") or bpy.data.worlds.new("DeepSpaceWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    links = nt.links

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0
    links.new(bg.outputs["Background"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Ultra-dark deep-space dust (strictly pitch-black vacuum base < 0.002 linear)
    neb_n1 = nt.nodes.new("ShaderNodeTexNoise")
    neb_n1.inputs["Scale"].default_value = 2.4
    neb_n1.inputs["Detail"].default_value = 7.0
    neb_n1.inputs["Roughness"].default_value = 0.62
    neb_n1.inputs["Distortion"].default_value = 0.45
    links.new(tc.outputs["Generated"], neb_n1.inputs["Vector"])

    neb_ramp = _add_ramp(nt, [
        (0.00, (0.00005, 0.00008, 0.00018, 1.0)),
        (0.64, (0.00010, 0.00018, 0.00045, 1.0)),
        (0.88, (0.00080, 0.00150, 0.00380, 1.0)),
        (1.00, (0.00220, 0.00350, 0.00800, 1.0)),
    ])
    links.new(neb_n1.outputs["Fac"], neb_ramp.inputs["Fac"])

    # Layer 1: Crisp dense pinpoint background starfield
    vor1 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor1.inputs["Scale"].default_value = 480.0
    vor1.inputs["Randomness"].default_value = 1.0
    links.new(tc.outputs["Generated"], vor1.inputs["Vector"])

    st1_ramp = _add_ramp(nt, [
        (0.000, (0.95, 0.97, 1.0, 1.0)),
        (0.032, (0.20, 0.24, 0.32, 1.0)),
        (0.055, (0.0, 0.0, 0.0, 1.0)),
    ])
    links.new(vor1.outputs["Distance"], st1_ramp.inputs["Fac"])

    # Layer 2: Multi-temperature hero stars (O/B blue-white to K/M warm gold)
    vor2 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor2.inputs["Scale"].default_value = 165.0
    links.new(tc.outputs["Generated"], vor2.inputs["Vector"])

    st2_ramp = _add_ramp(nt, [
        (0.000, (1.0, 1.0, 1.0, 1.0)),
        (0.019, (0.28, 0.28, 0.28, 1.0)),
        (0.038, (0.0, 0.0, 0.0, 1.0)),
    ])
    links.new(vor2.outputs["Distance"], st2_ramp.inputs["Fac"])

    temp_ramp = _add_ramp(nt, [
        (0.0, (0.58, 0.76, 1.00, 1.0)),
        (0.5, (0.98, 0.98, 1.00, 1.0)),
        (0.8, (1.00, 0.85, 0.62, 1.0)),
        (1.0, (1.00, 0.66, 0.42, 1.0)),
    ])
    links.new(vor2.outputs["Color"], temp_ramp.inputs["Fac"])

    mul_col = nt.nodes.new("ShaderNodeMixRGB")
    mul_col.blend_type = "MULTIPLY"
    mul_col.inputs["Fac"].default_value = 1.0
    links.new(st2_ramp.outputs["Color"], mul_col.inputs[1])
    links.new(temp_ramp.outputs["Color"], mul_col.inputs[2])

    bright_mul = nt.nodes.new("ShaderNodeVectorMath")
    bright_mul.operation = "SCALE"
    bright_mul.inputs["Scale"].default_value = 3.4
    links.new(mul_col.outputs["Color"], bright_mul.inputs[0])

    add1 = nt.nodes.new("ShaderNodeMixRGB")
    add1.blend_type = "ADD"
    add1.inputs["Fac"].default_value = 0.90
    links.new(neb_ramp.outputs["Color"], add1.inputs[1])
    links.new(st1_ramp.outputs["Color"], add1.inputs[2])

    add2 = nt.nodes.new("ShaderNodeMixRGB")
    add2.blend_type = "ADD"
    add2.inputs["Fac"].default_value = 1.0
    links.new(add1.outputs["Color"], add2.inputs[1])
    links.new(bright_mul.outputs["Vector"], add2.inputs[2])

    links.new(add2.outputs["Color"], bg.inputs["Color"])
    return world


def make_armor_mat(name, base_a, base_b, metallic=0.48, rough_base=0.32, grid_scale=0.38):
    """Aerospace 3D tri-planar hull armor: crisp panel seams on all X/Y/Z orientations, subtle tonal plates & bevel."""
    mat, nt, out = _new_mat(name)
    links = nt.links
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Specular IOR Level"].default_value = 0.56
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    mortar_c = (
        max(0.015, base_b[0] * 0.32),
        max(0.018, base_b[1] * 0.32),
        max(0.022, base_b[2] * 0.34),
        1.0,
    )
    tri_col, tri_fac = _make_triplanar_brick(
        nt,
        tc.outputs["Object"],
        geom,
        scale=grid_scale * 2.2,
        col1=(*base_a, 1.0),
        col2=(*base_b, 1.0),
        mortar_col=mortar_c,
        mortar_size=0.010,
        bw=0.78,
        rh=0.36,
        bias=0.10,
    )

    # Fine 3D aerospace micro-weathering & anodized variation
    scratch = nt.nodes.new("ShaderNodeTexNoise")
    scratch.inputs["Scale"].default_value = 14.0
    scratch.inputs["Detail"].default_value = 9.0
    scratch.inputs["Roughness"].default_value = 0.65
    links.new(tc.outputs["Object"], scratch.inputs["Vector"])

    mix_col = nt.nodes.new("ShaderNodeMixRGB")
    mix_col.blend_type = "MULTIPLY"
    mix_col.inputs["Fac"].default_value = 0.14
    links.new(tri_col, mix_col.inputs[1])
    grime_ramp = _add_ramp(nt, [(0.22, (0.80, 0.82, 0.85, 1.0)), (0.78, (1.0, 1.0, 1.0, 1.0))])
    links.new(scratch.outputs["Fac"], grime_ramp.inputs["Fac"])
    links.new(grime_ramp.outputs["Color"], mix_col.inputs[2])
    links.new(mix_col.outputs["Color"], bsdf.inputs["Base Color"])

    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.inputs["To Min"].default_value = max(0.14, rough_base - 0.09)
    rough_map.inputs["To Max"].default_value = min(0.72, rough_base + 0.12)
    links.new(scratch.outputs["Fac"], rough_map.inputs["Value"])
    links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

    bevel = nt.nodes.new("ShaderNodeBevel")
    bevel.samples = 4
    bevel.inputs["Radius"].default_value = 0.022

    bump1 = nt.nodes.new("ShaderNodeBump")
    bump1.inputs["Strength"].default_value = 0.22
    bump1.inputs["Distance"].default_value = 0.020
    links.new(tri_fac, bump1.inputs["Height"])
    links.new(bevel.outputs["Normal"], bump1.inputs["Normal"])

    bump2 = nt.nodes.new("ShaderNodeBump")
    bump2.inputs["Strength"].default_value = 0.06
    bump2.inputs["Distance"].default_value = 0.006
    links.new(scratch.outputs["Fac"], bump2.inputs["Height"])
    links.new(bump1.outputs["Normal"], bump2.inputs["Normal"])
    links.new(bump2.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_mli_gold_mat():
    """24K Gold / Amber Kapton Multi-Layer Insulation (MLI) crinkled aerospace foil."""
    mat, nt, out = _new_mat("MLI_Gold_Foil")
    links = nt.links
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.99
    bsdf.inputs["Roughness"].default_value = 0.18
    bsdf.inputs["Anisotropic"].default_value = 0.42
    bsdf.inputs["Coat Weight"].default_value = 0.40
    bsdf.inputs["Coat Roughness"].default_value = 0.10
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")

    vor_a = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_a.feature = "DISTANCE_TO_EDGE"
    vor_a.inputs["Scale"].default_value = 9.5
    vor_a.inputs["Randomness"].default_value = 0.95
    links.new(tc.outputs["Object"], vor_a.inputs["Vector"])

    vor_b = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_b.feature = "DISTANCE_TO_EDGE"
    vor_b.inputs["Scale"].default_value = 28.0
    vor_b.inputs["Randomness"].default_value = 0.88
    links.new(tc.outputs["Object"], vor_b.inputs["Vector"])

    crinkle_mix = nt.nodes.new("ShaderNodeMath")
    crinkle_mix.operation = "MULTIPLY_ADD"
    crinkle_mix.inputs[1].default_value = 0.68
    links.new(vor_a.outputs["Distance"], crinkle_mix.inputs[0])
    links.new(vor_b.outputs["Distance"], crinkle_mix.inputs[2])

    col_ramp = _add_ramp(nt, [
        (0.0, (0.74, 0.35, 0.03, 1.0)),
        (0.42, (0.99, 0.68, 0.10, 1.0)),
        (1.0, (1.00, 0.86, 0.30, 1.0)),
    ])
    links.new(crinkle_mix.outputs["Value"], col_ramp.inputs["Fac"])
    links.new(col_ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.72
    bump.inputs["Distance"].default_value = 0.055
    links.new(crinkle_mix.outputs["Value"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_solar_thinfilm_mat():
    """Iridescent blue-violet photovoltaic cells with silver busbars & Thin Film Interference."""
    mat, nt, out = _new_mat("Solar_ThinFilm_Array")
    links = nt.links
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.78
    bsdf.inputs["Roughness"].default_value = 0.19
    bsdf.inputs["Anisotropic"].default_value = 0.45
    bsdf.inputs["Specular IOR Level"].default_value = 0.92
    bsdf.inputs["Coat Weight"].default_value = 0.92
    bsdf.inputs["Coat Roughness"].default_value = 0.08
    bsdf.inputs["Thin Film Thickness"].default_value = 485.0
    bsdf.inputs["Thin Film IOR"].default_value = 1.50
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 4.2
    brick.inputs["Mortar Size"].default_value = 0.020
    brick.inputs["Brick Width"].default_value = 0.48
    brick.inputs["Row Height"].default_value = 0.24
    brick.inputs["Color1"].default_value = (0.045, 0.095, 0.380, 1.0)
    brick.inputs["Color2"].default_value = (0.095, 0.062, 0.410, 1.0)
    brick.inputs["Mortar"].default_value = (0.78, 0.84, 0.95, 1.0)
    links.new(tc.outputs["Object"], brick.inputs["Vector"])

    # Subtle iridescent blue-violet grazing sheen so deep-space panels read vividly against black vacuum
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.38
    irid_ramp = _add_ramp(nt, [
        (0.0, (0.04, 0.11, 0.42, 1.0)),
        (0.55, (0.14, 0.10, 0.56, 1.0)),
        (1.0, (0.26, 0.16, 0.68, 1.0)),
    ])
    links.new(lw.outputs["Facing"], irid_ramp.inputs["Fac"])

    mix_base = nt.nodes.new("ShaderNodeMixRGB")
    mix_base.blend_type = "MIX"
    mix_base.inputs["Fac"].default_value = 0.36
    links.new(brick.outputs["Color"], mix_base.inputs[1])
    links.new(irid_ramp.outputs["Color"], mix_base.inputs[2])
    links.new(mix_base.outputs["Color"], bsdf.inputs["Base Color"])

    # Very faint photovoltaic sky-reflection / exciton sheen so panels never vanish to pitch black
    links.new(irid_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.22

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.01
    links.new(brick.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_nozzle_inner_mat():
    """Dark refractory hafnium-carbide / oxidized niobium inner nozzle liner & magnetic aerospike cone."""
    mat, nt, out = _new_mat("Nozzle_Inner_Refractory")
    links = nt.links
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.76
    bsdf.inputs["Roughness"].default_value = 0.36
    bsdf.inputs["Anisotropic"].default_value = 0.48
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Subtle thermal bluing along nozzle depth X (0 at throat -> -12.8 at exit lip)
    depth_map = nt.nodes.new("ShaderNodeMapRange")
    depth_map.inputs["From Min"].default_value = 0.0
    depth_map.inputs["From Max"].default_value = -12.8
    depth_map.inputs["To Min"].default_value = 0.0
    depth_map.inputs["To Max"].default_value = 1.0
    links.new(sep.outputs["X"], depth_map.inputs["Value"])

    ramp = _add_ramp(nt, [
        (0.00, (0.075, 0.095, 0.135, 1.0)),
        (0.45, (0.052, 0.062, 0.090, 1.0)),
        (1.00, (0.090, 0.095, 0.112, 1.0)),
    ])
    links.new(depth_map.outputs["Result"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def make_plasma_plume_mat():
    """Translucent deep-blue / cyan-white magnetically confined annular plasma plume.
    Reveals internal nozzle guiding channels & central magnetic aerospike cone without white blowout!
    """
    mat, nt, out = _new_mat("Fusion_Plasma_Plume")
    links = nt.links

    tc = nt.nodes.new("ShaderNodeTexCoord")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Axial coordinate t: 0 at throat (X = -0.3) -> 1 at nozzle exit (X = -11.6)
    t_map = nt.nodes.new("ShaderNodeMapRange")
    t_map.inputs["From Min"].default_value = -0.3
    t_map.inputs["From Max"].default_value = -11.6
    t_map.inputs["To Min"].default_value = 0.0
    t_map.inputs["To Max"].default_value = 1.0
    links.new(sep.outputs["X"], t_map.inputs["Value"])

    # Axial falloff envelope: bright in upper/mid chamber, smoothly fading to 0 before nozzle rim
    ax_ramp = _add_ramp(nt, [
        (0.00, (0.15, 0.15, 0.15, 1.0)),
        (0.08, (1.00, 1.00, 1.00, 1.0)),
        (0.52, (0.72, 0.72, 0.72, 1.0)),
        (0.86, (0.24, 0.24, 0.24, 1.0)),
        (1.00, (0.00, 0.00, 0.00, 1.0)),
    ])
    links.new(t_map.outputs["Result"], ax_ramp.inputs["Fac"])

    # 7 Annular magnetic-confinement pinch shock rings along X
    wave_rings = nt.nodes.new("ShaderNodeTexWave")
    wave_rings.wave_type = "BANDS"
    wave_rings.bands_direction = "X"
    wave_rings.wave_profile = "SIN"
    wave_rings.inputs["Scale"].default_value = 1.15
    wave_rings.inputs["Distortion"].default_value = 0.35
    links.new(tc.outputs["Object"], wave_rings.inputs["Vector"])

    ring_ramp = _add_ramp(nt, [
        (0.18, (0.22, 0.22, 0.22, 1.0)),
        (0.72, (0.68, 0.68, 0.68, 1.0)),
        (1.00, (1.00, 1.00, 1.00, 1.0)),
    ])
    links.new(wave_rings.outputs["Fac"], ring_ramp.inputs["Fac"])

    # Longitudinal plasma stream filaments stretched along X
    str_scale = nt.nodes.new("ShaderNodeVectorMath")
    str_scale.operation = "MULTIPLY"
    str_scale.inputs[1].default_value = (0.35, 3.2, 3.2)
    links.new(tc.outputs["Object"], str_scale.inputs[0])

    fil_noise = nt.nodes.new("ShaderNodeTexNoise")
    fil_noise.inputs["Scale"].default_value = 2.8
    fil_noise.inputs["Detail"].default_value = 6.0
    fil_noise.inputs["Roughness"].default_value = 0.55
    links.new(str_scale.outputs["Vector"], fil_noise.inputs["Vector"])

    fil_ramp = _add_ramp(nt, [
        (0.30, (0.28, 0.28, 0.28, 1.0)),
        (0.74, (1.00, 1.00, 1.00, 1.0)),
    ])
    links.new(fil_noise.outputs["Fac"], fil_ramp.inputs["Fac"])

    # Fresnel limb boost: transparent through center axis (exposing central magnetic cone!), luminous annular walls
    fres_ramp = _add_ramp(nt, [
        (0.00, (0.18, 0.18, 0.18, 1.0)),
        (0.62, (0.65, 0.65, 0.65, 1.0)),
        (1.00, (1.00, 1.00, 1.00, 1.0)),
    ])
    links.new(lw.outputs["Facing"], fres_ramp.inputs["Fac"])

    m_ar = nt.nodes.new("ShaderNodeMath")
    m_ar.operation = "MULTIPLY"
    links.new(ax_ramp.outputs["Color"], m_ar.inputs[0])
    links.new(ring_ramp.outputs["Color"], m_ar.inputs[1])

    m_fil = nt.nodes.new("ShaderNodeMath")
    m_fil.operation = "MULTIPLY"
    links.new(m_ar.outputs["Value"], m_fil.inputs[0])
    links.new(fil_ramp.outputs["Color"], m_fil.inputs[1])

    m_op = nt.nodes.new("ShaderNodeMath")
    m_op.operation = "MULTIPLY"
    links.new(m_fil.outputs["Value"], m_op.inputs[0])
    links.new(fres_ramp.outputs["Color"], m_op.inputs[1])

    op_scale = nt.nodes.new("ShaderNodeMath")
    op_scale.operation = "MULTIPLY"
    op_scale.use_clamp = True
    op_scale.inputs[1].default_value = 0.78
    links.new(m_op.outputs["Value"], op_scale.inputs[0])

    # Deep cobalt-blue -> electric cyan-blue -> crisp cyan-white plasma core color gradient
    col_ramp = _add_ramp(nt, [
        (0.00, (0.012, 0.10, 0.68, 1.0)),
        (0.32, (0.025, 0.34, 0.96, 1.0)),
        (0.68, (0.120, 0.76, 1.00, 1.0)),
        (1.00, (0.640, 0.96, 1.00, 1.0)),
    ])
    links.new(m_fil.outputs["Value"], col_ramp.inputs["Fac"])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    emis = nt.nodes.new("ShaderNodeEmission")
    emis.inputs["Strength"].default_value = 4.2
    links.new(col_ramp.outputs["Color"], emis.inputs["Color"])

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    links.new(op_scale.outputs["Value"], mix_sh.inputs["Fac"])
    links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    links.new(emis.outputs["Emission"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_nozzle_titanium_mat():
    """Heat-tempered titanium-niobium nozzle alloy with subtle violet-amber thermal oxidation gradient."""
    mat, nt, out = _new_mat("Nozzle_Tempered_Titanium")
    links = nt.links
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.95
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Anisotropic"].default_value = 0.58
    bsdf.inputs["Thin Film Thickness"].default_value = 340.0
    bsdf.inputs["Thin Film IOR"].default_value = 1.65
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    ramp = _add_ramp(nt, [
        (0.0, (0.18, 0.21, 0.30, 1.0)),
        (0.35, (0.34, 0.26, 0.42, 1.0)),
        (0.70, (0.54, 0.43, 0.32, 1.0)),
        (1.0, (0.40, 0.42, 0.47, 1.0)),
    ])
    links.new(sep.outputs["X"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def make_radiator_graphene_mat():
    """Dark carbon-graphene thermal radiator wing with glowing crimson-orange coolant channels."""
    mat, nt, out = _new_mat("Graphene_Radiator_Glow")
    links = nt.links
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.030, 0.022, 0.025, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.68
    bsdf.inputs["Roughness"].default_value = 0.34
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 2.4
    links.new(tc.outputs["Object"], wave.inputs["Vector"])

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["Object"], sep.inputs["Vector"])
    # Hotter orange-crimson near root (Y=0), cooling to deep cherry red toward wingtip (Y=16.5)
    root_grad = nt.nodes.new("ShaderNodeMapRange")
    root_grad.inputs["From Min"].default_value = 0.0
    root_grad.inputs["From Max"].default_value = 17.0
    root_grad.inputs["To Min"].default_value = 1.25
    root_grad.inputs["To Max"].default_value = 0.48
    links.new(sep.outputs["Y"], root_grad.inputs["Value"])

    heat_mul = nt.nodes.new("ShaderNodeMath")
    heat_mul.operation = "MULTIPLY"
    links.new(wave.outputs["Fac"], heat_mul.inputs[0])
    links.new(root_grad.outputs["Result"], heat_mul.inputs[1])

    em_ramp = _add_ramp(nt, [
        (0.00, (0.015, 0.002, 0.002, 1.0)),
        (0.38, (0.055, 0.004, 0.002, 1.0)),
        (0.68, (0.720, 0.048, 0.008, 1.0)),
        (1.00, (1.000, 0.240, 0.025, 1.0)),
    ])
    links.new(heat_mul.outputs["Value"], em_ramp.inputs["Fac"])
    links.new(em_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 2.6

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.26
    bump.inputs["Distance"].default_value = 0.015
    links.new(wave.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_emissive_mat(name, color, strength=8.0):
    mat, nt, out = _new_mat(name)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.15
    bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_window_grid_mat(name="Hab_Window_Grid", scale=2.6, strength=2.8):
    """3D tri-planar thousands-of-lights ('万家灯火') habitat windows mixing warm gold, soft ivory & cool cyan.
    Dark anti-reflective obsidian glass base + crisp multi-deck window scale so sunlit segments never wash out!
    """
    mat, nt, out = _new_mat(name)
    links = nt.links
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.014, 0.018, 0.026, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.16
    bsdf.inputs["Roughness"].default_value = 0.20
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # Crisp window panes (mortar_size 0.028 << rh 0.22 so individual window cells render sharply!)
    win_col, win_fac = _make_triplanar_brick(
        nt,
        tc.outputs["Object"],
        geom,
        scale=scale,
        col1=(0.0, 0.0, 0.0, 1.0),
        col2=(1.0, 0.88, 0.64, 1.0),
        mortar_col=(0.0, 0.0, 0.0, 1.0),
        mortar_size=0.028,
        bw=0.44,
        rh=0.22,
        bias=0.12,
    )

    # Color temperature & on/off occupancy variation across apartment/science bays
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = scale * 2.8
    vor.inputs["Randomness"].default_value = 0.85
    links.new(tc.outputs["Object"], vor.inputs["Vector"])

    tint_ramp = _add_ramp(nt, [
        (0.00, (1.00, 0.70, 0.30, 1.0)),
        (0.32, (1.00, 0.88, 0.66, 1.0)),
        (0.52, (0.52, 0.86, 1.00, 1.0)),
        (0.60, (0.00, 0.00, 0.00, 1.0)),
        (1.00, (0.00, 0.00, 0.00, 1.0)),
    ])
    links.new(vor.outputs["Color"], tint_ramp.inputs["Fac"])

    mul_win = nt.nodes.new("ShaderNodeMixRGB")
    mul_win.blend_type = 'MULTIPLY'
    mul_win.inputs["Fac"].default_value = 1.0
    links.new(win_col, mul_win.inputs[1])
    links.new(tint_ramp.outputs["Color"], mul_win.inputs[2])

    links.new(mul_win.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = strength

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.015
    links.new(win_fac, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_earth_materials():
    """Returns (earth_surface_mat, cloud_deck_mat, atmosphere_rim_mat).
    Strictly transparent atmosphere interior (zero planet whitewash!) + sweeping diagonal terminator + golden city webs.
    """
    # 1. EARTH SURFACE (Deep Sapphire Ocean + Fractal Continents + Night Golden Spiderweb City Lights)
    mat_e, nt, out = _new_mat("Earth_Surface_4K")
    links = nt.links
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.50
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # High-frequency fractal continents sized appropriately for macro R=8500m LEO curvature
    land_n = nt.nodes.new("ShaderNodeTexNoise")
    land_n.inputs["Scale"].default_value = 9.5
    land_n.inputs["Detail"].default_value = 15.0
    land_n.inputs["Roughness"].default_value = 0.60
    land_n.inputs["Distortion"].default_value = 0.36
    links.new(tc.outputs["Generated"], land_n.inputs["Vector"])

    biome_ramp = _add_ramp(nt, [
        (0.000, (0.003, 0.016, 0.068, 1.0)),  # Deep abyssal sapphire ocean
        (0.475, (0.007, 0.038, 0.120, 1.0)),  # Open ocean
        (0.502, (0.022, 0.105, 0.145, 1.0)),  # Turquoise coastal shelf
        (0.512, (0.035, 0.082, 0.032, 1.0)),  # Coastal emerald forest
        (0.575, (0.125, 0.102, 0.052, 1.0)),  # Temperate plains / steppe
        (0.665, (0.255, 0.168, 0.088, 1.0)),  # Ochre desert plateau
        (0.765, (0.180, 0.170, 0.165, 1.0)),  # Mountain ranges
        (0.855, (0.720, 0.760, 0.830, 1.0)),  # High alpine snowcaps
    ])
    links.new(land_n.outputs["Fac"], biome_ramp.inputs["Fac"])
    links.new(biome_ramp.outputs["Color"], bsdf.inputs["Base Color"])

    # Ocean specular sheen (0.22) vs Land matte (0.82)
    rough_ramp = _add_ramp(nt, [(0.495, (0.22, 0.22, 0.22, 1.0)), (0.515, (0.82, 0.82, 0.82, 1.0))])
    links.new(land_n.outputs["Fac"], rough_ramp.inputs["Fac"])
    links.new(rough_ramp.outputs["Color"], bsdf.inputs["Roughness"])

    # Land & coastal plain density mask (cities cluster strongly along coasts & river plains, zero on oceans/peaks)
    land_mask = _add_ramp(nt, [
        (0.503, (0.00, 0.00, 0.00, 1.0)),
        (0.511, (1.00, 1.00, 1.00, 1.0)),
        (0.560, (0.82, 0.82, 0.82, 1.0)),
        (0.690, (0.40, 0.40, 0.40, 1.0)),
        (0.800, (0.00, 0.00, 0.00, 1.0)),
    ])
    links.new(land_n.outputs["Fac"], land_mask.inputs["Fac"])

    # Exact World-Space Terminator: dot(World Normal, SUN_VEC) < 0 -> Night hemisphere
    dot_sun = nt.nodes.new("ShaderNodeVectorMath")
    dot_sun.operation = "DOT_PRODUCT"
    dot_sun.inputs[1].default_value = tuple(SUN_VEC)
    links.new(geom.outputs["Normal"], dot_sun.inputs[0])

    night_mask = nt.nodes.new("ShaderNodeMapRange")
    night_mask.inputs["From Min"].default_value = 0.012
    night_mask.inputs["From Max"].default_value = -0.072
    night_mask.inputs["To Min"].default_value = 0.0
    night_mask.inputs["To Max"].default_value = 1.0
    links.new(dot_sun.outputs["Value"], night_mask.inputs["Value"])

    # Multi-tier discrete pinpoint city star-point clusters (calibrated to R=8500m LEO pixel optics — ZERO blotches or lava webs!)
    # 1) Mid-frequency organic megalopolis basins, river deltas & coastal corridors
    macro_reg = nt.nodes.new("ShaderNodeTexNoise")
    macro_reg.inputs["Scale"].default_value = 38.0
    macro_reg.inputs["Detail"].default_value = 6.0
    macro_reg.inputs["Roughness"].default_value = 0.55
    macro_reg.inputs["Distortion"].default_value = 0.65
    links.new(tc.outputs["Generated"], macro_reg.inputs["Vector"])

    macro_ramp = _add_ramp(nt, [(0.43, (0.0, 0.0, 0.0, 1.0)), (0.63, (1.0, 1.0, 1.0, 1.0))])
    links.new(macro_reg.outputs["Fac"], macro_ramp.inputs["Fac"])

    meso_reg = nt.nodes.new("ShaderNodeTexNoise")
    meso_reg.inputs["Scale"].default_value = 115.0
    meso_reg.inputs["Detail"].default_value = 5.0
    meso_reg.inputs["Distortion"].default_value = 0.45
    links.new(tc.outputs["Generated"], meso_reg.inputs["Vector"])

    meso_ramp = _add_ramp(nt, [(0.39, (0.0, 0.0, 0.0, 1.0)), (0.61, (1.0, 1.0, 1.0, 1.0))])
    links.new(meso_reg.outputs["Fac"], meso_ramp.inputs["Fac"])

    cluster_mul = nt.nodes.new("ShaderNodeMath")
    cluster_mul.operation = "MULTIPLY"
    links.new(macro_ramp.outputs["Color"], cluster_mul.inputs[0])
    links.new(meso_ramp.outputs["Color"], cluster_mul.inputs[1])

    # Coastal corridor zone mask (strictly used to concentrate discrete pinpoint stars along populated coasts!)
    coast_line = _add_ramp(nt, [
        (0.503, (0.0, 0.0, 0.0, 1.0)),
        (0.509, (0.92, 0.92, 0.92, 1.0)),
        (0.526, (0.0, 0.0, 0.0, 1.0)),
    ])
    links.new(land_n.outputs["Fac"], coast_line.inputs["Fac"])

    coast_pop = nt.nodes.new("ShaderNodeMath")
    coast_pop.operation = "MULTIPLY"
    links.new(coast_line.outputs["Color"], coast_pop.inputs[0])
    links.new(macro_ramp.outputs["Color"], coast_pop.inputs[1])

    urban_zone = nt.nodes.new("ShaderNodeMath")
    urban_zone.operation = "MAXIMUM"
    links.new(cluster_mul.outputs["Value"], urban_zone.inputs[0])
    links.new(coast_pop.outputs["Value"], urban_zone.inputs[1])

    # 2) Tier A: Major Metropolis CBD pinpoint star-cores (Scale 360, tight 8.5% radius + per-cell random occupancy)
    vor_metros = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_metros.inputs["Scale"].default_value = 360.0
    vor_metros.inputs["Randomness"].default_value = 1.0
    links.new(tc.outputs["Generated"], vor_metros.inputs["Vector"])
    metro_ramp = _add_ramp(nt, [
        (0.000, (1.65, 1.65, 1.65, 1.0)),
        (0.048, (0.72, 0.72, 0.72, 1.0)),
        (0.105, (0.00, 0.00, 0.00, 1.0)),
    ])
    links.new(vor_metros.outputs["Distance"], metro_ramp.inputs["Fac"])
    metro_occ = _add_ramp(nt, [(0.34, (0.0, 0.0, 0.0, 1.0)), (0.44, (1.0, 1.0, 1.0, 1.0))])
    links.new(vor_metros.outputs["Color"], metro_occ.inputs["Fac"])
    metro_pts = nt.nodes.new("ShaderNodeMath")
    metro_pts.operation = "MULTIPLY"
    links.new(metro_ramp.outputs["Color"], metro_pts.inputs[0])
    links.new(metro_occ.outputs["Color"], metro_pts.inputs[1])

    # 3) Tier B: Dense Urban Cluster Star-Points (Scale 760, tight 11.2% radius + 58% cell occupancy)
    vor_cities = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_cities.inputs["Scale"].default_value = 760.0
    vor_cities.inputs["Randomness"].default_value = 1.0
    links.new(tc.outputs["Generated"], vor_cities.inputs["Vector"])
    city_ramp = _add_ramp(nt, [
        (0.000, (1.35, 1.35, 1.35, 1.0)),
        (0.054, (0.50, 0.50, 0.50, 1.0)),
        (0.112, (0.00, 0.00, 0.00, 1.0)),
    ])
    links.new(vor_cities.outputs["Distance"], city_ramp.inputs["Fac"])
    city_occ = _add_ramp(nt, [(0.40, (0.0, 0.0, 0.0, 1.0)), (0.50, (1.0, 1.0, 1.0, 1.0))])
    links.new(vor_cities.outputs["Color"], city_occ.inputs["Fac"])
    city_pts = nt.nodes.new("ShaderNodeMath")
    city_pts.operation = "MULTIPLY"
    links.new(city_ramp.outputs["Color"], city_pts.inputs[0])
    links.new(city_occ.outputs["Color"], city_pts.inputs[1])

    # 4) Tier C: Fine Satellite Town Sparkling Pinpoints (Scale 1380, tight 10.5% radius + 42% cell occupancy -> crisp 4K pinpoints!)
    vor_towns = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_towns.inputs["Scale"].default_value = 1380.0
    vor_towns.inputs["Randomness"].default_value = 1.0
    links.new(tc.outputs["Generated"], vor_towns.inputs["Vector"])
    town_ramp = _add_ramp(nt, [
        (0.000, (1.10, 1.10, 1.10, 1.0)),
        (0.050, (0.38, 0.38, 0.38, 1.0)),
        (0.105, (0.00, 0.00, 0.00, 1.0)),
    ])
    links.new(vor_towns.outputs["Distance"], town_ramp.inputs["Fac"])
    town_occ = _add_ramp(nt, [(0.52, (0.0, 0.0, 0.0, 1.0)), (0.64, (1.0, 1.0, 1.0, 1.0))])
    links.new(vor_towns.outputs["Color"], town_occ.inputs["Fac"])
    town_pts = nt.nodes.new("ShaderNodeMath")
    town_pts.operation = "MULTIPLY"
    links.new(town_ramp.outputs["Color"], town_pts.inputs[0])
    links.new(town_occ.outputs["Color"], town_pts.inputs[1])

    # Combine discrete pinpoint stars via MAXIMUM (preserves crisp individual points) + ultra-subtle ember aura
    pts_ab = nt.nodes.new("ShaderNodeMath")
    pts_ab.operation = "MAXIMUM"
    links.new(metro_pts.outputs["Value"], pts_ab.inputs[0])
    links.new(city_pts.outputs["Value"], pts_ab.inputs[1])

    pts_abc = nt.nodes.new("ShaderNodeMath")
    pts_abc.operation = "MAXIMUM"
    links.new(pts_ab.outputs["Value"], pts_abc.inputs[0])
    links.new(town_pts.outputs["Value"], pts_abc.inputs[1])

    m_clustered = nt.nodes.new("ShaderNodeMath")
    m_clustered.operation = "MULTIPLY"
    links.new(pts_abc.outputs["Value"], m_clustered.inputs[0])
    links.new(urban_zone.outputs["Value"], m_clustered.inputs[1])

    halo_pow = nt.nodes.new("ShaderNodeMath")
    halo_pow.operation = "POWER"
    halo_pow.inputs[1].default_value = 2.8
    links.new(cluster_mul.outputs["Value"], halo_pow.inputs[0])

    halo_sc = nt.nodes.new("ShaderNodeMath")
    halo_sc.operation = "MULTIPLY"
    halo_sc.inputs[1].default_value = 0.022
    links.new(halo_pow.outputs["Value"], halo_sc.inputs[0])

    city_all = nt.nodes.new("ShaderNodeMath")
    city_all.operation = "ADD"
    links.new(m_clustered.outputs["Value"], city_all.inputs[0])
    links.new(halo_sc.outputs["Value"], city_all.inputs[1])

    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    links.new(city_all.outputs["Value"], m2.inputs[0])
    links.new(land_mask.outputs["Color"], m2.inputs[1])

    m3 = nt.nodes.new("ShaderNodeMath")
    m3.operation = "MULTIPLY"
    links.new(m2.outputs["Value"], m3.inputs[0])
    links.new(night_mask.outputs["Result"], m3.inputs[1])

    city_col = _add_ramp(nt, [
        (0.00, (0.000, 0.000, 0.000, 1.0)),
        (0.03, (0.018, 0.006, 0.001, 1.0)),
        (0.20, (0.960, 0.480, 0.085, 1.0)),
        (0.60, (1.000, 0.800, 0.340, 1.0)),
        (1.00, (1.000, 0.960, 0.820, 1.0)),
    ])
    links.new(m3.outputs["Value"], city_col.inputs["Fac"])
    links.new(city_col.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 13.5

    bump_e = nt.nodes.new("ShaderNodeBump")
    bump_e.inputs["Strength"].default_value = 0.20
    bump_e.inputs["Distance"].default_value = 0.25
    links.new(land_n.outputs["Fac"], bump_e.inputs["Height"])
    links.new(bump_e.outputs["Normal"], bsdf.inputs["Normal"])

    # 2. FLOATING CYCLONE CLOUD LAYER (~38% cloud cover so oceans, continents & night city lights shine clearly!)
    mat_c, ntc, outc = _new_mat("Earth_Cloud_Deck")
    lc = ntc.links
    bsdfc = ntc.nodes.new("ShaderNodeBsdfPrincipled")
    bsdfc.inputs["Base Color"].default_value = (0.94, 0.96, 1.0, 1.0)
    bsdfc.inputs["Roughness"].default_value = 0.88
    lc.new(bsdfc.outputs["BSDF"], outc.inputs["Surface"])

    tcc = ntc.nodes.new("ShaderNodeTexCoord")
    swirl = ntc.nodes.new("ShaderNodeTexNoise")
    swirl.inputs["Scale"].default_value = 11.5
    swirl.inputs["Detail"].default_value = 15.0
    swirl.inputs["Roughness"].default_value = 0.62
    swirl.inputs["Distortion"].default_value = 1.05
    lc.new(tcc.outputs["Generated"], swirl.inputs["Vector"])

    # Threshold at 0.535 so 60%+ of ocean & night cities remain cloud-free and crystal-clear!
    cl_ramp = _add_ramp(ntc, [(0.535, (0.0, 0.0, 0.0, 1.0)), (0.720, (0.88, 0.88, 0.88, 1.0))])
    lc.new(swirl.outputs["Fac"], cl_ramp.inputs["Fac"])
    lc.new(cl_ramp.outputs["Color"], bsdfc.inputs["Alpha"])

    bump_c = ntc.nodes.new("ShaderNodeBump")
    bump_c.inputs["Strength"].default_value = 0.28
    bump_c.inputs["Distance"].default_value = 0.4
    lc.new(swirl.outputs["Fac"], bump_c.inputs["Height"])
    lc.new(bump_c.outputs["Normal"], bsdfc.inputs["Normal"])

    # 3. RAYLEIGH ATMOSPHERE LIMB SHELL
    # Strictly 0.0 opacity over the interior disk (Facing < 0.865) -> ZERO milky whitewash!
    # Luminous sapphire-cyan band ONLY along the grazing curved outer horizon limb (Facing 0.865..1.00)!
    mat_a, nta, outa = _new_mat("Earth_Atmosphere_Rim")
    la = nta.links
    geom_a = nta.nodes.new("ShaderNodeNewGeometry")
    lw = nta.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.50  # Pure linear 1 - |dot(N, V)|

    limb_band = nta.nodes.new("ShaderNodeMapRange")
    limb_band.inputs["From Min"].default_value = 0.865
    limb_band.inputs["From Max"].default_value = 0.996
    limb_band.inputs["To Min"].default_value = 0.0
    limb_band.inputs["To Max"].default_value = 1.0
    la.new(lw.outputs["Facing"], limb_band.inputs["Value"])

    rim_pow = nta.nodes.new("ShaderNodeMath")
    rim_pow.operation = "POWER"
    rim_pow.inputs[1].default_value = 2.15
    la.new(limb_band.outputs["Result"], rim_pow.inputs[0])

    # Backface cull so back hemisphere never doubles up
    front_only = nta.nodes.new("ShaderNodeMath")
    front_only.operation = "SUBTRACT"
    front_only.use_clamp = True
    front_only.inputs[0].default_value = 1.0
    la.new(geom_a.outputs["Backfacing"], front_only.inputs[1])

    dot_a = nta.nodes.new("ShaderNodeVectorMath")
    dot_a.operation = "DOT_PRODUCT"
    dot_a.inputs[1].default_value = tuple(SUN_VEC)
    la.new(geom_a.outputs["Normal"], dot_a.inputs[0])

    day_fac = nta.nodes.new("ShaderNodeMapRange")
    day_fac.inputs["From Min"].default_value = -0.18
    day_fac.inputs["From Max"].default_value = 0.22
    day_fac.inputs["To Min"].default_value = 0.14
    day_fac.inputs["To Max"].default_value = 1.0
    la.new(dot_a.outputs["Value"], day_fac.inputs["Value"])

    atmo_col = _add_ramp(nta, [
        (0.14, (0.04, 0.16, 0.55, 1.0)),  # Night limb faint cobalt airglow
        (0.42, (0.18, 0.55, 1.00, 1.0)),  # Twilight sapphire Rayleigh transition
        (0.72, (0.16, 0.58, 1.00, 1.0)),  # Crisp cyan-sapphire stratosphere
        (1.00, (0.24, 0.68, 1.00, 1.0)),  # Sunlit upper atmosphere rim
    ])
    la.new(day_fac.outputs["Result"], atmo_col.inputs["Fac"])

    rim_str = nta.nodes.new("ShaderNodeMath")
    rim_str.operation = "MULTIPLY"
    la.new(rim_pow.outputs["Value"], rim_str.inputs[0])
    la.new(front_only.outputs["Value"], rim_str.inputs[1])

    rim_final = nta.nodes.new("ShaderNodeMath")
    rim_final.operation = "MULTIPLY"
    la.new(rim_str.outputs["Value"], rim_final.inputs[0])
    la.new(day_fac.outputs["Result"], rim_final.inputs[1])

    transp = nta.nodes.new("ShaderNodeBsdfTransparent")
    emis = nta.nodes.new("ShaderNodeEmission")
    emis.inputs["Strength"].default_value = 3.2
    la.new(atmo_col.outputs["Color"], emis.inputs["Color"])

    mix_sh = nta.nodes.new("ShaderNodeMixShader")
    la.new(rim_final.outputs["Value"], mix_sh.inputs["Fac"])
    la.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    la.new(emis.outputs["Emission"], mix_sh.inputs[2])
    la.new(mix_sh.outputs["Shader"], outa.inputs["Surface"])

    return mat_e, mat_c, mat_a


def build_material_palette():
    """Build and return dictionary of all procedural space materials."""
    build_starfield_world()
    earth_surf, earth_cloud, earth_atmo = make_earth_materials()
    return {
        "hull_light": make_armor_mat("Hull_Light_Armor", (0.58, 0.61, 0.66), (0.46, 0.49, 0.54), metallic=0.40, rough_base=0.32, grid_scale=0.36),
        "hull_dark": make_armor_mat("Hull_Dark_Titanium", (0.14, 0.16, 0.20), (0.09, 0.10, 0.13), metallic=0.72, rough_base=0.28, grid_scale=0.48),
        "hull_navy": make_armor_mat("Hull_Command_Navy", (0.11, 0.19, 0.31), (0.07, 0.13, 0.23), metallic=0.50, rough_base=0.30, grid_scale=0.42),
        "truss_steel": make_armor_mat("Dock_Truss_Alloy", (0.20, 0.22, 0.26), (0.14, 0.16, 0.19), metallic=0.84, rough_base=0.26, grid_scale=0.65),
        "hazard_orange": make_armor_mat("Safety_Orange_Arm", (0.80, 0.32, 0.04), (0.64, 0.23, 0.03), metallic=0.34, rough_base=0.32, grid_scale=0.55),
        "mli_gold": make_mli_gold_mat(),
        "solar": make_solar_thinfilm_mat(),
        "nozzle_ti": make_nozzle_titanium_mat(),
        "nozzle_inner": make_nozzle_inner_mat(),
        "plasma_plume": make_plasma_plume_mat(),
        "radiator": make_radiator_graphene_mat(),
        "hab_windows": make_window_grid_mat("StarRing_Hab_Windows", scale=1.15, strength=3.6),
        "ship_windows": make_window_grid_mat("Cruiser_Hab_Windows", scale=3.20, strength=4.2),
        "glow_bridge": make_emissive_mat("Glow_Bridge_CyanWarm", (0.52, 0.88, 1.00), strength=4.8),
        "glow_hangar": make_emissive_mat("Glow_Hangar_Amber", (1.00, 0.72, 0.32), strength=8.5),
        "glow_plasma": make_emissive_mat("Glow_Fusion_Plasma", (0.14, 0.62, 1.00), strength=8.5),
        "glow_plasma_core": make_emissive_mat("Glow_Fusion_Throat", (0.48, 0.90, 1.00), strength=7.2),
        "glow_weld_core": make_emissive_mat("Glow_Weld_ArcCore", (0.72, 0.95, 1.00), strength=24.0),
        "glow_weld_halo": make_emissive_mat("Glow_Weld_ArcHalo", (0.16, 0.62, 1.00), strength=9.5),
        "glow_nav_amber": make_emissive_mat("Glow_Nav_Amber", (1.00, 0.58, 0.10), strength=6.5),
        "glow_nav_red": make_emissive_mat("Glow_Nav_Red", (1.00, 0.12, 0.06), strength=16.0),
        "glow_nav_green": make_emissive_mat("Glow_Nav_Green", (0.10, 1.00, 0.38), strength=16.0),
        "glow_spot": make_emissive_mat("Glow_Floodlight", (0.92, 0.96, 1.00), strength=9.5),
        "earth_surf": earth_surf,
        "earth_cloud": earth_cloud,
        "earth_atmo": earth_atmo,
    }

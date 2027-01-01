# spacekit.materials — PBR 材质工厂（全部 Principled BSDF + 程序化节点）
import bpy
from .nodes import NB, auto_layout
from .mat_hull import hull_group


def _new(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    b = NB(nt)
    out = b.new('ShaderNodeOutputMaterial')
    bsdf = b.new('ShaderNodeBsdfPrincipled')
    b.link(bsdf.outputs[0], out.inputs['Surface'])
    return m, b, bsdf


def _meta(m, base, metal, rough, emit=None, estr=0.0):
    """供 glb 导出时生成简化材质用。"""
    m["sk_base"] = list(base[:3])
    m["sk_metal"], m["sk_rough"] = float(metal), float(rough)
    if emit:
        m["sk_emit"], m["sk_estr"] = list(emit[:3]), float(estr)
    m.diffuse_color = tuple(base[:3]) + (1.0,)
    m.metallic, m.roughness = metal, rough


def _done(m, b):
    auto_layout(b.nt)
    return m


def hull(name, base, tint=None, edge=(0.72, 0.72, 0.74), grime_col=(0.05, 0.045, 0.04), metal=0.0,
         rough=0.42, panel=1.2, seam=0.006, var=0.5, wear=0.35, grime=0.35, scratches=0.3,
         bump=1.0, seed=0.0, coat=0.0, coat_rough=0.08, emit=None, estr=0.0, aniso=0.0):
    """船体/涂装/金属通用：面板接缝 + 磨损 + 污渍 + 划痕。"""
    m, b, bsdf = _new(name)
    g = b.new('ShaderNodeGroup')
    g.node_tree = hull_group()
    tint = tint or tuple(c * 0.9 for c in base)
    for k, v in (("Base Color", base), ("Panel Tint", tint), ("Edge Metal", edge), ("Grime Color", grime_col),
                 ("Metallic", metal), ("Roughness", rough), ("Panel Size", panel), ("Seam Width", seam),
                 ("Panel Var", var), ("Wear", wear), ("Grime", grime), ("Scratches", scratches),
                 ("Bump", bump), ("Seed", seed)):
        b.set(g.inputs[k], v)
    for o, i in (("Color", "Base Color"), ("Metallic", "Metallic"), ("Roughness", "Roughness"), ("Normal", "Normal")):
        b.link(g.outputs[o], bsdf.inputs[i])
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = coat_rough
    bsdf.inputs["Anisotropic"].default_value = aniso
    if emit:
        b.set(bsdf.inputs["Emission Color"], emit)
        bsdf.inputs["Emission Strength"].default_value = estr
    _meta(m, base, metal, rough, emit, estr)
    return _done(m, b)


def simple(name, base, metal=0.0, rough=0.5, var=0.08, scale=30.0, bump=0.15, coat=0.0, **extra):
    """简单材质也带微观粗糙度变化与微凹凸，避免 CG 平涂感。"""
    m, b, bsdf = _new(name)
    P = b.texcoord().outputs['Object']
    n = b.noise(P, scale, 6.0, 0.6).outputs['Fac']
    b.set(bsdf.inputs['Base Color'], base)
    b.set(bsdf.inputs['Metallic'], metal)
    b.link(b.math('MAXIMUM', b.madd(b.add(n, -0.5), var * 2, rough), 0.02), bsdf.inputs['Roughness'])
    bp = b.new('ShaderNodeBump', inputs={'Strength': bump, 'Distance': 0.002, 'Height': n})
    b.link(bp.outputs['Normal'], bsdf.inputs['Normal'])
    bsdf.inputs["Coat Weight"].default_value = coat
    for k, v in extra.items():
        b.set(bsdf.inputs[k], v)
    _meta(m, base, metal, rough)
    return _done(m, b)


def emission(name, color, strength=10.0):
    m, b, bsdf = _new(name)
    b.set(bsdf.inputs['Base Color'], (0.02, 0.02, 0.02))
    b.set(bsdf.inputs['Emission Color'], color)
    bsdf.inputs['Emission Strength'].default_value = strength
    _meta(m, (0.02, 0.02, 0.02), 0.0, 0.3, color, strength)
    return _done(m, b)


def mli_foil(name, color=(1.0, 0.66, 0.24), rough=0.2, scale=1.0, crinkle=1.0, tape=True):
    """多层隔热膜（MLI）：金色/银色褶皱箔 + 胶带接缝。"""
    m, b, bsdf = _new(name)
    P = b.texcoord().outputs['Object']
    vor = b.voronoi(P, 7.0 * scale, 'F1', rand=1.0)
    wr = b.noise(P, 14.0 * scale, 10.0, 0.62, dist=0.8).outputs['Fac']
    fold = b.noise(P, 1.6 * scale, 3.0, 0.5, ntype='RIDGED_MULTIFRACTAL', normalize=False).outputs['Fac']
    crease = b.voronoi(b.vmath('ADD', P, b.vmath('SCALE', b.noise(P, 3.0 * scale, 2.0, 0.5).outputs['Color'], scale=0.15)),
                       7.0 * scale, 'DISTANCE_TO_EDGE', rand=1.0)
    cr = b.maprange(crease.outputs['Distance'], 0.0, 0.08, 0.0, 1.0)
    h = b.add(b.mul(vor.outputs['Distance'], 0.55), b.mul(wr, 0.45))
    h = b.add(h, b.add(b.mul(fold, 0.15), b.mul(cr, 0.3)))
    var = b.noise(P, 3.0 * scale, 4.0, 0.5).outputs['Fac']
    col = b.mix(b.maprange(var, 0.35, 0.8), color, tuple(c * 0.62 for c in color))
    if tape:
        t = b.math('ABSOLUTE', b.add(b.math('FRACT', b.mul(b.sep(P)[2], 1.4 * scale)), -0.5))
        tape_m = b.maprange(t, 0.47, 0.475, 0.0, 1.0)
        col = b.mix(tape_m, col, (0.78, 0.78, 0.8))
        h = b.add(h, b.mul(tape_m, -0.4))
    b.link(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 1.0
    b.link(b.madd(var, 0.2, rough - 0.08), bsdf.inputs['Roughness'])
    bp = b.new('ShaderNodeBump', inputs={'Strength': min(1.0, 0.75 * crinkle), 'Distance': 0.015, 'Height': h})
    b.link(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _meta(m, color, 1.0, rough)
    return _done(m, b)


def box_uv(b, P, N):
    """按主法线轴选择平面投影坐标（用于太阳能板等平面细节）。"""
    ax, ay, az = b.sep(b.vmath('ABSOLUTE', N))
    x, y, z = b.sep(P)
    wz = b.mul(b.math('GREATER_THAN', az, ax), b.math('GREATER_THAN', az, ay))
    wy = b.mul(b.math('SUBTRACT', 1.0, wz), b.math('GREATER_THAN', ay, ax))
    wx = b.math('SUBTRACT', b.math('SUBTRACT', 1.0, wz), wy)
    u = b.add(b.add(b.mul(wz, x), b.mul(wy, x)), b.mul(wx, y))
    v = b.add(b.add(b.mul(wz, y), b.mul(wy, z)), b.mul(wx, z))
    return u, v

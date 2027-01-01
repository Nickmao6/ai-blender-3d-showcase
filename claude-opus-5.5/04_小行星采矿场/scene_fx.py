# 04 小行星采矿场 · 岩性材质 / 钻探光束 / 体积尘埃 / 火花
import bpy, math
from spacekit.nodes import NB, auto_layout
from spacekit.materials import _new, _meta, _done
from scene_lib import cscale, cadd


def ice_rock(name, seed=0.0, scale=0.1):
    """冰质小行星：蓝白冰面 + 暗色尘壳斑块 + 裂隙 + 清漆高光。"""
    m, b, bsdf = _new(name)
    P = b.vmath('ADD', b.texcoord().outputs['Object'], (seed * 3.1, seed * 1.7, seed * 2.3))
    n1 = b.noise(P, 1.2 * scale, 8.0, 0.62, dist=0.5).outputs['Fac']
    n2 = b.noise(P, 10.0 * scale, 6.0, 0.6).outputs['Fac']
    cr = b.voronoi(P, 3.0 * scale, 'DISTANCE_TO_EDGE').outputs['Distance']
    crk = b.maprange(cr, 0.0, 0.04, 1.0, 0.0)
    dust = b.maprange(n1, 0.45, 0.62)
    col = b.mix(b.maprange(n2, 0.3, 0.8), (0.42, 0.52, 0.62), (0.7, 0.76, 0.82))
    col = b.mix(dust, col, (0.09, 0.085, 0.08))
    col = b.mix(b.mul(crk, 0.7), col, (0.12, 0.2, 0.3))
    b.link(col, bsdf.inputs['Base Color'])
    b.link(b.mixf(dust, b.madd(n2, 0.15, 0.18), 0.85), bsdf.inputs['Roughness'])
    bsdf.inputs['Coat Weight'].default_value = 0.3
    bsdf.inputs['Coat Roughness'].default_value = 0.15
    h = b.add(b.mul(n2, 0.5), b.add(b.mul(crk, -0.4), b.mul(dust, 0.3)))
    bp = b.new('ShaderNodeBump', inputs={'Strength': 0.6, 'Distance': 0.03 / scale, 'Height': h})
    b.link(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _meta(m, (0.5, 0.56, 0.62), 0.0, 0.3)
    return _done(m, b)


def metal_rock(name, seed=0.0, scale=0.1):
    """M 型含金属小行星：铁镍金属块体（低粗糙度、各向异性）与暗色硅酸盐基质交错。"""
    m, b, bsdf = _new(name)
    P = b.vmath('ADD', b.texcoord().outputs['Object'], (seed * 2.3, seed * 4.1, seed * 1.3))
    n1 = b.noise(P, 1.5 * scale, 6.0, 0.6, dist=0.8).outputs['Fac']
    n2 = b.noise(P, 12.0 * scale, 6.0, 0.62).outputs['Fac']
    vor = b.voronoi(P, 5.0 * scale, 'F1')
    met = b.maprange(n1, 0.47, 0.56)
    col = b.mix(met, b.mix(b.maprange(n2, 0.3, 0.8), (0.07, 0.065, 0.06), (0.14, 0.12, 0.1)),
                b.mix(b.maprange(n2, 0.3, 0.8), (0.42, 0.4, 0.37), (0.6, 0.56, 0.5)))
    b.link(col, bsdf.inputs['Base Color'])
    b.link(b.mul(met, 0.95), bsdf.inputs['Metallic'])
    b.link(b.mixf(met, b.madd(n2, 0.1, 0.85), b.madd(n2, 0.2, 0.28)), bsdf.inputs['Roughness'])
    bsdf.inputs['Anisotropic'].default_value = 0.3
    h = b.add(b.mul(n2, 0.5), b.mul(b.math('POWER', vor.outputs['Distance'], 0.5), 0.4))
    bp = b.new('ShaderNodeBump', inputs={'Strength': 0.6, 'Distance': 0.03 / scale, 'Height': h})
    b.link(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _meta(m, (0.35, 0.33, 0.3), 0.7, 0.45)
    return _done(m, b)


def glow_shell(name, color, strength, power=2.5):
    """光束外层辉光：透明 + 按朝向衰减的自发光（中心亮、边缘渐隐）。不作为光源采样。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    b = NB(nt)
    out = b.new('ShaderNodeOutputMaterial')
    lw = b.new('ShaderNodeLayerWeight', inputs={'Blend': 0.5})
    k = b.math('POWER', b.math('SUBTRACT', 1.0, lw.outputs['Facing'], clamp=True), power)
    em = b.new('ShaderNodeEmission', inputs={'Color': color})
    b.link(b.mul(k, strength), em.inputs['Strength'])
    tr = b.new('ShaderNodeBsdfTransparent')
    add = b.new('ShaderNodeAddShader')
    b.link(tr.outputs[0], add.inputs[0])
    b.link(em.outputs[0], add.inputs[1])
    b.link(add.outputs[0], out.inputs['Surface'])
    m.cycles.emission_sampling = 'NONE'
    _meta(m, color, 0.0, 0.5, color, 2.0)
    auto_layout(nt)
    return m


def vol_material(name, color=(0.55, 0.5, 0.45), density=0.02, scale=0.08, aniso=0.35, falloff='box',
                 emit=None, emit_strength=0.0, step=0.5, contrast=(0.42, 0.72)):
    """有界体积：Principled Volume，密度 = 噪声 × 边界衰减（对象坐标，-1..1 域）。
    falloff: 'box'（立方体域，边缘柔化）/ 'sphere'（球体域，径向）/ 'cyl'（沿局部 Z 的圆柱，径向高斯）。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    b = NB(nt)
    out = b.new('ShaderNodeOutputMaterial')
    G = b.texcoord().outputs['Generated']                       # 0..1 边界框坐标
    Pw = b.texcoord().outputs['Object']
    c = b.vmath('SUBTRACT', b.vmath('MULTIPLY', G, (2.0, 2.0, 2.0)), (1.0, 1.0, 1.0))
    if falloff == 'sphere':
        f = b.maprange(b.vmath('LENGTH', c), 1.0, 0.3)
    elif falloff == 'cyl':
        x, y, z = b.sep(c)
        r = b.math('SQRT', b.add(b.mul(x, x), b.mul(y, y)))
        f = b.math('EXPONENT', b.mul(b.mul(r, r), -9.0))
    else:
        x, y, z = b.sep(b.vmath('ABSOLUTE', c))
        f = b.mul(b.mul(b.maprange(x, 1.0, 0.6), b.maprange(y, 1.0, 0.6)), b.maprange(z, 1.0, 0.45))
    n = b.noise(Pw, scale, 3.0, 0.6, dist=0.6).outputs['Fac']
    nn = b.noise(Pw, scale * 4.0, 2.0, 0.5).outputs['Fac']
    dens = b.mul(b.mul(f, b.maprange(n, contrast[0], contrast[1])), b.madd(nn, 0.8, 0.6))
    pv = b.new('ShaderNodeVolumePrincipled', inputs={'Color': color, 'Anisotropy': aniso})
    b.link(b.mul(dens, density), pv.inputs['Density'])
    if emit is not None:
        pv.inputs['Emission Color'].default_value = tuple(emit) + (1.0,)
        b.link(b.mul(b.math('POWER', f, 2.0), emit_strength), pv.inputs['Emission Strength'])
    b.link(pv.outputs[0], out.inputs['Volume'])
    m.cycles.volume_step_rate = step
    auto_layout(nt)
    return m


def halo_volume(name, color, strength, step=0.25):
    """光束体积辉光：圆柱域内径向高斯分布的发光体积（无散射，渲染开销低、无噪点）。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    b = NB(nt)
    out = b.new('ShaderNodeOutputMaterial')
    G = b.texcoord().outputs['Generated']
    x, y, z = b.sep(b.vmath('SUBTRACT', b.vmath('MULTIPLY', G, (2.0, 2.0, 2.0)), (1.0, 1.0, 1.0)))
    r2 = b.add(b.mul(x, x), b.mul(y, y))
    k = b.mul(b.math('EXPONENT', b.mul(r2, -7.0)), b.maprange(b.math('ABSOLUTE', z), 1.0, 0.85))
    em = b.new('ShaderNodeEmission', inputs={'Color': color})
    b.link(b.mul(k, strength), em.inputs['Strength'])
    b.link(em.outputs[0], out.inputs['Volume'])
    m.cycles.volume_step_rate = step
    auto_layout(nt)
    return m


def spark_mat(name, strength=60.0):
    """火花：顶点属性 spark_t（0=炽热头部 → 1=冷却尾迹）驱动黑体色温与亮度。"""
    m, b, bsdf = _new(name)
    t = b.new('ShaderNodeAttribute', attribute_name='spark_t').outputs['Fac']
    bb = b.new('ShaderNodeBlackbody')
    b.link(b.madd(t, -2600.0, 4200.0), bb.inputs['Temperature'])
    b.set(bsdf.inputs['Base Color'], (0.05, 0.03, 0.02))
    b.link(bb.outputs[0], bsdf.inputs['Emission Color'])
    b.link(b.mul(b.math('POWER', b.math('SUBTRACT', 1.0, t), 1.6), strength), bsdf.inputs['Emission Strength'])
    m.cycles.emission_sampling = 'NONE'
    _meta(m, (0.05, 0.03, 0.02), 0.0, 0.5, (1.0, 0.55, 0.2), 10.0)
    return _done(m, b)


def cone_mat(name, color=(1.0, 0.9, 0.75), strength=0.06, step=0.5):
    """泛光灯光柱：单位锥体（顶点在原点，沿 +Z 长 1，底半径 1，物体缩放为实际尺寸）内的发光体积。
    强度 = 径向高斯 × 沿程衰减 × 世界坐标噪声尘埃（模拟尘埃对聚光的多次散射亮度）。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    b = NB(nt)
    out = b.new('ShaderNodeOutputMaterial')
    x, y, z = b.sep(b.texcoord().outputs['Object'])
    t = b.math('MAXIMUM', z, 0.01)
    rn = b.math('DIVIDE', b.math('SQRT', b.add(b.mul(x, x), b.mul(y, y))), t)
    radial = b.math('EXPONENT', b.mul(b.mul(rn, rn), -3.5))
    along = b.mul(b.math('POWER', b.math('SUBTRACT', 1.0, z, clamp=True), 1.3), b.maprange(z, 0.0, 0.06))
    W = b.new('ShaderNodeNewGeometry').outputs['Position']
    dust = b.maprange(b.noise(W, 0.12, 3.0, 0.6, dist=0.5).outputs['Fac'], 0.3, 0.75, 0.25, 1.0)
    em = b.new('ShaderNodeEmission', inputs={'Color': color})
    b.link(b.mul(b.mul(b.mul(radial, along), dust), strength), em.inputs['Strength'])
    b.link(em.outputs[0], out.inputs['Volume'])
    m.cycles.volume_step_rate = step
    auto_layout(nt)
    return m

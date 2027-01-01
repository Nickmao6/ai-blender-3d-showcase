# 05 未来城市夜景 · 场景专用材质（二）：人行道 / 标线 / 霓虹灯管 / 全息 / 广告屏 / 锈蚀金属 / 店面 / 雨 / 体积雾与蒸汽
import bpy, math
from spacekit.nodes import NB, auto_layout
from spacekit.materials import _new, _meta, _done, box_uv
from scene_lib import _es, _ripples


def sidewalk(name, tile=0.6, base=(0.075, 0.073, 0.07), puddle=0.35, seed=0.0):
    """人行道方砖：砖缝下陷 + 单砖色差 + 噪声积水（清漆水层 + 涟漪）+ 砖缝积水更暗。"""
    m, b, bsdf = _new(name)
    P = b.texcoord().outputs['Object']
    x, y, z = b.sep(P)
    fx = b.math('ABSOLUTE', b.add(b.math('FRACT', b.math('DIVIDE', x, tile)), -0.5))
    fy = b.math('ABSOLUTE', b.add(b.math('FRACT', b.math('DIVIDE', y, tile)), -0.5))
    grout = b.maprange(b.math('MAXIMUM', fx, fy), 0.47, 0.49)
    tid = b.white(b.comb(b.math('FLOOR', b.math('DIVIDE', x, tile)), b.math('FLOOR', b.math('DIVIDE', y, tile)), seed)).outputs['Value']
    pn = b.noise(b.vmath('ADD', P, (seed, seed * 2.0, 0)), 0.35, 6.0, 0.6).outputs['Fac']
    pm = b.maprange(pn, 0.6 - puddle * 0.1, 0.63 - puddle * 0.1)
    dirt = b.noise(P, 2.0, 8.0, 0.65).outputs['Fac']
    col = b.mix(b.madd(tid, 0.5, 0.25), tuple(c * 0.75 for c in base), tuple(c * 1.25 for c in base))
    col = b.mix(b.maprange(dirt, 0.5, 0.8, 0.0, 0.6), col, (0.02, 0.019, 0.018))
    col = b.mix(b.math('MAXIMUM', grout, pm), col, (0.012, 0.012, 0.012))
    b.link(col, bsdf.inputs['Base Color'])
    b.link(b.mixf(pm, b.madd(dirt, 0.25, 0.4), 0.1), bsdf.inputs['Roughness'])
    b.link(b.math('MAXIMUM', pm, 0.35), bsdf.inputs['Coat Weight'])
    b.link(b.mixf(pm, 0.18, 0.015), bsdf.inputs['Coat Roughness'])
    cb = b.new('ShaderNodeBump', inputs={'Strength': 0.2, 'Distance': 0.004, 'Height': b.mul(_ripples(b, P, 3.0, 60.0, 1.0), pm)})
    b.link(cb.outputs['Normal'], bsdf.inputs['Coat Normal'])
    bb = b.new('ShaderNodeBump', inputs={'Strength': 0.5, 'Distance': 0.004, 'Height': b.add(b.mul(grout, -1.0), b.mul(dirt, 0.2))})
    b.link(bb.outputs['Normal'], bsdf.inputs['Normal'])
    _meta(m, base, 0.0, 0.4)
    return _done(m, b)


def road_paint(name, color=(0.75, 0.74, 0.7), wear=0.5):
    """磨损路面漆：噪声剥落露出沥青 + 湿润清漆层。"""
    m, b, bsdf = _new(name)
    P = b.texcoord().outputs['Object']
    n = b.noise(P, 3.0, 8.0, 0.65).outputs['Fac']
    wm = b.maprange(n, 0.62 - wear * 0.15, 0.68 - wear * 0.15)
    b.link(b.mix(wm, color, (0.02, 0.02, 0.022)), bsdf.inputs['Base Color'])
    b.link(b.mixf(wm, 0.45, 0.3), bsdf.inputs['Roughness'])
    bsdf.inputs['Coat Weight'].default_value = 0.7
    bsdf.inputs['Coat Roughness'].default_value = 0.04
    bp = b.new('ShaderNodeBump', inputs={'Strength': 0.3, 'Distance': 0.002, 'Height': b.mul(wm, -1.0)})
    b.link(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _meta(m, color, 0.0, 0.4)
    return _done(m, b)


def neon(name, color, strength=30.0, broken=0.0, cell=0.5, axis=0, seed=0.0, flicker=0.25):
    """霓虹灯管：玻璃管体 + 发光；按物体坐标分段随机“坏灯”（几乎熄灭）与亮度起伏。"""
    m, b, bsdf = _new(name)
    P = b.texcoord().outputs['Object']
    c = b.sep(P)[axis]
    r = b.white(b.comb(b.math('FLOOR', b.math('DIVIDE', c, cell)), seed, 0.0)).outputs['Value']
    dead = b.math('LESS_THAN', r, broken)
    fl = b.maprange(b.noise(P, 2.0, 2.0, 0.5).outputs['Fac'], 0.3, 0.7, 1.0 - flicker, 1.0 + flicker * 0.5)
    k = b.mixf(dead, fl, 0.03)
    b.set(bsdf.inputs['Base Color'], tuple(0.25 + 0.3 * v for v in color))
    bsdf.inputs['Roughness'].default_value = 0.12
    bsdf.inputs['Coat Weight'].default_value = 1.0
    bsdf.inputs['Coat Roughness'].default_value = 0.03
    b.set(bsdf.inputs['Emission Color'], color)
    b.link(b.mul(k, strength), bsdf.inputs['Emission Strength'])
    _meta(m, tuple(v * 0.3 for v in color), 0.0, 0.15, color, strength)
    return _done(m, b)


def hologram(name, c1, c2, strength=3.0, scan=90.0, axis=2, seed=0.0, content=None, span=(0.0, 10.0)):
    """全息：Add Shader（Transparent + Emission）。扫描线 + 噪声闪烁条带 + 随机故障亮线 + 双色渐变；
    content(b, P) 返回 0..1 的图案遮罩（广告内容）。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    b = NB(nt)
    P = b.texcoord().outputs['Object']
    t = b.sep(P)[axis]
    sl = b.math('POWER', b.madd(b.math('SINE', b.mul(t, scan)), 0.5, 0.5), 2.0)
    band = b.maprange(b.noise(b.comb(seed, seed, b.mul(t, 0.7)), 1.3, 2.0, 0.5).outputs['Fac'], 0.3, 0.7, 0.35, 1.3)
    gl = b.math('GREATER_THAN', b.white(b.comb(b.math('FLOOR', b.mul(t, 5.0)), seed, 1.0)).outputs['Value'], 0.9)
    col = b.mix(b.maprange(t, span[0], span[1]), c1, c2)
    k = b.add(b.mul(b.madd(sl, 0.7, 0.3), band), b.mul(gl, 0.9))
    if content is not None:
        k = b.mul(k, content(b, P))
    em = b.new('ShaderNodeEmission', inputs={'Color': col, 'Strength': b.mul(k, strength)})
    tr = b.new('ShaderNodeBsdfTransparent')
    add = b.new('ShaderNodeAddShader')
    b.link(tr.outputs[0], add.inputs[0])
    b.link(em.outputs[0], add.inputs[1])
    out = b.new('ShaderNodeOutputMaterial')
    b.link(add.outputs[0], out.inputs['Surface'])
    _meta(m, c1, 0.0, 0.5, c1, strength * 0.5)
    _es(m, 'NONE')
    auto_layout(nt)
    return m


def holo_emblem(cx, cz, R):
    """全息广告内容（局部 XZ 平面）：同心环徽标 + 扇形分段 + 文字条 + 边框。"""
    def fn(b, P):
        x, y, z = b.sep(P)
        dx, dz = b.add(x, -cx), b.add(z, -cz)
        r = b.vmath('LENGTH', b.comb(dx, dz, 0.0))
        ring = b.math('MAXIMUM', b.maprange(b.math('ABSOLUTE', b.add(r, -R)), R * 0.06, R * 0.03),
                      b.maprange(b.math('ABSOLUTE', b.add(r, -R * 0.62)), R * 0.03, R * 0.012))
        ang = b.math('ARCTAN2', dz, dx)
        seg = b.mul(b.math('GREATER_THAN', b.math('SINE', b.mul(ang, 6.0)), 0.2),
                    b.mul(b.maprange(r, R * 0.7, R * 0.74), b.maprange(r, R * 0.9, R * 0.86)))
        core = b.maprange(r, R * 0.32, R * 0.28)
        bars = b.mul(b.maprange(b.math('ABSOLUTE', b.add(b.math('FRACT', b.mul(z, 2.2)), -0.5)), 0.32, 0.26),
                     b.mul(b.maprange(z, cz - R * 2.6, cz - R * 2.5), b.maprange(z, cz - R * 1.3, cz - R * 1.4)))
        bars = b.mul(bars, b.math('LESS_THAN', b.white(b.math('FLOOR', b.mul(z, 2.2))).outputs['Value'],
                                  b.maprange(b.math('ABSOLUTE', dx), 0.0, R * 1.2, 1.0, 0.0)))
        fill = b.mul(b.maprange(r, R * 1.05, R * 0.95), 0.12)
        return b.math('MAXIMUM', b.math('MAXIMUM', b.math('MAXIMUM', ring, seg), b.math('MAXIMUM', core, bars)), fill)
    return fn

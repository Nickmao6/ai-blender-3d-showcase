# spacekit.materials2 — 太阳能电池 / 舷窗 / 喷管热色 / 岩石 / 玻璃
import math
from .materials import _new, _meta, _done, box_uv


def solar_cells(name, cell=0.14, gap=0.006, base=(0.012, 0.022, 0.07), line=(0.75, 0.76, 0.78), film=320.0):
    """太阳能电池阵：电池片网格 + 汇流条 + 单片色差 + 减反膜薄膜干涉 + 清漆。"""
    m, b, bsdf = _new(name)
    tc = b.texcoord()
    u, v = box_uv(b, tc.outputs['Object'], tc.outputs['Normal'])
    cu, cv = b.math('DIVIDE', u, cell), b.math('DIVIDE', v, cell * 1.0)

    def dist_line(t):  # 到最近整数网格线的距离（单位：电池片）
        return b.math('ABSOLUTE', b.add(b.math('FRACT', t), -0.5))
    grid = b.math('MAXIMUM', dist_line(cu), dist_line(cv))
    gap_m = b.maprange(grid, 0.5 - gap / cell * 1.2, 0.5 - gap / cell * 0.6, 0.0, 1.0)
    bus = b.math('ABSOLUTE', b.add(b.math('FRACT', b.mul(cu, 3.0)), -0.5))
    bus_m = b.maprange(bus, 0.485, 0.495, 0.0, 1.0)
    finger = b.math('ABSOLUTE', b.add(b.math('FRACT', b.mul(cv, 28.0)), -0.5))
    fin_m = b.mul(b.maprange(finger, 0.47, 0.49, 0.0, 1.0), 0.35)
    cell_id = b.white(b.comb(b.math('FLOOR', cu), b.math('FLOOR', cv), 0.0)).outputs['Value']
    k = b.madd(cell_id, 0.5, 0.75)                       # 单片亮度差 ±25%
    tint = b.mix(1.0, base, b.comb(k, k, b.madd(cell_id, 0.3, 0.85)), 'MULTIPLY')
    lines = b.math('MAXIMUM', b.math('MAXIMUM', gap_m, bus_m), fin_m)
    col = b.mix(lines, tint, line)
    b.link(col, bsdf.inputs['Base Color'])
    b.link(b.mul(lines, 0.9), bsdf.inputs['Metallic'])
    b.link(b.madd(lines, 0.2, 0.12), bsdf.inputs['Roughness'])
    bsdf.inputs['Coat Weight'].default_value = 0.8
    bsdf.inputs['Coat Roughness'].default_value = 0.04
    bsdf.inputs['Thin Film Thickness'].default_value = film
    bsdf.inputs['Thin Film IOR'].default_value = 2.0
    bp = b.new('ShaderNodeBump', inputs={'Strength': 0.3, 'Distance': 0.002, 'Height': b.mul(lines, -1.0)})
    b.link(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _meta(m, base, 0.2, 0.15)
    return _done(m, b)


def window(name, glow=(1.0, 0.72, 0.42), strength=4.0, lit=0.75, cell=1.0):
    """舷窗：深色高反射玻璃 + 内部暖光（按位置随机明暗）。"""
    m, b, bsdf = _new(name)
    P = b.texcoord().outputs['Object']
    rid = b.white(b.vmath('FLOOR', b.vmath('SCALE', P, scale=1.0 / cell))).outputs['Value']
    on = b.math('LESS_THAN', rid, lit)
    k = b.mul(on, b.madd(rid, 0.8, 0.4))
    b.set(bsdf.inputs['Base Color'], (0.01, 0.012, 0.015))
    bsdf.inputs['Roughness'].default_value = 0.03
    bsdf.inputs['Coat Weight'].default_value = 1.0
    bsdf.inputs['Coat Roughness'].default_value = 0.01
    b.set(bsdf.inputs['Emission Color'], glow)
    b.link(b.mul(k, strength), bsdf.inputs['Emission Strength'])
    _meta(m, (0.02, 0.02, 0.025), 0.0, 0.05, glow, strength)
    return _done(m, b)


def nozzle(name, axis=2, t0=0.0, t1=1.0, tubes=220, base=(0.34, 0.33, 0.32), heat=1.0):
    """喷管：沿轴向热回火色（钢灰→草黄→青铜→蓝紫）+ 再生冷却管纹理凹凸。"""
    m, b, bsdf = _new(name)
    P = b.texcoord().outputs['Object']
    c = b.sep(P)
    t = b.maprange(c[axis], t0, t1, 0.0, 1.0)
    n = b.noise(P, 6.0, 6.0, 0.55).outputs['Fac']
    tt = b.add(t, b.mul(b.add(n, -0.5), 0.12))
    ramp = b.ramp(tt, [(0.0, (0.16, 0.13, 0.30)), (0.18, (0.42, 0.24, 0.17)), (0.35, (0.72, 0.52, 0.28)),
                       (0.55, base), (1.0, tuple(x * 0.8 for x in base))])
    col = b.mix(heat, base, ramp)
    a, bb = [c[i] for i in range(3) if i != axis]
    ang = b.math('ARCTAN2', bb, a)
    tube = b.math('ABSOLUTE', b.math('SINE', b.mul(ang, tubes / 2.0)))
    b.link(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 1.0
    b.link(b.madd(n, 0.18, 0.26), bsdf.inputs['Roughness'])
    bsdf.inputs['Anisotropic'].default_value = 0.4
    h = b.add(b.math('POWER', tube, 0.5), b.mul(n, 0.2))
    bp = b.new('ShaderNodeBump', inputs={'Strength': 0.6, 'Distance': 0.004, 'Height': h})
    b.link(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _meta(m, base, 1.0, 0.3)
    return _done(m, b)


def engine_glow(name, axis=2, t0=0.0, t1=1.0, hot=(0.55, 0.75, 1.0), warm=(1.0, 0.45, 0.15), strength=25.0):
    """喷管内壁炽热发光：喉部高亮，向出口衰减。"""
    m, b, bsdf = _new(name)
    P = b.texcoord().outputs['Object']
    t = b.maprange(b.sep(P)[axis], t0, t1, 0.0, 1.0)
    col = b.ramp(t, [(0.0, (1.0, 1.0, 1.0)), (0.15, hot), (0.6, warm), (1.0, (0.3, 0.05, 0.02))])
    k = b.math('POWER', b.math('SUBTRACT', 1.05, t), 2.2)
    b.set(bsdf.inputs['Base Color'], (0.05, 0.05, 0.05))
    b.link(col, bsdf.inputs['Emission Color'])
    b.link(b.mul(k, strength), bsdf.inputs['Emission Strength'])
    bsdf.inputs['Metallic'].default_value = 1.0
    bsdf.inputs['Roughness'].default_value = 0.35
    _meta(m, (0.1, 0.1, 0.1), 1.0, 0.35, hot, strength)
    return _done(m, b)


def rock(name, base=(0.085, 0.078, 0.07), alt=(0.16, 0.14, 0.12), rough=0.9, scale=1.0, metal_flecks=0.0, seed=0.0):
    """小行星/岩石：多层色差 + 凹坑尘土 + 微凹凸 + 可选金属颗粒。"""
    m, b, bsdf = _new(name)
    P = b.vmath('ADD', b.texcoord().outputs['Object'], (seed * 3.1, seed * 1.7, seed * 2.3))
    n1 = b.noise(P, 1.2 * scale, 10.0, 0.62, dist=0.4).outputs['Fac']
    n2 = b.noise(P, 9.0 * scale, 8.0, 0.65).outputs['Fac']
    vor = b.voronoi(P, 4.0 * scale, 'F1', rand=1.0)
    col = b.mix(b.maprange(n1, 0.35, 0.7), base, alt)
    col = b.mix(b.mul(b.maprange(n2, 0.4, 0.8), 0.5), col, tuple(c * 0.55 for c in base))
    ao = b.new('ShaderNodeAmbientOcclusion', samples=4, only_local=True, inputs={'Distance': 0.6 / scale})
    col = b.mix(b.mul(b.math('SUBTRACT', 1.0, ao.outputs['AO']), 0.6), col, (0.2, 0.18, 0.16))
    rgh = b.madd(n2, 0.12, rough - 0.06)
    met = 0.0
    if metal_flecks > 0:
        fl = b.math('GREATER_THAN', b.noise(P, 60.0 * scale, 2.0, 0.5).outputs['Fac'], 1.0 - metal_flecks * 0.3)
        col = b.mix(fl, col, (0.55, 0.5, 0.45))
        rgh = b.mixf(fl, rgh, 0.3)
        met = fl
    b.link(col, bsdf.inputs['Base Color'])
    b.link(rgh, bsdf.inputs['Roughness'])
    b.set(bsdf.inputs['Metallic'], met)
    h = b.add(b.mul(n2, 0.5), b.mul(b.math('POWER', vor.outputs['Distance'], 0.5), 0.4))
    bp = b.new('ShaderNodeBump', inputs={'Strength': 0.7, 'Distance': 0.02 / scale, 'Height': h})
    b.link(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _meta(m, base, 0.0, rough)
    return _done(m, b)


def glass(name, tint=(0.9, 0.95, 1.0), rough=0.02, ior=1.5):
    m, b, bsdf = _new(name)
    b.set(bsdf.inputs['Base Color'], tint)
    bsdf.inputs['Transmission Weight'].default_value = 1.0
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['IOR'].default_value = ior
    _meta(m, tint, 0.0, rough)
    return _done(m, b)

# 05 未来城市夜景 · 场景专用材质（三）：LED 广告屏 / 锈蚀金属 / 店面橱窗 / 雨丝 / 体积雾 / 井口蒸汽
import bpy, math
from spacekit.nodes import NB, auto_layout
from spacekit.materials import _new, _meta, _done, box_uv
from scene_lib import _es


def screen(name, c1, c2, c3, strength=5.0, pix=0.06, seed=0.0, plane='XZ'):
    """LED 广告屏：像素点阵（子像素间隙）+ 低频噪声色块 + 横向扫描带 + 文字条；深色反光面板。"""
    m, b, bsdf = _new(name)
    P = b.texcoord().outputs['Object']
    x, y, z = b.sep(P)
    u, v = (x, z) if plane == 'XZ' else (y, z)
    pu, pv = b.math('FRACT', b.math('DIVIDE', u, pix)), b.math('FRACT', b.math('DIVIDE', v, pix))
    dot = b.mul(b.maprange(b.math('ABSOLUTE', b.add(pu, -0.5)), 0.42, 0.3), b.maprange(b.math('ABSOLUTE', b.add(pv, -0.5)), 0.42, 0.3))
    qu, qv = b.mul(b.math('FLOOR', b.math('DIVIDE', u, pix)), pix), b.mul(b.math('FLOOR', b.math('DIVIDE', v, pix)), pix)
    n = b.noise(b.comb(qu, qv, seed), 0.35, 3.0, 0.5, dist=1.2).outputs['Fac']
    col = b.ramp(n, [(0.3, c1), (0.5, c2), (0.7, c3)])
    wave = b.madd(b.math('SINE', b.add(b.mul(qv, 1.3), b.mul(n, 6.0))), 0.25, 0.75)
    bars = b.math('GREATER_THAN', b.white(b.comb(b.math('FLOOR', b.mul(qv, 1.4)), seed, 0)).outputs['Value'], 0.72)
    bars = b.mul(bars, b.math('LESS_THAN', b.math('FRACT', b.mul(qu, 0.37)), 0.8))
    k = b.mul(dot, b.add(b.mul(wave, 0.8), b.mul(bars, 0.9)))
    b.set(bsdf.inputs['Base Color'], (0.01, 0.01, 0.012))
    bsdf.inputs['Roughness'].default_value = 0.18
    bsdf.inputs['Coat Weight'].default_value = 1.0
    bsdf.inputs['Coat Roughness'].default_value = 0.02
    b.link(col, bsdf.inputs['Emission Color'])
    b.link(b.mul(k, strength), bsdf.inputs['Emission Strength'])
    _meta(m, (0.02, 0.02, 0.02), 0.0, 0.2, c2, strength * 0.5)
    _es(m, 'NONE')
    return _done(m, b)


def grimy_metal(name, base=(0.28, 0.28, 0.3), metal=0.85, rough=0.38, rust=0.4, scale=1.0, streak=0.5, seed=0.0):
    """锈蚀金属：噪声锈斑（三色锈）+ 竖向水渍流痕（更湿更亮）+ 细划痕 + 锈斑凹凸。"""
    m, b, bsdf = _new(name)
    P = b.vmath('ADD', b.texcoord().outputs['Object'], (seed * 3.3, seed * 1.9, seed * 2.7))
    n1 = b.noise(P, 2.2 * scale, 8.0, 0.62, dist=0.6).outputs['Fac']
    n2 = b.noise(P, 9.0 * scale, 6.0, 0.6).outputs['Fac']
    rm = b.maprange(n1, 0.66 - rust * 0.2, 0.7 - rust * 0.2)
    rc = b.ramp(n2, [(0.3, (0.09, 0.03, 0.012)), (0.55, (0.26, 0.09, 0.03)), (0.8, (0.42, 0.19, 0.07))])
    st = b.maprange(b.noise(b.vmath('MULTIPLY', P, (4.0, 4.0, 0.25)), 3.0 * scale, 5.0, 0.6).outputs['Fac'], 0.5, 0.75)
    st = b.mul(st, streak)
    scr = b.voronoi(b.vmath('MULTIPLY', P, (1.0, 1.0, 12.0)), 6.0 * scale, 'DISTANCE_TO_EDGE').outputs['Distance']
    sm = b.mul(b.maprange(scr, 0.02, 0.0), b.maprange(n2, 0.4, 0.6))
    col = b.mix(sm, base, tuple(min(1.0, c * 1.8) for c in base))
    col = b.mix(rm, col, rc)
    col = b.mix(b.mul(st, 0.6), col, tuple(c * 0.4 for c in base))
    b.link(col, bsdf.inputs['Base Color'])
    b.link(b.mixf(rm, metal, 0.0), bsdf.inputs['Metallic'])
    b.link(b.math('MAXIMUM', b.add(b.mixf(rm, rough, 0.85), b.mul(st, -0.25)), 0.08), bsdf.inputs['Roughness'])
    bp = b.new('ShaderNodeBump', inputs={'Strength': 0.4, 'Distance': 0.004, 'Height': b.add(b.mul(rm, b.mul(n2, 1.5)), b.mul(sm, -0.5))})
    b.link(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _meta(m, base, metal, rough)
    return _done(m, b)


def shopfront(name, cell=2.4, strength=3.0, pal=((1.0, 0.75, 0.45), (0.6, 0.85, 1.0), (1.0, 0.5, 0.8)), seed=0.0):
    """店面橱窗：深色玻璃 + 室内灯光（每格随机色/亮度，上亮下暗的室内渐变 + 货架剪影条纹）。"""
    m, b, bsdf = _new(name)
    tc = b.texcoord()
    P, N = tc.outputs['Object'], tc.outputs['Normal']
    u, v = box_uv(b, P, N)
    z = b.sep(P)[2]
    rnd = b.new('ShaderNodeObjectInfo').outputs['Random']
    wn = b.white(b.comb(b.math('FLOOR', b.math('DIVIDE', u, cell)), b.mul(rnd, 50.0), seed))
    r1 = wn.outputs['Value']
    r2 = b.sep(wn.outputs['Color'])[0]
    col = b.ramp(r2, [(0.0, pal[0]), (0.55, pal[1]), (0.85, pal[2])], 'CONSTANT')
    grad = b.maprange(z, 0.2, 3.2, 0.35, 1.0)
    shelf = b.madd(b.math('GREATER_THAN', b.math('FRACT', b.mul(z, 2.2)), 0.82), -0.6, 1.0)
    shelf = b.mixf(b.math('LESS_THAN', z, 2.0), 1.0, shelf)
    k = b.mul(b.mul(grad, shelf), b.mul(b.math('GREATER_THAN', r1, 0.18), b.madd(r1, 0.6, 0.4)))
    b.set(bsdf.inputs['Base Color'], (0.01, 0.01, 0.012))
    bsdf.inputs['Roughness'].default_value = 0.04
    bsdf.inputs['Coat Weight'].default_value = 1.0
    bsdf.inputs['Coat Roughness'].default_value = 0.02
    b.link(col, bsdf.inputs['Emission Color'])
    b.link(b.mul(k, strength), bsdf.inputs['Emission Strength'])
    _meta(m, (0.02, 0.02, 0.02), 0.0, 0.05, pal[0], strength)
    _es(m, 'NONE')
    return _done(m, b)


def rain_mat(name, tint=(0.75, 0.82, 0.9), opacity=0.4, glow=0.012):
    """雨丝：UV 两端渐隐的细长条；Mix(Transparent, 透射+高光水面) 被霓虹照亮，极弱自发光保证雾中可读。"""
    m, b, bsdf = _new(name)
    uv = b.new('ShaderNodeUVMap')
    u, v, _ = b.sep(uv.outputs['UV'])
    mask = b.mul(b.math('SINE', b.mul(u, math.pi)), b.math('POWER', b.math('SINE', b.mul(v, math.pi)), 0.6))
    b.set(bsdf.inputs['Base Color'], tint)
    bsdf.inputs['Roughness'].default_value = 0.08
    bsdf.inputs['IOR'].default_value = 1.33
    bsdf.inputs['Transmission Weight'].default_value = 1.0
    b.set(bsdf.inputs['Emission Color'], tint)
    bsdf.inputs['Emission Strength'].default_value = glow
    out = [n for n in b.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    tr = b.new('ShaderNodeBsdfTransparent')
    mx = b.mixsh(b.mul(mask, opacity), tr.outputs[0], bsdf.outputs[0])
    b.link(mx, out.inputs['Surface'])
    _meta(m, tint, 0.0, 0.08)
    _es(m, 'NONE')
    return _done(m, b)


def fog_mat(name, color=(0.62, 0.66, 0.78), density=0.01, aniso=0.35):
    """均匀体积雾（Homogeneous：Cycles 解析采样，无需步进，渲染开销低）。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    b = NB(nt)
    pv = b.new('ShaderNodeVolumePrincipled', inputs={'Color': color, 'Density': density, 'Anisotropy': aniso})
    out = b.new('ShaderNodeOutputMaterial')
    b.link(pv.outputs[0], out.inputs['Volume'])
    m.cycles.homogeneous_volume = True
    _meta(m, color, 0.0, 1.0)
    auto_layout(nt)
    return m


def steam_mat(name, density=1.2, scale=1.4, seed=0.0, color=(0.85, 0.86, 0.9)):
    """井口蒸汽：Generated 坐标 → 向上扩散的羽流（半径随高度变宽）× 竖向拉伸噪声 × 高度衰减。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    b = NB(nt)
    tc = b.texcoord()
    gx, gy, gz = b.sep(tc.outputs['Generated'])
    r = b.mul(b.vmath('LENGTH', b.comb(b.add(gx, -0.5), b.add(gy, -0.5), 0.0)), 2.0)
    rad = b.maprange(b.math('DIVIDE', r, b.madd(gz, 0.7, 0.3)), 1.0, 0.25, 0.0, 1.0, 'SMOOTHSTEP')
    hf = b.mul(b.math('POWER', b.math('SUBTRACT', 1.0, gz), 1.6), b.maprange(gz, 0.0, 0.06))
    P = b.vmath('ADD', b.vmath('MULTIPLY', tc.outputs['Object'], (1.0, 1.0, 0.45)), (seed, seed * 1.3, seed * 0.7))
    n = b.maprange(b.noise(P, scale, 6.0, 0.62, dist=0.8).outputs['Fac'], 0.38, 0.75)
    d = b.mul(b.mul(b.mul(rad, hf), n), density)
    pv = b.new('ShaderNodeVolumePrincipled', inputs={'Color': color, 'Density': d, 'Anisotropy': 0.45})
    out = b.new('ShaderNodeOutputMaterial')
    b.link(pv.outputs[0], out.inputs['Volume'])
    _meta(m, color, 0.0, 1.0)
    auto_layout(nt)
    return m

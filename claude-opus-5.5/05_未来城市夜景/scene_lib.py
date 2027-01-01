# 05 未来城市夜景 · 场景专用材质（一）：城市夜空世界 / 程序化立面窗灯 / 湿沥青积水 / 人行道砖 / 路面标线
# 全部为 Principled BSDF + 程序化节点；每个材质调用 _meta() 供 glb 导出为 PBR 常量。
import bpy, math
from spacekit.nodes import NB, auto_layout
from spacekit.materials import _new, _meta, _done, box_uv


def _es(m, mode):
    try:
        m.cycles.emission_sampling = mode
    except Exception:
        pass


def city_world(zenith=(0.0025, 0.003, 0.008), mid=(0.012, 0.008, 0.02), horizon=(0.09, 0.035, 0.05),
               glow=(0.16, 0.06, 0.08), cloud=0.9, strength=1.0, seed=3.0):
    """雨夜城市天空：天顶深蓝紫 → 地平线光污染（洋红/橙）；低云层被城市灯光从下方照亮。"""
    w = bpy.data.worlds.new("City_NightSky")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    b = NB(nt)
    D = b.vmath('NORMALIZE', b.texcoord().outputs['Generated'])
    x, y, z = b.sep(D)
    zc = b.add(b.math('MAXIMUM', z, 0.015), 0.08)
    q = b.comb(b.math('DIVIDE', x, zc), b.math('DIVIDE', y, zc), seed)
    c1 = b.noise(q, 0.7, 10.0, 0.62, dist=0.7).outputs['Fac']
    c2 = b.noise(q, 3.0, 6.0, 0.6).outputs['Fac']
    cl = b.maprange(b.add(c1, b.mul(c2, 0.3)), 0.5, 1.05)
    h = b.maprange(z, -0.02, 0.6, 0.0, 1.0, 'SMOOTHSTEP')
    grad = b.ramp(h, [(0.0, horizon), (0.22, mid), (1.0, zenith)])
    lit = b.mul(b.mul(cl, cloud), b.maprange(z, 0.0, 0.8, 1.0, 0.15))
    col = b.mix(lit, grad, glow)
    col = b.mix(b.maprange(z, -0.06, 0.0), (0.008, 0.006, 0.01), col)
    bg = b.new('ShaderNodeBackground', inputs={'Color': col, 'Strength': strength})
    out = b.new('ShaderNodeOutputWorld')
    b.link(bg.outputs[0], out.inputs['Surface'])
    auto_layout(nt)
    return w


def facade(name, wall=(0.045, 0.047, 0.055), wall2=(0.085, 0.08, 0.08), lit=0.35, bay=1.8, floor_h=3.4,
           estr=3.5, pal=((1.0, 0.6, 0.28), (1.0, 0.8, 0.55), (0.5, 0.72, 1.0), (0.95, 0.3, 0.75)),
           win=(0.72, 0.6), ground=5.0, seed=0.0, metal=0.25, rough=0.62, streak=0.6, tile=0.0):
    """高楼立面：box 投影窗格（每扇窗随机亮灭 + 冷暖色 + 百叶窗条纹 + 楼层成片亮灯）+ 楼板/分缝 +
    雨水流痕（竖向拉伸噪声，流痕处更湿更亮）+ 微凹凸。物体坐标（米），立面窗随物体走。"""
    m, b, bsdf = _new(name)
    tc = b.texcoord()
    P, N = tc.outputs['Object'], tc.outputs['Normal']
    u, _v = box_uv(b, P, N)
    x, y, z = b.sep(P)
    nx, ny, nz = b.sep(N)
    side = b.math('LESS_THAN', b.math('ABSOLUTE', nz), 0.5)
    rnd = b.new('ShaderNodeObjectInfo').outputs['Random']
    cu, cv = b.math('DIVIDE', u, bay), b.math('DIVIDE', z, floor_h)
    fu, fv = b.math('FRACT', cu), b.math('FRACT', cv)
    du, dv = b.math('ABSOLUTE', b.add(fu, -0.5)), b.math('ABSOLUTE', b.add(fv, -0.54))
    mu = b.maprange(du, win[0] / 2, win[0] / 2 - 0.012)
    mv = b.maprange(dv, win[1] / 2, win[1] / 2 - 0.012)
    wm = b.mul(b.mul(mu, mv), b.mul(side, b.math('GREATER_THAN', z, ground)))
    fid = b.add(b.mul(nx, 3.1), b.add(b.mul(ny, 7.3), b.add(b.mul(rnd, 97.0), seed)))
    Fu, Fv = b.math('FLOOR', cu), b.math('FLOOR', cv)
    wn = b.white(b.comb(Fu, Fv, fid))
    r1 = wn.outputs['Value']
    r2, r3, r4 = b.sep(wn.outputs['Color'])
    zone = b.noise(b.comb(b.mul(Fu, 0.11), b.mul(Fv, 0.23), fid), 1.0, 2.0, 0.5).outputs['Fac']
    on = b.math('LESS_THAN', r1, b.mul(lit, b.maprange(zone, 0.3, 0.7, 0.25, 1.75)))
    colw = b.ramp(r2, [(0.0, pal[0]), (0.42, pal[1]), (0.72, pal[2]), (0.93, pal[3])], 'CONSTANT')
    blinds = b.mixf(b.math('GREATER_THAN', r3, 0.66), 1.0, b.madd(b.math('SINE', b.mul(fv, 150.0)), 0.35, 0.6))
    ceil = b.maprange(fv, 0.24, 0.84, 0.45, 1.0)                    # 室内吸顶灯：窗上沿更亮
    curt = b.mixf(b.mul(b.math('GREATER_THAN', r3, 0.4), b.math('LESS_THAN', r3, 0.66)), 1.0,
                  b.mixf(b.math('LESS_THAN', fu, b.madd(r4, 0.4, 0.3)), 1.0, 0.18))   # 半拉窗帘
    k = b.mul(b.mul(b.mul(on, b.madd(r4, 0.8, 0.2)), blinds), b.mul(ceil, curt))
    est = b.mul(b.mul(k, wm), estr)
    nn = b.noise(P, 0.3, 6.0, 0.6).outputs['Fac']
    wallc = b.mix(b.maprange(nn, 0.35, 0.7), wall, wall2)
    stk = b.noise(b.vmath('MULTIPLY', P, (2.2, 2.2, 0.09)), 3.0, 6.0, 0.62).outputs['Fac']
    sm = b.mul(b.maprange(stk, 0.48, 0.78), streak)
    wallc = b.mix(sm, wallc, (0.012, 0.012, 0.014))
    sv = b.math('ABSOLUTE', b.add(b.math('FRACT', b.add(cv, 0.5)), -0.5))
    su = b.math('ABSOLUTE', b.add(b.math('FRACT', b.add(b.mul(cu, 0.5), 0.5)), -0.5))
    seams = b.math('MAXIMUM', b.maprange(sv, 0.014, 0.005), b.maprange(su, 0.006, 0.002))
    if tile > 0:                                                     # 外墙面砖：细砖缝
        tu = b.math('ABSOLUTE', b.add(b.math('FRACT', b.math('DIVIDE', u, tile)), -0.5))
        tv = b.math('ABSOLUTE', b.add(b.math('FRACT', b.math('DIVIDE', z, tile * 0.5)), -0.5))
        seams = b.math('MAXIMUM', seams, b.mul(b.maprange(b.math('MAXIMUM', tu, tv), 0.44, 0.48), 0.6))
        tid = b.white(b.comb(b.math('FLOOR', b.math('DIVIDE', u, tile)), b.math('FLOOR', b.math('DIVIDE', z, tile * 0.5)), fid)).outputs['Value']
        wallc = b.mix(b.mul(tid, 0.35), wallc, tuple(c * 1.6 for c in wall2))
    wallc = b.mix(b.mul(seams, 0.75), wallc, (0.01, 0.01, 0.012))
    wrough = b.math('MAXIMUM', b.madd(sm, -0.4, rough), 0.12)
    base = b.mix(wm, wallc, (0.006, 0.007, 0.009))
    b.link(base, bsdf.inputs['Base Color'])
    b.link(b.mixf(wm, wrough, 0.04), bsdf.inputs['Roughness'])
    b.link(b.mixf(wm, metal, 0.0), bsdf.inputs['Metallic'])
    b.link(colw, bsdf.inputs['Emission Color'])
    b.link(est, bsdf.inputs['Emission Strength'])
    h = b.add(b.mul(seams, -1.0), b.add(b.mul(nn, 0.25), b.mul(wm, -0.6)))
    bp = b.new('ShaderNodeBump', inputs={'Strength': 0.35, 'Distance': 0.02, 'Height': h})
    b.link(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _meta(m, wall, metal, rough, pal[0], estr * lit * 0.3)
    _es(m, 'NONE')
    return _done(m, b)


def _ripples(b, P, scale, freq, amp):
    """雨滴涟漪：Voronoi 每格随机相位的同心环（2D）。"""
    vor = b.voronoi(P, scale, 'F1', dims='2D')
    d = vor.outputs['Distance']
    ph = b.sep(vor.outputs['Color'])[0]
    R = b.mul(ph, 0.42)
    ring = b.math('SINE', b.mul(b.math('SUBTRACT', d, R), freq))
    fade = b.mul(b.maprange(b.math('ABSOLUTE', b.math('SUBTRACT', d, R)), 0.0, 0.1, 1.0, 0.0),
                 b.math('SUBTRACT', 1.0, ph))
    return b.mul(b.mul(ring, fade), amp)


def wet_asphalt(name, puddle=0.5, pscale=0.16, seed=0.0, base=(0.032, 0.031, 0.033), hero=None):
    """湿沥青：骨料颗粒 + 裂缝 + 噪声遮罩积水坑（低粗糙度清漆层镜面反射霓虹）+ 雨滴涟漪法线（仅水层）。"""
    m, b, bsdf = _new(name)
    P = b.vmath('ADD', b.texcoord().outputs['Object'], (seed * 13.1, seed * 7.7, 0.0))
    pn = b.noise(b.vmath('MULTIPLY', P, (1.0, 0.55, 0.0)), pscale, 6.0, 0.58, dist=0.35).outputs['Fac']
    t = 0.6 - puddle * 0.12
    pm = b.maprange(pn, t, t + 0.025)
    if hero:                                                         # 指定位置的大积水坑（噪声边缘椭圆）
        cx, cy, rx, ry = hero
        x_, y_, _z = b.sep(P)
        dd = b.vmath('LENGTH', b.comb(b.math('DIVIDE', b.add(x_, -cx - seed * 13.1), rx), b.math('DIVIDE', b.add(y_, -cy - seed * 7.7), ry), 0.0))
        dd = b.add(dd, b.mul(b.add(b.noise(P, 0.9, 4.0, 0.6).outputs['Fac'], -0.5), 0.7))
        pm = b.math('MAXIMUM', pm, b.maprange(dd, 1.0, 0.92))
    damp = b.maprange(pn, t - 0.14, t)
    agg = b.white(b.vmath('FLOOR', b.vmath('SCALE', P, scale=120.0))).outputs['Value']
    var = b.noise(P, 0.6, 5.0, 0.6).outputs['Fac']
    crk = b.voronoi(P, 0.35, 'DISTANCE_TO_EDGE', dims='2D').outputs['Distance']
    crack = b.mul(b.maprange(crk, 0.012, 0.0), b.maprange(b.noise(P, 1.5, 3.0, 0.5).outputs['Fac'], 0.5, 0.6))
    col = b.mix(b.maprange(var, 0.3, 0.75), base, tuple(c * 1.7 for c in base))
    col = b.mix(b.mul(b.maprange(agg, 0.8, 1.0), 0.6), col, (0.09, 0.088, 0.085))
    col = b.mix(crack, col, (0.006, 0.006, 0.006))
    col = b.mix(b.maprange(damp, 0.0, 1.0, 0.0, 0.45), col, tuple(c * 0.4 for c in base))
    col = b.mix(pm, col, tuple(c * 0.22 for c in base))
    b.link(col, bsdf.inputs['Base Color'])
    b.link(b.mixf(pm, b.mixf(damp, b.madd(agg, 0.15, 0.62), 0.42), 0.12), bsdf.inputs['Roughness'])
    b.link(b.math('MAXIMUM', pm, b.mul(damp, 0.45)), bsdf.inputs['Coat Weight'])
    b.link(b.mixf(pm, 0.22, 0.012), bsdf.inputs['Coat Roughness'])
    h = b.add(_ripples(b, P, 2.6, 60.0, 1.0), _ripples(b, b.vmath('ADD', P, (3.3, 1.7, 0)), 5.1, 90.0, 0.6))
    cb = b.new('ShaderNodeBump', inputs={'Strength': 0.22, 'Distance': 0.004, 'Height': b.mul(h, pm)})
    b.link(cb.outputs['Normal'], bsdf.inputs['Coat Normal'])
    hb = b.add(b.mul(agg, 0.5), b.mul(crack, -2.0))
    bb = b.new('ShaderNodeBump', inputs={'Strength': b.mixf(pm, 0.35, 0.0), 'Distance': 0.003, 'Height': hb})
    b.link(bb.outputs['Normal'], bsdf.inputs['Normal'])
    _meta(m, base, 0.0, 0.35)
    return _done(m, b)

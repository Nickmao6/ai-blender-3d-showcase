# 03 民用航天维修平台（orbital service platform）· 场景专用材质 / 灯光 / 环境工具（只包装 spacekit，不修改 _shared）
# 部分函数（point / spot / put / cscale / cadd / vol_material / cone_mat）复制自 04_小行星采矿场/scene_lib.py、scene_fx.py
import bpy, math
from mathutils import Vector
from spacekit.nodes import NB, auto_layout
from spacekit.materials import _new, _meta, _done

TAU = math.tau


def cscale(b, col, k):
    """颜色 × 标量（可 >1，用于 HDR 发光）。"""
    return b.mix(1.0, col, b.comb(k, k, k), 'MULTIPLY', clamp=False)


def cadd(b, c1, c2):
    return b.mix(1.0, c1, c2, 'ADD', clamp=False)


def put(o, col):
    for c in list(o.users_collection):
        c.objects.unlink(o)
    col.objects.link(o)
    return o


def point(name, loc, power, color, radius=0.1, col=None):
    ld = bpy.data.lights.new(name, 'POINT')
    ld.energy, ld.color, ld.shadow_soft_size = power, color, radius
    o = bpy.data.objects.new(name, ld)
    (col or bpy.context.scene.collection).objects.link(o)
    o.location = loc
    return o


def spot(name, loc, target, power, color, angle=40.0, blend=0.35, radius=0.25, col=None):
    ld = bpy.data.lights.new(name, 'SPOT')
    ld.energy, ld.color, ld.shadow_soft_size = power, color, radius
    ld.spot_size, ld.spot_blend = math.radians(angle), blend
    o = bpy.data.objects.new(name, ld)
    (col or bpy.context.scene.collection).objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def blink(light, period=36, on=6, phase=0, peak=None):
    """信号灯闪烁：灯光能量关键帧（第 1 帧为点亮状态，静帧渲染可见；.blend 中播放即闪烁）。"""
    ld = light.data
    peak = peak or ld.energy
    for f0 in range(1 - phase, 241, period):
        for f, e in ((f0, peak), (f0 + on, peak), (f0 + on + 1, peak * 0.02), (f0 + period - 1, peak * 0.02)):
            if f >= 1:
                ld.energy = e
                ld.keyframe_insert("energy", frame=f)
    for fc in (ld.animation_data.action.fcurves if ld.animation_data and ld.animation_data.action else []):
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'
    ld.energy = peak


# ---------------------------------------------------------------- 地球：海洋 / 陆地 / 云层 / 晨昏线 / 夜面城市灯光 / 边缘大气散射
def earth_mat(name, sun, strength_city=3.0):
    """地球表面（对象坐标归一化到单位球取噪声，适配真实尺度 R=6371 km）。
    陆地：域扭曲 FBM 等值面海岸线 + 植被/荒漠色带；海洋：深蓝 + 近岸浅色 + 低粗糙度太阳耀斑；
    云层：扭曲噪声 + 高频卷云；夜面（几何法线 · 太阳方向 < 0）：陆地城市灯光簇；掠射角大气雾化与散射辉光。"""
    m, b, bsdf = _new(name)
    P = b.vmath('NORMALIZE', b.texcoord().outputs['Object'])
    N = b.new('ShaderNodeNewGeometry').outputs['Normal']
    warp = b.vmath('SUBTRACT', b.noise(P, 3.0, 4.0, 0.5).outputs['Color'], (0.5, 0.5, 0.5))
    Pd = b.vmath('ADD', P, b.vmath('SCALE', warp, scale=0.12))
    nl = b.noise(Pd, 2.4, 15.0, 0.6, lac=2.1).outputs['Fac']
    land = b.maprange(nl, 0.535, 0.548)
    shallow = b.maprange(nl, 0.47, 0.535)
    nv = b.noise(P, 11.0, 10.0, 0.62).outputs['Fac']
    nd = b.noise(P, 70.0, 8.0, 0.62).outputs['Fac']
    lc = b.ramp(b.add(nv, b.mul(b.add(nd, -0.5), 0.35)),
                [(0.3, (0.03, 0.055, 0.02)), (0.48, (0.07, 0.085, 0.035)), (0.6, (0.19, 0.15, 0.08)), (0.75, (0.33, 0.26, 0.16))])
    ocean = b.mix(b.math('POWER', shallow, 3.0), (0.004, 0.02, 0.055), (0.012, 0.075, 0.11))
    col = b.mix(land, ocean, lc)
    wc = b.vmath('SUBTRACT', b.noise(P, 5.0, 6.0, 0.55).outputs['Color'], (0.5, 0.5, 0.5))
    Pc = b.vmath('ADD', P, b.vmath('SCALE', wc, scale=0.22))
    c1 = b.noise(Pc, 6.0, 15.0, 0.62, dist=0.5).outputs['Fac']
    c2 = b.noise(Pc, 45.0, 10.0, 0.66).outputs['Fac']
    c3 = b.noise(b.vmath('MULTIPLY', Pc, (1.0, 1.0, 5.0)), 120.0, 6.0, 0.6).outputs['Fac']   # 拉丝卷云
    cl = b.maprange(b.add(c1, b.add(b.mul(b.add(c2, -0.5), 0.4), b.mul(b.add(c3, -0.5), 0.15))), 0.5, 0.67)
    col = b.mix(cl, col, (0.8, 0.82, 0.85))
    lw = b.new('ShaderNodeLayerWeight', inputs={'Blend': 0.5})
    graze = b.math('SUBTRACT', 1.0, lw.outputs['Facing'], clamp=True)
    haze = b.math('POWER', graze, 3.0)
    col = b.mix(b.mul(haze, 0.8), col, (0.22, 0.42, 0.85))
    rough = b.mixf(cl, b.mixf(land, 0.3, 0.85), 0.95)
    sd = b.vmath('DOT_PRODUCT', N, tuple(Vector(sun).normalized()))
    night = b.maprange(sd, 0.03, -0.16)
    day = b.maprange(sd, -0.12, 0.35)
    cn = b.noise(P, 420.0, 4.0, 0.7).outputs['Fac']
    reg = b.maprange(b.noise(P, 16.0, 4.0, 0.55).outputs['Fac'], 0.47, 0.62)
    city = b.mul(b.mul(b.maprange(cn, 0.6, 0.74), reg), b.mul(land, b.math('SUBTRACT', 1.0, b.mul(cl, 0.85))))
    emit = cscale(b, (1.0, 0.56, 0.22), b.mul(b.mul(city, night), strength_city))
    emit = cadd(b, emit, cscale(b, (0.3, 0.55, 1.0), b.mul(b.mul(haze, day), 0.35)))
    b.link(col, bsdf.inputs['Base Color'])
    b.link(rough, bsdf.inputs['Roughness'])
    b.link(emit, bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = 1.0
    bp = b.new('ShaderNodeBump', inputs={'Strength': 0.15, 'Distance': 1.0, 'Height': b.add(b.mul(cl, 0.6), b.mul(nd, 0.2))})
    b.link(bp.outputs['Normal'], bsdf.inputs['Normal'])
    m.cycles.emission_sampling = 'NONE'
    _meta(m, (0.05, 0.12, 0.25), 0.0, 0.6)
    return _done(m, b)


def limb_glow(world, R_km, alt_km, sun, scale_h=(9.0, 38.0), gain=(2.6, 0.55)):
    """在程序化 HDRI 的相机光线分支叠加地球大气边缘散射辉光（解析计算：视线到地心的最近距离 → 切点高度）。
    相机位于原点附近（相对地球尺度可忽略），地心在 (0,0,-(R+alt))；日面蓝白、晨昏线橙红、夜面消隐。"""
    nt = world.node_tree
    b = NB(nt)
    mix = [n for n in nt.nodes if n.type == 'MIX_SHADER'][0]
    bg_cam = mix.inputs[2].links[0].from_node
    src = bg_cam.inputs['Color'].links[0].from_socket
    D = b.vmath('NORMALIZE', b.texcoord().outputs['Generated'])
    C = (0.0, 0.0, -(R_km + alt_km))
    t = b.vmath('DOT_PRODUCT', D, C)
    Q = b.vmath('SUBTRACT', b.vmath('SCALE', D, scale=t), C)
    h = b.math('SUBTRACT', b.vmath('LENGTH', Q), R_km)
    front = b.math('GREATER_THAN', t, 0.0)
    above = b.maprange(h, -0.5, 0.5)
    g1 = b.math('EXPONENT', b.math('DIVIDE', b.math('MAXIMUM', h, 0.0), -scale_h[0]))
    g2 = b.math('EXPONENT', b.math('DIVIDE', b.math('MAXIMUM', h, 0.0), -scale_h[1]))
    s = b.vmath('DOT_PRODUCT', b.vmath('NORMALIZE', Q), tuple(Vector(sun).normalized()))
    day = b.maprange(s, -0.28, 0.15)
    tw = b.math('EXPONENT', b.mul(b.mul(b.add(s, 0.06), b.add(s, 0.06)), -90.0))
    c_low = b.mix(b.mul(tw, 0.8), (0.55, 0.78, 1.0), (1.0, 0.5, 0.22))
    c_hi = b.mix(b.mul(tw, 0.5), (0.06, 0.18, 0.75), (0.5, 0.18, 0.3))
    k1 = b.mul(b.mul(g1, gain[0]), b.mul(day, b.mul(front, above)))
    k2 = b.mul(b.mul(g2, gain[1]), b.mul(b.math('MAXIMUM', day, b.mul(tw, 0.6)), b.mul(front, above)))
    glow = cadd(b, cscale(b, c_low, k1), cscale(b, c_hi, k2))
    b.link(cadd(b, src, glow), bg_cam.inputs['Color'])
    auto_layout(nt)
    return world


# ---------------------------------------------------------------- 冰晶 / 体积
def ice_mat(name):
    """冰晶：透射 + 低粗糙度 + 微蓝色调 + 薄膜虹彩（在阳光下闪烁）。"""
    m, b, bsdf = _new(name)
    P = b.texcoord().outputs['Object']
    n = b.noise(P, 40.0, 3.0, 0.5).outputs['Fac']
    b.set(bsdf.inputs['Base Color'], (0.85, 0.93, 1.0))
    bsdf.inputs['Transmission Weight'].default_value = 0.85
    b.link(b.madd(n, 0.12, 0.04), bsdf.inputs['Roughness'])
    bsdf.inputs['IOR'].default_value = 1.31
    bsdf.inputs['Thin Film Thickness'].default_value = 380.0
    bsdf.inputs['Thin Film IOR'].default_value = 1.33
    bp = b.new('ShaderNodeBump', inputs={'Strength': 0.3, 'Distance': 0.002, 'Height': n})
    b.link(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _meta(m, (0.85, 0.93, 1.0), 0.0, 0.08)
    return _done(m, b)


def vol_material(name, color=(0.8, 0.85, 0.9), density=0.02, scale=0.3, aniso=0.55, falloff='sphere',
                 emit=None, emit_strength=0.0, step=0.5, contrast=(0.4, 0.72)):
    """有界体积（04 同款）：Principled Volume，密度 = 噪声 × 边界衰减（Generated 坐标 → -1..1 域）。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    b = NB(nt)
    out = b.new('ShaderNodeOutputMaterial')
    G = b.texcoord().outputs['Generated']
    Pw = b.texcoord().outputs['Object']
    c = b.vmath('SUBTRACT', b.vmath('MULTIPLY', G, (2.0, 2.0, 2.0)), (1.0, 1.0, 1.0))
    if falloff == 'sphere':
        f = b.maprange(b.vmath('LENGTH', c), 1.0, 0.25)
    elif falloff == 'plume':                               # 沿局部 +Z 喷出的羽流：近喷口浓、向外扩散变淡
        x, y, z = b.sep(c)
        zz = b.mul(b.add(z, 1.0), 0.5)
        r = b.math('DIVIDE', b.math('SQRT', b.add(b.mul(x, x), b.mul(y, y))), b.madd(zz, 0.8, 0.2))
        f = b.mul(b.math('EXPONENT', b.mul(b.mul(r, r), -3.0)), b.mul(b.maprange(zz, 1.0, 0.3), b.maprange(zz, 0.0, 0.05)))
    else:
        x, y, z = b.sep(b.vmath('ABSOLUTE', c))
        f = b.mul(b.mul(b.maprange(x, 1.0, 0.55), b.maprange(y, 1.0, 0.55)), b.maprange(z, 1.0, 0.55))
    n = b.noise(Pw, scale, 4.0, 0.6, dist=0.6).outputs['Fac']
    nn = b.noise(Pw, scale * 4.0, 2.0, 0.5).outputs['Fac']
    dens = b.mul(b.mul(f, b.maprange(n, contrast[0], contrast[1])), b.madd(nn, 0.8, 0.6))
    pv = b.new('ShaderNodeVolumePrincipled', inputs={'Color': color, 'Anisotropy': aniso})
    b.link(b.mul(dens, density), pv.inputs['Density'])
    if emit is not None:
        pv.inputs['Emission Color'].default_value = tuple(emit) + (1.0,)
        b.link(b.mul(dens, emit_strength), pv.inputs['Emission Strength'])
    b.link(pv.outputs[0], out.inputs['Volume'])
    m.cycles.volume_step_rate = step
    auto_layout(nt)
    return m


def cone_mat(name, color=(1.0, 0.9, 0.75), strength=0.06, step=0.5, noise_scale=0.6):
    """光柱 / 推进器羽流：单位锥体（顶点在原点，沿 +Z 长 1，底半径 1，物体缩放为实际尺寸）内的发光体积。
    强度 = 径向高斯 × 沿程衰减 × 世界坐标噪声（模拟排气/冰晶薄雾对光的散射亮度），无散射计算、开销低。"""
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
    along = b.mul(b.math('POWER', b.math('SUBTRACT', 1.0, z, clamp=True), 1.5), b.maprange(z, 0.0, 0.05))
    W = b.new('ShaderNodeNewGeometry').outputs['Position']
    dust = b.maprange(b.noise(W, noise_scale, 3.0, 0.6, dist=0.5).outputs['Fac'], 0.3, 0.75, 0.25, 1.0)
    em = b.new('ShaderNodeEmission', inputs={'Color': color})
    b.link(b.mul(b.mul(b.mul(radial, along), dust), strength), em.inputs['Strength'])
    b.link(em.outputs[0], out.inputs['Volume'])
    m.cycles.volume_step_rate = step
    auto_layout(nt)
    return m

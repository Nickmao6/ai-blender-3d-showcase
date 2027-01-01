# 02_行星系统 材质：气态巨行星（带状云 + 涡旋 + 风暴眼 + 极区 + 菲涅尔边缘光）、行星环、大气/尘埃体积、冰质/火山卫星、冰岩碎块
import bpy
from mathutils import Vector
from spacekit.nodes import NB, auto_layout
from spacekit.materials import _new, _meta

# 原创配色“琥珀-青玉”：奶油色亮带 / 琥珀与锈褐暗带 / 少量青绿带，两极转为灰青色
BANDS = [(0.00, (0.20, 0.30, 0.34)), (0.07, (0.27, 0.37, 0.39)), (0.13, (0.43, 0.44, 0.37)), (0.18, (0.62, 0.52, 0.37)),
         (0.22, (0.46, 0.25, 0.11)), (0.26, (0.72, 0.63, 0.48)), (0.30, (0.6, 0.36, 0.16)), (0.35, (0.82, 0.75, 0.60)),
         (0.39, (0.26, 0.47, 0.42)), (0.43, (0.75, 0.68, 0.53)), (0.47, (0.66, 0.4, 0.18)), (0.50, (0.88, 0.81, 0.66)),
         (0.53, (0.7, 0.44, 0.2)), (0.57, (0.79, 0.70, 0.54)), (0.61, (0.52, 0.29, 0.13)), (0.65, (0.71, 0.64, 0.50)),
         (0.69, (0.25, 0.46, 0.42)), (0.73, (0.67, 0.58, 0.44)), (0.78, (0.56, 0.36, 0.19)), (0.84, (0.52, 0.52, 0.46)),
         (0.90, (0.33, 0.42, 0.44)), (1.00, (0.21, 0.31, 0.35))]


def _out(b):
    return [n for n in b.nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]


def planet(name, R, sun_dir, storm, vortices):
    m, b, bsdf = _new(name)
    P = b.vmath('SCALE', b.texcoord().outputs['Object'], scale=1.0 / R)

    def swirl(Pin, c, rad, twist, stretch=1.8):
        c = Vector(c).normalized()
        d = b.vmath('LENGTH', b.vmath('MULTIPLY', b.vmath('SUBTRACT', Pin, tuple(c)), (1.0, 1.0, stretch)))
        q = b.math('DIVIDE', d, rad)
        ang = b.mul(b.math('EXPONENT', b.mul(b.mul(q, q), -1.0)), twist)
        rot = b.new('ShaderNodeVectorRotate', rotation_type='AXIS_ANGLE')
        b.set(rot.inputs['Vector'], Pin)
        b.set(rot.inputs['Axis'], tuple(c))
        b.link(ang, rot.inputs['Angle'])
        return rot.outputs['Vector'], q

    P1, qs = swirl(P, storm[0], storm[1], storm[2])            # 大型风暴眼：坐标螺旋扭曲
    qv = []
    for c, rad, tw in vortices:                                 # 湍流小涡旋（白色卵形）
        P1, q = swirl(P1, c, rad, tw, 1.5)
        qv.append(q)
    z = b.sep(P1)[2]
    n1 = b.noise(b.vmath('MULTIPLY', P1, (2.2, 2.2, 13.0)), 1.0, 7.0, 0.6, dist=1.6).outputs['Fac']
    n2 = b.noise(b.vmath('MULTIPLY', P1, (7.0, 7.0, 44.0)), 1.0, 5.0, 0.55, dist=0.8).outputs['Fac']
    lat = b.add(z, b.add(b.mul(b.add(n1, -0.5), 0.075), b.mul(b.add(n2, -0.5), 0.022)))
    col = b.ramp(b.madd(lat, 0.5, 0.5), BANDS)                  # 纬向云带（噪声扭曲的带状色彩）
    n3 = b.noise(b.vmath('MULTIPLY', P1, (1.6, 1.6, 5.0)), 1.0, 4.0, 0.5).outputs['Fac']
    col = b.mix(b.mul(b.maprange(n3, 0.5, 0.78), 0.4), col, (0.64, 0.42, 0.25))
    col = b.mix(1.0, col, b.comb(*(b.madd(n2, 0.42, 0.79),) * 3), 'MULTIPLY')
    az = b.math('ABSOLUTE', b.sep(P)[2])                        # 两极色调变化 + 极区斑驳
    n4 = b.noise(P, 9.0, 6.0, 0.6, dist=0.5).outputs['Fac']
    polc = b.mix(b.maprange(n4, 0.3, 0.7), (0.15, 0.25, 0.30), (0.31, 0.41, 0.43))
    col = b.mix(b.maprange(az, 0.8, 0.97), col, polc)
    sf = b.add(qs, b.mul(b.add(n2, -0.5), 0.4))
    stc = b.ramp(sf, [(0.0, (0.22, 0.07, 0.04)), (0.13, (0.46, 0.16, 0.07)), (0.3, (0.93, 0.73, 0.5)),
                      (0.5, (0.8, 0.55, 0.34)), (0.78, (0.48, 0.28, 0.16)), (1.0, (0.62, 0.46, 0.3))])
    col = b.mix(b.maprange(qs, 1.0, 0.72), col, stc)
    for q in qv:
        col = b.mix(b.mul(b.maprange(q, 0.95, 0.35), 0.85), col, (0.93, 0.89, 0.8))
    b.link(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.92
    bsdf.inputs['Specular IOR Level'].default_value = 0.2
    bp = b.new('ShaderNodeBump', inputs={'Strength': 0.05, 'Distance': 0.4, 'Height': n1})
    b.link(bp.outputs['Normal'], bsdf.inputs['Normal'])
    lw = b.new('ShaderNodeLayerWeight', inputs={'Blend': 0.5})   # 菲涅尔边缘光，仅向阳侧
    geo = b.new('ShaderNodeNewGeometry')
    sm = b.maprange(b.vmath('DOT_PRODUCT', geo.outputs['Normal'], tuple(Vector(sun_dir).normalized())), -0.2, 0.4)
    b.link(b.mul(b.mul(b.math('POWER', lw.outputs['Facing'], 3.0), sm), 0.9), bsdf.inputs['Emission Strength'])
    b.set(bsdf.inputs['Emission Color'], (0.5, 0.72, 1.0))
    _meta(m, (0.66, 0.56, 0.42), 0.0, 0.92)
    auto_layout(b.nt)
    return m


def ring(name, r0, r1, cols, alpha, seed, gaps=(), clump=0.0, trans=0.35):
    """半透明行星环：径向密度/颜色（多频 1D 噪声细环）+ 缝隙 + 颗粒闪烁；透明 ↔ (Principled + 半透射)。"""
    m, b, bsdf = _new(name)
    P = b.texcoord().outputs['Object']
    r = b.vmath('LENGTH', b.vmath('MULTIPLY', P, (1.0, 1.0, 0.0)))
    t = b.maprange(r, r0, r1)

    def n1d(freq, det, rough=0.6):
        n = b.new('ShaderNodeTexNoise', noise_dimensions='1D')
        for k, v in (('Scale', 1.0), ('Detail', det), ('Roughness', rough)):
            n.inputs[k].default_value = v
        b.link(b.madd(r, freq, seed), n.inputs['W'])
        return n.outputs['Fac']
    a, c, d = n1d(0.35, 3.0), n1d(2.4, 6.0, 0.7), n1d(11.0, 3.0)
    dens = b.mul(b.mul(b.maprange(t, 0.0, 0.05), b.maprange(t, 1.0, 0.95)), b.maprange(c, 0.25, 0.72, 0.3, 1.0))
    dens = b.mul(dens, b.madd(d, 0.5, 0.72))
    dens = b.mul(dens, b.maprange(n1d(0.9, 5.0, 0.65), 0.22, 0.75, 0.3, 1.0))
    dens = b.mul(dens, b.mul(b.maprange(n1d(34.0, 2.0), 0.25, 0.75, 0.55, 1.0), b.maprange(n1d(95.0, 1.0), 0.3, 0.7, 0.7, 1.0)))
    for rg, w in gaps:
        dens = b.mul(dens, b.maprange(b.math('ABSOLUTE', b.add(r, -rg)), w * 0.4, w, 0.04, 1.0))
    if clump > 0:
        cl = b.noise(b.vmath('SCALE', P, scale=0.05), 1.0, 4.0, 0.6).outputs['Fac']
        dens = b.mul(dens, b.maprange(cl, 0.3, 0.7, 1.0 - clump, 1.0))
    grain = b.white(b.vmath('SCALE', P, scale=40.0)).outputs['Value']
    gm = b.maprange(b.voronoi(P, 5.0, 'F1').outputs['Distance'], 0.15, 0.45, 1.25, 0.45)
    a0 = b.math('MINIMUM', b.mul(b.mul(dens, alpha), gm), 0.97)
    geo = b.new('ShaderNodeNewGeometry')
    mu = b.math('MAXIMUM', b.math('ABSOLUTE', b.vmath('DOT_PRODUCT', geo.outputs['Incoming'], geo.outputs['Normal'])), 0.03)
    tau = b.mul(b.math('LOGARITHM', b.math('SUBTRACT', 1.0, a0), 2.718281828), -1.0)
    alpha_s = b.math('SUBTRACT', 1.0, b.math('EXPONENT', b.math('DIVIDE', b.mul(tau, -1.0), mu)))
    cd = b.new('ShaderNodeCameraData')                         # 近相机处由实例化冰岩代替面片（掠射特写）
    alpha_s = b.mul(alpha_s, b.maprange(cd.outputs['View Distance'], 12.0, 140.0, 0.12, 1.0))
    col = b.ramp(b.add(b.mul(a, 0.7), b.mul(t, 0.3)), [(0.25, cols[0]), (0.5, cols[1]), (0.75, cols[2])])
    col = b.mix(1.0, col, b.comb(*(b.madd(c, 0.5, b.madd(grain, 0.16, 0.67)),) * 3), 'MULTIPLY')
    b.link(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.85
    bsdf.inputs['Specular IOR Level'].default_value = 0.3
    tr = b.new('ShaderNodeBsdfTranslucent')
    b.link(col, tr.inputs['Color'])
    surf = b.mixsh(trans, bsdf.outputs[0], tr.outputs[0])
    tp = b.new('ShaderNodeBsdfTransparent')
    b.link(b.mixsh(alpha_s, tp.outputs[0], surf), _out(b).inputs['Surface'])
    _meta(m, cols[1], 0.0, 0.85)
    m["sk_alpha"] = min(1.0, alpha * 0.6)
    auto_layout(b.nt)
    return m
def _vol(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    b = NB(nt)
    out = b.new('ShaderNodeOutputMaterial')
    pv = b.new('ShaderNodeVolumePrincipled')
    b.link(pv.outputs['Volume'], out.inputs['Volume'])
    return m, b, pv


def atmosphere(name, R, H, d0, r_out, color, aniso=0.6, step=0.03, absorb=(0.9, 0.92, 1.0)):
    """有界薄球壳大气：密度 = d0·exp(-(r-R)/H)，外缘平滑淡出；前向散射（逆光时形成边缘光环）。"""
    m, b, pv = _vol(name)
    r = b.vmath('LENGTH', b.texcoord().outputs['Object'])
    dens = b.mul(b.math('EXPONENT', b.mul(b.math('MAXIMUM', b.add(r, -R), 0.0), -1.0 / H)), d0)
    b.link(b.mul(dens, b.maprange(r, r_out - (r_out - R) * 0.25, r_out, 1.0, 0.0)), pv.inputs['Density'])
    b.set(pv.inputs['Color'], color)
    b.set(pv.inputs['Absorption Color'], absorb)
    pv.inputs['Anisotropy'].default_value = aniso
    m.cycles.volume_step_rate = step
    _meta(m, color, 0.0, 1.0)
    auto_layout(b.nt)
    return m


def dust(name, d0, color, scale=0.05, aniso=0.25, step=0.15, blobs=(), base=0.1):
    """前景稀薄尘埃：低频噪声团簇密度（世界坐标），被碎石遮挡形成光柱/阴影柱。"""
    m, b, pv = _vol(name)
    P = b.texcoord().outputs['Object']
    n = b.noise(P, scale, 3.0, 0.55, dist=0.6).outputs['Fac']
    env = base
    for c, sg, wt in blobs:
        q = b.math('DIVIDE', b.vmath('DISTANCE', P, tuple(c)), sg)
        env = b.add(env, b.mul(b.math('EXPONENT', b.mul(b.mul(q, q), -1.0)), wt))
    b.link(b.mul(b.mul(b.maprange(n, 0.38, 0.72, 0.12, 1.0), d0), env), pv.inputs['Density'])
    b.set(pv.inputs['Color'], color)
    pv.inputs['Anisotropy'].default_value = aniso
    m.cycles.volume_step_rate = step
    _meta(m, color, 0.0, 1.0)
    auto_layout(b.nt)
    return m


def ice_moon(name, R):
    """冰质卫星：蓝白冰壳 + 多尺度扭曲 Voronoi 裂纹网（红褐色沉积晕）+ 光泽/粗糙度变化 + 凹凸。"""
    m, b, bsdf = _new(name)
    P = b.vmath('SCALE', b.texcoord().outputs['Object'], scale=1.0 / R)
    w = b.vmath('ADD', P, b.vmath('SCALE', b.noise(P, 3.0, 4.0, 0.5).outputs['Color'], scale=0.12))
    base_n = b.noise(P, 2.5, 8.0, 0.6, dist=0.3).outputs['Fac']
    col = b.ramp(base_n, [(0.3, (0.62, 0.69, 0.76)), (0.5, (0.8, 0.85, 0.9)), (0.7, (0.74, 0.7, 0.62))])
    h = b.mul(base_n, 0.3)
    crack = None
    for sc, wd, k in ((2.2, 0.035, 1.0), (6.0, 0.03, 0.7), (16.0, 0.025, 0.45)):
        e = b.voronoi(w, sc, 'DISTANCE_TO_EDGE').outputs['Distance']
        c1 = b.mul(b.maprange(e, wd, 0.0), k)
        halo = b.mul(b.maprange(e, wd * 4.0, 0.0), k * 0.5)
        col = b.mix(halo, col, (0.55, 0.36, 0.25))
        col = b.mix(c1, col, (0.32, 0.16, 0.1))
        h = b.add(h, b.add(b.mul(halo, 0.25), b.mul(c1, -0.6)))
        crack = c1 if crack is None else b.math('MAXIMUM', crack, c1)
    b.link(col, bsdf.inputs['Base Color'])
    b.link(b.madd(crack, 0.45, b.madd(base_n, 0.2, 0.18)), bsdf.inputs['Roughness'])
    bsdf.inputs['Coat Weight'].default_value = 0.25
    bp = b.new('ShaderNodeBump', inputs={'Strength': 0.45, 'Distance': 0.02, 'Height': h})
    b.link(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _meta(m, (0.76, 0.8, 0.85), 0.0, 0.3)
    auto_layout(b.nt)
    return m


def lava_moon(name, R, estr=14.0):
    """火山卫星：硫磺黄/赭橙/白色霜/黑色玄武岩 + 熔岩裂隙与熔岩湖自发光 + 凹凸。"""
    m, b, bsdf = _new(name)
    P = b.vmath('SCALE', b.texcoord().outputs['Object'], scale=1.0 / R)
    w = b.vmath('ADD', P, b.vmath('SCALE', b.noise(P, 2.0, 4.0, 0.55).outputs['Color'], scale=0.25))
    n1 = b.noise(w, 3.0, 9.0, 0.62, dist=0.6).outputs['Fac']
    n2 = b.noise(P, 14.0, 6.0, 0.6).outputs['Fac']
    col = b.ramp(n1, [(0.36, (0.025, 0.022, 0.02)), (0.45, (0.09, 0.05, 0.03)), (0.52, (0.3, 0.14, 0.05)),
                      (0.58, (0.62, 0.45, 0.1)), (0.63, (0.8, 0.72, 0.28)), (0.68, (0.82, 0.8, 0.72)), (0.75, (0.12, 0.07, 0.04))])
    cal = b.voronoi(P, 5.0, 'F1')
    pit = b.math('LESS_THAN', b.white(cal.outputs['Color']).outputs['Value'], 0.22)
    floor_m = b.mul(b.maprange(cal.outputs['Distance'], 0.22, 0.12), pit)
    col = b.mix(floor_m, col, (0.04, 0.03, 0.025))
    wf = b.vmath('ADD', w, b.vmath('SCALE', b.noise(P, 11.0, 4.0, 0.55).outputs['Color'], scale=0.045))   # 裂隙走向二次扰动，避免直线多边形
    fis = b.voronoi(wf, 7.0, 'DISTANCE_TO_EDGE').outputs['Distance']
    act = b.maprange(b.noise(P, 1.6, 3.0, 0.5).outputs['Fac'], 0.58, 0.68)
    lava = b.mul(b.maprange(fis, 0.012, 0.002), act)
    lake = b.mul(floor_m, b.maprange(b.noise(P, 30.0, 4.0, 0.6).outputs['Fac'], 0.42, 0.6))
    glow = b.math('MAXIMUM', lava, lake)
    act2 = b.maprange(b.noise(P, 1.6, 3.0, 0.5).outputs['Fac'], 0.5, 0.64)
    col = b.mix(b.mul(b.maprange(fis, 0.04, 0.008), act2), col, (0.03, 0.02, 0.02))
    b.link(col, bsdf.inputs['Base Color'])
    b.link(b.madd(n2, 0.2, 0.72), bsdf.inputs['Roughness'])
    ec = b.mix(b.maprange(n2, 0.3, 0.7), (1.0, 0.22, 0.03), (1.0, 0.55, 0.12))
    b.link(ec, bsdf.inputs['Emission Color'])
    b.link(b.mul(glow, estr), bsdf.inputs['Emission Strength'])
    h = b.add(b.add(b.mul(n1, 0.5), b.mul(n2, 0.2)), b.add(b.mul(floor_m, -0.4), b.mul(b.maprange(fis, 0.03, 0.0), -0.3)))
    h = b.add(h, b.mul(b.noise(P, 48.0, 5.0, 0.6).outputs['Fac'], 0.12))
    bp = b.new('ShaderNodeBump', inputs={'Strength': 0.6, 'Distance': 0.015, 'Height': h})
    b.link(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _meta(m, (0.55, 0.42, 0.18), 0.0, 0.8, (1.0, 0.35, 0.06), 2.0)
    auto_layout(b.nt)
    return m


def ice_rock(name, seed=0.0, dirt=0.45, scale=1.0, ice=((0.36, 0.38, 0.4), (0.5, 0.52, 0.54))):
    """环颗粒冰岩：冰（低粗糙度、冷白）与含碳尘土混合 + 微裂纹凹凸 + 冰晶闪点。scale 用于厘米级小颗粒（纹理随尺寸放大频率）。"""
    m, b, bsdf = _new(name)
    P = b.vmath('ADD', b.vmath('SCALE', b.texcoord().outputs['Object'], scale=scale), (seed * 3.1, seed * 1.3, seed * 2.7))
    n1 = b.noise(P, 1.4, 8.0, 0.62, dist=0.5).outputs['Fac']
    n2 = b.noise(P, 12.0, 6.0, 0.6).outputs['Fac']
    dm = b.maprange(n1, 0.62 - dirt * 0.3, 0.7 - dirt * 0.25)
    col = b.mix(dm, b.mix(n2, ice[0], ice[1]), b.mix(n2, (0.14, 0.12, 0.11), (0.27, 0.24, 0.21)))
    sp = b.math('GREATER_THAN', b.white(b.vmath('SCALE', P, scale=60.0)).outputs['Value'], 0.93)
    b.link(col, bsdf.inputs['Base Color'])
    b.link(b.mixf(sp, b.madd(dm, 0.5, b.madd(n2, 0.15, 0.2)), 0.05), bsdf.inputs['Roughness'])
    v = b.voronoi(P, 9.0, 'DISTANCE_TO_EDGE').outputs['Distance']
    h = b.add(b.mul(n2, 0.6), b.mul(b.maprange(v, 0.04, 0.0), -0.35))
    bp = b.new('ShaderNodeBump', inputs={'Strength': 0.6, 'Distance': 0.01, 'Height': h})
    b.link(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _meta(m, (0.6, 0.6, 0.62), 0.0, 0.4)
    auto_layout(b.nt)
    return m

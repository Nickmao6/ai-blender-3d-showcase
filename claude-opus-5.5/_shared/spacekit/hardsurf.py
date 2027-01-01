# spacekit.hardsurf — 硬表面工具（源自 01_太空飞船）：面板化超椭圆放样、管线扫掠、圆柱曲面贴花、RCS、舷窗、
# 设备箱、β 布、镀膜玻璃、喷管内外壁、警示斜纹。用法：from spacekit import hardsurf as hs
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from .geo import obj_from_bm, bm_box, bm_cyl, bm_lathe
from .materials import _new, _meta, _done

TAU = math.tau


def se_ring(w, h, p, n):
    """超椭圆截面 (y, z)；p=2 圆，p 越大越方。"""
    out = []
    for i in range(n):
        a = TAU * i / n
        c, s = math.cos(a), math.sin(a)
        out.append((w * math.copysign(abs(c) ** (2 / p), c), h * math.copysign(abs(s) ** (2 / p), s)))
    return out


def hull_loft(name, secs, n, mats, regions=(), cap0=True, cap1=True, col=None):
    """secs: [(x, w, h, p, zoff)] 沿 X 放样（世界坐标建模）。
    regions: [(k0, k1, i0, i1, kind, mi)]，环索引 k∈[k0,k1)，周向索引 i∈[i0,i1)（可越界取模）；
    kind: 'panel' 下陷面板 / 'raised' 凸起盖板 / 'window' 两级内陷窗（内面 mi）。"""
    bm = bmesh.new()
    rings = [[bm.verts.new((x, y, z + zo)) for y, z in se_ring(w, h, p, n)] for x, w, h, p, zo in secs]
    grid = {}
    for k in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            grid[(k, i)] = bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]))
    for flag, ring in ((cap0, rings[0]), (cap1, rings[-1])):
        if flag:
            f = bm.faces.new(ring)
            c = sum((v.co for v in ring), Vector()) / len(ring)
            rad = (ring[0].co - c).length
            for t in (0.12, 0.2, 0.3):
                bmesh.ops.inset_individual(bm, faces=[f], thickness=t * rad, depth=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    f0 = grid[(0, 0)]                      # 保证法线朝外（开口管件时 recalc 可能反向）
    if f0.normal.dot(f0.calc_center_median() - Vector((f0.calc_center_median().x, 0, secs[0][4]))) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    for k0, k1, i0, i1, kind, mi in regions:
        fs = [grid[(k, i % n)] for k in range(k0, k1) for i in range(i0, i1) if (k, i % n) in grid]
        fs = [f for f in fs if f.is_valid]
        if not fs:
            continue
        if kind == 'window':                 # 整个区域为一扇窗：窗框 → 内陷玻璃
            bmesh.ops.inset_region(bm, faces=fs, thickness=0.07, depth=0.0, use_even_offset=True)
            r = bmesh.ops.inset_region(bm, faces=fs, thickness=0.035, depth=-0.08, use_even_offset=True)
            for g in r['faces']:
                g.material_index = 1
            for f in fs:
                f.material_index = mi
        else:
            d = -0.025 if kind == 'panel' else 0.03
            bmesh.ops.inset_region(bm, faces=fs, thickness=0.045, depth=d, use_even_offset=True)
            for f in fs:
                f.material_index = mi
    return obj_from_bm(name, bm, mats, col, sharp=30)


def tube(bm, pts, r, segs=12, bend=0.35, steps=6, mi=0):
    """沿折线扫掠圆管，拐角用二次曲线圆角。"""
    P = [Vector(p) for p in pts]
    path = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        d1, d2 = b - a, c - b
        rr = min(bend, d1.length * 0.45, d2.length * 0.45)
        p0, p2 = b - d1.normalized() * rr, b + d2.normalized() * rr
        path += [(1 - t) ** 2 * p0 + 2 * (1 - t) * t * b + t * t * p2 for t in (s / steps for s in range(steps + 1))]
    path.append(P[-1])
    t0 = (path[1] - path[0]).normalized()
    u = t0.orthogonal().normalized()
    rings = []
    for k, p in enumerate(path):
        t = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        u = (u - t * u.dot(t)).normalized()
        v = t.cross(u)
        rings.append([bm.verts.new(p + (u * math.cos(TAU * i / segs) + v * math.sin(TAU * i / segs)) * r) for i in range(segs)])
    for a, b in zip(rings, rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((a[i], a[j], b[j], b[i])).material_index = mi
    for ring in (rings[0], rings[-1]):
        bm.faces.new(ring).material_index = mi


def wrap_cyl(o, R, x0, theta0, su=1.0, sv=1.0, lift=0.004, center=(0.0, 0.0)):
    """把局部 XY 平面贴花（u 横向, v 竖向, w 外法）包裹到平行 X 轴的圆柱面（轴心 center=(y,z)）。
    从 +Y 侧看文字正向：su=-1, sv=1；从 -Y 侧看：su=1, sv=-1。"""
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)                  # 先加密，保证包裹后贴合曲面
    bmesh.ops.triangulate(bm, faces=bm.faces)
    for _ in range(6):
        long_e = [e for e in bm.edges if e.calc_length() > 0.06]
        if not long_e:
            break
        bmesh.ops.subdivide_edges(bm, edges=long_e, cuts=1, use_grid_fill=False)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.to_mesh(me); bm.free()
    for vt in me.vertices:
        u, v, w = vt.co
        th = theta0 + sv * v / R
        rr = R + lift + w
        vt.co = (x0 + su * u, center[0] + rr * math.cos(th), center[1] + rr * math.sin(th))
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.validate(clean_customdata=False)
    o.matrix_world = Matrix()
    return o


def strip(name, L, H, mat, segs=48):
    """平面矩形贴条（局部 XY，居中），用于 wrap_cyl 包裹成涂装条带。"""
    bm = bmesh.new()
    vs = [[bm.verts.new((-L / 2 + L * i / segs, y, 0.0)) for i in range(segs + 1)] for y in (-H / 2, H / 2)]
    top = [[bm.verts.new((v.co.x, v.co.y, 0.002)) for v in row] for row in vs]
    for a, b in ((vs[0], vs[1]), (top[1], top[0])):
        for i in range(segs):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    for r0, r1 in ((vs[0], top[0]), (top[1], vs[1])):
        for i in range(segs):
            bm.faces.new((r0[i], r0[i + 1], r1[i + 1], r1[i]))
    bm.faces.new((vs[0][0], top[0][0], top[1][0], vs[1][0]))
    bm.faces.new((vs[1][-1], top[1][-1], top[0][-1], vs[0][-1]))
    return obj_from_bm(name, bm, mat, smooth=False)


def cyl_frame(x, R, th, lift=0.0):
    """X 轴圆柱面上 (x, θ) 处的局部坐标系：Z=外法线，Y=沿 +X。"""
    n = Vector((0, math.cos(th), math.sin(th)))
    yv = Vector((1, 0, 0))
    xv = yv.cross(n)
    M = Matrix((xv, yv, n)).transposed().to_4x4()
    M.translation = Vector((x, 0, 0)) + n * (R + lift)
    return M


def greebles(bm, frames, rng, size=(0.15, 0.6), h=(0.05, 0.25), mi=0):
    """frames: [M]，在每个局部坐标系 XY 面上放随机设备箱。"""
    for M in frames:
        sx, sy, sz = rng.uniform(*size), rng.uniform(*size), rng.uniform(*h)
        bm_box(bm, M @ Vector((0, 0, sz / 2)), (sx, sy, sz), M.to_3x3().normalized(), mi=mi)


def rcs_quad(bm, M, mi_body=0, mi_noz=1):
    """RCS 四喷口组件（局部 Z 外法线）：壳体 + 4 个切向小喷管。"""
    bm_box(bm, M @ Vector((0, 0, 0.12)), (0.42, 0.42, 0.24), M.to_3x3().normalized(), mi=mi_body)
    bm_cyl(bm, M @ Vector((0, 0, 0.24)), M @ Vector((0, 0, 0.36)), 0.12, 16, r2=0.09, mi=mi_body)
    for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1)):
        dv = M.to_3x3() @ Vector(d)
        c = M @ Vector((0, 0, 0.16 if d[2] == 0 else 0.36))
        bm_cyl(bm, c + dv * (0.2 if d[2] == 0 else 0.0), c + dv * (0.34 if d[2] == 0 else 0.1), 0.035, 16, r2=0.07, cap=False, mi=mi_noz)


def porthole(bm, M, r=0.22, mi_frame=0, mi_glass=1):
    prof = [(r * 0.82, -0.02), (r * 1.25, -0.02), (r * 1.25, 0.03), (r * 1.15, 0.055), (r * 0.95, 0.055), (r * 0.85, 0.02)]
    bm_lathe(bm, [(a, b, mi_frame) for a, b in prof] + [(r * 0.85, 0.005, mi_glass), (0.0, 0.005, mi_glass)], 40, M)


def beta_cloth(name, R, cell=0.42, base=(0.74, 0.73, 0.69)):
    """白色 β 布 MMOD 防护毯（ISS 舱体同款）：按圆柱坐标的绗缝枕形格 + 缝线 + 织纹 + 污渍。轴 = 局部 Z。"""
    m, b, bsdf = _new(name)
    P = b.texcoord().outputs['Object']
    x, y, z = b.sep(P)
    a = b.mul(b.math('ARCTAN2', y, x), R)
    fu, fv = b.math('FRACT', b.math('DIVIDE', a, cell)), b.math('FRACT', b.math('DIVIDE', z, cell * 1.3))
    pu, pv = b.math('SINE', b.mul(fu, math.pi)), b.math('SINE', b.mul(fv, math.pi))
    pil = b.math('POWER', b.mul(pu, pv), 0.35)
    stitch = b.math('LESS_THAN', b.math('MINIMUM', pu, pv), 0.06)
    cid = b.white(b.comb(b.math('FLOOR', b.math('DIVIDE', a, cell)), b.math('FLOOR', b.math('DIVIDE', z, cell * 1.3)), 0.0)).outputs['Value']
    n1 = b.noise(P, 1.5, 6.0, 0.6).outputs['Fac']
    weave = b.noise(P, 380.0, 2.0, 0.5).outputs['Fac']
    col = b.mix(1.0, base, b.comb(*(b.madd(cid, 0.06, 0.95),) * 3), 'MULTIPLY')
    col = b.mix(b.mul(b.maprange(n1, 0.45, 0.8), 0.35), col, (0.55, 0.5, 0.42))
    col = b.mix(b.add(b.mul(stitch, 0.5), b.mul(b.math('SUBTRACT', 1.0, pil), 0.25)), col, (0.32, 0.3, 0.27))
    b.link(col, bsdf.inputs['Base Color'])
    b.link(b.madd(weave, 0.1, 0.78), bsdf.inputs['Roughness'])
    bsdf.inputs['Sheen Weight'].default_value = 0.35
    h = b.add(b.mul(pil, 1.0), b.add(b.mul(stitch, -0.25), b.mul(weave, 0.08)))
    bp = b.new('ShaderNodeBump', inputs={'Strength': 0.6, 'Distance': 0.02, 'Height': h})
    b.link(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _meta(m, base, 0.0, 0.82)
    return _done(m, b)


def throat_glow(name, z_hot=0.0, z_cold=-1.4, axis=2, strength=30.0, tubes=260):
    """喷管内壁：回火金属 + 冷却管凹凸 + 关机余热（喉部黑体辐射，向出口迅速衰减）。"""
    m, b, bsdf = _new(name)
    P = b.texcoord().outputs['Object']
    c = b.sep(P)
    k = b.math('POWER', b.maprange(c[axis], z_cold, z_hot, 0.0, 1.0), 2.6)
    n = b.noise(P, 7.0, 6.0, 0.55).outputs['Fac']
    col = b.ramp(b.add(k, b.mul(b.add(n, -0.5), 0.15)), [(0.0, (0.07, 0.065, 0.06)), (0.4, (0.2, 0.15, 0.17)), (0.8, (0.42, 0.3, 0.2))])
    ang = b.math('ARCTAN2', c[1], c[0])
    tube = b.math('ABSOLUTE', b.math('SINE', b.mul(ang, tubes / 2.0)))
    bb = b.new('ShaderNodeBlackbody')
    b.link(b.madd(k, 1300.0, 1000.0), bb.inputs['Temperature'])
    b.link(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 1.0
    b.link(b.madd(n, 0.15, 0.38), bsdf.inputs['Roughness'])
    b.link(bb.outputs[0], bsdf.inputs['Emission Color'])
    b.link(b.mul(b.mul(k, k), strength), bsdf.inputs['Emission Strength'])
    bp = b.new('ShaderNodeBump', inputs={'Strength': 0.5, 'Distance': 0.004, 'Height': b.math('POWER', tube, 0.5)})
    b.link(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _meta(m, (0.2, 0.19, 0.19), 1.0, 0.3, (1.0, 0.4, 0.1), strength * 0.2)
    return _done(m, b)


def glass_lit(name, glow=(1.0, 0.62, 0.36), strength=0.3, pitch=0.0, x_off=0.0, lit=0.75):
    """深色反射玻璃 + 舱内微光。pitch>0：按 X 方向窗距给每扇窗随机亮灭（同一扇窗亮度一致）。"""
    m, b, bsdf = _new(name)
    P = b.texcoord().outputs['Object']
    x, y, z = b.sep(P)
    n = b.noise(P, 2.5, 3.0, 0.5).outputs['Fac']
    k = b.madd(n, 0.8, 0.6)
    if pitch > 0:
        wid = b.white(b.comb(b.math('FLOOR', b.math('DIVIDE', b.add(x, -x_off), pitch)), b.math('SIGN', y), 0.0)).outputs['Value']
        k = b.mul(b.math('LESS_THAN', wid, lit), b.madd(wid, 0.9, 0.5))
    b.set(bsdf.inputs['Base Color'], (0.004, 0.005, 0.007))
    b.link(b.madd(n, 0.03, 0.015), bsdf.inputs['Roughness'])
    bsdf.inputs['Coat Weight'].default_value = 1.0
    bsdf.inputs['Coat Roughness'].default_value = 0.01
    b.set(bsdf.inputs['Emission Color'], glow)
    b.link(b.mul(k, strength), bsdf.inputs['Emission Strength'])
    _meta(m, (0.01, 0.01, 0.012), 0.0, 0.03, glow, strength)
    return _done(m, b)


def nozzle_outer(name, z_top=1.0, z_exit=-2.6, tubes=260, axis=2):
    """喷管外壁：燃烧室为本色钢，喉部下游出现回火色带（草黄→青铜→蓝紫），扩张段为烧蚀暗钢 + 冷却管凹凸 + 煤灰。"""
    m, b, bsdf = _new(name)
    P = b.texcoord().outputs['Object']
    c = b.sep(P)
    t = b.maprange(c[axis], z_top, z_exit, 0.0, 1.0)
    n = b.noise(P, 6.0, 6.0, 0.55).outputs['Fac']
    tt = b.add(t, b.mul(b.add(n, -0.5), 0.05))
    col = b.ramp(tt, [(0.0, (0.42, 0.4, 0.38)), (0.25, (0.42, 0.4, 0.38)), (0.3, (0.6, 0.47, 0.28)), (0.34, (0.46, 0.27, 0.17)),
                      (0.39, (0.26, 0.24, 0.4)), (0.47, (0.33, 0.32, 0.32)), (1.0, (0.27, 0.26, 0.25))])
    soot = b.maprange(b.noise(P, 2.0, 5.0, 0.6).outputs['Fac'], 0.5, 0.75)
    col = b.mix(b.mul(soot, b.mul(t, 0.6)), col, (0.05, 0.045, 0.04))
    ang = b.math('ARCTAN2', c[1], c[0])
    tube = b.math('ABSOLUTE', b.math('SINE', b.mul(ang, tubes / 2.0)))
    b.link(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 1.0
    b.link(b.add(b.madd(n, 0.16, 0.24), b.mul(soot, 0.25)), bsdf.inputs['Roughness'])
    bsdf.inputs['Anisotropic'].default_value = 0.4
    bp = b.new('ShaderNodeBump', inputs={'Strength': 0.55, 'Distance': 0.004, 'Height': b.add(b.math('POWER', tube, 0.5), b.mul(n, 0.2))})
    b.link(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _meta(m, (0.3, 0.29, 0.28), 1.0, 0.3)
    return _done(m, b)


def coated_glass(name, film=430.0, glow=(1.0, 0.6, 0.34), strength=0.05):
    """驾驶舱镀膜玻璃：近黑透视色 + 清漆高光 + 薄膜干涉镀膜 + 极弱舱内仪表微光（下沿更亮）。"""
    m, b, bsdf = _new(name)
    P = b.texcoord().outputs['Object']
    n = b.noise(P, 3.0, 3.0, 0.5).outputs['Fac']
    b.set(bsdf.inputs['Base Color'], (0.006, 0.007, 0.009))
    b.link(b.madd(n, 0.02, 0.01), bsdf.inputs['Roughness'])
    bsdf.inputs['Coat Weight'].default_value = 1.0
    bsdf.inputs['Coat Roughness'].default_value = 0.005
    bsdf.inputs['Thin Film Thickness'].default_value = film
    bsdf.inputs['Thin Film IOR'].default_value = 1.7
    b.set(bsdf.inputs['Emission Color'], glow)
    b.link(b.mul(n, strength), bsdf.inputs['Emission Strength'])
    _meta(m, (0.01, 0.01, 0.012), 0.0, 0.02)
    return _done(m, b)


def stripes(name, c1=(0.85, 0.55, 0.05), c2=(0.02, 0.02, 0.02), freq=3.0):
    """警示斜纹涂装 + 磨损斑驳。"""
    m, b, bsdf = _new(name)
    P = b.texcoord().outputs['Object']
    x, y, z = b.sep(P)
    s = b.math('FRACT', b.mul(b.add(b.add(x, y), z), freq))
    st = b.maprange(s, 0.48, 0.52)
    n = b.noise(P, 18.0, 6.0, 0.6).outputs['Fac']
    worn = b.maprange(n, 0.62, 0.7)
    col = b.mix(worn, b.mix(st, c1, c2), (0.4, 0.4, 0.42))
    b.link(col, bsdf.inputs['Base Color'])
    b.link(b.mul(worn, 0.9), bsdf.inputs['Metallic'])
    b.link(b.madd(n, 0.25, 0.4), bsdf.inputs['Roughness'])
    bp = b.new('ShaderNodeBump', inputs={'Strength': 0.25, 'Distance': 0.002, 'Height': b.add(n, b.mul(worn, -0.5))})
    b.link(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _meta(m, c1, 0.0, 0.5)
    return _done(m, b)

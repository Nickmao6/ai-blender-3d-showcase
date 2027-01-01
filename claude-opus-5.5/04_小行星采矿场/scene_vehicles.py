# 04 小行星采矿场 · 钻探臂（两段式液压臂 + 光束发射头，世界坐标建模）/ 运矿拖船 / 矿石集装箱
import bpy, bmesh, math
from mathutils import Vector, Matrix
import spacekit as sk
from spacekit import hardsurf as hs


def seg_box(bm, p0, p1, w, h, up, mi=0):
    """p0→p1 的方截面梁（up 决定截面朝向）。"""
    p0, p1 = Vector(p0), Vector(p1)
    z = (p1 - p0).normalized()
    x = Vector(up).cross(z).normalized()
    y = z.cross(x)
    R = Matrix((x, y, z)).transposed()
    sk.bm_box(bm, (p0 + p1) / 2, (w, h, (p1 - p0).length), R, mi=mi)


def drill_arm(B, n_down, side, Tc, mt, col, L1=9.0, L2=8.0, beam_gap=None):
    """B: 肩关节；n_down: 船腹法线（朝下）；side: 关节轴方向；Tc: 光束接触点。返回 (对象列表, 发射口 E, 光束方向)。"""
    B, Tc = Vector(B), Vector(Tc)
    dist = (Tc - B).length
    beam = beam_gap or dist - (L1 + L2) * 0.8 - 2.6
    u = (B - Tc).normalized()
    E = Tc + u * beam
    W = E + u * 2.6
    d = (W - B).length
    ub = (W - B).normalized()
    pole = (Vector(n_down).cross(Vector(side))).normalized()          # 肘部朝船首方向弯曲
    pole = (pole - ub * pole.dot(ub)).normalized()
    a1 = (L1 * L1 - L2 * L2 + d * d) / (2 * d)
    K = B + ub * a1 + pole * math.sqrt(max(L1 * L1 - a1 * a1, 0.5))
    sv = Vector(side).normalized()
    bm = bmesh.new()
    seg_box(bm, B, K, 1.1, 1.3, sv, 0)
    seg_box(bm, K, W, 0.9, 1.05, sv, 0)
    for p, r in ((B, 1.0), (K, 0.8), (W, 0.65)):                       # 关节轮毂
        sk.bm_cyl(bm, p - sv * 0.85, p + sv * 0.85, r, 32, mi=1)
        sk.bm_cyl(bm, p - sv * 0.95, p + sv * 0.95, r * 0.45, 24, mi=1)
    for p0, p1 in ((B, K), (K, W)):                                     # 警示色带
        for t in (0.18, 0.82):
            c = p0.lerp(p1, t)
            seg_box(bm, c - (p1 - p0).normalized() * 0.3, c + (p1 - p0).normalized() * 0.3, 1.25, 1.42, sv, 2)
    o_arm = sk.obj_from_bm("Haldis_DrillArm", bm, [mt["ochre"], mt["gun"], mt["haz"]], col, sharp=40)
    sk.hard(o_arm, 0.03, 2, 35)
    bm = bmesh.new()                                                    # 液压缸 + 活塞杆 + 软管
    for p0, p1, q in ((B, K, 0.72), (K, W, 0.6)):
        off = (Vector(n_down).cross(p1 - p0)).normalized() * 0.0 + sv.cross((p1 - p0).normalized()) * q
        a0, a1_ = p0.lerp(p1, 0.12) + off, p0.lerp(p1, 0.88) + off
        m = a0.lerp(a1_, 0.55)
        sk.bm_cyl(bm, a0, m, 0.2, 20, mi=0)
        sk.bm_cyl(bm, m, a1_, 0.11, 16, mi=1)
        for p in (a0, a1_):
            sk.bm_sphere(bm, p, 0.22, 16, 8, mi=0)
    for s in (1, -1):
        hs.tube(bm, [B + sv * s * 0.6 - n_down * 0.4, K + sv * s * 0.62 + pole * 0.3, W + sv * s * 0.5], 0.08, 10, 1.2, mi=2)
    o_hyd = sk.obj_from_bm("Haldis_DrillHydraulics", bm, [mt["gun"], mt["chrome"], mt["hose"]], col, sharp=40)
    sk.hard(o_hyd, 0.008, 2, 35)
    # 发射头：壳体 + 散热鳍片 + 聚焦锥 + 发光透镜环
    bm = bmesh.new()
    sk.bm_cyl(bm, W + u * 0.4, W - u * 1.6, 0.85, 40, mi=0)
    for k in range(9):
        c = W - u * (0.0 + 0.17 * k)
        sk.bm_cyl(bm, c + u * 0.03, c - u * 0.03, 1.12, 40, mi=1)
    sk.bm_cyl(bm, W - u * 1.6, E + u * 0.15, 0.72, 40, r2=0.42, mi=0)
    sk.bm_cyl(bm, E + u * 0.15, E + u * 0.02, 0.44, 32, mi=3)
    sk.bm_cyl(bm, E + u * 0.02, E - u * 0.04, 0.26, 32, mi=4)
    for k in range(6):
        a = math.tau * k / 6
        dv = Matrix.Rotation(a, 3, u) @ sv
        sk.bm_cyl(bm, W + dv * 0.85, E + dv * 0.5 + u * 0.4, 0.06, 8, mi=1)
    o_head = sk.obj_from_bm("Haldis_DrillHead", bm, [mt["gun"], mt["steel"], mt["haz"], mt["noz"], mt["lens"]], col, sharp=40)
    sk.hard(o_head, 0.01, 2, 35)
    return [o_arm, o_hyd, o_head], E, -u, K, W

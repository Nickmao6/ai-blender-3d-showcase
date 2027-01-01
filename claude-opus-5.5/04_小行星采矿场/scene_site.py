# 04 小行星采矿场 · 采坑作业设施：锚定桩 / 输送机 + 脚手架栈桥 / 坑口料斗 / 泛光灯塔 / 系留缆 / 火花 / 熔融飞溅 / 碎石粒子
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
import spacekit as sk
from spacekit import hardsurf as hs
from scene_vehicles import seg_box


def frame_n(n):
    n = Vector(n).normalized()
    u = n.orthogonal().normalized()
    return u, n.cross(u), n


def anchor_pile(name, p, n, mt, col):
    u, v, n = frame_n(n)
    bm = bmesh.new()
    sk.bm_cyl(bm, p - n * 2.5, p + n * 2.0, 0.42, 24, mi=0)
    sk.bm_cyl(bm, p - n * 0.3, p + n * 0.32, 1.2, 32, mi=1)
    for k in range(6):
        d = u * math.cos(math.tau * k / 6) + v * math.sin(math.tau * k / 6)
        t = n.cross(d)
        sk.bm_box(bm, p + n * 0.85 + d * 0.62, (0.08, 0.5, 1.1), Matrix((t, d, n)).transposed(), mi=1)
    sk.bm_cyl(bm, p + n * 1.35, p + n * 1.9, 0.48, 24, mi=2)
    sk.bm_cyl(bm, p + n * 2.0, p + n * 2.32, 0.62, 24, mi=1)
    sk.bm_box(bm, p + n * 2.1 + u * 0.75, (0.5, 0.18, 0.5), Matrix((u, v, n)).transposed(), mi=1)
    for k in range(4):
        d = u * math.cos(math.tau * k / 4 + 0.4) + v * math.sin(math.tau * k / 4 + 0.4)
        sk.bm_cyl(bm, p + n * 2.32 + d * 0.22, p + n * 2.75 + d * 0.22, 0.025, 6, mi=1)
    sk.bm_sphere(bm, p + n * 2.55, 0.19, 16, 8, mi=3)
    o = sk.obj_from_bm(name, bm, [mt["steel"], mt["gun"], mt["haz2"], mt["amber"]], col, sharp=40)
    sk.hard(o, 0.01, 2, 35)
    return o, p + n * 2.55, p + n * 2.1 + u * 0.95


def conveyor(P0, P1, a, bvh, mt, col):
    """坑底 → 坑口的封闭式带式输送机 + 栈桥支腿 + 检修走道。"""
    P0, P1 = Vector(P0), Vector(P1)
    z = (P1 - P0).normalized()
    side = a.cross(z).normalized()
    up = z.cross(side)
    bm = bmesh.new()
    seg_box(bm, P0, P1, 1.4, 0.9, a, 0)
    L = (P1 - P0).length
    n = int(L / 1.6)
    for k in range(n + 1):
        c = P0 + z * (L * k / n)
        seg_box(bm, c - z * 0.12, c + z * 0.12, 1.6, 1.08, a, 1 if k % 4 else 2)
    seg_box(bm, P0 - z * 1.6 - up * 0.3, P0 + z * 0.4, 2.6, 1.8, a, 1)       # 坑底受料斗
    o1 = sk.obj_from_bm("Pit_Conveyor", bm, [mt["ochre"], mt["gun"], mt["haz"]], col, sharp=40)
    sk.hard(o1, 0.015, 2, 35)
    bm = bmesh.new()
    wk = side * 1.45
    seg_box(bm, P0 + wk - up * 0.3, P1 + wk - up * 0.3, 0.9, 0.06, a, 0)
    m = int(L / 1.5)
    for k in range(m + 1):
        c = P0 + z * (L * k / m) + wk - up * 0.3
        for s in (-1, 1):
            sk.bm_cyl(bm, c + side * s * 0.42, c + side * s * 0.42 + a * 1.05, 0.025, 6, mi=0)
    for s in (-1, 1):
        for hgt in (0.55, 1.05):
            sk.bm_cyl(bm, P0 + wk - up * 0.3 + side * s * 0.42 + a * hgt, P1 + wk - up * 0.3 + side * s * 0.42 + a * hgt, 0.025, 6, mi=0)
    for k in range(1, int(L / 3.0)):                                   # 栈桥支腿（射线求地面）
        c = P0 + z * (3.0 * k)
        for s in (-1, 1):
            top = c + side * s * (0.7 if s < 0 else 1.85) - up * 0.4
            hit = bvh.ray_cast(top, -a)
            if hit[0] is None or hit[3] < 0.4:
                continue
            g = hit[0] - a * 0.4
            sk.bm_cyl(bm, top, g, 0.09, 8, mi=1)
            sk.bm_cyl(bm, g + a * 0.4, g + a * 0.05, 0.3, 12, mi=1)
            if hit[3] > 2.0:
                sk.bm_cyl(bm, top, top.lerp(g, 0.6) + z * 1.2, 0.05, 6, mi=0)
    o2 = sk.obj_from_bm("Pit_Scaffold", bm, [mt["steel"], mt["gun"]], col, sharp=40)
    sk.hard(o2, 0.006, 2, 35)
    return [o1, o2], side


def flood_mast(name, base, n, target, mt, col):
    u, v, n = frame_n(n)
    bm = bmesh.new()
    top = base + n * 6.5
    sk.bm_cyl(bm, base - n * 0.5, top, 0.16, 12, mi=0)
    sk.bm_cyl(bm, base, base + n * 0.25, 0.9, 24, mi=1)
    for k in range(3):
        d = u * math.cos(math.tau * k / 3) + v * math.sin(math.tau * k / 3)
        sk.bm_cyl(bm, base + d * 0.8 + n * 0.1, base + n * 3.0, 0.05, 6, mi=0)
    f = (Vector(target) - top).normalized()
    sd = f.cross(n).normalized()
    heads = []
    for s in (-1, 1):
        c = top + sd * s * 0.75 + n * 0.1
        sk.bm_cyl(bm, c - f * 0.35, c + f * 0.3, 0.38, 20, mi=1)
        sk.bm_cyl(bm, c + f * 0.3, c + f * 0.36, 0.32, 20, mi=2)
        heads.append(c + f * 0.4)
    sk.bm_cyl(bm, top - sd * 1.0, top + sd * 1.0, 0.08, 8, mi=0)
    o = sk.obj_from_bm(name, bm, [mt["steel"], mt["gun"], mt["flood"]], col, sharp=40)
    sk.hard(o, 0.008, 2, 35)
    return o, heads


def sparks(name, Tc, n, mat, col, rng, count=500, reach=9.0):
    """火花迹线（等效运动模糊）：半球喷溅，越远越冷越暗（顶点属性 spark_t）。"""
    bm = bmesh.new()
    lay = bm.verts.layers.float.new("spark_t")
    n = Vector(n).normalized()
    for _ in range(count):
        d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
        if d.dot(n) < 0:
            d = -d
        d = (d + n * 0.5).normalized()
        dist = 0.25 + reach * rng.random() ** 2.0
        Ls = 0.06 + 0.16 * dist * rng.uniform(0.4, 1.2)
        head = Tc + d * dist
        r = rng.uniform(0.006, 0.02)
        u = d.orthogonal().normalized()
        v = d.cross(u)
        ring = [bm.verts.new(head + (u * math.cos(k * math.pi / 2) + v * math.sin(k * math.pi / 2)) * r) for k in range(4)]
        tip, tl = bm.verts.new(head + d * r * 2.0), bm.verts.new(head - d * Ls)
        th = min(dist / reach, 1.0) * 0.6
        for vv in ring + [tip]:
            vv[lay] = th
        tl[lay] = min(th + 0.4, 1.0)
        for k in range(4):
            bm.faces.new((ring[k], ring[(k + 1) % 4], tip))
            bm.faces.new((ring[(k + 1) % 4], ring[k], tl))
    o = sk.obj_from_bm(name, bm, mat, col, smooth=False)
    return o


def light_cone(name, apex, target, angle_deg, mat, col, bvh=None, max_len=45.0):
    """沿聚光方向的有界锥形体积域（长度 = 射线命中地面距离）。"""
    apex, d = Vector(apex), (Vector(target) - Vector(apex)).normalized()
    L = max_len
    if bvh is not None:
        h = bvh.ray_cast(apex + d * 0.3, d)
        if h[0] is not None:
            L = min(max_len, h[3] + 0.3)
    R = L * math.tan(math.radians(angle_deg) * 0.5)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.02, radius2=1.0, depth=1.0,
                          matrix=Matrix.Translation((0, 0, 0.5)))
    o = sk.obj_from_bm(name, bm, mat, col, smooth=False)
    q = Vector((0, 0, 1)).rotation_difference(d)
    o.matrix_world = Matrix.Translation(apex) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((R, R, L, 1.0))
    o["sk_noexport"] = True
    o.visible_shadow = False
    return o

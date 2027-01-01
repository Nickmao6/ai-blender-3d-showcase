# 05 未来城市夜景 · 角色与道具：飞行车 / 行人剪影（撑伞）/ 路灯 / 售货机 / 垃圾桶 / 夜宵摊
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
import spacekit as sk
from spacekit.geo import bm_box, bm_cyl, bm_sphere, bm_lathe, obj_from_bm
from spacekit import hardsurf as hs

CAR_SECS = [(-2.55, 0.55, 0.16, 2.5, 0.62), (-2.45, 0.86, 0.34, 3.0, 0.64), (-2.1, 1.0, 0.45, 3.5, 0.68),
            (-1.2, 1.05, 0.52, 4.0, 0.72), (-0.3, 1.06, 0.64, 4.0, 0.8), (0.5, 1.05, 0.6, 4.0, 0.78),
            (1.2, 1.0, 0.48, 3.6, 0.7), (1.9, 0.92, 0.34, 3.2, 0.62), (2.4, 0.74, 0.2, 2.8, 0.56),
            (2.58, 0.5, 0.1, 2.5, 0.55)]


def flying_car(name, M, mats, col, sub=1, hero=False):
    """悬浮轿车（局部 +X 车头）：超椭圆放样车身（玻璃座舱、车门/引擎盖面板下陷与凸起）+ 4 个涵道推进器
    （底部辉光）+ 前灯带、贯穿式尾灯、侧面 LED、尾翼、底板。mats: [0 车漆, 1 深色饰件, 2 玻璃, 3 前灯, 4 尾灯, 5 推进辉光, 6 LED]"""
    regions = [(3, 6, 4, 13, 'window', 2), (3, 6, -3, 3, 'panel', 0), (3, 6, 14, 20, 'panel', 0),
               (6, 8, 5, 12, 'raised', 0), (1, 3, 5, 12, 'raised', 0), (1, 8, 21, 28, 'panel', 1)]
    body = hs.hull_loft(name + "_Body", CAR_SECS, 32, mats, regions, col=col)
    sk.hard(body, 0.006, 2, 30, sub=sub)
    body.matrix_world = M
    bm = bmesh.new()
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 1.55, sy * 1.22
            bm_cyl(bm, (x, y, 0.3), (x, y, 0.62), 0.38, 28, mi=1)
            bm_cyl(bm, (x, y, 0.6), (x, y, 0.66), 0.4, 28, mi=0)
            bm_cyl(bm, (x, y, 0.26), (x, y, 0.31), 0.3, 28, mi=5)
            bm_cyl(bm, (x, y, 0.255), (x, y, 0.27), 0.08, 12, mi=1)
            for k in range(4):
                a = math.pi / 4 + k * math.pi / 2
                bm_box(bm, (x + 0.17 * math.cos(a), y + 0.17 * math.sin(a), 0.29), (0.34, 0.025, 0.03),
                       Matrix.Rotation(a, 3, 'Z'), mi=1)
            bm_box(bm, (x * 0.86, y * 0.86, 0.5), (0.5, 0.3, 0.14), Matrix.Rotation(sx * sy * 0.6, 3, 'Z'), mi=1)
    for sy in (-1, 1):
        bm_box(bm, (2.43, sy * 0.48, 0.63), (0.1, 0.36, 0.045), mi=3)
        bm_box(bm, (-2.47, sy * 0.72, 0.68), (0.08, 0.06, 0.24), mi=4)
        bm_box(bm, (0.1, sy * 1.07, 0.56), (3.4, 0.02, 0.018), mi=6)
        bm_box(bm, (-2.05, sy * 0.55, 1.12), (0.75, 0.04, 0.34), Matrix.Rotation(sy * 0.25, 3, 'X'), mi=0)
    bm_box(bm, (2.53, 0.0, 0.57), (0.04, 0.8, 0.022), mi=3)
    bm_box(bm, (-2.53, 0.0, 0.7), (0.05, 1.05, 0.05), mi=4)
    bm_box(bm, (0.0, 0.0, 0.3), (3.4, 1.1, 0.08), mi=1)
    if hero:
        for sy in (-1, 1):
            for k in range(7):
                bm_box(bm, (-1.6 + k * 0.09, sy * 1.0, 0.85), (0.035, 0.08, 0.16), mi=1)
            bm_box(bm, (1.05, sy * 0.98, 1.0), (0.14, 0.12, 0.05), mi=1)
        bm_cyl(bm, (-0.6, 0, 1.4), (-0.6, 0, 1.75), 0.012, 6, mi=1)
    det = obj_from_bm(name + "_Detail", bm, mats, col, sharp=40)
    det.matrix_world = M
    return body, det


def pedestrian(name, loc, yaw, mats, col, rng, h=1.75, umbrella=False, stride=0.3, coat=True, bag=False):
    """行人剪影（局部 +X 朝前）：腿（步幅）、长外套车削、头/颈、手臂摆动；可撑伞（八骨伞面 + 伞骨 + 伞柄）。
    mats: [0 外套, 1 裤鞋, 2 皮肤/头发暗色, 3 伞面, 4 伞骨金属]"""
    s = h / 1.75
    bm = bmesh.new()
    for side, ph in ((1, stride), (-1, -stride)):
        y = side * 0.1 * s
        hip, foot = Vector((0, y, 0.92 * s)), Vector((ph * 0.32 * s, y, 0.07 * s))
        knee = (hip + foot) / 2 + Vector((0.05 * s, 0, 0))
        bm_cyl(bm, hip, knee, 0.075 * s, 10, r2=0.06 * s, mi=1)
        bm_cyl(bm, knee, foot, 0.058 * s, 10, r2=0.045 * s, mi=1)
        bm_box(bm, foot + Vector((0.06 * s, 0, -0.03 * s)), (0.26 * s, 0.1 * s, 0.08 * s), mi=1)
    low = 0.5 if coat else 0.86
    prof = [(0.0, low - 0.02), (0.2, low), (0.2, 0.9), (0.19, 1.2), (0.215, 1.38), (0.16, 1.46), (0.06, 1.5), (0.0, 1.52)]
    bm_lathe(bm, [(r * s, z * s, 0) for r, z in prof], 16, M=Matrix.Diagonal((0.62, 1.0, 1.0, 1.0)))
    bm_cyl(bm, (0, 0, 1.48 * s), (0, 0, 1.56 * s), 0.05 * s, 8, mi=2)
    bm_sphere(bm, (0.01 * s, 0, 1.65 * s), 0.105 * s, 12, 8, mi=2)
    for side in (1, -1):
        sh = Vector((0, side * 0.22 * s, 1.4 * s))
        if umbrella and side == 1:
            el, hand = sh + Vector((0.18, 0.02, -0.22)) * s, Vector((0.3, 0.1, 1.3)) * s
        else:
            sw = -side * stride * 0.6
            el, hand = sh + Vector((sw * 0.3, side * 0.03, -0.3)) * s, sh + Vector((sw * 0.7, side * 0.05, -0.6)) * s
        bm_cyl(bm, sh, el, 0.055 * s, 8, r2=0.048 * s, mi=0)
        bm_cyl(bm, el, hand, 0.048 * s, 8, r2=0.04 * s, mi=0)
    if bag:
        bm_box(bm, (-0.16 * s, 0, 1.15 * s), (0.16 * s, 0.32 * s, 0.4 * s), mi=1)
    if umbrella:
        hand = Vector((0.3, 0.1, 1.3)) * s
        top = Vector((0.22, 0.05, 2.12)) * s
        bm_cyl(bm, hand - Vector((0, 0, 0.08)) * s, top + Vector((0, 0, 0.08)), 0.012 * s, 6, mi=4)
        R = rng.uniform(0.48, 0.56) * s
        Mu = Matrix.Translation(top)
        bm_lathe(bm, [(0.0, 0.03), (R * 0.35, 0.0), (R * 0.7, -0.09 * s), (R, -0.22 * s), (R * 0.985, -0.24 * s)],
                 8, M=Mu, mi=3)
        for k in range(8):
            a = math.tau * k / 8
            bm_cyl(bm, top + Vector((R * 0.3 * math.cos(a), R * 0.3 * math.sin(a), -0.02)),
                   top + Vector((R * math.cos(a), R * math.sin(a), -0.225 * s)), 0.006, 4, mi=4)
    o = obj_from_bm(name, bm, mats, col, sharp=45)
    o.location = loc
    o.rotation_euler = (0, 0, yaw)
    return o

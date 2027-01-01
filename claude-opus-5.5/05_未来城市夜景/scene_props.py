# 05 未来城市夜景 · 街道道具：路灯 / 自动售货机 / 垃圾桶 / 夜宵摊雨棚 / 护栏 / 井盖 / 霓虹招牌支架
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from spacekit.geo import bm_box, bm_cyl, bm_sphere, bm_lathe, obj_from_bm
from spacekit import hardsurf as hs


def street_lamp(name, base, face, mats, col, h=7.5, arm=2.6):
    """路灯：底座 + 锥形灯杆 + 弯臂 + 扁平 LED 灯头（底面发光）+ 检修门。face=+1 灯臂朝 +X。mats: [0 灯杆, 1 灯头发光]"""
    bm = bmesh.new()
    bm_cyl(bm, (0, 0, 0), (0, 0, 0.6), 0.2, 16, r2=0.16)
    bm_cyl(bm, (0, 0, 0.6), (0, 0, h), 0.11, 16, r2=0.07)
    bm_box(bm, (face * 0.115, 0, 1.1), (0.02, 0.12, 0.35))
    hs.tube(bm, [(0, 0, h - 0.4), (0, 0, h + 0.2), (face * 0.6, 0, h + 0.45), (face * arm, 0, h + 0.35)], 0.06, 10, bend=0.4)
    bm_box(bm, (face * (arm + 0.1), 0, h + 0.3), (0.95, 0.34, 0.12))
    bm_box(bm, (face * (arm + 0.1), 0, h + 0.235), (0.85, 0.26, 0.02), mi=1)
    o = obj_from_bm(name, bm, mats, col, sharp=40)
    o.location = base
    return o


def vending(name, loc, yaw, mats, col):
    """自动售货机：机身 + 发光陈列窗 + 按键条 + 取货口 + 顶部灯箱。mats: [0 机身漆, 1 陈列窗发光, 2 深色饰件, 3 灯箱]"""
    bm = bmesh.new()
    bm_box(bm, (0, 0, 0.95), (0.85, 1.0, 1.9))
    bm_box(bm, (0.43, -0.08, 1.2), (0.02, 0.72, 1.1), mi=1)
    bm_box(bm, (0.43, 0.38, 1.15), (0.03, 0.14, 0.7), mi=2)
    for k in range(6):
        bm_box(bm, (0.45, 0.38, 0.9 + k * 0.09), (0.02, 0.06, 0.04), mi=3)
    bm_box(bm, (0.43, -0.05, 0.35), (0.04, 0.7, 0.22), mi=2)
    bm_box(bm, (0.43, 0, 1.8), (0.03, 0.9, 0.16), mi=3)
    bm_box(bm, (0, 0, 0.03), (0.9, 1.05, 0.06), mi=2)
    o = obj_from_bm(name, bm, mats, col, sharp=30)
    o.location, o.rotation_euler = loc, (0, 0, yaw)
    return o


def bins(name, spots, mats, col, rng):
    """垃圾桶（桶身 + 加强箍 + 桶盖）与垃圾袋。mats: [0 锈蚀金属, 1 塑料袋]"""
    bm = bmesh.new()
    for p in spots:
        p = Vector(p)
        bm_cyl(bm, p, p + Vector((0, 0, 0.95)), 0.3, 20, r2=0.33)
        for z in (0.25, 0.7):
            bm_cyl(bm, p + Vector((0, 0, z)), p + Vector((0, 0, z + 0.04)), 0.325 + z * 0.03, 20)
        bm_cyl(bm, p + Vector((0, 0, 0.95)), p + Vector((0, 0, 1.02)), 0.35, 20, r2=0.3)
        for _ in range(2):
            q = p + Vector((rng.uniform(0.35, 0.7), rng.uniform(-0.4, 0.4), 0.2))
            r = bm_sphere(bm, q, rng.uniform(0.2, 0.3), 12, 8, mi=1)
            for v in r['verts']:
                v.co.z = max(v.co.z, 0.01)
                v.co += Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * 0.03
    return obj_from_bm(name, bm, mats, col, sharp=50)


def stall(name, base, mats, col, w=3.2, d=1.6):
    """夜宵摊：柜台 + 立柱 + 斜雨棚（条纹布）+ 灯串 + 菜单灯箱 + 汤锅 + 高脚凳。
    mats: [0 不锈钢/锈蚀, 1 雨棚布, 2 暖光灯泡, 3 菜单灯箱, 4 深色木/塑料]"""
    bm = bmesh.new()
    bm_box(bm, (0, 0, 0.5), (d, w, 1.0), mi=4)
    bm_box(bm, (0, 0, 1.02), (d + 0.1, w + 0.1, 0.05))
    for sx in (-1, 1):
        for sy in (-1, 1):
            bm_cyl(bm, (sx * d * 0.5, sy * w * 0.5, 1.0), (sx * d * 0.5, sy * w * 0.5, 2.5 + 0.25 * sx), 0.03, 8)
    rot = Matrix.Rotation(math.radians(-9), 3, 'Y')
    bm_box(bm, (0.15, 0, 2.62), (d + 0.9, w + 0.4, 0.03), rot, mi=1)
    for k in range(9):
        y = -w * 0.5 + w * k / 8
        bm_sphere(bm, (d * 0.5 + 0.35, y, 2.32 - 0.06 * math.sin(math.pi * k / 8)), 0.045, 8, 5, mi=2)
    hs.tube(bm, [(d * 0.5 + 0.35, -w * 0.5, 2.4), (d * 0.5 + 0.35, 0, 2.3), (d * 0.5 + 0.35, w * 0.5, 2.4)], 0.006, 4, bend=0.8)
    bm_box(bm, (-d * 0.5 + 0.05, 0, 1.85), (0.06, w * 0.7, 0.6), mi=3)
    bm_cyl(bm, (0.1, -w * 0.25, 1.05), (0.1, -w * 0.25, 1.4), 0.24, 20)
    bm_cyl(bm, (0.1, w * 0.15, 1.05), (0.1, w * 0.15, 1.2), 0.2, 20)
    for k in range(3):
        y = -w * 0.33 + k * w * 0.33
        bm_cyl(bm, (d * 0.5 + 0.55, y, 0), (d * 0.5 + 0.55, y, 0.7), 0.025, 6, mi=4)
        bm_cyl(bm, (d * 0.5 + 0.55, y, 0.7), (d * 0.5 + 0.55, y, 0.75), 0.18, 14, mi=4)
    o = obj_from_bm(name, bm, mats, col, sharp=40)
    o.location = base
    return o


def railing(name, p0, p1, mats, col, h=1.0, posts=8):
    """人行道护栏：立柱 + 双横杆 + 黄黑警示板。mats: [0 金属, 1 警示涂装]"""
    p0, p1 = Vector(p0), Vector(p1)
    bm = bmesh.new()
    for k in range(posts + 1):
        p = p0.lerp(p1, k / posts)
        bm_cyl(bm, p, p + Vector((0, 0, h)), 0.03, 8)
    for z in (h, h * 0.55):
        bm_cyl(bm, p0 + Vector((0, 0, z)), p1 + Vector((0, 0, z)), 0.025, 8)
    for k in range(posts):
        c = p0.lerp(p1, (k + 0.5) / posts) + Vector((0, 0, h * 0.77))
        d = p1 - p0
        bm_box(bm, c, (abs(d.x) / posts * 0.85 + 0.02, abs(d.y) / posts * 0.85 + 0.02, h * 0.35), mi=1)
    return obj_from_bm(name, bm, mats, col, sharp=40)


def manholes(name, spots, mats, col, r=0.38):
    """井盖：铸铁圆盖 + 防滑凸格 + 外圈。mats: [0 铸铁]"""
    bm = bmesh.new()
    for p in spots:
        p = Vector(p)
        bm_cyl(bm, p, p + Vector((0, 0, 0.012)), r + 0.06, 32)
        bm_cyl(bm, p + Vector((0, 0, 0.012)), p + Vector((0, 0, 0.022)), r, 32)
        for i in range(-3, 4):
            for j in range(-3, 4):
                if (i * 0.1) ** 2 + (j * 0.1) ** 2 < (r * 0.85) ** 2:
                    bm_box(bm, p + Vector((i * 0.1, j * 0.1, 0.026)), (0.05, 0.05, 0.01))
    return obj_from_bm(name, bm, mats, col, sharp=40)

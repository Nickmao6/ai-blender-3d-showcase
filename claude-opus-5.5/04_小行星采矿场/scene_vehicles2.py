# 04 小行星采矿场 · 运矿拖船（VM-T 系列，约 8 m）与矿石集装箱（6 m，标准抓取桩）
import bpy, bmesh, math
from mathutils import Vector, Matrix
import spacekit as sk
from spacekit import hardsurf as hs
from scene_ship import side_frame


def build_tug(name, M, mt, col, code):
    """局部 +X 船首；返回 (对象列表, 信标局部坐标列表)。"""
    obs = []
    secs = [(-2.4, sk.chamfer_rect(1.0, 0.85, 0.3, 2)), (-2.0, sk.chamfer_rect(1.3, 1.1, 0.35, 2)),
            (1.7, sk.chamfer_rect(1.3, 1.1, 0.35, 2)), (2.45, sk.chamfer_rect(1.0, 0.8, 0.3, 2))]
    o = sk.loft(name + "_Hull", secs, [mt["tug"]], col)
    bm = bmesh.new()
    sk.bm_box(bm, Vector((2.42, 0, 0.32)), (0.12, 1.3, 0.42), mi=1)         # 风挡
    for s in (1, -1):
        sk.bm_box(bm, Vector((2.15, s * 0.9, 0.32)), (0.5, 0.1, 0.36), mi=1)
    sk.bm_box(bm, Vector((2.3, 0, -0.45)), (0.28, 2.2, 0.3), mi=2)          # 前保险杠警示带
    sk.bm_box(bm, Vector((-0.2, 0, 1.12)), (2.4, 1.6, 0.1), mi=3)           # 背部设备盖板
    o2 = sk.obj_from_bm(name + "_Trim", bm, [mt["tug"], mt["glass"], mt["haz2"], mt["gun"]], col, sharp=40)
    for ob in (o, o2):
        sk.hard(ob, 0.02, 2, 30)
        ob.matrix_world = M
        obs.append(ob)
    bm = bmesh.new()                                                       # 推进器吊架 / 喷管 / 前抓臂
    for sy in (1, -1):
        for sz in (1, -1):
            pod = Vector((-1.5, sy * 2.25, sz * 1.5))
            sk.bm_cyl(bm, Vector((-0.8, sy * 1.2, sz * 0.9)), pod, 0.13, 12, mi=0)
            sk.bm_cyl(bm, Vector((0.6, sy * 1.2, sz * 0.9)), pod, 0.1, 12, mi=0)
            sk.bm_cyl(bm, pod + Vector((0.9, 0, 0)), pod - Vector((0.7, 0, 0)), 0.38, 24, mi=0)
            sk.bm_cyl(bm, pod - Vector((0.7, 0, 0)), pod - Vector((1.2, 0, 0)), 0.24, 24, r2=0.36, cap=False, mi=1)
            for d in (Vector((0, sy, 0)), Vector((0, 0, sz))):
                sk.bm_cyl(bm, pod + d * 0.36, pod + d * 0.55, 0.06, 12, r2=0.1, cap=False, mi=1)
        a0, a1, a2 = Vector((2.3, sy * 0.75, -0.55)), Vector((3.5, sy * 0.95, -0.9)), Vector((4.0, sy * 0.55, -1.05))
        hs.tube(bm, [a0, a1, a2], 0.1, 12, 0.3, mi=0)
        sk.bm_box(bm, a2, (0.25, 0.35, 0.5), mi=0)
    o = sk.obj_from_bm(name + "_Rig", bm, [mt["gun"], mt["noz"]], col, sharp=40)
    sk.hard(o, 0.01, 2, 35)
    o.matrix_world = M
    obs.append(o)
    bm = bmesh.new()                                                       # 信标灯罩
    bl = [Vector((-1.0, 0.0, 1.32)), Vector((1.4, 0.0, 1.2))]
    sk.bm_cyl(bm, Vector((-1.0, 0, 1.15)), Vector((-1.0, 0, 1.25)), 0.16, 16, mi=0)
    sk.bm_sphere(bm, bl[0], 0.13, 16, 8, mi=1)
    sk.bm_sphere(bm, bl[1], 0.08, 12, 6, mi=2)
    o = sk.obj_from_bm(name + "_Beacons", bm, [mt["gun"], mt["amber"], mt["red"]], col, sharp=40)
    o.matrix_world = M
    obs.append(o)
    for s in (1, -1):
        y = s * 1.31
        d = sk.text_decal(f"{name}_Decal_{'L' if s > 0 else 'R'}", code, 0.42, mt["black"], side_frame(0.0, y, 0.15, s), extrude=0.003, col=col)
        d.matrix_world = M @ d.matrix_world
        obs.append(d)
    return obs, bl


def build_container(name, M, mt, col, label):
    """局部 X 长 6 m；返回 (对象列表, 信标局部坐标)。"""
    obs = []
    L, W, H = 6.0, 2.6, 2.6
    bm = bmesh.new()
    sk.bm_box(bm, Vector((0, 0, 0)), (L - 0.2, W - 0.15, H - 0.15), mi=0)
    for k in range(13):                                                     # 瓦楞加强筋
        x = -L / 2 + 0.45 + k * (L - 0.9) / 12
        for s in (1, -1):
            sk.bm_box(bm, Vector((x, s * (W / 2 - 0.05), 0)), (0.14, 0.08, H - 0.4), mi=0)
            sk.bm_box(bm, Vector((x, 0, s * (H / 2 - 0.05))), (0.14, W - 0.4, 0.08), mi=0)
    for s in (1, -1):
        sk.bm_box(bm, Vector((s * (L / 2 - 0.08), 0, 0)), (0.06, W - 0.5, H - 0.5), mi=1)
    o = sk.obj_from_bm(name + "_Shell", bm, [mt["cont"], mt["haz2"]], col, sharp=40)
    sk.hard(o, 0.01, 2, 35)
    o.matrix_world = M
    obs.append(o)
    bm = bmesh.new()                                                       # 角柱 / 边梁 / 抓取桩
    for sx in (1, -1):
        for sy in (1, -1):
            sk.bm_box(bm, Vector((sx * L / 2 - sx * 0.12, sy * (W / 2), 0)), (0.24, 0.24, H + 0.1), mi=0)
            sk.bm_box(bm, Vector((sx * L / 2 - sx * 0.12, 0, sy * H / 2)), (0.24, W + 0.1, 0.24), mi=0)
            sk.bm_box(bm, Vector((0, sx * W / 2, sy * H / 2)), (L, 0.2, 0.2), mi=0)
        sk.bm_cyl(bm, Vector((sx * L / 2, 0, 0)), Vector((sx * (L / 2 + 0.35), 0, 0)), 0.22, 20, mi=1)
        sk.bm_cyl(bm, Vector((sx * (L / 2 + 0.35), 0, 0)), Vector((sx * (L / 2 + 0.45), 0, 0)), 0.32, 20, mi=1)
    o = sk.obj_from_bm(name + "_Frame", bm, [mt["gun"], mt["steel"]], col, sharp=40)
    sk.hard(o, 0.012, 2, 35)
    o.matrix_world = M
    obs.append(o)
    bl = [Vector((sx * (L / 2 - 0.12), W / 2 - 0.12, H / 2 + 0.2)) for sx in (1, -1)]
    bm = bmesh.new()
    for p in bl:
        sk.bm_cyl(bm, p - Vector((0, 0, 0.2)), p - Vector((0, 0, 0.1)), 0.11, 16, mi=0)
        sk.bm_sphere(bm, p, 0.1, 16, 8, mi=1)
    o = sk.obj_from_bm(name + "_Beacons", bm, [mt["gun"], mt["amber"]], col, sharp=40)
    o.matrix_world = M
    obs.append(o)
    d = sk.text_decal(name + "_Decal", label, 0.34, mt["black"], side_frame(0.0, -(W / 2 + 0.006), 0.0, -1), extrude=0.003, col=col)
    d.matrix_world = M @ d.matrix_world
    obs.append(d)
    return obs, bl

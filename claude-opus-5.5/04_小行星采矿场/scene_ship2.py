# 04 小行星采矿场 · HALDIS 细节：设备箱 / 管线 / RCS / 泛光灯舱 / 信标灯罩 / 舰名标识与警示条纹
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
import spacekit as sk
from spacekit import hardsurf as hs
from scene_ship import side_frame


def nframe(p, n):
    """位置 p、局部 Z=法线 n 的坐标系。"""
    M = Vector(n).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    M.translation = p
    return M


def ship_details(M, mt, col, HW, HH, rng):
    obs = []

    def fin(o, bev=0.008):
        o.matrix_world = M
        if bev:
            sk.hard(o, bev, 2, 35)
        obs.append(o)
        return o

    bm = bmesh.new()
    for s in (1, -1):                                              # 侧面设备箱（肋框之间）
        for x0 in [-7.6 + 2.35 * i for i in range(7)]:
            for _ in range(2):
                x, z = x0 + rng.uniform(0.55, 1.8), rng.uniform(-2.0, -0.4)
                sx, sz, d = rng.uniform(0.35, 0.9), rng.uniform(0.3, 0.8), rng.uniform(0.08, 0.2)
                sk.bm_box(bm, Vector((x, s * (HW + d / 2), z)), (sx, d, sz), mi=0)
        for z in (-2.35, 2.05):                                    # 舷侧管线 + 支架
            hs.tube(bm, [(-8.6, s * (HW + 0.45), z), (9.4, s * (HW + 0.45), z), (10.4, s * (HW - 0.2), z * 0.8)], 0.09, 12, 0.5, mi=1)
            for x in [-7.6 + 2.35 * i for i in range(8)]:
                sk.bm_box(bm, Vector((x, s * (HW + 0.35), z)), (0.12, 0.22, 0.12), mi=0)
    for sx in (9.4, -8.4):                                         # 四角 RCS 推进器组
        for sy in (1, -1):
            for sz in (1, -1):
                n = Vector((0, sy, sz)).normalized()
                hs.rcs_quad(bm, nframe(Vector((sx, sy * (HW - 0.25), sz * (HH - 0.25))) + n * 0.12, n), 0, 2)
    for x in (12.0, 13.2, 14.4):                                   # 驾驶舱顶部扶手 / 天线
        sk.bm_cyl(bm, (x, -0.5, 3.0), (x, -0.5, 3.12), 0.025, 8, mi=1)
        sk.bm_cyl(bm, (x, 0.5, 3.0), (x, 0.5, 3.12), 0.025, 8, mi=1)
    hs.tube(bm, [(11.6, -0.5, 3.12), (14.8, -0.5, 3.12)], 0.025, 8, mi=1)
    hs.tube(bm, [(11.6, 0.5, 3.12), (14.8, 0.5, 3.12)], 0.025, 8, mi=1)
    sk.bm_cyl(bm, (12.0, 1.3, 2.9), (12.0, 1.3, 5.6), 0.04, 8, mi=1)
    sk.bm_cyl(bm, (12.6, -1.2, 2.9), (12.6, -1.2, 4.4), 0.05, 8, mi=1)
    fin(sk.obj_from_bm("Haldis_Greebles", bm, [mt["gun"], mt["steel"], mt["noz"]], col, sharp=40))

    # 腹部作业泛光灯舱（4 个）与钻探臂转塔基座
    bm = bmesh.new()
    flood = []
    for x, y in ((-5.5, 1.9), (0.5, -1.9), (5.0, 1.9), (8.8, -1.6)):
        c = Vector((x, y, -HH - 0.35))
        sk.bm_box(bm, c, (0.95, 0.95, 0.55), mi=0)
        sk.bm_box(bm, c + Vector((0, 0, 0.35)), (0.4, 0.4, 0.2), mi=0)
        sk.bm_cyl(bm, c + Vector((0, 0, -0.27)), c + Vector((0, 0, -0.33)), 0.36, 24, mi=1)
        for k in range(5):
            sk.bm_box(bm, c + Vector((-0.4 + 0.2 * k, 0, 0.0)), (0.05, 1.0, 0.45), mi=0)
        flood.append(c + Vector((0, 0, -0.36)))
    fin(sk.obj_from_bm("Haldis_FloodPods", bm, [mt["gun"], mt["flood"]], col, sharp=40))

    # 警示信标灯罩（琥珀色 ×4）+ 航行灯（红 / 绿）+ 腹部白色频闪
    bm = bmesh.new()
    beacons = []
    for x, y in ((9.0, HW - 0.45), (9.0, -HW + 0.45), (-8.0, HW - 0.45), (-8.0, -HW + 0.45)):
        p = Vector((x, y, HH + 0.06))
        sk.bm_cyl(bm, p, p + Vector((0, 0, 0.22)), 0.2, 20, mi=0)
        for k in range(4):
            a = math.pi * k / 4
            sk.bm_box(bm, p + Vector((0, 0, 0.42)), (0.5 * abs(math.cos(a)) + 0.03, 0.5 * abs(math.sin(a)) + 0.03, 0.04),
                      Matrix.Rotation(a, 3, 'Z'), mi=0)
        sk.bm_sphere(bm, p + Vector((0, 0, 0.36)), 0.17, 20, 10, mi=1)
        beacons.append(("amber", p + Vector((0, 0, 0.36))))
    for s, kind in ((1, "red"), (-1, "green")):
        p = Vector((-12.2, s * 10.25, 0.0))
        sk.bm_cyl(bm, p - Vector((0, s * 0.15, 0)), p, 0.1, 16, mi=0)
        sk.bm_sphere(bm, p + Vector((0, s * 0.06, 0)), 0.09, 16, 8, mi=2 if kind == "red" else 3)
        beacons.append((kind, p + Vector((0, s * 0.06, 0))))
    o = sk.obj_from_bm("Haldis_Beacons", bm, [mt["gun"], mt["amber"], mt["red"], mt["green"]], col, sharp=40)
    fin(o, 0)

    # 舷侧标识板 + 舰名 / 编号 / 公司名贴花 + 底边警示条纹
    bm = bmesh.new()
    for s in (1, -1):
        sk.bm_box(bm, Vector((0.3, s * (HW + 0.25), 0.95)), (9.6, 0.06, 1.9), mi=0)
        sk.bm_box(bm, Vector((0.3, s * (HW + 0.25), -2.62)), (17.6, 0.06, 0.5), mi=1)
        sk.bm_box(bm, Vector((14.6, s * 2.42, 0.2)), (1.6, 0.25, 0.5), mi=1)
    fin(sk.obj_from_bm("Haldis_NamePlates", bm, [mt["white"], mt["haz"]], col, sharp=40), 0.006)
    for s in (1, -1):
        tag = "L" if s > 0 else "R"
        y = s * (HW + 0.285)
        for nm, txt, size, z, x, mat in (("Name", "HALDIS", 1.25, 1.15, 0.3, "black"), ("Reg", "VMR-14", 0.42, 0.18, 2.7, "paint_r"),
                                         ("Corp", "VELLMARK ORE RECOVERY  /  DEEP-CUT CLASS", 0.2, 0.18, -2.2, "black")):
            o = sk.text_decal(f"Haldis_Decal_{nm}_{tag}", txt, size, mt[mat], side_frame(x, y, z, s), extrude=0.004, col=col)
            o.matrix_world = M @ o.matrix_world
            obs.append(o)
    return obs, flood, beacons

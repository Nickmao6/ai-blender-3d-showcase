# 03 民用航天维修平台 · 客户货运飞船 NORTHLEA FREIGHT NF-31（原创民用无人货运飞船，船体局部 +X = 前→后，+Z = 上）
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
import spacekit as sk
from spacekit import hardsurf as hs
from scene_parts import basis, frame

TAU = math.tau
N_SEG = 48
X_RINGS = [0.0, 0.3, 0.55, 1.15] + [1.8 + 0.85 * i for i in range(11)] + [10.8]


def ring_dims(x):
    if x < 0.2:
        return 0.92, 0.92, 2.0
    if x < 0.4:
        return 1.0, 1.0, 2.0
    if x < 0.6:
        return 1.55, 1.5, 2.3
    if x < 1.2:
        return 2.0, 1.9, 2.6
    if x > 10.5:
        return 2.05, 1.95, 2.7
    return 2.15, 2.05, 2.8


def build_ship(M, mt, col, rng):
    """返回 (objs, info)。info: bay（检修舱口中心/法线，世界坐标）、lights（导航灯）、vent（排气口）。"""
    objs = []
    W = lambda p: M @ Vector(p)
    R3 = M.to_3x3()
    secs = [(x,) + ring_dims(x) + (0.0,) for x in X_RINGS]
    regions = [(5, 6, 0, N_SEG, 'raised', 2), (11, 13, 21, 28, 'window', 3)]
    used = {(k, i % N_SEG) for k in range(11, 13) for i in range(21, 28)} | {(5, i) for i in range(N_SEG)}
    for k0 in (6, 8, 10, 12):
        for i0 in range(0, N_SEG, 4):
            cells = {(k, i % N_SEG) for k in range(k0, k0 + 2) for i in range(i0, i0 + 3)}
            if cells & used or rng.random() < 0.35 or 7 <= i0 <= 16:
                continue
            used |= cells
            regions.append((k0, k0 + 2, i0, i0 + 3, rng.choice(('panel', 'panel', 'raised')), rng.choice((0, 0, 3))))
    hull = hs.hull_loft("OSP_CargoShip_Client", secs, N_SEG, [mt["ship_white"], mt["bay_dark"], mt["ship_orange"], mt["ship_grey"]],
                        regions, col=col)
    hull.matrix_world = M
    sk.hard(hull, 0.015, 2, 30)
    objs.append(hull)

    # 对接环（x<0，与平台对接节点相连）
    bm = bmesh.new()
    Md = frame((0.0, 0, 0), (-1, 0, 0), (0, 0, 1))
    sk.bm_lathe(bm, [(0.0, 0.0), (0.8, 0.0), (0.8, 0.35), (0.92, 0.4), (0.92, 0.52), (0.7, 0.56), (0.66, 0.5), (0.0, 0.5)], 48, Md)
    for k in range(3):
        a = TAU * k / 3 + 0.5
        p = Md @ Vector((0.72 * math.cos(a), 0.72 * math.sin(a), 0.68))
        sk.bm_box(bm, p, (0.26, 0.24, 0.3), Md.to_3x3() @ Matrix.Rotation(a, 3, 'Z'), mi=0)
    o = sk.obj_from_bm("OSP_CargoShip_DockingCollar", bm, [mt["joint"]], col, sharp=35)
    o.matrix_world = M
    sk.hard(o, 0.01, 2, 35)
    objs.append(o)

    # 服务舱：金色 MLI 隔热层 + 尾部隔板 + 4 组 RCS
    bm = bmesh.new()
    sk.bm_cyl(bm, (10.75, 0, 0), (13.4, 0, 0), 1.92, 64, mi=0)
    sk.bm_cyl(bm, (13.4, 0, 0), (13.55, 0, 0), 1.75, 64, mi=1)
    for k in range(8):
        a = TAU * k / 8
        sk.bm_cyl(bm, (10.75, 1.94 * math.cos(a), 1.94 * math.sin(a)), (13.4, 1.94 * math.cos(a), 1.94 * math.sin(a)), 0.04, 8, mi=1)
    for a in (0.0, TAU / 4, TAU / 2, 3 * TAU / 4):
        n = Vector((0, math.cos(a + 0.4), math.sin(a + 0.4)))
        hs.rcs_quad(bm, frame(Vector((12.1, 0, 0)) + n * 1.9, n, (1, 0, 0)), 1, 2)
    o = sk.obj_from_bm("OSP_CargoShip_ServiceModule", bm, [mt["mli_gold"], mt["joint"], mt["noz"]], col, sharp=35)
    o.matrix_world = M
    sk.mod_bevel(o, 0.01, 2, 35)
    objs.append(o)
    for j, y in enumerate((-0.75, 0.75)):
        nz = sk.bell_nozzle(f"OSP_CargoShip_Engine_{j + 1}", 0.17, 0.55, 1.15, segs=64, mats=[mt["noz"], mt["noz_in"]],
                            M=M @ frame((14.0, y, 0.0), (-1, 0, 0), (0, 0, 1)), col=col)
        objs.append(nz)

    # 太阳翼 ×2（服务舱两侧）
    for s, nm in ((1, "L"), (-1, "R")):
        Mw = M @ frame((12.1, s * 1.95, 0.0), (0, 0, 1), (0, s, 0))
        w = sk.solar_wing(f"OSP_CargoShip_SolarWing_{nm}", 4, 1.5, 1.7, [mt["cells"], mt["frame_dark"]], gap=0.08, t=0.035, M=Mw, col=col)
        objs.append(w)

    # 外挂货盘 + 3 个货柜（船背 +Z）
    bm = bmesh.new()
    zt = 2.05
    for x0, x1 in ((4.5, 10.1),):
        for y in (-0.9, 0.9):
            sk.bm_box(bm, Vector(((x0 + x1) / 2, y, zt + 0.1)), (x1 - x0, 0.16, 0.22), mi=0)
        for x in [x0 + (x1 - x0) * i / 6 for i in range(7)]:
            sk.bm_box(bm, Vector((x, 0, zt + 0.1)), (0.14, 1.96, 0.18), mi=0)
            for y in (-0.9, 0.9):
                sk.bm_cyl(bm, (x, y, zt - 0.1), (x, y, zt + 0.02), 0.06, 10, mi=1)
    o = sk.obj_from_bm("OSP_CargoShip_Pallet", bm, [mt["steel"], mt["joint"]], col, sharp=40)
    o.matrix_world = M
    sk.hard(o, 0.01, 2, 40)
    objs.append(o)
    for j, (x, c, h) in enumerate(((5.45, "cont_teal", 1.25), (7.3, "cont_orange", 1.45), (9.15, "cont_teal", 1.1))):
        bm = bmesh.new()
        sk.bm_box(bm, Vector((x, 0, zt + 0.22 + h / 2)), (1.7, 1.9, h), mi=0)
        for xx in (x - 0.86, x + 0.86):                      # 角柱 + 系固点
            for y in (-0.96, 0.96):
                sk.bm_box(bm, Vector((xx, y, zt + 0.22 + h / 2)), (0.1, 0.1, h + 0.04), mi=1)
        for k in range(5):
            sk.bm_box(bm, Vector((x - 0.6 + 0.3 * k, -0.955, zt + 0.22 + h / 2)), (0.06, 0.03, h * 0.86), mi=1)
        sk.bm_box(bm, Vector((x, -0.96, zt + 0.32)), (1.5, 0.02, 0.12), mi=2)
        o = sk.obj_from_bm(f"OSP_CargoShip_Container_{'ABC'[j]}", bm, [mt[c], mt["steel"], mt["haz"]], col, sharp=35)
        o.matrix_world = M
        sk.hard(o, 0.02, 2, 35)
        objs.append(o)

    # 检修舱口内部（凹槽内的管线 / 设备 / 线束）——机械臂 A 正在作业
    bay_c = Vector((8.6, -2.07, 0.0))
    bm = bmesh.new()
    Mb = frame(bay_c, (0, -1, 0), (1, 0, 0))
    hs.greebles(bm, [Mb @ Matrix.Translation((rng.uniform(-0.6, 0.6), rng.uniform(-0.45, 0.45), 0)) for _ in range(9)], rng,
                size=(0.12, 0.35), h=(0.03, 0.07), mi=0)
    for k in range(4):
        y = -0.35 + 0.23 * k
        hs.tube(bm, [Mb @ Vector((-0.75, y, 0.03)), Mb @ Vector((-0.2, y + 0.05, 0.05)), Mb @ Vector((0.75, y, 0.03))], 0.022, 8, mi=1)
    sk.bm_cyl(bm, Mb @ Vector((0.1, 0.12, 0.0)), Mb @ Vector((0.1, 0.12, 0.09)), 0.16, 24, mi=2)
    o = sk.obj_from_bm("OSP_CargoShip_AccessBay", bm, [mt["joint"], mt["hose"], mt["chrome"]], col, sharp=40)
    o.matrix_world = M
    objs.append(o)

    # 天线 / 导航灯 / 排气口
    bm = bmesh.new()
    sk.bm_cyl(bm, (2.5, 0.0, 2.0), (2.5, 0.0, 3.6), 0.02, 8, mi=0)
    sk.bm_sphere(bm, Vector((2.5, 0.0, 3.62)), 0.04, 10, 6, mi=0)
    sk.bm_cyl(bm, (3.2, 0.6, 1.95), (3.2, 0.6, 2.4), 0.07, 16, mi=0)
    sk.bm_cyl(bm, (6.0, 0.0, -2.0), (6.0, 0.0, -2.35), 0.12, 16, mi=0)          # 推进剂排放阀
    sk.bm_cyl(bm, (6.0, 0.0, -2.35), (6.0, 0.0, -2.45), 0.07, 16, r2=0.1, cap=False, mi=0)
    lights = []
    for nm, p, n in (("red", (1.4, 2.1, 0.0), (0, 1, 0)), ("green", (1.4, -2.1, 0.0), (0, -1, 0)), ("white", (10.6, 0.0, 2.0), (0, 0, 1))):
        q = Vector(p) + Vector(n) * 0.05
        sk.bm_cyl(bm, Vector(p), q, 0.06, 12, mi=0)
        sk.bm_sphere(bm, q + Vector(n) * 0.03, 0.045, 12, 6, mi={"red": 1, "green": 2, "white": 3}[nm])
        lights.append((nm, W(q + Vector(n) * 0.12)))
    o = sk.obj_from_bm("OSP_CargoShip_Antennas", bm, [mt["joint"], mt["beacon_r"], mt["beacon_g"], mt["beacon_w"]], col, sharp=40)
    o.matrix_world = M
    objs.append(o)

    # 舰名与标识贴花（-Y 侧，朝向平台外侧）
    for nm, txt, sz, x, z in (("Name", "NORTHLEA FREIGHT", 0.34, 5.6, 0.95), ("Reg", "NF-31   UNCREWED CARGO", 0.16, 5.6, 0.6),
                              ("Svc", "SERVICE ACCESS  B-4", 0.1, 8.6, 0.72)):
        d = sk.text_decal(f"OSP_CargoShip_Decal_{nm}", txt, sz, mt["decal_dark"],
                          M @ frame((x, -2.157, z), (0, -1, 0), (1, 0, 0)), col=col)
        objs.append(d)
    info = {"bay": W(bay_c + Vector((0, -0.02, 0))), "bay_n": (R3 @ Vector((0, -1, 0))).normalized(),
            "lights": lights, "vent": W((6.0, 0.0, -2.45)), "vent_dir": (R3 @ Vector((0.15, -0.35, -1))).normalized(),
            "engine": [W((15.2, y, 0)) for y in (-0.75, 0.75)]}
    return objs, info

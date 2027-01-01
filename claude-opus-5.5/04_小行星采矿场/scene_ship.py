# 04 小行星采矿场 · 主采矿船 VMR-14 HALDIS（原创设计，局部坐标：+X 船首，+Z 背部，-Z 腹部朝向小行星）
# 结构：驾驶舱（上视风挡 + 下视作业窗）→ 储矿舱（箱形，加强肋框 + 背部舱门）→ 反应堆/推进段（散热板）→ 3 台钟形发动机
import bpy, bmesh, math
from mathutils import Vector, Matrix
import spacekit as sk
from spacekit import hardsurf as hs

TAU = math.tau


def lathe_x(name, prof, x0, segs, mats, col, sharp=35):
    Mx = Matrix.Translation((x0, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
    return sk.lathe(name, prof, segs, mats, M=Mx, col=col, sharp=sharp)


def side_frame(x, y, z, side):
    """船体侧面（y=±）贴花坐标系：局部 Z 朝外，从该侧看文字正向。"""
    if side > 0:
        R = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0))).transposed()
    else:
        R = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0))).transposed()
    M = R.to_4x4()
    M.translation = (x, y, z)
    return M


def build_ship(M, mt, col):
    """M: 船体世界矩阵。返回 {对象列表, 关键点（局部坐标）}。"""
    obs = []
    HW, HH = 3.2, 3.0                                             # 储矿舱半宽 / 半高

    def fin(o, bev=None, sub=0):
        o.matrix_world = M
        if bev:
            sk.hard(o, bev, 2, 30, sub=sub)
        obs.append(o)
        return o

    # 储矿舱主体（倒角方截面放样）
    secs = [(-9.0, sk.chamfer_rect(2.7, 2.5, 0.6, 3)), (-8.3, sk.chamfer_rect(HW, HH, 0.7, 3)),
            (9.6, sk.chamfer_rect(HW, HH, 0.7, 3)), (10.6, sk.chamfer_rect(2.6, 2.4, 0.6, 3))]
    fin(sk.loft("Haldis_OreHold", secs, mt["ochre"], col), 0.04)
    # 驾驶舱：超椭圆放样 + 上视风挡 / 下视作业窗 / 侧窗
    BR = [(10.3, 2.4, 2.2, 3.0, 0.7), (11.2, 2.55, 2.35, 3.0, 0.7), (12.4, 2.55, 2.35, 3.0, 0.7), (13.6, 2.55, 2.35, 3.0, 0.7),
          (14.8, 2.5, 2.3, 3.0, 0.7), (15.8, 2.35, 2.1, 2.9, 0.7), (16.6, 2.05, 1.8, 2.8, 0.65), (17.2, 1.65, 1.42, 2.7, 0.6),
          (17.6, 1.15, 0.98, 2.6, 0.55)]
    reg = [(5, 7, 7, 10, 'window', 2), (5, 7, 10, 14, 'window', 2), (5, 7, 14, 17, 'window', 2),
           (5, 7, 31, 35, 'window', 2), (5, 7, 35, 38, 'window', 2), (5, 7, 38, 42, 'window', 2),
           (3, 5, 2, 5, 'window', 2), (3, 5, 19, 22, 'window', 2),
           (1, 3, 8, 16, 'raised', 3), (1, 3, 26, 34, 'panel', 0), (1, 3, 40, 46, 'panel', 0), (3, 4, 26, 32, 'raised', 3)]
    fin(hs.hull_loft("Haldis_Bridge", BR, 48, [mt["ochre"], mt["dark"], mt["glass"], mt["gun"]], reg, cap0=False, col=col), 0.02, 1)
    # 反应堆 / 推进段（车削）
    prof = [(0.0, 0.0), (2.3, 0.0), (2.55, -0.3), (2.55, -1.2), (2.65, -1.3), (2.65, -1.6), (2.55, -1.7), (2.55, -5.4),
            (2.25, -5.9), (1.7, -6.3), (0.0, -6.3)]
    fin(lathe_x("Haldis_ReactorSection", prof, -9.0, 96, mt["gun"], col), 0.02)
    # 3 台主发动机
    for j, (y, z) in enumerate(((0.0, 1.15), (1.05, -0.65), (-1.05, -0.65))):
        o = sk.bell_nozzle(f"Haldis_Engine_{j + 1}", 0.55, 1.45, 3.0, segs=96, mats=[mt["noz"], mt["noz_in"]], col=col)
        o.matrix_world = M @ Matrix.Translation((-15.3 - 1.79, y, z)) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
        sk.mod_subsurf(o, 1)
        obs.append(o)
    # 散热板（两侧展开）
    for s in (1, -1):
        o = sk.radiator(f"Haldis_Radiator_{'L' if s > 0 else 'R'}", 7.5, 3.2, 12, [mt["rad"], mt["steel"]], t=0.05, col=col)
        o.matrix_world = M @ Matrix.Translation((-12.2, s * 2.6, 0.0)) @ Matrix.Rotation(s * math.pi / 2, 4, 'Z')
        sk.hard(o, 0.006, 2, 35)
        obs.append(o)
    # 背部桁架 + 通信天线
    o = sk.truss("Haldis_DorsalTruss", 19.0, 0.45, 12, 0.07, 0.035, mt["steel"], col=col)
    o.matrix_world = M @ Matrix.Translation((-8.5, 0, HH + 0.75)) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
    obs.append(o)
    o = sk.dish("Haldis_Dish", 1.3, 0.75, [mt["white"], mt["steel"]], segs=96, col=col)
    o.matrix_world = M @ Matrix.Translation((-4.0, 0, HH + 2.6)) @ Matrix.Rotation(-0.6, 4, 'Y') @ Matrix.Rotation(0.4, 4, 'X')
    obs.append(o)
    # 储矿舱加强肋框 + 背部舱门（警示边框）+ 铆钉
    bm = bmesh.new()
    xs = [-7.6 + 2.35 * i for i in range(8)]
    for x in xs:
        for (cy, cz, sy, sz) in ((HW + 0.1, 0, 0.22, 2 * HH - 0.9), (-HW - 0.1, 0, 0.22, 2 * HH - 0.9),
                                 (0, HH + 0.1, 2 * HW - 0.9, 0.22), (0, -HH - 0.1, 2 * HW - 0.9, 0.22)):
            sk.bm_box(bm, Vector((x, cy, cz)), (0.4, sy, sz), mi=0)
        for sy in (1, -1):
            for sz in (1, -1):
                sk.bm_box(bm, Vector((x, sy * (HW - 0.12), sz * (HH - 0.12))), (0.4, 0.55, 0.55),
                          Matrix.Rotation(sy * sz * math.pi / 4, 3, 'X'), mi=0)
    for x0, x1 in zip(xs[:-1], xs[1:]):
        if x1 > 6:
            continue
        for sy in (1, -1):
            c = Vector(((x0 + x1) / 2, sy * 1.15, HH + 0.06))
            sk.bm_box(bm, c, (x1 - x0 - 0.55, 1.95, 0.12), mi=1)
            sk.bm_box(bm, c + Vector((0, 0, 0.07)), (x1 - x0 - 0.85, 1.65, 0.06), mi=2)
            sk.bm_cyl(bm, Vector((x0 + 0.4, sy * 0.12, HH + 0.12)), Vector((x1 - 0.4, sy * 0.12, HH + 0.12)), 0.09, 12, mi=0)
    fin(sk.obj_from_bm("Haldis_HoldFrames", bm, [mt["gun"], mt["haz"], mt["ochre"]], col, sharp=40), 0.015)
    pts = []
    for x in xs:
        for zz in [-HH + 0.6 + 0.45 * k for k in range(int((2 * HH - 1.2) / 0.45) + 1)]:
            for sy in (1, -1):
                pts.append((Vector((x + sy * 0.0, sy * (HW + 0.21), zz)), Vector((0, sy, 0))))
    o = sk.rivets("Haldis_Rivets", pts, r=0.035, h=0.03, mat=mt["steel"], col=col)
    fin(o)
    return obs, HW, HH

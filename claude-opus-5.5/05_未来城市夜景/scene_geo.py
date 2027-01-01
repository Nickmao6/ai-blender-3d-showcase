# 05 未来城市夜景 · 几何工具：街边楼（立面设备）/ 远景摩天楼 / 霓虹灯管文字 / 悬垂电缆 / 雨丝 / 体积域 / 灯光
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
import spacekit as sk
from spacekit.geo import bm_box, bm_cyl, bm_sphere, obj_from_bm
from spacekit import hardsurf as hs


def building(name, origin, w, d, h, mats, col, rng, face=1, fl=3.4, bay=1.8, ac=10, pipes=2, balc=0,
             ledge=3, roof=True, antenna=False, shop=True):
    """街边楼（局部坐标，原点在楼角）。face=+1：临街面在局部 x=w（街道左侧楼）；-1：x=0（右侧楼）。
    mats: [0 立面, 1 深色金属, 2 锈蚀金属(空调/管道), 3 屋顶, 4 航空障碍灯, 5 店面橱窗, 6 雨棚]"""
    bm = bmesh.new()
    bm_box(bm, (w / 2, d / 2, h / 2), (w, d, h), mi=0)
    sx = w if face > 0 else 0.0
    n = float(face)
    for k in range(1, int(h / fl / ledge) + 1):                    # 楼板挑檐（每 ledge 层）
        z = k * fl * ledge
        if z < h - 1:
            bm_box(bm, (sx + n * 0.12, d / 2, z), (0.24, d + 0.1, 0.16), mi=1)
    for (a, b_) in ((0.0, 0.0), (0.0, d), (w, 0.0), (w, d)):           # 墙角竖向金属包边
        bm_box(bm, (a, b_, h / 2), (0.3, 0.3, h), mi=1)
    bm_box(bm, (w / 2, d / 2, h + 0.5), (w + 0.2, d + 0.2, 0.12), mi=1)  # 女儿墙压顶
    nb, nf = int(d / bay), int(h / fl)
    used = set()
    for _ in range(ac):                                            # 空调外机（壳体 + 风扇 + 支架）
        i, j = rng.randrange(nb), rng.randrange(2, max(3, nf - 1))
        if (i, j) in used:
            continue
        used.add((i, j))
        y, z = (i + 0.5) * bay, j * fl + 0.5
        c = Vector((sx + n * 0.28, y, z))
        bm_box(bm, c, (0.5, 0.82, 0.56), mi=2)
        bm_cyl(bm, c + Vector((n * 0.25, 0.12, 0)), c + Vector((n * 0.28, 0.12, 0)), 0.2, 16, mi=1)
        bm_cyl(bm, c + Vector((n * 0.27, 0.12, 0)), c + Vector((n * 0.29, 0.12, 0)), 0.05, 8, mi=2)
        for dy in (-0.32, 0.32):
            bm_box(bm, (sx + n * 0.28, y + dy, z - 0.3), (0.56, 0.04, 0.04), mi=1)
        if rng.random() < 0.6:                                     # 冷凝水管
            bm_cyl(bm, c + Vector((0, -0.38, -0.28)), Vector((sx + n * 0.06, y - 0.38, max(0.3, z - rng.uniform(1.5, 6)))), 0.018, 6, mi=1)
    for p in range(pipes):                                         # 立管 + 管卡
        y = rng.uniform(0.6, d - 0.6)
        x0 = sx + n * 0.16
        bm_cyl(bm, (x0, y, 0.2), (x0, y, h - 0.3), rng.uniform(0.05, 0.09), 10, mi=2)
        for z in range(2, int(h), 3):
            bm_box(bm, (sx + n * 0.08, y, z), (0.16, 0.22, 0.05), mi=1)
    for _ in range(balc):                                          # 阳台：楼板 + 栏杆
        i, j = rng.randrange(max(1, nb - 2)), rng.randrange(2, max(3, nf - 1))
        y, z, L = (i + 0.5) * bay, j * fl + 0.15, bay * 2 - 0.2
        bm_box(bm, (sx + n * 0.6, y + bay / 2, z), (1.2, L, 0.14), mi=1)
        bm_box(bm, (sx + n * 1.18, y + bay / 2, z + 1.0), (0.05, L, 0.05), mi=1)
        for t in range(9):
            bm_box(bm, (sx + n * 1.18, y + bay / 2 - L / 2 + L * t / 8, z + 0.5), (0.03, 0.03, 1.0), mi=1)
    if shop:                                                       # 底商：内凹橱窗 + 门楣 + 雨棚
        bm_box(bm, (sx + n * 0.02, d / 2, 2.1), (0.06, d - 1.2, 3.6), mi=5)
        bm_box(bm, (sx + n * 0.15, d / 2, 4.2), (0.3, d, 0.6), mi=1)
        for t in range(int(d / 4.0) + 1):
            bm_box(bm, (sx + n * 0.08, 0.6 + t * (d - 1.2) / max(1, int(d / 4.0)), 2.1), (0.16, 0.14, 3.6), mi=1)
        rot = Matrix.Rotation(n * math.radians(14), 3, 'Y')
        bm_box(bm, (sx + n * 0.95, d * 0.5, 4.75), (1.9, d * 0.7, 0.05), rot, mi=6)
    if roof:                                                       # 屋顶设备：机房、水箱、风机
        bm_box(bm, (w * 0.3, d * 0.3, h + 1.5), (w * 0.3, d * 0.25, 3.0), mi=3)
        bm_cyl(bm, (w * 0.7, d * 0.7, h), (w * 0.7, d * 0.7, h + 3.2), 1.4, 20, mi=2)
        for t in range(3):
            bm_box(bm, (w * 0.65, d * (0.2 + 0.12 * t), h + 0.6), (1.4, 1.0, 1.0), mi=2)
    if antenna:                                                    # 天线桅杆 + 航空障碍灯
        top = h + rng.uniform(8, 14)
        bm_cyl(bm, (w * 0.3, d * 0.3, h + 3.0), (w * 0.3, d * 0.3, top), 0.12, 8, r2=0.05, mi=1)
        for t in range(3):
            z = h + 4 + t * (top - h - 5) / 3
            bm_box(bm, (w * 0.3, d * 0.3, z), (1.6 - t * 0.4, 0.05, 0.05), mi=1)
        bm_sphere(bm, (w * 0.3, d * 0.3, top + 0.15), 0.22, 12, 6, mi=4)
        for (a, b_) in ((0.2, 0.2), (w - 0.2, d - 0.2)):
            bm_sphere(bm, (a, b_, h + 0.75), 0.16, 10, 5, mi=4)
    o = obj_from_bm(name, bm, mats, col, sharp=30)
    o.location = origin
    return o

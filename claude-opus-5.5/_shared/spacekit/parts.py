# spacekit.parts — 航天器预制件：桁架、铆钉、RCS、喷管、抛物面天线、太阳翼、散热器、贴花
import bpy, bmesh, math
from mathutils import Vector, Matrix
from .geo import bm_cyl, bm_box, bm_lathe, bm_sphere, obj_from_bm, TAU


def place(o, M):
    o.matrix_world = M
    return o


def truss(name, length, w, bays, rl, rb, mat, M=Matrix(), segs=10, col=None):
    """方形桁架（局部 Z 向）：4 根主弦 + 每节框架 + 交替斜撑。"""
    bm = bmesh.new()
    cs = [(w, w), (-w, w), (-w, -w), (w, -w)]
    for x, y in cs:
        bm_cyl(bm, (x, y, 0), (x, y, length), rl, segs)
    for k in range(bays + 1):
        z = length * k / bays
        for i in range(4):
            a, b = cs[i], cs[(i + 1) % 4]
            bm_cyl(bm, (a[0], a[1], z), (b[0], b[1], z), rb * 1.2, segs - 2)
        if k < bays:
            z2 = length * (k + 1) / bays
            for i in range(4):
                a, b = cs[i], cs[(i + 1) % 4]
                p, q = ((a, z), (b, z2)) if (k + i) % 2 == 0 else ((b, z), (a, z2))
                bm_cyl(bm, (p[0][0], p[0][1], p[1]), (q[0][0], q[0][1], q[1]), rb, segs - 4)
    return place(obj_from_bm(name, bm, mat, col, sharp=50), M)


def ring_pts(center, axis, radius, count, phase=0.0):
    """圆周铆钉点：返回 [(位置, 外法线)]，axis 为单位向量。"""
    ax = Vector(axis).normalized()
    u = ax.orthogonal().normalized()
    v = ax.cross(u)
    out = []
    for i in range(count):
        a = TAU * i / count + phase
        n = u * math.cos(a) + v * math.sin(a)
        out.append((Vector(center) + n * radius, n))
    return out


def line_pts(p0, p1, count, normal):
    p0, p1 = Vector(p0), Vector(p1)
    return [(p0.lerp(p1, (i + 0.5) / count), Vector(normal)) for i in range(count)]


def rivets(name, pts, r=0.012, h=0.008, mat=None, segs=8, col=None):
    bm = bmesh.new()
    for p, n in pts:
        n = Vector(n).normalized()
        bm_cyl(bm, p - n * h * 0.4, p + n * h * 0.6, r, segs, r2=r * 0.55)
    return obj_from_bm(name, bm, mat, col, sharp=60)


def bell_nozzle(name, rt, re, L, rc=None, lc=None, th=None, segs=96, mats=None, M=Matrix(), col=None):
    """钟形喷管（局部 -Z 喷出）：燃烧室 + 喉部 + 抛物线钟罩；外壁 mi0，内壁 mi1（炽热）。"""
    rc = rc or rt * 1.7
    lc = lc or rt * 2.4
    th = th or re * 0.02
    prof = [(0.0, lc + rc * 0.5, 0), (rc * 0.7, lc + rc * 0.42, 0), (rc, lc, 0), (rc, rt * 1.2, 0)]
    for i in range(1, 6):                       # 收敛段
        t = i / 6
        prof.append((rc + (rt - rc) * (1 - math.cos(t * math.pi / 2)) ** 0.8, rt * 1.2 * (1 - t), 0))
    P0, P1, P2 = Vector((rt, 0.0)), Vector((rt + (re - rt) * 0.62, -L * 0.38)), Vector((re, -L))
    bell = [((1 - t) ** 2 * P0 + 2 * (1 - t) * t * P1 + t * t * P2) for t in [i / 24 for i in range(25)]]
    prof += [(p.x + th, p.y, 0) for p in bell]
    prof += [(re + th * 2.5, -L, 0), (re + th * 2.5, -L - th * 1.5, 0), (re, -L - th * 1.5, 1)]
    prof += [(p.x, p.y, 1) for p in reversed(bell)]
    prof += [(rt * 0.6, rt * 0.4, 1), (0.0, rt * 0.6, 1)]
    bm = bmesh.new()
    bm_lathe(bm, prof, segs)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return place(obj_from_bm(name, bm, mats, col, sharp=30), M)


def dish(name, R, f, mats, M=Matrix(), segs=96, struts=3, col=None):
    """抛物面天线：反射面 mi0，背面/支架 mi1；焦点处馈源 + 支撑杆 + 背部肋条。"""
    th = R * 0.025
    front = [(R * i / 20, (R * i / 20) ** 2 / (4 * f), 0) for i in range(21)]
    prof = front + [(R * 1.015, R * R / (4 * f) - th * 0.5, 1)]
    prof += [(R * i / 20, (R * i / 20) ** 2 / (4 * f) - th, 1) for i in range(20, -1, -1)]
    bm = bmesh.new()
    bm_lathe(bm, prof, segs)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    zr = R * R / (4 * f)
    for i in range(struts):
        a = TAU * i / struts + 0.3
        bm_cyl(bm, (R * 0.97 * math.cos(a), R * 0.97 * math.sin(a), zr), (0, 0, f * 0.97), R * 0.012, 8, mi=1)
    bm_cyl(bm, (0, 0, f * 0.92), (0, 0, f * 1.06), R * 0.05, 24, r2=R * 0.09, mi=1)
    for i in range(12):                         # 背部径向肋条（沿抛物面分段）
        a = TAU * i / 12
        for j in range(6):
            r = R * 0.95 * (j + 0.5) / 6
            s = math.atan(r / (2 * f))
            rot = Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(-s, 3, 'Y')
            bm_box(bm, (r * math.cos(a), r * math.sin(a), r * r / (4 * f) - th * 2.2),
                   (R * 0.95 / 6 / math.cos(s) + th, R * 0.02, th * 2.4), rot, mi=1)
    bm_cyl(bm, (0, 0, -th), (0, 0, -R * 0.25), R * 0.08, 24, mi=1)
    return place(obj_from_bm(name, bm, mats, col, sharp=40), M)


def solar_wing(name, n, pw, pl, mats, gap=0.06, t=0.03, M=Matrix(), col=None):
    """太阳翼（局部 +X 展开，面板位于 XY 平面）：电池面 mi0，边框/铰链/桅杆 mi1。"""
    bm = bmesh.new()
    x = gap
    for i in range(n):
        cx = x + pl / 2
        bm_box(bm, (cx, 0, 0), (pl, pw, t), mi=0)
        for s in (-1, 1):
            bm_box(bm, (cx, s * (pw / 2 + 0.015), 0), (pl + 0.03, 0.03, t * 1.6), mi=1)
            bm_box(bm, (x - 0.015 if s < 0 else x + pl + 0.015, 0, 0), (0.03, pw + 0.06, t * 1.6), mi=1)
            bm_cyl(bm, (x - gap / 2, s * pw * 0.3 - 0.05, 0), (x - gap / 2, s * pw * 0.3 + 0.05, 0), 0.025, 10, mi=1)
        x += pl + gap
    bm_cyl(bm, (0, 0, -t * 1.5), (x, 0, -t * 1.5), 0.035, 12, mi=1)
    return place(obj_from_bm(name, bm, mats, col, sharp=40), M)


def radiator(name, L, W, ribs, mats, t=0.025, M=Matrix(), col=None):
    """散热板（局部 X 长、Y 宽）：面板 mi0，冷却管与边框 mi1。"""
    bm = bmesh.new()
    bm_box(bm, (L / 2, 0, 0), (L, W, t), mi=0)
    for i in range(ribs):
        y = -W / 2 + W * (i + 0.5) / ribs
        for s in (-1, 1):
            bm_cyl(bm, (0, y, s * t * 0.6), (L, y, s * t * 0.6), t * 0.45, 8, mi=1)
    for y in (-W / 2, W / 2):
        bm_cyl(bm, (0, y, 0), (L, y, 0), t * 1.1, 10, mi=1)
    bm_cyl(bm, (0, -W / 2, 0), (0, W / 2, 0), t * 1.6, 12, mi=1)
    return place(obj_from_bm(name, bm, mats, col, sharp=40), M)


def text_decal(name, text, size, mat, M=Matrix(), extrude=0.0015, font=None, col=None):
    """文字贴花：字体曲线 → 网格（局部 XY 平面，+Z 朝外）。"""
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body, cu.size, cu.extrude = text, size, extrude
    cu.align_x, cu.align_y = 'CENTER', 'CENTER'
    if font:
        try:
            cu.font = bpy.data.fonts.load(font, check_existing=True)
        except Exception:
            pass
    tmp = bpy.data.objects.new(name + "_tmp", cu)
    bpy.context.scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    o = bpy.data.objects.new(name, me)
    (col or bpy.context.scene.collection).objects.link(o)
    me.materials.clear()
    me.materials.append(mat)
    return place(o, M)

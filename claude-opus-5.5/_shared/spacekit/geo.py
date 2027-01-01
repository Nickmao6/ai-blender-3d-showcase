# spacekit.geo — 网格构建：bmesh 图元、车削、放样、管件、修改器
import bpy, bmesh, math
from mathutils import Vector, Matrix

TAU = math.tau


def coll(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    p = parent or bpy.context.scene.collection
    if c.name not in p.children:
        p.children.link(c)
    return c


def obj_from_bm(name, bm, mats=None, col=None, smooth=True, sharp=32.0):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    (col or bpy.context.scene.collection).objects.link(o)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats] if mats else []):
        me.materials.append(m)
    if smooth:
        me.shade_smooth()
        if sharp:
            me.set_sharp_from_angle(angle=math.radians(sharp))
    return o


def mat_frame(p0, p1):
    """从 p0 指向 p1 的局部坐标系（Z 轴沿方向）及长度。"""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return Matrix.Translation((p0 + p1) / 2) @ q.to_matrix().to_4x4(), d.length


def _mi(res, mi):
    for v in res.get('verts', []):
        for f in v.link_faces:
            f.material_index = mi


def bm_cyl(bm, p0, p1, r, segs=16, r2=None, cap=True, mi=0):
    M, L = mat_frame(p0, p1)
    res = bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segs, radius1=r,
                                radius2=r if r2 is None else r2, depth=L, matrix=M)
    _mi(res, mi)
    return res


def bm_box(bm, center, size, rot=None, mi=0):
    M = Matrix.Translation(center) @ (rot.to_4x4() if rot is not None else Matrix()) @ \
        Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=M)
    _mi(res, mi)
    return res


def bm_sphere(bm, center, r, u=24, v=12, mi=0):
    res = bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r, matrix=Matrix.Translation(center))
    _mi(res, mi)
    return res


def bm_lathe(bm, profile, segs=64, M=None, mi=None, angle=TAU):
    """profile: [(r, z) 或 (r, z, mat_index)]，绕局部 Z 轴车削；r≈0 处收为极点。"""
    M = M or Matrix()
    full = abs(angle - TAU) < 1e-6
    n = segs if full else segs + 1
    rings = []
    for p in profile:
        r, z = p[0], p[1]
        if r < 1e-6:
            rings.append([bm.verts.new(M @ Vector((0, 0, z)))])
        else:
            rings.append([bm.verts.new(M @ Vector((r * math.cos(angle * i / segs), r * math.sin(angle * i / segs), z)))
                          for i in range(n)])
    for k in range(len(rings) - 1):
        a, b = rings[k], rings[k + 1]
        m = profile[k][2] if len(profile[k]) > 2 else (mi or 0)
        rng = range(segs) if full else range(segs)
        for i in rng:
            j = (i + 1) % n
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                f = bm.faces.new((a[0], b[i], b[j]))
            elif len(b) == 1:
                f = bm.faces.new((a[i], a[j], b[0]))
            else:
                f = bm.faces.new((a[i], a[j], b[j], b[i]))
            f.material_index = m
    return rings


def lathe(name, profile, segs=64, mats=None, M=None, col=None, sharp=40.0, angle=TAU):
    bm = bmesh.new()
    bm_lathe(bm, profile, segs, M, angle=angle)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(name, bm, mats, col, sharp=sharp)


def loft(name, sections, mats=None, col=None, cap=True, sharp=40.0, axis='X'):
    """sections: [(t, [(a,b),...])]，沿 axis 放样；每截面点数相同（闭合环）。"""
    bm = bmesh.new()
    rings = []
    for t, pts in sections:
        ring = []
        for a, c in pts:
            v = (t, a, c) if axis == 'X' else (a, t, c) if axis == 'Y' else (a, c, t)
            ring.append(bm.verts.new(v))
        rings.append(ring)
    n = len(rings[0])
    for k in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]))
    if cap:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(name, bm, mats, col, sharp=sharp)


def chamfer_rect(w, h, c, n_c=3):
    """倒角矩形截面（逆时针），w/h 为半宽/半高，c 为倒角尺寸，n_c 为每角细分点数。"""
    pts = []
    for cx, cy, a0 in ((w - c, h - c, 0.0), (-w + c, h - c, 90.0), (-w + c, -h + c, 180.0), (w - c, -h + c, 270.0)):
        for i in range(n_c + 1):
            a = math.radians(a0 + 90.0 * i / n_c)
            pts.append((cx + c * math.cos(a), cy + c * math.sin(a)))
    return pts


def mod_bevel(o, w=0.02, seg=3, angle=35.0, harden=True, profile=0.5):
    m = o.modifiers.new("Bevel", 'BEVEL')
    m.width, m.segments, m.limit_method = w, seg, 'ANGLE'
    m.angle_limit = math.radians(angle)
    m.profile = profile
    m.harden_normals = harden
    m.miter_outer = 'MITER_ARC'
    return m


def mod_subsurf(o, levels=2, crease=False):
    m = o.modifiers.new("Subdivision", 'SUBSURF')
    m.levels = m.render_levels = levels
    m.quality = 3
    return m


def mod_weighted(o):
    m = o.modifiers.new("WeightedNormal", 'WEIGHTED_NORMAL')
    m.keep_sharp = True
    return m


def mod_solidify(o, t=0.02, offset=-1.0):
    m = o.modifiers.new("Solidify", 'SOLIDIFY')
    m.thickness, m.offset = t, offset
    return m


def hard(o, w=0.02, seg=3, angle=35.0, sub=0):
    """硬表面标准栈：Bevel（硬化法线）→ 可选 Subdivision → WeightedNormal。"""
    mod_bevel(o, w, seg, angle)
    if sub:
        mod_subsurf(o, sub)
    mod_weighted(o)
    return o

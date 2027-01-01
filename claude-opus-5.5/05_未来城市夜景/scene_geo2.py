# 05 未来城市夜景 · 几何工具（二）：远景摩天楼 / 霓虹灯管文字 / 悬垂电缆 / 雨丝 / 体积域 / 灯光
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from spacekit.geo import bm_box, bm_cyl, bm_sphere, obj_from_bm
from spacekit import hardsurf as hs


def tower(name, origin, w, d, h, mats, col, tiers=3, spire=0.0, strips=True, crown=True):
    """摩天楼：逐级收分体块 + 竖向灯带（转角 LED）+ 顶冠 + 尖塔 + 航空障碍灯。
    mats: [0 立面, 1 深色金属, 2 灯带发光, 3 航空障碍灯]"""
    bm = bmesh.new()
    z0, cw, cd = 0.0, w, d
    for t in range(tiers):
        th = h * (0.55 if t == 0 else 0.45 / (tiers - 1)) if tiers > 1 else h
        bm_box(bm, (0, 0, z0 + th / 2), (cw, cd, th), mi=0)
        bm_box(bm, (0, 0, z0 + th + 0.3), (cw + 0.6, cd + 0.6, 0.6), mi=1)
        if strips:
            for sx in (-1, 1):
                for sy in (-1, 1):
                    bm_box(bm, (sx * cw / 2, sy * cd / 2, z0 + th / 2), (0.35, 0.35, th * 0.98), mi=2)
        z0 += th
        cw, cd = cw * 0.78, cd * 0.78
    if crown:
        for k in range(4):
            bm_box(bm, (0, 0, z0 + 1.5 + k * 2.2), (cw * (1 - 0.12 * k), cd * (1 - 0.12 * k), 0.5), mi=2 if k % 2 else 1)
    top = z0 + 9.0
    if spire > 0:
        bm_cyl(bm, (0, 0, z0), (0, 0, z0 + spire), max(cw, cd) * 0.06, 12, r2=0.15, mi=1)
        top = z0 + spire
    bm_sphere(bm, (0, 0, top + 0.3), 0.6, 12, 6, mi=3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bm_sphere(bm, (sx * cw / 2, sy * cd / 2, z0 + 1.0), 0.45, 10, 5, mi=3)
    o = obj_from_bm(name, bm, mats, col, sharp=30)
    o.location = origin
    return o


def neon_text(name, text, size, font, r=0.012, mat=None, col=None, res=2, spacing=1.0, M=Matrix()):
    """霓虹灯管字：字体轮廓 → 3D 曲线 → 圆截面倒角扫掠成玻璃管（局部 XY 平面，+Z 朝外）→ 网格。"""
    cu = bpy.data.curves.new(name + "_font", 'FONT')
    cu.body, cu.size, cu.space_character = text, size, spacing
    cu.align_x, cu.align_y = 'CENTER', 'CENTER'
    cu.font = bpy.data.fonts.load(font, check_existing=True)
    tmp = bpy.data.objects.new(name + "_tmp", cu)
    bpy.context.scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    src = tmp.to_curve(dg)
    crv = bpy.data.curves.new(name + "_tube", 'CURVE')
    crv.dimensions = '3D'
    for s in src.splines:
        ns = crv.splines.new('BEZIER')
        ns.bezier_points.add(len(s.bezier_points) - 1)
        for p, q in zip(s.bezier_points, ns.bezier_points):
            q.co, q.handle_left, q.handle_right = p.co, p.handle_left, p.handle_right
            q.handle_left_type, q.handle_right_type = p.handle_left_type, p.handle_right_type
        ns.use_cyclic_u = s.use_cyclic_u
        ns.resolution_u = res
    tmp.to_curve_clear()
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    crv.bevel_depth, crv.bevel_resolution, crv.fill_mode = r, 2, 'FULL'
    co = bpy.data.objects.new(name + "_c", crv)
    bpy.context.scene.collection.objects.link(co)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(co.evaluated_get(dg))
    bpy.data.objects.remove(co)
    bpy.data.curves.remove(crv)
    me.name = name
    o = bpy.data.objects.new(name, me)
    (col or bpy.context.scene.collection).objects.link(o)
    if mat:
        me.materials.append(mat)
    me.shade_smooth()
    o.matrix_world = M
    return o


def add_geo(o, fn):
    """向已有网格物体追加 bmesh 几何（fn(bm)，局部坐标）。"""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    fn(bm)
    bm.normal_update()
    bm.to_mesh(o.data)
    bm.free()
    return o


def catenary(p0, p1, sag, n=24):
    p0, p1 = Vector(p0), Vector(p1)
    return [p0.lerp(p1, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]


def cables(bm, spans, r=0.018, mi=0):
    for p0, p1, sag in spans:
        hs.tube(bm, catenary(p0, p1, sag), r, segs=6, bend=0.01, steps=1, mi=mi)


def rain_mesh(name, regions, mat, col, seed=1, wind=(0.06, 0.03), nogo=()):
    """雨丝：每个 region=(xmin,xmax,ymin,ymax,zmin,zmax,count,cam[,(w0,w1)])；细长四边形朝向对应相机，
    长度 0.35–0.85 m（快门拖影），宽度随距相机距离加宽（保持 ~1.5 px），UV 供两端渐隐。"""
    rng = random.Random(seed)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    dvec = Vector((wind[0], wind[1], -1.0)).normalized()
    for ri, reg in enumerate(regions):
        x0, x1, y0, y1, z0, z1, cnt, cam = reg[:8]
        k0, k1 = reg[8] if len(reg) > 8 else (0.003, 0.0009)
        cam = Vector(cam)
        for _ in range(cnt):
            p = Vector((rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(z0, z1)))
            if ri < 2 and any(all(lo[i] < p[i] < hi[i] for i in range(3)) for lo, hi in nogo):
                continue                                   # 特写相机近处只保留细雨丝（避免预览雨丝在特写中过粗）
            L = rng.uniform(0.35, 0.85)
            dist = (p - cam).length
            wd = min(k0 + k1 * dist, 0.05)
            side = dvec.cross(cam - p).normalized() * wd * 0.5
            vs = [bm.verts.new(c) for c in (p - side, p + side, p + side + dvec * L, p - side + dvec * L)]
            f = bm.faces.new(vs)
            for lp, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                lp[uvl].uv = uv
    o = obj_from_bm(name, bm, mat, col, smooth=False)
    o.visible_shadow = False
    o.visible_diffuse = False
    o.visible_volume_scatter = False
    o["sk_noexport"] = True
    return o


def vol_box(name, lo, hi, mat, col):
    """有界体积域（立方体，VOL_ 前缀，不导出、不计面数）。"""
    lo, hi = Vector(lo), Vector(hi)
    bm = bmesh.new()
    bm_box(bm, (lo + hi) / 2, hi - lo)
    o = obj_from_bm("VOL_" + name, bm, mat, col, smooth=False)
    o["sk_noexport"] = True
    o.visible_shadow = False
    return o


def light(name, kind, loc, power, color, col, target=None, size=0.1, spot=45.0, blend=0.4, cam=False, glossy=True):
    ld = bpy.data.lights.new(name, kind)
    ld.energy, ld.color = power, color
    if kind == 'AREA':
        ld.size = size
        ld.shape = 'DISK'
    elif kind in ('POINT', 'SPOT'):
        ld.shadow_soft_size = size
    if kind == 'SPOT':
        ld.spot_size, ld.spot_blend = math.radians(spot), blend
    o = bpy.data.objects.new(name, ld)
    col.objects.link(o)
    o.location = loc
    if target is not None:
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = cam
    o.visible_glossy = glossy
    return o

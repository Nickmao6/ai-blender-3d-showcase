# 02_行星系统 场景工具：numpy 位移岩体/卫星、环面、体积壳、几何节点实例散布、灯光联动、相机朝向、glb 透明度补丁
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix, noise
from spacekit.nodes import NB


def ico_mesh(name, subdiv):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    co = np.empty(len(me.vertices) * 3, np.float64)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    return me, co / np.linalg.norm(co, axis=1)[:, None]


def _z(a):
    a = np.asarray(a)
    return (a - a.mean()) / (a.std() + 1e-9)


def fbm(u, freq, off, octaves=5, H=0.8, kind='fractal'):
    o = Vector(off)
    if kind == 'ridged':
        return _z([noise.ridged_multi_fractal(Vector(p) * freq + o, H, 2.1, octaves, 1.0, 2.0) for p in u])
    return _z([noise.fractal(Vector(p) * freq + o, H, 2.0, octaves) for p in u])


def craters(u, rng, n, amin, amax, depth=0.18, slope=2.5, floor=0.7):
    """球面陨石坑：碗形 + 坑缘隆起 + 大坑平底/中央峰。a 为角半径（弧度），返回相对半径位移。"""
    h = np.zeros(len(u))
    for _ in range(n):
        c = np.array([rng.gauss(0, 1) for _ in range(3)])
        c /= np.linalg.norm(c)
        a = amin * (amax / amin) ** (rng.random() ** slope)
        d = np.arccos(np.clip(u @ c, -1, 1)) / a
        m = d < 2.6
        dd = d[m]
        dep = depth * a
        bowl = np.where(dd < 1.0, np.maximum(dep * (dd * dd - 1.0), -floor * dep), 0.0)
        rim = 0.22 * dep * np.exp(-((dd - 1.0) / 0.32) ** 2)
        peak = 0.25 * dep * np.exp(-(dd / 0.18) ** 2) if a > amax * 0.5 else 0.0
        h[m] += bowl + rim + peak
    return h


def mesh_obj(name, me, co, mats, col, smooth=True):
    me.vertices.foreach_set('co', co.ravel())
    me.update()
    if smooth:
        me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
        me.materials.append(m)
    return o


def rock(name, size, seed, mat, col, loc, subdiv=5, cuts=4, elong=(1.0, 0.8, 0.6), sub=1, pits=3):
    """独立岩块：fBm + 脊状噪声位移 + 非均匀缩放 + 平面断裂面 + 撞击坑，随机姿态。"""
    rng = random.Random(seed)
    me, u = ico_mesh(name, subdiv)
    off = [rng.uniform(-50, 50) for _ in range(3)]
    r = 1.0 + 0.13 * fbm(u, rng.uniform(0.9, 1.6), off, 5) + 0.05 * fbm(u, rng.uniform(2.5, 4.0), off, 4, kind='ridged')
    r += craters(u, rng, pits, 0.18, 0.5, depth=0.35) if pits else 0.0
    p = u * r[:, None] * np.array(elong)
    for _ in range(cuts):
        n = np.array([rng.gauss(0, 1) for _ in range(3)])
        n /= np.linalg.norm(n)
        d = rng.uniform(0.5, 0.78) * np.abs(p @ n).max()
        s = p @ n - d
        k = s > 0
        p[k] -= (s[k] * rng.uniform(0.75, 0.95))[:, None] * n
    o = mesh_obj(name, me, p * size, mat, col)
    o.location = loc
    o.rotation_euler = [rng.uniform(0, math.tau) for _ in range(3)]
    if sub:
        m = o.modifiers.new("Subdivision", 'SUBSURF')
        m.levels = m.render_levels = sub
    return o


def annulus(name, r0, r1, segs, nrad, mats, col):
    bm = bmesh.new()
    rings = [[bm.verts.new((r * math.cos(math.tau * i / segs), r * math.sin(math.tau * i / segs), 0.0))
              for i in range(segs)] for r in np.linspace(r0, r1, nrad + 1)]
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((a[i], a[j], b[j], b[i]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    me.materials.append(mats)
    return o


def shell(name, r_out, r_in, mat, col, u=192, v=96):
    """有界球壳体积域：外球法线朝外 + 内球法线朝内。"""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r_out)
    inner = bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r_in)
    ifaces = list({f for vv in inner['verts'] for f in vv.link_faces})
    bmesh.ops.reverse_faces(bm, faces=ifaces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    me.materials.append(mat)
    o["sk_noexport"] = True
    return o


def box_volume(name, center, axes, half, mat, col):
    """任意朝向的长方体体积域（顶点直接位于世界坐标，物体坐标 = 世界坐标）。"""
    bm = bmesh.new()
    c = Vector(center)
    vs = {}
    for i in (-1, 1):
        for j in (-1, 1):
            for k in (-1, 1):
                vs[(i, j, k)] = bm.verts.new(c + axes[0] * half[0] * i + axes[1] * half[1] * j + axes[2] * half[2] * k)
    for f in (((-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1)), ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)),
              ((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)), ((-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)),
              ((-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)), ((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1))):
        bm.faces.new([vs[x] for x in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    me.materials.append(mat)
    o["sk_noexport"] = True
    return o


def op(N, typ, operation):
    n = N.new(typ)
    n.operation = operation
    return n


def _scatter_tree(name, ico, amp, freq, mat=None):
    """几何节点：点云 → 实例化二十面体（属性驱动旋转/非均匀缩放）→ 实现实例 → 按块尺寸噪声位移 → 平滑。"""
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes, ng.links
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')

    def attr(nm, typ):
        a = N.new('GeometryNodeInputNamedAttribute')
        a.data_type = typ
        a.inputs['Name'].default_value = nm
        return a.outputs['Attribute']

    ic = N.new('GeometryNodeMeshIcoSphere')
    ic.inputs['Radius'].default_value = 1.0
    ic.inputs['Subdivisions'].default_value = ico
    e2r = N.new('FunctionNodeEulerToRotation')
    L.new(attr('sk_rot', 'FLOAT_VECTOR'), e2r.inputs['Euler'])
    iop = N.new('GeometryNodeInstanceOnPoints')
    L.new(gi.outputs[0], iop.inputs['Points'])
    L.new(ic.outputs['Mesh'], iop.inputs['Instance'])
    L.new(e2r.outputs['Rotation'], iop.inputs['Rotation'])
    L.new(attr('sk_scale', 'FLOAT_VECTOR'), iop.inputs['Scale'])
    rz = N.new('GeometryNodeRealizeInstances')
    L.new(iop.outputs['Instances'], rz.inputs['Geometry'])
    size = attr('sk_size', 'FLOAT')
    inv = op(N, 'ShaderNodeMath', 'DIVIDE')
    inv.inputs[0].default_value = freq
    L.new(size, inv.inputs[1])
    vs = op(N, 'ShaderNodeVectorMath', 'SCALE')
    L.new(N.new('GeometryNodeInputPosition').outputs['Position'], vs.inputs[0])
    L.new(inv.outputs[0], vs.inputs['Scale'])
    nz = N.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 1.0
    nz.inputs['Detail'].default_value = 3.0
    L.new(vs.outputs[0], nz.inputs['Vector'])
    sub = op(N, 'ShaderNodeVectorMath', 'SUBTRACT')
    L.new(nz.outputs['Color'], sub.inputs[0])
    sub.inputs[1].default_value = (0.5, 0.5, 0.5)
    am = op(N, 'ShaderNodeMath', 'MULTIPLY')
    L.new(size, am.inputs[0])
    am.inputs[1].default_value = amp
    off = op(N, 'ShaderNodeVectorMath', 'SCALE')
    L.new(sub.outputs[0], off.inputs[0])
    L.new(am.outputs[0], off.inputs['Scale'])
    sp = N.new('GeometryNodeSetPosition')
    L.new(rz.outputs['Geometry'], sp.inputs['Geometry'])
    L.new(off.outputs[0], sp.inputs['Offset'])
    sm = N.new('GeometryNodeSetShadeSmooth')
    L.new(sp.outputs['Geometry'], sm.inputs['Geometry'])
    smat = N.new('GeometryNodeSetMaterial')                 # GN 图元不带材质 → 显式赋材质（否则渲染/导出为默认灰白）
    L.new(sm.outputs['Geometry'], smat.inputs['Geometry'])
    smat.inputs['Material'].default_value = mat
    L.new(smat.outputs['Geometry'], go.inputs[0])
    return ng
def scatter(name, pts, size, rng, mat, col, ico=2, amp=0.55, freq=1.3, flat=(0.55, 1.0)):
    """实例化碎块：pts (N,3) 局部坐标、size (N,) 尺寸；每块随机旋转 + 非均匀缩放。"""
    n = len(pts)
    me = bpy.data.meshes.new(name)
    me.vertices.add(n)
    me.vertices.foreach_set('co', np.asarray(pts, np.float32).ravel())
    scl = np.array([[s * rng.uniform(0.75, 1.3), s * rng.uniform(0.6, 1.0), s * rng.uniform(*flat)] for s in size])
    rot = np.array([[rng.uniform(0, math.tau) for _ in range(3)] for _ in range(n)])
    for nm, typ, key, data in (('sk_scale', 'FLOAT_VECTOR', 'vector', scl), ('sk_rot', 'FLOAT_VECTOR', 'vector', rot),
                               ('sk_size', 'FLOAT', 'value', np.asarray(size))):
        a = me.attributes.new(nm, typ, 'POINT')
        a.data.foreach_set(key, np.asarray(data, np.float32).ravel())
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    me.materials.append(mat)
    md = o.modifiers.new("SK_ScatterChunks", 'NODES')
    md.node_group = _scatter_tree("GN_" + name, ico, amp, freq, mat)
    return o


def point_light(name, loc, power, color, radius=0.05, col=None):
    ld = bpy.data.lights.new(name, 'POINT')
    ld.energy, ld.color, ld.shadow_soft_size = power, color, radius
    o = bpy.data.objects.new(name, ld)
    (col or bpy.context.scene.collection).objects.link(o)
    o.location = loc
    return o


def light_link(light, objs, name):
    """灯光联动：该灯只照亮 objs（如轮廓光/行星反照光只作用于前景与中景，不污染行星夜面）。"""
    c = bpy.data.collections.new(name)
    for o in objs:
        c.objects.link(o)
    light.light_linking.receiver_collection = c
    return c


def aim(o, fwd, up):
    f = Vector(fwd).normalized()
    r = f.cross(Vector(up)).normalized()
    u = r.cross(f)
    o.rotation_euler = Matrix((r, u, -f)).transposed().to_euler()


def basis(fwd, up=(0, 0, 1)):
    f = Vector(fwd).normalized()
    r = f.cross(Vector(up)).normalized()
    return f, r, r.cross(f)


def img2world(C, B, x, y, t, k, shift=(0.0, 0.0)):
    """相机画面坐标 (x,y ∈ [-0.5,0.5]) + 前向距离 t → 世界坐标；k = 传感器宽/焦距。"""
    f, r, u = B
    return Vector(C) + t * (f + (x + shift[0]) * k * r + (y + shift[1]) * k * u)
def patch_glb_alpha():
    """包装 spacekit.export._simple_material：带 sk_alpha 的材质（行星环）导出为半透明 PBR。"""
    import spacekit.export as ex
    if getattr(ex, "_sk02_patched", False):
        return
    orig = ex._simple_material

    def wrapped(m):
        e = orig(m)
        if e is not None and m is not None and "sk_alpha" in m:
            e.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = float(m["sk_alpha"])
            try:
                e.surface_render_method = 'BLENDED'
            except Exception:
                pass
        if e is not None and m is not None:                 # 几何节点 Set Material 同步替换为导出用常量 PBR
            for ng in bpy.data.node_groups:
                for n in ng.nodes:
                    if n.bl_idname == 'GeometryNodeSetMaterial' and n.inputs['Material'].default_value == m:
                        n.inputs['Material'].default_value = e
        return e
    ex._simple_material = wrapped
    ex._sk02_patched = True


def add_star_glow(w, direction, color, core=25.0, halo=0.5):
    """在 spacekit 程序化 HDRI 的相机可见分支上叠加第二颗远处恒星（伴星）的光晕。"""
    nt = w.node_tree
    b = NB(nt)
    mix = [n for n in nt.nodes if n.type == 'MIX_SHADER'][0]
    bg_cam = mix.inputs[2].links[0].from_node
    src = bg_cam.inputs['Color'].links[0].from_socket
    D = b.vmath('NORMALIZE', b.new('ShaderNodeTexCoord').outputs['Generated'])
    d = b.math('MAXIMUM', b.vmath('DOT_PRODUCT', D, tuple(Vector(direction).normalized())), 0.0)
    g = b.add(b.mul(b.math('POWER', d, 150000.0), core),
              b.add(b.mul(b.math('POWER', d, 4000.0), halo), b.mul(b.math('POWER', d, 300.0), halo * 0.08)))
    glow = b.mix(1.0, color, b.comb(g, g, g), 'MULTIPLY', clamp=False)
    b.link(b.mix(1.0, src, glow, 'ADD', clamp=False), bg_cam.inputs['Color'])

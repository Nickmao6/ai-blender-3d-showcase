# 04 小行星采矿场 · 小行星几何：噪声外形 + 幂律陨石坑（numpy）+ 位移修改器（噪声 / Voronoi 坑）+ 露天采坑台阶
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, noise
import spacekit as sk


def fbm(p, octaves=4, gain=0.5):
    s, a, f, norm = 0.0, 1.0, 1.0, 0.0
    for _ in range(octaves):
        s += a * noise.noise(p * f)
        norm += a
        a *= gain
        f *= 2.03
    return s / norm


def shape_radius(D, seed, lump=0.28, n_craters=40, crater_max=0.45, pinch=0.0, avoid=None, rng=None):
    """D: (N,3) 单位方向。返回半径系数：低频块状噪声 + 颈缩（双瓣）+ 幂律尺寸分布的陨石坑（碗 + 坑缘）。"""
    rng = rng or random.Random(int(seed * 1000) + 3)
    off = Vector((seed * 7.13, seed * 3.71, seed * 5.29))
    r = np.array([1.0 + lump * fbm(Vector(d) * 1.1 + off, 4) + lump * 0.3 * fbm(Vector(d) * 3.3 - off, 3) for d in D])
    if pinch:
        r *= 1.0 - pinch * np.exp(-(D[:, 0] ** 2) / 0.08)
    a = 2.3
    for _ in range(n_craters):
        u = rng.random()
        rad = (0.05 ** (1 - a) + u * (crater_max ** (1 - a) - 0.05 ** (1 - a))) ** (1 / (1 - a))
        c = np.array([rng.gauss(0, 1) for _ in range(3)])
        c /= np.linalg.norm(c)
        if avoid is not None and float(c @ avoid) > math.cos(0.75):
            continue
        dep = rng.uniform(0.22, 0.4) * rad
        x = np.arccos(np.clip(D @ c, -1, 1)) / rad
        r += np.where(x < 1, dep * (x * x - 1), 0.0) + 0.25 * dep * np.exp(-((x - 1) / 0.32) ** 2)
    return r


def displace_mods(o, R, cloud=0.05, vor=0.03, seed=0):
    """位移修改器：Clouds 噪声起伏 + Voronoi（F1 距离 → 碗状小坑群）。"""
    t1 = bpy.data.textures.new(o.name + "_Noise", 'CLOUDS')
    t1.noise_scale, t1.noise_depth, t1.noise_basis = R * 0.22, 4, 'BLENDER_ORIGINAL'
    t2 = bpy.data.textures.new(o.name + "_VoronoiCraters", 'VORONOI')
    t2.noise_scale, t2.distance_metric = R * 0.07, 'DISTANCE'
    for t, s, nm in ((t1, R * cloud, "Displace_Noise"), (t2, R * vor, "Displace_VoronoiCraters")):
        m = o.modifiers.new(nm, 'DISPLACE')
        m.texture, m.strength, m.mid_level, m.texture_coords = t, s, 0.5, 'LOCAL'
    return o


def ico_dirs(subdiv):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    return bm


def apply_radii(bm, D, r, R, scale3):
    S = np.array(scale3) * R
    P = D * r[:, None] * S
    for v, p in zip(bm.verts, P):
        v.co = p
    return P


def make_rock(name, R, scale3, subdiv, seed, mat, col, loc, rot=(0, 0, 0), lump=0.28, craters=40,
              crater_max=0.45, pinch=0.0, cloud=0.05, vor=0.03):
    bm = ico_dirs(subdiv)
    D = np.array([v.co.normalized()[:] for v in bm.verts])
    r = shape_radius(D, seed, lump, craters, crater_max, pinch)
    apply_radii(bm, D, r, R, scale3)
    o = sk.obj_from_bm(name, bm, mat, col, smooth=True, sharp=0)
    o.location, o.rotation_euler = loc, rot
    return displace_mods(o, R, cloud, vor)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def make_main_asteroid(name, R, scale3, axis, mat, col, Rp=24.0, depth=15.0, benches=5, seed=11.0, subdiv=7):
    """主小行星：在 axis 方向开一个分层台阶露天采坑；顶点属性 pit=新鲜开采面（供材质区分风化表土）。
    返回 (对象, 坑口中心 O, 坑轴 a, 坑坐标系 e1/e2, 台阶参数)。"""
    a = Vector(axis).normalized()
    S = Vector(scale3)
    d0 = Vector((a.x / S.x, a.y / S.y, a.z / S.z)).normalized()
    bm = ico_dirs(subdiv)
    for lim in (0.56, 0.32):                                  # 采坑区局部加密（坑壁/台阶更锐利）
        es = [e for e in bm.edges if min(e.verts[0].co.normalized().dot(d0), e.verts[1].co.normalized().dot(d0)) > math.cos(lim)]
        bmesh.ops.subdivide_edges(bm, edges=es, cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        for v in bm.verts:
            v.co.normalize()
    D = np.array([v.co[:] for v in bm.verts])
    r = shape_radius(D, seed, 0.2, 95, 0.4, avoid=np.array(d0[:]))
    P = apply_radii(bm, D, r, R, scale3)
    i0 = int(np.argmax(D @ np.array(d0[:])))
    O = Vector(P[i0])
    av = np.array(a[:])
    e1 = a.orthogonal().normalized()
    e2 = a.cross(e1)
    rel = P - np.array(O[:])
    h = rel @ av
    q = rel - h[:, None] * av
    rr = np.linalg.norm(q, axis=1)
    phi = np.arctan2(q @ np.array(e2[:]), q @ np.array(e1[:]))
    Rphi = Rp * (1 + 0.07 * np.sin(3 * phi + 1.3) + 0.05 * np.sin(5 * phi + 0.4) + 0.03 * np.sin(9 * phi + 2.1))
    n = benches + 1
    t = np.clip(1 - rr / Rphi, 0, None) * n
    k = np.floor(t)
    step = np.minimum(k + smoothstep(0.8, 0.97, t - k), benches)
    hb = depth / benches
    htgt = -1.5 - step * hb - 0.25 * np.sin(phi * 7 + k)       # 台阶面轻微起伏
    cut = h - htgt
    inside = (rr < Rphi * 1.02) & (cut > 0)
    P2 = P - np.where(inside, cut, 0.0)[:, None] * av
    for v, p in zip(bm.verts, P2):
        v.co = p
    pitv = np.clip(np.where(inside, cut, 0.0) / 0.6, 0, 1)
    o = sk.obj_from_bm(name, bm, mat, col, smooth=True, sharp=0)
    at = o.data.attributes.new("pit", 'FLOAT', 'POINT')
    at.data.foreach_set("value", pitv.astype(np.float32))
    displace_mods(o, 25.0, 0.025, 0.012)
    vg = o.vertex_groups.new(name="regolith")                  # 表面散布巨砾的密度（采坑内为 0）
    dens = np.array([max(0.0, min(1.0, 0.5 + 1.6 * fbm(Vector(d) * 4.0 + Vector((3.1, 7.7, 1.9)), 3))) for d in D]) * (pitv < 0.5)
    for lo in np.arange(0.1, 1.01, 0.1):                        # 噪声分级密度：巨砾成片聚集、局部裸露
        idx = np.nonzero((dens > lo - 0.1) & (dens <= lo))[0]
        if len(idx):
            vg.add([int(i) for i in idx], float(lo), 'REPLACE')
    return o, O, a, e1, e2, dict(Rp=Rp, depth=depth, benches=benches, hb=hb, h0=-1.5)

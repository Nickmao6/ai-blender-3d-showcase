# 04 小行星采矿场 · VELLMARK 深采作业现场（原创）—— 民用商业小行星露天开采
# 中景：主小行星 VELLMARK-7（分层台阶采坑 / 发亮矿脉 / 锚定桩 / 输送机栈桥 / 泛光灯塔）+ 主采矿船 VMR-14 HALDIS
#       （钻探臂射出工业钻探束 → 熔融亮斑 + 火花 + 尘埃云）+ 3 艘 VM-T 运矿拖船 + 2 个矿石集装箱
# 前景：虚化漂浮碎石；背景：9 颗不同岩性小行星 + 远处小行星剪影 + 赭红行星 + 程序化星空
# 运行：E:\Blender\blender.exe -b --factory-startup -P build_asteroid_mining.py -- [--quick] [--only preview]
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_shared"))
sys.path.insert(0, HERE)
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import spacekit as sk
from spacekit import hardsurf as hs
import scene_lib as sl
import scene_fx as fx
import scene_rocks as rk
import scene_site as site
from scene_ship import build_ship
from scene_ship2 import ship_details
from scene_vehicles import drill_arm
from scene_vehicles2 import build_tug, build_container

rng = random.Random(4)
sc = sk.reset()
FG, MG, BG = sk.coll("FG_前景"), sk.coll("MG_中景"), sk.coll("BG_背景")
LAYER = {"FG": [], "MG": [], "BG": []}
N_LIGHTS = []

# ---------------------------------------------------------------- 材质（Principled + 程序化：面板接缝 / 磨损 / 污渍 / 划痕）
mt = {
    "ochre": sk.hull("Hull_SafetyOchre", (0.55, 0.32, 0.05), tint=(0.46, 0.26, 0.045), edge=(0.58, 0.58, 0.6), panel=1.5,
                     seam=0.012, wear=0.55, grime=0.6, scratches=0.5, rough=0.5, seed=1.0),
    "gun": sk.hull("Hull_Gunmetal", (0.075, 0.08, 0.085), tint=(0.1, 0.1, 0.11), metal=0.6, rough=0.45, panel=1.1,
                   wear=0.45, grime=0.5, edge=(0.5, 0.5, 0.52), seed=2.0),
    "dark": sk.hull("Hull_AntiGlare", (0.025, 0.025, 0.028), rough=0.6, panel=0.6, wear=0.4, grime=0.2, seed=3.0),
    "white": sk.hull("Paint_White", (0.7, 0.7, 0.68), panel=100.0, wear=0.45, grime=0.5, scratches=0.5, seed=4.0),
    "black": sk.hull("Paint_Black", (0.02, 0.02, 0.022), panel=100.0, wear=0.45, grime=0.1, scratches=0.5, seed=9.0),
    "paint_r": sk.hull("Paint_Red", (0.5, 0.03, 0.02), panel=100.0, wear=0.4, grime=0.3, scratches=0.5, seed=10.0),
    "steel": sk.hull("Struct_Steel", (0.32, 0.32, 0.33), metal=1.0, rough=0.33, panel=3.0, seam=0.002, var=0.25,
                     wear=0.2, grime=0.6, scratches=0.5, seed=5.0, aniso=0.3),
    "rad": sk.hull("Radiator_Panel", (0.55, 0.56, 0.58), rough=0.35, panel=0.8, seam=0.004, wear=0.15, grime=0.35, seed=6.0),
    "tug": sk.hull("Tug_White", (0.62, 0.62, 0.6), tint=(0.55, 0.55, 0.53), panel=0.7, wear=0.5, grime=0.55, scratches=0.5, seed=7.0),
    "cont": sk.hull("Container_Teal", (0.04, 0.16, 0.17), tint=(0.035, 0.13, 0.14), panel=1.2, wear=0.55, grime=0.6,
                    scratches=0.55, rough=0.55, seed=8.0),
    "haz": hs.stripes("Hazard_Stripes_L", freq=1.1),
    "haz2": hs.stripes("Hazard_Stripes_S", freq=2.6),
    "glass": hs.coated_glass("Bridge_Glass", strength=0.05),
    "noz": hs.nozzle_outer("Nozzle_Outer", z_top=1.8, z_exit=-3.0),
    "noz_in": hs.throat_glow("Nozzle_IdleGlow", 0.0, -2.0, strength=5.0),
    "chrome": sk.simple("Hydraulic_Chrome", (0.8, 0.8, 0.82), metal=1.0, rough=0.12, var=0.04),
    "hose": sk.simple("Hose_Rubber", (0.02, 0.02, 0.022), rough=0.6, var=0.1, scale=40.0, bump=0.3),
    "cable": sk.simple("Tether_Cable", (0.06, 0.06, 0.065), metal=0.6, rough=0.4, var=0.1),
    "amber": sk.emission("Beacon_Amber", (1.0, 0.36, 0.03), 120.0),
    "red": sk.emission("Beacon_Red", (1.0, 0.04, 0.02), 100.0),
    "green": sk.emission("Nav_Green", (0.05, 1.0, 0.15), 80.0),
    "flood": sk.emission("Floodlight_Lens", (1.0, 0.92, 0.8), 80.0),
    "lens": sk.emission("Drill_Emitter_Lens", (0.6, 0.9, 1.0), 150.0),
}
for k in ("haz", "haz2"):
    sk.materials._meta(mt[k], (0.85, 0.55, 0.05), 0.0, 0.5)

# ---------------------------------------------------------------- 主小行星 + 采坑坐标系
A_R, A_S = 55.0, (1.32, 1.0, 0.8)
AX = Vector((-0.1, -0.3, 1.0)).normalized()
ast, O, a, _, _, PIT = rk.make_main_asteroid("MainAsteroid_Vellmark7", A_R, A_S, AX, None, MG)
LAYER["MG"].append(ast.name)
CAMDIR = Vector((-0.36, -0.86, 0.36)).normalized()               # 场景 → 预览相机
cam_h = (CAMDIR - a * CAMDIR.dot(a)).normalized()                # 坑平面内朝向相机
far = -cam_h
side = a.cross(cam_h).normalized()
xs = (Vector((1, 0, 0)) - a * a.x).normalized()                  # 坑平面内 +X（太阳从 -X 方向照来）
dg = bpy.context.evaluated_depsgraph_get()
bvh = BVHTree.FromObject(ast, dg)


def pit_pt(dirv, r, above=45.0):
    loc, n, i, d = bvh.ray_cast(O + Vector(dirv).normalized() * r + a * above, -a)
    return loc, n


# ---------------------------------------------------------------- 主采矿船 HALDIS（悬停于采坑上方，背部朝外、腹部朝坑）
dir_c = (far * 0.6 - xs * 0.8).normalized()                      # 接触点位于背阴坑壁脚下（远侧）
Tc_est = pit_pt(dir_c, 3.4)[0]
x_s = Matrix.Rotation(math.radians(-18), 3, a) @ xs
y_s = a.cross(x_s).normalized()
S = O + a * 26.0 - x_s * 7.5 + far * 3.0
M_ship = Matrix((x_s, y_s, a)).transposed().to_4x4()
M_ship.translation = S
ship_obs, HW, HH = build_ship(M_ship, mt, MG)
det_obs, flood_loc, beacons = ship_details(M_ship, mt, MG, HW, HH, random.Random(9))
ship_obs += det_obs
L2W = lambda p: M_ship @ Vector(p)
B = L2W((8.0, 0, -4.4))
bm = bmesh.new()                                                  # 钻探臂转塔 + 叉形支座
sk.bm_cyl(bm, L2W((8.0, 0, -3.0)), L2W((8.0, 0, -3.5)), 1.7, 48, mi=0)
sk.bm_cyl(bm, L2W((8.0, 0, -3.5)), L2W((8.0, 0, -3.75)), 1.45, 48, mi=1)
for s in (1, -1):
    sk.bm_box(bm, L2W((8.0, s * 1.0, -4.0)), (1.5, 0.22, 1.3), M_ship.to_3x3(), mi=0)
tur = sk.obj_from_bm("Haldis_DrillTurret", bm, [mt["gun"], mt["haz"]], MG, sharp=40)
sk.hard(tur, 0.02, 2, 35)
arm_obs, E, bdir, K_elb, W_wr = drill_arm(B, -a, y_s, Tc_est, mt, MG)
ship_obs += [tur] + arm_obs
hit = bvh.ray_cast(E, bdir)
Tc, n_c = hit[0], hit[1]
BEAM_L = (Tc - E).length
print("[S4] contact", tuple(round(c, 2) for c in Tc), "beam length", round(BEAM_L, 2), "O", tuple(round(c, 1) for c in O))
ast.data.materials.append(sl.main_rock("Rock_Vellmark7_Mined", Tc, heat_r=2.4))
ast.data.materials[0].cycles.emission_sampling = 'NONE'           # 50 万面发光网格不进灯光树（热斑由点光源照明）
LAYER["MG"] += [o.name for o in ship_obs]

# ---------------------------------------------------------------- 钻探光束：发光核心 + 外层辉光 + 体积辉光 + 沿束点光源
Mb, Lb = sk.mat_frame(E, Tc)
core_m = sk.emission("Beam_Core", (0.72, 0.93, 1.0), 60.0)
core_m.cycles.emission_sampling = 'NONE'
for nm, r, m in (("FX_DrillBeam_Core", 0.08, core_m), ("FX_DrillBeam_Glow", 0.42, fx.glow_shell("Beam_Glow", (0.3, 0.66, 1.0), 4.0))):
    bm = bmesh.new()
    sk.bm_cyl(bm, (0, 0, -Lb / 2), (0, 0, Lb / 2 - 0.05), r, 24, cap=True)
    o = sk.obj_from_bm(nm, bm, m, MG, smooth=True, sharp=0)
    o.matrix_world = Mb
    o.visible_shadow = False
    LAYER["MG"].append(o.name)
bm = bmesh.new()
sk.bm_cyl(bm, (0, 0, -Lb / 2), (0, 0, Lb / 2), 1.6, 24)
vb = sk.obj_from_bm("VOL_BeamHalo", bm, fx.halo_volume("Beam_HaloVolume", (0.35, 0.7, 1.0), 1.3, step=0.2), MG, smooth=False)
vb.matrix_world = Mb
for k, t in enumerate((0.15, 0.5, 0.85)):
    N_LIGHTS.append(sl.point(f"Beam_Light_{k + 1}", E.lerp(Tc, t), 150.0, (0.55, 0.85, 1.0), 0.3, MG))
N_LIGHTS.append(sl.point("HotSpot_Light", Tc + n_c * 0.35, 400.0, (1.0, 0.42, 0.12), 0.5, MG))
N_LIGHTS.append(sl.point("HotSpot_Fill", Tc + n_c * 2.5 - bdir * 1.0, 60.0, (1.0, 0.55, 0.25), 1.0, MG))

# ---------------------------------------------------------------- 熔融亮斑飞溅 + 火花迹线
u_c, v_c, _ = site.frame_n(n_c)
bm = bmesh.new()
for k in range(70):
    rr = 0.25 + 2.0 * rng.random() ** 1.5
    th = rng.uniform(0, math.tau)
    p = Tc + (u_c * math.cos(th) + v_c * math.sin(th)) * rr + n_c * rng.uniform(-0.02, 0.06)
    r = rng.uniform(0.04, 0.22) * (1.2 - rr / 2.6)
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
    sq = Matrix.Identity(3) - 0.55 * Matrix(((n_c.x * n_c.x, n_c.x * n_c.y, n_c.x * n_c.z), (n_c.y * n_c.x, n_c.y * n_c.y, n_c.y * n_c.z),
                                                (n_c.z * n_c.x, n_c.z * n_c.y, n_c.z * n_c.z)))
    for vv in res['verts']:
        vv.co = p + sq @ (vv.co * rng.uniform(0.8, 1.25))
res = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=0.75)
for vv in res['verts']:
    vv.co = Tc + (Matrix.Identity(3) - 0.75 * Matrix(((n_c.x * n_c.x, n_c.x * n_c.y, n_c.x * n_c.z), (n_c.y * n_c.x, n_c.y * n_c.y, n_c.y * n_c.z),
                                                       (n_c.z * n_c.x, n_c.z * n_c.y, n_c.z * n_c.z)))) @ vv.co
splash = sk.obj_from_bm("FX_MoltenSplash", bm, sl.molten_mat("Molten_Rock", 15.0), MG, smooth=True, sharp=0)
spk = site.sparks("FX_Sparks", Tc + n_c * 0.15, n_c, fx.spark_mat("Spark_Streaks", 30.0), MG, random.Random(21), 380, 6.0)
LAYER["MG"] += [splash.name, spk.name]

# ---------------------------------------------------------------- 有界体积：采坑尘埃（泛光灯光柱）/ 钻探点尘埃云
def vol_box(name, mat, M, size, col):
    bm = bmesh.new()
    sk.bm_box(bm, Vector((0, 0, 0)), size)
    o = sk.obj_from_bm(name, bm, mat, col, smooth=False)
    o.matrix_world = M
    o["sk_noexport"] = True
    o.visible_shadow = False
    return o


M_pit = Matrix((xs, a.cross(xs), a)).transposed().to_4x4()
M_pit.translation = O - a * 7.0
vb["sk_noexport"] = True
vol_box("VOL_PitDust", fx.vol_material("Dust_PitHaze", (0.62, 0.56, 0.5), 0.012, 0.07, 0.4, 'box', step=0.5,
                                        contrast=(0.35, 0.7)), M_pit, (PIT["Rp"] * 2.3, PIT["Rp"] * 2.3, 24.0), MG)
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=3, radius=6.5)
vp = sk.obj_from_bm("VOL_DrillPlume", bm, fx.vol_material("Dust_DrillPlume", (0.7, 0.6, 0.52), 0.035, 0.38, 0.3, 'sphere',
                                                          emit=(1.0, 0.35, 0.08), emit_strength=0.04, step=0.35, contrast=(0.3, 0.75)), MG, smooth=False)
vp.location = Tc + n_c * 2.2
vp["sk_noexport"] = True
vp.visible_shadow = False

# ---------------------------------------------------------------- 漂浮碎石（毛发粒子 · 体积分布 · 随机朝向，实例化 4 种碎块）
src = bpy.data.collections.new("SRC_DebrisChunks")
rock_dbg = sk.rock("Rock_Debris", (0.07, 0.065, 0.06), (0.16, 0.14, 0.12), 0.9, 2.0, 0.2, 5.0)
for k in range(4):
    rk.make_rock(f"SRC_Chunk_{k}", 1.0, (1.0 + 0.4 * k % 3, 0.8, 0.6 + 0.15 * k), 2, 30.0 + k, rock_dbg, src,
                 (0, 0, 0), lump=0.35, craters=4, crater_max=0.5, cloud=0.06, vor=0.04)


def scatter(name, loc, radius, count, size, seed, col, scale3=(1, 1, 1), M=None):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=radius)
    for vv in bm.verts:
        vv.co = Vector((vv.co.x * scale3[0], vv.co.y * scale3[1], vv.co.z * scale3[2]))
    em = sk.obj_from_bm(name, bm, None, col, smooth=False)
    if M is not None:
        em.matrix_world = M
    else:
        em.location = loc
    em["sk_noexport"] = True
    em.modifiers.new("Debris", 'PARTICLE_SYSTEM')
    ps = em.particle_systems[0]
    ps.seed = seed
    s = ps.settings
    s.type, s.count, s.emit_from, s.distribution = 'HAIR', count, 'VOLUME', 'RAND'
    s.use_advanced_hair = True
    s.render_type, s.instance_collection, s.use_collection_pick_random = 'COLLECTION', src, True
    s.particle_size, s.size_random = size, 0.85
    s.use_rotations, s.rotation_mode, s.rotation_factor_random, s.phase_factor_random = True, 'NONE', 1.0, 2.0
    s.hair_length = 1.0                                           # 毛发实例缩放 = 粒子尺寸 × 毛发长度
    em.show_instancer_for_render = em.show_instancer_for_viewport = False
    return em


scatter("PS_PitDebris", None, 1.0, 1100, 0.06, 3, MG, (PIT["Rp"] * 1.1, PIT["Rp"] * 1.1, 13.0),
        M=Matrix.Translation(O - a * 4.0) @ M_pit.to_3x3().to_4x4())
scatter("PS_DrillDebris", Tc + n_c * 2.0, 3.5, 160, 0.03, 5, MG)
ast.modifiers.new("Boulders", 'PARTICLE_SYSTEM')                  # 表面巨砾（毛发粒子，面分布，采坑外）
bps = ast.particle_systems[-1]
bps.seed, bps.vertex_group_density = 7, "regolith"
s_ = bps.settings
s_.type, s_.count, s_.emit_from, s_.distribution, s_.use_advanced_hair = 'HAIR', 5000, 'FACE', 'RAND', True
s_.render_type, s_.instance_collection, s_.use_collection_pick_random = 'COLLECTION', src, True
s_.particle_size, s_.size_random, s_.hair_length, s_.count = 1.1, 0.95, 1.0, 4500
s_.use_rotations, s_.rotation_factor_random, s_.phase_factor_random = True, 1.0, 2.0

# ---------------------------------------------------------------- 采坑设施：锚定桩 + 系留缆 / 输送机栈桥 / 料斗 / 泛光灯塔
BEACON_COL = {"amber": (1.0, 0.36, 0.04), "red": (1.0, 0.05, 0.02), "green": (0.1, 1.0, 0.2)}
rotA = lambda deg, v: Matrix.Rotation(math.radians(deg), 3, a) @ v
corners = [L2W((sx, sy * (HW + 0.2), -HH - 0.1)) for sx in (-7.5, 6.5) for sy in (1, -1)]
bm_t = bmesh.new()
site_obs = []
for k, deg in enumerate((35, 118, 205, 290)):
    p, n = pit_pt(rotA(deg, cam_h), PIT["Rp"] * 1.2)
    o, bpos, eye = site.anchor_pile(f"Anchor_Pile_{k + 1}", p, (n * 0.6 + a * 0.4), mt, MG)
    site_obs.append(o)
    N_LIGHTS.append(sl.point(f"Anchor_Beacon_{k + 1}", bpos + (n * 0.6 + a * 0.4).normalized() * 0.35, 450.0, BEACON_COL["amber"], 0.12, MG))
    c = min(corners, key=lambda q: (q - eye).length)
    sk.bm_cyl(bm_t, eye, c, 0.055, 8)
    sk.bm_cyl(bm_t, c + (eye - c).normalized() * 0.2, c + (eye - c).normalized() * 1.4, 0.13, 12)
site_obs.append(sk.obj_from_bm("Anchor_Tethers", bm_t, mt["cable"], MG, sharp=40))
dir_cv = rotA(28, far)
P0 = pit_pt(dir_cv, 6.2)[0] + a * 1.9
P1g, n1 = pit_pt(dir_cv, PIT["Rp"] * 1.12)
P1 = P1g + a * 3.4
cv_obs, cv_side = site.conveyor(P0, P1, a, bvh, mt, MG)
site_obs += cv_obs
Hg, Hn = pit_pt(dir_cv, PIT["Rp"] * 1.12 + 3.2)
hu, hv, hn = site.frame_n(Hn * 0.5 + a * 0.5)
Mh = Matrix((hu, hv, hn)).transposed().to_4x4()
Mh.translation = Hg
hop = sk.lathe("Rim_Hopper", [(0.0, 1.2), (0.5, 1.2), (0.55, 1.6), (2.2, 3.6), (2.35, 3.6), (2.35, 5.0), (2.5, 5.1), (2.5, 5.3), (0.0, 5.3)],
               32, mt["ochre"], M=Mh, col=MG, sharp=30)
sk.hard(hop, 0.03, 2, 30)
bm = bmesh.new()
for k in range(4):
    d = hu * math.cos(math.tau * k / 4 + 0.785) + hv * math.sin(math.tau * k / 4 + 0.785)
    sk.bm_cyl(bm, Hg + d * 2.0 - hn * 0.4, Hg + d * 2.1 + hn * 4.4, 0.14, 10, mi=0)
    sk.bm_cyl(bm, Hg + d * 2.0, Hg + d * 2.0 + hn * 0.25, 0.45, 16, mi=1)
sk.bm_cyl(bm, Hg + hn * 4.4, P1 + a * 0.3, 0.25, 12, mi=1)
legs = sk.obj_from_bm("Rim_Hopper_Frame", bm, [mt["steel"], mt["gun"]], MG, sharp=40)
site_obs += [hop, legs]
cone_m = fx.cone_mat("Flood_LightShaft", strength=0.06)
for k, (deg, tgt) in enumerate(((-38, Tc.lerp(O - a * 12.0, 0.45)), (52, Tc.lerp(P0, 0.5)), (150, O - a * 12 + far * 8))):
    p, n = pit_pt(rotA(deg, cam_h), PIT["Rp"] * 1.08)
    o, heads = site.flood_mast(f"Flood_Mast_{k + 1}", p, (n * 0.4 + a * 0.6), tgt, mt, MG)
    site_obs.append(o)
    for j, hpos in enumerate(heads):
        tj = Vector(tgt) + side * (j - 0.5) * 6
        N_LIGHTS.append(sl.spot(f"Flood_Spot_{k + 1}{'ab'[j]}", hpos, tj, 10000.0, (1.0, 0.9, 0.78), 32.0, 0.45, 0.3, MG))
        site.light_cone(f"VOL_FloodShaft_{k + 1}{'ab'[j]}", hpos, tj, 26.0, cone_m, MG, bvh)
for j, p in enumerate(flood_loc):                                  # 采矿船腹部泛光灯
    q = L2W(p)
    tj = Tc.lerp(O - a * 10, 0.3 * j + 0.15)
    N_LIGHTS.append(sl.spot(f"Haldis_BellyFlood_{j + 1}", q, tj, 8000.0, (1.0, 0.93, 0.82), 38.0, 0.5, 0.35, MG))
    site.light_cone(f"VOL_BellyShaft_{j + 1}", q, tj, 30.0, cone_m, MG, bvh)
for j, (kind, p) in enumerate(beacons):
    N_LIGHTS.append(sl.point(f"Haldis_Beacon_{j + 1}_{kind}", L2W(p), 300.0 if kind == "amber" else 160.0, BEACON_COL[kind], 0.1, MG))
bpy.data.objects["Haldis_Beacons"].visible_shadow = False
LAYER["MG"] += [o.name for o in site_obs]

# ---------------------------------------------------------------- 运矿拖船 ×3 + 矿石集装箱 ×2
def vframe(pos, fwd, up=a):
    x = Vector(fwd).normalized()
    z = (Vector(up) - x * Vector(up).dot(x)).normalized()
    M = Matrix((x, z.cross(x), z)).transposed().to_4x4()
    M.translation = pos
    return M


veh = []


def beacon_lights(prefix, M, pts, kinds, power=220.0):
    for j, (p, kd) in enumerate(zip(pts, kinds)):
        N_LIGHTS.append(sl.point(f"{prefix}_Beacon_{j + 1}", M @ p, power if kd == "amber" else power * 0.6, BEACON_COL[kd], 0.08, MG))


T1 = O + a * 17.0 - x_s * 47.0 + cam_h * 16.0
f1 = (S - a * 3.0 - T1).normalized()
M1 = vframe(T1, f1)
obs, bl = build_tug("Tug_VMT2", M1, mt, MG, "VM-T2")
veh += obs
beacon_lights("Tug_VMT2", M1, bl, ("amber", "red"))
Mc = vframe(T1 + f1 * 7.55, f1)
obs, cb = build_container("OreContainer_A", Mc, mt, MG, "VELLMARK  NI-FE ORE  38 t")
veh += obs
beacon_lights("OreContainer_A", Mc, cb, ("amber", "amber"))
T2 = S - x_s * 20.0 - y_s * 12.0 + a * 7.0
M2 = vframe(T2, (S - x_s * 12.0 - T2), a)
obs, bl = build_tug("Tug_VMT3", M2, mt, MG, "VM-T3")
veh += obs
beacon_lights("Tug_VMT3", M2, bl, ("amber", "red"))
T3 = O + a * 11.0 + xs * 46.0 + far * 12.0
f3 = (O - a * 2.0 + xs * 20.0 - T3).normalized()
M3 = vframe(T3, f3)
obs, bl = build_tug("Drone_VMS1", M3, mt, MG, "VM-S1")
veh += obs
beacon_lights("Drone_VMS1", M3, bl, ("amber", "red"))
N_LIGHTS.append(sl.spot("Drone_SearchLight", M3 @ Vector((2.6, 0, -0.4)), O + xs * 22.0 - a * 3.0, 9000.0, (0.85, 0.92, 1.0), 22.0, 0.3, 0.2, MG))
g, gn = pit_pt(rotA(14, dir_cv), PIT["Rp"] * 1.42)
Mc2 = vframe(g + gn * 1.42, dir_cv.cross(gn), gn)
obs, cb = build_container("OreContainer_B", Mc2, mt, MG, "VELLMARK  PGM CONC.  22 t")
veh += obs
beacon_lights("OreContainer_B", Mc2, cb, ("amber", "amber"))
for o in veh:
    if o.name.endswith("_Beacons"):
        o.visible_shadow = False
LAYER["MG"] += [o.name for o in veh]

# ---------------------------------------------------------------- 相机基准（预览）与屏幕空间布景
LENS = 35.0
CAM_T = O + a * 8.0 + far * 1.0
CAM_L = CAM_T + CAMDIR * 118.0
fwd = (CAM_T - CAM_L).normalized()
rgt = fwd.cross(Vector((0, 0, 1))).normalized()
upv = rgt.cross(fwd)
TH = 18.0 / LENS


def scr(u, v, dist):
    return CAM_L + fwd * dist + rgt * (u * TH * dist) + upv * (v * TH * dist)


RM = {"C": sk.rock("Rock_Carbonaceous_C", (0.03, 0.028, 0.027), (0.055, 0.05, 0.046), 0.93, 0.12, 0.0, 1.0),
      "S": sk.rock("Rock_Stony_S", (0.11, 0.095, 0.075), (0.2, 0.17, 0.13), 0.88, 0.15, 0.0, 2.0),
      "M": fx.metal_rock("Rock_Metallic_M", 3.0, 0.12),
      "I": fx.ice_rock("Rock_Icy", 4.0, 0.1)}
ROCKS = [("Asteroid_C1_Carbonaceous", "C", 14.0, (1.5, 1.0, 0.85), -0.72, 0.62, 520.0, 0.0),
         ("Asteroid_C2_ContactBinary", "C", 7.0, (1.7, 1.0, 0.9), 0.58, 0.72, 300.0, 0.35),
         ("Asteroid_C3_Carbonaceous", "C", 24.0, (1.2, 1.0, 0.9), 0.9, 0.22, 700.0, 0.0),
         ("Asteroid_S1_Stony", "S", 10.0, (1.3, 1.1, 0.8), -0.3, 0.86, 640.0, 0.0),
         ("Asteroid_S2_Stony", "S", 4.5, (1.2, 0.9, 0.8), 0.2, 0.9, 240.0, 0.0),
         ("Asteroid_M1_Metallic", "M", 8.0, (1.4, 1.0, 0.95), 0.82, 0.5, 380.0, 0.0),
         ("Asteroid_M2_Metallic", "M", 2.8, (1.1, 1.0, 0.8), -0.78, 0.25, 80.0, 0.0),
         ("Asteroid_I1_Icy", "I", 12.0, (1.25, 1.0, 1.1), -0.95, 0.9, 820.0, 0.0),
         ("Asteroid_I2_Icy", "I", 5.5, (1.1, 1.3, 0.9), 0.42, 0.52, 430.0, 0.0)]
for k, (nm, kind, R, s3, u, v, dist, pinch) in enumerate(ROCKS):
    col = MG if dist < 260 else BG
    o = rk.make_rock(nm, R, s3, 6 if R >= 12 else 5, 40.0 + k * 3.7, RM[kind], col, scr(u, v, dist),
                     (rng.uniform(0, 6.3), rng.uniform(0, 6.3), rng.uniform(0, 6.3)), lump=0.3 if kind != "M" else 0.2,
                     craters=45, pinch=pinch)
    LAYER["MG" if col is MG else "BG"].append(o.name)

# ---------------------------------------------------------------- 远景：小行星剪影 + 赭红行星（BG_ 前缀，不进 glb）
bg_rock = sk.rock("BG_Rock_Far", (0.05, 0.046, 0.042), (0.09, 0.08, 0.07), 0.9, 0.01, 0.0, 6.0)
for k, (u, v, dist, R) in enumerate(((-0.6, 0.62, 2600.0, 60.0), (0.3, 0.92, 4200.0, 120.0), (0.86, 0.5, 1900.0, 25.0),
                                     (-0.2, 0.52, 3100.0, 40.0), (0.62, 0.86, 5400.0, 90.0), (-0.96, 0.25, 2300.0, 30.0))):
    o = rk.make_rock(f"BG_Asteroid_{k + 1}", R, (1.4, 1.0, 0.85), 4, 70.0 + k, bg_rock, BG, scr(u, v, dist),
                     (rng.uniform(0, 6.3), rng.uniform(0, 6.3), 0.0), lump=0.32, craters=25)
    LAYER["BG"].append(o.name)
PL_R = 4200.0
pl_c = scr(-0.95, 1.05, 15500.0)
bm = bmesh.new()
sk.bm_sphere(bm, (0, 0, 0), PL_R, 192, 96)
planet = sk.obj_from_bm("BG_Planet_Corvane", bm, None, BG)
planet.location = pl_c
planet.rotation_euler = (0.35, -0.2, 0.6)
KEY = Vector((-0.88, 0.12, 0.42)).normalized()
planet.data.materials.append(sl.planet_mat("BG_Planet_Surface", PL_R, KEY))
planet.data.materials[0].cycles.emission_sampling = 'NONE'
planet.visible_shadow = False
LAYER["BG"].append(planet.name)

# ---------------------------------------------------------------- 前景：镜头前漂浮碎石（强烈虚化）
rock_fg = sk.rock("Rock_Pebble_FG", (0.06, 0.055, 0.05), (0.14, 0.12, 0.1), 0.9, 6.0, 0.15, 8.0)
for k, (u, v, d, R) in enumerate(((-0.86, -0.84, 0.55, 0.035), (0.88, -0.8, 0.7, 0.045), (0.93, 0.9, 0.6, 0.03))):
    o = rk.make_rock(f"FG_Pebble_{k + 1}", R, (1.3, 1.0, 0.8), 3, 90.0 + k, rock_fg, FG, scr(u, v, d),
                     (rng.uniform(0, 6.3), rng.uniform(0, 6.3), rng.uniform(0, 6.3)), lump=0.35, craters=6, crater_max=0.5)
    LAYER["FG"].append(o.name)
scatter("PS_ForegroundGrit", scr(0.0, -0.6, 2.5), 1.0, 30, 0.01, 11, FG, (2.4, 2.4, 1.0))

# ---------------------------------------------------------------- 环境 / 灯光 / 相机
sk.space_world(seed=5.0, sun_dir=tuple(KEY), sun_glow=1.0, nebula=((0.02, 0.05, 0.12), (0.13, 0.04, 0.16), (0.62, 0.3, 0.14)),
               nebula_strength=0.4, band_normal=(0.3, 0.55, 1.0), shine_dir=tuple((pl_c - O).normalized()),
               shine_color=(0.35, 0.22, 0.12), shine_strength=0.2, ambient_strength=0.6)
key, rim, fill = sk.three_point(tuple(KEY), key=7.0, rim_dir=(0.65, 0.7, 0.15), rim=2.2, fill_dir=(0.2, -0.8, -0.5), fill=0.12)
cam0 = sk.camera("Cam_Preview", tuple(CAM_L), tuple(CAM_T), lens=LENS, fstop=1.4, focus=tuple(O + a * 12.0))
L1 = Tc + n_c * 4.0 + cam_h * 8.0 + side * 3.0
cam1 = sk.camera("Cam_Detail_DrillContact", tuple(L1), tuple(Tc + n_c * 1.4), lens=50.0, fstop=1.8, focus=tuple(Tc + n_c * 0.3))
# 特写距光束仅 ~9 m：光束/火花/热斑自发光照亮坑壁，线性中位亮度 ≈ 1.0（全景曝光下发白）。只给该相机加 3 档 ND 减光镜，
# 预览 / detail_02 不受影响（减光镜仅对 1 m 内的相机光线生效）。
sl.nd_filter(cam1, 3.0)
L2 = L2W((18.5, -18.0, 5.0))
cam2 = sk.camera("Cam_Detail_HullBeacons", tuple(L2), tuple(L2W((6.5, -3.2, 0.6))), lens=45.0, fstop=2.0, focus=tuple(L2W((9.0, -2.75, 3.4))))
for c, tgt in ((cam1, Tc + n_c * 0.3), (cam2, L2W((9.0, -2.75, 3.4)))):
    h = bvh.ray_cast(c.location, (tgt - c.location).normalized())
    if h[0] is not None and h[3] < (tgt - c.location).length - 0.5:
        print("[S4] WARNING camera view blocked by asteroid:", c.name, round(h[3], 2))
for c in (cam1, cam2):
    h = bvh.ray_cast(c.location + a * 60.0, -a)
    if h[0] is not None and h[3] < 60.0:
        print("[S4] WARNING camera inside rock:", c.name)
sk.compositor(glare=0.25, threshold=2.0, size=0.5)
sk.setup_render(2048, 256)
cy = bpy.context.scene.cycles
bpy.context.scene.render.use_persistent_data = False
cy.volume_step_rate, cy.volume_max_steps, cy.volume_bounces = 2.0, 128, 0

# ---------------------------------------------------------------- 统计与收尾
meshes = [o for o in sc.objects if o.type == 'MESH' and not o.get("sk_noexport")]
lights = [o for o in sc.objects if o.type == 'LIGHT']
print(f"[S4] meshes={len(meshes)} lights={len(lights)} FG={len(LAYER['FG'])} MG={len(LAYER['MG'])} BG={len(LAYER['BG'])}", flush=True)
extra = {
    "scene_objects": {"meshes": len(meshes), "lights": len(lights), "foreground": LAYER["FG"], "midground": LAYER["MG"],
                      "background": LAYER["BG"]},
    "lighting": {"key": "远处恒星平行光 Key_Sun（7 W/m², 0.53° 硬光，与程序化 HDRI 太阳方向一致，自 -X 侧上方低角度掠射采坑）",
                 "rim": "冷色轮廓平行光 Rim_Light（3 W/m², 自右后方）+ 0.25 冷色补光",
                 "accents": "钻探热斑橙色点光 2 + 光束青白点光 3 + 坑口泛光灯塔聚光 6 + 船腹泛光聚光 4 + 拖船探照聚光 1"
                            " + 琥珀/红/绿警示信标点光（锚定桩 4、采矿船 6、集装箱 4、拖船 6）；共 %d 盏灯" % len(lights)},
    "atmosphere": "有界体积：VOL_PitDust（采坑上方立方体域，Principled Volume + 噪声密度 + 边缘衰减，被泛光灯照出光柱）、"
                  "VOL_DrillPlume（钻探点球形尘埃云，高密度噪声 + 中心热辐射）、VOL_BeamHalo（光束圆柱域径向高斯发光体积）、VOL_FloodShaft/VOL_BellyShaft ×10（沿泛光灯聚光方向的锥形发光体积域，长度由射线求地面，径向高斯 × 沿程衰减 × 噪声尘埃，配合真实聚光 + 采坑尘埃散射形成光柱）；"
                  "体积步长 = 0.1×域尺寸×材质步长×2，max_steps 128，volume_bounces 0（单次散射）。粒子：毛发粒子体积分布 + 随机朝向，"
                  "实例化 4 种碎块：PS_PitDebris 2600 颗、PS_DrillDebris 700 颗、PS_ForegroundGrit 45 颗；火花为 380 条黑体色温迹线网格。",
    "procedural_textures": ["SK_HullPBR 面板接缝/子面板/边缘磨损/AO 污渍/流痕/双向划痕", "警示斜纹 + 磨损斑驳",
                            "主小行星：风化表土噪声色差 + Pointiness 凹处积尘 + 新鲜开采面岩层条带 + 噪声等值面矿脉 + 黑体热斑 + Voronoi 冷却裂纹",
                            "rock（碳质/石质）多层噪声 + Voronoi 坑 + AO", "metal_rock 金属块体噪声", "ice_rock 冰面 + 尘壳 + 裂隙",
                            "喷管回火色 + 冷却管凹凸", "镀膜玻璃薄膜干涉", "熔岩黑体 + Voronoi 结壳", "行星噪声地貌 + 极冠 + 菲涅尔大气",
                            "体积噪声密度", "程序化星空/星云 HDRI", "位移修改器 Clouds 噪声 + Voronoi 坑"],
    "cameras": {"preview": "35mm f/1.4 全景：前景虚化碎石 + 中景采坑/采矿船/钻探光束/拖船 + 背景小行星群、远处剪影、行星与星空",
                "detail_01": "50mm f/1.8 + 3 档 ND 钻探光束接触点特写：熔融亮斑、火花迹线、尘埃云、发亮矿脉",
                "detail_02": "45mm f/2.0 采矿船驾驶舱与储矿舱前部：琥珀信标、警示条纹、面板/铆钉、舰名标识"},
}
sk.finish(HERE, "asteroid_mining.blend", {"preview": cam0, "detail_01": cam1, "detail_02": cam2}, glb_faces=350000, extra=extra)

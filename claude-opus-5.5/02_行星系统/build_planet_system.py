# 02 行星系统 · 原创气态巨行星「欧瑞凡 Oruvane」及其环系、卫星与碎屑带（Blender 4.5 无头 + Cycles）
# 尺度压缩：行星半径 100、环外径 235、卫星半径 4.5–10、相机距行星 ≤ 700 单位
# 前景 FG：漂浮碎石 + 尘埃微粒 + 体积尘埃 | 中景 MG：3 颗卫星 + 民用探测器 | 背景 BG：行星/大气/5 条环/环颗粒/远处天体/伴星
# 运行：E:\Blender\blender.exe -b --factory-startup -P build_planet_system.py -- [--quick] [--only preview]
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_shared"))
sys.path.insert(0, HERE)
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
import spacekit as sk
import scene_lib as sl
import scene_mats as smat

rng = random.Random(2)
sc = sk.reset()
FG, MG, BG = sk.coll("FG_前景"), sk.coll("MG_中景"), sk.coll("BG_背景")
R_P, O = 100.0, Vector((0.0, 0.0, 0.0))
D2R = math.radians

# ---------------------------------------------------------------- 方向与坐标系（均由 preview 相机基推导，保证三机位光照一致）
C0 = Vector((0.0, -660.0, 75.0))
B0 = sl.basis(O - C0)
f0, r0, u0 = B0
K0, SHIFT0 = 36.0 / 40.0, (-0.12, -0.13)
S = (-0.926 * r0 - 0.10 * f0 + 0.3625 * u0).normalized()          # 指向太阳（左侧略后上方，与 HDRI 太阳一致）
KC = (f0 + 0.162 * r0 + 0.198 * u0).normalized()                   # 指向远处蓝白伴星（preview 右上角，冷色轮廓光来源）
up_ = math.cos(D2R(-6)) * u0 + math.sin(D2R(-6)) * r0
N = (math.cos(D2R(17)) * up_ - math.sin(D2R(17)) * f0).normalized()  # 环平面法线（自转轴，相机在环面上方 17°）
Xl = (r0 - r0.dot(N) * N).normalized()
RT = Matrix((Xl, N.cross(Xl), N)).transposed()                     # 行星局部 → 世界
TILT = RT.to_euler()


def L2W(p):
    return RT @ Vector(p)


def W2L(p):
    return RT.transposed() @ Vector(p)


def lonlat(lon, lat):
    return Vector((math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)))


S_l, cam_l = W2L(S), W2L(-f0)
lam_c, lam_s = math.atan2(cam_l.y, cam_l.x), math.atan2(S_l.y, S_l.x)
lam_st = lam_c + 0.42 * math.atan2(math.sin(lam_s - lam_c), math.cos(lam_s - lam_c))   # 风暴位于向阳面、面向相机
# ---------------------------------------------------------------- 材质（全部 Principled BSDF / Principled Volume + 程序化节点）
DB1 = sl.img2world(C0, B0, -0.22, -0.18, 17.0, K0, SHIFT0)          # 前景尘埃团中心（光柱所在）
DUST_D0 = 0.003
ATMO = (1.6, 0.07, 108.0, 0.72)                                     # 大气标高 H、底部密度 d0、外缘半径、各向异性
storm = (lonlat(lam_st, D2R(27)), 0.2, 6.0)
vort = [(lonlat(lam_st + D2R(a), D2R(la)), rd, tw) for a, la, rd, tw in
        ((28, 41, 0.035, -3.5), (12, 13, 0.03, 3.0), (-18, -6, 0.04, -3.0), (-25, 50, 0.03, 2.5),
         (42, 22, 0.028, 3.5), (-40, 33, 0.026, -3.0))]
M = {
    "planet": smat.planet("GasGiant_Oruvane_Clouds", R_P, S, storm, vort),
    "atmo": smat.atmosphere("Atmosphere_Haze_Volume", R_P, ATMO[0], ATMO[1], ATMO[2], (0.42, 0.66, 1.0), ATMO[3], 0.02, (0.78, 0.87, 1.0)),
    "haze": smat.atmosphere("Cinder_SO2_Haze_Volume", 7.0, 0.2, 0.22, 7.7, (1.0, 0.78, 0.5), 0.45, 0.15),
    "dust": smat.dust("FG_Dust_Volume", DUST_D0, (0.85, 0.82, 0.78), 0.05, 0.3, 0.15,
                      blobs=((DB1, 8.0, 12.0), (sl.img2world(C0, B0, 0.1, -0.32, 26.0, K0, SHIFT0), 10.0, 5.0)), base=0.06),
    "rime": smat.ice_moon("Moon_Rime_IceCrust", 10.0),
    "cinder": smat.lava_moon("Moon_Cinder_Volcanic", 7.0, 12.0),
    "talus": sk.rock("Moon_Talus_Regolith", base=(0.13, 0.12, 0.11), alt=(0.27, 0.24, 0.21), scale=0.35, seed=4.0),
    "rock_a": sk.rock("Rock_Basalt", base=(0.11, 0.1, 0.095), alt=(0.24, 0.21, 0.18), scale=1.4, seed=1.0),
    "rock_b": sk.rock("Rock_Chondrite", base=(0.16, 0.14, 0.12), alt=(0.32, 0.27, 0.21), scale=1.8, metal_flecks=0.5, seed=2.0),
    "rock_c": smat.ice_rock("Rock_DirtyIce", seed=3.0, dirt=0.75),
    "chunk": smat.ice_rock("RingChunk_Ice", seed=5.0, dirt=0.35),
    "chunk_fine": smat.ice_rock("RingChunk_IceFine", seed=6.0, dirt=0.45, scale=14.0,
                                ice=((0.34, 0.36, 0.38), (0.5, 0.52, 0.54))),
    "chunk2": smat.ice_rock("RingChunk_IceDusty", seed=7.0, dirt=0.6),
    "far": sk.rock("BG_FarMoon_Rock", base=(0.2, 0.18, 0.16), alt=(0.36, 0.32, 0.28), scale=0.08, seed=9.0),
    "dwarf": smat.ice_moon("BG_IceDwarf_Crust", 20.0),
    "star": sk.emission("BG_CompanionStar_Glow", (0.72, 0.84, 1.0), 400.0),
    "p_white": sk.hull("Probe_Hull_White", (0.72, 0.72, 0.7), panel=0.22, seam=0.003, wear=0.3, grime=0.35, scratches=0.35, seed=11.0),
    "p_frame": sk.hull("Probe_Frame_Ti", (0.3, 0.3, 0.31), metal=0.9, rough=0.32, panel=0.4, seam=0.002, wear=0.2, seed=12.0),
    "p_mli": sk.mli_foil("Probe_MLI_Gold", scale=4.0),
    "p_cells": sk.solar_cells("Probe_SolarCells", cell=0.05),
    "nav_r": sk.emission("Nav_Red", (1.0, 0.04, 0.02), 60.0),
    "nav_g": sk.emission("Nav_Green", (0.05, 1.0, 0.15), 60.0),
    "strobe": sk.emission("Nav_Strobe", (1.0, 0.95, 0.9), 80.0),
}
RINGS = [("Ring_D_Faint", 112.0, 128.0, ((0.3, 0.27, 0.24), (0.42, 0.38, 0.34), (0.5, 0.46, 0.42)), 0.1, (), 0.0),
         ("Ring_C_Dusky", 130.0, 153.0, ((0.3, 0.26, 0.23), (0.45, 0.4, 0.35), (0.56, 0.52, 0.47)), 0.28, ((141.5, 0.7),), 0.0),
         ("Ring_B_Bright", 155.0, 197.0, ((0.7, 0.58, 0.48), (0.82, 0.72, 0.6), (0.9, 0.84, 0.74)), 0.85,
          ((171.0, 0.9), (183.5, 0.6)), 0.0),
         ("Ring_A_Outer", 204.0, 227.0, ((0.56, 0.58, 0.6), (0.68, 0.68, 0.66), (0.78, 0.74, 0.68)), 0.55, ((219.5, 1.1),), 0.0),
         ("Ring_F_Thread", 233.5, 235.5, ((0.8, 0.84, 0.88), (0.88, 0.9, 0.92), (0.95, 0.96, 0.97)), 0.5, (), 0.7)]
for i, (nm, a, b_, cols, al, gaps, cl) in enumerate(RINGS):
    M[nm] = smat.ring(nm + "_Mat", a, b_, cols, al, 13.7 * i + 3.0, gaps, cl)

# ---------------------------------------------------------------- 背景：气态巨行星 + 大气壳 + 环系
bm = bmesh.new()
sk.bm_sphere(bm, (0, 0, 0), R_P, 384, 192)
planet = sk.obj_from_bm("GasGiant_Oruvane", bm, M["planet"], BG, sharp=None)
planet.rotation_euler = TILT
atmo = sl.shell("VOL_Atmosphere", 108.0, 99.5, M["atmo"], BG, 256, 128)
rings = []
for nm, a, b_, *_ in RINGS:
    o = sl.annulus(nm, a, b_, 720, 1 if b_ - a < 5 else 2, M[nm], BG)
    o.rotation_euler = TILT
    rings.append(o)
# ---------------------------------------------------------------- detail_02 机位几何：夜侧，太阳藏在行星盘边缘后方，火山卫星处于行星本影
a_ = (KC - KC.dot(S) * S).normalized()
a_ = Matrix.Rotation(D2R(30), 3, S) @ a_
fdc = (math.cos(D2R(3)) * S - math.sin(D2R(3)) * a_).normalized()          # 太阳在画面中心上方 3°、行星边缘内 4°
udc = (math.sin(D2R(3)) * S + math.cos(D2R(3)) * a_).normalized()
rdc = fdc.cross(udc)
Cd = O - 340.0 * (math.cos(D2R(10)) * fdc - math.sin(D2R(10)) * udc)
md = (math.cos(D2R(21)) * fdc - math.sin(D2R(21)) * udc + 0.07 * rdc).normalized()
Mc = Cd + 24.0 * md

# ---------------------------------------------------------------- 中景：三颗各不相同的卫星
def moon(name, R, subdiv, center, mat, seed, elong=(1, 1, 1), amp=0.01, cr=(0, 0.05, 0.3, 0.1), calderas=0, sub=0):
    r_ = random.Random(seed)
    me, u = sl.ico_mesh(name, subdiv)
    off = [r_.uniform(-40, 40) for _ in range(3)]
    h = amp * sl.fbm(u, 2.2, off, 6) + amp * 0.4 * sl.fbm(u, 7.0, off, 4, kind='ridged')
    if cr[0]:
        h += sl.craters(u, r_, cr[0], cr[1], cr[2], depth=cr[3])
    if calderas:
        h += sl.craters(u, r_, calderas, 0.04, 0.12, depth=0.35, slope=1.0, floor=0.55)
        for _ in range(4):                                  # 盾状火山隆起
            c = np.array([r_.gauss(0, 1) for _ in range(3)]); c /= np.linalg.norm(c)
            h += 0.018 * np.exp(-(np.arccos(np.clip(u @ c, -1, 1)) / 0.22) ** 2)
    o = sl.mesh_obj(name, me, u * (1.0 + h)[:, None] * np.array(elong) * R, mat, MG)
    o.location = center
    o.rotation_euler = (r_.uniform(0, 6.3), r_.uniform(0, 6.3), r_.uniform(0, 6.3))
    if sub:
        m = o.modifiers.new("Subdivision", 'SUBSURF')
        m.levels = m.render_levels = sub
    return o


P_rime = sl.img2world(C0, B0, -0.22, -0.06, 190.0, K0, SHIFT0)
P_talus = sl.img2world(C0, B0, -0.03, -0.29, 150.0, K0, SHIFT0)
rime = moon("Moon_Rime", 10.0, 7, P_rime, M["rime"], 21, amp=0.004, cr=(7, 0.1, 0.4, 0.05))
talus = moon("Moon_Talus", 6.0, 7, P_talus, M["talus"], 22, elong=(1.0, 0.8, 0.68), amp=0.06, cr=(75, 0.04, 0.5, 0.3))
cinder = moon("Moon_Cinder", 7.0, 8, Mc, M["cinder"], 23, amp=0.008, cr=(25, 0.02, 0.15, 0.12), calderas=14)
cinder.rotation_euler = (0, 0, 0)
haze = sl.shell("VOL_CinderHaze", 7.7, 6.9, M["haze"], MG, 128, 64)
haze.location = Mc
# ---------------------------------------------------------------- detail_01 机位：环 A 内掠射，相机距环面 1.2
phc = lam_s + D2R(70)
e_r, e_p, ez = Vector((math.cos(phc), math.sin(phc), 0)), Vector((-math.sin(phc), math.cos(phc), 0)), Vector((0, 0, 1))
PSI, PITCH = D2R(31), D2R(4)
vh = (-math.cos(PSI) * e_r + math.sin(PSI) * e_p).normalized()
c1_l = 221.0 * e_r + 1.2 * ez
v1_l = vh * math.cos(PITCH) - ez * math.sin(PITCH)
C1, F1 = L2W(c1_l), L2W(v1_l)
UP1 = L2W((ez + 0.07 * vh.cross(ez)).normalized())        # 轻微倾斜构图
B1 = sl.basis(F1, UP1)
K1 = 36.0 / 35.0


def ring_ok(r):
    return 204.5 < r < 227.0 and not (abs(r - 219.5) < 0.55 and rng.random() < 0.85)


def debris(n, tmax, smin, sk_, pw, tmin=0.4):
    pts, sz = [], []
    while len(pts) < n:
        t = tmin + tmax * rng.random() ** (1 / 0.7)
        al = rng.uniform(-0.78, 0.78)
        h = Vector((vh.x * math.cos(al) - vh.y * math.sin(al), vh.x * math.sin(al) + vh.y * math.cos(al), 0))
        p = c1_l + t * h
        p.z = max(-1.3, min(1.3, rng.gauss(0.0, 0.42)))
        if not ring_ok(p.xy.length) or (p - c1_l).length < 0.45:
            continue
        pts.append(tuple(p))
        sz.append(smin + sk_ * rng.random() ** pw)
    return np.array(pts), np.array(sz)


pts, sz = debris(3600, 60.0, 0.008, 0.1, 4.0)
fine = sl.scatter("Ring_Debris_Fine", pts, sz, rng, M["chunk_fine"], BG, ico=2, amp=1.1, freq=1.8)
pts, sz = debris(90, 26.0, 0.05, 0.2, 3.0, tmin=1.0)
coarse = sl.scatter("Ring_Debris_Coarse", pts, sz, rng, M["chunk2"], BG, ico=3, amp=1.0, freq=1.8)
for o in (fine, coarse):
    o.rotation_euler = TILT
heroes = []
for i, (x, y, t, s, mt) in enumerate(((0.13, -0.17, 2.6, 0.2, "chunk"), (-0.36, -0.36, 1.9, 0.16, "chunk2"),
                                      (0.36, -0.08, 6.5, 0.4, "chunk"), (-0.1, 0.0, 11.0, 0.42, "chunk2"),
                                      (0.38, -0.42, 1.5, 0.12, "chunk"), (-0.4, -0.08, 4.5, 0.26, "chunk"))):
    p = sl.img2world(C1, B1, x, y, t, K1)
    heroes.append(sl.rock(f"Ring_Chunk_Hero_{i + 1:02d}", s, 300 + i, M[mt], BG, p, subdiv=5, cuts=3,
                          elong=(1.0, 0.85, 0.7), pits=2))
FOCUS1 = heroes[0].location.copy()
# ---------------------------------------------------------------- 前景：漂浮碎石（形状各异，部分在画外用于投射光柱阴影）+ 尘埃微粒 + 体积尘埃
FG_ROCKS = ((-0.42, -0.40, 3.2, 0.75, "rock_a"), (-0.28, -0.47, 4.6, 0.55, "rock_b"), (-0.47, -0.14, 5.5, 0.5, "rock_a"),
            (-0.18, -0.38, 9.0, 0.45, "rock_c"), (0.45, -0.44, 2.6, 0.62, "rock_b"), (0.37, -0.30, 8.0, 0.4, "rock_a"),
            (-0.45, 0.39, 4.2, 0.5, "rock_b"), (-0.31, 0.47, 8.5, 0.45, "rock_a"), (0.09, -0.46, 11.0, 0.33, "rock_c"),
            (0.47, 0.06, 6.5, 0.36, "rock_b"), (-0.62, -0.05, 10.0, 1.6, "rock_a"), (-0.66, 0.22, 18.0, 2.2, "rock_b"),
            (-0.6, -0.36, 14.0, 1.3, "rock_c"))
fg_rocks = []
for i, (x, y, t, s, mt) in enumerate(FG_ROCKS):
    p = sl.img2world(C0, B0, x, y, t, K0, SHIFT0)
    st = i % 4
    fg_rocks.append(sl.rock(f"FG_Rock_{i + 1:02d}", s, 100 + i, M[mt], FG, p, subdiv=5,
                            cuts=(5, 2, 7, 3)[st], elong=((1.0, 0.8, 0.6), (1.3, 0.7, 0.55), (0.9, 0.85, 0.75), (1.5, 0.6, 0.45))[st],
                            pits=(2, 4, 0, 1)[st]))
pS = (u0 - u0.dot(S) * S).normalized()                             # 画外遮光岩：位于尘埃团与太阳之间，阴影柱穿过尘埃团
qS = S.cross(pS)
for j, (d, a, b_, s_) in enumerate(((11.0, 0.0, 0.0, 2.4), (14.0, 4.5, -2.0, 1.9), (9.0, -4.0, 2.5, 1.6))):
    fg_rocks.append(sl.rock(f"FG_Rock_Caster_{j + 1}", s_, 150 + j, M["rock_a"], FG, DB1 + d * S + a * pS + b_ * qS,
                            subdiv=5, cuts=4, elong=(1.2, 0.75, 0.6), pits=2))
mp, ms = [], []
for _ in range(900):
    t = 1.5 + 40.0 * rng.random() ** 1.3
    mp.append(tuple(sl.img2world(C0, B0, rng.uniform(-0.62, 0.55), rng.uniform(-0.6, 0.55), t, K0, SHIFT0)))
    ms.append(0.003 + 0.016 * rng.random() ** 3)
motes = sl.scatter("FG_DustMotes", np.array(mp), np.array(ms), rng, M["chunk"], FG, ico=1, amp=0.4)
dustbox = sl.box_volume("VOL_DustCloud", C0 + 36.0 * f0 - 10.0 * r0 - 8.0 * u0, (r0, u0, f0), (50.0, 46.0, 35.0), M["dust"], FG)

# ---------------------------------------------------------------- 中景：民用巡天探测器（导航灯 = 点缀光源）
P_probe = sl.img2world(C0, B0, 0.28, -0.20, 42.0, K0, SHIFT0)
Zp = (S - 0.6 * f0).normalized()
Xp = (r0 + 0.35 * u0 - (r0 + 0.35 * u0).dot(Zp) * Zp).normalized()
MP = Matrix.Translation(P_probe) @ Matrix((Xp, Zp.cross(Xp), Zp)).transposed().to_4x4()
probe = [sk.place(sk.lathe("Probe_Bus", [(0.0, -0.4), (0.42, -0.4), (0.42, 0.4), (0.0, 0.4)], 6, M["p_mli"], col=MG), MP)]
sk.hard(probe[0], 0.012, 2, 30)
bm = bmesh.new()
sk.bm_cyl(bm, (0, 0, 0.4), (0, 0, 0.47), 0.38, 24)
sk.bm_box(bm, (0.2, 0.12, 0.53), (0.12, 0.1, 0.12))
sk.bm_cyl(bm, (-0.2, 0.1, 0.47), (-0.2, 0.1, 0.62), 0.04, 12)
sk.bm_box(bm, (0, -0.3, 0.52), (0.16, 0.08, 0.1))
probe.append(sk.place(sk.obj_from_bm("Probe_InstrumentDeck", bm, M["p_white"], MG), MP))
sk.hard(probe[-1], 0.006, 2, 30)
probe.append(sk.dish("Probe_Dish", 0.55, 0.3, [M["p_white"], M["p_frame"]], M=MP @ Matrix.Translation((0, 0, 0.62)), col=MG))
for side, ang in (("Port", math.pi), ("Stbd", 0.0)):
    probe.append(sk.solar_wing(f"Probe_SolarWing_{side}", 3, 0.55, 0.6, [M["p_cells"], M["p_frame"]],
                               M=MP @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Translation((0.42, 0, 0)), col=MG))
bm = bmesh.new()
sk.bm_cyl(bm, (0, -0.36, -0.2), (0, -2.1, -0.45), 0.016, 8)
sk.bm_cyl(bm, (0, -2.1, -0.45), (0, -2.22, -0.47), 0.045, 12)
sk.bm_cyl(bm, (0.1, 0.36, -0.3), (0.35, 1.3, -0.4), 0.008, 6)
probe.append(sk.place(sk.obj_from_bm("Probe_Boom_Magnetometer", bm, M["p_frame"], MG), MP))
nav = []
for nm, pos, mt, colr, pw in (("Port", (-2.5, 0, 0), "nav_r", (1.0, 0.05, 0.02), 6.0), ("Stbd", (2.5, 0, 0), "nav_g", (0.05, 1.0, 0.15), 6.0),
                              ("Strobe", (0, 0.0, -0.46), "strobe", (1.0, 0.95, 0.9), 10.0)):
    bm = bmesh.new()
    sk.bm_sphere(bm, pos, 0.035, 12, 6)
    sk.bm_cyl(bm, (pos[0], pos[1], pos[2] - 0.06), (pos[0], pos[1], pos[2] - 0.02), 0.02, 8, mi=1)
    probe.append(sk.place(sk.obj_from_bm(f"Probe_NavLamp_{nm}", bm, [M[mt], M["p_frame"]], MG), MP))
    nav.append(sl.point_light(f"Accent_Probe_Nav{nm}", MP @ Vector(pos), pw, colr, 0.03))
# ---------------------------------------------------------------- 远景：远处小天体 + 蓝白伴星（BG_ 前缀：不计面数、不导出 glb）
def far_body(name, R, pos, mat, seed, subdiv=6, cr=(30, 0.05, 0.4, 0.2)):
    r_ = random.Random(seed)
    me, u = sl.ico_mesh(name, subdiv)
    h = 0.03 * sl.fbm(u, 2.0, (seed, 1, 2), 5) + sl.craters(u, r_, cr[0], cr[1], cr[2], depth=cr[3])
    o = sl.mesh_obj(name, me, u * (1 + h)[:, None] * R, mat, BG)
    o.location = pos
    return o


far1 = far_body("BG_FarMoon_Ash", 16.0, sl.img2world(C0, B0, -0.06, 0.40, 1500.0, K0, SHIFT0), M["far"], 31)
far2 = far_body("BG_IceDwarf", 20.0, sl.img2world(C0, B0, -0.38, 0.16, 2200.0, K0, SHIFT0), M["dwarf"], 32, cr=(8, 0.08, 0.3, 0.05))
bm = bmesh.new()
sk.bm_sphere(bm, (0, 0, 0), 3.5, 24, 12)
star = sk.obj_from_bm("BG_CompanionStar", bm, M["star"], BG)
star.location = C0 + 2600.0 * KC
star.visible_shadow = False

# ---------------------------------------------------------------- 灯光：太阳主光 + 伴星冷色轮廓光 + 行星反照补光 + 点缀光源
key = sk.sun("Key_Sun", S, 4.6, (1.0, 0.94, 0.86), 0.53)
rim = sk.sun("Rim_Companion", KC, 1.6, (0.6, 0.74, 1.0), 0.4)
fill = sk.sun("Fill_PlanetShine", f0, 0.45, (0.95, 0.74, 0.52), 20.0)
nl = []
for k, (a, b_, c_) in enumerate(((0.55, 0.8, 0.25), (0.75, 0.45, -0.45))):
    n_sub, n_top = (Cd - Mc).normalized(), (udc - udc.dot(md) * md).normalized()
    p = Mc + 9.2 * (a * n_sub + b_ * n_top + c_ * rdc).normalized()
    nl.append(sl.point_light(f"Accent_Lava_{'AB'[k]}", p, 45.0, (1.0, 0.36, 0.08), 1.2))
fgmg = [o for o in list(FG.all_objects) + list(MG.all_objects) if o.type == 'MESH']
sl.light_link(rim, [o for o in fgmg if o not in (cinder, haze)] + heroes + [fine, coarse], "LL_Rim_Receivers")
limb = sk.sun("Rim_PlanetLimbGlow", (O + 104.0 * udc - Mc).normalized(), 1.4, (0.55, 0.72, 1.0), 12.0)   # 本影中卫星被行星大气光环勾边
sl.light_link(limb, [cinder], "LL_LimbGlow_Receivers")
sl.light_link(fill, [o for o in fgmg if o not in (cinder, haze)], "LL_PlanetShine_Receivers")
LIGHTS = [key, rim, fill, limb] + nl + nav

w = sk.space_world(seed=11.0, sun_dir=tuple(S), sun_color=(1.0, 0.93, 0.84), sun_glow=1.0, stars=1.0,
                   nebula=((0.02, 0.05, 0.14), (0.12, 0.04, 0.18), (0.55, 0.25, 0.16)), nebula_strength=0.3,
                   band_normal=tuple((r0 + 0.9 * u0).normalized()), ambient=(0.012, 0.014, 0.02))
sl.add_star_glow(w, KC, (0.7, 0.82, 1.0), core=25.0, halo=0.5)

# ---------------------------------------------------------------- 相机（全部开景深）
cam0 = sk.camera("Cam_Preview", tuple(C0), tuple(O), lens=40, fstop=1.4, focus=tuple(P_probe), shift=SHIFT0)
cam1 = sk.camera("Cam_Detail_RingGrazing", tuple(C1), tuple(C1 + F1), lens=35, fstop=1.4, focus=tuple(FOCUS1))
sl.aim(cam1, F1, UP1)
cam2 = sk.camera("Cam_Detail_MoonLimb", tuple(Cd), tuple(Cd + fdc), lens=70, fstop=1.4, focus=tuple(Cd + 22.9 * fdc))
sl.aim(cam2, fdc, udc)
sk.compositor(glare=0.3, threshold=1.0, size=0.6, dispersion=0.004, vignette=0.22)
sk.setup_render(2048, 256)
bpy.context.scene.render.use_persistent_data = False
cy = bpy.context.scene.cycles
cy.volume_step_rate, cy.volume_max_steps, cy.volume_bounces = 1.5, 400, 1
cy.transparent_max_bounces = 24
sl.patch_glb_alpha()


def report_view(cam, objs):
    bpy.context.view_layer.update()
    for o in objs:
        p = world_to_camera_view(sc, cam, o.matrix_world.translation)
        print(f"[02] {cam.name:28s} {o.name:24s} x={p.x:6.3f} y={p.y:6.3f} d={p.z:8.1f}", flush=True)


for c, obs in ((cam0, [planet, rime, talus, cinder, probe[0], far1, far2, star] + fg_rocks),
               (cam1, [planet, heroes[0], heroes[2]]), (cam2, [planet, cinder])):
    report_view(c, obs)
print(f"[02] sun elevation over ring plane = {math.degrees(math.asin(S.dot(N))):.1f} deg; "
      f"cinder in umbra: {((Mc - Mc.dot(-S) * (-S)).length < R_P) and Mc.dot(S) < 0}", flush=True)


meshes = [o for o in sc.objects if o.type == 'MESH' and not o.get("sk_noexport")]
names = lambda c: sorted(o.name for o in c.all_objects if o.type == 'MESH' and not o.get("sk_noexport"))
E = lambda o: round(o.data.energy, 2)
extra = {
    "scene_objects": {"meshes": len(meshes), "lights": len(LIGHTS), "volumes": [atmo.name, haze.name, dustbox.name],
                      "foreground": names(FG), "midground": names(MG), "background": names(BG)},
    "lighting": {"key": f"Key_Sun 平行光 {E(key)} 暖白 (1.0,0.94,0.86)，角径 0.53°，方向与程序化 HDRI 太阳一致（preview 画面左侧略后上方）",
                 "rim": [f"Rim_Companion 平行光 {E(rim)} 冷蓝 (0.6,0.74,1.0)，来自 preview 右上角可见的蓝白伴星方向；灯光联动只照亮前/中景、环颗粒与英雄冰岩",
                         f"Rim_PlanetLimbGlow 平行光 {E(limb)} 冷蓝（角径 12°），模拟行星大气光环照亮本影中的火山卫星边缘；灯光联动只照亮 Moon_Cinder"],
                 "fill": f"Fill_PlanetShine 平行光 {E(fill)} 暖橙行星反照光（角径 20°），灯光联动排除行星/环与处于本影中的火山卫星",
                 "accents": [f"{o.name} 点光源 {E(o)} W" for o in nl + nav] +
                            ["自发光：熔岩裂隙/熔岩湖、导航灯罩、伴星 BG_CompanionStar、HDRI 伴星光晕"]},
    "atmosphere": {"planet": f"VOL_Atmosphere 有界薄球壳（外 r={ATMO[2]:.0f} 法线朝外 + 内 r=99.5 法线朝内），Principled Volume，"
                             f"密度 {ATMO[1]}·exp(-(r-100)/{ATMO[0]}) 并在外缘淡出，散射色偏蓝、各向异性 {ATMO[3]}（逆光边缘光环），"
                             "叠加行星材质的向阳侧菲涅尔边缘光",
                   "moon": "VOL_CinderHaze 火山卫星 SO2 薄雾壳（r 6.9–7.7，标高 0.2，暖色）",
                   "dust": f"VOL_DustCloud 与 preview 相机对齐的有界长方体（100×92×70），低频噪声团簇密度（基值 {DUST_D0}，两个高斯尘埃团），"
                           "画外 3 块 FG_Rock_Caster 遮挡阳光，在尘埃团中形成光柱/阴影柱",
                   "particles": f"几何节点实例化：FG_DustMotes {len(mp)} 粒尘埃微粒；Ring_Debris_Fine {len(fine.data.vertices)} + "
                                f"Ring_Debris_Coarse {len(coarse.data.vertices)} 块环冰岩（属性驱动旋转/非均匀缩放 + 按块噪声位移，Realize 后可导出）",
                   "world": f"未使用世界体积；volume_step_rate={cy.volume_step_rate}（材质级 0.02–0.15）、max_steps {cy.volume_max_steps}、"
                            f"volume_bounces {cy.volume_bounces}"},
    "procedural_textures": ["行星：Vector Rotate 螺旋扭曲风暴眼 + 6 个小涡旋、拉伸 fBm 湍流纬向带（22 色阶 ramp）、经向色调噪声、极区斑驳、Layer Weight 菲涅尔",
                            "环：1D 多频噪声细环 + 缝隙 + 团块噪声 + 白噪声颗粒闪烁，透明/半透射混合", "冰卫星：三尺度扭曲 Voronoi 裂纹网 + 沉积晕 + 凹凸",
                            "火山卫星：硫磺色阶 fBm、Voronoi 火山口、二次扰动 Voronoi 边缘熔岩裂隙自发光", "岩石：spacekit rock（色差/AO 污渍/金属颗粒/凹凸）+ 冰岩（尘土混合/冰晶闪点/微裂纹）",
                            "探测器：SK_HullPBR 面板接缝/磨损/划痕、MLI 褶皱箔、太阳电池片网格", "HDRI：星点/银河带/星云/太阳 + 伴星光晕", "体积：指数衰减大气、噪声尘埃"],
    "cameras": {"preview": f"{cam0.data.lens:.0f}mm f/{cam0.data.dof.aperture_fstop:.1f} 对焦探测器（{(P_probe - C0).length:.0f} 单位）："
                           "前景碎石虚化 + 中景冰卫星/碎石卫星/探测器 + 背景行星与环、远处小天体、伴星",
                "detail_01": f"{cam1.data.lens:.0f}mm f/{cam1.data.dof.aperture_fstop:.1f} 位于 A 环内距环面 1.2，掠射环平面："
                             f"近处冰岩颗粒（对焦 {(FOCUS1 - C1).length:.1f} 单位处英雄碎块）+ 后方向阳行星",
                "detail_02": f"{cam2.data.lens:.0f}mm f/{cam2.data.dof.aperture_fstop:.1f} 夜侧：火山卫星边缘（熔岩辉光、大气光环勾边）"
                             "+ 背后被太阳逆光照亮的行星大气光环与背光环"},
}
sk.finish(HERE, "planet_system.blend", {"preview": cam0, "detail_01": cam1, "detail_02": cam2}, glb_faces=380000, extra=extra)

# 01 太空飞船 · ISV-07 ARGONAUT —— 原创近未来核热推进载人星际运输船（高精度版）
# 结构（+X 为船首）：对接口 → 指令舱（驾驶舷窗带 / RCS）→ 居住舱（舷窗 / 舰名）→ 主桁架 + 4 个推进剂贮箱
#                     → 反应堆散热翼 → 推力结构 / 防热板 → 3 台钟形主发动机（摆动作动器 / 涡轮泵 / 管路）
# 运行：E:\Blender\blender.exe -b --factory-startup -P build_spaceship.py -- [--quick]
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_shared"))
sys.path.insert(0, HERE)
import bpy, bmesh
from mathutils import Vector, Matrix
import spacekit as sk
import ship_lib as sl

TAU = math.tau
rng = random.Random(7)
sc = sk.reset()
C_HULL, C_ENG, C_SVC, C_DET = (sk.coll(n) for n in ("Hull", "Propulsion", "Service", "Details"))

# ---------------------------------------------------------------- 材质（全部 Principled + 程序化）
M = {
    "white": sk.hull("Hull_White", (0.66, 0.66, 0.64), tint=(0.57, 0.575, 0.57), panel=1.1, seam=0.008,
                     wear=0.32, grime=0.5, scratches=0.4, seed=1.0),
    "dark": sk.hull("Hull_AntiGlare", (0.03, 0.031, 0.034), tint=(0.05, 0.05, 0.055), rough=0.55, panel=0.6,
                    wear=0.45, grime=0.2, scratches=0.32, edge=(0.45, 0.45, 0.47), seed=2.0),
    "grey": sk.hull("Hull_Grey", (0.19, 0.195, 0.2), tint=(0.14, 0.145, 0.15), metal=0.35, rough=0.42, panel=0.8,
                    wear=0.4, grime=0.45, seed=3.0),
    "metal": sk.hull("Structure_Ti", (0.32, 0.32, 0.33), metal=1.0, rough=0.3, panel=2.5, seam=0.002, var=0.25,
                     wear=0.15, grime=0.55, scratches=0.45, seed=4.0, aniso=0.3),
    "tank": sk.hull("Tank_White", (0.74, 0.73, 0.7), tint=(0.66, 0.655, 0.63), panel=1.6, seam=0.006,
                    wear=0.22, grime=0.4, scratches=0.3, seed=5.0),
    "shield": sk.hull("HeatShield_Ceramic", (0.045, 0.042, 0.04), tint=(0.06, 0.055, 0.05), rough=0.82,
                      panel=0.32, seam=0.004, wear=0.15, grime=0.6, edge=(0.25, 0.24, 0.23), seed=6.0),
    "rad": sk.hull("Radiator_Coat", (0.6, 0.61, 0.63), tint=(0.55, 0.56, 0.58), rough=0.35, panel=0.9, seam=0.004,
                   var=0.3, wear=0.12, grime=0.25, scratches=0.2, seed=7.0, coat=0.0),
    "gold": sk.mli_foil("MLI_Gold", scale=1.6),
    "silver": sk.mli_foil("MLI_Silver", color=(0.82, 0.82, 0.84), rough=0.18, scale=1.4),
    "win": sl.coated_glass("Cockpit_Glass"),
    "port": sl.glass_lit("Porthole_Glass", glow=(1.0, 0.72, 0.45), strength=2.2, pitch=0.9, x_off=6.85, lit=0.72),
    "beta": sl.beta_cloth("BetaCloth_MMOD", 1.45),
    "noz": sl.nozzle_outer("Nozzle_Regen", z_top=1.0, z_exit=-2.6),
    "glow": sl.throat_glow("Nozzle_HotWall", z_hot=0.0, z_cold=-1.5, strength=9.0),
    "chrome": sk.simple("Actuator_Chrome", (0.8, 0.8, 0.82), metal=1.0, rough=0.12, var=0.04),
    "rubber": sk.simple("Black_Composite", (0.018, 0.018, 0.02), rough=0.62, var=0.1, scale=60.0, bump=0.3),
    "copper": sk.simple("Copper_Line", (0.78, 0.43, 0.28), metal=1.0, rough=0.28, var=0.1),
    "paint_w": sk.hull("Paint_White", (0.86, 0.86, 0.84), panel=100.0, wear=0.35, grime=0.3, scratches=0.5, seed=8.0),
    "paint_k": sk.hull("Paint_Black", (0.02, 0.02, 0.022), panel=100.0, wear=0.4, grime=0.1, scratches=0.5, seed=9.0),
    "paint_r": sk.hull("Paint_Red", (0.5, 0.03, 0.02), panel=100.0, wear=0.4, grime=0.3, scratches=0.5, seed=10.0),
    "haz": sl.stripes("Hazard_Stripes", freq=2.2),
    "nav_r": sk.emission("Nav_Red", (1.0, 0.04, 0.02), 60.0),
    "nav_g": sk.emission("Nav_Green", (0.05, 1.0, 0.15), 60.0),
    "strobe": sk.emission("Strobe_White", (1.0, 0.95, 0.9), 80.0),
}
sk.materials._meta(M["haz"], (0.85, 0.55, 0.05), 0.0, 0.5)

# ---------------------------------------------------------------- 工具
def lathe_x(name, prof, x0, segs, mats, col, sharp=35):
    """绕世界 X 轴车削：prof=[(r, dx[, mi])]，dx 为相对 x0 的轴向偏移（+X 方向）。"""
    Mx = Matrix.Translation((x0, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
    return sk.lathe(name, prof, segs, mats, M=Mx, col=col, sharp=sharp)


def scatter_panels(n_rings, n_seg, used, count, kmin, kmax, imin, imax, size_k=(1, 2), size_i=(2, 4), mi=0, kind='panel'):
    out = []
    for _ in range(count * 6):
        if len(out) >= count:
            break
        dk, di = rng.randint(*size_k), rng.randint(*size_i)
        k0, i0 = rng.randint(kmin, max(kmin, kmax - dk)), rng.randint(imin, max(imin, imax - di))
        cells = {(k, i % n_seg) for k in range(k0, k0 + dk) for i in range(i0 - 1, i0 + di + 1)}
        if cells & used or k0 + dk > n_rings:
            continue
        used |= cells
        out.append((k0, k0 + dk, i0, i0 + di, kind, mi))
    return out


def kx(secs, x):
    """x 所在的放样环带索引。"""
    for k in range(len(secs) - 1):
        if min(secs[k][0], secs[k + 1][0]) <= x <= max(secs[k][0], secs[k + 1][0]):
            return k
    return len(secs) - 2


# ---------------------------------------------------------------- 指令舱（超椭圆截面，钝头锥 + 驾驶舷窗带）
N_CM = 64
CM = [(24.6, 0.95, 0.95, 2.0, 0.0), (24.47, 1.38, 1.33, 2.1, 0.0), (24.2, 1.86, 1.76, 2.2, 0.0),
      (23.75, 2.3, 2.15, 2.3, 0.0), (23.15, 2.68, 2.45, 2.4, 0.0), (22.45, 2.95, 2.65, 2.45, 0.0),
      (21.65, 3.12, 2.78, 2.5, 0.0), (20.75, 3.22, 2.86, 2.5, 0.0), (20.0, 3.27, 2.9, 2.5, 0.0)]
CM += [(20.0 - 0.7 * j, 3.28, 2.9, 2.5, 0.0) for j in range(1, 7)]
CM += [(15.45, 3.25, 2.88, 2.45, 0.0), (15.05, 3.1, 2.76, 2.4, 0.0)]
used = set()
reg = [(2, 6, 4, 29, 'raised', 1)]                                   # 驾驶舱防眩黑漆区
reg += [(3, 5, 10 + 3 * c, 13 + 3 * c, 'window', 2) for c in range(4)]  # 4 扇主风挡（i=10..22，关于顶部 i=16 对称）
reg += [(4, 5, 6, 9, 'window', 2), (4, 5, 23, 26, 'window', 2)]        # 侧风挡
used |= {(k, i) for k in range(1, 7) for i in range(4, 30)}
k_h = kx(CM, 17.6)
reg += [(k_h, k_h + 2, -3, 3, 'panel', 3)]                           # 左舷乘员舱门
used |= {(k, i % N_CM) for k in range(k_h - 1, k_h + 3) for i in range(-4, 4)}
reg += [(kx(CM, 21.0), len(CM) - 1, 41, 55, 'raised', 1)]             # 腹部防热瓦区
used |= {(k, i) for k in range(kx(CM, 21.0) - 1, len(CM)) for i in range(40, 56)}
used |= {(k, i % N_CM) for k in range(kx(CM, 21.4), kx(CM, 19.3) + 1) for i in list(range(-5, 5)) + list(range(27, 37))}
reg += scatter_panels(len(CM) - 1, N_CM, used, 26, 5, len(CM) - 2, 0, N_CM, mi=0)
reg += scatter_panels(len(CM) - 1, N_CM, used, 8, 6, len(CM) - 2, 0, N_CM, size_i=(2, 3), mi=3, kind='raised')
cm = sl.hull_loft("CommandModule", CM, N_CM, [M["white"], M["dark"], M["win"], M["grey"]], reg, cap1=False, col=C_HULL)
sk.hard(cm, 0.018, 2, 30, sub=2)

# ---------------------------------------------------------------- 居住舱（圆柱 R=3.2，外加强环 / 舷窗 / 防护板）
R_HAB, N_HAB = 3.2, 72
HAB = [(15.1 - 0.75 * j, R_HAB, R_HAB, 2.0, 0.0) for j in range(13)]
used = {(k, i) for k in range(len(HAB)) for i in list(range(0, 6)) + list(range(30, 42)) + list(range(66, 72))}
reg = scatter_panels(len(HAB) - 1, N_HAB, used, 34, 0, len(HAB) - 1, 0, N_HAB, size_k=(1, 3), size_i=(3, 6), mi=0, kind='raised')
reg += scatter_panels(len(HAB) - 1, N_HAB, used, 16, 0, len(HAB) - 1, 0, N_HAB, size_k=(1, 2), size_i=(2, 3), mi=1)
hab = sl.hull_loft("HabitatModule", HAB, N_HAB, [M["white"], M["grey"]], reg, cap0=False, cap1=False, col=C_HULL)
sk.hard(hab, 0.015, 2, 30, sub=2)

# ---------------------------------------------------------------- 舱段对接环 / 加强环 / 铆钉
def collar(name, x, r0, r1, wid, mat):
    prof = [(r0 - 0.05, -wid / 2), (r1, -wid / 2), (r1 + 0.04, -wid / 2 + 0.06), (r1 + 0.04, -0.06), (r1 + 0.09, -0.03),
            (r1 + 0.09, 0.03), (r1 + 0.04, 0.06), (r1 + 0.04, wid / 2 - 0.06), (r1, wid / 2), (r0 - 0.05, wid / 2)]
    o = lathe_x(name, prof, x, 128, mat, C_HULL)
    sk.hard(o, 0.01, 2, 30, sub=1)
    return o

collar("Collar_CM_HAB", 15.07, 3.05, 3.36, 0.7, M["grey"])
collar("Collar_HAB_SVC", 6.1, 3.0, 3.3, 0.6, M["grey"])
for x in (7.75, 14.05):                                 # 加强环避开舰名区域
    o = lathe_x(f"Stiffener_{x}", [(3.19, -0.09), (3.26, -0.09), (3.28, -0.06), (3.28, 0.06), (3.26, 0.09), (3.19, 0.09)], x, 144, M["white"], C_HULL)
    sk.hard(o, 0.008, 2, 30, sub=1)
pts = []
for x, r in ((15.07 - 0.25, 3.405), (15.07 + 0.25, 3.405), (6.1 - 0.2, 3.345), (6.1 + 0.2, 3.345), (7.75, 3.285), (14.05, 3.285)):
    pts += sk.ring_pts((x, 0, 0), (1, 0, 0), r, 96 if r > 3.3 else 120)
sk.rivets("Rivets_Collars", pts, r=0.018, h=0.014, mat=M["metal"], col=C_DET)

# ---------------------------------------------------------------- 船首对接机构（IDSS 风格：对接环 + 3 导向瓣 + 锁扣）
dock = lathe_x("DockingAdapter", [(0.0, 0.62), (0.62, 0.62), (0.66, 0.66), (0.66, 0.84), (0.72, 0.9), (0.9, 0.9), (0.94, 0.86),
                                  (0.94, 0.62), (0.86, 0.55), (0.86, 0.32), (1.02, 0.22), (1.02, 0.08), (0.98, -0.05)], 24.6, 128,
               M["grey"], C_HULL)
sk.hard(dock, 0.008, 2, 30, sub=1)
bm = bmesh.new()
for j in range(3):
    a = TAU * j / 3 + math.pi / 2
    R3 = Matrix.Rotation(a, 3, 'X') @ Matrix.Rotation(-0.35, 3, 'Z')
    sk.bm_box(bm, Vector((25.6, 0.8 * math.cos(a), 0.8 * math.sin(a))), (0.42, 0.06, 0.5), R3, mi=0)
for j in range(12):
    a = TAU * (j + 0.5) / 12
    sk.bm_box(bm, Vector((25.4, 0.97 * math.cos(a), 0.97 * math.sin(a))), (0.12, 0.08, 0.1), Matrix.Rotation(a, 3, 'X'), mi=1)
sk.bm_cyl(bm, (25.22, 0, 0), (25.26, 0, 0), 0.25, 32, mi=1)
for d in ((0, 1), (1, 0)):
    sk.bm_box(bm, Vector((25.27, 0, 0)), (0.02, 0.36 if d[0] else 0.04, 0.04 if d[0] else 0.36), mi=0)
o = sk.obj_from_bm("DockingPetals", bm, [M["haz"], M["metal"]], C_DET, sharp=40)
sk.hard(o, 0.008, 2, 30)

# ---------------------------------------------------------------- 服务段：主桁架 + 中心管束 + 4 个推进剂贮箱（液氢）
sk.truss("SpineTruss", 18.4, 0.9, 10, 0.075, 0.038, M["metal"], M=Matrix.Translation((-12.2, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'), col=C_SVC)
core = lathe_x("SpineCore", [(0.0, 0.0), (0.42, 0.0), (0.42, 18.0), (0.0, 18.0)], -12.0, 48, M["gold"], C_SVC)
TANK_R, TANK_C = 1.45, 1.95
def tank_profile():
    r, xa, xb, e = TANK_R, -9.0, 2.5, 0.72
    pr = [(r * math.cos(math.radians(a)), xa - e * r * math.sin(math.radians(a)), 0) for a in range(90, -1, -6)]
    xs = [xa + (xb - xa) * t / 14 for t in range(15)]
    for j, x in enumerate(xs):
        band = j in (3, 7, 11)
        pr += [(r + 0.025, x - 0.07, 2), (r + 0.025, x + 0.07, 2)] if band else [(r, x, 1)]
    pr += [(r * math.cos(math.radians(a)), xb + e * r * math.sin(math.radians(a)), 0) for a in range(0, 91, 6)]
    return [(max(p[0], 0.0), p[1], p[2]) for p in pr]
tanks = []
for j, (sy, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
    Mt = Matrix.Translation((0, sy * TANK_C, sz * TANK_C)) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
    t = sk.lathe(f"Tank_LH2_{j + 1}", tank_profile(), 96, [M["silver"], M["beta"], M["grey"]], M=Mt, col=C_SVC, sharp=30)
    sk.mod_subsurf(t, 2)
    tanks.append((t, sy * TANK_C, sz * TANK_C))
bm = bmesh.new()
for _, cy, cz in tanks:
    for x in (-6.5, -0.5):                     # 箍带 + 支撑杆连到桁架角点
        sk.bm_lathe(bm, [(TANK_R + 0.03, -0.09, 0), (TANK_R + 0.07, -0.06, 0), (TANK_R + 0.07, 0.06, 0), (TANK_R + 0.03, 0.09, 0)],
                    96, Matrix.Translation((x, cy, cz)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
        n = Vector((0, -cy, -cz)).normalized()
        p0 = Vector((x, cy, cz)) + n * (TANK_R + 0.05)
        for dx in (-0.6, 0.6):
            sk.bm_cyl(bm, p0, Vector((x + dx, 0.9 * math.copysign(1, cy), 0.9 * math.copysign(1, cz))), 0.05, 12, mi=0)
o = sk.obj_from_bm("TankStraps", bm, M["metal"], C_SVC, sharp=40)
sk.hard(o, 0.006, 2, 35)

# ---------------------------------------------------------------- 反应堆散热翼（每侧 3 段铰接散热板）+ 吊臂
bm = bmesh.new()
for s in (1, -1):
    sk.bm_cyl(bm, (-3.5, s * 0.85, 0), (-3.5, s * 4.65, 0), 0.16, 24, mi=0)
    sk.bm_cyl(bm, (-3.5, s * 4.45, 0), (-3.5, s * 4.75, 0), 0.26, 24, mi=1)
    sk.bm_box(bm, Vector((-3.5, s * 1.25, 0)), (0.7, 0.5, 0.5), mi=1)
    for x in (-5.6, -1.4):
        sk.bm_cyl(bm, (-3.5, s * 1.0, 0.0), (x, s * 4.6, 0.0), 0.05, 10, mi=0)
o = sk.obj_from_bm("RadiatorBooms", bm, [M["metal"], M["grey"]], C_SVC, sharp=40)
sk.hard(o, 0.01, 2, 35)
for s in (1, -1):
    for j in range(3):
        y0 = s * (4.75 + j * 4.05)
        Mr = Matrix.Translation((-3.5, y0, 0)) @ Matrix.Rotation(s * math.pi / 2, 4, 'Z')
        o = sk.radiator(f"Radiator_{'L' if s > 0 else 'R'}{j + 1}", 3.95, 5.0, 14, [M["rad"], M["metal"]], t=0.045, M=Mr, col=C_SVC)
        sk.hard(o, 0.006, 2, 35)

# ---------------------------------------------------------------- 通信：高增益抛物面天线 + 鞭状天线 + 相控阵
bm = bmesh.new()
sk.bm_box(bm, Vector((7.3, 0, 3.22)), (0.9, 0.9, 0.16), mi=0)
sk.bm_cyl(bm, (7.3, 0, 3.2), (7.3, 0, 4.95), 0.13, 24, mi=1)
sk.bm_cyl(bm, (7.3, -0.32, 5.05), (7.3, 0.32, 5.05), 0.16, 24, mi=0)
for s in (1, -1):
    sk.bm_box(bm, Vector((7.3, s * 0.3, 5.15)), (0.24, 0.06, 0.5), mi=0)
for y in (0.55, -0.55):
    sk.bm_cyl(bm, (18.4, y, 2.75), (18.4, y, 2.98), 0.05, 16, mi=0)
    sk.bm_cyl(bm, (18.4, y, 2.95), (18.4, y, 4.3 if y > 0 else 3.8), 0.012, 8, mi=1)
sk.bm_box(bm, Vector((9.5, 0, -3.24)), (2.2, 1.3, 0.12), mi=0)
o = sk.obj_from_bm("CommsMast", bm, [M["grey"], M["metal"]], C_DET, sharp=40)
sk.hard(o, 0.008, 2, 35)
sk.dish("HighGainAntenna", 1.5, 0.82, [M["paint_w"], M["metal"]],
        M=Matrix.Translation((7.3, 0, 5.35)) @ Matrix.Rotation(-0.75, 4, 'Y') @ Matrix.Rotation(0.3, 4, 'X'), segs=128, col=C_DET)
pa = sk.solar_cells("PhasedArray_Tiles", cell=0.09, gap=0.008, base=(0.05, 0.05, 0.055), line=(0.5, 0.42, 0.3), film=0.0)
bm = bmesh.new()
sk.bm_box(bm, Vector((9.5, 0, -3.31)), (2.0, 1.1, 0.03))
o = sk.obj_from_bm("PhasedArray", bm, pa, C_DET, smooth=False)

# ---------------------------------------------------------------- 推力结构（锥段 + 金色 MLI 隔热带）+ 防热板
N_TS = 64
TS = [(-10.9, 2.3, 2.3, 2.0, 0.0), (-11.05, 2.92, 2.92, 2.0, 0.0), (-11.25, 3.05, 3.05, 2.0, 0.0)]
TS += [(-11.25 - 0.6 * j, 3.05 - 0.05 * j, 3.05 - 0.05 * j, 2.0, 0.0) for j in range(1, 7)]
TS += [(-15.05, 2.58, 2.58, 2.0, 0.0)]
used = {(k, i) for k in (2, 4, 5) for i in range(N_TS)}
reg = [(4, 6, 0, N_TS, 'raised', 2), (2, 3, 0, N_TS, 'raised', 4)]   # MLI 隔热带 / 警示涂装带
reg += scatter_panels(len(TS) - 1, N_TS, used, 16, 2, len(TS) - 1, 0, N_TS, size_k=(1, 1), size_i=(3, 5), mi=1)
ts = sl.hull_loft("ThrustStructure", TS, N_TS, [M["grey"], M["dark"], M["gold"], M["metal"], M["haz"]], reg, col=C_ENG)
sk.hard(ts, 0.015, 2, 30, sub=2)
o = lathe_x("HeatShield", [(2.5, 0.02), (2.8, -0.03), (2.86, -0.1), (2.8, -0.2), (0.0, -0.2)], -15.05, 128, M["shield"], C_ENG)
sk.hard(o, 0.01, 2, 30, sub=1)
o = lathe_x("Hazard_Band_Dock", [(0.944, -0.08), (0.95, -0.08), (0.95, 0.08), (0.944, 0.08)], 24.6 + 0.74, 128, M["haz"], C_DET)

# ---------------------------------------------------------------- 3 台主发动机：钟形喷管 + 摆动作动器 + 涡轮泵 + 歧管
RT, RE, LN = 0.3, 1.05, 2.6
X_TOP = -15.55
X_SH = -15.25                                          # 防热板底面
X_THR = X_TOP - (RT * 2.4 + RT * 1.7 * 0.5)          # 喉部 x（bell_nozzle 燃烧室顶 = lc + rc/2）


def bell_r(zl):
    """喷管外壁半径（局部 z，喉部 0，出口 -LN）。"""
    if zl >= 0:
        return RT * 1.7
    P0, P1, P2 = Vector((RT, 0.0)), Vector((RT + (RE - RT) * 0.62, -LN * 0.38)), Vector((RE, -LN))
    best = min((abs(((1 - t) ** 2 * P0 + 2 * (1 - t) * t * P1 + t * t * P2).y - zl), t) for t in [i / 400 for i in range(401)])
    t = best[1]
    return ((1 - t) ** 2 * P0 + 2 * (1 - t) * t * P1 + t * t * P2).x + RE * 0.02


def ring_prof(R, z, rr, n=16, mi=0):
    return [(R + rr * math.cos(TAU * i / n), z + rr * math.sin(TAU * i / n), mi) for i in range(n + 1)]


bm = bmesh.new()
for e, phi in enumerate((math.pi / 2, math.pi / 2 + TAU / 3, math.pi / 2 + 2 * TAU / 3)):
    u = Vector((0, math.cos(phi), math.sin(phi)))
    v = Vector((0, -math.sin(phi), math.cos(phi)))
    c = u * 1.45
    Mn = Matrix.Translation(Vector((X_THR, 0, 0)) + c) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
    sk.bell_nozzle(f"Engine_{e + 1}_Nozzle", RT, RE, LN, segs=144, mats=[M["noz"], M["glow"]], M=Mn, col=C_ENG)
    X = lambda zl: X_THR + zl
    P = lambda zl, r, d: Vector((X(zl), 0, 0)) + c + d * r
    sk.bm_cyl(bm, P(1.35, 0, u), P(0.95, 0, u), 0.34, 32, mi=0)                     # 万向节座
    sk.bm_box(bm, P(1.1, 0, u), (0.18, 0.86, 0.18), Matrix.Rotation(phi, 3, 'X'), mi=1)
    for zl, rr in ((0.62, 0.04), (0.38, 0.035), (0.12, 0.03)):                       # 燃烧室加强箍
        sk.bm_lathe(bm, ring_prof(RT * 1.7 + 0.01, zl, rr, 12, 0), 64, Mn)
    for zl, rr, mi in ((-0.32, 0.065, 2), (-1.05, 0.035, 0), (-1.75, 0.035, 0)):        # 冷却剂歧管 / 帽带
        sk.bm_lathe(bm, ring_prof(bell_r(zl) + rr * 0.6, zl, rr, 12, mi), 96, Mn)
    pc = c + v * 0.82 + u * 0.12                                                       # 涡轮泵（切向偏置）
    sk.bm_cyl(bm, Vector((X(0.95), 0, 0)) + pc, Vector((X(0.05), 0, 0)) + pc, 0.17, 32, mi=0)
    sk.bm_lathe(bm, ring_prof(0.17, 0.0, 0.07, 12, 0), 32, Matrix.Translation(Vector((X(0.3), 0, 0)) + pc) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
    sk.bm_cyl(bm, Vector((X(0.05), 0, 0)) + pc, Vector((X(-0.7), 0, 0)) + pc + v * 0.12, 0.07, 16, r2=0.1, mi=1)
    sl.tube(bm, [Vector((X_SH + 0.05, 0, 0)) + pc + u * 0.25, Vector((X(0.8), 0, 0)) + pc + u * 0.25, Vector((X(0.8), 0, 0)) + pc + u * 0.1], 0.075, 16, 0.12, mi=3)
    sl.tube(bm, [Vector((X(0.2), 0, 0)) + pc - v * 0.12, Vector((X(0.0), 0, 0)) + c + v * 0.55,
                 Vector((X(-0.32), 0, 0)) + c + v * (bell_r(-0.32) + 0.06)], 0.06, 16, 0.15, mi=2)
    for d in (u, -v):                                                                  # 2 个摆动作动器
        a0 = Vector((X_SH - 0.02, 0, 0)) + c + d * 0.98
        a1 = Vector((X(-0.62), 0, 0)) + c + d * (bell_r(-0.62) + 0.07)
        m = a0.lerp(a1, 0.56)
        sk.bm_cyl(bm, a0, m, 0.075, 20, mi=4)
        sk.bm_cyl(bm, m - (a1 - a0).normalized() * 0.05, a1, 0.042, 16, mi=1)
        for p in (a0, a1):
            sk.bm_sphere(bm, p, 0.075, 16, 8, mi=0)
o = sk.obj_from_bm("Engine_Plumbing", bm, [M["metal"], M["chrome"], M["copper"], M["gold"], M["dark"]], C_ENG, sharp=40)
sk.hard(o, 0.006, 2, 35)
for ob in C_ENG.objects:
    if ob.name.endswith("_Nozzle"):
        sk.mod_subsurf(ob, 1)

# ---------------------------------------------------------------- 居住舱舷窗 / 尾部氦气瓶（COPV）/ 中央控制舱
bm = bmesh.new()
for j in range(9):
    for th in (0.2, math.pi - 0.2):
        sl.porthole(bm, sl.cyl_frame(7.3 + 0.9 * j, R_HAB - 0.005, th), 0.2, 0, 1)
o = sk.obj_from_bm("Portholes", bm, [M["grey"], M["port"]], C_HULL, sharp=40)
sk.hard(o, 0.005, 2, 35)
copv = sk.hull("COPV_CarbonWrap", (0.035, 0.035, 0.038), metal=0.2, rough=0.38, panel=0.12, seam=0.002, var=0.4,
               wear=0.3, grime=0.3, scratches=0.4, seed=11.0, coat=0.6)
bm = bmesh.new()
for e in range(3):
    phi = math.pi / 2 + TAU / 6 + e * TAU / 3
    p = Vector((-15.75, 1.15 * math.cos(phi), 1.15 * math.sin(phi)))
    sk.bm_sphere(bm, p, 0.36, 48, 24, mi=0)
    sk.bm_cyl(bm, p + Vector((0.5, 0, 0)), p + Vector((0.2, 0, 0)), 0.06, 12, mi=1)
    sk.bm_lathe(bm, ring_prof(0.362, 0.0, 0.025, 10, 1), 48, Matrix.Translation(p) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
sk.bm_cyl(bm, (-15.2, 0, 0), (-16.1, 0, 0), 0.42, 48, mi=1)
sk.bm_cyl(bm, (-16.1, 0, 0), (-16.35, 0, 0), 0.42, 48, r2=0.25, mi=1)
for j in range(6):
    a = TAU * j / 6
    sk.bm_box(bm, Vector((-15.7, 0.45 * math.cos(a), 0.45 * math.sin(a))), (0.5, 0.08, 0.12), Matrix.Rotation(a, 3, 'X'), mi=0)
o = sk.obj_from_bm("Aft_COPV_Core", bm, [copv, M["metal"]], C_ENG, sharp=40)
sk.hard(o, 0.006, 2, 35)

# ---------------------------------------------------------------- RCS 推进器组 / 航行灯 / 设备箱 / 管线
bm = bmesh.new()
for a in (45, 135, 225, 315):                                          # 前部 RCS（指令舱超椭圆表面）
    ar = math.radians(a)
    y, z = 3.28 * math.copysign(abs(math.cos(ar)) ** 0.8, math.cos(ar)), 2.9 * math.copysign(abs(math.sin(ar)) ** 0.8, math.sin(ar))
    sl.rcs_quad(bm, sl.cyl_frame(17.0, math.hypot(y, z) - 0.04, math.atan2(z, y)), 0, 1)
for a in (0, 90, 180, 270):                                            # 尾部 RCS
    sl.rcs_quad(bm, sl.cyl_frame(-14.3, 2.76, math.radians(a + 45)), 0, 1)
o = sk.obj_from_bm("RCS_Quads", bm, [M["grey"], M["noz"]], C_DET, sharp=40)
sk.hard(o, 0.008, 2, 35)

bm = bmesh.new()
fr = []
for _ in range(70):                                                    # 推力结构设备箱
    x, th = rng.uniform(-14.7, -13.75), rng.uniform(0, TAU)
    fr.append(sl.cyl_frame(x, 2.79 + (x + 14.25) * 0.083, th) @ Matrix.Rotation(rng.choice((0, 0.5 * math.pi)), 4, 'Z'))
sl.greebles(bm, fr, rng, (0.12, 0.45), (0.04, 0.16), mi=0)
for x in (4.2, 5.2, -10.4):                                            # 桁架航电箱
    for s in (1, -1):
        sk.bm_box(bm, Vector((x, s * 1.02, 0.0)), (0.7, 0.22, 0.9), mi=1)
        sk.bm_box(bm, Vector((x, 0.0, s * 1.02)), (0.6, 1.1, 0.2), mi=0)
for _, cy, cz in tanks:                                                # 贮箱 → 推力结构 供给管（MLI 包覆）
    c = Vector((0, cy, cz))
    sl.tube(bm, [Vector((-10.0, 0, 0)) + c, Vector((-10.4, 0, 0)) + c, Vector((-10.95, 0, 0)) + c * 0.8], 0.13, 20, 0.25, mi=2)
    sk.bm_cyl(bm, Vector((-10.28, 0, 0)) + c, Vector((-10.5, 0, 0)) + c, 0.2, 20, mi=1)
for s in (1, -1):                                                      # 沿桁架的电缆导管
    sl.tube(bm, [(-10.9, 0.25 * s, 0.98), (-9.6, 0.25 * s, 0.98), (5.0, 0.25 * s, 0.98), (5.9, 0.25 * s, 1.6), (6.12, 0.25 * s, 1.6)], 0.045, 12, 0.4, mi=1)
    sl.tube(bm, [(-10.9, 0.25 * s, -0.98), (5.0, 0.25 * s, -0.98), (5.9, 0.25 * s, -1.6), (6.12, 0.25 * s, -1.6)], 0.045, 12, 0.4, mi=3)
for x in [7.0 + 0.62 * j for j in range(13)]:                          # 居住舱舱外扶手
    for th in (0.62, -0.62 + math.pi):
        Mh = sl.cyl_frame(x, R_HAB, th)
        sk.bm_cyl(bm, Mh @ Vector((0, -0.25, 0)), Mh @ Vector((0, -0.25, 0.09)), 0.016, 8, mi=1)
    for th in (0.62, -0.62 + math.pi):
        if x < 14.0:
            Mh = sl.cyl_frame(x, R_HAB, th)
            sl.tube(bm, [Mh @ Vector((0, -0.25, 0.09)), Mh @ Vector((0, 0.37, 0.09))], 0.016, 8, mi=3)
o = sk.obj_from_bm("Greebles_Lines", bm, [M["grey"], M["metal"], M["gold"], M["paint_k"]], C_DET, sharp=40)
sk.hard(o, 0.006, 2, 35)

bm = bmesh.new()                                                       # 航行灯：左红 / 右绿 / 白色频闪
lights = [((20.6, 3.26, 0.35), "r"), ((20.6, -3.26, 0.35), "g"), ((19.4, 0, 2.95), "w"), ((19.4, 0, -2.95), "w"),
          ((-3.5, 16.95, 0.0), "r"), ((-3.5, -16.95, 0.0), "g"), ((12.0, 0, -3.22), "w")]
for p, kind in lights:
    p = Vector(p)
    n = Vector((0, p.y, p.z)).normalized() if abs(p.y) < 10 else Vector((0, math.copysign(1, p.y), 0))
    sk.bm_cyl(bm, p - n * 0.06, p + n * 0.04, 0.09, 20, mi=0)
    sk.bm_sphere(bm, p + n * 0.06, 0.055, 16, 8, mi={"r": 1, "g": 2, "w": 3}[kind])
o = sk.obj_from_bm("NavLights", bm, [M["dark"], M["nav_r"], M["nav_g"], M["strobe"]], C_DET, sharp=40)

# ---------------------------------------------------------------- 舱壁 + 涂装 / 舰名贴花
o = lathe_x("Bulkhead_Fwd", [(0.0, 0.0), (3.08, 0.0)], 15.07, 72, M["grey"], C_HULL)
o = lathe_x("Bulkhead_Aft", [(0.0, -0.55), (0.9, -0.52), (1.7, -0.42), (2.4, -0.26), (2.85, -0.1), (3.02, 0.02), (3.02, 0.1)], 6.1, 96, M["white"], C_HULL)
sk.mod_subsurf(o, 2)
bm = bmesh.new()                                                        # 舱壁上的管路接口
for j in range(8):
    a = TAU * j / 8 + 0.2
    p = Vector((6.1 - 0.24, 2.2 * math.cos(a), 2.2 * math.sin(a)))
    sk.bm_cyl(bm, p + Vector((0.15, 0, 0)), p - Vector((0.2, 0, 0)), 0.11, 16, mi=0)
o = sk.obj_from_bm("Bulkhead_Ports", bm, M["metal"], C_DET, sharp=40)
sk.hard(o, 0.006, 2, 35)


def decal(name, text, size, mat, R, x0, th, su, sv, lift=0.004, center=(0, 0)):
    o = sk.text_decal(name, text, size, mat, extrude=0.0015, col=C_DET)
    return sl.wrap_cyl(o, R, x0, th, su, sv, lift, center)


for side, su, sv, th in (("L", -1, 1, -0.3), ("R", 1, -1, math.pi + 0.3)):
    decal(f"Decal_Name_{side}", "ARGONAUT", 0.95, M["paint_k"], R_HAB, 10.6, th, su, sv)
    o = sl.strip(f"Decal_Stripe_{side}", 8.6, 0.09, M["paint_r"]); sl.wrap_cyl(o, R_HAB, 10.6, th - sv * 0.2, su, sv)
    o = sl.strip(f"Decal_Stripe2_{side}", 8.6, 0.035, M["paint_k"]); sl.wrap_cyl(o, R_HAB, 10.6, th - sv * 0.24, su, sv)
    decal(f"Decal_Reg_{side}", "ISV-07", 0.42, M["paint_k"], 3.28, 19.15, 0.0 if side == "L" else math.pi, su, sv, lift=0.005)
    decal(f"Decal_Sub_{side}", "INTERPLANETARY SURVEY VESSEL", 0.12, M["paint_k"], R_HAB, 10.6, th - sv * 0.29, su, sv)
    for j, mt in enumerate(("paint_r", "paint_w", "paint_k")):          # 原创任务徽标（三色竖条）
        o = sl.strip(f"Decal_Flag_{side}{j}", 0.16, 0.6, M[mt], segs=4); sl.wrap_cyl(o, R_HAB, 10.6 + su * (-3.4 + 0.17 * j), th, su, sv, lift=0.0045)
for j, (t, cy, cz) in enumerate(tanks):
    th, (su, sv) = math.atan2(cz, cy), ((-1, 1) if cy > 0 else (1, -1))
    decal(f"Decal_Tank_{j + 1}", f"LH2-{j + 1}", 0.32, M["paint_k"], TANK_R, -4.9, th, su, sv, lift=0.006, center=(cy, cz))
    decal(f"Decal_TankNo_{j + 1}", "CRYO  -253 C  NO STEP", 0.09, M["paint_r"], TANK_R, -4.9, th - sv * 0.2, su, sv, lift=0.006, center=(cy, cz))

# ---------------------------------------------------------------- 环境 / 灯光 / 相机
KEY = Vector((-0.35, 0.62, 0.7)).normalized()
cam_loc, cam_tgt = Vector((35.0, 31.5, 12.5)), Vector((4.2, -1.0, 1.2))
f = (cam_tgt - cam_loc).normalized()
up = (Vector((0, 0, 1)) - f * f.z).normalized()
rt_ = f.cross(up)
R_GG = 3000.0
pc = cam_loc + (f + rt_ * math.tan(math.radians(17)) + up * math.tan(math.radians(17))).normalized() * 13000
bm = bmesh.new()
sk.bm_sphere(bm, (0, 0, 0), R_GG, 256, 128)
bgp = sk.obj_from_bm("BG_GasGiant", bm, None, None)
bgp.location = pc
bgp.rotation_euler = Vector((0, 0, 1)).rotation_difference(Matrix.Rotation(math.radians(-24), 3, f) @ up).to_euler()
from spacekit.materials import _new
gm, b, bsdf = _new("BG_GasGiant_Bands")
P = b.texcoord().outputs['Object']
Pw = b.vmath('ADD', P, b.vmath('SCALE', b.noise(P, 0.0016, 8.0, 0.6, dist=0.8).outputs['Color'], scale=90.0))
lat = b.madd(b.sep(Pw)[2], 0.5 / R_GG, 0.5)
turb = b.noise(b.vmath('MULTIPLY', Pw, (1.0, 1.0, 3.0)), 0.004, 10.0, 0.62, dist=1.5).outputs['Fac']
nn = b.add(lat, b.mul(b.add(turb, -0.5), 0.035))
cc = b.ramp(nn, [(0.0, (0.3, 0.27, 0.24)), (0.12, (0.26, 0.2, 0.15)), (0.2, (0.38, 0.32, 0.25)), (0.28, (0.2, 0.12, 0.07)), (0.34, (0.42, 0.37, 0.3)), (0.42, (0.32, 0.22, 0.14)), (0.48, (0.45, 0.41, 0.35)), (0.53, (0.4, 0.3, 0.2)), (0.6, (0.46, 0.42, 0.36)), (0.67, (0.24, 0.15, 0.09)), (0.74, (0.4, 0.35, 0.28)), (0.82, (0.27, 0.21, 0.16)), (0.9, (0.36, 0.32, 0.27)), (1.0, (0.3, 0.28, 0.26))])
b.link(cc, bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = 0.95
lw = b.new('ShaderNodeLayerWeight', inputs={'Blend': 0.35})
b.link(b.mix(1.0, (0.35, 0.5, 0.9), b.comb(*(b.mul(lw.outputs['Facing'], 0.25),) * 3), 'MULTIPLY'), bsdf.inputs['Emission Color'])
bsdf.inputs['Emission Strength'].default_value = 0.4
bgp.data.materials.append(gm)
bgp.visible_shadow = False

sk.space_world(seed=3.0, sun_dir=tuple(KEY), sun_glow=1.0, nebula_strength=0.3, band_normal=(0.3, -0.2, 1.0),
               shine_dir=tuple((pc).normalized()), shine_color=(0.32, 0.24, 0.17), shine_strength=0.35)
sk.three_point(tuple(KEY), key=5.0, rim_dir=(-0.55, -0.62, 0.25), rim=2.2, fill_dir=(0.5, 0.25, -0.8), fill=0.25)
cam = sk.camera("Cam_Preview", tuple(cam_loc), tuple(cam_tgt), lens=35, fstop=2.8, focus=(19.5, 3.3, 1.0))
camd = sk.camera("Cam_Detail_Engines", (-27.5, 7.8, -4.6), (-17.4, 0.2, -0.4), lens=70, fstop=2.0, focus=(-18.6, 1.9, -1.2))
cam2 = sk.camera("Cam_Detail_Cockpit", (31.0, 7.5, 5.8), (22.6, 1.0, 1.6), lens=85, fstop=2.0, focus=(23.2, 1.8, 2.2))
sk.compositor(glare=0.3, threshold=1.2)
sk.setup_render(2048, 256)
sk.finish(HERE, "spaceship.blend", {"preview": cam, "detail_01": camd, "detail_02": cam2})

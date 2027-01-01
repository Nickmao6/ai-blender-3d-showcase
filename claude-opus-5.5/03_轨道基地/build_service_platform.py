# 03 轨道基地 · 民用航天维修平台（orbital service platform）TERNWELL OSP-2（原创）
# 近地轨道（410 km）商业维修平台：为民用货运飞船提供检修与保养服务，太阳能供电。
# 中景：模块化加压舱段（居住舱 / 节点舱 / 工作间舱 / 后勤舱 / 对接节点）+ 桁架主梁 + 8 翼太阳能阵列 + 散热板 + 通信天线；
#       机械臂 A 正在检修停靠的货运飞船 NORTHLEA FREIGHT NF-31 的检修舱口，机械臂 B 夹持替换外壳面板；6 架维修无人机。
# 前景：虚化的近处无人机 + 冰晶；背景：真实尺度地球（海洋/陆地/云层/晨昏线/夜面城市灯光 + 大气边缘散射）、远处无人机、星空。
# 运行：E:\Blender\blender.exe -b --factory-startup -P build_service_platform.py -- [--quick] [--only preview] [--no-render]
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_shared"))
sys.path.insert(0, HERE)
import bpy, bmesh
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
import spacekit as sk
from spacekit import hardsurf as hs
import scene_lib as sl
from scene_parts import basis, frame, surf, wrap_z, pmodule, node_module, service_arm, drone
from scene_ship import build_ship

rng = random.Random(3)
sc = sk.reset()
FG, MG, BG = sk.coll("FG_前景"), sk.coll("MG_中景"), sk.coll("BG_背景")
LAYER = {"FG": [], "MG": [], "BG": []}
ACCENTS = []


def reg(layer, *obs):
    for o in obs:
        LAYER[layer].append(o.name)
    return obs[0] if len(obs) == 1 else obs


# ---------------------------------------------------------------- 太阳 / 地球几何
R_E, ALT = 6371e3, 410e3
EARTH_C = Vector((0.0, 0.0, -(R_E + ALT)))
SUN = Vector((0.86, -0.36, 0.36)).normalized()

# ---------------------------------------------------------------- 材质（Principled + 程序化：面板接缝 / 磨损 / 污渍 / 划痕 / 法线）
mt = {
    "beta": hs.beta_cloth("OSP_BetaCloth_Module", 2.1, 0.42),
    "hull_al": sk.hull("OSP_Hull_Aluminium", (0.56, 0.57, 0.59), metal=0.85, rough=0.32, panel=0.9, wear=0.25, grime=0.35,
                       scratches=0.45, seed=1.0),
    "fit": sk.hull("OSP_Metal_Fittings", (0.36, 0.37, 0.39), metal=0.9, rough=0.36, panel=0.5, wear=0.3, grime=0.5, seed=2.0),
    "window": sk.window("OSP_Window_Warm", glow=(1.0, 0.66, 0.36), strength=4.0, lit=1.0, cell=4.0),   # 4 m 舱室格：格界避开工作间/居住舱舷窗，整窗统一明暗
    "rail": sk.simple("OSP_Handrail_Yellow", (0.66, 0.46, 0.08), metal=0.2, rough=0.45),
    "truss": sk.hull("OSP_Truss_Steel", (0.45, 0.46, 0.48), metal=1.0, rough=0.33, panel=3.0, seam=0.002, var=0.25, wear=0.2,
                     grime=0.5, scratches=0.5, seed=3.0, aniso=0.3),
    "cells": sk.solar_cells("OSP_SolarCells", cell=0.16, gap=0.005, base=(0.008, 0.016, 0.062), line=(0.36, 0.34, 0.31)),
    "frame_dark": sk.hull("OSP_Frame_Dark", (0.05, 0.05, 0.055), metal=0.5, rough=0.45, panel=0.6, wear=0.3, seed=4.0),
    "rad": sk.hull("OSP_Radiator_White", (0.78, 0.78, 0.76), rough=0.35, panel=0.7, seam=0.004, wear=0.15, grime=0.3, seed=5.0),
    "dish": sk.hull("OSP_Dish_Reflector", (0.8, 0.8, 0.78), rough=0.3, panel=0.55, seam=0.003, wear=0.2, grime=0.2, seed=6.0),
    "arm_white": sk.hull("OSP_Arm_White", (0.74, 0.74, 0.72), panel=100.0, wear=0.45, grime=0.45, scratches=0.5, seed=7.0),
    "joint": sk.hull("OSP_Joint_Gunmetal", (0.09, 0.095, 0.1), metal=0.6, rough=0.42, panel=0.6, wear=0.45,
                     edge=(0.55, 0.55, 0.57), seed=8.0),
    "accent": sk.hull("OSP_Accent_Teal", (0.02, 0.24, 0.29), panel=100.0, wear=0.4, grime=0.3, scratches=0.4, seed=9.0),
    "chrome": sk.simple("OSP_Chrome", (0.8, 0.8, 0.82), metal=1.0, rough=0.12, var=0.04),
    "dark": sk.simple("OSP_Dark_Composite", (0.025, 0.025, 0.028), rough=0.55),
    "hose": sk.simple("OSP_Hose_Rubber", (0.02, 0.02, 0.022), rough=0.6, var=0.1, scale=40.0, bump=0.3),
    "lens": sk.emission("OSP_WorkLight_Lens", (1.0, 0.93, 0.82), 60.0),
    "beacon_r": sk.emission("OSP_Beacon_Red", (1.0, 0.05, 0.02), 80.0),
    "beacon_g": sk.emission("OSP_Beacon_Green", (0.05, 1.0, 0.15), 70.0),
    "beacon_w": sk.emission("OSP_Beacon_White", (1.0, 0.95, 0.9), 90.0),
    "beacon_a": sk.emission("OSP_Beacon_Amber", (1.0, 0.4, 0.04), 90.0),
    "drone": sk.hull("OSP_Drone_SafetyOrange", (0.62, 0.27, 0.03), tint=(0.55, 0.23, 0.025), panel=0.35, seam=0.003,
                     wear=0.5, grime=0.4, scratches=0.55, rough=0.45, seed=10.0),
    "noz": sk.nozzle("OSP_Nozzle_Metal", axis=2, t0=0.6, t1=-1.2, tubes=180),
    "noz_in": sk.simple("OSP_Nozzle_Soot", (0.04, 0.035, 0.03), metal=0.7, rough=0.55, var=0.15),
    "decal_dark": sk.simple("OSP_Decal_Ink", (0.02, 0.022, 0.026), rough=0.5),
    "decal_blue": sk.simple("OSP_Decal_Blue", (0.01, 0.06, 0.16), rough=0.45),
    "ship_white": sk.hull("OSP_Ship_White", (0.7, 0.7, 0.68), panel=1.1, wear=0.4, grime=0.45, scratches=0.45, seed=11.0),
    "ship_orange": sk.hull("OSP_Ship_Orange", (0.6, 0.19, 0.02), panel=100.0, wear=0.45, grime=0.4, scratches=0.5, seed=12.0),
    "ship_grey": sk.hull("OSP_Ship_Grey", (0.25, 0.26, 0.27), panel=0.8, wear=0.35, grime=0.4, seed=13.0),
    "bay_dark": sk.hull("OSP_Bay_Interior", (0.035, 0.035, 0.04), metal=0.5, rough=0.5, panel=0.3, wear=0.3, grime=0.6, seed=14.0),
    "mli_gold": sk.mli_foil("OSP_MLI_Gold"),
    "mli_silver": sk.mli_foil("OSP_MLI_Silver", color=(0.78, 0.78, 0.8), rough=0.22, scale=1.2),
    "steel": sk.hull("OSP_Struct_Steel", (0.32, 0.32, 0.33), metal=1.0, rough=0.33, panel=3.0, seam=0.002, var=0.25, wear=0.2,
                     grime=0.6, scratches=0.5, seed=15.0, aniso=0.3),
    "cont_teal": sk.hull("OSP_Container_Teal", (0.03, 0.16, 0.18), panel=0.6, wear=0.5, grime=0.55, scratches=0.55, rough=0.55, seed=16.0),
    "cont_orange": sk.hull("OSP_Container_Orange", (0.55, 0.22, 0.03), panel=0.6, wear=0.5, grime=0.55, scratches=0.5, seed=17.0),
    "haz": hs.stripes("OSP_Hazard_Stripes", freq=4.0),
    "ice": sl.ice_mat("OSP_Ice_Crystal"),
}
sk.materials._meta(mt["haz"], (0.85, 0.55, 0.05), 0.0, 0.5)

# ---------------------------------------------------------------- 加压舱段（沿世界 +Y）：居住舱 → 中心节点舱 → 工作间舱 → 对接节点 → 对接适配器
#   舱段局部：Z = 世界 +Y；局部角度 a=0 → 世界 +Z（顶），a=π/2 → 世界 +X（相机侧）
def ymod(y0):
    return frame((0.0, y0, 0.0), (0, 1, 0), (0, 0, 1))


PM = [mt["beta"], mt["hull_al"], mt["fit"], mt["window"], mt["rail"]]
HALF = math.pi / 2
wins_hab = [(HALF + 0.25, z) for z in (2.0, 3.6, 5.2, 6.8, 8.4)] + [(HALF - 0.55, z) for z in (2.8, 6.0)]
hab, hab_f = pmodule("OSP_Module_Hab_02", ymod(-13.4), 11.2, 2.05, PM, MG, rng, wins_hab, rails=(0.35, 2.9))
wins_ws = [(HALF + 0.2, z) for z in (1.6, 3.0, 4.4, 6.0, 7.4)] + [(HALF - 0.5, z) for z in (2.2, 5.0)] + [(-0.3, 3.5)]
ws, ws_f = pmodule("OSP_Module_Workshop_01", ymod(2.2), 11.0, 2.1, PM, MG, rng, wins_ws, rails=(0.25, 2.75), win_r=0.3)
hub = node_module("OSP_Node_Hub_01", ymod(-2.2), 4.4, 2.3, [0.0, HALF, math.pi, -HALF], [mt["hull_al"], mt["beta"], mt["fit"]], MG)
dockn = node_module("OSP_Node_Dock_02", ymod(13.2), 3.4, 1.8, [0.0, HALF], [mt["hull_al"], mt["beta"], mt["fit"]], MG)
Mlog = frame((0.0, 0.0, -2.75), (0, 0, -1), (1, 0, 0))     # 后勤舱（朝地球方向），局部 a=0 → 世界 +X
wins_log = [(0.0, z) for z in (2.0, 4.2)]
logm, log_f = pmodule("OSP_Module_Logistics_03", Mlog, 7.6, 1.9, PM, MG, rng, wins_log, rails=(0.6, -0.6), boxes=8)
bm = bmesh.new()                                           # 对接适配器（对接节点 → 货运飞船对接环）
sk.bm_lathe(bm, [(0.0, 0.0, 0), (0.95, 0.0, 0), (0.95, 0.9, 0), (1.06, 0.95, 1), (1.06, 1.1, 1), (0.86, 1.2, 1), (0.82, 1.5, 0), (0.0, 1.5, 0)],
            64, frame((0, 16.6, 0), (0, 1, 0), (0, 0, 1)))
for k in range(12):
    a = math.tau * k / 12
    p = Vector((0.98 * math.sin(a), 16.6 + 0.45, 0.98 * math.cos(a)))
    sk.bm_box(bm, p, (0.12, 0.6, 0.12), basis((0, 1, 0), (math.sin(a), 0, math.cos(a))), mi=1)
adapter = sk.obj_from_bm("OSP_DockingAdapter", bm, [mt["hull_al"], mt["fit"]], MG, sharp=35)
sk.hard(adapter, 0.01, 2, 35)
reg("MG", hab, hab_f, ws, ws_f, hub, dockn, logm, log_f, adapter)

# 舱体标识贴花（沿舱轴向书写，朝 +X 相机侧）
for nm, txt, sz, Mm, R, z0, th, L in (("Decal_Name", "TERNWELL  ORBITAL SERVICE PLATFORM", 0.32, ymod(2.2), 2.1, 5.5, HALF - 0.12, 11.0),
                                      ("Decal_OSP", "OSP-2", 0.7, ymod(2.2), 2.1, 9.0, HALF + 0.95, 11.0),
                                      ("Decal_Hab", "HAB-2   CREW 4", 0.28, ymod(-13.4), 2.05, 5.4, HALF - 0.2, 11.2),
                                      ("Decal_Log", "LOGISTICS-3", 0.26, Mlog, 1.9, 3.1, 0.4, 7.6)):
    d = sk.text_decal("OSP_" + nm, txt, sz, mt["decal_blue"] if nm == "Decal_OSP" else mt["decal_dark"], col=MG)
    wrap_z(d, R, z0, th, 0.006, Mm, ribs=L)                # 跨过环肋处抬升，文字不再被环肋遮断
    reg("MG", d)
# ---------------------------------------------------------------- 桁架主梁（沿世界 X，z = 4.4）+ 塔架 + 旋转关节 + 设备箱 + 导轨
TZ, TW = 4.4, 0.9
truss = sk.truss("OSP_Truss_Main", 68.0, TW, 34, 0.085, 0.045, mt["truss"], M=frame((-34.0, 0, TZ), (1, 0, 0), (0, 0, 1)), segs=10, col=MG)
bm = bmesh.new()
sk.bm_box(bm, Vector((0, 0, 3.1)), (1.5, 1.5, 0.8), mi=0)
sk.bm_box(bm, Vector((0, 0, 2.95)), (1.9, 1.9, 0.12), mi=1)
for sx in (-1, 1):
    for sy in (-1, 1):
        sk.bm_cyl(bm, (sx * 0.7, sy * 0.7, 2.95), (sx * 3.0, sy * TW, TZ - TW), 0.07, 10, mi=1)
pylon = sk.obj_from_bm("OSP_Truss_Pylon", bm, [mt["hull_al"], mt["fit"]], MG, sharp=40)
sk.hard(pylon, 0.02, 2, 40)
bm = bmesh.new()
UT = [mt["hull_al"], mt["fit"], mt["mli_silver"], mt["joint"]]
for x in [-31 + 2.5 * i for i in range(25)]:
    if abs(x) < 2.0 or abs(abs(x) - 22.0) < 1.5:
        continue
    for face in ("top", "side+", "side-"):
        if rng.random() < 0.45:
            continue
        sx, sy, sz = rng.uniform(0.6, 1.6), rng.uniform(0.5, 1.1), rng.uniform(0.25, 0.55)
        if face == "top":
            sk.bm_box(bm, Vector((x, rng.uniform(-0.3, 0.3), TZ + TW + sz / 2)), (sx, sy, sz), mi=rng.choice((0, 2, 2)))
        else:
            s = 1 if face == "side+" else -1
            sk.bm_box(bm, Vector((x, s * (TW + sz / 2), TZ + rng.uniform(-0.3, 0.3))), (sx, sz, sy), mi=rng.choice((0, 0, 2)))
for y in (-0.55, 0.55):                                    # 移动运输车导轨
    sk.bm_box(bm, Vector((0, y, TZ + TW + 0.06)), (40.0, 0.1, 0.12), mi=1)
for sx in (-1, 1):                                          # 太阳翼旋转关节 + 端部桅杆罐
    sk.bm_cyl(bm, (sx * 21.4, 0, TZ), (sx * 22.6, 0, TZ), 1.45, 64, mi=3)
    sk.bm_cyl(bm, (sx * 21.2, 0, TZ), (sx * 21.4, 0, TZ), 1.25, 64, mi=1)
    sk.bm_cyl(bm, (sx * 22.6, 0, TZ), (sx * 22.8, 0, TZ), 1.25, 64, mi=1)
    sk.bm_box(bm, Vector((sx * 34.4, 0, TZ)), (0.9, 2.4, 2.2), mi=0)
truss_u = sk.obj_from_bm("OSP_Truss_Utilities", bm, UT, MG, sharp=40)
sk.hard(truss_u, 0.015, 2, 40)
reg("MG", truss, pylon, truss_u)

# ---------------------------------------------------------------- 太阳能阵列 ×8（桁架两端，翼沿 ±Y 展开，电池面法线对日）
NARR = Vector((SUN.x, 0.0, SUN.z)).normalized()
bm_m = bmesh.new()
for sx, side in ((-1, "L"), (1, "R")):
    k = 0
    for xc in (26.6, 31.4):
        for wy in (1, -1):
            k += 1
            root = Vector((sx * xc, wy * 1.5, TZ))
            Mw = frame(root, NARR, (0, wy, 0))
            w = sk.solar_wing(f"OSP_SolarArray_{side}{k}", 8, 4.0, 2.0, [mt["cells"], mt["frame_dark"]], gap=0.08, t=0.04, M=Mw, col=MG)
            reg("MG" if sx > 0 else "BG", w)
            sk.bm_box(bm_m, Mw @ Vector((-0.12, 0, -0.06)), (0.36, 4.3, 0.42), Mw.to_3x3(), mi=0)     # 翼根收纳罐
            sk.bm_cyl(bm_m, Vector((sx * xc, wy * TW, TZ)), Mw @ Vector((-0.3, 0, -0.06)), 0.12, 12, mi=1)
masts = sk.obj_from_bm("OSP_SolarArray_Masts", bm_m, [mt["mli_silver"], mt["fit"]], MG, sharp=40)
sk.hard(masts, 0.015, 2, 40)
reg("MG", masts)

# ---------------------------------------------------------------- 散热板 ×4（桁架下方，侧对太阳）
th_r = math.atan2(-SUN.y, SUN.x) * -1.0
for sx, side in ((1, "P"), (-1, "S")):
    for j, xr in enumerate((12.5, 16.2)):
        Mr = Matrix((Vector((0, 0, -1)), Vector((1, 0, 0)), Vector((0, -1, 0)))).transposed()
        Mr = (Matrix.Rotation(math.atan2(SUN.y, SUN.x), 3, 'Z') @ Mr).to_4x4()
        Mr.translation = Vector((sx * xr, 0.0, TZ - TW - 0.05))
        r = sk.radiator(f"OSP_Radiator_{side}{j + 1}", 8.5, 2.8, 12, [mt["rad"], mt["fit"]], t=0.03, M=Mr, col=MG)
        reg("MG", r)

# ---------------------------------------------------------------- 通信天线：抛物面天线（中继卫星方向）+ 小型天线 + 杆状天线 + 八木天线
DISH_P, DISH_AIM = Vector((6.0, 0.0, 8.1)), Vector((0.62, 0.38, 0.69)).normalized()
dish = sk.dish("OSP_CommDish", 1.5, 1.05, [mt["dish"], mt["fit"]], M=frame(DISH_P, DISH_AIM, (0, 0, 1)), col=MG)
bm = bmesh.new()
sk.bm_cyl(bm, (6.0, 0, TZ + TW), (6.0, 0, 7.0), 0.16, 24, mi=0)
sk.bm_cyl(bm, (6.0, 0, 6.9), (6.0, 0, 7.15), 0.32, 32, mi=1)
yk = DISH_AIM.cross(Vector((0, 0, 1))).normalized()
for s in (-1, 1):
    sk.bm_box(bm, Vector((6.0, 0, 7.45)) + yk * s * 0.42, (0.1, 0.1, 0.75), basis((0, 0, 1), yk), mi=0)
sk.bm_cyl(bm, Vector((6.0, 0, 7.75)) - yk * 0.5, Vector((6.0, 0, 7.75)) + yk * 0.5, 0.11, 20, mi=1)
sk.bm_cyl(bm, Vector((6.0, 0, 7.75)), DISH_P - DISH_AIM * 0.35, 0.08, 16, mi=0)
mast = sk.obj_from_bm("OSP_CommDish_Mast", bm, [mt["fit"], mt["joint"]], MG, sharp=40)
sk.hard(mast, 0.01, 2, 40)
dish2 = sk.dish("OSP_CommDish_Small", 0.7, 0.5, [mt["dish"], mt["fit"]], M=frame((0.9, -11.2, 2.9), (0.45, -0.35, 0.82), (0, 0, 1)), col=MG)
bm = bmesh.new()
sk.bm_cyl(bm, (0.75, -11.2, 1.85), (0.88, -11.2, 2.75), 0.06, 12, mi=0)
for p0, p1 in (((0.0, -12.6, 2.0), (0.0, -12.6, 5.4)), ((-0.4, -12.2, 1.95), (-1.6, -12.2, 4.6)), ((0.0, 16.0, -1.75), (0.0, 16.0, -4.2))):
    sk.bm_cyl(bm, p0, (Vector(p0) + Vector(p1)) / 2, 0.035, 8, mi=0)
    sk.bm_cyl(bm, (Vector(p0) + Vector(p1)) / 2, p1, 0.018, 8, mi=0)
    sk.bm_sphere(bm, Vector(p1), 0.04, 10, 6, mi=1)
    sk.bm_cyl(bm, p0, Vector(p0) + (Vector(p1) - Vector(p0)).normalized() * 0.15, 0.09, 12, mi=1)
whip = sk.obj_from_bm("OSP_Antenna_Whips", bm, [mt["fit"], mt["joint"]], MG, sharp=40)
bm = bmesh.new()
sk.bm_cyl(bm, (-9.0, 0, TZ + TW), (-9.0, 0, TZ + TW + 1.8), 0.05, 10, mi=0)
sk.bm_cyl(bm, (-10.2, 0, TZ + TW + 1.8), (-7.8, 0, TZ + TW + 1.8), 0.035, 10, mi=0)
for k in range(8):
    x = -10.1 + k * 0.3
    L = 0.9 - k * 0.06
    sk.bm_cyl(bm, (x, -L / 2, TZ + TW + 1.8), (x, L / 2, TZ + TW + 1.8), 0.012, 6, mi=1)
yagi = sk.obj_from_bm("OSP_Antenna_Yagi", bm, [mt["fit"], mt["chrome"]], MG, sharp=40)
reg("MG", dish, mast, dish2, whip, yagi)


# ---------------------------------------------------------------- 外部工作照明（泛光灯）与导航信号灯
def floodlight(name, base, nrm, target, power, col=MG, angle=34.0):
    base, nrm = Vector(base), Vector(nrm).normalized()
    head = base + nrm * 0.42
    d = (Vector(target) - head).normalized()
    bm = bmesh.new()
    sk.bm_cyl(bm, base, head, 0.05, 10, mi=1)
    Mh = frame(head, d, nrm)
    sk.bm_box(bm, Mh @ Vector((0, 0, -0.05)), (0.42, 0.32, 0.26), Mh.to_3x3(), mi=0)
    for k in range(5):
        sk.bm_box(bm, Mh @ Vector((0, -0.12 + 0.06 * k, -0.2)), (0.38, 0.02, 0.06), Mh.to_3x3(), mi=1)
    for y in (-0.075, 0.075):
        sk.bm_cyl(bm, Mh @ Vector((0, y, 0.08)), Mh @ Vector((0, y, 0.095)), 0.065, 20, mi=2)
    o = sk.obj_from_bm(name, bm, [mt["joint"], mt["fit"], mt["lens"]], col, sharp=40)
    sk.hard(o, 0.008, 2, 40)
    L = sl.spot(name + "_Spot", Mh @ Vector((0, 0, 0.2)), target, power, (1.0, 0.92, 0.8), angle, 0.4, 0.12, col)
    ACCENTS.append(L)
    return o, L


def beacon(name, pos, nrm, kind, power, phase=0, col=MG):
    pos, nrm = Vector(pos), Vector(nrm).normalized()
    bm = bmesh.new()
    sk.bm_cyl(bm, pos, pos + nrm * 0.12, 0.07, 16, mi=0)
    sk.bm_sphere(bm, pos + nrm * 0.16, 0.055, 16, 8, mi=1)
    o = sk.obj_from_bm(name, bm, [mt["joint"], mt["beacon_" + kind]], col, sharp=40)
    c = {"r": (1.0, 0.05, 0.02), "g": (0.05, 1.0, 0.15), "w": (1.0, 0.95, 0.9), "a": (1.0, 0.4, 0.04)}[kind]
    L = sl.point(name + "_Light", pos + nrm * 0.32, power, c, 0.05, col)
    sl.blink(L, 30 + 6 * phase, 5, phase)
    o.visible_shadow = False
    ACCENTS.append(L)
    return o


reg("MG", beacon("OSP_NavBeacon_Port", (-34.85, 0, TZ), (-1, 0, 0), "r", 60.0, 0),
    beacon("OSP_NavBeacon_Starboard", (34.85, 0, TZ), (1, 0, 0), "g", 60.0, 1),
    beacon("OSP_Strobe_Dock", (0.0, 15.6, 1.8), (0, 0, 1), "w", 45.0, 2),
    beacon("OSP_Beacon_Hab", (0.0, -13.45, 0.6), (0, -1, 0.3), "a", 40.0, 3),
    beacon("OSP_Beacon_Logistics", (0.0, 0.0, -10.4), (0, 0, -1), "a", 40.0, 4))
# ---------------------------------------------------------------- 客户货运飞船（停靠在对接适配器 +Y 端；船体局部 X → 世界 +Y，局部 -Y → 世界 +X 相机侧）
M_ship = Matrix((Vector((0, 1, 0)), Vector((-1, 0, 0)), Vector((0, 0, 1)))).transposed().to_4x4()
M_ship.translation = Vector((0.0, 18.72, 0.0))
ship_obs, SH = build_ship(M_ship, mt, MG, random.Random(11))
reg("MG", *ship_obs)
BAY, BAY_N = SH["bay"], SH["bay_n"]
for kind, p in SH["lights"]:
    L = sl.point(f"OSP_CargoShip_Nav_{kind}", p, 25.0 if kind != "white" else 40.0, {"red": (1, 0.05, 0.02), "green": (0.05, 1, 0.15),
                                                                                     "white": (1, 0.95, 0.9)}[kind], 0.04, MG)
    sl.blink(L, 40, 6, {"red": 0, "green": 10, "white": 20}[kind])
    ACCENTS.append(L)
bpy.data.objects["OSP_CargoShip_Antennas"].visible_shadow = False

# ---------------------------------------------------------------- 机械臂 A（对接节点 +X 口）：工具头伸入检修舱口；机械臂 B（对接节点顶口）：夹持替换外壳面板
arm_mt = {"arm_white": mt["arm_white"], "joint": mt["joint"], "accent": mt["accent"], "chrome": mt["chrome"],
          "dark": mt["dark"], "lens": mt["lens"]}
armA, IA = service_arm("OSP_ServiceArm_A", (2.32, 14.9, 0.0), (1, 0, 0), BAY + BAY_N * 0.02, -BAY_N, Vector((1.0, 0.0, -0.35)),
                       7.6, 7.6, arm_mt, MG)
PANEL_N = Vector((0.88, -0.1, 0.46)).normalized()
PANEL_C = BAY + BAY_N * 1.25 + Vector((0, 0.15, 2.05))
armB, IB = service_arm("OSP_ServiceArm_B", (0.0, 14.9, 2.32), (0, 0, 1), PANEL_C + PANEL_N * 0.1, -PANEL_N, Vector((0.35, 0.0, 1.0)),
                       7.8, 7.8, arm_mt, MG, r1=0.18)
reg("MG", *armA, *armB)
ACCENTS.append(sl.spot("OSP_ServiceArm_A_ToolLight", IA["light"], BAY, 60.0, (0.9, 0.95, 1.0), 45.0, 0.5, 0.05, MG))
ACCENTS.append(sl.spot("OSP_ServiceArm_B_CamLight", IB["light"], PANEL_C - PANEL_N * 0.5, 8.0, (0.9, 0.95, 1.0), 50.0, 0.5, 0.05, MG))
bm = bmesh.new()                                            # 替换外壳面板（曲面板 + 橙色包边 + 抓取销）
grid = [[bm.verts.new((-0.85 + 1.7 * i / 12, -0.95 + 1.9 * j / 12, -((-0.95 + 1.9 * j / 12) ** 2) / (2 * 2.15)))
         for j in range(13)] for i in range(13)]
for i in range(12):
    for j in range(12):
        f = bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
        f.material_index = 1 if (i in (0, 11) or j in (0, 11)) else 0
sk.bm_cyl(bm, (0, 0, 0.0), (0, 0, 0.08), 0.09, 20, mi=2)
sk.bm_cyl(bm, (0, 0, 0.08), (0, 0, 0.1), 0.13, 20, mi=2)
panel = sk.obj_from_bm("OSP_HullPanel_Spare", bm, [mt["ship_white"], mt["ship_orange"], mt["joint"]], MG, sharp=40)
panel.matrix_world = frame(PANEL_C, PANEL_N, (0, 1, 0))
sk.mod_solidify(panel, 0.045, -1.0)
sk.hard(panel, 0.008, 2, 40)
reg("MG", panel)

# 泛光灯（对接节点 / 工作间舱 / 后勤舱 / 桁架）照向检修区
for k, (base, nrm, tgt, pw) in enumerate((((1.25, 15.6, 1.25), (0.7, 0, 0.7), BAY + Vector((0, 0.4, 0.3)), 2200.0),
                                          ((1.45, 12.4, -1.45), (0.7, 0, -0.7), BAY + Vector((0, -0.3, -0.4)), 1800.0),
                                          ((3.0, 0.0, TZ - TW), (0.3, 0.4, -1), BAY + Vector((0, -1.5, 0.6)), 2600.0),
                                          ((1.7, 13.6, 0.6), (1, 0, 0.2), PANEL_C, 900.0))):
    o, L = floodlight(f"OSP_Floodlight_{k + 1}", base, nrm, tgt, pw)
    reg("MG", o)
# 舷窗外溢暖光（舱内灯光照亮舱外扶手与 β 布）
for k, (p, pw) in enumerate((((2.6, 5.0, -0.35), 22.0), ((2.6, 8.2, -0.35), 22.0), ((2.55, -6.0, -0.4), 18.0), ((2.55, -9.2, -0.4), 18.0),
                             ((1.9, 0.0, -5.0), 14.0))):
    ACCENTS.append(sl.point(f"OSP_WindowSpill_{k + 1}", p, pw, (1.0, 0.66, 0.36), 0.3, MG))


# ---------------------------------------------------------------- 相机（预览 / 细节 1：机械臂工具头与检修舱口 / 细节 2：工作间舱舷窗与地球边缘）
def look(loc, tgt, lens, fstop, focus, roll=0.0, name="Cam"):
    c = sk.camera(name, tuple(loc), tuple(tgt), lens=lens, fstop=fstop, focus=tuple(focus), clip=(0.05, 6.0e6))
    bpy.context.view_layer.update()
    if roll:
        c.matrix_world = c.matrix_world @ Matrix.Rotation(math.radians(roll), 4, 'Z')
    return c


CAM0_T = Vector((1.0, 12.5, 0.5))
CAM0_L = Vector((47.0, 31.0, 21.0))
cam0 = look(CAM0_L, CAM0_T, 30.0, 2.2, BAY + BAY_N * 1.0, -8.0, "Cam_Preview")
CAM1_L = BAY + Vector((6.2, -3.6, 1.6))
cam1 = look(CAM1_L, BAY + Vector((0.6, 0.2, 0.6)), 50.0, 2.0, IA["tip"] + BAY_N * 0.5, 4.0, "Cam_Detail_ArmTool")
CAM2_L = Vector((9.6, 0.6, 2.3))
cam2 = look(CAM2_L, Vector((2.2, 6.6, -0.7)), 55.0, 2.0, Vector((2.3, 6.0, -0.3)), -5.0, "Cam_Detail_Workshop")
F0 = (CAM0_T - CAM0_L).normalized()
R0 = F0.cross(Vector((0, 0, 1))).normalized()
U0 = R0.cross(F0)


# ---------------------------------------------------------------- 维修无人机 ×6（前景 1 / 中景 3 / 远景 2）：工作灯聚光 + 闪烁信号灯 + 推进器羽流
def dframe(pos, d, up=(0, 0, 1)):
    x = Vector(d).normalized()
    z = Vector(up) - x * x.dot(Vector(up))
    z.normalize()
    M = Matrix((x, z.cross(x), z)).transposed().to_4x4()
    M.translation = Vector(pos)
    return M


plume_m = sl.cone_mat("OSP_ThrusterPlume", (0.65, 0.8, 1.0), 0.9, step=0.3, noise_scale=3.0)
light_m = sl.cone_mat("OSP_WorkLight_Haze", (1.0, 0.93, 0.82), 0.035, step=0.5, noise_scale=0.8)


def cone_vol(name, apex, d, L, r, mat, col=MG):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.001, radius2=1.0, depth=1.0,
                          matrix=Matrix.Translation((0, 0, 0.5)))
    o = sk.obj_from_bm(name, bm, mat, col, smooth=False)
    o.matrix_world = frame(apex, d, (0, 0, 1)) @ Matrix.Diagonal((r, r, L, 1.0))
    o["sk_noexport"] = True
    o.visible_shadow = False
    o.visible_diffuse = o.visible_glossy = False
    return o


DRONES = [("01", CAM0_L + F0 * 6.0 + R0 * 1.55 - U0 * 1.3, -R0 * 0.6 + F0 * 0.8, 1.0, "FG", "g", None),
          ("02", BAY + Vector((4.6, -1.6, -1.3)), None, 1.0, "MG", "r", (0, 2)),
          ("03", BAY + Vector((4.9, 3.0, 1.6)), None, 1.0, "MG", "a", (1,)),
          ("04", Vector((5.0, 5.6, -0.6)), Vector((-1.0, 0.2, 0.15)), 1.0, "MG", "g", None),
          ("05", Vector((-23.0, 17.0, 11.0)), Vector((-0.4, -1.0, -0.3)), 1.0, "BG", "r", (3,)),
          ("06", Vector((-6.0, 47.0, 7.5)), Vector((0.3, -1.0, -0.4)), 1.0, "BG", "a", None)]
for k, (tag, pos, d, s, layer, bk, plumes) in enumerate(DRONES):
    if d is None:
        d = (BAY - pos).normalized() if tag == "02" else (PANEL_C - pos).normalized()
    M = dframe(pos, d, (0.15, 0.1, 1.0))
    obs, info = drone(f"OSP_RepairDrone_{tag}", M, {**mt, "beacon_r": mt["beacon_" + bk]}, FG if layer == "FG" else MG, s, f"RD-{tag}")
    reg(layer, *obs)
    ACCENTS.append(sl.spot(f"OSP_RepairDrone_{tag}_WorkLight", info["light"], info["light"] + info["dir"] * 5.0, 320.0,
                           (1.0, 0.94, 0.85), 38.0, 0.45, 0.04, MG))
    c = {"r": (1.0, 0.05, 0.02), "g": (0.05, 1.0, 0.15), "a": (1.0, 0.4, 0.04)}[bk]
    L = sl.point(f"OSP_RepairDrone_{tag}_Beacon", info["beacon"], 6.0, c, 0.02, MG)
    sl.blink(L, 24 + 4 * k, 4, k * 3)
    ACCENTS.append(L)
    obs[1].visible_shadow = True
    for j in (plumes or ()):
        p, nd = info["nozzles"][[2, 6, 9, 13][j % 4]]
        cone_vol(f"VOL_ThrusterPlume_{tag}_{j}", p, nd, 1.6, 0.35, plume_m)
for k in (0, 2):                                             # 泛光灯光束穿过排气冰晶薄雾
    L = bpy.data.objects[f"OSP_Floodlight_{k + 1}_Spot"]
    d = (L.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    cone_vol(f"VOL_FloodShaft_{k + 1}", L.location, d, 11.0, 11.0 * math.tan(math.radians(14)), light_m)
# ---------------------------------------------------------------- 推进剂排放冰晶云（有界 Principled Volume）+ 漂浮冰晶粒子（毛发粒子实例化 3 种冰晶）
VENT, VDIR = SH["vent"], SH["vent_dir"]
bm = bmesh.new()
sk.bm_box(bm, Vector((0, 0, 0)), (2.0, 2.0, 2.0))
vp = sk.obj_from_bm("VOL_VentPlume", bm, sl.vol_material("OSP_Vent_IceFog", (0.85, 0.9, 1.0), 0.32, 0.45, 0.6, 'plume', step=0.4,
                                                          contrast=(0.32, 0.72)), MG, smooth=False)
vp.matrix_world = frame(VENT + VDIR * 3.6, VDIR, (0, 1, 0)) @ Matrix.Diagonal((2.6, 2.6, 3.6, 1.0))
vp["sk_noexport"] = True
vp.visible_shadow = False
src = bpy.data.collections.new("SRC_IceCrystals")
for k, (n, h, r) in enumerate(((6, 1.0, 0.22), (6, 0.25, 0.5), (4, 1.4, 0.16))):
    bm = bmesh.new()
    sk.bm_lathe(bm, [(0.0, -h / 2 - r), (r, -h / 2), (r, h / 2), (0.0, h / 2 + r)], n)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = sk.obj_from_bm(f"SRC_Crystal_{k}", bm, mt["ice"], src, smooth=False)


def scatter(name, M, count, size, seed, col, layer):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    em = sk.obj_from_bm(name, bm, None, col, smooth=False)
    em.matrix_world = M
    em["sk_noexport"] = True
    em.modifiers.new("Crystals", 'PARTICLE_SYSTEM')
    ps = em.particle_systems[0]
    ps.seed = seed
    s = ps.settings
    s.type, s.count, s.emit_from, s.distribution = 'HAIR', count, 'VOLUME', 'RAND'
    s.use_advanced_hair = True
    s.render_type, s.instance_collection, s.use_collection_pick_random = 'COLLECTION', src, True
    s.particle_size, s.size_random = size, 0.8
    s.use_rotations, s.rotation_mode, s.rotation_factor_random, s.phase_factor_random = True, 'NONE', 1.0, 2.0
    s.hair_length = 1.0
    em.show_instancer_for_render = em.show_instancer_for_viewport = False
    LAYER[layer].append(name)
    return em


scatter("PS_IceCrystals_Vent", frame(VENT + VDIR * 4.0, VDIR, (0, 1, 0)) @ Matrix.Diagonal((2.4, 2.4, 4.2, 1.0)), 1400, 0.035, 2, MG, "MG")
scatter("PS_IceCrystals_Field", Matrix.Translation(BAY + Vector((3.0, -3.0, 0.0))) @ Matrix.Diagonal((11.0, 14.0, 8.0, 1.0)), 1800, 0.03, 4, MG, "MG")
scatter("PS_IceCrystals_Foreground", Matrix.Translation(CAM0_L + F0 * 5.0) @ basis(F0, R0).to_4x4() @ Matrix.Diagonal((2.6, 2.6, 2.0, 1.0)),
        70, 0.008, 6, FG, "FG")
scatter("PS_IceCrystals_Detail", Matrix.Translation(CAM1_L.lerp(BAY, 0.45)) @ Matrix.Diagonal((2.2, 2.2, 1.6, 1.0)), 160, 0.01, 8, MG, "MG")

# ---------------------------------------------------------------- 远景：真实尺度地球球冠（R = 6371 km，平台轨道高度 410 km，BG_ 前缀不进 glb）
NR = 170
prof = []
for i in range(NR + 1):
    th = math.radians(23.0) * (1.0 - (1.0 - i / NR) ** 1.7)
    prof.append((R_E * math.sin(th), R_E * math.cos(th)))
bm = bmesh.new()
sk.bm_lathe(bm, prof, 640)
bm.normal_update()
f0 = max(bm.faces, key=lambda f: f.calc_area())
if f0.normal.dot(f0.calc_center_median()) < 0:
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
earth = sk.obj_from_bm("BG_Earth", bm, sl.earth_mat("BG_Earth_Surface", SUN), BG, smooth=True, sharp=0)
earth.location = EARTH_C
earth.visible_shadow = False
reg("BG", earth)

# ---------------------------------------------------------------- 环境 / 灯光
world = sk.space_world(seed=7.0, sun_dir=tuple(SUN), sun_glow=1.0, stars=1.0, nebula=((0.02, 0.05, 0.14), (0.12, 0.04, 0.16), (0.5, 0.25, 0.12)),
                       nebula_strength=0.22, band_normal=(0.2, 0.6, 1.0), ambient=(0.03, 0.036, 0.05), ambient_strength=0.5)
sl.limb_glow(world, R_E / 1000.0, ALT / 1000.0, SUN)
key = sk.sun("Key_Sun", tuple(SUN), 5.0, (1.0, 0.95, 0.88), 0.53)
RIM_DIR = (Vector((0, 0, -1)) * 0.75 - Vector((F0.x, F0.y, 0)).normalized() * 0.65).normalized()
rim = sk.sun("Rim_EarthAlbedo", tuple(RIM_DIR), 1.1, (0.45, 0.62, 1.0), 35.0)
fill = sk.sun("Fill_Space", (-0.5, 0.6, 0.3), 0.08, (0.6, 0.7, 0.9), 10.0)
sk.compositor(glare=0.3, threshold=1.6, size=0.55, dispersion=0.004, vignette=0.2)
sk.setup_render(2048, 256)
sc.render.use_persistent_data = False
cy = sc.cycles
cy.volume_step_rate, cy.volume_max_steps, cy.volume_bounces = 1.0, 160, 0
cy.light_sampling_threshold = 0.01


# ---------------------------------------------------------------- 构图核验（--no-render 时打印各相机内关键物体的画面坐标与地平线位置）
def report():
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    top = sorted(((len(o.evaluated_get(dg).data.polygons), o.name) for o in sc.objects if o.type == 'MESH' and not o.get("sk_noexport")), reverse=True)
    print("[S3] faces top:", top[:14], flush=True)
    keys = ["OSP_CargoShip_Client", "OSP_Module_Workshop_01", "OSP_Module_Hab_02", "OSP_Node_Hub_01", "OSP_Truss_Main",
            "OSP_SolarArray_R1", "OSP_SolarArray_R2", "OSP_SolarArray_L1", "OSP_SolarArray_L2", "OSP_CommDish", "OSP_ServiceArm_A_EndEffector",
            "OSP_HullPanel_Spare", "OSP_Radiator_P1"] + [f"OSP_RepairDrone_{t[0]}" for t in DRONES]
    for cam in (cam0, cam1, cam2):
        sc.camera = cam
        out = []
        for nm in keys:
            o = bpy.data.objects[nm]
            p = world_to_camera_view(sc, cam, o.matrix_world @ (sum((Vector(c) for c in o.bound_box), Vector()) / 8))
            if -0.1 <= p.x <= 1.1 and -0.1 <= p.y <= 1.1 and p.z > 0:
                out.append(f"{nm.replace('OSP_', '')}=({p.x:.2f},{p.y:.2f},{p.z:.0f}m)")
        f = cam.matrix_world.to_3x3() @ Vector((0, 0, -1))
        fh = Vector((f.x, f.y, 0)).normalized()
        dip = math.acos(R_E / (R_E + ALT))
        hz = cam.location + (fh * math.cos(dip) - Vector((0, 0, 1)) * math.sin(dip)) * 1e5
        ph = world_to_camera_view(sc, cam, hz)
        print(f"[S3] {cam.name}: horizon@center y={ph.y:.2f} | " + " ".join(out), flush=True)


report()
# ---------------------------------------------------------------- 层次统计（按到预览相机距离：< 14 m 前景，> 60 m 或 BG_ 为背景）与收尾
meshes = [o for o in sc.objects if o.type in ('MESH', 'CURVE', 'FONT') and not o.get("sk_noexport")]
lights = [o for o in sc.objects if o.type == 'LIGHT']
lay = {"foreground": [], "midground": [], "background": []}
for o in meshes:
    c = o.matrix_world @ (sum((Vector(v) for v in o.bound_box), Vector()) / 8)
    d = (c - CAM0_L).length
    k = "background" if (o.name.startswith("BG_") or d > 60.0) else "foreground" if d < 14.0 else "midground"
    lay[k].append(o.name)
lay["foreground"] += LAYER["FG"][-1:]
n_spot = len([l for l in lights if l.data.type == 'SPOT'])
n_point = len([l for l in lights if l.data.type == 'POINT'])
print(f"[S3] meshes={len(meshes)} lights={len(lights)} (spot {n_spot}, point {n_point}) FG={len(lay['foreground'])} "
      f"MG={len(lay['midground'])} BG={len(lay['background'])}", flush=True)
extra = {
    "subject": "orbital service platform / 民用航天维修平台 TERNWELL OSP-2（原创），410 km 近地轨道商业维修平台，太阳能供电；"
               "正在检修停靠的民用无人货运飞船 NORTHLEA FREIGHT NF-31",
    "scene_objects": {"meshes": len(meshes), "lights": len(lights), **lay},
    "lighting": {"key": "Key_Sun 太阳平行光（5 W/m², 0.53° 硬光，方向与程序化 HDRI 太阳一致，同时照亮地球形成晨昏线）",
                 "rim": "Rim_EarthAlbedo 地球反照冷蓝轮廓光（自下后方，35° 软光）+ 真实尺度地球表面的间接漫反射反照 + Fill_Space 弱补光",
                 "accents": f"泛光灯聚光 4（照向检修舱口/替换面板）+ 机械臂工具灯/相机灯 2 + 无人机工作灯 6 + 舷窗外溢暖光点光 5 + "
                            f"导航/频闪/信号灯点光（平台 5、货运飞船 3、无人机 6，能量关键帧闪烁）；共 {len(lights)} 盏（聚光 {n_spot}，点光 {n_point}）"},
    "atmosphere": {"volume": "VOL_VentPlume 货运飞船推进剂排放冰晶雾（有界 Principled Volume，噪声密度 × 羽流衰减，前向散射 g=0.6，被太阳照亮）；"
                             "VOL_ThrusterPlume ×5 无人机推进器羽流（锥形发光体积，径向高斯 × 沿程衰减 × 噪声）；"
                             "VOL_FloodShaft ×2 泛光灯穿过排放薄雾的光束",
                   "particles": "毛发粒子体积分布 + 随机朝向，实例化 3 种冰晶（六棱柱/片状/针状，透射 + 薄膜虹彩）："
                                "PS_IceCrystals_Vent 1400、PS_IceCrystals_Field 1800、PS_IceCrystals_Detail 160、PS_IceCrystals_Foreground 70",
                   "earth_atmosphere": "世界着色器解析计算视线切点高度 → 地球边缘大气散射辉光（日面蓝白、晨昏线橙红、夜面消隐）+ 地表掠射角雾化",
                   "background": "BG_Earth 真实尺度球冠（640×170 段）：域扭曲 FBM 海岸线、植被/荒漠色带、近岸浅海、海面耀斑、卷云、夜面城市灯光；程序化星空 HDRI"},
    "procedural_textures": ["SK_HullPBR 面板接缝/子面板/边缘磨损/AO 污渍/流痕/双向划痕/凹凸", "β 布绗缝格 + 缝线 + 织纹", "MLI 金/银隔热箔褶皱",
                            "太阳能电池片网格 + 汇流条 + 薄膜干涉", "舷窗随机暖光", "喷管回火色 + 冷却管", "警示斜纹 + 磨损",
                            "地球海陆/云层/城市灯光", "冰晶薄膜虹彩", "体积噪声密度", "程序化星空/星云 HDRI"],
    "cameras": {"preview": "30mm f/2.2 全景：前景虚化无人机 RD-01 与冰晶，中景舱段/货运飞船/机械臂/无人机，背景桁架远端太阳翼、远处无人机、地球与星空",
                "detail_01": "50mm f/2.0 机械臂 A 工具头伸入货运飞船检修舱口 B-4，无人机 RD-02 工作灯照明，机械臂 B 夹持替换面板",
                "detail_02": "55mm f/2.0 工作间舱舷窗暖光、扶手与平台标识，无人机 RD-04 巡检，背景地球边缘大气辉光"},
}
sk.finish(HERE, "service_platform.blend", {"preview": cam0, "detail_01": cam1, "detail_02": cam2}, glb_faces=300000, extra=extra)

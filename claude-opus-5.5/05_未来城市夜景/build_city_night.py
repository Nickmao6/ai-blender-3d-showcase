# 05 未来城市夜景 ·「雨巷」—— 原创赛博朋克雨夜街区（Blender 无头脚本建模 + Cycles）
# 布局（米，+Y 为街道纵深）：车行道 x∈[-7,7]，人行道 x∈±[7,11]（路缘 0.15 m），临街立面在 x=±11，y∈[86,100] 为十字路口。
#   FG 前景（y<60）：湿路面积水/涟漪、斑马线、井盖蒸汽、4 栋街边楼 + 竖向/灯管招牌、售货机、路灯、垃圾桶、护栏、主角飞行车
#   MG 中景（y 55–135）：4 栋楼 + 天桥招牌、全息广告牌、全息地球、LED 屏、行人（撑伞）、夜宵摊、头顶电缆与灯笼
#   BG 背景（y>130）：远街区 + 7 栋摩天楼（转角灯带、尖塔、航空障碍灯）渐隐于雾中 + 远处飞行车
# 场景工具：scene_lib / scene_mats / scene_mats2（材质）、scene_geo / scene_geo2（楼宇/灯管字/雨/体积/灯光）、
#           scene_actors（飞行车/行人）、scene_props（道具）。
# 运行：E:\Blender\blender.exe -b --factory-startup -P build_city_night.py -- [--quick] [--only preview]
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_shared"))
sys.path.insert(0, HERE)
import bpy, bmesh
from mathutils import Vector, Matrix
import spacekit as sk
from spacekit.geo import bm_box, bm_cyl, bm_sphere, obj_from_bm
from spacekit import hardsurf as hs
import scene_lib as sl, scene_mats as sm, scene_mats2 as sm2, scene_geo as sg, scene_geo2 as sg2
import scene_actors as sa, scene_props as sp

rng = random.Random(517)
sc = sk.reset()
FG, MG, BG = sk.coll("FG_前景"), sk.coll("MG_中景"), sk.coll("BG_背景")
LT, ATM = sk.coll("LT_灯光"), sk.coll("ATM_大气")
F_CN, F_SCRIPT, F_SANS = ("C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/segoescb.ttf",
                          "C:/Windows/Fonts/bahnschrift.ttf")

# ---------------------------------------------------------------- 材质（Principled + 程序化）
M = {
    "fac_a": sl.facade("Facade_Concrete", (0.05, 0.048, 0.05), (0.09, 0.082, 0.078), lit=0.32, estr=1.5, seed=1.0),
    "fac_b": sl.facade("Facade_GlassGrid", (0.03, 0.034, 0.04), (0.05, 0.055, 0.065), lit=0.28, bay=1.5, floor_h=3.8, estr=1.5,
                       win=(0.86, 0.78), metal=0.6, rough=0.35, seed=2.0,
                       pal=((0.55, 0.75, 1.0), (0.9, 0.95, 1.0), (1.0, 0.7, 0.4), (0.4, 1.0, 0.8))),
    "fac_c": sl.facade("Facade_Tile", (0.07, 0.05, 0.045), (0.11, 0.08, 0.065), lit=0.36, bay=2.0, floor_h=3.1, estr=1.5,
                       win=(0.55, 0.55), seed=3.0, tile=0.3),
    "fac_far": sl.facade("Facade_Tower_Cool", (0.02, 0.022, 0.028), (0.035, 0.038, 0.045), lit=0.3, bay=1.6, floor_h=4.0,
                         win=(0.85, 0.7), estr=3.0, metal=0.7, rough=0.3, seed=4.0, ground=8.0,
                         pal=((0.6, 0.78, 1.0), (0.95, 0.95, 1.0), (1.0, 0.72, 0.45), (0.9, 0.3, 1.0))),
    "fac_far2": sl.facade("Facade_Tower_Warm", (0.03, 0.028, 0.03), (0.05, 0.045, 0.045), lit=0.38, bay=2.2, floor_h=3.8,
                          win=(0.7, 0.62), estr=3.0, metal=0.5, rough=0.4, seed=5.0, ground=8.0),
    "metal": sk.hull("Metal_Dark", (0.045, 0.047, 0.05), metal=0.75, rough=0.42, panel=1.4, seam=0.004, wear=0.35,
                     grime=0.55, scratches=0.4, seed=11.0),
    "rust": sm2.grimy_metal("Metal_Rusty", (0.32, 0.33, 0.34), rust=0.55, seed=1.0),
    "roof": sk.simple("Roof_Bitumen", (0.035, 0.035, 0.037), rough=0.75, var=0.15, scale=4.0, bump=0.3),
    "avi": sk.emission("Aviation_Red", (1.0, 0.04, 0.02), 60.0),
    "shop": sm2.shopfront("Shop_Interior", strength=0.9),
    "awning": sk.hull("Awning_Canvas", (0.22, 0.035, 0.045), rough=0.7, panel=100.0, wear=0.2, grime=0.6, scratches=0.0, seed=12.0),
    "asphalt": sl.wet_asphalt("Road_WetAsphalt", puddle=0.55, hero=(0.8, 5.5, 3.2, 7.0)),
    "walk": sm.sidewalk("Sidewalk_Tiles"),
    "curb": sk.hull("Curb_Concrete", (0.11, 0.105, 0.1), rough=0.6, panel=1.0, seam=0.008, wear=0.2, grime=0.6, seed=13.0),
    "paint_w": sm.road_paint("Paint_White"),
    "paint_y": sm.road_paint("Paint_Yellow", (0.75, 0.5, 0.06)),
    "iron": sm2.grimy_metal("Cast_Iron", (0.06, 0.06, 0.065), metal=0.6, rough=0.5, rust=0.6, scale=3.0, seed=2.0),
    "n_mag": sm.neon("Neon_Magenta", (1.0, 0.06, 0.5), 16.0),
    "n_cyan": sm.neon("Neon_Cyan", (0.05, 0.8, 1.0), 16.0),
    "n_amber": sm.neon("Neon_Amber", (1.0, 0.5, 0.06), 16.0),
    "n_green": sm.neon("Neon_Green", (0.12, 1.0, 0.3), 14.0),
    "n_pink_b": sm.neon("Neon_Pink_Broken", (1.0, 0.22, 0.55), 16.0, broken=0.22, cell=0.3, seed=2.0),
    "n_cyan_b": sm.neon("Neon_Cyan_Broken", (0.05, 0.8, 1.0), 16.0, broken=0.3, cell=0.45, seed=5.0),
    "n_red": sm.neon("Neon_Red", (1.0, 0.05, 0.03), 14.0),
    "n_white": sm.neon("Neon_WarmWhite", (1.0, 0.82, 0.66), 10.0),
    "let_w": sk.emission("Letters_WhitePink", (1.0, 0.85, 0.92), 9.0),
    "let_a": sk.emission("Letters_Amber", (1.0, 0.62, 0.2), 9.0),
    "let_g": sk.emission("Letters_Green", (0.3, 1.0, 0.5), 8.0),
    "sign_body": sk.hull("Sign_Body", (0.02, 0.02, 0.024), metal=0.5, rough=0.35, panel=0.8, seam=0.003, wear=0.4,
                         grime=0.5, scratches=0.5, seed=14.0),
    "strip_c": sk.emission("LED_Strip_Cyan", (0.1, 0.75, 1.0), 12.0),
    "strip_m": sk.emission("LED_Strip_Magenta", (1.0, 0.15, 0.7), 12.0),
    "screen1": sm2.screen("LED_Screen_A", (0.05, 0.3, 1.0), (1.0, 0.1, 0.55), (1.0, 0.75, 0.2), 4.0, plane='YZ', seed=1.0),
    "screen2": sm2.screen("LED_Screen_B", (0.9, 0.2, 0.1), (0.1, 1.0, 0.7), (0.2, 0.3, 1.0), 4.0, plane='YZ', seed=7.0),
    "screen3": sm2.screen("LED_Screen_C", (0.5, 0.1, 1.0), (0.05, 0.9, 1.0), (1.0, 1.0, 1.0), 3.0, plane='XZ', seed=3.0),
    "holo1": sm.hologram("Holo_Billboard", (0.1, 0.85, 1.0), (1.0, 0.2, 0.8), 4.0, scan=70.0, span=(-6.4, 6.4),
                         content=sm.holo_emblem(0.0, 2.6, 2.8)),
    "holo2": sm.hologram("Holo_Globe", (0.2, 1.0, 0.75), (0.3, 0.5, 1.0), 3.0, scan=40.0, span=(-5.0, 5.0), seed=3.0),
    "holo_txt": sm.hologram("Holo_Text", (0.6, 0.95, 1.0), (1.0, 0.4, 0.9), 6.0, scan=120.0, span=(-1.0, 1.0), seed=5.0),
    "holo_beam": sm.hologram("Holo_Beam", (0.1, 0.6, 1.0), (0.3, 1.0, 0.8), 0.6, scan=12.0, span=(0.0, 8.0), seed=8.0),
    # 飞行车
    "car_hero": sk.hull("CarPaint_Graphite", (0.035, 0.04, 0.048), metal=0.8, rough=0.28, panel=0.7, seam=0.004,
                        wear=0.2, grime=0.3, scratches=0.3, seed=21.0, coat=1.0, coat_rough=0.03),
    "car_white": sk.hull("CarPaint_Pearl", (0.6, 0.6, 0.62), metal=0.3, rough=0.3, panel=0.8, wear=0.25, grime=0.4,
                         seed=22.0, coat=1.0, coat_rough=0.04),
    "car_taxi": sk.hull("CarPaint_TaxiAmber", (0.75, 0.42, 0.03), metal=0.2, rough=0.35, panel=0.8, wear=0.35, grime=0.5,
                        seed=23.0, coat=0.8),
    "car_red": sk.hull("CarPaint_Crimson", (0.35, 0.02, 0.03), metal=0.6, rough=0.3, panel=0.8, wear=0.2, grime=0.3,
                       seed=24.0, coat=1.0),
    "car_trim": sk.hull("Car_Trim", (0.02, 0.02, 0.022), metal=0.6, rough=0.4, panel=0.4, seam=0.003, wear=0.3, seed=25.0),
    "car_glass": sk.glass("Car_Canopy_Glass", (0.25, 0.3, 0.35), rough=0.03),
    "head": sk.emission("Car_Headlight", (0.85, 0.92, 1.0), 20.0),
    "tail": sk.emission("Car_Taillight", (1.0, 0.03, 0.05), 25.0),
    "thrust": sk.emission("Car_ThrusterGlow", (0.12, 0.5, 1.0), 9.0),
    "led": sk.emission("Car_LED_Magenta", (1.0, 0.1, 0.6), 15.0),
    # 行人与道具
    "coat": sk.simple("Fabric_Coat_Dark", (0.018, 0.018, 0.022), rough=0.75, var=0.1, scale=80.0, bump=0.2, coat=0.3),
    "pants": sk.simple("Fabric_Pants", (0.012, 0.012, 0.014), rough=0.7, var=0.1, scale=80.0),
    "skin": sk.simple("Silhouette_Head", (0.025, 0.02, 0.02), rough=0.5),
    "umb_k": sk.simple("Umbrella_Black", (0.012, 0.012, 0.014), rough=0.25, coat=1.0),
    "umb_r": sk.simple("Umbrella_Red", (0.3, 0.015, 0.02), rough=0.3, coat=1.0),
    "umb_clear": sk.glass("Umbrella_Clear", (0.85, 0.9, 0.95), rough=0.12, ior=1.45),
    "umb_navy": sk.simple("Umbrella_Navy", (0.01, 0.02, 0.06), rough=0.3, coat=1.0),
    "chrome": sk.simple("Steel_Brushed", (0.6, 0.6, 0.62), metal=1.0, rough=0.25, var=0.06),
    "lamp_w": sk.emission("Lamp_LED_Cool", (0.85, 0.92, 1.0), 25.0),
    "lamp_s": sk.emission("Lamp_Sodium", (1.0, 0.55, 0.2), 25.0),
    "bulb": sk.emission("Bulb_Warm", (1.0, 0.7, 0.4), 30.0),
    "vend_body": sk.hull("Vending_Paint", (0.5, 0.04, 0.05), metal=0.2, rough=0.35, panel=0.5, wear=0.4, grime=0.5, seed=31.0, coat=0.6),
    "vend_disp": sm2.shopfront("Vending_Display", cell=0.24, strength=2.5, seed=4.0),
    "plastic": sk.simple("Trash_Bag", (0.01, 0.01, 0.012), rough=0.2, coat=0.6, bump=0.5, scale=8.0),
    "hazard": hs.stripes("Hazard_Stripes", freq=2.0),
    "wood": sk.simple("Stall_Wood", (0.09, 0.045, 0.02), rough=0.55, var=0.15, scale=12.0, bump=0.3),
    "lantern": sk.emission("Lantern_Red", (1.0, 0.12, 0.05), 12.0),
    "rain": sm2.rain_mat("Rain_Streaks", opacity=0.55, glow=0.03),
    "fog": sm2.fog_mat("Fog_Street", (0.6, 0.64, 0.78), 0.005, 0.45),
    "haze": sm2.fog_mat("Haze_City", (0.62, 0.6, 0.7), 0.003, 0.3),
    "steam": sm2.steam_mat("Steam_Vent", 6.0, 1.3),
}
sk.materials._meta(M["hazard"], (0.85, 0.55, 0.05), 0.0, 0.5)
for k in ("steam",):
    M[k].cycles.volume_step_rate = 0.25
# ---------------------------------------------------------------- 街道：路面 / 人行道 / 路缘 / 标线 / 井盖
Y0, Y1, XI0, XI1 = -12.0, 440.0, 86.0, 100.0          # 街道范围与路口
bm = bmesh.new()
bm_box(bm, (0, (Y0 + Y1) / 2, -0.05), (14.0, Y1 - Y0, 0.1))
for s in (-1, 1):
    bm_box(bm, (s * 33.5, (XI0 + XI1) / 2, -0.05), (53.0, XI1 - XI0, 0.1))
road = obj_from_bm("FG_Road_WetAsphalt", bm, M["asphalt"], FG, smooth=False)
for s, nm in ((-1, "L"), (1, "R")):
    bm = bmesh.new()
    for y0, y1 in ((Y0, XI0), (XI1, Y1)):
        bm_box(bm, (s * 9.0, (y0 + y1) / 2, 0.075), (4.0, y1 - y0, 0.15))
        bm_box(bm, (s * 7.1, (y0 + y1) / 2, 0.07), (0.2, y1 - y0, 0.18), mi=1)
    for yy in (XI0 - 1.0, XI1 + 1.0):
        bm_box(bm, (s * 35.5, yy, 0.075), (49.0, 2.0, 0.15))
    obj_from_bm(f"FG_Sidewalk_{nm}", bm, [M["walk"], M["curb"]], FG, smooth=False)
bm = bmesh.new()
for s in (-1, 1):
    bm_box(bm, (s * 0.15, (Y0 + XI0) / 2, 0.003), (0.12, XI0 - Y0 - 8, 0.006), mi=1)        # 中央双黄线
    bm_box(bm, (s * 0.15, (XI1 + Y1) / 2 + 4, 0.003), (0.12, Y1 - XI1 - 8, 0.006), mi=1)
    bm_box(bm, (s * 6.7, (Y0 + Y1) / 2, 0.003), (0.14, Y1 - Y0, 0.006))                     # 边线
    for k in range(int((Y1 - Y0) / 9)):                                                     # 车道虚线
        y = Y0 + 2 + k * 9
        if not (18 < y < 30 or 76 < y < 104):
            bm_box(bm, (s * 3.5, y, 0.003), (0.13, 3.0, 0.006))
for yc in (24.0, 81.5):                                                                     # 斑马线 + 停止线
    for k in range(13):
        bm_box(bm, (-6.0 + k * 1.0, yc, 0.004), (0.5, 3.6, 0.008))
    bm_box(bm, (3.5, yc - 3.0, 0.004), (6.6, 0.35, 0.008))
obj_from_bm("FG_RoadMarkings", bm, [M["paint_w"], M["paint_y"]], FG, smooth=False)
STEAM_SPOTS = [(-4.9, 14.5, 0.0), (4.7, 32.0, 0.0), (-3.6, 46.0, 0.0)]
sp.manholes("FG_Manholes", STEAM_SPOTS + [(-9.2, 27.0, 0.15), (9.0, 52.0, 0.15)], [M["iron"]], FG)
# ---------------------------------------------------------------- 楼宇：街边楼（立面设备）+ 远景摩天楼
BM = lambda f: [M[f], M["metal"], M["rust"], M["roof"], M["avi"], M["shop"], M["awning"]]
BLD = [  # 名称, 集合, 原点(楼角), 宽 w(x), 深 d(y), 高, 临街面, 立面材质, 参数
    ("FG_Bldg_L1", FG, (-27.0, 8.0), 16, 26, 34, 1, "fac_a", dict(ac=16, pipes=2, balc=4)),
    ("FG_Bldg_L2", FG, (-25.0, 36.0), 14, 22, 52, 1, "fac_c", dict(ac=18, pipes=3, balc=3, antenna=True)),
    ("FG_Bldg_R1", FG, (11.0, 4.0), 15, 24, 30, -1, "fac_c", dict(ac=14, pipes=2, balc=5)),
    ("FG_Bldg_R2", FG, (11.0, 30.0), 16, 26, 44, -1, "fac_a", dict(ac=18, pipes=2, balc=2, antenna=True)),
    ("MG_Bldg_L3", MG, (-28.0, 58.0), 17, 26, 64, 1, "fac_b", dict(ac=8, pipes=1, antenna=True)),
    ("MG_Bldg_R3", MG, (11.0, 58.0), 14, 26, 38, -1, "fac_c", dict(ac=16, pipes=2, balc=4)),
    ("MG_Bldg_L4", MG, (-30.0, 102.0), 19, 30, 82, 1, "fac_b", dict(ac=6, antenna=True)),
    ("MG_Bldg_R4", MG, (11.0, 102.0), 16, 28, 58, -1, "fac_a", dict(ac=14, pipes=2, antenna=True)),
    ("Block_Far_L5", BG, (-31.0, 134.0), 20, 40, 46, 1, "fac_c", dict(ac=10, shop=True)),
    ("Block_Far_R5", BG, (11.0, 132.0), 20, 44, 60, -1, "fac_b", dict(ac=8)),
]
for nm, cl, (ox, oy), w, d, h, fc, fm, kw in BLD:
    sg.building(nm, (ox, oy, 0.0), w, d, h, BM(fm), cl, rng, face=fc, **kw)
TWR = [  # 名称, 中心, 宽, 深, 高, 收分级数, 尖塔, 立面, 灯带
    ("Tower_Far_01", (-26.0, 180.0), 24, 24, 150, 3, 0, "fac_far", "strip_c"),
    ("Tower_Far_02", (28.0, 220.0), 28, 24, 190, 3, 25, "fac_far2", "strip_m"),
    ("Tower_Far_03", (-3.0, 330.0), 42, 42, 280, 4, 70, "fac_far", "strip_c"),
    ("Tower_Far_04", (-60.0, 270.0), 30, 34, 130, 2, 0, "fac_far2", "strip_m"),
    ("Tower_Far_05", (52.0, 300.0), 34, 30, 220, 3, 30, "fac_far", "strip_m"),
    ("Tower_Far_06", (30.0, 450.0), 44, 40, 340, 4, 50, "fac_far2", "strip_c"),
    ("Tower_Far_07", (-38.0, 420.0), 36, 36, 250, 3, 0, "fac_far", "strip_m"),
]
for nm, (cx, cy), w, d, h, tiers, spire, fm, st in TWR:
    sg2.tower(nm, (cx, cy, 0.0), w, d, h, [M[fm], M["metal"], M[st], M["avi"]], BG, tiers=tiers, spire=spire)
# 天桥（横跨路口上空，连接 L3/R3）+ 桥身玻璃带
bm = bmesh.new()
bm_box(bm, (0, 82.0, 33.0), (22.4, 4.0, 4.0), mi=0)
bm_box(bm, (0, 79.95, 33.2), (22.0, 0.1, 1.8), mi=1)
bm_box(bm, (0, 82.0, 30.9), (22.6, 4.4, 0.2), mi=2)
bm_box(bm, (0, 82.0, 35.1), (22.6, 4.4, 0.2), mi=2)
for x in (-7.0, 0.0, 7.0):
    bm_box(bm, (x, 79.9, 33.0), (0.25, 0.2, 4.0), mi=2)
obj_from_bm("MG_SkyBridge", bm, [M["fac_b"], M["shop"], M["metal"]], MG, smooth=False)
# ---------------------------------------------------------------- 霓虹招牌：竖向灯箱 + 发光字 + 灯管边框 / 灯管文字（含坏灯）
def Mf(c, f):
    """局部 XY 文字平面 → 世界：局部 Z = 朝向 f，局部 Y = 上。"""
    f = Vector(f).normalized()
    xv = Vector((0, 0, 1)).cross(f).normalized()
    R = Matrix((xv, f.cross(xv), f)).transposed().to_4x4()
    R.translation = Vector(c)
    return R


def blade(nm, xw, s, y, z0, z1, proj, col, text, tmat, tube, tsize, font=F_CN, body="sign_body"):
    """竖向灯箱（垂直立面，正反两面朝 ±Y）：箱体 + 墙面支架 + 双面灯管边框 + 双面发光字。"""
    xc, zc, h = xw + s * (0.4 + proj / 2), (z0 + z1) / 2, z1 - z0
    bm = bmesh.new()
    bm_box(bm, (xc, y, zc), (proj, 0.34, h))
    for z in (z0 + 0.5, z1 - 0.5):
        bm_box(bm, (xw + s * 0.22, y, z), (0.44, 0.12, 0.12))
    hw, hh = proj / 2 - 0.1, h / 2 - 0.1
    for fy in (-1, 1):
        yy = y + fy * 0.2
        pts = [(xc - hw, yy, zc - hh + 0.2), (xc - hw, yy, zc - hh), (xc + hw, yy, zc - hh), (xc + hw, yy, zc + hh),
               (xc - hw, yy, zc + hh), (xc - hw, yy, zc - hh + 0.35)]
        hs.tube(bm, pts, 0.022, 8, bend=0.12, steps=4, mi=1)
    o = obj_from_bm(nm, bm, [M[body], M[tube]], col, sharp=40)
    for fy in (-1, 1):
        sk.text_decal(nm + ("_Text" if fy < 0 else "_TextBack"), text, tsize, M[tmat],
                      Mf((xc, y + fy * 0.17, zc), (0, fy, 0)), extrude=0.03, font=font, col=col)
    return o


def tube_sign(nm, parts, c, plate, col, xw=None, s=1):
    """灯管文字招牌：parts=[(文字, 字体, 字号, 管半径, 材质, dz)]，背板 + 墙面支臂（朝 -Y）。"""
    for i, (t, f, size, r, mt, dz) in enumerate(parts):
        sg2.neon_text(nm + ("" if i == 0 else f"_{i}"), t, size, f, r, M[mt], col, M=Mf((c[0], c[1] - 0.12, c[2] + dz), (0, -1, 0)))
    bm = bmesh.new()
    bm_box(bm, (c[0], c[1] + 0.02, c[2]), (plate[0], 0.1, plate[1]))
    if xw is not None:
        for z in (c[2] - plate[1] * 0.35, c[2] + plate[1] * 0.35):
            bm_cyl(bm, (xw, c[1] + 0.02, z), (c[0] + s * plate[0] * 0.5, c[1] + 0.02, z), 0.04, 8)
    return obj_from_bm(nm + "_Frame", bm, M["sign_body"], col, sharp=40)


blade("NEON_Ramen_Vertical", -11.0, 1, 42.0, 5.2, 11.8, 1.5, FG, "雨\n巷\n拉\n面", "let_w", "n_mag", 1.05)
blade("NEON_Pharmacy", -11.0, 1, 27.0, 4.6, 7.4, 1.2, FG, "药\n局", "let_g", "n_green", 0.85)
blade("NEON_Xinghe_Electronics", 11.0, -1, 63.0, 6.0, 15.5, 1.7, MG, "星\n河\n电\n子", "let_a", "n_amber", 1.3)
blade("NEON_Mira_Hotel", -11.0, 1, 66.0, 9.0, 20.5, 1.6, MG, "米\n拉\n旅\n馆", "let_g", "n_cyan", 1.45)
tube_sign("NEON_Kumo_Bar", [("Kumo", F_SCRIPT, 1.05, 0.024, "n_pink_b", 0.25), ("BAR", F_SANS, 0.42, 0.016, "n_cyan", -0.55)],
          (8.9, 36.0, 7.2), (3.2, 1.9), FG, xw=11.0, s=1)
tube_sign("NEON_Open24", [("OPEN", F_SANS, 0.62, 0.018, "n_cyan_b", 0.18), ("24H", F_SANS, 0.4, 0.014, "n_red", -0.38)],
          (9.6, 15.0, 3.3), (1.9, 1.25), FG, xw=11.0, s=1)
tube_sign("NEON_Nexa_Bridge", [("NEXA", F_SANS, 2.4, 0.055, "n_cyan", 0.0)], (0.0, 79.9, 33.1), (0.1, 0.1), MG)
bm = bmesh.new()                                         # 药局十字灯箱（双面灯管十字）+ 巷口箭头灯管（琥珀）
bm_box(bm, (-10.0, 27.0, 8.25), (1.1, 0.3, 1.1))
bm_box(bm, (-10.75, 27.0, 8.25), (0.5, 0.1, 0.1))
obj_from_bm("NEON_Pharmacy_CrossBox", bm, M["sign_body"], FG, smooth=False)
bm = bmesh.new()
for fy in (-1, 1):
    hs.tube(bm, [(-10.4, 27.0 + fy * 0.18, 8.25), (-9.6, 27.0 + fy * 0.18, 8.25)], 0.05, 10)
    hs.tube(bm, [(-10.0, 27.0 + fy * 0.18, 7.85), (-10.0, 27.0 + fy * 0.18, 8.65)], 0.05, 10)
obj_from_bm("NEON_Pharmacy_Cross", bm, M["n_green"], FG)
bm = bmesh.new()
hs.tube(bm, [(-10.88, 30.8, 5.2), (-10.88, 33.4, 5.2), (-10.88, 32.85, 5.7)], 0.03, 8, bend=0.04)
hs.tube(bm, [(-10.88, 33.4, 5.2), (-10.88, 32.85, 4.7)], 0.03, 8)
obj_from_bm("NEON_Alley_Arrow", bm, M["n_amber"], FG)
# ---------------------------------------------------------------- 全息广告 ×2 + 投影器 / LED 广告屏 / 头顶电缆与灯笼
def quad_xz(nm, c, w, h, mat, col):
    bm = bmesh.new()
    vs = [bm.verts.new((x, 0.0, z)) for x, z in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    bm.faces.new(vs)
    o = obj_from_bm(nm, bm, mat, col, smooth=False)
    o.location = c
    return o


holo = quad_xz("MG_Holo_Billboard", (-6.6, 70.0, 18.0), 8.0, 12.8, M["holo1"], MG)
holo.visible_shadow = False
ht = sk.text_decal("MG_Holo_Text", "CLOUD TEA  云栖", 0.75, M["holo_txt"], Mf((-6.6, 69.95, 12.4), (0, -1, 0)), extrude=0.0, font=F_CN, col=MG)
ht.visible_shadow = False
bm = bmesh.new()                                         # 投影器：上下发射条 + 墙面支臂
for z, mi in ((11.35, 1), (24.65, 0)):
    bm_box(bm, (-6.6, 70.0, z), (8.4, 0.5, 0.3), mi=0)
    bm_box(bm, (-6.6, 69.73, z + (0.12 if z < 20 else -0.12)), (8.0, 0.04, 0.06), mi=1)
    bm_cyl(bm, (-11.0, 70.0, z), (-2.4, 70.0, z), 0.06, 8)
obj_from_bm("MG_Holo_Projector", bm, [M["metal"], M["strip_c"]], MG)
bm = bmesh.new()                                         # 全息地球：经纬线框球（Wireframe）+ 核心 + 光柱
sk.bm_sphere(bm, (0, 0, 0), 5.0, 28, 14)
glb = obj_from_bm("MG_Holo_Globe", bm, M["holo2"], MG, smooth=False)
glb.location = (4.0, 93.0, 48.0)
wf = glb.modifiers.new("Wire", 'WIREFRAME')
wf.thickness, wf.use_replace = 0.07, True
glb.visible_shadow = False
bm = bmesh.new()
sk.bm_sphere(bm, (0, 0, 0), 4.6, 24, 12)
o = obj_from_bm("MG_Holo_Globe_Shell", bm, M["holo_beam"], MG)
o.location, o.visible_shadow = (4.0, 93.0, 48.0), False
bm = bmesh.new()
bm_cyl(bm, (4.0, 93.0, 1.6), (4.0, 93.0, 43.5), 0.6, 24, r2=2.2, cap=False)
o = obj_from_bm("MG_Holo_Beam", bm, M["holo_beam"], MG)
o.visible_shadow = False
bm = bmesh.new()
bm_cyl(bm, (4.0, 93.0, 0.0), (4.0, 93.0, 1.2), 1.4, 32, r2=1.1)
bm_cyl(bm, (4.0, 93.0, 1.2), (4.0, 93.0, 1.6), 0.8, 32, r2=0.5, mi=1)
bm_cyl(bm, (4.0, 93.0, 0.5), (4.0, 93.0, 0.6), 1.36, 32, mi=1)
obj_from_bm("MG_Holo_Pedestal", bm, [M["metal"], M["strip_c"]], MG)
bm = bmesh.new()                                         # 竖向 LED 屏（伸入街道，朝 -Y）+ 外框
bm_box(bm, (8.6, 60.0, 20.0), (4.4, 0.4, 8.6))
bm_box(bm, (10.8, 60.0, 17.0), (0.5, 0.2, 0.2))
bm_box(bm, (10.8, 60.0, 23.0), (0.5, 0.2, 0.2))
obj_from_bm("MG_AdScreen_Frame_R3", bm, M["metal"], MG, smooth=False)
o = quad_xz("MG_AdScreen_R3", (8.6, 59.78, 20.0), 4.0, 8.2, M["screen3"], MG)
for nm, x, y0, y1, z0, z1, mt in (("MG_AdScreen_L4", -10.75, 104.0, 120.0, 20.0, 40.0, "screen1"),
                                  ("FG_AdScreen_R2", 10.75, 44.0, 54.0, 14.0, 22.0, "screen2")):
    bm = bmesh.new()
    bm_box(bm, (x, (y0 + y1) / 2, (z0 + z1) / 2), (0.04, y1 - y0, z1 - z0), mi=1)
    bm_box(bm, (x + math.copysign(0.12, x), (y0 + y1) / 2, (z0 + z1) / 2), (0.2, y1 - y0 + 0.6, z1 - z0 + 0.6))
    obj_from_bm(nm, bm, [M["metal"], M[mt]], MG if y0 > 60 else FG, smooth=False)
bm = bmesh.new()                                         # 横跨街道的悬垂电缆 + 沿立面的线束
spans = []
for k in range(14):
    y = 10.0 + k * 5.2 + rng.uniform(-1.5, 1.5)
    spans.append(((-11.0, y, rng.uniform(9.0, 17.0)), (11.0, y + rng.uniform(-4, 4), rng.uniform(9.0, 17.0)), rng.uniform(0.6, 1.8)))
for s_, x in ((-1, -10.9), (1, 10.9)):
    for k in range(3):
        y0 = 8.0 + k * 22.0
        spans.append(((x, y0, 12.0 + k), (x, y0 + 20.0, 13.0 + k), 1.2))
sg2.cables(bm, spans, 0.02)
LAN = sg2.catenary((-11.0, 46.0, 10.6), (11.0, 47.0, 10.2), 1.3, 12)
for p in LAN[1:-1]:
    bm_cyl(bm, p, p - Vector((0, 0, 0.45)), 0.006, 4)
obj_from_bm("MG_OverheadCables", bm, M["metal"], MG, smooth=False)
bm = bmesh.new()
for p in LAN[1:-1]:                                      # 红灯笼（车削 + 上下金属盖）
    c = p - Vector((0, 0, 0.8))
    sk.bm_lathe(bm, [(0.0, -0.36), (0.16, -0.33), (0.26, -0.18), (0.29, 0.0), (0.26, 0.18), (0.16, 0.33), (0.0, 0.36)], 16,
                M=Matrix.Translation(c))
    for dz in (-0.36, 0.33):
        bm_cyl(bm, c + Vector((0, 0, dz)), c + Vector((0, 0, dz + 0.05)), 0.12, 12, mi=1)
obj_from_bm("MG_Lanterns", bm, [M["lantern"], M["metal"]], MG)

# ---------------------------------------------------------------- 街道道具
LAMPS = [("FG_StreetLamp_L1", (-7.6, 14.0), 1, "lamp_w"), ("FG_StreetLamp_R1", (7.6, 32.0), -1, "lamp_s"),
         ("MG_StreetLamp_L2", (-7.6, 56.0), 1, "lamp_s"), ("MG_StreetLamp_R2", (7.6, 74.0), -1, "lamp_w"),
         ("MG_StreetLamp_L3", (-7.6, 110.0), 1, "lamp_w"), ("MG_StreetLamp_R3", (7.6, 124.0), -1, "lamp_s")]
for nm, (x, y), f, lm in LAMPS:
    sp.street_lamp(nm, (x, y, 0.15), f, [M["metal"], M[lm]], FG if nm.startswith("FG") else MG)
VM = [M["vend_body"], M["vend_disp"], M["car_trim"], M["let_w"]]
sp.vending("FG_Vending_01", (10.5, 13.6, 0.15), math.pi, VM, FG)
sp.vending("FG_Vending_02", (10.5, 14.7, 0.15), math.pi, [M["car_white"]] + VM[1:], FG)
sp.bins("FG_TrashBins", [(-10.4, 18.0, 0.15), (-10.4, 18.8, 0.15), (10.3, 26.5, 0.15)], [M["rust"], M["plastic"]], FG, rng)
sp.railing("FG_Railing_L", (-7.45, 27.5, 0.15), (-7.45, 35.0, 0.15), [M["chrome"], M["hazard"]], FG)
sp.railing("FG_Railing_R", (7.45, 16.0, 0.15), (7.45, 21.0, 0.15), [M["chrome"], M["hazard"]], FG, posts=5)
bm = bmesh.new()                                         # 前景路缘反光柱（橙色反光带）
for k in range(6):
    p = Vector((7.55, 3.0 + k * 1.8, 0.15))
    bm_cyl(bm, p, p + Vector((0, 0, 0.9)), 0.07, 16)
    bm_cyl(bm, p + Vector((0, 0, 0.62)), p + Vector((0, 0, 0.72)), 0.072, 16, mi=1)
    bm_sphere(bm, p + Vector((0, 0, 0.9)), 0.07, 16, 8)
obj_from_bm("FG_Bollards", bm, [M["chrome"], M["let_a"]], FG)
sp.stall("MG_FoodStall", (-9.1, 48.0, 0.15), [M["chrome"], M["awning"], M["bulb"], M["screen3"], M["wood"]], MG)
# ---------------------------------------------------------------- 行人剪影（中景，部分撑伞）
UMB = {"k": M["umb_k"], "r": M["umb_r"], "c": M["umb_clear"], "n": M["umb_navy"]}
PEDS = [  # 名称, 位置, 朝向(度), 身高, 伞, 步幅, 长外套, 背包
    ("MG_Pedestrian_01", (-8.6, 31.0, 0.15), 90, 1.78, "k", 0.32, True, False),
    ("MG_Pedestrian_02", (-7.95, 47.4, 0.15), 180, 1.7, None, 0.05, True, False),
    ("MG_Pedestrian_03", (8.8, 37.0, 0.15), -90, 1.68, "r", 0.28, True, False),
    ("MG_Pedestrian_04", (9.5, 45.0, 0.15), 95, 1.82, None, 0.34, False, True),
    ("MG_Pedestrian_05", (-2.6, 24.4, 0.0), 8, 1.74, "c", 0.3, True, False),
    ("MG_Pedestrian_06", (3.9, 23.6, 0.0), 185, 1.65, "k", 0.26, False, True),
    ("MG_Pedestrian_07", (-8.3, 57.0, 0.15), -88, 1.76, "n", 0.3, True, False),
    ("MG_Pedestrian_08", (8.4, 59.5, 0.15), 92, 1.72, None, 0.3, False, False),
]
for nm, loc, yaw, h, u, st, ct, bg in PEDS:
    mats = [M["coat"], M["pants"], M["skin"], UMB.get(u, M["umb_k"]), M["chrome"]]
    sa.pedestrian(nm, loc, math.radians(yaw), mats, MG, rng, h=h, umbrella=u is not None, stride=st, coat=ct, bag=bg)

# ---------------------------------------------------------------- 飞行车（不同高度与纵深）
CM = lambda p: [M[p], M["car_trim"], M["car_glass"], M["head"], M["tail"], M["thrust"], M["led"]]
HERO = Vector((1.2, 25.0, 8.2))
CARS = [  # 名称, 集合, 位置, 航向(度), 侧倾(度), 车漆, 细分, 主角
    ("FG_FlyingCar_01", FG, HERO, -82.0, -4.0, "car_hero", 2, True),
    ("MG_FlyingCar_02", MG, (-3.6, 76.0, 15.5), 92.0, 3.0, "car_taxi", 2, False),
    ("MG_FlyingCar_03", MG, (7.0, 112.0, 24.0), -100.0, -6.0, "car_white", 2, False),
    ("FlyingCar_04", BG, (14.0, 150.0, 34.0), 180.0, 8.0, "car_red", 1, False),
    ("FlyingCar_05", BG, (-16.0, 225.0, 52.0), 70.0, 0.0, "car_white", 1, False),
]
for nm, cl, p, yaw, roll, paint, sub, hero in CARS:
    Mw = Matrix.Translation(p) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(roll), 4, 'X')
    sa.flying_car(nm, Mw, CM(paint), cl, sub=sub, hero=hero)
car_dir = lambda yaw: Vector((math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0.0))
bm = bmesh.new()                                         # 出租车顶灯
bm_box(bm, (0, 0, 0), (0.7, 0.3, 0.18))
o = obj_from_bm("MG_FlyingCar_02_TaxiSign", bm, M["let_a"], MG, smooth=False)
o.matrix_world = Matrix.Translation(Vector((-3.6, 76.0, 15.5)) + Vector((0, 0, 1.52))) @ Matrix.Rotation(math.radians(92), 4, 'Z')
deco = sk.text_decal("FG_FlyingCar_01_Reg", "KX-27", 0.16, M["let_w"], extrude=0.002, font=F_SANS, col=FG)
deco.matrix_world = (Matrix.Translation(HERO) @ Matrix.Rotation(math.radians(-82), 4, 'Z') @ Matrix.Rotation(math.radians(-4), 4, 'X')
                     @ Mf((-1.1, 1.06, 0.86), (0, 1, 0)))
# ---------------------------------------------------------------- 相机（景深）
C0 = ((1.6, -1.0, 0.75), (-0.5, 80.0, 16.0))
C1 = ((-6.0, 29.5, 5.0), (-10.0, 42.0, 8.4))
C2 = (tuple(HERO + Vector((5.4, -6.6, 2.0))), tuple(HERO + Vector((-0.1, 0.3, 0.4))))
NOSE = HERO + 2.5 * car_dir(-82.0) + Vector((0, 0, 0.5))
cam0 = sk.camera("Cam_Preview_Street", *C0, lens=24, fstop=2.8, focus=tuple(HERO))
cam1 = sk.camera("Cam_Detail_NeonSign", *C1, lens=60, fstop=1.8, focus=(-10.05, 41.8, 8.4))
cam2 = sk.camera("Cam_Detail_FlyingCar", *C2, lens=55, fstop=2.0, focus=tuple(NOSE))

# ---------------------------------------------------------------- 天气：雨丝 / 体积雾 / 城市霾 / 井口蒸汽
H = HERO
NOGO = [((-11.0, 28.0, 2.0), (-3.0, 44.0, 14.0)), ((H.x - 1.0, H.y - 8.0, H.z - 4.0), (H.x + 7.5, H.y + 4.0, H.z + 4.0))]
rain = sg2.rain_mesh("FG_Rain_Streaks", [(-9.0, 9.0, 1.5, 48.0, 0.0, 18.0, 14000, C0[0], (0.0025, 0.0006)),
                                   (-11.0, 11.0, 48.0, 100.0, 0.0, 26.0, 7000, C0[0], (0.0025, 0.0006)),
                                   (-10.6, -4.5, 31.5, 41.0, 2.5, 12.0, 6500, C1[0], (0.004, 0.0002)),
                                   (H.x + 0.4, H.x + 5.0, H.y - 6.2, H.y - 1.2, H.z - 3.0, H.z + 3.0, 3000, C2[0], (0.003, 0.0002))],
              M["rain"], FG, seed=11, nogo=NOGO)
sg2.vol_box("CityHaze", (-180.0, -6.0, -0.5), (180.0, 560.0, 300.0), M["haze"], ATM)
sg2.vol_box("StreetFog", (-40.0, -6.0, -0.5), (40.0, 470.0, 14.0), M["fog"], ATM)
for i, (x, y, z) in enumerate(STEAM_SPOTS):
    sg2.vol_box(f"Steam_Manhole_{i + 1:02d}", (x - 1.0, y - 1.0, 0.02), (x + 1.0, y + 1.0, 5.0), M["steam"], ATM)
sg2.vol_box("Steam_AlleyVent", (-13.0, 34.0, 0.1), (-10.2, 36.2, 9.0), M["steam"], ATM)
sg2.vol_box("Steam_StallPot", (-9.6, 46.7, 1.4), (-8.4, 47.9, 3.8), M["steam"], ATM)
sl.city_world()
# ---------------------------------------------------------------- 灯光：主光（冷月天光）+ 轮廓光（洋红/青背光）+ 点缀光源
L = sg2.light
key = bpy.data.objects.new("Key_MoonSky", bpy.data.lights.new("Key_MoonSky", 'SUN'))
LT.objects.link(key)
key.data.energy, key.data.color, key.data.angle = 0.12, (0.55, 0.66, 1.0), math.radians(12)
key.rotation_euler = Vector((-0.35, -0.25, 0.9)).normalized().to_track_quat('Z', 'Y').to_euler()
RIMS = [("Rim_Magenta_Left", (-5.5, 68.0, 4.5), (-7.5, 38.0, 1.4), 2500, (1.0, 0.15, 0.65), 6.0),
        ("Rim_Cyan_Right", (6.5, 70.0, 4.5), (6.0, 40.0, 1.4), 2500, (0.1, 0.75, 1.0), 6.0),
        ("Rim_Cyan_Crosswalk", (0.5, 42.0, 3.0), (0.5, 24.0, 1.2), 1500, (0.2, 0.8, 1.0), 4.0),
        ("Rim_Magenta_Car", (-3.0, 42.0, 11.0), tuple(HERO), 1500, (1.0, 0.3, 0.8), 4.0)]
for nm, p, t, pw, c, s_ in RIMS:
    lo = L(nm, 'AREA', p, pw, c, LT, target=t, size=s_, glossy=False)
    lo.visible_volume_scatter = lo.visible_transmission = False          # 只勾轮廓，不在雨丝/雾中显形
for nm, (x, y), f, lm in LAMPS[:4]:
    L("Accent_" + nm.split("_", 1)[1], 'SPOT', (x + f * 2.7, y, 7.75), 900,
      (0.8, 0.9, 1.0) if lm == "lamp_w" else (1.0, 0.6, 0.28), LT, target=(x + f * 2.7, y, 0), size=0.3, spot=115, blend=0.7)
SIGN_L = [("Ramen", (-9.6, 41.2, 8.5), (1.0, 0.1, 0.55), 150, 0.5), ("Pharmacy", (-9.7, 26.4, 6.5), (0.2, 1.0, 0.4), 120, 0.4),
          ("Electronics", (9.4, 62.4, 10.5), (1.0, 0.55, 0.1), 450, 0.6), ("Hotel", (-9.4, 65.4, 14.5), (0.2, 0.9, 1.0), 450, 0.6),
          ("KumoBar", (8.9, 35.3, 7.2), (1.0, 0.25, 0.6), 250, 0.5), ("Open24", (9.6, 14.4, 3.3), (0.1, 0.8, 1.0), 80, 0.3),
          ("Nexa", (0.0, 79.0, 33.0), (0.1, 0.8, 1.0), 1500, 2.0), ("HoloBillboard", (-6.6, 69.0, 18.0), (0.4, 0.6, 1.0), 700, 3.0),
          ("HoloGlobe", (4.0, 93.0, 48.0), (0.3, 1.0, 0.8), 900, 4.0), ("Lanterns", (0.0, 46.5, 8.4), (1.0, 0.15, 0.06), 300, 3.0),
          ("FoodStall", (-7.9, 48.0, 2.2), (1.0, 0.65, 0.35), 220, 0.6), ("AdScreenR3", (8.6, 59.0, 20.0), (0.4, 0.3, 1.0), 400, 2.0)]
for nm, p, c, pw, r in SIGN_L:        # 反射/透射中由发光网格本身出现，隐藏补光球体（避免积水里的大光球、雨丝"条形图"）
    L("Accent_Sign_" + nm, 'POINT', p, pw, c, LT, size=r, glossy=False)
SHOPS = [("L1", -10.6, 21.0, (1.0, 0.72, 0.45)), ("R1", 10.6, 18.0, (0.6, 0.85, 1.0)),
         ("L2", -10.6, 47.0, (1.0, 0.6, 0.4)), ("R2", 10.6, 42.0, (1.0, 0.45, 0.8))]
for nm, x, y, c in SHOPS:
    L("Accent_Shop_" + nm, 'AREA', (x, y, 2.6), 500, c, LT, target=(x * 0.5, y, 0.3), size=4.0, glossy=False)
L("Accent_Vending", 'AREA', (9.9, 14.15, 1.3), 120, (0.8, 0.9, 1.0), LT, target=(7.0, 14.15, 0.4), size=1.0, glossy=False)
hd = car_dir(-82.0)
side = Vector((-hd.y, hd.x, 0.0))
for s_ in (-1, 1):
    p = HERO + hd * 2.5 + side * (s_ * 0.48) + Vector((0, 0, 0.63))
    L(f"Accent_Car01_Headlight_{'L' if s_ < 0 else 'R'}", 'SPOT', p, 1500, (0.85, 0.92, 1.0), LT,
      target=p + hd * 10.0 - Vector((0, 0, 2.2)), size=0.05, spot=32, blend=0.35)
L("Accent_Car01_Thrusters", 'POINT', HERO + Vector((0, 0, 0.1)), 150, (0.25, 0.65, 1.0), LT, size=0.9, glossy=False)
L("Accent_Car02_Tail", 'POINT', Vector((-3.6, 76.0, 15.5)) - car_dir(92.0) * 2.7 + Vector((0, 0, 0.7)), 150, (1.0, 0.05, 0.05), LT, size=0.4)
p3 = Vector((7.0, 112.0, 24.0)) + car_dir(-100.0) * 2.6 + Vector((0, 0, 0.6))
L("Accent_Car03_Headlight", 'SPOT', p3, 2500, (0.85, 0.92, 1.0), LT, target=p3 + car_dir(-100.0) * 10 - Vector((0, 0, 1.5)),
  size=0.1, spot=30, blend=0.4)
for lo in [o for o in LT.objects if o.type == 'LIGHT' and o.name.startswith("Accent_")]:
    lo.visible_transmission = False     # 隐藏补光不透过雨丝/玻璃显形（雨丝只折射霓虹等发光网格）
# ---------------------------------------------------------------- 硬表面收尾：倒角硬化法线（边缘捕捉霓虹高光）/ 行人细分
HARD = ("Lamp", "Vending", "TrashBins", "Stall", "Railing", "Manholes", "Bollards", "SkyBridge", "AdScreen", "Projector",
        "Pedestal", "CrossBox", "_Frame", "_Detail")
for o in list(FG.objects) + list(MG.objects) + list(BG.objects):
    if o.type != 'MESH' or o.get("sk_noexport") or len(o.modifiers):
        continue
    nm = o.name
    if "Bldg" in nm or "Block_Far" in nm:
        sk.hard(o, 0.03, 2, 40)
    elif "Pedestrian" in nm:
        sk.mod_subsurf(o, 1)
    elif any(k in nm for k in HARD) or (nm.startswith("NEON_") and o.data.materials[0] == M["sign_body"]):
        sk.hard(o, 0.012, 2, 50)

# ---------------------------------------------------------------- 渲染设置 / 合成 / 收尾
sk.compositor(glare=0.5, threshold=0.9, size=0.6, dispersion=0.005, vignette=0.25)
sk.setup_render(2048, 256, exposure=0.0)
bpy.context.scene.render.use_persistent_data = False
cy = bpy.context.scene.cycles
cy.volume_step_rate, cy.volume_max_steps, cy.volume_bounces = 2.0, 256, 1
cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces = 10, 3, 4, 6
cy.transparent_max_bounces = 32
cy.use_light_tree = True
objs = [o for o in sc.objects if o.type == 'MESH']
meshes = [o for o in objs if not o.get("sk_noexport")]
names = lambda c: sorted(o.name for o in c.objects if o.type == 'MESH' and not o.get("sk_noexport"))
lights = [o for o in sc.objects if o.type == 'LIGHT']
acc = [o for o in lights if o.name.startswith("Accent_")]
extra = {
    "scene_objects": {"meshes": len(meshes), "lights": len(lights), "foreground": names(FG), "midground": names(MG),
                      "background": names(BG), "fx_noexport": sorted(o.name for o in objs if o.get("sk_noexport"))},
    "lighting": {"key": "Key_MoonSky：冷蓝月光/天光平行光 0.12 W/m²（12° 软阴影）+ 城市夜空世界（地平线光污染、低云被城市灯光照亮）",
                 "rim": "4 盏面光背光（洋红左人行道、青右人行道、青斑马线、洋红打主角飞行车），对相机/反射不可见，只勾轮廓",
                 "accents": {"count": len(acc), "spot_streetlamps": 4, "point_signs_holo_lanterns_stall": len(SIGN_L),
                             "area_shopfronts_vending": len(SHOPS) + 1, "car_headlights_tail_thrusters": 5,
                             "emissive_meshes": "霓虹灯管/发光字/全息/LED 屏/窗户/路灯头/车灯/航空障碍灯/灯笼"}},
    "atmosphere": {"rain": f"FG_Rain_Streaks：{len(rain.data.polygons)} 根朝向相机的细长四边形（0.35–0.85 m 拖影，UV 两端渐隐，"
                           "Mix(Transparent, 透射水体 IOR1.33) 被霓虹照亮；不投影、对漫反射/体积不可见）；"
                           "路面积水用 Voronoi 随机相位同心环做雨滴涟漪法线（仅清漆水层）",
                   "fog": "VOL_StreetFog（80×476×14.5 m，密度 0.005，各向异性 0.45）+ VOL_CityHaze（360×566×300 m，0.003）："
                          "均匀体积（homogeneous，解析采样无步进），霓虹在雾中形成光晕，远景摩天楼渐隐",
                   "steam": "5 个有界蒸汽体积（密度 6）（3 个井盖、巷口排气、夜宵摊汤锅）：Generated 坐标羽流 × 竖向拉伸噪声 × 高度衰减，"
                            "step_rate 0.25；scene volume_step_rate 2 / max_steps 256 / volume_bounces 1",
                   "world": "City_NightSky：程序化夜空渐变 + 投影噪声云层（无整体世界体积）"},
    "procedural_textures": ["立面：box 投影窗格随机亮灭/冷暖色/百叶条纹/楼层成片亮灯 + 楼板分缝 + 竖向雨水流痕",
                            "湿沥青：骨料白噪声 + Voronoi 裂缝 + 噪声积水遮罩（清漆层粗糙度 0.012）+ 雨滴涟漪法线",
                            "人行道方砖：砖缝/单砖色差/污渍/积水涟漪", "路面漆：噪声剥落磨损",
                            "SK_HullPBR（车漆/金属/路缘/招牌箱体）：面板接缝/边缘磨损/污渍/划痕",
                            "锈蚀金属：三色锈斑 + 水渍流痕 + 细划痕（空调外机、立管、垃圾桶、井盖）",
                            "霓虹：分段随机坏灯 + 亮度起伏", "全息：扫描线 + 噪声闪烁条带 + 故障亮线 + 徽标/文字条图案",
                            "LED 屏：像素点阵 + 噪声色块 + 文字条", "店面：室内渐变 + 货架条纹", "蒸汽：噪声羽流"],
    "cameras": {"preview": "24 mm f/2.8 低机位街道全景：前景积水倒影与斑马线、中景行人/招牌/主角飞行车（对焦）、背景天桥/全息地球/摩天楼渐隐于雾",
                "detail_01": "60 mm f/1.8「雨巷拉面」竖向灯箱招牌雨中特写，背景全息广告牌/旅馆招牌焦外",
                "detail_02": "55 mm f/2.0 主角飞行车 KX-27 车头 3/4 特写（前灯光束穿雨雾），背景洋红招牌焦外"},
}
sk.finish(HERE, "city_night.blend", {"preview": cam0, "detail_01": cam1, "detail_02": cam2}, glb_faces=350000, extra=extra)

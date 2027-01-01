# spacekit — claude建模 共享建模工具包

Blender 4.5.9（`E:\Blender\blender.exe`），Cycles + OptiX（RTX 5060 Laptop 8GB）。
所有 `build_xxx.py` 通过下面两行引入工具包（路径相对脚本自身，可复现）：

```python
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_shared"))
import spacekit as sk
```

运行：`E:\Blender\blender.exe -b --factory-startup -P build_xxx.py -- [参数]`
- `--quick` 低清预览（768px / 32spp）输出到 `claude建模/_wip/<文件夹名>/`，不保存、不导出（迭代用）
- `--res N --samples N`、`--only preview|detail_01`、`--no-render`、`--no-export`
- 无参数 = 最终产出：保存 .blend → 2048² / 256spp 渲染 → model.glb → stats.json

首次使用 AO/Bevel 节点时 OptiX 会编译内核（约 2 分钟，只发生一次）。
渲染自动获取跨进程 GPU 锁 `_shared/.gpu_render.lock`，多个进程会排队，不要手动删除锁（除非确认无 blender 进程）。

## 标准脚本结构

```python
sc = sk.reset()                                   # 工厂设置空场景，不生成 .blend1
# 1. 材质（全部 Principled BSDF + 程序化节点）
hull = sk.hull("Hull_White", (0.62,0.62,0.6), panel=1.0, wear=0.35, grime=0.4, scratches=0.35)
# 2. 几何（bmesh / 车削 / 放样 / 预制件 + 修改器）
# 3. 环境、灯光、相机
sk.space_world(seed=2.0, sun_dir=(1,-0.6,0.35))   # 程序化 HDRI
sk.three_point(key_dir=(1,-0.6,0.35))             # 主光方向应与 HDRI 太阳一致
cam  = sk.camera("Cam_Preview", loc, target, lens=50, fstop=2.8, focus=point)
camd = sk.camera("Cam_Detail", loc2, target2, lens=85, fstop=1.8)
sk.compositor(glare=0.35)                         # Bloom + 色散 + 暗角
sk.setup_render(2048, 256)                        # Cycles GPU, 固定 256spp, OIDN, AgX Medium High Contrast
sk.finish(OUT_DIR, "xxx.blend", {"preview": cam, "detail_01": camd})
```

`finish()` 打印 `MODEL FACES`（评估后网格面数，排除 `BG_` 前缀对象），低于 30 万会打印 WARNING。
glb 导出：细分级别 −1，超过 25 万面时自动 Decimate；程序化材质导出为同色 PBR 常量。

## 材质（spacekit.materials / materials2 / mat_hull）
- `hull(name, base, tint, edge, grime_col, metal, rough, panel, seam, var, wear, grime, scratches, bump, seed, coat, emit, estr, aniso)`
  节点组 `SK_HullPBR`：3D 网格面板接缝（任意曲面连续）+ 子面板 + 分块色差 + Bevel 边缘磨损露金属 + AO 污渍 + 流痕 + 双向划痕 + Bump 法线。
  `panel`=面板尺寸(米)，`seam`=接缝宽(米)。纹理基于 Object 坐标 → 物体缩放请应用或通过顶点建模。
- `simple(name, base, metal, rough, var, scale, bump, coat, **principled_inputs)` 带微观粗糙度/凹凸的基础材质
- `emission(name, color, strength)`、`glass(name, tint, rough, ior)`
- `mli_foil(name, color, rough, scale, crinkle, tape)` 多层隔热膜褶皱箔（金/银/琥珀）
- `solar_cells(name, cell, gap, base, line, film)` 电池片网格 + 汇流条 + 薄膜干涉 + 清漆（平面投影 box_uv）
- `window(name, glow, strength, lit, cell)` 舷窗：深色反射玻璃 + 随机内部暖光
- `nozzle(name, axis, t0, t1, tubes, base, heat)` 喷管热回火色 + 再生冷却管凹凸；`engine_glow(...)` 内壁炽热发光
- `rock(name, base, alt, rough, scale, metal_flecks, seed)` 岩石/小行星
- 底层：`spacekit.nodes.NB` 节点构建器（new/math/vmath/maprange/mix/mixf/noise/voronoi/white/ramp/sep/comb），`auto_layout(nt)`
- 每个材质存有 `sk_base/sk_metal/sk_rough` 自定义属性供 glb 导出；自写材质请调用 `spacekit.materials._meta(m, base, metal, rough)`

## 几何（spacekit.geo / parts）
- `obj_from_bm(name, bm, mats, col, smooth, sharp)`；`bm_cyl(bm,p0,p1,r,segs,r2,cap,mi)`、`bm_box(bm,center,size,rot3x3,mi)`、`bm_sphere`、`bm_lathe(bm, [(r,z[,mi])], segs, M)`
- `lathe(name, profile, segs, mats, M)` 车削；`loft(name, [(t,[(a,b)...])], mats, axis)` 放样；`chamfer_rect(w,h,c,n)` 倒角矩形截面
- 修改器：`hard(o, w, seg, angle, sub)`（Bevel 硬化法线 → 可选细分 → WeightedNormal）、`mod_subsurf`、`mod_bevel`、`mod_solidify`
- 预制件（局部坐标建模，`M` 为 4x4 世界矩阵，物体坐标纹理随物体旋转）：
  `truss`、`ring_pts`/`line_pts` + `rivets(name, [(pos,normal)], r, h, mat)`、`bell_nozzle(name, rt, re, L, mats=[外壁,内壁])`（局部 -Z 喷出）、
  `dish(name, R, f, mats=[反射面,支架], M)`（开口 +Z）、`solar_wing(name, n, pw, pl, mats=[电池,边框])`（+X 展开）、
  `radiator(name, L, W, ribs, mats)`、`text_decal(name, text, size, mat, M, extrude, font)`（字体→网格贴花，局部 XY，+Z 朝外）
- `sk.mat_frame(p0, p1)` → (从 p0 指向 p1 的 4x4 矩阵, 长度)

## 环境/灯光/相机（spacekit.world / view）
- `space_world(seed, sun_dir, sun_color, sun_glow, stars, nebula=(c1,c2,c3), nebula_strength, band_normal, ambient, ambient_strength, shine_dir, shine_color, shine_strength)`
  相机光线看到星空/星云/银河带/太阳；其他光线看到平滑环境光（含行星反照 `shine_*`）。
- `three_point(key_dir, key, rim_dir, rim, fill_dir, fill, ...)` 三盏平行光（与尺度无关）；`sun(...)`、`area(...)` 用于特写补光
- `camera(name, loc, target, lens, fstop, focus, sensor, blades, clip, shift)` 自动对准 + 对焦空物体 + 景深

## 质量硬标准（每个模型）
1. 细分/多级精度修改器，评估后模型面数 ≥ 30 万（.blend 保留高模，glb 可减面）
2. PBR：Principled + 程序化（噪声/划痕/污渍/边缘磨损/面板接缝），金属度/粗糙度/法线完整
3. 硬表面细节：面板线、铆钉、喷口、天线、散热片、舷窗、标识贴花
4. 结构比例合理，参考 NASA / SpaceX / 星际穿越 风格的真实工程逻辑
5. Cycles，三点光 + 程序化 HDRI，AgX，景深；preview.png 与 detail_01.png 均 2048²、256spp

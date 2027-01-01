# 04_量子超算核心舱（Quantum Supercomputing Core Pod）

基于 **Blender 4.5.9 LTS** 全程序化硬表面精密建模与 **Cycles OptiX GPU 真 4K（`3840 × 2160`，288 Samples，AgX Medium High Contrast）** 光学渲染交付的超大型地下百级洁净室量子—经典混合超算核心舱工程。

---

## 一、目录结构与交付清单

```text
04_量子超算核心舱/
├── README.md                                          # 场景架构、光学参数与复现指南
├── 中间产物/                                           # 模块化全程序化 Python 建模与渲染管线
│   ├── build_scene.py                                 # 主场景编排、洁净室布光、三机位景深与渲染入口
│   ├── quantum_core.py                                # 6级24K镀金稀释制冷机、396路微波同轴波导簇与底端蓝宝石QPU
│   ├── vault_hall.py                                  # 三层环形90台液冷超算机柜、激光光学干涉平台、玻璃廊桥与六轴机械臂
│   ├── tech_mats.py                                   # 15组全程序化PBR硬表面金属/420nm增透石英/二维离散Micro-LED材质库
│   ├── render_utils.py                                # Cycles 4K渲染配置、合成器锐化节点、跨进程GPU锁与图像QA统计
│   └── stats.json                                     # 最终几何面数统计与三视角 4K 渲染光学质量检验报告
└── 最终产物/                                           # 最终正式交付成品（仅保留4项核心交付物）
    ├── 量子超算核心舱.blend                              # 完整可编辑 Blender 4.5 工程文件（含材质、灯光、三机位与合成器）
    ├── 量子超算核心舱_全景_4K.png                        # 视角00：地下环形超算大厅与黄金稀释制冷核心全景（3840×2160）
    ├── 量子超算核心舱_特写01_黄金稀释制冷芯_4K.png         # 视角01：24K镀金冷盘、同轴U形热膨胀弯圈、SMA接头与底端蓝宝石QPU特写（3840×2160）
    └── 量子超算核心舱_特写02_环形算力矩阵_4K.png           # 视角02：前景马赫-曾德尔激光干涉平台、玻璃廊桥、六轴机械臂与三层LED算力矩阵（3840×2160）
```

---

## 二、核心几何指标与工程细节（`stats.json` 实测）

| 统计维度 | 实测数值 | 说明 |
| :--- | :--- | :--- |
| **有效三角面数（`effective_triangles`）** | **2,826,472** | 全硬表面倒角（Bevel）与高精度三维样条实体化网格 |
| **有效多边形面数（`effective_faces`）** | **927,740** | 全流形闭合硬表面网格 + `WeightedNormal` 法线加权 |
| **有效顶点数（`effective_vertices`）** | **1,448,622** | 零破面、零重叠非流形噪点 |
| **场景网格实例数（`mesh_instances`）** | **1,075** | 含冷盘紧固螺栓、SMA连接器、环形机柜与光学镜架 |
| **电影级物理光源（`lights`）** | **22** | 百级洁净室零全局雾霾（Zero Global Haze）高对比度布光 |

### 核心工业结构亮点
1. **中央 6 级 24K 镀金稀释制冷核心（`01_Quantum_Dilution_Core`）**
   - 完整构建 `300K Top Flange`、`50K Plate`、`4K Plate`、`Still (800mK)`、`Cold Plate (100mK)`、`Mixing Chamber (15mK)` 六级 CNC 减重槽穿孔无氧铜镀 24K 金冷盘，边缘装配双排 M8 镀金内六角法兰螺钉与六角车削黄铜支撑柱。
   - 级间排布 **10 组螺旋无氧紫铜毛细换热盘管**、**396 路带 S/U 形热应力释放弯圈的半刚性微波同轴波导线缆**（紫铜、镀银铜镍、深冷蓝 PTFE 三色分层）、数百颗 **24K 镀金六角 SMA/SMPM 射频接头**、三端口低温磁环行器/隔离器组与黑金散热片低温衰减器。
   - **底端 15mK 蓝宝石量子处理器（Sapphire QPU）展示总成**：由镀金冷指、32 端口径向 SMPM 分配环、160mm 水平主蓝宝石量子晶圆及 6 组外倾式蓝宝石光子—超导协同芯片卡组成，正面留有 112° 无遮挡超导磁屏蔽观察窗并耦合双路准直冰蓝激光束。
   - **半开放分段式 420nm 超增透（AR）真空石英防护罩**：正面检视扇区完全敞开，侧后弧形石英罩采用掠射角 Fresnel 增透膜着色技术，中心区域 99.8% 纯净无死白反光块，仅在圆柱轮廓边缘呈现精致蓝紫增透膜光学流光。
2. **地下三层环形超算大厅与精密光学/机器人系统（`02_Circular_Supercomputing_Vault`）**
   - **90 台高密度液冷超算机柜矩阵**：分三层环形廊道（`R = 14.35m / 15.10m / 15.85m`）向心阵列，每台机柜内置 16 层刀片节点、碳纤维斜纹隔板、紫铜快拆冷头、发光冰蓝冷却液观察立管，以及基于二维局部坐标与实例随机种子的 **4K 离散圆形针尖级 Micro-LED 状态灯阵**（冰青、电光蓝、冷白、琥珀四色独立闪烁）。
   - **4 座马赫-曾德尔（Mach-Zehnder）量子激光干涉光学平台**：配备 M6 不锈钢螺纹孔光学面包板、气浮隔振柱、双路镀金散热片可调谐激光源、电光相位调制器（EOM）、8 组带镀金千分尺调节螺杆的运动学反射镜架、4 颗内嵌 45° 二向色分光膜的 420nm 薄膜干涉立方棱镜及双级扩束发射望远镜。
   - **下沉式液氮冷阱基坑、6 座钢化玻璃辐射状巡检廊桥（桥下排布无氧铜母线排与光纤槽）与 3 台天轨伸缩式六轴碳纤维低温运维机械臂**。

---

## 三、三视角真 4K 渲染参数与光学 QA 指标

- **渲染引擎**：Cycles（NVIDIA OptiX GPU 硬件光追）+ OpenImageDenoise（GPU Accurate Prefilter）
- **输出规格**：`3840 × 2160`（16:9 真 4K UHD），`288 Samples`（Adaptive Threshold `0.010`），`Filter Size = 1.16 px`
- **色彩管理**：`AgX` / `AgX - Medium High Contrast`（`Exposure = -0.22`），合成器配置高阈值微辉光（`Threshold = 2.2`）与 `SHARPEN_DIAMOND` 钻石锐化，无色差或畸变重采样模糊。

| 成品文件名 | 镜头焦段 / 光圈 | 渲染耗时 | 平均亮度 (`mean_lum`) | 高光过曝率 (`clipped_white`) | 边缘锐度 (`edge_sharpness`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `量子超算核心舱_全景_4K.png` | `20.5mm` `f/11.0` | `191.9s` | `0.3908` | `0.65%` | `9.346` |
| `量子超算核心舱_特写01_黄金稀释制冷芯_4K.png` | `31.0mm` `f/8.0` | `206.9s` | `0.6174` | `1.79%` | `5.772` |
| `量子超算核心舱_特写02_环形算力矩阵_4K.png` | `24.5mm` `f/13.0` | `201.3s` | `0.4191` | `0.51%` | `7.790` |

---

## 四、一键复现构建与命令行参数

在 Windows PowerShell 5.1 下执行：

```powershell
# 1. 仅构建场景并核验几何面数（不占用 GPU 渲染）
$env:PYTHONDONTWRITEBYTECODE="1"; & "E:\Blender\blender.exe" -b -P "E:\Default_workingspace\Blender建模\04_量子超算核心舱\中间产物\build_scene.py" -- --no-render

# 2. 快速输出 1280x720 (48 samples) 预览图至指定目录
$env:PYTHONDONTWRITEBYTECODE="1"; & "E:\Blender\blender.exe" -b -P "E:\Default_workingspace\Blender建模\04_量子超算核心舱\中间产物\build_scene.py" -- --quick --out-dir "输出预览目录路径"

# 3. 正式构建保存 .blend 并渲染全套 3 张 3840x2160 (288 samples) 真 4K 成品图与 stats.json
$env:PYTHONDONTWRITEBYTECODE="1"; & "E:\Blender\blender.exe" -b -P "E:\Default_workingspace\Blender建模\04_量子超算核心舱\中间产物\build_scene.py"
```

# AI Procedural Blender 3D Showcase — Gemini Carbon vs. Claude Opus 5.5

本仓库完整收录并展示由两大 AI 模型通过 **Blender 4.5.9 LTS + Python 程序化建模 + Cycles OptiX GPU 渲染** 独立创作的 10 套高精度三维场景作品（包含全部可复现源码、`.blend` 工程文件、渲染成图与统计数据）：

- **[`gemini-carbon/`](./gemini-carbon/)**：由 **Gemini Carbon** 创作的 **5 套真 4K（`3840 × 2160` UHD）风景与硬核科技巨构场景**（合计 **2,962.7 万有效三角面**，15 张 4K 超清成品图）。
- **[`claude-opus-5.5/`](./claude-opus-5.5/)**：由 **Claude Opus 5.5** 创作的 **5 套 `2048 × 2048` 科幻与未来城市场景**（合计 **511.9 万三角面**，15 张 2K 渲染图及 5 份 `.glb` 模型）。

> **统一运行环境**：Blender 4.5.9 LTS · Cycles GPU（NVIDIA GeForce RTX 5060 Laptop GPU, OptiX + OpenImageDenoise）· AgX 电影级色彩管理。

---

## 一、双模型作品总览对比

| 维度 | Gemini Carbon ([`gemini-carbon/`](./gemini-carbon/)) | Claude Opus 5.5 ([`claude-opus-5.5/`](./claude-opus-5.5/)) |
| :--- | :--- | :--- |
| **作品题材** | 3 套东方/自然风景 + 2 套硬核科技巨构 | 4 套深空航天科幻 + 1 套赛博未来城市夜景 |
| **场景数量** | 5 个完整场景（每场景 3 机位） | 5 个完整场景（每场景 3 机位） |
| **渲染分辨率** | **3840 × 2160（原生 16:9 4K UHD，829 万像素）** | 2048 × 2048（1:1 2K 方图，419 万像素） |
| **采样规格** | 256–288 samples（自适应采样 + 锐利像素滤波） | 256 samples（固定采样） |
| **总有效三角面** | **29,627,176（约 2,962.7 万三角面）** | 5,119,000+（约 511.9 万三角面） |
| **交付资产** | 模块化 Python 脚本 + 高模 `.blend` + 15 张 4K PNG + `stats.json` | 模块化 Python 脚本 + `spacekit` + `.blend` + `.glb` + 15 张 2K PNG + `stats.json` |

---

## 二、Gemini Carbon 作品集（[`gemini-carbon/`](./gemini-carbon/)）

全部场景均由 **Gemini Carbon** 并行调度 5 个专属建模子代理完成程序化建模、预览看图精修与真 4K（`3840 × 2160`）Cycles OptiX 终渲。详细参数见 [gemini-carbon/README.md](./gemini-carbon/README.md)。

| 场景名称 | 类型 | 有效三角面数 | 实例数 | 全景 4K 预览 |
| :--- | :---: | ---: | ---: | :---: |
| [**01_江南烟雨古镇**](./gemini-carbon/01_江南烟雨古镇/README.md)<br/>单孔石拱桥·实例化小青瓦马头墙·乌篷船·暮雨灯火倒影 | 人文风景 | **7,144,590** | 3,419 | ![01_江南烟雨古镇](gemini-carbon/01_%E6%B1%9F%E5%8D%97%E7%83%9F%E9%9B%A8%E5%8F%A4%E9%95%87/%E6%9C%80%E7%BB%88%E4%BA%A7%E7%89%A9/%E6%B1%9F%E5%8D%97%E7%83%9F%E9%9B%A8%E5%8F%A4%E9%95%87_%E5%85%A8%E6%99%AF_4K.png) |
| [**02_雪山冰川圣湖**](./gemini-carbon/02_雪山冰川圣湖/README.md)<br/>侵蚀刀锋雪峰·日照金山·翡翠冰川湖·850棵积雪云杉林·原木船屋 | 自然风景 | **10,556,000** | 1,481 | ![02_雪山冰川圣湖](gemini-carbon/02_%E9%9B%AA%E5%B1%B1%E5%86%B0%E5%B7%9D%E5%9C%A3%E6%B9%96/%E6%9C%80%E7%BB%88%E4%BA%A7%E7%89%A9/%E9%9B%AA%E5%B1%B1%E5%86%B0%E5%B7%9D%E5%9C%A3%E6%B9%96_%E5%85%A8%E6%99%AF_4K.png) |
| [**03_丹枫溪谷飞瀑**](./gemini-carbon/03_丹枫溪谷飞瀑/README.md)<br/>柱状玄武岩青苔绝壁·三级叠水飞瀑·悬崖六角重檐古亭·逆光红枫 | 自然人文 | **6,105,786** | 4,783 | ![03_丹枫溪谷飞瀑](gemini-carbon/03_%E4%B8%B9%E6%9E%AB%E6%BA%AA%E8%B0%B7%E9%A3%9E%E7%80%91/%E6%9C%80%E7%BB%88%E4%BA%A7%E7%89%A9/%E4%B8%B9%E6%9E%AB%E6%BA%AA%E8%B0%B7%E9%A3%9E%E7%80%91_%E5%85%A8%E6%99%AF_4K.png) |
| [**04_量子超算核心舱**](./gemini-carbon/04_量子超算核心舱/README.md)<br/>6层24K镀金稀释制冷芯·同轴波导线簇·激光干涉台·90台液冷机柜 | 前沿科技 | **2,826,472** | 1,075 | ![04_量子超算核心舱](gemini-carbon/04_%E9%87%8F%E5%AD%90%E8%B6%85%E7%AE%97%E6%A0%B8%E5%BF%83%E8%88%B1/%E6%9C%80%E7%BB%88%E4%BA%A7%E7%89%A9/%E9%87%8F%E5%AD%90%E8%B6%85%E7%AE%97%E6%A0%B8%E5%BF%83%E8%88%B1_%E5%85%A8%E6%99%AF_4K.png) |
| [**05_深空星环船坞**](./gemini-carbon/05_深空星环船坞/README.md)<br/>148m聚变巡洋舰「昆仑号」·八角龙门船坞·196m离心星环·地球晨昏线 | 航天巨构 | **2,994,328** | 868 | ![05_深空星环船坞](gemini-carbon/05_%E6%B7%B1%E7%A9%BA%E6%98%9F%E7%8E%AF%E8%88%B9%E5%9D%9E/%E6%9C%80%E7%BB%88%E4%BA%A7%E7%89%A9/%E6%B7%B1%E7%A9%BA%E6%98%9F%E7%8E%AF%E8%88%B9%E5%9D%9E_%E5%85%A8%E6%99%AF_4K.png) |

<details>
<summary>点击展开查看 Gemini Carbon 10 张 4K 特写镜头画廊</summary>

| 场景 | 特写 01（4K） | 特写 02（4K） |
| :--- | :---: | :---: |
| **01_江南烟雨古镇** | ![石桥乌篷](gemini-carbon/01_%E6%B1%9F%E5%8D%97%E7%83%9F%E9%9B%A8%E5%8F%A4%E9%95%87/%E6%9C%80%E7%BB%88%E4%BA%A7%E7%89%A9/%E6%B1%9F%E5%8D%97%E7%83%9F%E9%9B%A8%E5%8F%A4%E9%95%87_%E7%89%B9%E5%86%9901_%E7%9F%B3%E6%A1%A5%E4%B9%8C%E7%AF%B7_4K.png) | ![临水楼阁](gemini-carbon/01_%E6%B1%9F%E5%8D%97%E7%83%9F%E9%9B%A8%E5%8F%A4%E9%95%87/%E6%9C%80%E7%BB%88%E4%BA%A7%E7%89%A9/%E6%B1%9F%E5%8D%97%E7%83%9F%E9%9B%A8%E5%8F%A4%E9%95%87_%E7%89%B9%E5%86%9902_%E4%B8%B4%E6%B0%B4%E6%A5%BC%E9%98%81_4K.png) |
| **02_雪山冰川圣湖** | ![木屋栈桥](gemini-carbon/02_%E9%9B%AA%E5%B1%B1%E5%86%B0%E5%B7%9D%E5%9C%A3%E6%B9%96/%E6%9C%80%E7%BB%88%E4%BA%A7%E7%89%A9/%E9%9B%AA%E5%B1%B1%E5%86%B0%E5%B7%9D%E5%9C%A3%E6%B9%96_%E7%89%B9%E5%86%9901_%E6%9C%A8%E5%B1%8B%E6%A0%88%E6%A1%A5_4K.png) | ![日照金山](gemini-carbon/02_%E9%9B%AA%E5%B1%B1%E5%86%B0%E5%B7%9D%E5%9C%A3%E6%B9%96/%E6%9C%80%E7%BB%88%E4%BA%A7%E7%89%A9/%E9%9B%AA%E5%B1%B1%E5%86%B0%E5%B7%9D%E5%9C%A3%E6%B9%96_%E7%89%B9%E5%86%9902_%E6%97%A5%E7%85%A7%E9%87%91%E5%B1%B1_4K.png) |
| **03_丹枫溪谷飞瀑** | ![飞檐古亭](gemini-carbon/03_%E4%B8%B9%E6%9E%AB%E6%BA%AA%E8%B0%B7%E9%A3%9E%E7%80%91/%E6%9C%80%E7%BB%88%E4%BA%A7%E7%89%A9/%E4%B8%B9%E6%9E%AB%E6%BA%AA%E8%B0%B7%E9%A3%9E%E7%80%91_%E7%89%B9%E5%86%9901_%E9%A3%9E%E6%AA%90%E5%8F%A4%E4%BA%AD_4K.png) | ![叠水红叶](gemini-carbon/03_%E4%B8%B9%E6%9E%AB%E6%BA%AA%E8%B0%B7%E9%A3%9E%E7%80%91/%E6%9C%80%E7%BB%88%E4%BA%A7%E7%89%A9/%E4%B8%B9%E6%9E%AB%E6%BA%AA%E8%B0%B7%E9%A3%9E%E7%80%91_%E7%89%B9%E5%86%9902_%E5%8F%A0%E6%B0%B4%E7%BA%A2%E5%8F%B6_4K.png) |
| **04_量子超算核心舱** | ![黄金稀释制冷芯](gemini-carbon/04_%E9%87%8F%E5%AD%90%E8%B6%85%E7%AE%97%E6%A0%B8%E5%BF%83%E8%88%B1/%E6%9C%80%E7%BB%88%E4%BA%A7%E7%89%A9/%E9%87%8F%E5%AD%90%E8%B6%85%E7%AE%97%E6%A0%B8%E5%BF%83%E8%88%B1_%E7%89%B9%E5%86%9901_%E9%BB%84%E9%87%91%E7%A8%80%E9%87%8A%E5%88%B6%E5%86%B7%E8%8A%AF_4K.png) | ![环形算力矩阵](gemini-carbon/04_%E9%87%8F%E5%AD%90%E8%B6%85%E7%AE%97%E6%A0%B8%E5%BF%83%E8%88%B1/%E6%9C%80%E7%BB%88%E4%BA%A7%E7%89%A9/%E9%87%8F%E5%AD%90%E8%B6%85%E7%AE%97%E6%A0%B8%E5%BF%83%E8%88%B1_%E7%89%B9%E5%86%9902_%E7%8E%AF%E5%BD%A2%E7%AE%97%E5%8A%9B%E7%9F%A9%E9%98%B5_4K.png) |
| **05_深空星环船坞** | ![巡洋舰舰桥与机械臂](gemini-carbon/05_%E6%B7%B1%E7%A9%BA%E6%98%9F%E7%8E%AF%E8%88%B9%E5%9D%9E/%E6%9C%80%E7%BB%88%E4%BA%A7%E7%89%A9/%E6%B7%B1%E7%A9%BA%E6%98%9F%E7%8E%AF%E8%88%B9%E5%9D%9E_%E7%89%B9%E5%86%9901_%E5%B7%A1%E6%B4%8B%E8%88%B0%E8%88%B0%E6%A1%A5%E4%B8%8E%E6%9C%BA%E6%A2%B0%E8%87%82_4K.png) | ![聚变推进阵列](gemini-carbon/05_%E6%B7%B1%E7%A9%BA%E6%98%9F%E7%8E%AF%E8%88%B9%E5%9D%9E/%E6%9C%80%E7%BB%88%E4%BA%A7%E7%89%A9/%E6%B7%B1%E7%A9%BA%E6%98%9F%E7%8E%AF%E8%88%B9%E5%9D%9E_%E7%89%B9%E5%86%9902_%E8%81%9A%E5%8F%98%E6%8E%A8%E8%BF%9B%E9%98%B5%E5%88%97_4K.png) |

</details>

---

## 三、Claude Opus 5.5 作品集（[`claude-opus-5.5/`](./claude-opus-5.5/)）

全部场景均由 **Claude Opus 5.5** 基于共享工具包 [`_shared/spacekit`](./claude-opus-5.5/_shared/README.md) 创作完成，包含 `.blend`、`.glb`、可复现脚本与 `2048 × 2048` Cycles OptiX 渲染成图。详细记录见 [claude-opus-5.5/PROGRESS.md](./claude-opus-5.5/PROGRESS.md)。

| 场景名称 | 主题 | 模型面数 / 三角面 | 网格物体 | 主视角 2K 预览 |
| :--- | :--- | ---: | ---: | :---: |
| [**01_太空飞船**](./claude-opus-5.5/01_太空飞船/) | ISV-07 ARGONAUT 核热推进深空运输船 | 857,162 / 1,635,204 | 65 | ![01_太空飞船](claude-opus-5.5/01_%E5%A4%AA%E7%A9%BA%E9%A3%9E%E8%88%B9/preview.png) |
| [**02_行星系统**](./claude-opus-5.5/02_行星系统/) | 气态巨行星星环、冰卫星/火山卫星与深空探测器 | 1,250,022 / 1,673,068 | 43 | ![02_行星系统](claude-opus-5.5/02_%E8%A1%8C%E6%98%9F%E7%B3%BB%E7%BB%9F/preview.png) |
| [**03_轨道基地**](./claude-opus-5.5/03_轨道基地/) | TERNWELL OSP-2 近地轨道航天维修平台与货运船 | 329,302 / 603,588 | 90 | ![03_轨道基地](claude-opus-5.5/03_%E8%BD%A8%E9%81%93%E5%9F%BA%E5%9C%B0/preview.png) |
| [**04_小行星采矿场**](./claude-opus-5.5/04_小行星采矿场/) | HALDIS 小行星激光钻探采矿场与工程拖船 | 398,022 / 562,316 | 81 | ![04_小行星采矿场](claude-opus-5.5/04_%E5%B0%8F%E8%A1%8C%E6%98%9F%E9%87%87%E7%9F%BF%E5%9C%BA/preview.png) |
| [**05_未来城市夜景**](./claude-opus-5.5/05_未来城市夜景/) | 雨夜赛博霓虹街区、飞行车与全息天桥 | 325,592 / 648,402 | 92 | ![05_未来城市夜景](claude-opus-5.5/05_%E6%9C%AA%E6%9D%A5%E5%9F%8E%E5%B8%82%E5%A4%9C%E6%99%AF/preview.png) |

<details>
<summary>点击展开查看 Claude Opus 5.5 10 张 2K 细节特写画廊</summary>

| 场景 | Detail 01（2K） | Detail 02（2K） |
| :--- | :---: | :---: |
| **01_太空飞船** | ![d01](claude-opus-5.5/01_%E5%A4%AA%E7%A9%BA%E9%A3%9E%E8%88%B9/detail_01.png) | ![d02](claude-opus-5.5/01_%E5%A4%AA%E7%A9%BA%E9%A3%9E%E8%88%B9/detail_02.png) |
| **02_行星系统** | ![d01](claude-opus-5.5/02_%E8%A1%8C%E6%98%9F%E7%B3%BB%E7%BB%9F/detail_01.png) | ![d02](claude-opus-5.5/02_%E8%A1%8C%E6%98%9F%E7%B3%BB%E7%BB%9F/detail_02.png) |
| **03_轨道基地** | ![d01](claude-opus-5.5/03_%E8%BD%A8%E9%81%93%E5%9F%BA%E5%9C%B0/detail_01.png) | ![d02](claude-opus-5.5/03_%E8%BD%A8%E9%81%93%E5%9F%BA%E5%9C%B0/detail_02.png) |
| **04_小行星采矿场** | ![d01](claude-opus-5.5/04_%E5%B0%8F%E8%A1%8C%E6%98%9F%E9%87%87%E7%9F%BF%E5%9C%BA/detail_01.png) | ![d02](claude-opus-5.5/04_%E5%B0%8F%E8%A1%8C%E6%98%9F%E9%87%87%E7%9F%BF%E5%9C%BA/detail_02.png) |
| **05_未来城市夜景** | ![d01](claude-opus-5.5/05_%E6%9C%AA%E6%9D%A5%E5%9F%8E%E5%B8%82%E5%A4%9C%E6%99%AF/detail_01.png) | ![d02](claude-opus-5.5/05_%E6%9C%AA%E6%9D%A5%E5%9F%8E%E5%B8%82%E5%A4%9C%E6%99%AF/detail_02.png) |

</details>

---

## 四、目录结构与复现运行

```text
ai-blender-3d-showcase/
├── README.md                      # 仓库主展示页与双模型参数对比（本文件）
├── gemini-carbon/                 # Gemini Carbon 作品集（5 套 4K 场景）
│   ├── README.md
│   ├── 01_江南烟雨古镇/
│   ├── 02_雪山冰川圣湖/
│   ├── 03_丹枫溪谷飞瀑/
│   ├── 04_量子超算核心舱/
│   └── 05_深空星环船坞/
└── claude-opus-5.5/               # Claude Opus 5.5 作品集（5 套 2K 场景）
    ├── README.md
    ├── PROGRESS.md
    ├── _shared/spacekit/
    ├── 01_太空飞船/
    ├── 02_行星系统/
    ├── 03_轨道基地/
    ├── 04_小行星采矿场/
    └── 05_未来城市夜景/
```

### 本地复现任意场景（Blender 4.5+）

```powershell
# 运行 Gemini Carbon 任意 4K 场景（附加 -- --quick 可快速渲染 720p 预览）
blender -b --factory-startup -P "gemini-carbon/01_江南烟雨古镇/中间产物/build_scene.py"

# 运行 Claude Opus 5.5 任意场景
blender -b --factory-startup -P "claude-opus-5.5/01_太空飞船/build_spaceship.py"
```

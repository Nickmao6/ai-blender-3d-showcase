# -*- coding: utf-8 -*-
"""
Master Scene Builder & 4K Render Pipeline Entrypoint for:
01_江南烟雨古镇 (江南烟雨临水古镇·单孔石拱桥·白墙黛瓦马头墙·乌篷船·暮雨初霁灯火倒影)
"""
import os
import sys
import time
import bpy

WORK_DIR = os.path.dirname(os.path.abspath(__file__))
SCENE_ROOT = os.path.dirname(WORK_DIR)
FINAL_DIR = os.path.join(SCENE_ROOT, "最终产物")

if WORK_DIR not in sys.path:
    sys.path.insert(0, WORK_DIR)

import render_utils as ru
import scene_mats
import scene_bridge_canal
import scene_arch
import scene_props_env


def setup_cameras():
    """Configure the 3 required 4K architectural & landscape cameras with crisp DoF."""
    cameras = {}

    # 1. Panorama Hero Shot (江南烟雨古镇_全景_4K.png)
    # Low waterside angle near foreground bluestone dock (Y=-12.6), willow leaves gently framing top corners,
    # moored boat in foreground left, single-arch stone bridge & emerging Wupeng boat in midground,
    # lantern-lit waterside pavilions & reflections on both banks, hillside pagoda & misty hills in distance.
    cameras["江南烟雨古镇_全景_4K"] = ru.make_camera(
        name="Cam_01_Panorama_4K",
        loc=(-1.15, -12.60, 1.86),
        target=(0.15, 16.50, 2.95),
        lens=28.0,
        fstop=8.0,
        focus_point=(0.15, 14.80, 2.35),
    )

    # 2. Close-Up 01: Stone Arch Bridge & Wupeng Boat (江南烟雨古镇_特写01_石桥乌篷_4K.png)
    # Slightly elevated & pulled back so the ENTIRE Wupeng boat prow, hull waterline, caged brass bow wind-lantern,
    # and golden water reflection breathe comfortably in the lower-right foreground, framed against the clean radial
    # beveled arch voussoirs, projecting stone cornice & carved lotus balustrade posts!
    cameras["江南烟雨古镇_特写01_石桥乌篷_4K"] = ru.make_camera(
        name="Cam_02_BridgeBoat_4K",
        loc=(-3.35, 1.95, 1.86),
        target=(0.20, 13.60, 2.18),
        lens=29.5,
        fstop=5.6,
        focus_point=(0.45, 11.45, 0.85),
    )

    # 3. Close-Up 02: Waterside Pavilion, Meirenkao, Carved Windows & Clay Tiles (江南烟雨古镇_特写02_临水楼阁_4K.png)
    # Framed across the canal onto the 3-story Hero Left-Bank Pavilion (Y=4.6): wet arcade plinths & red silk palace
    # lanterns reflecting in water, cantilevered wooden Meirenkao railing, glowing Bubujin carved lattice windows,
    # projecting indigo tavern flag, thousands of 3D clay roof tiles, and dark-tile-capped stepped Matouqiang gable!
    cameras["江南烟雨古镇_特写02_临水楼阁_4K"] = ru.make_camera(
        name="Cam_03_WatersidePavilion_4K",
        loc=(3.55, -3.65, 2.38),
        target=(-6.65, 4.85, 4.45),
        lens=34.0,
        fstop=5.6,
        focus_point=(-6.55, 4.65, 4.25),
    )

    return cameras


def main():
    t_start = time.time()
    ru.reset_scene()

    # Configure ultra-sharp 4K Cycles OptiX & Crisp Compositor per specification
    ru.setup_4k_cycles(
        width=3840,
        height=2160,
        samples=256,
        adaptive_threshold=0.012,
        look="AgX - Medium High Contrast",
        exposure=0.08,
        max_bounces=10,
        volume_bounces=2,
        filter_size=1.20,
    )
    ru.setup_crisp_compositor(
        bloom_strength=0.12,
        bloom_threshold=1.9,
        sharpen=0.15,
        vignette=0.10,
    )

    print("[01_江南烟雨古镇] Building procedural PBR materials...", flush=True)
    mats = scene_mats.build_all_materials()

    print("[01_江南烟雨古镇] Building canal waterway, stone embankments & docks...", flush=True)
    scene_bridge_canal.build_canal_and_embankments(mats)

    print("[01_江南烟雨古镇] Building single-arch radial voussoir stone bridge...", flush=True)
    scene_bridge_canal.build_single_arch_stone_bridge(mats)

    print("[01_江南烟雨古镇] Building waterside pavilions & instanced 3D clay-tile roofs...", flush=True)
    scene_arch.build_jiangnan_buildings(mats)

    print("[01_江南烟雨古镇] Building Wupeng boats, weeping willows & waterside props...", flush=True)
    scene_props_env.build_boats_willows_and_props(mats)

    print("[01_江南烟雨古镇] Building horizon pagoda, mountains, Blue-Hour sky & distant mist...", flush=True)
    scene_props_env.build_horizon_sky_and_mist(mats)

    cameras = setup_cameras()
    build_sec = round(time.time() - t_start, 2)
    print(f"[01_江南烟雨古镇] Scene assembly completed in {build_sec}s.", flush=True)

    ru.run_pipeline(
        scene_title="01_江南烟雨古镇",
        final_dir=FINAL_DIR,
        work_dir=WORK_DIR,
        blend_filename="江南烟雨古镇.blend",
        cameras_dict=cameras,
        default_res=(3840, 2160),
        default_samples=256,
        extra_metadata={"scene_build_seconds": build_sec},
    )


if __name__ == "__main__":
    main()

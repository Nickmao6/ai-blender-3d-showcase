# -*- coding: utf-8 -*-
"""
4K Ultra-Crisp Cycles OptiX Render & Procedural Node Utilities (Blender 4.5 LTS)
Self-contained utility module for reproducible scene scripts.
"""
import bpy
import bmesh
import os
import sys
import time
import json
import math
import ctypes
from mathutils import Vector, Matrix, Euler

DEFAULT_LOCK_PATH = os.environ.get(
    "BLENDER_GPU_LOCK",
    os.path.join(os.environ.get("TEMP", "."), "agy_blender_4k_gpu.lock")
)


def parse_cli():
    """Parse CLI args after `--`:
    --quick           Render 1280x720 @ 48spp preview into --out-dir (or scratch)
    --no-render       Build scene & print stats + camera check only (no GPU needed)
    --only a,b        Render only selected camera keys
    --res WxH         Override resolution (e.g. 3840x2160)
    --samples N       Override sample count
    --out-dir PATH    Override output directory for quick previews
    """
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts = {
        "quick": "--quick" in argv,
        "render": "--no-render" not in argv,
        "only": None,
        "res": None,
        "samples": None,
        "out_dir": None,
    }
    for i, tok in enumerate(argv):
        if tok == "--only" and i + 1 < len(argv):
            opts["only"] = [x.strip() for x in argv[i + 1].split(",") if x.strip()]
        elif tok == "--res" and i + 1 < len(argv):
            parts = argv[i + 1].lower().split("x")
            opts["res"] = (int(parts[0]), int(parts[1])) if len(parts) == 2 else (int(parts[0]), int(parts[0]))
        elif tok == "--samples" and i + 1 < len(argv):
            opts["samples"] = int(argv[i + 1])
        elif tok == "--out-dir" and i + 1 < len(argv):
            opts["out_dir"] = argv[i + 1]
    return opts


def _pid_alive(pid):
    """Check if a Windows/POSIX process is still alive so crashed jobs never deadlock."""
    if pid <= 0:
        return False
    if os.name == "nt":
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        handle = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
        if not handle:
            return False
        exit_code = ctypes.c_ulong()
        ok = ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code))
        ctypes.windll.kernel32.CloseHandle(handle)
        return bool(ok and exit_code.value == STILL_ACTIVE)
    else:
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False


class GpuLock:
    """Cross-process GPU mutex with automatic dead-PID recovery."""

    def __init__(self, tag="render", lock_path=DEFAULT_LOCK_PATH, max_age=1800):
        self.tag = tag
        self.lock_path = lock_path
        self.max_age = max_age
        self.fd = None

    def __enter__(self):
        os.makedirs(os.path.dirname(os.path.abspath(self.lock_path)), exist_ok=True)
        t0 = time.time()
        last_log = -999
        while True:
            try:
                self.fd = os.open(self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                payload = json.dumps({"pid": os.getpid(), "tag": self.tag, "ts": time.time()})
                os.write(self.fd, payload.encode("utf-8"))
                return self
            except FileExistsError:
                stale = False
                try:
                    with open(self.lock_path, "r", encoding="utf-8") as f:
                        info = json.loads(f.read() or "{}")
                    pid = int(info.get("pid", -1))
                    ts = float(info.get("ts", 0))
                    if (pid > 0 and not _pid_alive(pid)) or (time.time() - ts > self.max_age):
                        stale = True
                except Exception:
                    try:
                        if time.time() - os.path.getmtime(self.lock_path) > 30:
                            stale = True
                    except OSError:
                        pass
                if stale:
                    try:
                        os.remove(self.lock_path)
                        print(f"[GpuLock] Cleared stale lock for {self.tag}", flush=True)
                        continue
                    except OSError:
                        pass
                elapsed = int(time.time() - t0)
                if elapsed - last_log >= 20:
                    last_log = elapsed
                    print(f"[GpuLock] {self.tag} waiting for GPU ({elapsed}s)...", flush=True)
                time.sleep(2.0)

    def __exit__(self, *args):
        try:
            if self.fd is not None:
                os.close(self.fd)
        except OSError:
            pass
        try:
            os.remove(self.lock_path)
        except OSError:
            pass


def reset_scene():
    """Reset Blender to a clean empty metric scene without .blend1 backups."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.frame_set(1)
    return sc


def enable_optix_gpu():
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for backend in ('OPTIX', 'CUDA'):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == backend]
            if gpus:
                for d in prefs.devices:
                    d.use = (d.type == backend)
                print(f"[RenderUtils] Enabled {backend}: {[d.name for d in gpus]}", flush=True)
                return backend
        except Exception as e:
            print(f"[RenderUtils] Backend {backend} failed: {e}", flush=True)
    return None


def setup_4k_cycles(
    width=3840,
    height=2160,
    samples=256,
    adaptive_threshold=0.012,
    look='AgX - Medium High Contrast',
    exposure=0.0,
    max_bounces=10,
    volume_bounces=1,
    filter_size=1.20,
):
    """Configure Cycles OptiX for ultra-sharp 4K UHD (3840x2160) output."""
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    backend = enable_optix_gpu()
    cy.device = 'GPU' if backend else 'CPU'
    cy.samples = samples
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = adaptive_threshold
    cy.adaptive_min_samples = min(64, max(16, samples // 4))
    cy.use_denoising = True
    cy.denoiser = 'OPENIMAGEDENOISE'
    try:
        cy.denoising_use_gpu = True
        cy.denoising_prefilter = 'ACCURATE'
    except Exception:
        pass

    cy.max_bounces = max_bounces
    cy.diffuse_bounces = 4
    cy.glossy_bounces = 6
    cy.transmission_bounces = 8
    cy.transparent_max_bounces = 16
    cy.volume_bounces = volume_bounces
    cy.volume_step_rate = 1.5
    cy.volume_max_steps = 192
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.blur_glossy = 0.35          # Crisp specular highlights (avoid soft mush)
    cy.sample_clamp_direct = 0.0
    cy.sample_clamp_indirect = 8.0

    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    sc.render.filter_size = filter_size   # 1.20px Blackman-Harris for crisp 4K micro-edges
    sc.render.dither_intensity = 1.0      # Zero 8-bit sky/water banding
    sc.render.film_transparent = False
    sc.render.use_persistent_data = False # Free VRAM cleanly between renders on 8GB GPU

    img = sc.render.image_settings
    img.file_format = 'PNG'
    img.color_mode = 'RGB'
    img.color_depth = '8'
    img.compression = 15

    sc.display_settings.display_device = 'sRGB'
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = look
    sc.view_settings.exposure = exposure
    return sc


def setup_crisp_compositor(bloom_strength=0.14, bloom_threshold=1.6, sharpen=0.14, vignette=0.10):
    """4K clarity compositor: controlled high-threshold Bloom + subtle Diamond Sharpen + light Vignette.
    NO Lensdist / chromatic aberration resampling (preserves 100% native 4K pixel sharpness!).
    """
    sc = bpy.context.scene
    sc.use_nodes = True
    nt = sc.node_tree
    nt.nodes.clear()
    links = nt.links

    rl = nt.nodes.new('CompositorNodeRLayers')
    cur = rl.outputs['Image']

    if bloom_strength > 0:
        gl = nt.nodes.new('CompositorNodeGlare')
        gl.glare_type = 'BLOOM'
        gl.quality = 'HIGH'
        for k, v in (('Threshold', bloom_threshold), ('Strength', bloom_strength), ('Size', 0.45), ('Smoothness', 0.2)):
            if k in gl.inputs:
                gl.inputs[k].default_value = v
        links.new(cur, gl.inputs['Image'])
        cur = gl.outputs['Image']

    if sharpen > 0:
        flt = nt.nodes.new('CompositorNodeFilter')
        flt.filter_type = 'SHARPEN_DIAMOND'
        flt.inputs['Fac'].default_value = sharpen
        links.new(cur, flt.inputs['Image'])
        cur = flt.outputs['Image']

    if vignette > 0:
        em = nt.nodes.new('CompositorNodeEllipseMask')
        if 'Size' in em.inputs:
            em.inputs['Size'].default_value = (0.98, 0.98)
        else:
            em.mask_width = em.mask_height = 0.98
        bl = nt.nodes.new('CompositorNodeBlur')
        bl.filter_type = 'GAUSS'
        if 'Size' in bl.inputs:
            bl.inputs['Size'].default_value = (600, 600)
        else:
            bl.size_x = bl.size_y = 600
        links.new(em.outputs['Mask'], bl.inputs['Image'])
        mr = nt.nodes.new('CompositorNodeMapRange')
        links.new(bl.outputs['Image'], mr.inputs['Value'])
        mr.inputs['To Min'].default_value = 1.0 - vignette
        mr.inputs['To Max'].default_value = 1.0
        mx = nt.nodes.new('CompositorNodeMixRGB')
        mx.blend_type = 'MULTIPLY'
        mx.inputs[0].default_value = 1.0
        links.new(cur, mx.inputs[1])
        links.new(mr.outputs[0], mx.inputs[2])
        cur = mx.outputs['Image']

    comp = nt.nodes.new('CompositorNodeComposite')
    links.new(cur, comp.inputs['Image'])
    return nt


def make_camera(name, loc, target, lens=35.0, fstop=8.0, focus_point=None, sensor=36.0, clip=(0.1, 50000.0), shift=(0.0, 0.0)):
    """Create perspective camera tracked to target with crisp architectural/landscape DoF."""
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.sensor_width = sensor
    cam_data.clip_start, cam_data.clip_end = clip
    cam_data.shift_x, cam_data.shift_y = shift

    cam_obj = bpy.data.objects.new(name, cam_data)
    sc = bpy.context.scene
    sc.collection.objects.link(cam_obj)
    cam_obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

    focus_empty = bpy.data.objects.new(name + "_Focus", None)
    focus_empty.empty_display_size = 0.25
    sc.collection.objects.link(focus_empty)
    focus_empty.location = Vector(focus_point if focus_point is not None else target)

    if fstop is not None and fstop > 0:
        cam_data.dof.use_dof = True
        cam_data.dof.focus_object = focus_empty
        cam_data.dof.aperture_fstop = fstop
        cam_data.dof.aperture_blades = 8
    return cam_obj


def evaluate_scene_stats():
    """Compute both unique mesh stats and instanced effective polygon counts."""
    dg = bpy.context.evaluated_depsgraph_get()
    inst_faces = inst_tris = inst_verts = inst_count = 0
    unique_meshes = set()
    unique_faces = 0
    for inst in dg.object_instances:
        ob = inst.object
        if ob.type != 'MESH':
            continue
        me = ob.data
        if me is None:
            continue
        f_cnt = len(me.polygons)
        v_cnt = len(me.vertices)
        me.calc_loop_triangles()
        t_cnt = len(me.loop_triangles)
        inst_faces += f_cnt
        inst_verts += v_cnt
        inst_tris += t_cnt
        inst_count += 1
        orig_key = ob.original.name
        if orig_key not in unique_meshes:
            unique_meshes.add(orig_key)
            unique_faces += f_cnt
    lights = sum(1 for o in bpy.context.scene.objects if o.type == 'LIGHT')
    cams = sum(1 for o in bpy.context.scene.objects if o.type == 'CAMERA')
    return {
        "effective_faces": inst_faces,
        "effective_triangles": inst_tris,
        "effective_vertices": inst_verts,
        "mesh_instances": inst_count,
        "unique_mesh_objects": len(unique_meshes),
        "unique_faces": unique_faces,
        "lights": lights,
        "cameras": cams,
    }


def analyze_rendered_png(filepath):
    """Load rendered PNG in Blender and compute luminance & saturation diagnostics to catch black/blown/washed-out frames."""
    import numpy as np
    img = bpy.data.images.load(filepath, check_existing=False)
    w, h = img.size
    arr = np.empty(w * h * img.channels, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    arr = arr.reshape((h, w, -1))[:, :, :3]
    lum = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
    # Note: img.pixels in float are linearized by Blender; convert approx sRGB for human-perceptual metrics
    srgb_lum = np.clip(lum, 0.0, 1.0) ** (1.0 / 2.2)
    # Local edge sharpness metric (mean gradient magnitude)
    gx = np.abs(np.diff(srgb_lum, axis=1)).mean()
    gy = np.abs(np.diff(srgb_lum, axis=0)).mean()
    return {
        "resolution": [int(w), int(h)],
        "mean_srgb_lum": round(float(srgb_lum.mean()), 4),
        "p05_srgb_lum": round(float(np.percentile(srgb_lum, 5)), 4),
        "p95_srgb_lum": round(float(np.percentile(srgb_lum, 95)), 4),
        "clipped_white_pct": round(float((srgb_lum > 0.985).mean() * 100.0), 2),
        "crushed_black_pct": round(float((srgb_lum < 0.015).mean() * 100.0), 2),
        "edge_sharpness": round(float((gx + gy) * 100.0), 3),
    }


def run_pipeline(
    scene_title,
    final_dir,
    work_dir,
    blend_filename,
    cameras_dict,
    default_res=(3840, 2160),
    default_samples=256,
    extra_metadata=None,
):
    """Standardized build -> save .blend -> GPU-locked render -> image QA -> stats.json pipeline."""
    opts = parse_cli()
    os.makedirs(final_dir, exist_ok=True)
    os.makedirs(work_dir, exist_ok=True)

    stats = evaluate_scene_stats()
    print(
        f"[{scene_title}] STATS: effective_faces={stats['effective_faces']:,}, "
        f"effective_tris={stats['effective_triangles']:,}, instances={stats['mesh_instances']:,}, "
        f"unique_objs={stats['unique_mesh_objects']}, lights={stats['lights']}",
        flush=True,
    )

    selected = {
        k: cam for k, cam in cameras_dict.items()
        if opts["only"] is None or k in opts["only"]
    }

    if not opts["render"]:
        print(f"[{scene_title}] --no-render complete.", flush=True)
        return stats

    sc = bpy.context.scene
    if opts["quick"]:
        q_out = opts["out_dir"] or os.path.join(work_dir, "_quick_preview")
        os.makedirs(q_out, exist_ok=True)
        w, h = opts["res"] or (1280, 720)
        s = opts["samples"] or 48
        sc.render.resolution_x, sc.render.resolution_y = w, h
        sc.cycles.samples = s
        qa = {}
        for key, cam in selected.items():
            out_path = os.path.join(q_out, f"{key}_quick.png")
            sc.camera = cam
            sc.render.filepath = out_path
            with GpuLock(f"{scene_title}:quick:{key}"):
                t0 = time.time()
                bpy.ops.render.render(write_still=True)
                dt = time.time() - t0
            metrics = analyze_rendered_png(out_path)
            qa[key] = {"seconds": round(dt, 1), **metrics}
            print(f"[{scene_title}] QUICK {key}: {dt:.1f}s | {metrics}", flush=True)
        return {"stats": stats, "quick_qa": qa}

    # Final 4K Delivery Run
    w, h = opts["res"] or default_res
    s = opts["samples"] or default_samples
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.cycles.samples = s

    # Set hero camera active before saving .blend
    first_cam = next(iter(cameras_dict.values()))
    sc.camera = first_cam
    blend_path = os.path.join(final_dir, blend_filename)
    bpy.ops.wm.save_as_mainfile(filepath=blend_path, compress=True)
    print(f"[{scene_title}] Saved project: {blend_path}", flush=True)

    stats_path = os.path.join(work_dir, "stats.json")
    prev_renders = {}
    if opts["only"] is not None and os.path.exists(stats_path):
        try:
            with open(stats_path, "r", encoding="utf-8") as f:
                prev_renders = json.load(f).get("renders", {})
        except Exception:
            prev_renders = {}

    renders_info = dict(prev_renders)
    for key, cam in selected.items():
        out_path = os.path.join(final_dir, f"{key}.png")
        sc.camera = cam
        sc.render.filepath = out_path
        with GpuLock(f"{scene_title}:4K:{key}"):
            t0 = time.time()
            bpy.ops.render.render(write_still=True)
            dt = time.time() - t0
        metrics = analyze_rendered_png(out_path)
        renders_info[key] = {"file": f"{key}.png", "seconds": round(dt, 1), **metrics}
        print(f"[{scene_title}] FINAL 4K {key}: {dt:.1f}s | {metrics}", flush=True)

    sc.camera = first_cam
    payload = {
        "scene_title": scene_title,
        "blender_version": bpy.app.version_string,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "engine": sc.render.engine,
        "device": sc.cycles.device,
        "resolution": [w, h],
        "samples": s,
        "adaptive_threshold": sc.cycles.adaptive_threshold,
        "view_transform": sc.view_settings.view_transform,
        "look": sc.view_settings.look,
        "geometry_stats": stats,
        "renders": renders_info,
    }
    if extra_metadata:
        payload.update(extra_metadata)
    with open(stats_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"[{scene_title}] Pipeline finished -> {stats_path}", flush=True)
    return payload

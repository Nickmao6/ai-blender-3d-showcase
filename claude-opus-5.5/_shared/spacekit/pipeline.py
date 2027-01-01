# spacekit.pipeline — 统一收尾：统计面数 → 保存 .blend → Cycles 渲染 → glb 导出 → stats.json
import bpy, os, time, json
from .core import cli, face_stats, save_blend, render_still, write_stats, ROOT
from .export import export_glb


def model_objects():
    """模型对象 = 场景中的网格，排除 BG_ 前缀（背景天体等）与 sk_noexport 标记。"""
    return {o.name for o in bpy.context.scene.objects
            if o.type == 'MESH' and not o.name.startswith("BG_") and not o.get("sk_noexport")}


def finish(folder, blend_name, cams, res=2048, samples=256, glb_faces=250000, min_faces=300000, extra=None):
    """cams: {"preview": cam_obj, "detail_01": cam_obj, ...}；文件名即键名 + .png。
    命令行（blender -b -P build.py -- ...）：
      --quick            低清快速预览（默认 768px / 32spp），输出到 claude建模/_wip/<文件夹名>/，不保存不导出
      --res N --samples N  覆盖分辨率/采样
      --only A[,B]       只渲染指定相机（如 preview 或 detail_01,detail_02），其余图片耗时沿用旧 stats.json
      --no-render / --no-export"""
    o = cli()
    sc = bpy.context.scene
    names = model_objects()
    st = face_stats(names)
    print(f"[spacekit] MODEL FACES = {st['faces']:,}  (tris {st['triangles']:,}, objects {st['mesh_objects']})", flush=True)
    if st["faces"] < min_faces:
        print(f"[spacekit] WARNING: faces {st['faces']} < {min_faces}", flush=True)
    only = o["only"].split(",") if o["only"] else None          # --only detail_01,detail_02
    sel = {k: v for k, v in cams.items() if only is None or k in only}
    if o["quick"]:
        out = os.path.join(ROOT, "_wip", os.path.basename(folder))
        os.makedirs(out, exist_ok=True)
        for k, cam in sel.items():
            render_still(os.path.join(out, k + ".png"), cam, o["res"] or 768, o["samples"] or 32, tag="quick")
        return st
    r, s = o["res"] or res, o["samples"] or samples
    blend = os.path.join(folder, blend_name)
    save_blend(blend)
    times = {}
    if o["render"]:
        for k, cam in sel.items():
            times[k] = round(render_still(os.path.join(folder, k + ".png"), cam, r, s, tag=os.path.basename(folder)), 1)
    if only is not None:                                       # 部分渲染：沿用旧 stats.json 中其余图片的耗时
        try:
            prev = json.load(open(os.path.join(folder, "stats.json"), encoding="utf-8")).get("render_seconds") or {}
        except (OSError, ValueError):
            prev = {}
        for k in cams:
            if k not in times and k in prev and os.path.exists(os.path.join(folder, k + ".png")):
                times[k] = prev[k]
    data = {"model_faces": st["faces"], "model_triangles": st["triangles"], "model_vertices": st["vertices"],
            "mesh_objects": st["mesh_objects"], "engine": sc.render.engine, "device": sc.cycles.device,
            "resolution": [r, r], "samples": s, "adaptive_sampling": sc.cycles.use_adaptive_sampling,
            "denoiser": sc.cycles.denoiser, "view_transform": sc.view_settings.view_transform,
            "look": sc.view_settings.look, "render_seconds": times,
            "dof": {k: {"fstop": round(c.data.dof.aperture_fstop, 2), "lens_mm": c.data.lens} for k, c in cams.items()},
            "blender": bpy.app.version_string, "date": time.strftime("%Y-%m-%d %H:%M")}
    if extra:
        data.update(extra)
    if o["export"]:
        g = export_glb(os.path.join(folder, "model.glb"), names, target_faces=glb_faces)
        data["glb_faces"] = g["faces"]
    write_stats(folder, data)
    print("[spacekit] DONE", data, flush=True)
    return data

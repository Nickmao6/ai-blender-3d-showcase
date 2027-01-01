# spacekit.export — glb 导出：降低细分级别 + 必要时 Decimate；程序化材质烘焙为 PBR 常量
import bpy
from .core import face_stats


def _simple_material(m):
    if m is None or "sk_base" not in m:
        return m
    e = bpy.data.materials.new("EXP_" + m.name)
    e.use_nodes = True
    p = e.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = tuple(m["sk_base"]) + (1.0,)
    p.inputs["Metallic"].default_value = m["sk_metal"]
    p.inputs["Roughness"].default_value = m["sk_rough"]
    if "sk_emit" in m:
        p.inputs["Emission Color"].default_value = tuple(m["sk_emit"]) + (1.0,)
        p.inputs["Emission Strength"].default_value = min(m["sk_estr"], 10.0)
    return e


def export_glb(path, objects=None, target_faces=250000, subsurf_drop=1):
    """objects: 要导出的对象名集合（默认所有网格/曲线，排除 name 以 'BG_' 开头或带 sk_noexport 的对象）。
    在 .blend 保存之后调用：会临时修改修改器和材质，不应再保存。"""
    obs = [o for o in bpy.context.scene.objects if o.type in ('MESH', 'CURVE', 'FONT')
           and not o.name.startswith("BG_") and not o.get("sk_noexport")
           and (objects is None or o.name in objects)]
    for o in obs:
        for md in o.modifiers:
            if md.type == 'SUBSURF':
                md.levels = max(0, md.levels - subsurf_drop)
            elif md.type == 'MULTIRES':
                md.levels = max(0, md.levels - subsurf_drop)
    names = {o.name for o in obs}
    st = face_stats(names)
    if st["faces"] > target_faces:
        ratio = max(0.05, target_faces / st["faces"])
        dg = bpy.context.evaluated_depsgraph_get()
        for o in obs:
            if o.type == 'MESH' and len(o.evaluated_get(dg).data.polygons) > 2000:
                d = o.modifiers.new("EXP_Decimate", 'DECIMATE')
                d.ratio = ratio
    cache = {}
    for o in obs:
        for s in o.material_slots:
            if s.material is not None:
                if s.material.name not in cache:
                    cache[s.material.name] = _simple_material(s.material)
                s.material = cache[s.material.name]
    final = face_stats(names)
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        try:
            o.hide_set(False)
            o.select_set(True)
        except RuntimeError:
            pass
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True,
                              export_yup=True, export_cameras=False, export_lights=False,
                              export_materials='EXPORT')
    print(f"[spacekit] exported {path} faces={final['faces']}", flush=True)
    return final

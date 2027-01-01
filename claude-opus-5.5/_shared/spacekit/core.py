# spacekit.core — 场景重置 / Cycles 渲染设置 / GPU 渲染锁 / 统计 / 保存 / glb 导出
import bpy, os, sys, time, json, math

KIT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(KIT_DIR))          # claude建模
LOCK = os.path.join(ROOT, "_shared", ".gpu_render.lock")


def cli():
    """解析 `--` 之后的参数：--quick（低清预览）--no-render --no-export --only preview|detail"""
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    o = {"quick": "--quick" in a, "render": "--no-render" not in a, "export": "--no-export" not in a,
         "only": None, "res": None, "samples": None}
    for i, x in enumerate(a):
        if x in ("--only", "--res", "--samples") and i + 1 < len(a):
            o[x[2:]] = a[i + 1] if x == "--only" else int(a[i + 1])
    return o


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0      # 不生成 .blend1
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.frame_set(1)
    return sc


def enable_gpu():
    p = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
        try:
            p.compute_device_type = t
            p.get_devices()
            devs = [d for d in p.devices if d.type == t]
            if devs:
                for d in p.devices:
                    d.use = d.type == t
                print("[spacekit] GPU:", t, [d.name for d in devs])
                return t
        except Exception:
            pass
    return None


def setup_render(res=2048, samples=256, look='AgX - Medium High Contrast', exposure=0.0):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    cy.device = 'GPU' if enable_gpu() else 'CPU'
    cy.samples = samples
    cy.use_adaptive_sampling = False          # 固定采样数，保证每像素 ≥ samples
    cy.use_denoising = True
    cy.denoiser = 'OPENIMAGEDENOISE'
    try:
        cy.denoising_use_gpu = True
        cy.denoising_prefilter = 'ACCURATE'
    except Exception:
        pass
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces = 12, 4, 6
    cy.transmission_bounces, cy.transparent_max_bounces, cy.volume_bounces = 8, 16, 2
    cy.caustics_reflective = cy.caustics_refractive = False
    cy.blur_glossy = 0.8
    cy.sample_clamp_indirect = 6.0
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.use_persistent_data = True
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.image_settings.color_depth = '8'
    sc.render.image_settings.compression = 15
    vs = sc.view_settings
    vs.view_transform = 'AgX'
    vs.look = look
    vs.exposure = exposure
    sc.display_settings.display_device = 'sRGB'
    return sc


class GpuLock:
    """跨进程 GPU 渲染锁（多个建模进程并行时串行化最终渲染，防止显存溢出）。"""

    def __init__(self, tag, stale=3600):
        self.tag, self.stale, self.fd = tag, stale, None

    def __enter__(self):
        t0 = time.time()
        while True:
            try:
                self.fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(self.fd, f"{self.tag} pid={os.getpid()} t={time.ctime()}".encode())
                return self
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(LOCK) > self.stale:
                        os.remove(LOCK)
                        continue
                except OSError:
                    pass
                if int(time.time() - t0) % 60 == 0:
                    print("[spacekit] waiting for GPU lock ...", flush=True)
                time.sleep(2)

    def __exit__(self, *a):
        try:
            os.close(self.fd)
            os.remove(LOCK)
        except OSError:
            pass


def render_still(path, cam, res=None, samples=None, tag="render"):
    sc = bpy.context.scene
    sc.camera = cam
    if res:
        sc.render.resolution_x = sc.render.resolution_y = res
    if samples:
        sc.cycles.samples = samples
    sc.render.filepath = path
    with GpuLock(tag + ":" + os.path.basename(path)):
        t = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t
    print(f"[spacekit] rendered {path} {sc.render.resolution_x}px {sc.cycles.samples}spp in {dt:.1f}s", flush=True)
    return dt


def face_stats(objs=None):
    dg = bpy.context.evaluated_depsgraph_get()
    faces = tris = verts = n = 0
    for inst in dg.object_instances:
        ob = inst.object
        if ob.type != 'MESH' or (objs is not None and ob.original.name not in objs):
            continue
        me = ob.data
        faces += len(me.polygons)
        verts += len(me.vertices)
        me.calc_loop_triangles()
        tris += len(me.loop_triangles)
        n += 1
    return {"faces": faces, "triangles": tris, "vertices": verts, "mesh_objects": n}


def save_blend(path):
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    print("[spacekit] saved", path, flush=True)


def write_stats(folder, data):
    with open(os.path.join(folder, "stats.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

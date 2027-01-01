# spacekit.world — 程序化 HDRI 太空环境 / 三点光 / 景深相机 / 合成器
import bpy, math
from mathutils import Vector
from .nodes import NB, auto_layout


def space_world(seed=0.0, sun_dir=(1.0, -0.6, 0.35), sun_color=(1.0, 0.93, 0.85), sun_glow=1.0,
                stars=1.0, nebula=((0.02, 0.06, 0.18), (0.2, 0.05, 0.22), (0.85, 0.4, 0.2)),
                nebula_strength=0.35, band_normal=(0.25, 0.35, 1.0), ambient=(0.03, 0.036, 0.05),
                ambient_strength=1.0, shine_dir=None, shine_color=(0.12, 0.18, 0.3), shine_strength=0.0):
    """程序化 HDRI：多层星点（色温变化）+ 银河带 + 星云 + 太阳光晕（HDR 数值 > 1）。
    相机可见完整星空；漫反射/光泽光线看到平滑环境光（避免星点噪声），即程序化 HDRI 照明。"""
    w = bpy.data.worlds.new("SK_ProceduralHDRI")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    b = NB(nt)
    D = b.vmath('NORMALIZE', b.texcoord().outputs['Generated'])
    Ds = b.vmath('ADD', D, (seed * 1.37, seed * 2.11, seed * 0.73))
    bn = Vector(band_normal).normalized()
    bd = b.vmath('DOT_PRODUCT', D, tuple(bn))
    band = b.math('EXPONENT', b.mul(b.mul(bd, bd), -9.0))   # 银河带
    dust = b.noise(Ds, 3.5, 10.0, 0.62, dist=0.6).outputs['Fac']
    band_d = b.mul(band, b.maprange(dust, 0.35, 0.65, 0.25, 1.0))

    star_sum = None
    for sc, size, prob, bright in ((520.0, 0.13, 0.16, 3.0), (190.0, 0.10, 0.12, 30.0), (62.0, 0.055, 0.06, 260.0)):
        v = b.voronoi(Ds, sc, 'F1')
        r, g, bl = b.sep(v.outputs['Color'])
        p = b.mul(b.mul(prob, stars), b.madd(band_d, 1.6, 0.55))
        present = b.math('LESS_THAN', r, p)
        core = b.maprange(v.outputs['Distance'], 0.0, size, 1.0, 0.0, 'SMOOTHSTEP')
        k = b.mul(b.mul(present, b.mul(core, core)), b.madd(g, bright * 0.8, bright * 0.2))
        tint = b.mix(bl, (0.72, 0.82, 1.0), (1.0, 0.82, 0.62))
        s = b.mix(1.0, tint, b.comb(k, k, k), 'MULTIPLY')
        star_sum = s if star_sum is None else b.mix(1.0, star_sum, s, 'ADD', clamp=False)

    n1 = b.noise(Ds, 1.6, 12.0, 0.64, dist=0.35).outputs['Fac']
    n2 = b.noise(Ds, 4.2, 8.0, 0.6, dist=1.4).outputs['Fac']
    neb_m = b.mul(b.maprange(n1, 0.42, 0.78), b.maprange(n2, 0.3, 0.75))
    neb_m = b.mul(b.math('POWER', neb_m, 1.5), b.madd(band, 1.2, 0.3))
    neb_c = b.ramp(n2, [(0.25, nebula[0]), (0.55, nebula[1]), (0.85, nebula[2])])
    band_c = b.mix(1.0, (0.45, 0.5, 0.62), b.comb(band_d, band_d, band_d), 'MULTIPLY')
    neb = b.mix(1.0, b.mix(1.0, neb_c, b.comb(neb_m, neb_m, neb_m), 'MULTIPLY'),
                b.mix(1.0, band_c, (0.16, 0.16, 0.16), 'MULTIPLY'), 'ADD', clamp=False)
    neb = b.mix(1.0, neb, (nebula_strength,) * 3, 'MULTIPLY', clamp=False)

    sd = Vector(sun_dir).normalized()
    sdot = b.math('MAXIMUM', b.vmath('DOT_PRODUCT', D, tuple(sd)), 0.0)
    glow = b.add(b.mul(b.math('POWER', sdot, 900.0), 6.0), b.mul(b.math('POWER', sdot, 60.0), 0.08))
    disc = b.mul(b.maprange(sdot, math.cos(math.radians(0.35)), math.cos(math.radians(0.27))), 400.0)
    sun = b.mix(1.0, sun_color, b.comb(*(b.mul(b.add(glow, disc), sun_glow),) * 3), 'MULTIPLY', clamp=False)

    cam_col = b.mix(1.0, b.mix(1.0, star_sum, neb, 'ADD', clamp=False), sun, 'ADD', clamp=False)
    amb = b.mix(1.0, ambient, (ambient_strength,) * 3, 'MULTIPLY', clamp=False)
    light_col = b.mix(1.0, b.mix(1.0, amb, b.mix(1.0, neb, (3.0,) * 3, 'MULTIPLY', clamp=False), 'ADD', clamp=False),
                      sun, 'ADD', clamp=False)
    if shine_dir is not None and shine_strength > 0:   # 行星反照光（单侧柔光）
        sh = b.math('MAXIMUM', b.vmath('DOT_PRODUCT', D, tuple(Vector(shine_dir).normalized())), 0.0)
        shc = b.mix(1.0, shine_color, b.comb(*(b.mul(b.math('POWER', sh, 1.5), shine_strength),) * 3), 'MULTIPLY', clamp=False)
        light_col = b.mix(1.0, light_col, shc, 'ADD', clamp=False)
    lp = b.new('ShaderNodeLightPath')
    bg_cam = b.new('ShaderNodeBackground', inputs={'Color': cam_col, 'Strength': 1.0})
    bg_light = b.new('ShaderNodeBackground', inputs={'Color': light_col, 'Strength': 1.0})
    sh_ = b.mixsh(lp.outputs['Is Camera Ray'], bg_light.outputs[0], bg_cam.outputs[0])
    out = b.new('ShaderNodeOutputWorld')
    b.link(sh_, out.inputs['Surface'])
    try:
        w.cycles.sampling_method = 'MANUAL'
        w.cycles.sample_map_resolution = 2048
    except Exception:
        pass
    auto_layout(nt)
    return w


def _aim(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def sun(name, toward, strength=4.0, color=(1.0, 0.95, 0.88), angle=0.53):
    """toward: 指向光源的方向向量。"""
    ld = bpy.data.lights.new(name, 'SUN')
    ld.energy, ld.color, ld.angle = strength, color, math.radians(angle)
    o = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = Vector(toward).normalized().to_track_quat('Z', 'Y').to_euler()
    return o


def area(name, loc, target, power=500.0, size=2.0, color=(1, 1, 1), shape='DISK'):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy, ld.color, ld.size, ld.shape = power, color, size, shape
    o = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    _aim(o, target)
    return o


def three_point(key_dir, key=4.5, rim_dir=None, rim=2.5, fill_dir=None, fill=0.35,
                key_col=(1.0, 0.94, 0.86), rim_col=(0.62, 0.78, 1.0), fill_col=(0.55, 0.65, 0.9)):
    """太空三点光：暖色主光（太阳）+ 冷色轮廓光 + 弱补光（全部为平行光，与尺度无关）。"""
    kd = Vector(key_dir).normalized()
    rd = Vector(rim_dir) if rim_dir else Vector((-kd.x, -kd.y, kd.z * 0.5 + 0.3))
    fd = Vector(fill_dir) if fill_dir else Vector((-kd.x * 0.3, kd.y * -1.0, -0.6))
    return (sun("Key_Sun", kd, key, key_col, 0.53), sun("Rim_Light", rd, rim, rim_col, 2.0),
            sun("Fill_Light", fd, fill, fill_col, 8.0))

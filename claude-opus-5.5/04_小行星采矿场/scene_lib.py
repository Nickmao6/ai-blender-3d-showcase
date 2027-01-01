# 04 小行星采矿场 · 场景专用材质 / 灯光 / 工具（只包装 spacekit，不修改 _shared）
import bpy, math
from mathutils import Vector
from spacekit.nodes import NB
from spacekit.materials import _new, _meta, _done

TAU = math.tau


def cscale(b, col, k):
    """颜色 × 标量（可 >1，用于 HDR 发光）。"""
    return b.mix(1.0, col, b.comb(k, k, k), 'MULTIPLY', clamp=False)


def cadd(b, c1, c2):
    return b.mix(1.0, c1, c2, 'ADD', clamp=False)


def put(o, col):
    """把对象移到指定集合。"""
    for c in list(o.users_collection):
        c.objects.unlink(o)
    col.objects.link(o)
    return o


def point(name, loc, power, color, radius=0.1, col=None):
    ld = bpy.data.lights.new(name, 'POINT')
    ld.energy, ld.color, ld.shadow_soft_size = power, color, radius
    o = bpy.data.objects.new(name, ld)
    (col or bpy.context.scene.collection).objects.link(o)
    o.location = loc
    return o


def spot(name, loc, target, power, color, angle=40.0, blend=0.35, radius=0.25, col=None):
    ld = bpy.data.lights.new(name, 'SPOT')
    ld.energy, ld.color, ld.shadow_soft_size = power, color, radius
    ld.spot_size, ld.spot_blend = math.radians(angle), blend
    o = bpy.data.objects.new(name, ld)
    (col or bpy.context.scene.collection).objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


# ---------------------------------------------------------------- 主小行星：风化表土 / 新鲜开采面 / 矿脉 / 熔融热斑
def main_rock(name, contact, heat_r=3.2, vein_col=(0.95, 0.66, 0.32), vein_glow=(1.0, 0.5, 0.16)):
    m, b, bsdf = _new(name)
    P = b.texcoord().outputs['Object']
    pit = b.new('ShaderNodeAttribute', attribute_name='pit').outputs['Fac']
    geo = b.new('ShaderNodeNewGeometry')
    n1 = b.noise(P, 0.05, 8.0, 0.62, dist=0.5).outputs['Fac']          # 大尺度色差（~20 m）
    n2 = b.noise(P, 0.8, 8.0, 0.6).outputs['Fac']                       # 中尺度（~1 m）
    n3 = b.noise(P, 9.0, 4.0, 0.6).outputs['Fac']                       # 颗粒
    vor = b.voronoi(P, 0.6, 'F1')
    cav = b.maprange(geo.outputs['Pointiness'], 0.46, 0.53, 1.0, 0.0)   # 凹处积尘
    reg = b.mix(b.maprange(n1, 0.3, 0.7), (0.042, 0.039, 0.036), (0.1, 0.088, 0.075))
    reg = b.mix(b.mul(b.maprange(n2, 0.45, 0.8), 0.6), reg, (0.028, 0.026, 0.025))
    reg = b.mix(b.mul(cav, 0.5), reg, (0.13, 0.115, 0.1))
    band = b.math('SINE', b.add(b.mul(b.vmath('DOT_PRODUCT', P, (0.31, -0.42, 0.85)), 1.7), b.mul(n1, 9.0)))
    fresh = b.mix(b.maprange(band, -0.6, 0.9), (0.15, 0.135, 0.12), (0.26, 0.23, 0.2))
    fresh = b.mix(b.mul(b.maprange(n2, 0.4, 0.75), 0.5), fresh, (0.09, 0.08, 0.075))
    pm = b.maprange(pit, 0.15, 0.7)
    col = b.mix(pm, reg, fresh)
    # 矿脉：两族噪声等值面薄片，与开采面相交形成发亮的金属硫化物脉
    v1 = b.noise(P, 0.09, 3.0, 0.5, dist=0.3).outputs['Fac']
    v2 = b.noise(b.vmath('ADD', P, (17.0, 5.0, 9.0)), 0.21, 2.0, 0.5).outputs['Fac']
    w1 = b.maprange(b.math('ABSOLUTE', b.add(v1, -0.5)), 0.008, 0.002)
    w2 = b.mul(b.maprange(b.math('ABSOLUTE', b.add(v2, -0.5)), 0.006, 0.0015), 0.6)
    vein = b.mul(b.math('MAXIMUM', w1, w2), b.maprange(pit, 0.35, 0.8))
    vein = b.mul(vein, b.maprange(n3, 0.25, 0.45))
    col = b.mix(vein, col, vein_col)
    # 熔融热斑（距钻探接触点的径向衰减 + Voronoi 冷却裂纹）
    d = b.vmath('DISTANCE', P, tuple(contact))
    heat = b.math('POWER', b.maprange(d, heat_r, 0.0), 2.0)
    crack = b.voronoi(P, 2.6, 'DISTANCE_TO_EDGE').outputs['Distance']
    crk = b.maprange(crack, 0.0, 0.04, 1.0, 0.0)
    hk = b.math('MINIMUM', b.add(b.mul(heat, b.madd(crk, 0.7, 0.45)), b.math('POWER', heat, 3.0)), 1.2)
    bb = b.new('ShaderNodeBlackbody')
    b.link(b.madd(hk, 2300.0, 850.0), bb.inputs['Temperature'])
    col = b.mix(b.math('MINIMUM', b.mul(heat, 1.5), 1.0), col, (0.05, 0.03, 0.02))
    emit = cadd(b, cscale(b, vein_glow, b.mul(vein, 1.3)), cscale(b, bb.outputs[0], b.mul(b.math('POWER', hk, 2.2), 25.0)))
    b.link(col, bsdf.inputs['Base Color'])
    b.link(b.mul(vein, 0.9), bsdf.inputs['Metallic'])
    b.link(b.mixf(vein, b.madd(n3, 0.1, b.mixf(pm, 0.93, 0.82)), 0.28), bsdf.inputs['Roughness'])
    b.link(emit, bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = 1.0
    h = b.add(b.mul(n2, 0.6), b.add(b.mul(n3, 0.25), b.mul(b.math('POWER', vor.outputs['Distance'], 0.5), 0.35)))
    h = b.add(h, b.mul(vein, 0.15))
    bp = b.new('ShaderNodeBump', inputs={'Strength': 0.8, 'Distance': 0.06, 'Height': h})
    b.link(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _meta(m, (0.07, 0.064, 0.058), 0.0, 0.9)
    return _done(m, b)


def molten_mat(name, strength=40.0):
    """熔融飞溅岩浆：黑体色温随噪声起伏（1300–3200 K），表面冷却结壳（Voronoi 暗纹）。"""
    m, b, bsdf = _new(name)
    P = b.texcoord().outputs['Object']
    n = b.noise(P, 6.0, 4.0, 0.6).outputs['Fac']
    crust = b.maprange(b.voronoi(P, 9.0, 'DISTANCE_TO_EDGE').outputs['Distance'], 0.0, 0.08, 0.0, 1.0)
    k = b.mul(b.maprange(n, 0.3, 0.7, 0.35, 1.0), b.madd(crust, 0.75, 0.25))
    bb = b.new('ShaderNodeBlackbody')
    b.link(b.madd(k, 1900.0, 1300.0), bb.inputs['Temperature'])
    b.set(bsdf.inputs['Base Color'], (0.04, 0.03, 0.025))
    bsdf.inputs['Roughness'].default_value = 0.45
    b.link(bb.outputs[0], bsdf.inputs['Emission Color'])
    b.link(b.mul(b.math('POWER', k, 2.0), strength), bsdf.inputs['Emission Strength'])
    m.cycles.emission_sampling = 'NONE'
    _meta(m, (0.04, 0.03, 0.025), 0.0, 0.45, (1.0, 0.45, 0.12), 10.0)
    return _done(m, b)


def nd_filter(cam, stops, col=None, dist=0.08, half=0.12):
    """相机专用 ND 减光镜（等效于该相机曝光 −stops EV，其余相机不受影响）：贴在镜头前的透明平面，透过率 2^-stops。
    只对相机光线可见，且仅在光线行程 < 1 m（即本相机自身）时减光，远处其他相机看它是完全透明的（透过率 1）；
    不投影、不参与间接光，不进 glb（sk_noexport）。合成器辉光阈值因此作用于减光后的画面。"""
    m = bpy.data.materials.new("ND_Filter_" + cam.name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    b = NB(nt)
    out = b.new('ShaderNodeOutputMaterial')
    near = b.math('LESS_THAN', b.new('ShaderNodeLightPath').outputs['Ray Length'], 1.0)
    tr = b.new('ShaderNodeBsdfTransparent')
    b.link(b.madd(near, 2.0 ** -stops - 1.0, 1.0), tr.inputs['Color'])
    b.link(tr.outputs[0], out.inputs['Surface'])
    _meta(m, (1.0, 1.0, 1.0), 0.0, 0.0)
    me = bpy.data.meshes.new(m.name)
    me.from_pydata([(-half, -half, 0.0), (half, -half, 0.0), (half, half, 0.0), (-half, half, 0.0)], [], [(0, 1, 2, 3)])
    me.materials.append(m)
    o = bpy.data.objects.new("CAM_NDFilter_" + cam.name, me)
    (col or bpy.context.scene.collection).objects.link(o)
    o.parent = cam
    o.location = (0.0, 0.0, -dist)
    o["sk_noexport"] = True
    o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_volume_scatter = o.visible_shadow = False
    return o


def planet_mat(name, R, sun_dir):
    """远景行星：赭红沙漠 + 暗色玄武岩平原 + 白色极冠 + 薄蓝色大气边缘（Layer Weight 菲涅尔发光）。"""
    m, b, bsdf = _new(name)
    P = b.texcoord().outputs['Object']
    n1 = b.noise(P, 1.6 / R, 10.0, 0.62, dist=0.6).outputs['Fac']
    n2 = b.noise(P, 6.0 / R, 8.0, 0.6).outputs['Fac']
    col = b.ramp(b.add(n1, b.mul(b.add(n2, -0.5), 0.3)), [(0.3, (0.08, 0.06, 0.05)), (0.48, (0.36, 0.2, 0.1)),
                                                          (0.6, (0.55, 0.36, 0.2)), (0.75, (0.42, 0.3, 0.22))])
    lat = b.math('ABSOLUTE', b.math('DIVIDE', b.sep(P)[2], R))
    col = b.mix(b.maprange(b.add(lat, b.mul(n2, 0.15)), 0.82, 0.88), col, (0.75, 0.76, 0.78))
    b.link(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.95
    lw = b.new('ShaderNodeLayerWeight', inputs={'Blend': 0.12})
    rim = b.math('POWER', lw.outputs['Fresnel'], 2.0)
    b.link(cscale(b, (0.3, 0.55, 1.0), b.mul(rim, 1.6)), bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = 1.0
    _meta(m, (0.4, 0.26, 0.15), 0.0, 0.95)
    return _done(m, b)

# spacekit.mat_hull — 硬表面船体 PBR 节点组：面板接缝 / 分块色差 / 边缘磨损 / 污渍 / 划痕 / 法线
import bpy
from .nodes import NB, auto_layout

GROUP = "SK_HullPBR"


def _sock(I, name, typ, dv, mn=None, mx=None, out=False):
    s = I.new_socket(name=name, in_out='OUTPUT' if out else 'INPUT', socket_type=typ)
    if not out:
        s.default_value = dv
        if mn is not None:
            s.min_value, s.max_value = mn, mx
    return s


def hull_group():
    if GROUP in bpy.data.node_groups:
        return bpy.data.node_groups[GROUP]
    ng = bpy.data.node_groups.new(GROUP, 'ShaderNodeTree')
    I = ng.interface
    C, F = 'NodeSocketColor', 'NodeSocketFloat'
    for nm, dv in (("Base Color", (0.6, 0.6, 0.62, 1)), ("Panel Tint", (0.5, 0.5, 0.52, 1)),
                   ("Edge Metal", (0.72, 0.72, 0.74, 1)), ("Grime Color", (0.05, 0.045, 0.04, 1))):
        _sock(I, nm, C, dv)
    for nm, dv, mx in (("Metallic", 0.0, 1), ("Roughness", 0.4, 1), ("Panel Size", 1.2, 100),
                       ("Seam Width", 0.006, 1), ("Panel Var", 0.5, 1), ("Wear", 0.35, 1),
                       ("Grime", 0.35, 1), ("Scratches", 0.3, 1), ("Bump", 1.0, 10), ("Seed", 0.0, 1000)):
        _sock(I, nm, F, dv, 0.0, mx)
    for nm, typ in (("Color", C), ("Metallic", F), ("Roughness", F), ("Normal", 'NodeSocketVector'),
                    ("Seams", F), ("Wear Mask", F)):
        _sock(I, nm, typ, None, out=True)

    b = NB(ng)
    gi = b.new('NodeGroupInput')
    go = b.new('NodeGroupOutput')
    g = gi.outputs
    tc = b.texcoord()
    P, N = tc.outputs['Object'], tc.outputs['Normal']
    sd = g['Seed']
    Ps = b.vmath('ADD', P, b.comb(b.mul(sd, 7.31), b.mul(sd, 3.17), b.mul(sd, 5.71)))
    An = b.vmath('ABSOLUTE', N)
    nx, ny, nz = b.sep(An)

    # ---- 面板接缝（3D 网格平面与表面的交线，按法线淡出平行轴） ----
    def seams(size):
        U = b.vmath('SCALE', P, scale=b.math('DIVIDE', 1.0, size))
        A = b.vmath('ABSOLUTE', b.vmath('SUBTRACT', b.vmath('FRACTION', U), (0.5, 0.5, 0.5)))
        D = b.vmath('SCALE', b.vmath('SUBTRACT', (0.5, 0.5, 0.5), A), scale=size)
        dx, dy, dz = b.sep(D)
        res = None
        for d, n in ((dx, nx), (dy, ny), (dz, nz)):
            line = b.maprange(d, 0.0, g['Seam Width'], 1.0, 0.0, 'SMOOTHSTEP')
            mask = b.maprange(n, 0.55, 0.85, 1.0, 0.0)
            v = b.mul(line, mask)
            res = v if res is None else b.math('MAXIMUM', res, v)
        cell = b.vmath('FLOOR', U)
        return res, cell

    s1, cell1 = seams(g['Panel Size'])
    r1 = b.white(cell1).outputs['Value']
    s2, cell2 = seams(b.mul(g['Panel Size'], 0.5))
    r2 = b.white(cell2).outputs['Value']
    sub = b.math('GREATER_THAN', r1, 0.55)
    seam = b.math('MAXIMUM', s1, b.mul(s2, sub))
    pid = b.mixf(sub, r1, r2)  # 面板 ID 随机值

    # ---- 边缘检测（Bevel 法线） ----
    bev = b.new('ShaderNodeBevel', samples=4, inputs={'Radius': 0.025})
    geo = b.new('ShaderNodeNewGeometry')
    dot = b.vmath('DOT_PRODUCT', bev.outputs['Normal'], geo.outputs['Normal'])
    edge = b.maprange(dot, 0.985, 0.80, 0.0, 1.0)
    nw = b.noise(Ps, 14.0, 8.0, 0.62).outputs['Fac']
    wear = b.math('MULTIPLY_ADD', b.add(b.mul(edge, 1.3), b.mul(b.add(nw, -0.5), 1.1)), 1.0,
                  b.mul(b.add(g['Wear'], -1.0), 1.05))
    wear = b.maprange(wear, 0.0, 0.12, 0.0, 1.0)

    # ---- 污渍：AO 凹陷 + 斑块噪声 + 沿 X 拉伸的尾焰流痕 ----
    ao = b.new('ShaderNodeAmbientOcclusion', samples=4, only_local=True, inputs={'Distance': 0.35})
    cav = b.math('SUBTRACT', 1.0, ao.outputs['AO'])
    ng1 = b.noise(Ps, 2.2, 6.0, 0.6).outputs['Fac']
    streak = b.noise(b.vmath('MULTIPLY', Ps, (0.12, 2.6, 2.6)), 3.0, 4.0, 0.55).outputs['Fac']
    grime = b.add(b.mul(cav, 1.6), b.mul(seam, 0.45))
    grime = b.add(grime, b.mul(b.maprange(ng1, 0.45, 0.75), 0.6))
    grime = b.add(grime, b.mul(b.maprange(streak, 0.5, 0.75), 0.35))
    grime = b.mul(grime, g['Grime'], clamp=True)

    # ---- 划痕：两组各向异性噪声取脊线 ----
    def scratch(rot, sc):
        rv = b.new('ShaderNodeVectorRotate', rotation_type='EULER_XYZ')
        b.set(rv.inputs['Vector'], Ps)
        b.set(rv.inputs['Rotation'], rot)
        v = b.vmath('MULTIPLY', rv.outputs[0], sc)
        n = b.noise(v, 6.0, 1.0, 0.5).outputs['Fac']
        ridge = b.math('SUBTRACT', 1.0, b.math('ABSOLUTE', b.madd(n, 2.0, -1.0)))
        return b.math('POWER', ridge, 60.0)
    scr = b.math('MAXIMUM', scratch((0.3, 0.7, 0.2), (1.0, 1.0, 22.0)), scratch((1.1, 0.2, 0.9), (1.0, 18.0, 1.0)))
    patch = b.maprange(b.noise(Ps, 3.0, 3.0, 0.5).outputs['Fac'], 0.48, 0.68)
    scr = b.mul(b.mul(scr, patch), b.mul(g['Scratches'], 1.5), clamp=True)

    # ---- 合成颜色 ----
    jit = b.madd(b.white(cell1, ).outputs['Value'], 0.16, 0.92)
    tint = b.math('GREATER_THAN', pid, b.math('SUBTRACT', 1.0, b.mul(g['Panel Var'], 0.5)))
    col = b.mix(tint, g['Base Color'], g['Panel Tint'])
    col = b.mix(1.0, col, b.comb(jit, jit, jit), 'MULTIPLY')
    col = b.mix(b.mul(seam, 0.55), col, g['Grime Color'])
    col = b.mix(b.mul(grime, 0.8), col, g['Grime Color'], 'MULTIPLY')
    bare = b.math('MAXIMUM', wear, scr)
    col = b.mix(bare, col, g['Edge Metal'])
    metal = b.mixf(bare, g['Metallic'], 1.0)
    nr1 = b.noise(Ps, 45.0, 4.0, 0.6).outputs['Fac']
    nr2 = b.noise(Ps, 1.6, 3.0, 0.5).outputs['Fac']
    rough = b.add(g['Roughness'], b.mul(b.add(nr1, -0.5), 0.12))
    rough = b.add(rough, b.mul(b.add(nr2, -0.5), 0.18))
    rough = b.add(rough, b.add(b.mul(grime, 0.25), b.mul(seam, 0.25)))
    rough = b.add(rough, b.mul(b.add(pid, -0.5), 0.08))
    rough = b.math('MAXIMUM', b.add(rough, b.mul(bare, -0.12)), 0.04)
    rough = b.math('MINIMUM', rough, 1.0)

    # ---- 高度 → 法线 ----
    h = b.add(b.mul(seam, -1.0), b.mul(scr, -0.25))
    h = b.add(h, b.mul(nr1, 0.04))
    h = b.add(h, b.mul(b.math('SUBTRACT', 1.0, wear), 0.12))
    bump = b.new('ShaderNodeBump')
    b.set(bump.inputs['Strength'], b.mul(g['Bump'], 0.55, clamp=True))
    b.set(bump.inputs['Distance'], 0.003)
    b.set(bump.inputs['Height'], h)

    for nm, s in (("Color", col), ("Metallic", metal), ("Roughness", rough),
                  ("Normal", bump.outputs['Normal']), ("Seams", seam), ("Wear Mask", bare)):
        b.link(s, go.inputs[nm])
    auto_layout(ng)
    return ng

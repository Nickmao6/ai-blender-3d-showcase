# 03 民用航天维修平台（orbital service platform）· 零件构建器：加压舱段 / 节点舱 / 多关节机械臂 / 维修无人机 / 圆柱贴花
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
import spacekit as sk
from spacekit import hardsurf as hs

TAU = math.tau


def basis(z, xhint=(1.0, 0.0, 0.0)):
    z = Vector(z).normalized()
    x = Vector(xhint)
    x = (x - z * x.dot(z))
    if x.length < 1e-4:
        x = z.orthogonal()
    x.normalize()
    return Matrix((x, z.cross(x), z)).transposed()


def frame(origin, z, xhint=(1.0, 0.0, 0.0)):
    M = basis(z, xhint).to_4x4()
    M.translation = Vector(origin)
    return M


def surf(R, a, z, lift=0.0):
    """局部 Z 轴圆柱面上 (角度 a, 高度 z) 的坐标系：Z = 外法线，X = 沿轴向。"""
    n = Vector((math.cos(a), math.sin(a), 0.0))
    M = frame(n * (R + lift) + Vector((0, 0, z)), n, (0, 0, 1))
    return M


def rib_z(L):
    """pmodule 环肋的轴向位置（与 pmodule 车削轮廓一致）。"""
    nrib = max(2, int((L - 2.0) / 1.5))
    return [1.0 + (L - 2.0) * k / nrib for k in range(nrib + 1)]


def wrap_z(o, R, z0, th0, lift=0.004, M=None, ribs=None, seg=0.05):
    """把局部 XY 平面文字贴花（u 横向、v 竖向、w 外法）包裹到局部 Z 轴圆柱面：u → 轴向，v → 周向。
    ribs = 舱段长度 L：贴花在 pmodule 环肋（凸起 0.012R）处平滑抬升，像漆面一样跨过环肋而不被遮挡。"""
    zr = rib_z(ribs) if ribs else []
    if zr:
        seg = min(seg, 0.03)
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    for _ in range(6):
        long_e = [e for e in bm.edges if e.calc_length() > seg]
        if not long_e:
            break
        bmesh.ops.subdivide_edges(bm, edges=long_e, cuts=1, use_grid_fill=False)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    for v in bm.verts:
        u, vv, w = v.co
        th = th0 - vv / R
        up = 0.0
        if zr:
            t = max(0.0, min(1.0, (0.085 - min(abs(z0 + u - q) for q in zr)) / 0.04))
            up = R * 0.012 * t * t * (3.0 - 2.0 * t)
        rr = R + lift + up + w
        v.co = Vector((rr * math.cos(th), rr * math.sin(th), z0 + u))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o.matrix_world = M or Matrix()
    return o


# ---------------------------------------------------------------- 加压舱段（局部 Z 轴，0..L）：车削壳体 + 环肋 + 舷窗 + 扶手 + 设备箱
def pmodule(name, M, L, R, mats, col, rng, windows=(), rails=(0.6, 2.55), boxes=10, win_r=0.26):
    """mats: [β布, 铝壳, 金属件, 舷窗玻璃, 扶手]。windows: [(角度, z)]。返回 (主体, 附件)。"""
    prof = [(0.0, 0.0, 1), (R * 0.42, 0.0, 1), (R * 0.45, 0.06, 1), (R * 0.45, 0.3, 1), (R * 0.6, 0.34, 1),
            (R * 0.79, 0.48, 1), (R * 0.93, 0.68, 1), (R * 0.995, 0.92, 0)]
    for z in rib_z(L):
        prof += [(R, z - 0.07, 1), (R * 1.012, z - 0.05, 1), (R * 1.012, z + 0.05, 1), (R, z + 0.07, 0)]
    prof[-1] = (R, prof[-1][1], 1)
    prof += [(R * 0.995, L - 0.92, 1), (R * 0.93, L - 0.68, 1), (R * 0.79, L - 0.48, 1), (R * 0.6, L - 0.34, 1),
             (R * 0.45, L - 0.3, 1), (R * 0.45, L - 0.06, 1), (R * 0.42, L, 1), (0.0, L, 1)]
    bm = bmesh.new()
    sk.bm_lathe(bm, prof, 72)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    body = sk.obj_from_bm(name, bm, mats, col, sharp=35)
    body.matrix_world = M
    sk.hard(body, 0.012, 2, 35, sub=1)
    bm = bmesh.new()
    for a, z in windows:                                    # 玻璃面高出 β 布 1.1 cm（仍低于窗框内唇），舷窗暖光可见
        hs.porthole(bm, surf(R, a, z, 0.006), win_r, 2, 3)
    for a in rails:                                         # 舱外扶手（沿轴向，带支脚）
        pts = [Vector((math.cos(a), math.sin(a), 0)) * (R + 0.14) + Vector((0, 0, z)) for z in (1.2, L - 1.2)]
        hs.tube(bm, pts, 0.022, 8, mi=4)
        for k in range(int((L - 2.4) / 0.6) + 1):
            zz = 1.2 + k * 0.6
            n = Vector((math.cos(a), math.sin(a), 0))
            sk.bm_cyl(bm, n * R + Vector((0, 0, zz)), n * (R + 0.14) + Vector((0, 0, zz)), 0.014, 6, mi=4)
    for k in range(boxes):                                  # 外部设备箱 / 接线盒
        a = rng.uniform(0, TAU)
        z = rng.uniform(1.3, L - 1.3)
        if any(abs(a - wa) < 0.35 and abs(z - wz) < 0.8 for wa, wz in windows) or any(abs(a - ra) < 0.15 for ra in rails):
            continue
        Mf = surf(R, a, z, 0.0)
        hs.greebles(bm, [Mf], rng, size=(0.25, 0.7), h=(0.06, 0.22), mi=2)
    det = sk.obj_from_bm(name + "_Fittings", bm, mats, col, sharp=40)
    det.matrix_world = M
    sk.mod_bevel(det, 0.008, 1, 40)
    return body, det


def node_module(name, M, L, R, ports, mats, col):
    """节点舱（局部 Z 轴 0..L）+ 径向对接口：ports = [角度]（局部 XY 方向），每个口为短筒 + 对接环 + 导向瓣。"""
    prof = [(0.0, 0.0, 1), (R * 0.5, 0.0, 1), (R * 0.52, 0.08, 1), (R * 0.52, 0.28, 1), (R * 0.85, 0.42, 1), (R, 0.7, 0)]
    prof += [(R, L * 0.5 - 0.06, 1), (R * 1.015, L * 0.5 - 0.04, 1), (R * 1.015, L * 0.5 + 0.04, 1), (R, L * 0.5 + 0.06, 0)]
    prof += [(R, L - 0.7, 1), (R * 0.85, L - 0.42, 1), (R * 0.52, L - 0.28, 1), (R * 0.52, L - 0.08, 1), (R * 0.5, L, 1), (0.0, L, 1)]
    bm = bmesh.new()
    sk.bm_lathe(bm, prof, 72)
    for a in ports:
        n = Vector((math.cos(a), math.sin(a), 0.0))
        c = Vector((0, 0, L * 0.5))
        Mp = frame(c + n * (R * 0.9), n, (0, 0, 1))
        sk.bm_lathe(bm, [(0.0, 0.0, 2), (0.95, 0.0, 2), (0.95, 0.45, 2), (1.08, 0.5, 2), (1.08, 0.66, 2), (0.82, 0.7, 2),
                         (0.78, 0.6, 2), (0.0, 0.6, 2)], 48, Mp)
        for k in range(4):                                   # 导向瓣
            b = (math.cos(TAU * k / 4 + 0.785), math.sin(TAU * k / 4 + 0.785))
            R3 = Mp.to_3x3()
            p = Mp @ Vector((b[0] * 0.88, b[1] * 0.88, 0.82))
            sk.bm_box(bm, p, (0.26, 0.26, 0.28), R3 @ Matrix.Rotation(TAU * k / 4 + 0.785, 3, 'Z'), mi=2)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = sk.obj_from_bm(name, bm, mats, col, sharp=35)
    o.matrix_world = M
    sk.hard(o, 0.012, 2, 35, sub=1)
    return o


# ---------------------------------------------------------------- 多关节机械臂（两段臂杆 + 肩/肘/腕关节，解析两骨 IK）
def service_arm(prefix, base, nrm, target, approach, pole, L1, L2, mt, col, tool_len=1.5, r1=0.2):
    """mt: dict（arm_white / joint / accent / chrome / dark / lens）。返回 (objs, info)。
    base 在安装面上，nrm 为安装面外法线；末端执行器尖端位于 target，沿 approach 方向接近。"""
    base, nrm, target = Vector(base), Vector(nrm).normalized(), Vector(target)
    approach, pole = Vector(approach).normalized(), Vector(pole)
    S = base + nrm * 1.25
    W = target - approach * tool_len
    c = (W - S).length
    if c > (L1 + L2) * 0.995:
        print(f"[S3] WARNING {prefix} out of reach: {c:.2f} > {L1 + L2:.2f}")
        c = (L1 + L2) * 0.995
    u = (W - S).normalized()
    W = S + u * c
    v = (pole - u * pole.dot(u)).normalized()
    cosA = max(-1.0, min(1.0, (L1 * L1 + c * c - L2 * L2) / (2 * L1 * c)))
    E = S + u * L1 * cosA + v * L1 * math.sqrt(1 - cosA * cosA)
    hinge = u.cross(v).normalized()
    mats = [mt["arm_white"], mt["joint"], mt["accent"], mt["chrome"], mt["dark"], mt["lens"]]
    objs = []

    def mk(nm, bm, bev=0.012):
        o = sk.obj_from_bm(f"{prefix}_{nm}", bm, mats, col, sharp=35)
        sk.hard(o, bev, 2, 35, sub=1)
        objs.append(o)
        return o

    # 基座：安装法兰 + 偏航关节 + 肩部俯仰关节
    bm = bmesh.new()
    Mb = frame(base, nrm, hinge)
    sk.bm_lathe(bm, [(0.0, 0.0, 1), (0.7, 0.0, 1), (0.7, 0.08, 1), (0.55, 0.14, 1), (0.42, 0.14, 1), (0.42, 0.62, 2),
                     (0.44, 0.62, 2), (0.44, 0.72, 1), (0.36, 0.8, 1), (0.0, 0.8, 1)], 48, Mb)
    for k in range(8):
        a = TAU * k / 8
        sk.bm_cyl(bm, Mb @ Vector((0.6 * math.cos(a), 0.6 * math.sin(a), 0.06)), Mb @ Vector((0.6 * math.cos(a), 0.6 * math.sin(a), 0.13)),
                  0.035, 8, mi=3)
    for s in (-1, 1):
        sk.bm_box(bm, base + nrm * 0.95 + hinge * s * 0.34, (0.12, 0.5, 0.62), basis(hinge, nrm), mi=1)
    sk.bm_cyl(bm, S - hinge * 0.48, S + hinge * 0.48, 0.34, 40, mi=1)
    sk.bm_cyl(bm, S - hinge * 0.52, S - hinge * 0.46, 0.27, 40, mi=2)
    sk.bm_cyl(bm, S + hinge * 0.46, S + hinge * 0.52, 0.27, 40, mi=2)
    mk("Shoulder", bm)

    def boom(nm, P0, P1, r):
        bm = bmesh.new()
        d = (P1 - P0).normalized()
        L = (P1 - P0).length
        a0, a1 = P0 + d * 0.42, P1 - d * 0.42
        sk.bm_cyl(bm, a0, a1, r, 40, mi=0)
        for p, q in ((a0, a0 + d * 0.22), (a1 - d * 0.22, a1)):          # 端部法兰环
            sk.bm_cyl(bm, p, q, r * 1.18, 40, mi=1)
        for t in (0.33, 0.66):                                            # 中间加强环（彩色识别带）
            p = a0.lerp(a1, t)
            sk.bm_cyl(bm, p - d * 0.14, p + d * 0.14, r * 1.06, 40, mi=2)
        side = d.cross(hinge).normalized()
        pts = [a0 + side * (r + 0.06) + d * 0.1, a1 + side * (r + 0.06) - d * 0.1]
        hs.tube(bm, pts, 0.035, 8, mi=4)                                  # 外部线缆束
        for t in [i / 8 for i in range(1, 8)]:
            p = a0.lerp(a1, t)
            sk.bm_box(bm, p + side * (r + 0.03), (0.08, 0.08, 0.08), basis(d, side), mi=1)
        Mc = frame(a0.lerp(a1, 0.5) + hinge * (r + 0.1), hinge, d)         # 臂杆中段相机 + 照明
        sk.bm_box(bm, Mc @ Vector((0, 0, 0.0)), (0.34, 0.22, 0.2), Mc.to_3x3(), mi=1)
        sk.bm_cyl(bm, Mc @ Vector((0.17, 0, 0)), Mc @ Vector((0.22, 0, 0)), 0.06, 16, mi=5)
        mk(nm, bm)
        return L

    boom("Boom_Upper", S, E, r1)
    bm = bmesh.new()                                                      # 肘关节
    sk.bm_cyl(bm, E - hinge * 0.42, E + hinge * 0.42, 0.3, 40, mi=1)
    sk.bm_cyl(bm, E - hinge * 0.46, E - hinge * 0.4, 0.22, 40, mi=2)
    sk.bm_cyl(bm, E + hinge * 0.4, E + hinge * 0.46, 0.22, 40, mi=2)
    mk("Elbow", bm)
    boom("Boom_Lower", E, W, r1 * 0.9)
    bm = bmesh.new()                                                      # 腕部：俯仰 + 偏航 + 滚转三关节
    yaw = approach.cross(hinge).normalized()
    sk.bm_cyl(bm, W - hinge * 0.32, W + hinge * 0.32, 0.24, 36, mi=1)
    W2 = W + approach * 0.5
    sk.bm_cyl(bm, W + approach * 0.18, W2, 0.19, 36, mi=0)
    sk.bm_cyl(bm, W2 - yaw * 0.28, W2 + yaw * 0.28, 0.21, 36, mi=1)
    sk.bm_cyl(bm, W2 + approach * 0.1, W2 + approach * 0.5, 0.2, 36, mi=2)
    mk("Wrist", bm)
    bm = bmesh.new()                                                      # 末端执行器：工具主轴 + 三指夹爪 + 相机/工作灯
    T0 = W + approach * 1.0
    sk.bm_cyl(bm, T0, T0 + approach * 0.25, 0.26, 40, mi=1)
    sk.bm_cyl(bm, T0 + approach * 0.25, target - approach * 0.12, 0.07, 24, mi=3)
    sk.bm_cyl(bm, target - approach * 0.12, target, 0.045, 16, r2=0.02, mi=3)
    for k in range(3):
        a = TAU * k / 3
        dv = hinge * math.cos(a) + yaw * math.sin(a)
        p0 = T0 + approach * 0.25 + dv * 0.2
        p1 = target - approach * 0.25 + dv * 0.13
        sk.bm_box(bm, p0.lerp(p1, 0.5), (0.06, 0.06, (p1 - p0).length), basis(p1 - p0, dv), mi=1)
    Ml = frame(T0 + yaw * 0.32 + approach * 0.05, approach, hinge)
    sk.bm_box(bm, Ml @ Vector((0, 0, 0)), (0.2, 0.26, 0.22), Ml.to_3x3(), mi=4)
    sk.bm_cyl(bm, Ml @ Vector((0, 0, 0.11)), Ml @ Vector((0, 0, 0.13)), 0.08, 20, mi=5)
    mk("EndEffector", bm, 0.008)
    info = {"S": S, "E": E, "W": W, "tip": target, "light": Ml @ Vector((0, 0, 0.2)), "hinge": hinge, "yaw": yaw}
    return objs, info


# ---------------------------------------------------------------- 维修无人机（约 1 m）：机体 + 四角推进器组 + 工作灯 + 信号灯 + 小机械手
def drone(name, M, mt, col, s=1.0, tag="RD-01"):
    mats = [mt["drone"], mt["joint"], mt["lens"], mt["beacon_r"], mt["noz"], mt["cells"], mt["accent"]]
    bm = bmesh.new()
    sk.bm_box(bm, Vector((0, 0, 0)), (0.92 * s, 0.64 * s, 0.34 * s), mi=0)
    sk.bm_box(bm, Vector((-0.05 * s, 0, 0.2 * s)), (0.6 * s, 0.46 * s, 0.08 * s), mi=6)
    body = sk.obj_from_bm(name, bm, mats, col, sharp=35)
    body.matrix_world = M
    sk.hard(body, 0.05 * s, 3, 35)
    bm = bmesh.new()
    nozzles = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = Vector((sx * 0.5 * s, sy * 0.36 * s, 0.0))
            sk.bm_cyl(bm, c - Vector((0, 0, 0.13 * s)), c + Vector((0, 0, 0.13 * s)), 0.1 * s, 20, mi=1)
            sk.bm_box(bm, c * 0.8, (0.2 * s, 0.12 * s, 0.1 * s), mi=1)
            for d in ((sx, 0, 0), (0, sy, 0), (0, 0, 1), (0, 0, -1)):
                dv = Vector(d)
                p = c + dv * (0.1 * s if d[2] == 0 else 0.13 * s)
                sk.bm_cyl(bm, p, p + dv * 0.07 * s, 0.02 * s, 12, r2=0.042 * s, cap=False, mi=4)
                nozzles.append((M @ (p + dv * 0.07 * s), (M.to_3x3() @ dv).normalized()))
    sk.bm_box(bm, Vector((0.5 * s, 0, -0.09 * s)), (0.14 * s, 0.34 * s, 0.14 * s), mi=1)          # 工作灯罩
    for y in (-0.08, 0.08):
        sk.bm_cyl(bm, Vector((0.565 * s, y * s, -0.09 * s)), Vector((0.58 * s, y * s, -0.09 * s)), 0.05 * s, 20, mi=2)
    sk.bm_cyl(bm, Vector((0.0, 0, 0.24 * s)), Vector((0.0, 0, 0.27 * s)), 0.05 * s, 16, mi=1)        # 信号灯座 + 灯罩
    sk.bm_sphere(bm, Vector((0.0, 0, 0.28 * s)), 0.04 * s, 16, 8, mi=3)
    sk.bm_cyl(bm, Vector((-0.3 * s, 0.18 * s, 0.17 * s)), Vector((-0.3 * s, 0.18 * s, 0.55 * s)), 0.008 * s, 6, mi=1)
    sk.bm_sphere(bm, Vector((-0.3 * s, 0.18 * s, 0.56 * s)), 0.016 * s, 8, 6, mi=1)
    sk.bm_box(bm, Vector((-0.1 * s, -0.0, 0.245 * s)), (0.42 * s, 0.36 * s, 0.012 * s), mi=5)       # 顶部太阳能片
    a0, a1, a2 = Vector((0.36 * s, -0.22 * s, -0.17 * s)), Vector((0.55 * s, -0.24 * s, -0.36 * s)), Vector((0.78 * s, -0.2 * s, -0.3 * s))
    for p, q, r in ((a0, a1, 0.03), (a1, a2, 0.025)):
        sk.bm_cyl(bm, p, q, r * s, 12, mi=1)
        sk.bm_sphere(bm, q, r * 1.4 * s, 12, 6, mi=6)
    sk.bm_cyl(bm, a2, a2 + Vector((0.08, 0, 0.02)) * s, 0.012 * s, 8, mi=1)
    det = sk.obj_from_bm(name + "_Thrusters", bm, mats, col, sharp=40)
    det.matrix_world = M
    sk.mod_bevel(det, 0.004 * s, 1, 40)
    dec = sk.text_decal(name + "_Tag", tag, 0.11 * s, mt["decal_dark"], M @ frame((0.0, -0.321 * s, -0.04 * s), (0, -1, 0), (1, 0, 0)), col=col)
    info = {"light": M @ Vector((0.62 * s, 0, -0.09 * s)), "dir": (M.to_3x3() @ Vector((1, 0, 0))).normalized(),
            "beacon": M @ Vector((0.0, 0, 0.36 * s)), "nozzles": nozzles}
    return [body, det, dec], info

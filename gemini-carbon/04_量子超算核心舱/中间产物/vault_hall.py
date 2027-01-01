# -*- coding: utf-8 -*-
"""
Underground Circular Quantum Supercomputing Vault Hall, Liquid-Cooled Rack Matrix,
Tempered-Glass Bridges, Laser Interferometry Tables & Overhead 6-Axis Robotics (vault_hall.py).
"""
import math
import bpy
import bmesh
from mathutils import Vector, Euler
import tech_mats as tm


def _add_box(bm, size_xyz, loc_xyz, rot_z=0.0, mat_idx=0):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    vs = ret['verts']
    bmesh.ops.scale(bm, vec=size_xyz, verts=vs)
    if abs(rot_z) > 1e-6:
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Euler((0.0, 0.0, rot_z)).to_matrix(), verts=vs)
    bmesh.ops.translate(bm, vec=loc_xyz, verts=vs)
    for v in vs:
        for f in v.link_faces:
            f.material_index = mat_idx
    return vs


def _add_cyl(bm, r1, r2, depth, segs, loc_xyz, rot_euler=(0.0, 0.0, 0.0), mat_idx=0):
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    vs = ret['verts']
    if any(abs(a) > 1e-6 for a in rot_euler):
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Euler(rot_euler).to_matrix(), verts=vs)
    bmesh.ops.translate(bm, vec=loc_xyz, verts=vs)
    for v in vs:
        for f in v.link_faces:
            f.material_index = mat_idx
    return vs


def _make_annulus_mesh(name, r_in, r_out, z_bot, z_top, segs, mat, bevel=0.004):
    bm = bmesh.new()
    ti, to, bi, bo = [], [], [], []
    for s in range(segs):
        a = s * 2.0 * math.pi / segs
        ca, sa = math.cos(a), math.sin(a)
        ti.append(bm.verts.new((r_in * ca, r_in * sa, z_top)))
        to.append(bm.verts.new((r_out * ca, r_out * sa, z_top)))
        bi.append(bm.verts.new((r_in * ca, r_in * sa, z_bot)))
        bo.append(bm.verts.new((r_out * ca, r_out * sa, z_bot)))
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new((ti[s], to[s], to[sn], ti[sn]))
        bm.faces.new((bo[s], bi[s], bi[sn], bo[sn]))
        bm.faces.new((to[s], bo[s], bo[sn], to[sn]))
        bm.faces.new((bi[s], ti[s], ti[sn], bi[sn]))
    return tm.finalize_mesh(bm, name, materials=[mat], smooth=True, bevel_width=bevel, bevel_segments=2)


def _build_server_rack_prototype(mats):
    """High-detail liquid-cooled supercomputer rack (+Y front face, Z=0..2.68m, W=0.92m, D=1.18m).
    Shared mesh instanced 90 times across 3 tiers -> ~1.1M crisp hard-surface triangles!"""
    # Slot 0: gunmetal, 1: carbon_fiber, 2: titanium, 3: server_leds, 4: coolant_tube, 5: copper, 6: emit_cyan
    bm = bmesh.new()
    # Outer space-grey anodized aluminum pillars & top/bottom headers
    for sx in (-0.43, 0.43):
        for sy in (-0.55, 0.55):
            _add_box(bm, (0.06, 0.07, 2.66), (sx, sy, 1.33), mat_idx=0)
    for sz in (0.04, 2.64):
        _add_box(bm, (0.92, 1.18, 0.08), (0.0, 0.0, sz), mat_idx=0)

    # Woven carbon fiber side & rear enclosure panels
    for sx in (-0.45, 0.45):
        _add_box(bm, (0.018, 1.04, 2.50), (sx, 0.0, 1.34), mat_idx=1)
    _add_box(bm, (0.82, 0.025, 2.50), (0.0, -0.56, 1.34), mat_idx=1)

    # Thin vertical cyan edge accent strips along front bezel
    for sx in (-0.405, 0.405):
        _add_box(bm, (0.010, 0.014, 2.42), (sx, 0.578, 1.34), mat_idx=6)

    # 16 Stacked High-Density Liquid-Cooled Compute Blade Nodes (Z = 0.19 .. 2.44m)
    # Direct unobstructed Micro-LED status matrix front bezels (no silver venetian blinds hiding LEDs!)
    for b in range(16):
        zb = 0.19 + b * 0.148
        # Blade chassis body
        _add_box(bm, (0.76, 0.98, 0.116), (0.0, 0.04, zb), mat_idx=0)
        # Forward-mounted 4K Micro-LED Status Matrix Front Panel (unobstructed crisp discrete LEDs!)
        _add_box(bm, (0.58, 0.018, 0.094), (-0.06, 0.556, zb), mat_idx=3)
        # Dark Carbon-Fiber Blade Bezel Trim Strip between blades
        _add_box(bm, (0.78, 0.024, 0.014), (0.0, 0.566, zb - 0.070), mat_idx=1)
        # Copper Cold-Plate Quick-Disconnect Block + Brushed Titanium Ejector Latches
        _add_box(bm, (0.12, 0.036, 0.088), (0.295, 0.548, zb), mat_idx=5)
        for lx in (-0.375, 0.375):
            _add_box(bm, (0.020, 0.042, 0.096), (lx, 0.558, zb), mat_idx=2)

    # Dual Vertical Liquid-Coolant Distribution Manifolds (Glowing Cyan Sight-Tube + Titanium Return)
    for mx, m_slot in ((0.275, 4), (0.325, 2)):
        _add_cyl(bm, 0.018, 0.018, 2.44, 16, (mx, 0.572, 1.34), mat_idx=m_slot)

    # Top Overhead Liquid-Coolant Manifold Header & Dual Riser Pipes + Fiber-Optic Guide Horn
    _add_cyl(bm, 0.036, 0.036, 0.84, 18, (0.0, 0.25, 2.76), rot_euler=(0.0, math.pi * 0.5, 0.0), mat_idx=2)
    for rx in (-0.24, 0.24):
        _add_cyl(bm, 0.022, 0.022, 0.28, 16, (rx, 0.25, 2.84), mat_idx=4)
    _add_box(bm, (0.26, 0.22, 0.14), (0.0, -0.25, 2.75), mat_idx=5)

    return tm.finalize_mesh(
        bm,
        "Mesh_LiquidCooled_Supercomputer_Rack",
        materials=[
            mats['gunmetal'], mats['carbon_fiber'], mats['titanium'],
            mats['server_leds'], mats['coolant_tube'], mats['copper'], mats['emit_cyan'],
        ],
        smooth=True,
        bevel_width=0.0022,
        bevel_segments=2,
    )


def _spawn_optical_bench(col, idx, r_pos, ang_rad, mats):
    """Precision Mach-Zehnder quantum laser interferometry & optical modulation bench aimed at core center."""
    # Table centered at (r_pos*cos(ang), r_pos*sin(ang)), rotated so local -X points toward (0,0)!
    cx, cy = r_pos * math.cos(ang_rad), r_pos * math.sin(ang_rad)
    rot_z = ang_rad  # local -X points radially inward to origin!

    bm = bmesh.new()
    # Slot 0: optical_breadboard, 1: gunmetal, 2: titanium, 3: black_anodized, 4: gold_sma, 5: emit_cyan
    # 4 Pneumatic vibration-isolation legs with leveling collars & pressure manifolds (Z=0..0.84m)
    for lx in (-0.82, 0.82):
        for ly in (-0.46, 0.46):
            _add_cyl(bm, 0.075, 0.082, 0.84, 24, (lx, ly, 0.42), mat_idx=1)
            _add_cyl(bm, 0.095, 0.095, 0.065, 24, (lx, ly, 0.68), mat_idx=2)
            _add_cyl(bm, 0.098, 0.098, 0.018, 24, (lx, ly, 0.72), mat_idx=4)
    # Under-frame tie beams + recessed cyan status trim
    _add_box(bm, (1.88, 1.08, 0.085), (0.0, 0.0, 0.82), mat_idx=1)
    _add_box(bm, (2.04, 1.22, 0.012), (0.0, 0.0, 0.868), mat_idx=5)
    # Stainless Steel M6 Tapped Optical Breadboard Slab (2.10m x 1.28m x 0.11m, top at Z=0.98m)
    _add_box(bm, (2.10, 1.28, 0.11), (0.0, 0.0, 0.925), mat_idx=0)
    # Chamfered black-anodized perimeter bumper rails
    for sy in (-0.646, 0.646):
        _add_box(bm, (2.12, 0.016, 0.095), (0.0, sy, 0.925), mat_idx=3)
    for sx in (-1.056, 1.056):
        _add_box(bm, (0.016, 1.30, 0.095), (sx, 0.0, 0.925), mat_idx=3)

    # Dual Tunable Ti:Sapphire & Pump Laser Housings at rear (+0.68, -0.34) and (+0.68, +0.34)
    for ly_s in (-0.34, 0.34):
        _add_box(bm, (0.48, 0.24, 0.19), (0.68, ly_s, 1.075), mat_idx=3)
        # Gold CNC cooling fin top plate + brass aperture ring
        for fi in range(5):
            _add_box(bm, (0.38, 0.022, 0.026), (0.68, ly_s - 0.072 + fi * 0.036, 1.18), mat_idx=4)
        _add_cyl(bm, 0.028, 0.028, 0.085, 20, (0.41, ly_s, 1.09), rot_euler=(0.0, math.pi * 0.5, 0.0), mat_idx=2)
        _add_cyl(bm, 0.032, 0.032, 0.016, 20, (0.368, ly_s, 1.09), rot_euler=(0.0, math.pi * 0.5, 0.0), mat_idx=4)

    # Electro-Optic Phase Modulator (EOM) & Cryo-Reference Cavity Cylinder at (0.02, 0.0, 1.09)
    _add_box(bm, (0.22, 0.13, 0.04), (0.02, 0.0, 1.00), mat_idx=1)
    _add_cyl(bm, 0.044, 0.044, 0.20, 28, (0.02, 0.0, 1.09), rot_euler=(0.0, math.pi * 0.5, 0.0), mat_idx=3)
    for gx in (-0.06, 0.02, 0.10):
        _add_cyl(bm, 0.048, 0.048, 0.014, 28, (gx, 0.0, 1.09), rot_euler=(0.0, math.pi * 0.5, 0.0), mat_idx=4)

    # 8 Precision Kinematic Gimbal Mirror & Collimator Mounts with 24K Gold Micrometer Barrels
    mirror_coords = [
        (0.24, -0.34, 0.785),    # M1: bends Laser 1 (-X) -> (+Y) into Prism 0 (0.24, 0.0)
        (0.24, 0.34, -0.785),    # M2: bends Laser 2 (-X) -> (-Y) into Prism 1 (-0.36, 0.34)
        (-0.36, -0.34, -0.785),  # M3: lower interferometer corner
        (-0.36, 0.34, 0.785),    # M4: upper interferometer corner
        (0.24, 0.48, 1.571),     # M5: reference retro-reflector
        (-0.62, -0.34, 0.785),   # M6: auxiliary phase-lock detector mirror
        (-0.62, 0.34, -0.785),   # M7: auxiliary phase-lock detector mirror
        (-0.12, -0.34, 0.0),     # L1: intra-cavity singlet focusing doublet ring
    ]
    for mx, my, m_ang in mirror_coords:
        # Clamping fork + stainless pedestal post + brass collar
        _add_box(bm, (0.085, 0.048, 0.014), (mx, my, 0.987), rot_z=m_ang, mat_idx=1)
        _add_cyl(bm, 0.036, 0.042, 0.024, 20, (mx, my, 0.995), mat_idx=2)
        _add_cyl(bm, 0.016, 0.016, 0.092, 16, (mx, my, 1.042), mat_idx=2)
        _add_cyl(bm, 0.024, 0.024, 0.018, 16, (mx, my, 1.022), mat_idx=4)
        # Black-anodized kinematic L-gimbal + polished gold mirror cell + 3 gold micrometer thumbscrews
        _add_box(bm, (0.028, 0.106, 0.106), (mx, my, 1.09), rot_z=m_ang, mat_idx=3)
        _add_cyl(bm, 0.040, 0.040, 0.018, 28, (mx, my, 1.09), rot_euler=(0.0, math.pi * 0.5, m_ang), mat_idx=4)
        for sz in (1.058, 1.122):
            _add_cyl(bm, 0.0075, 0.0075, 0.056, 14, (mx, my, sz), rot_euler=(0.0, math.pi * 0.5, m_ang), mat_idx=4)

    # Dual Beam-Expander Launch Telescopes at front edge (-0.86, 0.0) & (-0.86, -0.34) aimed at Quantum Core!
    for ty in (0.0, -0.34):
        _add_cyl(bm, 0.048, 0.054, 0.105, 24, (-0.82, ty, 1.032), mat_idx=3)
        _add_cyl(bm, 0.042, 0.034, 0.25, 28, (-0.85, ty, 1.09), rot_euler=(0.0, math.pi * 0.5, 0.0), mat_idx=2)
        _add_cyl(bm, 0.048, 0.048, 0.032, 28, (-0.97, ty, 1.09), rot_euler=(0.0, math.pi * 0.5, 0.0), mat_idx=4)

    bench_me = tm.finalize_mesh(
        bm,
        f"Mesh_Optical_Interferometer_Bench_{idx}",
        materials=[
            mats['optical_breadboard'], mats['gunmetal'], mats['titanium'],
            mats['black_anodized'], mats['gold_sma'], mats['emit_cyan'],
        ],
        smooth=True,
        bevel_width=0.002,
        bevel_segments=2,
    )
    tm.spawn_instance(f"Optical_Quantum_Bench_{idx}", bench_me, col, loc=(cx, cy, 0.0), rot=(0.0, 0.0, rot_z))

    # Spawn 4 Large Precision Thin-Film Interference Beamsplitter Cube Prisms (96mm cubes, 420nm AR + 45° Dichroic!)
    prism_coords = [(0.24, 0.0, 0.0), (-0.36, 0.0, 0.0), (-0.62, 0.0, 0.0), (-0.12, 0.34, 0.785)]
    for p_i, (px_l, py_l, p_rot) in enumerate(prism_coords):
        bm_p = bmesh.new()
        _add_box(bm_p, (0.096, 0.096, 0.096), (0.0, 0.0, 0.0), mat_idx=0)
        v1 = bm_p.verts.new((-0.046, -0.046, -0.046))
        v2 = bm_p.verts.new((0.046, 0.046, -0.046))
        v3 = bm_p.verts.new((0.046, 0.046, 0.046))
        v4 = bm_p.verts.new((-0.046, -0.046, 0.046))
        f_diag = bm_p.faces.new((v1, v2, v3, v4))
        f_diag.material_index = 1
        prism_me = tm.finalize_mesh(
            bm_p, f"Mesh_Beamsplitter_Prism_{idx}_{p_i}",
            materials=[mats['optical_prism'], mats['dichroic_film']],
            bevel_width=0.0018,
        )
        bm_ped = bmesh.new()
        _add_cyl(bm_ped, 0.052, 0.058, 0.044, 28, (0.0, 0.0, -0.01), mat_idx=0)
        _add_cyl(bm_ped, 0.056, 0.056, 0.014, 28, (0.0, 0.0, 0.018), mat_idx=1)
        ped_me = tm.finalize_mesh(
            bm_ped, f"Mesh_Prism_Mount_{idx}_{p_i}",
            materials=[mats['black_anodized'], mats['gold_sma']],
            bevel_width=0.0015,
        )
        ca, sa = math.cos(rot_z), math.sin(rot_z)
        wx = cx + px_l * ca - py_l * sa
        wy = cy + px_l * sa + py_l * ca
        tm.spawn_instance(f"Prism_Mount_{idx}_{p_i}", ped_me, col, loc=(wx, wy, 1.012), rot=(0.0, 0.0, rot_z + p_rot))
        tm.spawn_instance(f"Beamsplitter_Cube_Prism_{idx}_{p_i}", prism_me, col, loc=(wx, wy, 1.09), rot=(0.0, 0.0, rot_z + p_rot), cast_shadow=False)

    # Collimated Ice-Cyan Laser Interferometer Network across table & twin phase-locked beams to Sapphire QPU!
    def local_to_world(lx, ly, lz):
        ca, sa = math.cos(rot_z), math.sin(rot_z)
        return Vector((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, lz))

    p_las1 = local_to_world(0.37, -0.34, 1.09)
    p_las2 = local_to_world(0.37, 0.34, 1.09)
    p_m1 = local_to_world(0.24, -0.34, 1.09)
    p_m2 = local_to_world(0.24, 0.34, 1.09)
    p_pr0 = local_to_world(0.24, 0.0, 1.09)
    p_pr1 = local_to_world(-0.36, 0.0, 1.09)
    p_pr2 = local_to_world(-0.62, 0.0, 1.09)
    p_m3 = local_to_world(-0.36, -0.34, 1.09)
    p_m4 = local_to_world(-0.36, 0.34, 1.09)
    p_m6 = local_to_world(-0.62, -0.34, 1.09)
    p_m7 = local_to_world(-0.62, 0.34, 1.09)
    p_tel2 = local_to_world(-0.98, -0.34, 1.09)
    p_qpu_main = Vector((0.28 * math.cos(ang_rad), 0.28 * math.sin(ang_rad), 1.34))
    p_qpu_aux = Vector((0.32 * math.cos(ang_rad - 0.06), 0.32 * math.sin(ang_rad - 0.06), 1.22))

    beam_segments = [
        (p_las1, p_m1),
        (p_las2, p_m2),
        (p_m1, p_m2),          # full transverse path through M1 -> Prism0 -> M2
        (p_m1, p_tel2),        # lower arm M1 -> L1 -> M3 -> M6 -> Launch Telescope 2
        (p_m2, p_m4),          # upper arm M2 -> Prism3 -> M4
        (p_m3, p_m4),          # recombining cross-arm M3 -> Prism1 -> M4
        (p_m6, p_m7),          # verification cross-arm M6 -> Prism2 -> M7
        (p_pr0, p_qpu_main),   # primary collimated interferometer beam straight through EOM & Launch 1 into Sapphire QPU!
        (p_tel2, p_qpu_aux),   # secondary phase-locked reference beam into Sapphire QPU chuck!
    ]
    for b_i, (pa, pb) in enumerate(beam_segments):
        mid = (pa + pb) * 0.5
        dvec = pb - pa
        blen = dvec.length
        brot = dvec.to_track_quat('Z', 'Y').to_euler()
        for r_tag, rad_b, m_b in (("Core", 0.0034, mats['laser_core']), ("Halo", 0.0105, mats['laser_halo'])):
            bm_b = bmesh.new()
            bmesh.ops.create_cone(bm_b, cap_ends=True, cap_tris=False, segments=14, radius1=rad_b, radius2=rad_b, depth=blen)
            bme = tm.finalize_mesh(bm_b, f"Mesh_Laser_{r_tag}_{idx}_{b_i}", materials=[m_b], smooth=True)
            tm.spawn_instance(f"Laser_Beam_{r_tag}_{idx}_{b_i}", bme, col, loc=mid, rot=brot, cast_shadow=False)


def _build_robotic_arm_prototype(mats):
    """High-detail telescoping 6-axis overhead gantry inspection & cryogenic maintenance robotic arm.
    Descends from Z=9.20m rail down to Z~4.10m (local Z=0 .. -5.10m) so it frames mid-elevation shots!"""
    bm = bmesh.new()
    # Slot 0: titanium, 1: carbon_fiber, 2: gunmetal, 3: gold_sma, 4: emit_cyan, 5: emit_amber
    # Overhead monorail carriage & twin servo drive pods (local Z=0 hangs below rail at Z=9.20m)
    _add_box(bm, (0.96, 0.72, 0.30), (0.0, 0.0, 0.0), mat_idx=2)
    _add_box(bm, (0.88, 0.76, 0.03), (0.0, 0.0, -0.14), mat_idx=4)
    _add_cyl(bm, 0.30, 0.33, 0.26, 32, (0.0, 0.0, -0.26), mat_idx=0)

    # Telescoping Twin-Rail Vertical Z-Mast (local Z = -0.35 .. -2.35m)
    for my in (-0.16, 0.16):
        _add_cyl(bm, 0.068, 0.068, 1.95, 24, (0.0, my, -1.32), mat_idx=0)
    _add_box(bm, (0.24, 0.44, 1.75), (0.0, 0.0, -1.32), mat_idx=1)
    for bz in (-0.75, -1.35, -1.95):
        _add_box(bm, (0.28, 0.48, 0.07), (0.0, 0.0, bz), mat_idx=2)

    # Rotary Shoulder Turret & Harmonic-Drive Servo Drum at local Z = -2.48m
    _add_cyl(bm, 0.25, 0.25, 0.32, 32, (0.0, 0.0, -2.36), mat_idx=2)
    _add_cyl(bm, 0.22, 0.22, 0.42, 32, (0.0, 0.0, -2.62), rot_euler=(math.pi * 0.5, 0.0, 0.0), mat_idx=0)
    for sy in (-0.22, 0.22):
        _add_cyl(bm, 0.23, 0.23, 0.045, 32, (0.0, sy, -2.62), rot_euler=(math.pi * 0.5, 0.0, 0.0), mat_idx=3)

    # Articulated Carbon-Fiber Twin-Spar Upper Boom reaching inward & downward to (-0.78, 0, -3.95)
    for by in (-0.11, 0.11):
        _add_cyl(bm, 0.078, 0.072, 1.62, 24, (-0.39, by, -3.30), rot_euler=(0.0, 0.52, 0.0), mat_idx=1)
    _add_box(bm, (0.18, 0.28, 0.24), (-0.39, 0.0, -3.30), mat_idx=2)

    # Elbow Joint Servo Drum with Gold Harmonic Ring & Amber Status Ring at (-0.78, 0, -3.98)
    _add_cyl(bm, 0.18, 0.18, 0.36, 28, (-0.78, 0.0, -3.98), rot_euler=(math.pi * 0.5, 0.0, 0.0), mat_idx=0)
    _add_cyl(bm, 0.19, 0.19, 0.042, 28, (-0.78, -0.19, -3.98), rot_euler=(math.pi * 0.5, 0.0, 0.0), mat_idx=3)
    _add_cyl(bm, 0.19, 0.19, 0.032, 28, (-0.78, 0.19, -3.98), rot_euler=(math.pi * 0.5, 0.0, 0.0), mat_idx=5)

    # Precision Carbon/Titanium Forearm reaching inward toward (-1.52, 0, -4.78)
    _add_cyl(bm, 0.115, 0.092, 1.18, 28, (-1.16, 0.0, -4.40), rot_euler=(0.0, 0.76, 0.0), mat_idx=1)
    _add_cyl(bm, 0.125, 0.125, 0.14, 28, (-1.02, 0.0, -4.24), rot_euler=(0.0, 0.76, 0.0), mat_idx=0)

    # 3-Axis Spherical Wrist + Cyan Laser Cryo-Metrology Scanner + Dual Gold Parallel Servo Grippers
    _add_cyl(bm, 0.098, 0.082, 0.28, 24, (-1.56, 0.0, -4.82), rot_euler=(0.0, 1.08, 0.0), mat_idx=0)
    _add_cyl(bm, 0.088, 0.088, 0.035, 24, (-1.66, 0.0, -4.87), rot_euler=(0.0, 1.08, 0.0), mat_idx=3)
    _add_cyl(bm, 0.056, 0.056, 0.07, 24, (-1.72, 0.0, -4.90), rot_euler=(0.0, 1.08, 0.0), mat_idx=4)
    for gy in (-0.085, 0.085):
        _add_box(bm, (0.24, 0.028, 0.048), (-1.84, gy, -4.96), mat_idx=3)
        _add_box(bm, (0.10, 0.036, 0.068), (-1.72, gy, -4.93), mat_idx=2)

    return tm.finalize_mesh(
        bm,
        "Mesh_6Axis_Overhead_Robotic_Arm",
        materials=[
            mats['titanium'], mats['carbon_fiber'], mats['gunmetal'],
            mats['gold_sma'], mats['emit_cyan'], mats['emit_amber'],
        ],
        smooth=True,
        bevel_width=0.003,
        bevel_segments=2,
    )


def build_vault_hall(mats):
    """Build the underground circular supercomputing hall, sunken cryo pit, radial glass bridges,
    90 liquid-cooled server racks across 3 tiers, 4 optical laser benches, and overhead gantry robots."""
    col_hall = tm.get_or_create_collection("02_Circular_Supercomputing_Vault")
    col_racks = tm.get_or_create_collection("02a_LiquidCooled_Rack_Matrix", col_hall)
    col_opt = tm.get_or_create_collection("02b_Laser_Optical_Platforms", col_hall)
    col_rob = tm.get_or_create_collection("02c_Gantry_Robotics", col_hall)

    # ------------------------------------------------------------------
    # 1. SUNKEN CENTRAL CRYOGENIC COLD-TRAP PIT (R = 0 .. 4.35m, Z = -1.35 .. 0.0m)
    # ------------------------------------------------------------------
    pit_floor = _make_annulus_mesh("Mesh_CryoPit_Base", 0.15, 4.35, -1.45, -1.32, 96, mats['gunmetal'])
    tm.spawn_instance("CryoPit_Base_Floor", pit_floor, col_hall)

    # Glowing Sub-Zero Liquid Nitrogen Cyan Coolant Ring Channels inside Pit
    for idx, (ri, ro, zb, zt) in enumerate([(1.05, 1.38, -1.31, -1.24), (2.45, 2.78, -1.31, -1.24), (3.65, 3.82, -0.55, -0.48)]):
        c_ring = _make_annulus_mesh(f"Mesh_CryoPit_CyanRing_{idx}", ri, ro, zb, zt, 96, mats['emit_cyan'], bevel=0.002)
        tm.spawn_instance(f"CryoPit_Cyan_Coolant_Ring_{idx}", c_ring, col_hall)

    # Concentric Titanium Louver Grilles & Tempered Observation Floor Glass Ring over Pit (R = 2.55 .. 4.25m)
    for g_i in range(6):
        rg = 1.45 + g_i * 0.44
        gr = _make_annulus_mesh(f"Mesh_Pit_Grille_Ring_{g_i}", rg, rg + 0.055, -0.22, -0.14, 96, mats['titanium'], bevel=0.002)
        tm.spawn_instance(f"CryoPit_Grille_Ring_{g_i}", gr, col_hall)

    obs_glass = _make_annulus_mesh("Mesh_Pit_Observation_Glass", 2.52, 4.22, -0.06, -0.015, 96, mats['walkway_glass'], bevel=0.002)
    tm.spawn_instance("CryoPit_Observation_Glass_Deck", obs_glass, col_hall, cast_shadow=False)

    # Heavy Cryogenic LN2 / Helium Manifold Pipes & Bolted Flanges radiating inside Sunken Pit
    pit_pipes = []
    for p_i in range(12):
        a = p_i * 2.0 * math.pi / 12.0
        pts = [
            (1.15 * math.cos(a), 1.15 * math.sin(a), -1.12),
            (2.20 * math.cos(a), 2.20 * math.sin(a), -0.95),
            (3.60 * math.cos(a), 3.60 * math.sin(a), -0.78),
            (4.45 * math.cos(a), 4.45 * math.sin(a), -0.78),
        ]
        pit_pipes.append(pts)
    pp_me = tm.make_multi_spline_mesh("Mesh_CryoPit_LN2_Pipes", pit_pipes, 0.095, mats['titanium'], bevel_res=4, res_u=10)
    tm.spawn_instance("CryoPit_LN2_Manifold_Pipes", pp_me, col_hall)

    # Stepped Pit Rim Curb + Main Cleanroom Floor (R = 4.22 .. 22.5m)
    pit_rim = _make_annulus_mesh("Mesh_CryoPit_Rim_Curb", 4.18, 4.55, -1.32, 0.04, 96, mats['titanium'], bevel=0.005)
    tm.spawn_instance("CryoPit_Titanium_Rim", pit_rim, col_hall)

    main_floor = _make_annulus_mesh("Mesh_Main_Cleanroom_Floor", 4.52, 23.0, -0.25, 0.0, 128, mats['cleanroom_floor'], bevel=0.003)
    tm.spawn_instance("Main_Cleanroom_Floor", main_floor, col_hall)

    # Ultra-thin localized cryo-vapor disc strictly inside sunken pit (Z = -1.25 .. -0.32m; ZERO global hall fog!)
    bm_mist = bmesh.new()
    bmesh.ops.create_cone(bm_mist, cap_ends=True, cap_tris=False, segments=64, radius1=4.05, radius2=4.05, depth=0.88)
    mist_me = tm.finalize_mesh(bm_mist, "Mesh_Local_Pit_Vapor", materials=[mats['pit_mist']], smooth=True)
    tm.spawn_instance("CryoPit_Localized_Cold_Vapor", mist_me, col_hall, loc=(0.0, 0.0, -0.82), cast_shadow=False)

    # ------------------------------------------------------------------
    # 2. SIX RADIAL TEMPERED-GLASS INSPECTION CATWALK BRIDGES
    #    (With Sub-Floor Copper Busbars, Fiber Trays, Titanium Guardrails & Step LEDs)
    # ------------------------------------------------------------------
    # Prototype radial bridge spanning X = 4.35 .. 13.6m (Length = 9.25m, Width = 1.95m)
    bm_br = bmesh.new()
    # Slot 0: titanium, 1: gunmetal, 2: copper, 3: coolant_tube, 4: emit_amber, 5: emit_cyan
    x_mid, b_len = 8.98, 9.26
    # Side structural I-beams
    for sy in (-0.94, 0.94):
        _add_box(bm_br, (b_len, 0.09, 0.22), (x_mid, sy, 0.06), mat_idx=1)
        _add_box(bm_br, (b_len, 0.016, 0.018), (x_mid, sy * 0.94, 0.14), mat_idx=4 if abs(sy) > 0 else 5)
    # Sub-floor visible OFHC Copper Power Busbars & Cyan Fiber-Optic Trays beneath glass deck!
    for by in (-0.48, -0.32, 0.32, 0.48):
        _add_box(bm_br, (b_len - 0.2, 0.065, 0.028), (x_mid, by, 0.03), mat_idx=2)
    for fy in (-0.10, 0.10):
        _add_cyl(bm_br, 0.024, 0.024, b_len - 0.2, 14, (x_mid, fy, 0.04), rot_euler=(0.0, math.pi * 0.5, 0.0), mat_idx=3)
    # Cross ribs + Anti-slip step tread strips every 0.85m
    for k in range(11):
        xk = 4.70 + k * 0.85
        _add_box(bm_br, (0.07, 1.80, 0.06), (xk, 0.0, 0.09), mat_idx=1)
        _add_box(bm_br, (0.04, 1.72, 0.012), (xk, 0.0, 0.175), mat_idx=0)
    # Brushed Titanium Stanchion Posts & Twin Horizontal Handrails (Z = 0.18 .. 1.12m)
    for sy in (-0.93, 0.93):
        _add_cyl(bm_br, 0.026, 0.026, b_len, 16, (x_mid, sy, 1.10), rot_euler=(0.0, math.pi * 0.5, 0.0), mat_idx=0)
        _add_cyl(bm_br, 0.016, 0.016, b_len, 12, (x_mid, sy, 0.66), rot_euler=(0.0, math.pi * 0.5, 0.0), mat_idx=0)
        for k in range(9):
            xk = 4.75 + k * 1.05
            _add_box(bm_br, (0.045, 0.045, 0.96), (xk, sy, 0.62), mat_idx=0)
    br_me = tm.finalize_mesh(
        bm_br, "Mesh_Radial_Catwalk_Frame",
        materials=[mats['titanium'], mats['gunmetal'], mats['copper'], mats['coolant_tube'], mats['emit_amber'], mats['emit_cyan']],
        bevel_width=0.0025,
    )

    bm_bg = bmesh.new()
    _add_box(bm_bg, (b_len - 0.12, 1.76, 0.028), (x_mid, 0.0, 0.152), mat_idx=0)
    # Tempered glass guardrail infills
    for sy in (-0.93, 0.93):
        _add_box(bm_bg, (b_len - 0.25, 0.014, 0.38), (x_mid, sy, 0.87), mat_idx=0)
    bg_me = tm.finalize_mesh(bm_bg, "Mesh_Radial_Catwalk_Glass", materials=[mats['walkway_glass']], bevel_width=0.0015)

    # Place 6 radial catwalk bridges at 0°, 60°, 120°, 180°, 240°, 300°
    for b_i in range(6):
        ang = math.radians(b_i * 60.0)
        tm.spawn_instance(f"Radial_Bridge_Frame_{b_i}", br_me, col_hall, rot=(0.0, 0.0, ang))
        tm.spawn_instance(f"Radial_Bridge_Glass_{b_i}", bg_me, col_hall, rot=(0.0, 0.0, ang), cast_shadow=False)

    # ------------------------------------------------------------------
    # 3. FOUR QUANTUM LASER INTERFEROMETRY PLATFORMS (R = 5.85m)
    #    Positioned at 30°, 150°, 212°, 332° (332° is unobstructed hero foreground for Closeup 02!)
    # ------------------------------------------------------------------
    for o_i, deg in enumerate((30.0, 150.0, 212.0, 332.0)):
        _spawn_optical_bench(col_opt, o_i, 5.85, math.radians(deg), mats)

    # ------------------------------------------------------------------
    # 4. THREE-TIER CIRCULAR GALLERIES & 90 LIQUID-COOLED SERVER RACKS
    # ------------------------------------------------------------------
    rack_me = _build_server_rack_prototype(mats)
    tier_configs = [
        # (tier_idx, z_floor, r_rack, n_racks, has_balcony)
        (0, 0.00, 14.35, 30, False),
        (1, 3.60, 15.10, 30, True),
        (2, 7.20, 15.85, 30, True),
    ]
    for t_idx, zf, r_rk, n_rk, has_bal in tier_configs:
        if has_bal:
            bal = _make_annulus_mesh(f"Mesh_Gallery_Deck_T{t_idx}", r_rk - 2.05, 22.0, zf - 0.24, zf, 128, mats['gunmetal'], bevel=0.005)
            tm.spawn_instance(f"Gallery_Balcony_Deck_T{t_idx}", bal, col_hall)
            # Titanium balcony edge rail + warm/cyan architectural rim light strip + glass balustrade
            rail_t = _make_annulus_mesh(f"Mesh_Gallery_Rail_T{t_idx}", r_rk - 2.06, r_rk - 1.98, zf + 1.02, zf + 1.08, 128, mats['titanium'], bevel=0.002)
            tm.spawn_instance(f"Gallery_Handrail_T{t_idx}", rail_t, col_hall)
            g_bal = _make_annulus_mesh(f"Mesh_Gallery_Glass_T{t_idx}", r_rk - 2.04, r_rk - 2.01, zf + 0.06, zf + 1.01, 128, mats['walkway_glass'], bevel=0.001)
            tm.spawn_instance(f"Gallery_Glass_Balustrade_T{t_idx}", g_bal, col_hall, cast_shadow=False)
            led_mat = mats['emit_cyan'] if t_idx == 1 else mats['emit_amber']
            strip = _make_annulus_mesh(f"Mesh_Gallery_LED_T{t_idx}", r_rk - 2.08, r_rk - 2.04, zf - 0.14, zf - 0.10, 128, led_mat, bevel=0.001)
            tm.spawn_instance(f"Gallery_Edge_LED_T{t_idx}", strip, col_hall)

        # Circular Overhead Liquid-Coolant Ring Main above each rack tier
        pipe_ring = _make_annulus_mesh(f"Mesh_Coolant_RingMain_T{t_idx}", r_rk - 0.22, r_rk - 0.12, zf + 2.86, zf + 2.96, 128, mats['coolant_tube'], bevel=0.002)
        tm.spawn_instance(f"Coolant_RingMain_T{t_idx}", pipe_ring, col_hall)

        for r_i in range(n_rk):
            # Leave slight architectural corridor gaps aligned with 0° and 180° main portals on Tier 0
            ang = (r_i + 0.5) * (2.0 * math.pi / n_rk)
            rx, ry = r_rk * math.cos(ang), r_rk * math.sin(ang)
            # Rack front is +Y -> rotate Z by ang + pi/2 so +Y faces radially inward to (0,0)!
            tm.spawn_instance(
                f"Supercomputer_Rack_T{t_idx}_{r_i:02d}",
                rack_me,
                col_racks,
                loc=(rx, ry, zf),
                rot=(0.0, 0.0, ang + math.pi * 0.5),
            )

    # ------------------------------------------------------------------
    # 5. VAULT OUTER WALL, 24 RADIAL STRUCTURAL RIBS, DOME & GANTRY ROBOTS
    # ------------------------------------------------------------------
    outer_wall = _make_annulus_mesh("Mesh_Vault_Outer_Wall", 18.2, 19.0, -0.2, 12.8, 96, mats['vault_panel'], bevel=0.006)
    tm.spawn_instance("Vault_Outer_Cylindrical_Wall", outer_wall, col_hall)

    ceil_slab = _make_annulus_mesh("Mesh_Vault_Ceiling_Dome", 1.35, 19.0, 12.4, 13.0, 96, mats['gunmetal'], bevel=0.005)
    tm.spawn_instance("Vault_Ceiling_Slab", ceil_slab, col_hall)

    # Concentric Architectural Softbox Ceiling Light Rings (5800K cleanroom studio illumination!)
    for l_i, (r0, r1, z_l) in enumerate([(3.15, 3.75, 11.45), (7.40, 8.05, 11.85), (12.60, 13.15, 12.15)]):
        housing = _make_annulus_mesh(f"Mesh_Softbox_Housing_{l_i}", r0 - 0.12, r1 + 0.12, z_l + 0.04, z_l + 0.28, 128, mats['gunmetal'], bevel=0.004)
        diffuser = _make_annulus_mesh(f"Mesh_Softbox_Diffuser_{l_i}", r0, r1, z_l, z_l + 0.05, 128, mats['emit_softbox'], bevel=0.002)
        tm.spawn_instance(f"Ceiling_Softbox_Housing_{l_i}", housing, col_hall)
        tm.spawn_instance(f"Ceiling_Softbox_Diffuser_{l_i}", diffuser, col_hall, cast_shadow=False)

    # 24 Radial Structural Vault Columns & Overhead Arch Ribs
    bm_rib = bmesh.new()
    _add_box(bm_rib, (0.42, 0.36, 12.5), (17.55, 0.0, 6.20), mat_idx=0)
    _add_box(bm_rib, (14.6, 0.30, 0.44), (10.35, 0.0, 12.18), mat_idx=0)
    _add_box(bm_rib, (4.2, 0.22, 0.85), (15.6, 0.0, 11.75), mat_idx=1)
    rib_me = tm.finalize_mesh(bm_rib, "Mesh_Vault_Radial_Rib", materials=[mats['gunmetal'], mats['titanium']], bevel_width=0.006)
    for k in range(24):
        tm.spawn_instance(f"Vault_Structural_Rib_{k:02d}", rib_me, col_hall, rot=(0.0, 0.0, k * 2.0 * math.pi / 24.0))

    # Overhead Circular Monorail Gantry Track (R = 5.45m, Z = 9.40m) + 3 6-Axis Maintenance Robotic Arms!
    gantry_track = _make_annulus_mesh("Mesh_Overhead_Gantry_Track", 5.24, 5.66, 9.32, 9.62, 128, mats['titanium'], bevel=0.005)
    tm.spawn_instance("Overhead_Robotic_Gantry_Track", gantry_track, col_rob)

    arm_me = _build_robotic_arm_prototype(mats)
    # Place 3 robotic arms at 24° (hero upper-midground in Closeup 02 & right flank in Panorama!), 142°, and 228°
    for a_i, deg in enumerate((24.0, 142.0, 228.0)):
        ang = math.radians(deg)
        tm.spawn_instance(
            f"Overhead_6Axis_Robot_Arm_{a_i}",
            arm_me,
            col_rob,
            loc=(5.45 * math.cos(ang), 5.45 * math.sin(ang), 9.20),
            rot=(0.0, 0.0, ang),
        )

    return col_hall

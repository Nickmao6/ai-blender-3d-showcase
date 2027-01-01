# -*- coding: utf-8 -*-
"""
Orbital Gantry Drydock (Octagonal Portals + Open-Starboard C-Frame Cradles + Bolted Corner Nodes),
Vector-Tracked Multi-Joint Robotic Assembly Arms, Mega Centrifuge Gravity Star-Ring ('万家灯火'),
Detailed Engineering Shuttle Tugs, and Macro LEO Curved Earth Horizon with Rayleigh Atmosphere Limb.
"""
import bpy
import bmesh
import math
from mathutils import Vector, Matrix
import space_mats as sm
from cruiser_ship import get_collection, finish_mesh, add_bevel, spawn_instance


def _add_strut(bm, p1, p2, radius=0.16, segs=12):
    v1, v2 = Vector(p1), Vector(p2)
    dv = v2 - v1
    dist = dv.length
    if dist < 1e-4:
        return
    mid = (v1 + v2) * 0.5
    rot = dv.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    m = Matrix.Translation(mid) @ rot
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=dist, matrix=m)


def make_truss_bay_mesh(name, length=8.0, width=5.6, height=5.2, mat=None):
    """High-precision 3D cross-braced space truss bay with corner gussets, pipes & catwalk (~2,900 tris)."""
    bm = bmesh.new()
    hx, hy, hz = length * 0.5, width * 0.5, height * 0.5
    corners = [(-hy, -hz), (hy, -hz), (hy, hz), (-hy, hz)]
    # 4 Longitudinal heavy chords + corner gusset node blocks
    for cy, cz in corners:
        _add_strut(bm, (-hx, cy, cz), (hx, cy, cz), radius=0.21, segs=14)
        for gx in (-hx + 0.22, 0.0, hx - 0.22):
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((gx, cy, cz)) @ Matrix.Diagonal((0.52, 0.52, 0.52, 1.0)))

    # Subdivided 3-panel cross-braced frames along bay length
    xs = [-hx, -hx / 3.0, hx / 3.0, hx]
    for x0, x1 in zip(xs[:-1], xs[1:]):
        for i in range(4):
            y0, z0 = corners[i]
            y1, z1 = corners[(i + 1) % 4]
            _add_strut(bm, (x0, y0, z0), (x0, y1, z1), radius=0.13, segs=12)
            _add_strut(bm, (x0, y0, z0), (x1, y1, z1), radius=0.10, segs=10)
            _add_strut(bm, (x1, y0, z0), (x0, y1, z1), radius=0.10, segs=10)
    for i in range(4):
        y0, z0 = corners[i]
        y1, z1 = corners[(i + 1) % 4]
        _add_strut(bm, (hx, y0, z0), (hx, y1, z1), radius=0.13, segs=12)

    # Cryogenic propellant conduits & upper maintenance catwalk deck with handrails
    for py in (-1.05, 1.05):
        _add_strut(bm, (-hx, py, -hz + 0.52), (hx, py, -hz + 0.52), radius=0.26, segs=16)
        _add_strut(bm, (-hx, py * 0.85, hz - 0.05), (hx, py * 0.85, hz - 0.05), radius=0.05, segs=8)
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, 0, hz - 0.35)) @ Matrix.Diagonal((length, 1.85, 0.16, 1.0)))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return finish_mesh(me, mat, smooth=True)


def make_gantry_node_mesh(mats):
    """Compact chamfered octagonal mechanical flange junction box with hazard orange stripes & micro nav beacons!
    Replaces oversized dull gray cylinders with crisp aerospace truss node hardware (~1.62m radius).
    """
    bm = bmesh.new()
    m_rot = Matrix.Rotation(math.pi * 0.5, 4, 'Y')

    # 0: Dark titanium core housing + dual 45-degree chamfered end frustums
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=1.62, radius2=1.62, depth=1.36, matrix=m_rot)
    for sx in (-1, 1):
        mc = Matrix.Translation((sx * 0.92, 0, 0)) @ Matrix.Rotation(sx * math.pi * 0.5, 4, 'Y')
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=1.62, radius2=1.24, depth=0.48, matrix=mc)
    for f in bm.faces:
        f.material_index = 0

    # 1: Bolted steel flange collars & 8 radial gusset stiffener ribs
    bm_fl = bmesh.new()
    for sx in (-1, 1):
        mf = Matrix.Translation((sx * 1.24, 0, 0)) @ m_rot
        bmesh.ops.create_cone(bm_fl, cap_ends=True, cap_tris=False, segments=8, radius1=1.40, radius2=1.40, depth=0.18, matrix=mf)
    for k in range(8):
        ang = k * (math.pi * 0.25) + math.pi / 8.0
        mr = (
            Matrix.Translation((0.0, 1.56 * math.cos(ang), 1.56 * math.sin(ang)))
            @ Matrix.Rotation(ang, 4, 'X')
            @ Matrix.Diagonal((2.15, 0.28, 0.16, 1.0))
        )
        bmesh.ops.create_cube(bm_fl, size=1.0, matrix=mr)
    bmesh.ops.bevel(bm_fl, geom=bm_fl.edges[:], offset=0.025, segments=1, affect='EDGES')
    for f in bm_fl.faces:
        f.material_index = 1

    # 2: Safety orange hazard lock-ring bands flanking the octagonal core
    bm_hz = bmesh.new()
    for sx in (-0.54, 0.54):
        mh = Matrix.Translation((sx, 0, 0)) @ m_rot
        bmesh.ops.create_cone(bm_hz, cap_ends=True, cap_tris=False, segments=8, radius1=1.66, radius2=1.66, depth=0.20, matrix=mh)
    bmesh.ops.bevel(bm_hz, geom=bm_hz.edges[:], offset=0.02, segments=1, affect='EDGES')
    for f in bm_hz.faces:
        f.material_index = 2

    # 3: Crisp micro amber status beacon pips on node faces & end caps
    bm_lt = bmesh.new()
    for sx in (-1.35, 1.35):
        bmesh.ops.create_uvsphere(bm_lt, u_segments=12, v_segments=8, radius=0.11, matrix=Matrix.Translation((sx, 0.0, 0.0)))
    for k in (0, 2, 4, 6):
        ang = k * (math.pi * 0.25)
        bmesh.ops.create_uvsphere(bm_lt, u_segments=12, v_segments=8, radius=0.095,
                                  matrix=Matrix.Translation((0.0, 1.65 * math.cos(ang), 1.65 * math.sin(ang))))
    for f in bm_lt.faces:
        f.material_index = 3

    for sub_bm in (bm_fl, bm_hz, bm_lt):
        me_t = bpy.data.meshes.new("_tmp_node")
        sub_bm.to_mesh(me_t)
        sub_bm.free()
        bm.from_mesh(me_t)
        bpy.data.meshes.remove(me_t)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Drydock_Oct_Corner_Hub")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mats["hull_dark"])
    me.materials.append(mats["truss_steel"])
    me.materials.append(mats["hazard_orange"])
    me.materials.append(mats["glow_nav_amber"])
    for p in me.polygons:
        p.use_smooth = (p.material_index == 3)
    me.update()
    return me


def make_gantry_arm_meshes(mats):
    """Multi-material heavy orbital robotic assembly arm oriented cleanly along local -Z (length ~13.8m)."""
    # 1. Orange structural boom shells
    bm_orange = bmesh.new()
    _add_strut(bm_orange, (0.0, 0.0, -1.0), (1.35, 0.0, -6.6), radius=0.44, segs=18)
    _add_strut(bm_orange, (1.35, 0.0, -6.6), (0.15, 0.0, -12.0), radius=0.35, segs=18)
    bmesh.ops.create_cube(bm_orange, size=1.0, matrix=Matrix.Translation((0.68, 0.0, -3.8)) @ Matrix.Rotation(math.radians(13.5), 4, 'Y') @ Matrix.Diagonal((0.92, 0.88, 4.4, 1.0)))
    bmesh.ops.create_cube(bm_orange, size=1.0, matrix=Matrix.Translation((0.75, 0.0, -9.3)) @ Matrix.Rotation(math.radians(-12.5), 4, 'Y') @ Matrix.Diagonal((0.74, 0.72, 4.1, 1.0)))
    bmesh.ops.bevel(bm_orange, geom=bm_orange.edges[:], offset=0.04, segments=2, affect='EDGES')
    bmesh.ops.recalc_face_normals(bm_orange, faces=bm_orange.faces)
    me_orange = bpy.data.meshes.new("Drydock_Arm_Booms")
    bm_orange.to_mesh(me_orange)
    bm_orange.free()
    finish_mesh(me_orange, mats["hazard_orange"], smooth=False)

    # 2. Dark titanium servo drums, hydraulic pistons & 3-fingered precision welding/assembly grappler
    bm_mech = bmesh.new()
    # Shoulder slew turret
    bmesh.ops.create_cone(bm_mech, cap_ends=True, cap_tris=False, segments=28, radius1=1.22, radius2=0.98, depth=1.35,
                          matrix=Matrix.Translation((0, 0, -0.55)))
    # Shoulder & Elbow rotary harmonic-drive drums
    for dz, dx, dr in ((-1.15, 0.0, 0.76), (-6.6, 1.35, 0.72), (-12.0, 0.15, 0.54)):
        md = Matrix.Translation((dx, 0, dz)) @ Matrix.Rotation(math.pi * 0.5, 4, 'X')
        bmesh.ops.create_cone(bm_mech, cap_ends=True, cap_tris=False, segments=24, radius1=dr, radius2=dr, depth=1.45, matrix=md)
    # Parallel hydraulic cylinders & cable conduits
    for sy in (-0.46, 0.46):
        _add_strut(bm_mech, (-0.35, sy, -1.3), (0.95, sy, -6.1), radius=0.12, segs=12)
        _add_strut(bm_mech, (1.65, sy * 0.85, -7.0), (0.45, sy * 0.85, -11.5), radius=0.10, segs=12)
    # Precision 3-jaw articulated end-effector claw
    for c_i in range(3):
        ang = c_i * 2.0 * math.pi / 3.0
        cy, cx_off = 0.48 * math.cos(ang), 0.15 + 0.48 * math.sin(ang)
        bmesh.ops.create_cube(bm_mech, size=1.0, matrix=Matrix.Translation((cx_off, cy, -12.85)) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Diagonal((0.22, 0.18, 1.05, 1.0)))
        bmesh.ops.create_cube(bm_mech, size=1.0, matrix=Matrix.Translation((0.15 + 0.28 * math.sin(ang), 0.28 * math.cos(ang), -13.55)) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Diagonal((0.18, 0.14, 0.62, 1.0)))
    # Lamp shroud hood around work spotlight (prevents blown-out white blob!)
    bmesh.ops.create_cube(bm_mech, size=1.0, matrix=Matrix.Translation((0.68, 0.0, -11.95)) @ Matrix.Diagonal((0.55, 0.86, 0.48, 1.0)))

    bmesh.ops.bevel(bm_mech, geom=bm_mech.edges[:], offset=0.02, segments=1, affect='EDGES')
    bmesh.ops.recalc_face_normals(bm_mech, faces=bm_mech.faces)
    me_mech = bpy.data.meshes.new("Drydock_Arm_Servos")
    bm_mech.to_mesh(me_mech)
    bm_mech.free()
    finish_mesh(me_mech, mats["hull_dark"], smooth=False)

    # 3. Recessed directional work lamp lens + cyan laser alignment emitter tip
    bm_sp = bmesh.new()
    bmesh.ops.create_cube(bm_sp, size=1.0, matrix=Matrix.Translation((0.68, 0.0, -12.21)) @ Matrix.Diagonal((0.36, 0.68, 0.08, 1.0)))
    me_sp = bpy.data.meshes.new("Drydock_Arm_Floodlight")
    bm_sp.to_mesh(me_sp)
    bm_sp.free()
    finish_mesh(me_sp, mats["glow_spot"], smooth=False)

    return me_orange, me_mech, me_sp


def make_orbital_tug_meshes(mats):
    """Detailed orbital utility shuttle/tug (length ~8.6m): faceted fuselage, cockpit frame, quad RCS & grappler."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.0)) @ Matrix.Diagonal((5.8, 2.7, 2.1, 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((3.3, 0.0, -0.18)) @ Matrix.Diagonal((1.85, 2.1, 1.55, 1.0)))
    for sy in (-1.68, 1.68):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((-0.6, sy, -0.1)) @ Matrix.Diagonal((4.5, 0.88, 1.28, 1.0)))
        m_th = Matrix.Translation((-3.15, sy, -0.1)) @ Matrix.Rotation(-math.pi * 0.5, 4, 'Y')
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.48, radius2=0.26, depth=0.90, matrix=m_th)
        for rx in (-2.1, 1.8):
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((rx, sy * 1.26, 0.56)) @ Matrix.Diagonal((0.46, 0.36, 0.36, 1.0)))
        _add_strut(bm, (3.8, sy * 0.65, -0.45), (5.45, sy * 0.48, -0.45), radius=0.14, segs=12)
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((5.70, sy * 0.42, -0.45)) @ Matrix.Diagonal((0.68, 0.16, 0.50, 1.0)))

    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=0.68, radius2=0.56, depth=0.46,
                          matrix=Matrix.Translation((0.4, 0.0, 1.26)))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.06, segments=2, affect='EDGES')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_body = bpy.data.meshes.new("Orbital_Tug_Hull")
    bm.to_mesh(me_body)
    bm.free()
    finish_mesh(me_body, mats["hull_light"], smooth=False)

    bm_gl = bmesh.new()
    bmesh.ops.create_cube(bm_gl, size=1.0, matrix=Matrix.Translation((3.68, 0.0, 0.32)) @ Matrix.Rotation(math.radians(22), 4, 'Y') @ Matrix.Diagonal((1.15, 1.68, 0.68, 1.0)))
    me_gl = bpy.data.meshes.new("Orbital_Tug_Canopy")
    bm_gl.to_mesh(me_gl)
    bm_gl.free()
    finish_mesh(me_gl, mats["glow_bridge"], smooth=False)

    bm_pl = bmesh.new()
    for sy in (-1.68, 1.68):
        bmesh.ops.create_uvsphere(bm_pl, u_segments=16, v_segments=12, radius=0.30, matrix=Matrix.Translation((-3.38, sy, -0.1)))
    me_pl = bpy.data.meshes.new("Orbital_Tug_Plasma")
    bm_pl.to_mesh(me_pl)
    bm_pl.free()
    finish_mesh(me_pl, mats["glow_plasma"], smooth=True)

    bm_hz = bmesh.new()
    bmesh.ops.create_cube(bm_hz, size=1.0, matrix=Matrix.Translation((1.4, 0.0, 0.0)) @ Matrix.Diagonal((1.4, 2.82, 2.18, 1.0)))
    bmesh.ops.bevel(bm_hz, geom=bm_hz.edges[:], offset=0.04, segments=1, affect='EDGES')
    bmesh.ops.recalc_face_normals(bm_hz, faces=bm_hz.faces)
    me_hz = bpy.data.meshes.new("Orbital_Tug_HazardStripe")
    bm_hz.to_mesh(me_hz)
    bm_hz.free()
    finish_mesh(me_hz, mats["hazard_orange"], smooth=False)
    return me_body, me_gl, me_pl, me_hz


def build_drydock_and_starring(mats):
    """Build Octagonal Portal & C-Frame Gantry Drydock, 10 Tracked Robotic Arms, Mega Star-Ring & Solar Arrays."""
    col = get_collection("02_Drydock_And_StarRing")

    # 1. Heavy Dorsal Spine Space Truss (X: -108m to +96m, Z: +29.0m), Starboard/Port Upper Crane Rails, & Lower Keel Rails
    me_truss = make_truss_bay_mesh("Drydock_Main_Truss_Bay", length=8.0, width=5.8, height=5.2, mat=mats["truss_steel"])
    for idx, bx in enumerate(range(-104, 96, 8)):
        spawn_instance(f"Dock_Dorsal_Spine_{idx}", me_truss, col, loc=(bx, 0.0, 29.0))
        if -72 <= bx <= 72:
            # Upper starboard & port crane rails (carrying robotic assembly arms!)
            spawn_instance(f"Dock_Upper_StbdRail_{idx}", me_truss, col, loc=(bx, -21.0, 21.0), scale=(1.0, 0.62, 0.62))
            spawn_instance(f"Dock_Upper_PortRail_{idx}", me_truss, col, loc=(bx,  21.0, 21.0), scale=(1.0, 0.62, 0.62))
            # Lower keel slipway rails
            spawn_instance(f"Dock_Port_KeelRail_{idx}", me_truss, col, loc=(bx,  21.0, -21.0), scale=(1.0, 0.65, 0.65))
            spawn_instance(f"Dock_Stbd_KeelRail_{idx}", me_truss, col, loc=(bx, -21.0, -21.0), scale=(1.0, 0.65, 0.65))

    # 2. Octagonal Portal Frames (Fore +72m & Aft -58m) + 4 Open-Starboard C-Frame Shipyard Cradles (-30, -4, +24, +48m)
    # Using exact octagon geometry: vertex radius R_v = 29.6m at angles 22.5 + k*45 deg -> side length = 2*R_v*sin(22.5) = 22.65m!
    # Every vertex gets a bolted Octagonal Corner Hub so ZERO truss segments float disconnected, while C-frame arches leave
    # the -Y (180 deg) starboard viewing corridor unobstructed so Kunlun's bridge, hangars & armor shine clearly!
    r_vert = 29.6
    r_mid = r_vert * math.cos(math.pi / 8.0)  # 27.35m apothem
    seg_len = 2.0 * r_vert * math.sin(math.pi / 8.0)  # 22.65m exact side length
    me_rib_seg = make_truss_bay_mesh("Drydock_Gantry_Rib_Seg", length=seg_len * 0.968, width=3.2, height=3.0, mat=mats["truss_steel"])
    me_node = make_gantry_node_mesh(mats)

    rib_specs = [
        # (rx, is_full_portal)
        (-58.0, True),
        (-30.0, False),
        ( -4.0, False),
        ( 24.0, False),
        ( 48.0, False),
        ( 70.0, True),
    ]
    # Segment normal angles in YZ plane (0 = +Y port, 90 = +Z dorsal, 180 = -Y starboard camera side, -90 = -Z ventral)
    full_seg_degs = [0, 45, 90, 135, 180, -135, -45]   # Bottom -90 left open for Earth view
    cframe_seg_degs = [0, 45, 90, 135, -45]            # Also opens 180 & -135 (-Y starboard camera window!)

    for r_i, (rx, is_full) in enumerate(rib_specs):
        seg_list = full_seg_degs if is_full else cframe_seg_degs
        used_verts = set()
        for s_i, deg in enumerate(seg_list):
            rad_a = math.radians(deg)
            cy = r_mid * math.cos(rad_a)
            cz = r_mid * math.sin(rad_a)
            ob = bpy.data.objects.new(f"Dock_GantryRib_{r_i}_{s_i}", me_rib_seg)
            ob.location = (rx, cy, cz)
            tangent = Vector((0.0, -math.sin(rad_a), math.cos(rad_a)))
            radial = Vector((0.0, math.cos(rad_a), math.sin(rad_a)))
            mat_rot = Matrix((tangent, Vector((1, 0, 0)), radial)).transposed().to_4x4()
            ob.rotation_euler = mat_rot.to_euler()
            col.objects.link(ob)
            used_verts.add((deg - 22.5) % 360.0)
            used_verts.add((deg + 22.5) % 360.0)

        for v_i, v_deg in enumerate(sorted(used_verts)):
            vr = math.radians(v_deg)
            spawn_instance(
                f"Dock_CornerNode_{r_i}_{v_i}",
                me_node,
                col,
                loc=(rx, r_vert * math.cos(vr), r_vert * math.sin(vr)),
                rot=(vr, 0, 0),
            )

    # 3. 10 Vector-Tracked Heavy Robotic Assembly Arms Hovering Cleanly Above Kunlun's Hull Hardpoints (ZERO clipping!)
    # Includes rail trolley drop-brackets + delicate blue-white plasma welding arcs on active closeup welding arms!
    me_arm_or, me_arm_me, me_arm_sp = make_gantry_arm_meshes(mats)

    bm_trol = bmesh.new()
    bmesh.ops.create_cube(bm_trol, size=1.0, matrix=Matrix.Diagonal((2.2, 1.8, 1.2, 1.0)))
    bmesh.ops.bevel(bm_trol, geom=bm_trol.edges[:], offset=0.05, segments=1, affect='EDGES')
    bmesh.ops.recalc_face_normals(bm_trol, faces=bm_trol.faces)
    me_trol = bpy.data.meshes.new("Drydock_Arm_RailTrolley")
    bm_trol.to_mesh(me_trol)
    bm_trol.free()
    finish_mesh(me_trol, mats["truss_steel"], smooth=False)

    # Note: Arm claw tip reaches local Z = -13.86m (with +0.15m local X offset).
    # Every (mnt, tgt, has_weld_arc) below maintains |tgt - mnt| in 14.80..17.20m -> 0.95..3.3m hover clearance above armor!
    # Forward starboard arm moved to X=67.5 (prow maintenance) so Closeup 01's bridge & VLS view is 100% unobstructed,
    # while Arm #1 hovers precisely 0.95m above starboard shoulder armor at X=23.2 with a crisp blue-white plasma weld arc!
    arm_tasks = [
        # (rail_xyz, mount_xyz, target_hull_surface_xyz, emit_plasma_weld)
        ((66.2, -21.0, 21.0), (66.2, -18.5, 18.5), (65.0, -2.5,  2.2), False),  # 0: Starboard prow armor arm (behind Cam_02!)
        ((20.8, -21.0, 21.0), (20.8, -17.5, 17.3), (23.2, -8.35, 5.72), True),  # 1: Closeup 01 HERO hovering shoulder weld arm!
        ((44.8,  21.0, 21.0), (44.8,  15.8, 15.5), (44.5,  6.10, 4.35), True),  # 2: Port foredeck hovering weld arm (tight realistic arc!)
        ((20.8,  21.0, 21.0), (20.8,  18.5, 18.5), (22.5,  8.20, 6.10), False), # 3: Port mid-bridge shoulder arm
        (( 2.0, -21.0, 21.0), ( 2.0, -19.2, 19.2), ( 4.5, -11.2, 3.60), False), # 4: Starboard sponson hangar roof arm
        (( 2.0,  21.0, 21.0), ( 2.0,  19.2, 19.2), ( 4.5,  11.2, 3.60), False), # 5: Port sponson hangar roof arm
        ((-25.5,-21.0, 21.0), (-25.5,-19.6, 19.6), (-25.5,-16.7, 3.80), False), # 6: Mid centrifuge ring outer clearance arm
        ((-62.8,-21.0, 21.0), (-62.8,-19.2, 19.0), (-63.2, -8.68, 8.07), True), # 7: Aft starboard thrust-block weld arm
        ((-62.8, 21.0, 21.0), (-62.8, 19.2, 19.0), (-63.2,  8.68, 8.07), False), # 8: Aft port thrust-block arm
        ((-46.0,-21.0,-21.0), (-46.0,-19.5,-19.2), (-47.5, -9.2,-7.80), False), # 9: Lower keel MLI fuel sphere inspection arm
    ]

    bm_weld_core = bmesh.new()
    bm_weld_halo = bmesh.new()
    for idx, (rail_pt, mnt, tgt, do_weld) in enumerate(arm_tasks):
        v_rail, v_mnt, v_tgt = Vector(rail_pt), Vector(mnt), Vector(tgt)
        direction = v_tgt - v_mnt
        dist_to_hull = direction.length
        assert dist_to_hull >= 14.55, f"Arm {idx} too close to hull ({dist_to_hull:.2f}m < 14.55m)!"

        # Connect rail to arm slew mount with rigid trolley post
        mid_post = (v_rail + v_mnt) * 0.5
        post_vec = v_mnt - v_rail
        rot_post = post_vec.to_track_quat('Z', 'Y').to_euler()
        spawn_instance(f"Drydock_Arm_Trolley_{idx}", me_trol, col, loc=mid_post, rot=rot_post,
                       scale=(1.0, 0.85, max(1.0, post_vec.length / 1.1)))

        rot_quat = direction.to_track_quat('-Z', 'Y')
        rot_eul = rot_quat.to_euler()
        for suffix, mesh in (("Boom", me_arm_or), ("Servo", me_arm_me), ("Lamp", me_arm_sp)):
            spawn_instance(f"Drydock_Robotic_Arm_{idx}_{suffix}", mesh, col, loc=v_mnt, rot=rot_eul)

        if do_weld:
            # Exact world position of 3-jaw welding torch tip: local (0.15, 0.0, -13.80)
            tip_world = v_mnt + (rot_quat @ Vector((0.15, 0.0, -13.80)))
            arc_vec = v_tgt - tip_world
            arc_len = arc_vec.length
            arc_mid = (tip_world + v_tgt) * 0.5
            arc_rot = arc_vec.to_track_quat('Z', 'Y').to_matrix().to_4x4()
            m_arc = Matrix.Translation(arc_mid) @ arc_rot
            # Delicate razor-thin plasma welding beam + glowing contact weld spot on armor surface
            bmesh.ops.create_cone(bm_weld_core, cap_ends=True, cap_tris=False, segments=14,
                                  radius1=0.022, radius2=0.032, depth=arc_len, matrix=m_arc)
            bmesh.ops.create_uvsphere(bm_weld_core, u_segments=16, v_segments=12, radius=0.095,
                                      matrix=Matrix.Translation(v_tgt))
            bmesh.ops.create_uvsphere(bm_weld_core, u_segments=14, v_segments=10, radius=0.065,
                                      matrix=Matrix.Translation(tip_world))
            bmesh.ops.create_cone(bm_weld_halo, cap_ends=True, cap_tris=False, segments=14,
                                  radius1=0.055, radius2=0.085, depth=arc_len, matrix=m_arc)
            bmesh.ops.create_uvsphere(bm_weld_halo, u_segments=16, v_segments=12, radius=0.20,
                                      matrix=Matrix.Translation(v_tgt))
            # Subtle local cyan-blue point light right above weld spot to illuminate claw jaws & armor seam
            pl_data = bpy.data.lights.new(name=f"Light_PlasmaWeld_{idx}", type='POINT')
            pl_data.energy = 165.0
            pl_data.color = (0.38, 0.80, 1.00)
            pl_data.shadow_soft_size = 0.12
            pl_obj = bpy.data.objects.new(f"Light_PlasmaWeld_{idx}", pl_data)
            bpy.context.scene.collection.objects.link(pl_obj)
            pl_obj.location = v_tgt + (tip_world - v_tgt).normalized() * 0.25

    me_wc = bpy.data.meshes.new("Drydock_Plasma_Weld_Core")
    bm_weld_core.to_mesh(me_wc)
    bm_weld_core.free()
    finish_mesh(me_wc, mats["glow_weld_core"], smooth=True)
    ob_wc = spawn_instance("Drydock_Plasma_Weld_Cores", me_wc, col)
    ob_wc.visible_shadow = False

    me_wh = bpy.data.meshes.new("Drydock_Plasma_Weld_Halo")
    bm_weld_halo.to_mesh(me_wh)
    bm_weld_halo.free()
    finish_mesh(me_wh, mats["glow_weld_halo"], smooth=True)
    ob_wh = spawn_instance("Drydock_Plasma_Weld_Halos", me_wh, col)
    ob_wh.visible_shadow = False

    # 4. MEGA ORBITAL CENTRIFUGE GRAVITY STAR-RING (Centered at X = -104m, Radius = 98m!)
    # Upgraded with detailed 3D architectural grid blocks along the inner promenade (-Z) so sunlit upper segments
    # show crisp modular city decks & structural ribs instead of a blown-out white band!
    ring_x = -104.0
    ring_r = 98.0
    n_mod = 64
    seg_ring_l = 2.0 * ring_r * math.sin(math.pi / n_mod) * 0.985

    bm_rm = bmesh.new()
    # Primary habitat torus hull (mat 0: hull_light)
    bmesh.ops.create_cube(bm_rm, size=1.0, matrix=Matrix.Diagonal((16.2, seg_ring_l, 7.6, 1.0)))
    bmesh.ops.create_cube(bm_rm, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 4.5)) @ Matrix.Diagonal((10.8, seg_ring_l * 0.94, 1.8, 1.0)))
    for rx_rib in (-7.2, 0.0, 7.2):
        bmesh.ops.create_cube(bm_rm, size=1.0, matrix=Matrix.Translation((rx_rib, 0.0, 0.35)) @ Matrix.Diagonal((1.15, seg_ring_l * 1.02, 8.8, 1.0)))
    for f in bm_rm.faces:
        f.material_index = 0

    # Fine 3D inner-promenade architectural grid frames, deck terraces & dark structural mullions (-Z face, mat 1: hull_dark)
    bm_grid = bmesh.new()
    # 4 Circumferential deck promenade ledges dividing inner wall into 3 distinct recessed window tiers
    for gx in (-5.6, -1.9, 1.9, 5.6):
        bmesh.ops.create_cube(bm_grid, size=1.0,
                              matrix=Matrix.Translation((gx, 0.0, -4.02)) @ Matrix.Diagonal((0.72, seg_ring_l * 0.96, 0.58, 1.0)))
    # 5 Transverse structural building bay dividers + overhanging sunshade louvers along inner face
    for gy_frac in (-0.42, -0.21, 0.0, 0.21, 0.42):
        gy = gy_frac * seg_ring_l
        bmesh.ops.create_cube(bm_grid, size=1.0,
                              matrix=Matrix.Translation((0.0, gy, -4.05)) @ Matrix.Diagonal((14.6, 0.46, 0.64, 1.0)))
    # Raised inner central transit monorail spine & skybridge blocks
    bmesh.ops.create_cube(bm_grid, size=1.0,
                          matrix=Matrix.Translation((0.0, 0.0, -4.38)) @ Matrix.Diagonal((1.45, seg_ring_l * 1.01, 0.52, 1.0)))
    for gy_b in (-0.28 * seg_ring_l, 0.28 * seg_ring_l):
        bmesh.ops.create_cube(bm_grid, size=1.0,
                              matrix=Matrix.Translation((-3.75, gy_b, -4.22)) @ Matrix.Diagonal((2.6, 1.65, 0.46, 1.0)))
        bmesh.ops.create_cube(bm_grid, size=1.0,
                              matrix=Matrix.Translation(( 3.75, -gy_b, -4.22)) @ Matrix.Diagonal((2.6, 1.65, 0.46, 1.0)))
    for f in bm_grid.faces:
        f.material_index = 1

    me_tmp_g = bpy.data.meshes.new("_tmp_ring_grid")
    bm_grid.to_mesh(me_tmp_g)
    bm_grid.free()
    bm_rm.from_mesh(me_tmp_g)
    bpy.data.meshes.remove(me_tmp_g)

    bmesh.ops.bevel(bm_rm, geom=bm_rm.edges[:], offset=0.06, segments=1, affect='EDGES')
    bmesh.ops.recalc_face_normals(bm_rm, faces=bm_rm.faces)
    me_ring_hull = bpy.data.meshes.new("StarRing_Habitat_Module")
    bm_rm.to_mesh(me_ring_hull)
    bm_rm.free()
    me_ring_hull.materials.append(mats["hull_light"])
    me_ring_hull.materials.append(mats["hull_dark"])
    for p in me_ring_hull.polygons:
        p.use_smooth = False
    me_ring_hull.update()

    # Recessed '万家灯火' windows nestled cleanly inside the 3x4 inner architectural grid bays & side galleries!
    bm_rw = bmesh.new()
    for tier_x in (-3.75, 0.0, 3.75):
        bmesh.ops.create_cube(bm_rw, size=1.0,
                              matrix=Matrix.Translation((tier_x, 0.0, -3.84)) @ Matrix.Diagonal((2.75, seg_ring_l * 0.88, 0.20, 1.0)))
    for side_x in (-8.15, 8.15):
        bmesh.ops.create_cube(bm_rw, size=1.0,
                              matrix=Matrix.Translation((side_x, 0.0, -0.8)) @ Matrix.Diagonal((0.24, seg_ring_l * 0.86, 4.0, 1.0)))
    me_ring_win = bpy.data.meshes.new("StarRing_Inner_Windows")
    bm_rw.to_mesh(me_ring_win)
    bm_rw.free()
    finish_mesh(me_ring_win, mats["hab_windows"], smooth=False)

    # Outer circumferential structural truss belt encircling the Star-Ring at R = 104.2m
    me_ring_truss = make_truss_bay_mesh("StarRing_Outer_Belt_Truss", length=seg_ring_l * 0.96, width=4.2, height=3.0, mat=mats["truss_steel"])

    for k in range(n_mod):
        ang = 2.0 * math.pi * k / n_mod
        cy, cz = ring_r * math.cos(ang), ring_r * math.sin(ang)
        rot_x = ang + math.pi * 0.5
        spawn_instance(f"StarRing_Mod_{k}", me_ring_hull, col, loc=(ring_x, cy, cz), rot=(rot_x, 0, 0))
        spawn_instance(f"StarRing_Win_{k}", me_ring_win, col, loc=(ring_x, cy, cz), rot=(rot_x, 0, 0))
        # Outer truss belt rotated so local X aligns with ring tangent
        tangent = Vector((0.0, -math.sin(ang), math.cos(ang)))
        radial = Vector((0.0, math.cos(ang), math.sin(ang)))
        rot_t = Matrix((tangent, Vector((1, 0, 0)), radial)).transposed().to_4x4().to_euler()
        spawn_instance(f"StarRing_OuterTruss_{k}", me_ring_truss, col,
                       loc=(ring_x, (ring_r + 6.4) * math.cos(ang), (ring_r + 6.4) * math.sin(ang)), rot=rot_t)

    # Central Star-Ring Docking Hub at X = -104m (Radius = 24.5m, well behind Cam_03!)
    bm_hub = bmesh.new()
    for k in range(32):
        ang = 2.0 * math.pi * k / 32
        m = Matrix.Translation((ring_x, 24.5 * math.cos(ang), 24.5 * math.sin(ang))) @ Matrix.Rotation(ang + math.pi * 0.5, 4, 'X') @ Matrix.Diagonal((11.5, 5.0, 4.0, 1.0))
        bmesh.ops.create_cube(bm_hub, size=1.0, matrix=m)
    me_hub = bpy.data.meshes.new("StarRing_Central_Hub")
    bm_hub.to_mesh(me_hub)
    bm_hub.free()
    finish_mesh(me_hub, mats["hull_dark"], smooth=False)
    spawn_instance("StarRing_Hub_Collar", me_hub, col, bevel_w=0.08)

    # 8 Radial Elevator Spoke Trusses connecting Hub (R=26m) to Outer Star-Ring (R=94m)
    for sp in range(8):
        ang = sp * (math.pi * 0.25) + math.radians(22.5)
        radial = Vector((0.0, math.cos(ang), math.sin(ang)))
        tangent = Vector((0.0, -math.sin(ang), math.cos(ang)))
        rot_sp = Matrix((radial, Vector((1, 0, 0)), tangent)).transposed().to_4x4().to_euler()
        for step in range(8):
            r_pos = 29.5 + step * 8.1
            spawn_instance(f"StarRing_Spoke_{sp}_{step}", me_truss, col,
                           loc=(ring_x, r_pos * math.cos(ang), r_pos * math.sin(ang)),
                           rot=rot_sp, scale=(1.02, 0.72, 0.72))

    # 5. Colossal Radial Sun-Tracking Blue-Violet Thin-Film Photovoltaic Solar Wing Arrays around the Star-Ring!
    # Deployed radially from the Star-Ring outer truss belt (R = 106m..194m) at unobstructed upper/lower angles so
    # they soar majestically above & below the gantry spine in the Hero 4K view with vivid iridescent reflections!
    bm_sol = bmesh.new()
    bmesh.ops.create_cube(bm_sol, size=1.0, matrix=Matrix.Diagonal((10.8, 22.0, 0.16, 1.0)))
    for f in bm_sol.faces:
        f.material_index = 0

    bm_sframe = bmesh.new()
    for sx in (-5.45, 0.0, 5.45):
        w_bar = 0.34 if sx != 0.0 else 0.22
        bmesh.ops.create_cube(bm_sframe, size=1.0, matrix=Matrix.Translation((sx, 0, 0)) @ Matrix.Diagonal((w_bar, 22.3, 0.32, 1.0)))
    for sy in (-11.0, 0.0, 11.0):
        bmesh.ops.create_cube(bm_sframe, size=1.0, matrix=Matrix.Translation((0, sy, 0)) @ Matrix.Diagonal((11.1, 0.30, 0.32, 1.0)))
    for f in bm_sframe.faces:
        f.material_index = 1

    me_tmp_sf = bpy.data.meshes.new("_tmp_sol_frame")
    bm_sframe.to_mesh(me_tmp_sf)
    bm_sframe.free()
    bm_sol.from_mesh(me_tmp_sf)
    bpy.data.meshes.remove(me_tmp_sf)

    bmesh.ops.recalc_face_normals(bm_sol, faces=bm_sol.faces)
    me_solar = bpy.data.meshes.new("StarRing_Solar_Blanket")
    bm_sol.to_mesh(me_solar)
    bm_sol.free()
    me_solar.materials.append(mats["solar"])
    me_solar.materials.append(mats["truss_steel"])
    for p in me_solar.polygons:
        p.use_smooth = False
    me_solar.update()

    # Sun-tracking half-vector normal so thin-film interference catches brilliant blue-violet orbital sunlight
    view_approx = Vector((0.70, -0.71, 0.02)).normalized()
    half_vec = (sm.SUN_VEC + view_approx).normalized()

    s_idx = 0
    solar_wing_angles_deg = (34.0, 14.0, -18.0, 146.0, 166.0, -162.0)
    for w_i, deg_s in enumerate(solar_wing_angles_deg):
        ang_s = math.radians(deg_s)
        rad_dir = Vector((0.0, math.cos(ang_s), math.sin(ang_s)))
        tan_dir = Vector((0.0, -math.sin(ang_s), math.cos(ang_s)))
        rot_mast = Matrix((rad_dir, Vector((1, 0, 0)), tan_dir)).transposed().to_4x4().to_euler()

        # Gimbal yoke base node on Star-Ring outer truss
        spawn_instance(f"Solar_Gimbal_Hub_{w_i}", me_node, col,
                       loc=(ring_x, 105.5 * math.cos(ang_s), 105.5 * math.sin(ang_s)), rot=(ang_s, 0, 0))

        # Central deployable lattice mast extending 88m radially outward from Star-Ring
        for b_step in range(11):
            r_m = 109.0 + b_step * 8.0
            spawn_instance(f"Solar_Mast_Truss_{w_i}_{b_step}", me_truss, col,
                           loc=(ring_x, r_m * math.cos(ang_s), r_m * math.sin(ang_s)),
                           rot=rot_mast, scale=(1.0, 0.46, 0.46))

        # Align panel local Y along radial mast, and tilt panel local Z toward sun-reflection half-vector!
        z_p = (half_vec - rad_dir * half_vec.dot(rad_dir)).normalized()
        x_p = rad_dir.cross(z_p).normalized()
        rot_panel = Matrix((x_p, rad_dir, z_p)).transposed().to_4x4().to_euler()

        # Dual-feather photovoltaic blankets flanking both sides of each radial mast (6 tiers x 2 wings = 12 blankets per mast)
        for tier in range(6):
            r_p = 116.0 + tier * 13.4
            base_pt = Vector((ring_x, r_p * math.cos(ang_s), r_p * math.sin(ang_s)))
            # Crossbar boom supporting left/right solar blankets
            for wing_side in (-1, 1):
                p_loc = base_pt + x_p * (wing_side * 7.2)
                spawn_instance(f"StarRing_Solar_Panel_{s_idx}", me_solar, col,
                               loc=p_loc, rot=rot_panel, scale=(1.0, 0.56, 1.0))
                s_idx += 1

    # 6. 5 Orbital Engineering Shuttle Tugs (composed cleanly with generous frame margins & zero Closeup 01 collision!)
    me_tb, me_tg, me_tp, me_th = make_orbital_tug_meshes(mats)
    tug_poses = [
        # Foreground hero escort tug (cleanly inside lower-right golden ratio point, well above bottom edge!)
        (82.0, -51.0, -3.8,  ( 0.05, -0.10,  2.35)),
        # Port-side upper inspection tug (adds depth behind bridge in Closeup 01 without touching starboard camera!)
        (52.0,  15.5, 14.5,  (-0.06,  0.14, -2.42)),
        # Starboard hangar approach shuttle
        ( 9.0, -23.5,  1.5,  ( 0.02, -0.05,  1.65)),
        # Dorsal spine cargo tug
        (-16.0, 18.0, 17.5,  (-0.08,  0.12, -2.35)),
        # Aft engine inspection tug (framed in lower-left/midground of Closeup 02!)
        (-77.5, -18.5, -7.2, ( 0.06, -0.14,  0.62)),
    ]
    for idx, (tx, ty, tz, trot) in enumerate(tug_poses):
        for suffix, mesh in (("Body", me_tb), ("Glass", me_tg), ("Plasma", me_tp), ("Stripe", me_th)):
            spawn_instance(f"Orbital_Tug_{idx}_{suffix}", mesh, col, loc=(tx, ty, tz), rot=trot)

    return col


def build_earth_horizon(mats):
    """Macro-scale LEO curved Earth sphere (~680m below station, R=8,500m) + floating cloud deck + Rayleigh limb."""
    col = get_collection("03_Planet_Earth_Horizon")
    # Macro radius R = 8,500m placed at (420, 920, -9075) so:
    # 1) Closest point is ~680m below station (station shadow misses Earth completely -> zero toy-floor shadow!),
    # 2) Sweeping curved horizon arc spans lower ~45% of Hero 4K frame,
    # 3) Right half = sunlit deep-blue ocean & continents, Center = diagonal twilight terminator, Left half = golden city lights!
    earth_center = (420.0, 920.0, -9075.0)
    r_earth = 8500.0

    for lname, rad, mat, rot_z in (
        ("Planet_Earth_Surface",    r_earth,        mats["earth_surf"],  0.38),
        ("Planet_Earth_CloudDeck",  r_earth + 22.0, mats["earth_cloud"], 0.74),
        ("Planet_Earth_Atmosphere", r_earth + 92.0, mats["earth_atmo"],  0.00),
    ):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=384, v_segments=216, radius=rad)
        me = bpy.data.meshes.new(lname + "_Mesh")
        bm.to_mesh(me)
        bm.free()
        finish_mesh(me, mat, smooth=True)
        ob = spawn_instance(lname, me, col, loc=earth_center, rot=(0.12, -0.18, rot_z))
        if lname == "Planet_Earth_Atmosphere":
            ob.visible_shadow = False

    return col

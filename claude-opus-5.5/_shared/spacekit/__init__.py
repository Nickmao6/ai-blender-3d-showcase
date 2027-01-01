# spacekit — claude建模 共享建模工具包（Blender 4.5 / Cycles）
# 用法（在 build_xxx.py 中）:
#   import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_shared"))
#   import spacekit as sk
from . import nodes, mat_hull, materials, materials2, world, view, core, export, geo, parts
from .core import cli, reset, setup_render, render_still, face_stats, save_blend, write_stats, GpuLock, ROOT
from .export import export_glb
from .world import space_world, sun, area, three_point
from .view import camera, compositor
from .materials import hull, simple, emission, mli_foil
from .materials2 import solar_cells, window, nozzle, engine_glow, rock, glass
from .geo import (coll, obj_from_bm, mat_frame, bm_cyl, bm_box, bm_sphere, bm_lathe, lathe, loft,
                  chamfer_rect, mod_bevel, mod_subsurf, mod_weighted, mod_solidify, hard, TAU)
from .parts import (place, truss, ring_pts, line_pts, rivets, bell_nozzle, dish, solar_wing,
                    radiator, text_decal)
from .pipeline import finish, model_objects

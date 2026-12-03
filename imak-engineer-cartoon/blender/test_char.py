import sys, os, math, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from character import Character, IDLE, walk, D2R
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
ch = Character()
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.6, 0.7, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.5
def area(loc, energy, size):
    bpy.ops.object.light_add(type="AREA", location=loc); l = bpy.context.object; l.data.energy = energy; l.data.size = size
    d = -__import__("mathutils").Vector(loc); l.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); return l
area((-2, -3, 3), 500, 2); area((2.5, -1, 2), 200, 2); area((0, 3, 3), 300, 1)
bpy.ops.mesh.primitive_plane_add(size=20); 
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 50
sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 480, 600
sc.view_settings.view_transform = "AgX"
out = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp"
poses = {"idle": dict(IDLE), "walk": walk(0.25), "thumb": {**IDLE, "shR": (-70, 0, -20), "elR": (-80, 0, 0), "face": {"winkL": 1, "mouth": "grin", "brow": 0.01}},
         "surprise": {**IDLE, "shL": (0, 60, 0), "shR": (0, -60, 0), "elL": (-60, 0, 0), "elR": (-60, 0, 0), "face": {"mouth": "O", "brow": 0.03, "eyeScale": 1.2}}}
views = [((0, -3.2, 1.0), "front"), ((2.0, -2.5, 1.2), "q")]
import mathutils
for n, P in poses.items():
    ch.pose(P)
    for loc, vn in views:
        if n != "idle" and vn == "q": continue
        cam.location = loc; d = mathutils.Vector((0, 0, 0.75)) - mathutils.Vector(loc)
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = f"{out}/c_{n}_{vn}.png"; bpy.ops.render.render(write_still=True)

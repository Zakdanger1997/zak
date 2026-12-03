"""The 3 A.M. Call: five animated shots of the iMak-Engineer (character.py) in Blender/Cycles.

  1 bedroom   phone buzzes at night, he wakes and sits up in alarm
  2 run       he sprints down the dark factory aisle towards a smoking gearbox
  3 detective he inspects the broken gearbox with a magnifying glass: lightbulb moment
  4 install   he carries in the red i.Mak IR geared motor (real model, imak-drive-handbook/models/iram.glb), locks it in:
              golden flash, conveyor starts, beacon turns green
  5 thumbs    sunrise: line running, he turns to camera, thumbs up and wink

Usage: python3 shots.py --shot 2 [--frames 0-119] [--still 0,60] [--res 720x900] [--samples 20]
Frames go to ../video3d/render/shot<N>/####.png (24 fps).
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from character import (D2R, IDLE, Character, blend, box, cyl, link, mat, sphere, srgb,  # noqa: E402
                       torus, walk)

A = sys.argv
arg = lambda k, d=None: A[A.index(k) + 1] if k in A else d
FPS = 24
SHOT = int(arg("--shot", "1"))
DUR = {1: 5.0, 2: 5.0, 3: 5.5, 4: 6.0, 5: 5.0}
N = int(DUR[SHOT] * FPS)
ROOT = os.path.join(HERE, "..")
GLB = os.path.join(ROOT, "..", "imak-drive-handbook", "models", "iram.glb")

cl = lambda x, a=0.0, b=1.0: max(a, min(b, x))
ramp = lambda t, a, b: cl((t - a) / (b - a))
ease = lambda x: x * x * (3 - 2 * x)
def back(x, s=1.7):  # ease-out with overshoot
    x -= 1
    return x * x * ((s + 1) * x + s) + 1
noise = lambda t, s=0: math.sin(t * 37.1 + s) * 0.5 + math.sin(t * 23.7 + s * 3) * 0.3 + math.sin(t * 61.3 + s * 5) * 0.2


# ---------------------------------------------------------------- scene helpers
def area(loc, target, energy, size, color=(1, 1, 1), shape="SQUARE", sy=None):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object
    l.data.energy, l.data.size, l.data.color = energy, size, color
    l.data.shape = shape
    if sy:
        l.data.size_y = sy
    l.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return l


def point(loc, energy, color=(1, 1, 1), r=0.05):
    bpy.ops.object.light_add(type="POINT", location=loc)
    l = bpy.context.object
    l.data.energy, l.data.color, l.data.shadow_soft_size = energy, color, r
    return l


def spot(loc, target, energy, color, angle=40):
    bpy.ops.object.light_add(type="SPOT", location=loc)
    l = bpy.context.object
    l.data.energy, l.data.color, l.data.spot_size = energy, color, angle * D2R
    l.data.spot_blend = 0.5
    l.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return l


def world(rgb, strength):
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (*srgb(rgb), 1)
    bg.inputs[1].default_value = strength


def camera(lens=35, fstop=2.8):
    bpy.ops.object.camera_add()
    cam = bpy.context.object
    bpy.context.scene.camera = cam
    cam.data.lens = lens
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = fstop
    cam.data.sensor_width = 36
    return cam


def aim(cam, loc, tgt, f):
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.focus_distance = (Vector(tgt) - Vector(loc)).length
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_euler", frame=f)
    cam.data.dof.keyframe_insert("focus_distance", frame=f)


def key_emit(m, strength, f, color=None):
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Emission Strength"].default_value = strength
    p.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    if color:
        p.inputs["Emission Color"].default_value = (*srgb(color), 1)
        p.inputs["Emission Color"].keyframe_insert("default_value", frame=f)


def key_light(l, energy, f, color=None):
    l.data.energy = energy
    l.data.keyframe_insert("energy", frame=f)
    if color:
        l.data.color = color
        l.data.keyframe_insert("color", frame=f)


def keyob(o, f, loc=None, rot=None, scale=None):
    if loc is not None:
        o.location = loc
        o.keyframe_insert("location", frame=f)
    if rot is not None:
        o.rotation_euler = [r * D2R for r in rot]
        o.keyframe_insert("rotation_euler", frame=f)
    if scale is not None:
        o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
        o.keyframe_insert("scale", frame=f)


def parent(o, p):
    mw = o.matrix_world.copy()
    o.parent = p
    o.matrix_world = mw


# ---------------------------------------------------------------- materials (shared)
M = {}


def materials():
    M["concrete"] = mat("concrete", (118, 118, 116), 0.82, bump=0.15, bump_scale=8)
    M["wall"] = mat("wall", (70, 82, 100), 0.85)
    M["steel"] = mat("painted steel", (60, 92, 130), 0.45, coat=0.3)
    M["frame"] = mat("frame grey", (95, 98, 104), 0.4, metal=0.6)
    M["roller"] = mat("roller", (190, 192, 196), 0.25, metal=1.0)
    M["belt"] = mat("belt", (28, 28, 30), 0.7)
    M["card"] = mat("cardboard", (184, 136, 84), 0.75, bump=0.05, bump_scale=60)
    M["tape"] = mat("tape", (200, 160, 110), 0.3, coat=0.5)
    M["grey"] = mat("old gearbox", (122, 126, 130), 0.55, metal=0.2, bump=0.25, bump_scale=20)
    M["crack"] = mat("crack glow", (20, 10, 5), 0.6, emit=((255, 90, 20), 6.0))
    M["smoke"] = mat("smoke", (40, 40, 42), 0.9)
    sp = M["smoke"].node_tree.nodes["Principled BSDF"]
    sp.inputs["Alpha"].default_value = 0.55
    M["beacon"] = mat("beacon", (255, 150, 20), 0.2, emit=((255, 140, 10), 0.0))
    M["red"] = mat("i.Mak red", (178, 10, 16), 0.38, coat=1.0)
    M["shaft"] = mat("shaft steel", (205, 208, 212), 0.18, metal=1.0)
    M["gold"] = mat("gold", (255, 196, 80), 0.2, metal=1.0)
    M["glassL"] = mat("lens glass", (255, 255, 255), 0.0)
    M["glassL"].node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 1.0
    M["wood"] = mat("wood", (120, 76, 44), 0.55, bump=0.1, bump_scale=30)
    M["flash"] = mat("flash", (255, 220, 120), 0.5, emit=((255, 210, 110), 0.0))
    M["bulb"] = mat("bulb", (255, 240, 180), 0.2, emit=((255, 230, 140), 0.0))
    M["lamp"] = mat("lamp panel", (240, 245, 255), 0.4, emit=((225, 235, 255), 8.0))
    M["window"] = mat("window", (200, 220, 255), 0.4, emit=((150, 175, 230), 1.5))


# ---------------------------------------------------------------- factory set
FACT = {}


def factory(warm=False):
    """Aisle along Y (camera usually at -Y looking +Y). Conveyor on the right at x=1.3, belt top z=0.78."""
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 10, 0))
    link(bpy.context.object, None, (0, 10, 0), m=M["concrete"], smooth=False)
    # back wall with tall windows
    w = box("backwall", (40, 0.3, 9))
    link(w, None, (0, 16, 4.5), m=M["wall"], smooth=False)
    for i in range(-3, 4):
        win = box(f"win{i}", (2.2, 0.1, 3.6))
        link(win, None, (i * 3.4, 15.8, 4.4), m=M["window"], smooth=False)
    # side walls (far) for bounce
    for x in (-7, 7):
        sw = box(f"side{x}", (0.3, 40, 9))
        link(sw, None, (x, 6, 4.5), m=M["wall"], smooth=False)
    # columns + overhead lamps
    for y in range(-4, 16, 4):
        for x in (-2.4, 3.2):
            c = box(f"col{x}_{y}", (0.25, 0.25, 7))
            link(c, None, (x, y, 3.5), m=M["steel"], smooth=False)
        lp = box(f"lamp{y}", (1.6, 0.25, 0.06))
        link(lp, None, (0.4, y, 4.2), m=M["lamp"], smooth=False)
    # conveyor
    X, Z, L0, L1 = 1.3, 0.78, -3.2, 13.0
    for side in (-0.36, 0.36):
        r = box(f"rail{side}", (0.06, L1 - L0, 0.16), bevel=0.01)
        link(r, None, (X + side, (L0 + L1) / 2, Z - 0.02), m=M["steel"], smooth=False)
    for y in [L0 + 0.2 + 1.6 * i for i in range(int((L1 - L0) / 1.6))]:
        for side in (-0.33, 0.33):
            lg = box(f"leg{y}{side}", (0.06, 0.06, Z - 0.1))
            link(lg, None, (X + side, y, (Z - 0.1) / 2), m=M["frame"], smooth=False)
    rollers = []
    base = cyl("roller0", 0.035, 0.66, 16)
    link(base, None, (X, L0 + 0.15, Z - 0.03), rot=(0, 90, 0), m=M["roller"])
    rollers.append(base)
    y = L0 + 0.15
    while y < L1 - 0.2:
        y += 0.17
        o = base.copy()
        bpy.context.scene.collection.objects.link(o)
        o.location = (X, y, Z - 0.03)
        rollers.append(o)
    FACT["rollers"] = rollers
    # boxes on the belt
    boxes = []
    for i, y in enumerate([0.6, 2.4, 4.0, 6.1, 7.9, 9.6, 11.4]):
        s = (0.42 + 0.06 * (i % 3), 0.42 + 0.05 * (i % 2), 0.32 + 0.06 * (i % 3))
        b = box(f"carton{i}", s, bevel=0.012)
        link(b, None, (X + 0.02 * (i % 2), y, Z + 0.005 + s[2] / 2), rot=(0, 0, 6 * ((i % 3) - 1)), m=M["card"], smooth=False)
        t = box(f"tape{i}", (s[0] + 0.005, 0.07, s[2] + 0.004))
        link(t, b, (0, 0, 0), m=M["tape"], smooth=False)
        b["y0"] = y
        boxes.append(b)
    FACT["boxes"] = boxes
    # pallets / racks on the left for depth
    for i, y in enumerate([1.5, 5.5, 9.5, 13.0]):
        pal = box(f"pallet{i}", (1.1, 1.1, 0.14), bevel=0.01)
        link(pal, None, (-3.6, y, 0.07), m=M["wood"], smooth=False)
        for j in range(4):
            b = box(f"stack{i}{j}", (0.5, 0.5, 0.4), bevel=0.01)
            link(b, None, (-3.6 + 0.26 * (1 - 2 * (j % 2)), y + 0.26 * (1 - 2 * (j // 2)), 0.34 + 0.4 * (j == 3)), m=M["card"], smooth=False)
    # drive station at the near end of the conveyor
    ped = box("pedestal", (0.5, 0.45, 0.42), bevel=0.02)
    link(ped, None, (0.72, -2.6, 0.21), m=M["frame"], smooth=False)
    FACT["mount"] = Vector((0.72, -2.6, 0.42))
    # beacon on a post
    post = cyl("beaconPost", 0.03, 1.7, 12)
    link(post, None, (0.55, -1.75, 0.85), m=M["frame"])
    bc = cyl("beaconBase", 0.07, 0.06, 20)
    link(bc, None, (0.55, -1.75, 1.72), m=M["frame"])
    dome = sphere("beaconDome", 0.075, 24)
    link(dome, None, (0.55, -1.75, 1.78), scale=(1, 1, 1.3), m=M["beacon"])
    FACT["beacon"] = spot((0.55, -1.75, 1.8), (2.5, -1.75, 1.2), 0, (1.0, 0.55, 0.1), 50)
    FACT["beaconPt"] = point((0.55, -1.85, 1.8), 0, (1.0, 0.5, 0.1), 0.08)
    # lights
    if warm:
        world((255, 196, 140), 0.35)
        bpy.ops.object.light_add(type="SUN", location=(0, 20, 10))
        sun = bpy.context.object
        sun.data.energy, sun.data.color, sun.data.angle = 5.5, (1.0, 0.72, 0.42), 2 * D2R
        sun.rotation_euler = (Vector((0.6, -1.0, -0.35))).to_track_quat("-Z", "Y").to_euler()
        M["window"].node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (*srgb((255, 205, 150)), 1)
        M["window"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 6.0
        area((-1.5, -4.5, 2.2), (0.3, -1.5, 0.9), 220, 2.5, (1.0, 0.86, 0.72))
    else:
        world((40, 55, 85), 0.25)
        for y in range(-4, 16, 4):
            area((0.4, y, 4.1), (0.4, y, 0), 260, 1.6, (0.8, 0.88, 1.0), "RECTANGLE", 0.4)
        area((-2.5, -5, 2.5), (0.5, -1, 0.8), 160, 3, (0.55, 0.7, 1.0))
        area((3, 2, 2.5), (0.5, -1, 0.8), 120, 2, (0.5, 0.6, 1.0))


def broken_gearbox():
    g = bpy.data.objects.new("brokenGB", None)
    bpy.context.scene.collection.objects.link(g)
    g.location = FACT["mount"]
    body = box("gbBody", (0.36, 0.3, 0.28), bevel=0.03)
    link(body, g, (0, 0, 0.14), m=M["grey"], smooth=False)
    mot = cyl("gbMotor", 0.11, 0.3, 24)
    link(mot, g, (-0.3, 0, 0.13), rot=(0, 90, 0), m=M["grey"])
    sh = cyl("gbShaft", 0.025, 0.2, 12)
    link(sh, g, (0.25, 0, 0.15), rot=(0, 90, 0), m=M["shaft"])
    for i, (x, z, r, l) in enumerate([(0.03, 0.19, 35, 0.16), (-0.06, 0.12, -40, 0.13), (0.08, 0.08, 70, 0.11), (-0.02, 0.22, -10, 0.09)]):
        c = box(f"crack{i}", (l, 0.012, 0.012))
        link(c, g, (x, -0.152, z), rot=(0, r, 0), m=M["crack"], smooth=False)
    FACT["broken"] = g
    return g


def smoke_puffs(src, n=10, t0=0.0, t1=99.0, rise=1.4, life=2.2):
    """Cartoon smoke: dark translucent spheres rising, growing and drifting from src."""
    puffs = []
    for i in range(n):
        p = sphere(f"puff{i}", 0.1, 16)
        link(p, None, src, m=M["smoke"])
        puffs.append(p)
    def update(t, f):
        for i, p in enumerate(puffs):
            age = (t - t0 + i * life / n) % life
            k = age / life
            on = 1.0 if t0 <= t <= t1 else 0.0
            s = (0.05 + 0.28 * k) * (1 - k * k) * on + 1e-4
            loc = Vector(src) + Vector((0.12 * math.sin(i * 1.7 + t), 0.08 * math.cos(i * 2.3), rise * k))
            keyob(p, f, loc=loc, scale=s)
    return update


def gearmotor(scale=0.6):
    """Real i.Mak IR geared motor (STEP-derived GLB), recoloured, length laid along +X."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=GLB)
    parts = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    g = bpy.data.objects.new("iram", None)
    bpy.context.scene.collection.objects.link(g)
    holder = bpy.data.objects.new("iramAlign", None)
    bpy.context.scene.collection.objects.link(holder)
    holder.parent = g
    for o in parts:
        o.parent = holder
        o.data.materials.clear()
        o.data.materials.append(M["red"] if "paint" in o.name else M["shaft"])
        for pl in o.data.polygons:
            pl.use_smooth = True
        md = o.modifiers.new("ws", "WEIGHTED_NORMAL")
    # centre the bounding box on the holder and lay the long (Z) axis along X
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in parts for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    c = (mn + mx) / 2
    for o in parts:
        o.location -= c
    holder.rotation_euler = (0, 90 * D2R, 0)
    holder.scale = (scale,) * 3
    FACT["iram_half"] = (mx - mn).y * scale / 2   # half height after laying down (Y extent becomes vertical? keep rough)
    return g


def magnifier():
    g = bpy.data.objects.new("magnifier", None)
    bpy.context.scene.collection.objects.link(g)
    rim = torus("magRim", 0.075, 0.011)
    link(rim, g, (0, 0, 0.0), rot=(90, 0, 0), m=M["gold"])
    gl = cyl("magGlass", 0.072, 0.008, 32)
    link(gl, g, (0, 0, 0), rot=(90, 0, 0), m=M["glassL"])
    h = cyl("magHandle", 0.016, 0.16, 12)
    link(h, g, (0, 0, -0.15), m=M["wood"])
    return g


# ---------------------------------------------------------------- shots
def shot1(ch, cam):
    """Bedroom at night."""
    world((20, 28, 55), 0.15)
    M["sheet"] = mat("sheet", (225, 230, 240), 0.8, sheen=0.5)
    M["duvet"] = mat("duvet", (60, 92, 160), 0.85, sheen=0.6, bump=0.08, bump_scale=12)
    M["bedwood"] = mat("bed wood", (92, 60, 40), 0.5)
    M["floor"] = mat("floor", (110, 80, 58), 0.5, bump=0.05, bump_scale=6)
    M["room"] = mat("room wall", (78, 92, 128), 0.9)
    M["blind"] = mat("blinds", (225, 225, 220), 0.6)
    M["phone"] = mat("phone", (12, 12, 14), 0.2, coat=1.0)
    M["screen"] = mat("screen", (0, 0, 0), 0.2, emit=((255, 255, 255), 0.0))
    st = M["screen"].node_tree
    img = st.nodes.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(os.path.join(HERE, "phone_screen.png"))
    st.links.new(img.outputs["Color"], st.nodes["Principled BSDF"].inputs["Emission Color"])
    bpy.ops.mesh.primitive_plane_add(size=12)
    link(bpy.context.object, None, (0, 0, 0), m=M["floor"], smooth=False)
    for loc, sc in (((0, 2.2, 1.6), (8, 0.1, 3.2)), ((-2.6, 0, 1.6), (0.1, 8, 3.2)), ((2.8, 0, 1.6), (0.1, 8, 3.2))):
        w = box("rw", sc)
        link(w, None, loc, m=M["room"], smooth=False)
    # window with blinds on the back wall, moonlight behind
    for i in range(14):
        sl = box(f"slat{i}", (1.3, 0.04, 0.05))
        link(sl, None, (-0.9, 2.12, 1.05 + i * 0.1), rot=(25, 0, 0), m=M["blind"], smooth=False)
    win = box("moonwin", (1.3, 0.02, 1.4))
    m_win = mat("moon sky", (30, 50, 110), 0.5, emit=((120, 150, 230), 2.5))
    link(win, None, (-0.9, 2.17, 1.7), m=m_win, smooth=False)
    area((-0.9, 3.5, 2.3), (-0.3, 0, 0.5), 900, 1.0, (0.55, 0.68, 1.0))
    # bed (head at +X... we lay him with head towards -X, feet +X)
    fr = box("bedframe", (2.2, 1.3, 0.3), bevel=0.03)
    link(fr, None, (0.3, 0.9, 0.15), m=M["bedwood"], smooth=False)
    hb = box("headboard", (0.1, 1.35, 0.9), bevel=0.03)
    link(hb, None, (-0.82, 0.9, 0.55), m=M["bedwood"], smooth=False)
    mt = box("mattress", (2.1, 1.25, 0.22), bevel=0.06)
    link(mt, None, (0.3, 0.9, 0.41), m=M["sheet"], smooth=False)
    pil = box("pillow", (0.4, 0.75, 0.14), bevel=0.06)
    link(pil, None, (-0.52, 0.9, 0.58), m=M["sheet"], sub=1)
    duv = box("duvet", (1.25, 1.3, 0.16), bevel=0.07)
    link(duv, None, (0.82, 0.9, 0.6), m=M["duvet"], sub=1)
    # nightstand + phone (screen)
    ns = box("nightstand", (0.5, 0.45, 0.55), bevel=0.02)
    link(ns, None, (-1.2, 0.35, 0.275), m=M["bedwood"], smooth=False)
    ph = box("phone", (0.09, 0.17, 0.012), bevel=0.01)
    link(ph, None, (-1.15, 0.3, 0.56), rot=(0, 0, 15), m=M["phone"], smooth=False)
    scr = box("screen", (0.08, 0.16, 0.002))
    link(scr, ph, (0, 0, 0.007), m=M["screen"], smooth=False)
    sp = bpy.context.object.data
    phl = point((-1.15, 0.25, 0.75), 0, (0.75, 0.82, 1.0), 0.1)
    area((1.5, -2.5, 1.8), (0.0, 0.8, 0.6), 60, 3, (0.45, 0.55, 0.9))       # soft fill
    area((-1.5, -0.5, 2.6), (-0.6, 0.9, 0.6), 50, 1.5, (0.6, 0.7, 1.0))    # rim on the face
    # lying pose: on his back, head to -X (pillow), feet +X
    LIE = {"rootRot": (-90, 0, 90), "pos": (-0.5 + 0.56 + 0.62, 0.9, 0.62)}
    for f in range(N + 1):
        t = f / FPS
        buzz = 1.0 if (1.0 <= t < 3.4 and (t - 1.0) % 0.8 < 0.5) else 0.0
        jit = 0.004 * buzz * math.sin(t * 160)
        keyob(ph, f, loc=(-1.15 + jit, 0.3 + jit * 0.7, 0.56), rot=(0, 0, 15 + 4 * buzz * math.sin(t * 90)))
        on = 1.0 if t >= 1.0 else 0.0
        key_emit(M["screen"], on * (3.0 + 1.5 * buzz), f)
        key_light(phl, on * (25 + 30 * buzz), f)
        breath = math.sin(t * 2.4) * 2
        k_wake = ease(ramp(t, 2.3, 2.6))          # eyes snap open
        k_sit = back(ramp(t, 2.9, 3.5), 1.2)      # sits up
        k_look = ease(ramp(t, 3.6, 4.1))          # turns head to the phone
        P = dict(LIE)
        P["chest"] = (90 * k_sit + breath * (1 - k_wake), 0, 0)
        P["head"] = (-15 * k_sit + 10 * (1 - k_sit), 0, -55 * k_look)
        P["hipL"] = (90 * 0 , 0, 0)
        P["shL"] = (lerp_(20, 70, k_sit), lerp_(10, 50, k_wake), 0)
        P["shR"] = (lerp_(20, 70, k_sit), lerp_(-10, -50, k_wake), 0)
        P["elL"] = (lerp_(-90, -40, k_wake), 0, 0)
        P["elR"] = (lerp_(-90, -40, k_wake), 0, 0)
        P["knL"] = (8, 0, 0); P["knR"] = (8, 0, 0)
        P["face"] = {"blink": 1 - k_wake, "mouth": "O" if t > 2.4 else "smile", "brow": 0.035 * k_wake,
                     "eyeScale": 1 + 0.25 * k_wake, "look": (0, 0)}
        ch.pose(P, f)
        push = ease(ramp(t, 0, DUR[1]))
        shake = 0.01 * ramp(t, 2.9, 3.1) * (1 - ramp(t, 3.3, 3.8))
        aim(cam, (0.7 - 0.3 * push + shake * noise(t), -1.9 + 0.4 * push, 1.3 + 0.1 * k_sit + shake * noise(t, 2)),
            (-0.25 + 0.1 * k_sit, 0.9, 0.72 + 0.55 * k_sit), f)


def lerp_(a, b, k):
    return a + (b - a) * k


def shot2(ch, cam):
    """Sprint down the aisle towards the smoking gearbox."""
    factory()
    g = broken_gearbox()
    puffs = smoke_puffs(FACT["mount"] + Vector((0, 0, 0.35)), n=10)
    speed = 2.1                                   # m/s
    for f in range(N + 1):
        t = f / FPS
        y = 8.0 - speed * t
        P = walk(t * 2.3, run=True)
        P["pos"] = (-0.15, y, 0)
        P["face"] = {"mouth": "grin" if t > 2.5 else "O", "brow": -0.01 + 0.03 * (t > 2.5), "browTilt": -10 * (t > 2.5),
                     "look": (0, 5)}
        ch.pose(P, f)
        beacon(t, f, amber=True)
        puffs(t, f)
        cy = y - 2.6 + 0.6 * ease(ramp(t, 3.4, 5.0))
        aim(cam, (-0.9 + 0.15 * math.sin(t * 0.8), cy, 0.55 + 0.02 * noise(t)), (-0.1, y + 0.2, 0.85), f)


def beacon(t, f, amber=True, green_from=None):
    is_green = green_from is not None and t >= green_from
    col = (60, 255, 110) if is_green else (255, 140, 10)
    lc = (0.2, 1.0, 0.35) if is_green else (1.0, 0.5, 0.08)
    flash = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 1.4) if not is_green else 0.7
    key_emit(M["beacon"], 2 + 18 * flash, f, col)
    key_light(FACT["beaconPt"], 15 + 60 * flash, f, lc)
    key_light(FACT["beacon"], 300 * flash if not is_green else 0, f, lc)
    FACT["beacon"].rotation_euler = (60 * D2R, 0, t * 2 * math.pi * 1.4)
    FACT["beacon"].keyframe_insert("rotation_euler", frame=f)


def shot3(ch, cam):
    """Detective: magnifying glass on the broken gearbox, lightbulb idea."""
    factory()
    broken_gearbox()
    puffs = smoke_puffs(FACT["mount"] + Vector((0, 0, 0.35)), n=8)
    mg = magnifier()
    mg.parent = ch.J["wrR"]
    mg.location = (0.0, -0.02, -0.13)
    mg.rotation_euler = (0, 0, 0)
    mg.scale = (1 / 1.35,) * 3
    bulb = sphere("bulb", 0.06, 24)
    link(bulb, ch.J["head"], (0, 0, 0.55), m=M["bulb"])
    base = cyl("bulbBase", 0.03, 0.04, 16)
    link(base, bulb, (0, 0, -0.065), m=M["frame"])
    bl = point((0, 0, 0), 0, (1.0, 0.85, 0.5), 0.05)
    bl.parent = bulb
    gb = FACT["mount"]
    for f in range(N + 1):
        t = f / FPS
        k_in = ease(ramp(t, 0, 0.9))
        k_crouch = ease(ramp(t, 0.8, 1.4)) * (1 - ease(ramp(t, 3.7, 4.1)))
        k_mag = ease(ramp(t, 1.0, 1.6)) * (1 - ease(ramp(t, 3.6, 3.9)))
        k_idea = back(ramp(t, 3.7, 4.1))
        x = lerp_(-0.7, -0.05, k_in)
        P = walk(t * 1.6) if t < 0.9 else dict(IDLE)
        if t >= 0.9:
            P = blend(walk(0.9 * 1.6), IDLE, ramp(t, 0.9, 1.1))
        P["pos"] = (x, -2.75, 0)
        P["rot"] = 70
        P["bodyLoc"] = (0, 0, -0.17 * k_crouch)
        P["hipL"] = (-55 * k_crouch, 0, 0); P["hipR"] = (-55 * k_crouch, 0, 0)
        P["knL"] = (95 * k_crouch, 0, 0); P["knR"] = (95 * k_crouch, 0, 0)
        P["anL"] = (-40 * k_crouch, 0, 0); P["anR"] = (-40 * k_crouch, 0, 0)
        P["chest"] = (25 * k_crouch, 0, 0)
        hover = math.sin(t * 2.2) * 6 * k_mag
        P["shR"] = (lerp_(0, -95, k_mag) + hover, -15 * k_mag, 0)
        P["elR"] = (lerp_(-12, -55, k_mag), 0, 0)
        P["wrR"] = (lerp_(0, -60, k_mag), 0, 0)
        # idea: left index up, grin
        P["shL"] = (lerp_(0, -150, k_idea), 10, 0)
        P["elL"] = (lerp_(-12, -20, k_idea), 0, 0)
        P["head"] = (10 * k_crouch + 6 * math.sin(t * 1.7) * k_mag - 8 * k_idea, 0, 12 * math.sin(t * 1.3) * k_mag)
        P["face"] = {"browTilt": -14 * k_mag + 4 * k_idea, "brow": -0.01 * k_mag + 0.035 * k_idea, "eyeScale": 1 + 0.2 * k_idea,
                     "mouth": "grin" if t > 3.8 else ("O" if 2.6 < t < 3.0 else "smile"), "look": (-15 * k_mag, -18 * k_mag),
                     "winkL": 0.7 * k_mag * (1 - k_idea)}
        ch.pose(P, f)
        s = 0.001 + k_idea * (1 + 0.15 * math.sin(t * 12) * ramp(t, 4.1, 5.5))
        keyob(bulb, f, scale=s)
        key_emit(M["bulb"], 25 * k_idea, f)
        key_light(bl, 60 * k_idea, f)
        beacon(t, f)
        puffs(t, f)
        aim(cam, (1.75 - 0.25 * ease(ramp(t, 1, 3.6)), -4.25 + 0.3 * ease(ramp(t, 1, 3.6)), 0.95 + 0.25 * k_idea),
            (0.15, -2.7, 0.7 + 0.35 * k_idea), f)


def shot4(ch, cam):
    """Install the i.Mak gearmotor: lock flash, line starts, beacon goes green."""
    factory()
    gm = gearmotor()
    ring = torus("flashRing", 0.25, 0.03)
    link(ring, None, FACT["mount"] + Vector((0.2, 0, 0.18)), rot=(0, 90, 0), m=M["flash"])
    fl = point(FACT["mount"] + Vector((0.1, -0.4, 0.4)), 0, (1.0, 0.8, 0.45), 0.2)
    T_LOCK = 2.9
    mount = FACT["mount"] + Vector((0.0, 0.0, 0.17))
    for f in range(N + 1):
        t = f / FPS
        k_walk = ramp(t, 0, 1.9)
        k_push = ease(ramp(t, 1.9, T_LOCK))
        k_back = ease(ramp(t, T_LOCK + 0.4, T_LOCK + 1.2))
        x = lerp_(-2.2, -0.15, ease(k_walk)) - 0.25 * k_back
        P = walk(t * 1.7) if t < 1.9 else dict(IDLE)
        if t >= 1.9:
            P = blend(walk(1.9 * 1.7), IDLE, ramp(t, 1.9, 2.1))
        P["pos"] = (x, -2.75, 0)
        P["rot"] = 75
        carry = 1 - k_back
        for s in "LR":
            P["sh" + s] = (lerp_(-55, -80, k_push) * carry, (8 if s == "L" else -8), 0)
            P["el" + s] = (lerp_(-50, -15, k_push) * carry - 12 * (1 - carry), 0, 0)
        P["chest"] = (10 * k_push * carry, 0, 0)
        P["hipL"] = (P.get("hipL", (0, 0, 0))[0] * (1 - k_push) - 25 * k_push * carry, 0, 0)
        P["knL"] = (P.get("knL", (0, 0, 0))[0] * (1 - k_push) + 30 * k_push * carry, 0, 0)
        P["face"] = {"mouth": "grin" if t > T_LOCK else "smile", "browTilt": -8 * k_push * carry + 6 * k_back,
                     "brow": 0.02 * k_back, "eyeScale": 1 + 0.15 * ramp(t, T_LOCK, T_LOCK + 0.2) * (1 - k_back)}
        ch.pose(P, f)
        # gearmotor: carried in front of him, then slid into the mount
        hold = Vector((x + 0.42, -2.62, 0.78 + 0.02 * math.sin(t * 9.5)))
        pos = hold.lerp(mount, k_push)
        keyob(gm, f, loc=pos, rot=(0, 0, 0))
        # lock flash
        e = math.exp(-max(0, t - T_LOCK) * 4) if t >= T_LOCK else 0.0
        keyob(ring, f, scale=0.3 + 2.6 * (1 - e) if t >= T_LOCK else 0.001)
        key_emit(M["flash"], 25 * e, f)
        key_light(fl, 1200 * e, f)
        # conveyor starts after the lock
        v = 0.9 * ease(ramp(t, T_LOCK + 0.2, T_LOCK + 1.4))
        dist = sum(0.9 * ease(ramp(i / FPS, T_LOCK + 0.2, T_LOCK + 1.4)) for i in range(f)) / FPS
        for r in FACT["rollers"]:
            keyob(r, f, rot=(dist / 0.035 / D2R, 90, 0))
        for b in FACT["boxes"]:
            b.location.y = b["y0"] + dist
            b.keyframe_insert("location", frame=f)
        beacon(t, f, green_from=T_LOCK + 0.6)
        shake = 0.03 * e
        aim(cam, (2.0 - 0.3 * ease(ramp(t, 0, 2.6)) + shake * noise(t), -4.7 + 0.3 * ease(ramp(t, 0, 2.6)), 0.85 + shake * noise(t, 3)),
            (lerp_(-1.2, 0.25, ease(ramp(t, 0, 2.6))), -2.65, 0.8), f)


def shot5(ch, cam):
    """Sunrise: line running, he turns to camera, thumbs up and wink."""
    factory(warm=True)
    gm = gearmotor()
    gm.location = FACT["mount"] + Vector((0.0, 0.0, 0.17))
    for f in range(N + 1):
        t = f / FPS
        dist = 0.9 * t
        for r in FACT["rollers"]:
            keyob(r, f, rot=(dist / 0.035 / D2R, 90, 0))
        for b in FACT["boxes"]:
            b.location.y = b["y0"] + dist
            b.keyframe_insert("location", frame=f)
        k_turn = ease(ramp(t, 0.6, 1.4))
        k_thumb = back(ramp(t, 1.6, 2.1))
        k_wink = ease(ramp(t, 2.6, 2.8)) * (1 - ease(ramp(t, 3.3, 3.5)))
        P = dict(IDLE)
        P["pos"] = (0.0, -2.0, 0)
        P["rot"] = lerp_(45, 5, k_turn)
        P["shR"] = (lerp_(0, -70, k_thumb), lerp_(-6, -30, k_thumb), 0)
        P["elR"] = (lerp_(-12, -55, k_thumb), 0, 0)
        P["wrR"] = (0, 0, lerp_(0, float(os.environ.get("WRZ", "-90")), k_thumb))
        P["thumbR"] = (lerp_(0, 170, k_thumb), 0, 0)
        P["head"] = (-4 + 6 * k_wink, 0, lerp_(25, 0, k_turn) + 8 * k_wink)
        P["chest"] = (0, 0, 4 * math.sin(t * 1.2))
        P["face"] = {"mouth": "grin" if t > 1.4 else "smile", "winkL": k_wink, "brow": 0.015 * k_thumb, "browTilt": 6 * k_wink}
        ch.pose(P, f)
        aim(cam, (-0.35 + 0.2 * ease(ramp(t, 0, 5)), -4.0 + 0.5 * ease(ramp(t, 0, 5)), 1.05), (0.1, -1.9, 0.9), f)


# ---------------------------------------------------------------- main
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    materials()
    ch = Character()
    cam = camera(lens=32 if SHOT in (2,) else 40, fstop=2.2)
    {1: shot1, 2: shot2, 3: shot3, 4: shot4, 5: shot5}[SHOT](ch, cam)
    w, h = [int(v) for v in arg("--res", "720x900").split("x")]
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = int(arg("--samples", "20"))
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 6
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 8
    sc.cycles.blur_glossy = 1.0
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.fps = FPS
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.4
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.view_settings.exposure = float(arg("--exposure", "0.3"))
    sc.render.image_settings.file_format = "PNG"
    out = os.path.join(ROOT, "video3d", "render", f"shot{SHOT}")
    os.makedirs(out, exist_ok=True)
    if "--still" in A:
        frames = [int(x) for x in arg("--still").split(",")]
    else:
        a, b = [int(x) for x in arg("--frames", f"0-{N - 1}").split("-")]
        frames = range(a, b + 1)
    for f in frames:
        p = os.path.join(out, f"{f:04d}.png")
        if os.path.exists(p) and "--still" not in A and "--force" not in A:
            continue
        sc.frame_set(f)
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        print("frame", SHOT, f, flush=True)


if __name__ == "__main__":
    main()

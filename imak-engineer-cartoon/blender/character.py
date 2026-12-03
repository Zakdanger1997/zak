"""iMak-Engineer as a 3D toy-style character, built from primitives and rigged as a parent hierarchy of joint empties.

Design follows the Higgsfield reference: brown skin, short black hair, black glasses, charcoal suit, white shirt,
red tie, orange sneakers with white soles. Units are metres; he stands ~1.45 m (a big Pixar-style head).
Facing: -Y (towards a camera placed on -Y). Joints rotate with Euler XYZ in degrees via Character.pose(dict).
"""
import math

import bmesh
import bpy
from mathutils import Vector

D2R = math.pi / 180


def srgb(c):
    return [((v / 255) / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4) for v in c]


def mat(name, rgb, rough=0.5, metal=0.0, coat=0.0, sss=0.0, sheen=0.0, emit=None, bump=0.0, bump_scale=40.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*srgb(rgb), 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Coat Roughness"].default_value = 0.08
    if sss:
        p.inputs["Subsurface Weight"].default_value = sss
        p.inputs["Subsurface Radius"].default_value = (0.9, 0.35, 0.2)
        p.inputs["Subsurface Scale"].default_value = 0.02
    if sheen:
        p.inputs["Sheen Weight"].default_value = sheen
        p.inputs["Sheen Roughness"].default_value = 0.4
    if emit:
        p.inputs["Emission Color"].default_value = (*srgb(emit[0]), 1)
        p.inputs["Emission Strength"].default_value = emit[1]
    if bump:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = bump_scale
        n.inputs["Detail"].default_value = 8
        b = nt.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = bump
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        nt.links.new(n.outputs["Fac"], b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
    return m


def empty(name, parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.05
    bpy.context.scene.collection.objects.link(e)
    e.parent = parent
    e.location = loc
    e.rotation_mode = "XYZ"
    return e


def link(ob, parent, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), m=None, smooth=True, sub=0):
    ob.parent = parent
    ob.location = loc
    ob.rotation_euler = [r * D2R for r in rot]
    ob.scale = scale
    if m:
        ob.data.materials.clear()
        ob.data.materials.append(m)
    if smooth and ob.type == "MESH":
        for pl in ob.data.polygons:
            pl.use_smooth = True
    if sub:
        md = ob.modifiers.new("sub", "SUBSURF")
        md.levels = md.render_levels = sub
    return ob


def sphere(name, r=1.0, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=seg, ring_count=seg // 2)
    o = bpy.context.object
    o.name = name
    return o


def box(name, size=(1, 1, 1), bevel=0.0, sub=0):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        md = o.modifiers.new("bev", "BEVEL")
        md.width = bevel
        md.segments = 4
    if sub:
        md = o.modifiers.new("sub", "SUBSURF")
        md.levels = md.render_levels = sub
    return o


def cyl(name, r, h, seg=32):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=seg)
    o = bpy.context.object
    o.name = name
    return o


def torus(name, R, r, arc=None, seg=48):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=seg, minor_segments=12)
    o = bpy.context.object
    o.name = name
    if arc:  # keep only the lower arc (a smile): delete verts above z threshold in local XY plane (y axis = up)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        kill = [v for v in bm.verts if math.degrees(math.atan2(v.co.y, v.co.x)) % 360 < 180 + (180 - arc) / 2
                or math.degrees(math.atan2(v.co.y, v.co.x)) % 360 > 360 - (180 - arc) / 2]
        bmesh.ops.delete(bm, geom=kill, context="VERTS")
        bm.to_mesh(o.data)
        bm.free()
    return o


def limb(name, length, r0, r1, m):
    """Tapered rounded limb hanging down -Z from its parent's origin (length to the next joint)."""
    bpy.ops.mesh.primitive_cylinder_add(radius=1, depth=1, vertices=24)
    o = bpy.context.object
    o.name = name
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for v in bm.verts:
        k = v.co.z + 0.5           # 0 bottom .. 1 top
        r = r1 + (r0 - r1) * k
        v.co.x *= r
        v.co.y *= r
        v.co.z = -length * (1 - k)
    bm.to_mesh(o.data)
    bm.free()
    md = o.modifiers.new("bev", "BEVEL")
    md.width = min(r0, r1) * 0.9
    md.segments = 5
    md.limit_method = "ANGLE"
    o.data.materials.append(m)
    for pl in o.data.polygons:
        pl.use_smooth = True
    return o


class Character:
    def __init__(self, name="eng"):
        M = self.M = {
            "skin": mat("skin", (112, 66, 42), 0.42, sss=0.25, coat=0.15),
            "hair": mat("hair", (14, 12, 12), 0.75, bump=0.6, bump_scale=180),
            "suit": mat("suit", (26, 28, 34), 0.62, sheen=0.4, bump=0.05, bump_scale=300),
            "shirt": mat("shirt", (238, 238, 235), 0.5, sheen=0.2),
            "tie": mat("tie", (190, 12, 22), 0.32, coat=0.3, sheen=0.3),
            "glass": mat("glasses", (10, 10, 12), 0.18, coat=0.8),
            "lens": mat("lens", (255, 255, 255), 0.02),
            "eye": mat("eye white", (245, 245, 242), 0.15, coat=1.0),
            "iris": mat("iris", (52, 30, 18), 0.15, coat=1.0),
            "pupil": mat("pupil", (5, 5, 5), 0.1, coat=1.0),
            "mouth": mat("mouth", (70, 18, 20), 0.5),
            "teeth": mat("teeth", (250, 248, 240), 0.3),
            "shoe": mat("sneaker", (255, 96, 8), 0.45, coat=0.2),
            "sole": mat("sole", (245, 244, 238), 0.6),
            "belt": mat("belt", (20, 18, 16), 0.35, coat=0.4),
        }
        lens = M["lens"].node_tree.nodes["Principled BSDF"]
        lens.inputs["Transmission Weight"].default_value = 1.0
        lens.inputs["IOR"].default_value = 1.2
        J = self.J = {}
        J["root"] = empty(name + "_root")
        J["body"] = empty("body", J["root"], (0, 0, 0.56))            # hips pivot
        J["chest"] = empty("chest", J["body"], (0, 0, 0.0))            # spine bend pivot
        J["neck"] = empty("neck", J["chest"], (0, 0, 0.47))
        J["head"] = empty("head", J["neck"], (0, 0, 0.04))
        for s, x in (("L", 1), ("R", -1)):
            J["sh" + s] = empty("shoulder" + s, J["chest"], (0.235 * x, 0, 0.40))
            J["el" + s] = empty("elbow" + s, J["sh" + s], (0, 0, -0.25))
            J["wr" + s] = empty("wrist" + s, J["el" + s], (0, 0, -0.23))
            J["hip" + s] = empty("hip" + s, J["body"], (0.11 * x, 0, -0.02))
            J["kn" + s] = empty("knee" + s, J["hip" + s], (0, 0, -0.26))
            J["an" + s] = empty("ankle" + s, J["kn" + s], (0, 0, -0.25))
            J["thumb" + s] = empty("thumb" + s, J["wr" + s], (-0.035 * x, -0.03, -0.05))
        self.build()
        J["head"].scale = (1.3, 1.3, 1.3)              # Pixar proportions: big head
        for s in "LR":
            J["wr" + s].scale = (1.35, 1.35, 1.35)
            J["an" + s].scale = (1.3, 1.3, 1.3)
        self.rest = {k: tuple(v.rotation_euler) for k, v in J.items()}
        self.rest_loc = {k: tuple(v.location) for k, v in J.items()}

    def build(self):
        J, M = self.J, self.M
        # torso: jacket as a soft tapered block (wider shoulders), shirt V, tie, belt
        t = box("jacket", (0.40, 0.24, 0.58))
        bm = bmesh.new()
        bm.from_mesh(t.data)
        for v in bm.verts:
            if v.co.z > 0:
                v.co.x *= 1.12
                v.co.y *= 1.05
            else:
                v.co.x *= 0.92
        bm.to_mesh(t.data)
        bm.free()
        md = t.modifiers.new("bev", "BEVEL"); md.width = 0.08; md.segments = 6
        link(t, J["chest"], (0, 0, 0.18), m=M["suit"], sub=1)
        shirt = box("shirtV", (0.17, 0.02, 0.30))
        bm = bmesh.new(); bm.from_mesh(shirt.data)
        for v in bm.verts:   # V-neck: narrow at the bottom
            if v.co.z < 0:
                v.co.x *= 0.15
        bm.to_mesh(shirt.data); bm.free()
        link(shirt, J["chest"], (0, -0.128, 0.33), m=M["shirt"])
        collar = torus("collar", 0.075, 0.018)
        link(collar, J["chest"], (0, -0.01, 0.475), rot=(0, 0, 0), scale=(1, 0.9, 1.4), m=M["shirt"])
        tie = box("tie", (0.05, 0.015, 0.24), bevel=0.006)
        bm = bmesh.new(); bm.from_mesh(tie.data)
        for v in bm.verts:
            if v.co.z < -0.08:
                v.co.x *= 1.25
        bm.to_mesh(tie.data); bm.free()
        J["tie"] = empty("tiePivot", J["chest"], (0, -0.14, 0.45))
        link(tie, J["tie"], (0, 0, -0.13), m=M["tie"])
        knot = box("knot", (0.045, 0.03, 0.035), bevel=0.01)
        link(knot, J["tie"], (0, 0.005, -0.01), m=M["tie"])
        for s, x in (("L", 1), ("R", -1)):
            lap = box("lapel" + s, (0.07, 0.012, 0.26), bevel=0.004)
            link(lap, J["chest"], (0.075 * x, -0.135, 0.34), rot=(0, -14 * x, 0), m=M["suit"])
            btn = sphere("button" + s, 0.012, 12)
            link(btn, J["chest"], (0.0, -0.132, 0.13 + 0.08 * (x > 0)), m=M["belt"])
        # hips / trousers block + belt
        hp = box("pelvis", (0.34, 0.22, 0.16), bevel=0.06)
        link(hp, J["body"], (0, 0, -0.01), m=M["suit"], sub=1)
        belt = box("belt", (0.35, 0.225, 0.035), bevel=0.01)
        link(belt, J["body"], (0, 0, 0.05), m=M["belt"])
        # neck + head
        nk = cyl("neckMesh", 0.06, 0.12)
        link(nk, J["neck"], (0, 0, 0.0), m=M["skin"])
        h = sphere("headMesh", 0.205, 48)
        bm = bmesh.new(); bm.from_mesh(h.data)
        for v in bm.verts:       # slightly taller, jaw a bit narrower
            v.co.z *= 1.08
            if v.co.z < -0.05:
                v.co.x *= 0.92
        bm.to_mesh(h.data); bm.free()
        link(h, J["head"], (0, 0, 0.2), m=M["skin"])
        for s, x in (("L", 1), ("R", -1)):
            ear = sphere("ear" + s, 0.045, 16)
            link(ear, J["head"], (0.2 * x, 0.01, 0.2), scale=(0.5, 0.8, 1.0), m=M["skin"])
        hair = sphere("hair", 0.214, 48)
        bm = bmesh.new(); bm.from_mesh(hair.data)
        kill = [v for v in bm.verts if v.co.z < 0.02 - 0.12 * max(0, v.co.y / 0.214) * 0 or (v.co.y < -0.12 and v.co.z < 0.11)]
        bmesh.ops.delete(bm, geom=kill, context="VERTS")
        for v in bm.verts:
            v.co.z *= 1.12
        bm.to_mesh(hair.data); bm.free()
        md = hair.modifiers.new("solid", "SOLIDIFY"); md.thickness = 0.012
        link(hair, J["head"], (0, 0.008, 0.215), m=M["hair"], sub=1)
        nose = sphere("nose", 0.035, 16)
        link(nose, J["head"], (0, -0.205, 0.17), scale=(1.1, 0.8, 0.8), m=M["skin"])
        # eyes with lids, brows, glasses
        self.lids = {}
        self.pupils = {}
        for s, x in (("L", 1), ("R", -1)):
            J["eye" + s] = empty("eye" + s, J["head"], (0.075 * x, -0.165, 0.235))
            e = sphere("eyeball" + s, 0.042, 24)
            link(e, J["eye" + s], m=M["eye"])
            J["look" + s] = empty("look" + s, J["eye" + s])
            ir = sphere("iris" + s, 0.022, 16)
            link(ir, J["look" + s], (0, -0.032, 0), scale=(1, 0.5, 1), m=M["iris"])
            pu = sphere("pupil" + s, 0.012, 12)
            link(pu, J["look" + s], (0, -0.041, 0), scale=(1, 0.4, 1), m=M["pupil"])
            # upper lid: skin half-shell that rotates down over the eyeball to blink
            lid = sphere("lid" + s, 0.046, 24)
            bm = bmesh.new(); bm.from_mesh(lid.data)
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < 0.0], context="VERTS")
            bm.to_mesh(lid.data); bm.free()
            J["lid" + s] = empty("lidPivot" + s, J["eye" + s])
            link(lid, J["lid" + s], m=M["skin"])
            J["brow" + s] = empty("brow" + s, J["head"], (0.075 * x, -0.19, 0.31))
            br = box("browMesh" + s, (0.07, 0.02, 0.018), bevel=0.008)
            link(br, J["brow" + s], rot=(0, 8 * x, 0), m=M["hair"])
            rim = torus("rim" + s, 0.058, 0.008)
            link(rim, J["head"], (0.077 * x, -0.205, 0.235), rot=(90, 0, 0), scale=(1.05, 0.85, 1), m=M["glass"])
            ln = cyl("lens" + s, 0.056, 0.003)
            link(ln, J["head"], (0.077 * x, -0.205, 0.235), rot=(90, 0, 0), scale=(1.05, 0.85, 1), m=M["lens"])
            arm = box("temple" + s, (0.008, 0.2, 0.01))
            link(arm, J["head"], (0.17 * x, -0.11, 0.245), rot=(0, 0, 4 * x), m=M["glass"])
        bridge = box("bridge", (0.04, 0.008, 0.01))
        link(bridge, J["head"], (0, -0.215, 0.245), m=M["glass"])
        # mouth: smile arc (+ open "O" for surprise, scaled 0 when unused)
        J["mouth"] = empty("mouth", J["head"], (0, -0.19, 0.09))
        sm = torus("smile", 0.055, 0.009, arc=150)
        link(sm, J["mouth"], rot=(90, 0, 0), scale=(1, 0.65, 1), m=M["mouth"])
        self.smile = sm
        mo = sphere("mouthO", 0.035, 20)
        link(mo, J["mouth"], (0, 0.012, -0.01), scale=(1, 0.4, 1.2), m=M["mouth"])
        self.mouthO = mo
        grin = sphere("grin", 0.055, 24)
        bm = bmesh.new(); bm.from_mesh(grin.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 0.0], context="VERTS")
        bm.to_mesh(grin.data); bm.free()
        link(grin, J["mouth"], (0, 0.01, 0.01), scale=(1, 0.35, 0.7), m=M["teeth"])
        self.grin = grin
        # arms
        for s, x in (("L", 1), ("R", -1)):
            ua = limb("upperArm" + s, 0.25, 0.062, 0.055, M["suit"])
            link(ua, J["sh" + s])
            sj = sphere("shoulderBall" + s, 0.071, 20)
            link(sj, J["sh" + s], m=M["suit"])
            fa = limb("foreArm" + s, 0.22, 0.055, 0.048, M["suit"])
            link(fa, J["el" + s])
            ej = sphere("elbowBall" + s, 0.059, 16)
            link(ej, J["el" + s], m=M["suit"])
            cuff = cyl("cuff" + s, 0.047, 0.03)
            link(cuff, J["wr" + s], (0, 0, 0.005), m=M["shirt"])
            hand = sphere("hand" + s, 0.055, 24)
            link(hand, J["wr" + s], (0, 0, -0.05), scale=(0.8, 0.6, 1.0), m=M["skin"])
            th = limb("thumbMesh" + s, 0.055, 0.017, 0.015, M["skin"])
            link(th, J["thumb" + s])
            # legs
            th_ = limb("thigh" + s, 0.26, 0.085, 0.07, M["suit"])
            link(th_, J["hip" + s])
            kj = sphere("kneeBall" + s, 0.074, 16)
            link(kj, J["kn" + s], m=M["suit"])
            sh = limb("shin" + s, 0.22, 0.07, 0.062, M["suit"])
            link(sh, J["kn" + s])
            shoe = box("shoe" + s, (0.12, 0.24, 0.085), bevel=0.04)
            link(shoe, J["an" + s], (0, -0.045, -0.035), m=M["shoe"], sub=1)
            sole = box("sole" + s, (0.125, 0.25, 0.03), bevel=0.012)
            link(sole, J["an" + s], (0, -0.045, -0.075), m=M["sole"])
            lace = box("lace" + s, (0.06, 0.08, 0.012), bevel=0.004)
            link(lace, J["an" + s], (0, -0.1, 0.008), rot=(-20, 0, 0), m=M["sole"])

    # ---------------------------------------------------------------- posing
    def pose(self, P, f=None):
        """P: dict joint -> (rx, ry, rz) degrees, plus 'pos' (root xyz), 'rot' (root rz deg), 'face' dict.
        Unspecified joints return to rest. If f is given, keyframe everything at frame f."""
        J = self.J
        for k, ob in J.items():
            if k in ("root",):
                continue
            ob.rotation_euler = [r * D2R for r in P[k]] if k in P else self.rest[k]
            ob.location = self.rest_loc[k]
        if "bodyLoc" in P:
            J["body"].location = Vector(self.rest_loc["body"]) + Vector(P["bodyLoc"])
        J["root"].location = P.get("pos", (0, 0, 0))
        J["root"].rotation_euler = [r * D2R for r in P.get("rootRot", (0, 0, P.get("rot", 0)))]
        F = P.get("face", {})
        blink = F.get("blink", 0.0)                  # 0 open .. 1 closed
        for s in "LR":
            closed = max(blink, F.get("wink" + s, 0.0))
            J["lid" + s].rotation_euler = ((-70 + 160 * closed) * D2R, 0, 0)   # rotate lid down over eye
            J["eye" + s].scale = (1, 1, F.get("eyeScale", 1.0))
            gx, gz = F.get("look", (0, 0))
            J["look" + s].rotation_euler = (gz * D2R, 0, gx * D2R)
            J["brow" + s].location = Vector(self.rest_loc["brow" + s]) + Vector((0, 0, F.get("brow", 0.0)))
            J["brow" + s].rotation_euler = (0, (F.get("browTilt", 0.0) * (1 if s == "L" else -1)) * D2R, 0)
        m = F.get("mouth", "smile")
        self.smile.scale = (1, 0.65, 1) if m == "smile" else (0.001, 0.001, 0.001)
        self.mouthO.scale = (1, 0.4, 1.2) if m == "O" else (0.001, 0.001, 0.001)
        self.grin.scale = (1, 0.35, 0.7) if m == "grin" else (0.001, 0.001, 0.001)
        if f is not None:
            for k, ob in J.items():
                ob.keyframe_insert("rotation_euler", frame=f)
                ob.keyframe_insert("location", frame=f)
                ob.keyframe_insert("scale", frame=f)
            for o in (self.smile, self.mouthO, self.grin):
                o.keyframe_insert("scale", frame=f)


# ---------------------------------------------------------------- motion library (degrees)
def lerp(a, b, k):
    return a + (b - a) * k


def blend(P0, P1, k):
    """Blend two pose dicts (joint tuples, pos, face numbers)."""
    out = {}
    for key in set(P0) | set(P1):
        a, b = P0.get(key), P1.get(key)
        if key == "face":
            fa, fb = a or {}, b or {}
            fo = {}
            for fk in set(fa) | set(fb):
                va, vb = fa.get(fk), fb.get(fk)
                if isinstance(va or vb, str):
                    fo[fk] = vb if k > 0.5 and vb is not None else (va if va is not None else vb)
                elif isinstance(va or vb, tuple):
                    va, vb = va or (0, 0), vb or (0, 0)
                    fo[fk] = tuple(lerp(x, y, k) for x, y in zip(va, vb))
                else:
                    fo[fk] = lerp(va or 0.0, vb or 0.0, k)
            out[key] = fo
        elif isinstance(a or b, tuple):
            a = a or (0, 0, 0)
            b = b or (0, 0, 0)
            out[key] = tuple(lerp(x, y, k) for x, y in zip(a, b))
        else:
            out[key] = b if k > 0.5 and b is not None else (a if a is not None else b)
    return out


IDLE = {"shL": (0, 6, 0), "shR": (0, -6, 0), "elL": (-12, 0, 0), "elR": (-12, 0, 0)}


def walk(phase, speed=1.0, run=False):
    """Walk/run cycle at phase (cycles). Returns joint rotations + vertical bob."""
    s = math.sin(2 * math.pi * phase)
    c = math.cos(2 * math.pi * phase)
    A = 1.7 if run else 1.0
    P = {
        "hipL": (-28 * s * A, 0, 0), "hipR": (28 * s * A, 0, 0),
        "knL": (max(0, 50 * -c) * A + 8, 0, 0), "knR": (max(0, 50 * c) * A + 8, 0, 0),
        "anL": (10 * s, 0, 0), "anR": (-10 * s, 0, 0),
        "shL": (30 * s * A, 8, 0), "shR": (-30 * s * A, -8, 0),
        "elL": (-25 - (35 if run else 0), 0, 0), "elR": (-25 - (35 if run else 0), 0, 0),
        "chest": ((12 if run else 3), 0, 6 * s), "body": ((8 if run else 0), 0, -4 * s),
        "head": ((-8 if run else -2), 0, -4 * s),
        "bodyLoc": (0, 0, abs(c) * (0.05 if run else 0.025)),
        "tie": (-10 * (1.5 if run else 0.5) - 6 * abs(s), 0, 8 * s),
    }
    return P

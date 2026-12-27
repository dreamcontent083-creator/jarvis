"""JARVIS: манекены бие (эмэгтэй, эрэгтэй). MakeHuman-ы CC0 суурь торыг дэлгүүрийн манекен шиг харьцаа, байрлалд оруулж, нүүрийг нь хийсвэр
гөлгөр болгоно. bake_garments.py хувцсыг яг энэ бие дээр өмсгөнө. Хөгжүүлэгчийн хэрэгсэл: рендер бэлэн garments.npz-ийг л уншина.

MakeHuman-ы өгөгдөл (CC0): PyPI-ийн anny багцын anny/data/mpfb2 хавтас. Замыг MPFB_DATA орчны хувьсагчаар өгнө.
    python bake_body.py гарах_зураг.png          # биеийн байрлалуудыг харах
"""
import gzip
import json
import math
import os
import sys

import numpy as np

DATA = os.environ.get("MPFB_DATA", "")
HEIGHT = {"f": 1.80, "m": 1.88}                             # манекен хүнээс арай өндөр, нарийхан
SHAPE = {                                                   # зорилтот хэлбэрүүд: [(файл, жин)]
    "f": [("macrodetails/universal-female-young-averagemuscle-averageweight", 0.35), ("macrodetails/universal-female-young-averagemuscle-minweight", 0.65),
          ("hands/l-hand-fingers-diameter-incr", 0.6), ("hands/r-hand-fingers-diameter-incr", 0.6), ("macrodetails/caucasian-female-young", 0.5), ("macrodetails/asian-female-young", 0.5), ("macrodetails/height/female-young-averagemuscle-averageweight-maxheight", 0.45),
          ("macrodetails/proportions/female-young-averagemuscle-averageweight-idealproportions", 0.9)],
    "m": [(f"arms/{s}-upperarm-{k}-decr", 0.55) for s in "lr" for k in ("muscle", "fat")] + [("macrodetails/universal-male-young-averagemuscle-averageweight", 0.55), ("macrodetails/universal-male-young-averagemuscle-minweight", 0.2), ("macrodetails/universal-male-young-maxmuscle-averageweight", 0.25),
          ("macrodetails/caucasian-male-young", 0.5), ("macrodetails/asian-male-young", 0.5), ("macrodetails/height/male-young-averagemuscle-averageweight-maxheight", 0.35),
          ("macrodetails/proportions/male-young-averagemuscle-averageweight-idealproportions", 0.9)]}
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
# эргэлт: яс -> [(тэнхлэг, градус)], тэнхлэг нь биеийн анхны байрлалд. Биеийн зүүн тал +x, нүүр нь -y.
CURL = {f"finger{i}-{j}": (3 + 3 * i) * (0.7 if j == 1 else 1.0) for i in range(2, 6) for j in (1, 2, 3)}


def arms(down, bend=(12, 12), swing=(0, 0), twist=(0, 0)):
    """Гар: (зүүн, баруун) бүрд down хажуу тийш босоогоос хэдэн градус, bend тохойн нугалаа, swing урагш, twist шууны эргэлт."""
    out = {}
    for k, side in enumerate("LR"):
        out["clavicle." + side] = [(Y, (1 - 2 * k) * 6)]      # мөр суларч доошилсон
        out["upperarm01." + side] = [("down", down[k] + 6), (X, -swing[k])]
        out["lowerarm01." + side] = [("bend", bend[k])]
        out["lowerarm02." + side] = out["wrist." + side] = [("twist", 20 + twist[k])]
        out["finger1-1." + side] = [("close", 0.45)]
        for f, a in CURL.items():
            out[f + "." + side] = ([("close", 1.0)] if f.endswith("-1") else []) + [("curl", a)]
    return out


def legs(close, front=None, by=8):
    """Хөл: close градусаар дотогш нийлнэ, front талын хөлийг хагас алхам урагш (өвдөг сул)."""
    out = {}
    for s, side in ((1, "L"), (-1, "R")):
        out["upperleg01." + side] = [(Y, s * close), (X, -by if side == front else 0)]
        out["foot." + side] = [(Y, -s * close * 0.8)]
        if side == front:
            out["lowerleg01." + side] = [(X, by * 1.3)]
            out["foot." + side] += [(X, -by * 0.3)]
    return out


POSES = {                                                   # эцсийн байрлал
    "f0": dict(arms((11, 13), (12, 20), (-4, 0)), **legs(3.6, "R"), **{"neck01": [(Y, -1)], "head": [(Z, 12), (Y, -2)]}),
    "f1": dict(arms((13, 11), (38, 12), (-6, -4)), **legs(3.6, "L"), **{"head": [(Z, -14)]}),
    "m0": dict(arms((15, 15), (14, 14), (-2, -2)), **legs(2.0), **{"head": [(Z, 8)]}),
    "m1": dict(arms((16, 15), (28, 13), (-4, 0)), **legs(2.0, "R", 7), **{"head": [(Z, -12)]}),
}


def rot(axis, deg):
    a = np.array(axis, float)
    a /= np.linalg.norm(a)
    t = math.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


class Body:
    def __init__(self, sex):
        self.sex = sex
        v, f, group = [], [], ""
        with open(os.path.join(DATA, "3dobjs", "base.obj"), encoding="utf-8") as h:
            for ln in h:
                t = ln.split()
                if not t:
                    continue
                if t[0] == "v":
                    v.append(tuple(map(float, t[1:4])))
                elif t[0] == "g":
                    group = t[1]
                elif t[0] == "f" and group == "body":
                    f.append(tuple(int(q.split("/")[0]) - 1 for q in t[1:]))
        v = np.array(v)
        for name, k in SHAPE[sex]:
            with gzip.open(os.path.join(DATA, "targets", name + ".target.gz"), "rt") as h:
                for ln in h:
                    t = ln.split()
                    if len(t) == 4 and t[0].isdigit():
                        v[int(t[0])] += k * np.array(list(map(float, t[1:])))
        v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1) * 0.1
        self.faces = [q for q in f if max(q) < 13380]
        use = np.unique([i for q in self.faces for i in q])
        lo, hi = v[use, 2].min(), v[use, 2].max()
        v = (v - (0, 0, lo)) * HEIGHT[sex] / (hi - lo)
        self.v, self.use = v, use
        with open(os.path.join(DATA, "rigs", "standard", "rig.default.json"), encoding="utf-8") as h:
            rig = json.load(h)
            self.rig = rig.get("bones", rig)
        with open(os.path.join(DATA, "rigs", "standard", "weights.default.json"), encoding="utf-8") as h:
            w = json.load(h)["weights"]
        with open(os.path.join(DATA, "mesh_metadata", "basemesh_vertex_groups.json"), encoding="utf-8") as h:
            self.groups = json.load(h)
        self.names = [b for b in self.rig if b in w]
        self.W = np.zeros((len(v), len(self.names)))
        for j, b in enumerate(self.names):
            for i, k in w[b]:
                self.W[i, j] = k
        self.hands = np.unique([i for b in self.names if b[:6] in ("wrist.", "finger", "metaca") for i, k in w[b] if k > 0.5 and i < 13380])
        s = self.W.sum(1)
        self.W[s > 0] /= s[s > 0][:, None]
        self.head = {b: self.joint(self.rig[b]["head"]) for b in self.rig}
        self.tail = {b: self.joint(self.rig[b]["tail"]) for b in self.rig}

    def joint(self, q):
        if q.get("strategy") == "CUBE":
            a, b = self.groups[q["cube_name"]][0]
            return self.v[a:b + 1].mean(0)
        if "vertex_indices" in q:
            return self.v[q["vertex_indices"]].mean(0)
        if "vertex_index" in q:
            return self.v[q["vertex_index"]]
        raise KeyError(str(q)[:100])

    def matrix(self, bone, ops):
        s = 1 if bone.endswith(".L") else -1
        d = self.tail[bone] - self.head[bone]
        R = np.eye(3)
        for ax, a in ops:
            if ax == "down":                              # мөрнөөс тохой хүртэлх чиглэлийг босоогоос a градус болгоно
                e = self.head["lowerarm01" + bone[-2:]] - self.head[bone]
                now = math.degrees(math.atan2(s * e[0], -e[2]))
                back = math.degrees(math.atan2(e[1], -e[2]))
                R = rot(X, back * 0.8) @ rot(Y, s * (now - a)) @ R
            elif ax == "bend":
                u = self.head[bone] - self.head["upperarm01" + bone[-2:]]
                h = self.head["wrist" + bone[-2:]] - self.head[bone]
                now = math.degrees(math.acos(u @ h / np.linalg.norm(u) / np.linalg.norm(h)))
                R = rot(np.cross(u, h), a - now) @ R
            elif ax == "close":                           # хуруунуудыг хооронд нь ойртуулна
                q = "finger3-1" + bone[-2:]
                to = self.head["finger3-3" + bone[-2:]] - self.head[q]
                own = self.head[bone.replace("-1.", "-3.")] - self.head[bone]
                n = np.cross(own, to)
                if np.linalg.norm(n) > 1e-9:
                    R = rot(n, a * math.degrees(math.acos(min(1, own @ to / np.linalg.norm(own) / np.linalg.norm(to))))) @ R
            elif ax == "twist":
                R = rot(d, s * a) @ R
            elif ax == "curl":                            # хуруу алга руугаа
                h = self.head["wrist" + bone[-2:]]
                palm = np.cross(self.head["finger5-1" + bone[-2:]] - h, self.head["finger2-1" + bone[-2:]] - h) * -s
                R = rot(np.cross(d, palm), a) @ R
            else:
                R = rot(ax, a) @ R
        return R

    def pose(self, spec):
        """Биеийн торыг (зөвхөн арьс) өгсөн байрлалд."""
        M = {}

        def world(b):
            if b in M:
                return M[b]
            p = self.rig[b].get("parent")
            A, t = world(p) if p else (np.eye(3), np.zeros(3))
            if b in spec:
                R, h = self.matrix(b, spec[b]), self.head[b]
                A, t = A @ R, A @ (h - R @ h) + t
            M[b] = (A, t)
            return M[b]
        out = np.zeros_like(self.v)
        for j, b in enumerate(self.names):
            A, t = world(b)
            k = self.W[:, j]
            on = k > 0
            out[on] += k[on][:, None] * (self.v[on] @ A.T + t)
        lost = self.W.sum(1) == 0
        out[lost] = self.v[lost]
        drop = out[self.use, 2].min()
        out[:, 2] -= drop
        for side in "LR":                                 # урагшилсан хөл нь агаарт хөөрөхгүй: ташаанаас доош бага зэрэг сунгана
            j = [i for i, b in enumerate(self.names) if b.endswith("." + side) and b[:5] in ("upper", "lower", "foot.", "toe1-", "toe2-", "toe3-", "toe4-", "toe5-") and "arm" not in b]
            k = self.W[:, j].sum(1)
            low = out[self.use][k[self.use] > 0.9][:, 2].min()
            out[:, 2] -= low * k * np.clip(1 - out[:, 2] / 0.85, 0, 1)
        self.bones = {b: (M[b][0] @ self.head[b] + M[b][1], M[b][0] @ self.tail[b] + M[b][1]) for b in self.names}
        self.bones = {b: (h - (0, 0, drop), t - (0, 0, drop)) for b, (h, t) in self.bones.items()}
        return out

    def thin(self, v, k=0.25, flat=0.1):
        """Хувцасны хавтгай эсгүүр дотор багтах туранхай бие: pose()-ийн үр дүнг яснуудынх нь тэнхлэг рүү шахна."""
        c = np.zeros_like(v)
        for j, b in enumerate(self.names):
            h, t = self.bones[b]
            d = t - h
            s = np.clip((v - h) @ d / max(d @ d, 1e-9), 0, 1)[:, None]
            c += self.W[:, j:j + 1] * (h + s * d)
        out = c + k * (v - c)
        out[:, 1] = v[:, 1] * flat                        # гүний дагуу хавтгай: гэдэс, цээж нь урд талаар цухуйхгүй
        lost = self.W.sum(1) == 0
        out[lost] = v[lost]
        return out

    def trunk(self):
        """Гаргүй бие (оройн маск): бүсэлхий, ташааны хэмжээ авахад."""
        j = [i for i, b in enumerate(self.names) if any(k in b for k in ("arm0", "wrist", "finger", "metacarpal"))]
        ok = np.zeros(len(self.v), bool)
        ok[self.use] = True
        return ok & (self.W[:, j].sum(1) < 0.02)


def tidy(body, v, voxel=0.0055, tris=15000):
    """Гялгар манекен: нэг бүтэн гадаргуу, нүүр нь хийсвэр, ирмэггүй."""
    import bpy
    me = bpy.data.meshes.new("body")
    me.from_pydata(v.tolist(), [], body.faces)
    ob = bpy.data.objects.new("body", me)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new("r", "REMESH")
    m.mode, m.voxel_size, m.use_smooth_shade = "VOXEL", voxel, True

    def apply():
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        new = bpy.data.meshes.new_from_object(ev)
        ob.modifiers.clear()
        ob.data = new
    apply()
    n = len(ob.data.vertices)
    co = np.empty(n * 3, np.float32)
    ob.data.vertices.foreach_get("co", co)
    co = co.reshape(n, 3).astype(float)
    e = np.empty(len(ob.data.edges) * 2, np.int32)
    ob.data.edges.foreach_get("vertices", e)
    e = e.reshape(-1, 2)
    both = np.concatenate([e, e[:, ::-1]])
    cnt = np.maximum(np.bincount(both[:, 0], minlength=n), 1)[:, None]
    neck, chin = v[body.use, 2].max() - 0.30, v[body.use, 2].max() - 0.235
    head = np.clip((co[:, 2] - neck) / (chin - neck), 0, 1)[:, None]
    hand = v[body.hands]                                  # гарын хуруу нарийсахгүй: тэнд бараг тэгшлэхгүй
    from mathutils.kdtree import KDTree
    tree = KDTree(len(hand))
    for i, q in enumerate(hand):
        tree.insert(q, i)
    tree.balance()
    soft = np.clip(np.array([tree.find(q)[2] for q in co]) / 0.05, 0.2, 1)[:, None] * 0.35
    for i in range(170):
        k = 0.5 * head if i >= 12 else soft
        s = np.stack([np.bincount(both[:, 0], co[both[:, 1], j], n) for j in range(3)], 1) / cnt
        co = co + k * (s - co)
    ob.data.vertices.foreach_set("co", co.astype(np.float32).ravel())
    ob.data.update()
    d = ob.modifiers.new("d", "DECIMATE")
    d.ratio = min(1.0, tris / max(1, sum(len(p.vertices) - 2 for p in ob.data.polygons)))
    apply()
    ob.data.calc_loop_triangles()
    P = np.array([tuple(q.co) for q in ob.data.vertices])
    F = np.array([tuple(t.vertices) for t in ob.data.loop_triangles])
    bpy.data.objects.remove(ob)
    return P, F


if __name__ == "__main__":
    import bpy
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S = bpy.context.scene
    mt = bpy.data.materials.new("m")
    mt.use_nodes = True
    b = mt.node_tree.nodes["Principled BSDF"].inputs
    b["Base Color"].default_value, b["Roughness"].default_value = (0.62, 0.58, 0.53, 1), 0.4
    x = 0.0
    for name, spec in POSES.items():
        B = Body(name[0])
        p, f = tidy(B, B.pose(spec))
        print("BODY", name, len(p), len(f), p.min(0).round(3), p.max(0).round(3), flush=True)
        for r in (0.35, 1.7):
            me = bpy.data.meshes.new(name)
            me.from_pydata(p.tolist(), [], f.tolist())
            me.shade_smooth()
            me.materials.append(mt)
            o = bpy.data.objects.new(name, me)
            o.location, o.rotation_euler = (x, 0, 0), (0, 0, r)
            S.collection.objects.link(o)
            x += 0.72
    W = bpy.data.worlds.new("w")
    S.world = W
    W.use_nodes = True
    W.node_tree.nodes["Background"].inputs[0].default_value, W.node_tree.nodes["Background"].inputs[1].default_value = (0.8, 0.85, 0.9, 1), 0.5
    L = bpy.data.objects.new("l", bpy.data.lights.new("l", "AREA"))
    L.data.energy, L.data.size, L.location = 260, 1.2, (x / 2, -4, 3.2)
    L.rotation_euler = (Vector((x / 2, 0, 0.9)) - L.location).to_track_quat("-Z", "Y").to_euler()
    S.collection.objects.link(L)
    C = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    S.collection.objects.link(C)
    S.camera, C.data.type, C.data.ortho_scale = C, "ORTHO", x
    C.location, C.rotation_euler = (x / 2 - 0.36, -6, 0.95), (math.pi / 2, 0, 0)
    S.render.engine, S.cycles.samples, S.cycles.use_denoising = "CYCLES", 24, True
    S.render.resolution_x, S.render.resolution_y = 1900, int(1900 * 2.0 / x)
    S.view_settings.view_transform = "AgX"
    S.render.filepath = os.path.abspath(sys.argv[1])
    bpy.ops.render.render(write_still=True)

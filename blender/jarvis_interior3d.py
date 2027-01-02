"""JARVIS: өрөөний дотор өнгөт рендер (Blender + Cycles). Сценийг jarvis_render3d.scene гаргана: хана, материал, чимэглэл,
гэрэл, тавилга нь зурагтай ижил. Цаг, зураг, сандал, буйдан зэргийг 3D сангаас (scene["models"], jarvis_models.py) тавина; санд байхгүй
бол энд кодоор зурсан загвараар үргэлжилнэ. Ширээн дээрх зүйл, ургамал, хивс, хөшиг (scene["dress"]) нь зөвхөн рендерт: зурагт ордоггүй.

Ажиллуулах:  blender -b --factory-startup -P jarvis_interior3d.py -- scene.json [preview|good|final] [зам.blend]
Зураг бүрийн зам нь scene["views"][i]["out"]. Бэлэн болох бүрд "JARVIS_ROOM_DONE <i> <зам>" гэж хэвлэнэ.
"""
import json
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jarvis_models3d as M                                 # noqa: E402
import jarvis_nature as NA                                  # noqa: E402
import jarvis_soft as F                                     # noqa: E402
import jarvis_shop3d as SHOP                                # noqa: E402

LM = 0.01                       # 1 люменд ногдох ватт (сценийн нэгж); тодыг камер бүрт автоматаар тааруулна
SLOT = 0.15                     # далд гэрлийн ховил (jarvis_light.SLOT)
VOID = 0.2                      # таазны дээрх зай
SPOT_CD = 5000                  # jarvis_light.SPOT_CD
FLUX = {"ШЛ": 800, "СЗ": 1000, "СЗ-1": 1000, "СЗ-2": 800, "СЗ-3": 500, "ШГ": 3300, "ГЛ": 3600, "ЦГ-1": 900, "ЦГ-2": 1800, "ХГ": 600, "ОГ": 900, "ТГ": 900, "УГ": 1200, "ХБ": 500}
GROUP = {"ШЛ": "Г1", "СЗ": "Г1", "ШГ": "Г1", "ГЛ": "Г1", "ЦГ-1": "Г1", "ЦГ-2": "Г1", "ХГ": "Г2", "ОГ": "Г3", "ТГ": "Г3", "УГ": "Г4", "ХБ": "Г4"}
# Чийдэнгийн өнгө (шугаман RGB): бодит хар биеийн өнгөнөөс зөөлөн, арай шаргал. WHITE тэнцвэртэй зурагт 2700K шаргал, 3000K дулаан цагаан, 4000K цагаан харагдана.
KELVIN = {2200: (1.0, 0.5, 0.14), 2700: (1.0, 0.66, 0.34), 3000: (1.0, 0.71, 0.43), 3500: (1.0, 0.75, 0.5), 4000: (1.0, 0.78, 0.56)}
WHITE = 4700                                              # камерын цагааны тэнцвэр, K: KELVIN-тэй хамт тааруулсан, нэгийг нь дангаар бүү өөрчил
GLOW = 2.6                                                # чийдэнгийн гадаргуугийн зураг дээрх дээд тод: хэтэрвэл өнгө нь цагаан болж түлэгдэнэ (өрөөг lamp() гэрэлтүүлнэ)
TEMP = {"ШЛ": 3000, "СЗ": 3000, "ШГ": 4000, "ГЛ": 4000, "ЦГ-1": 3000, "ЦГ-2": 3000, "ХГ": 2700, "ОГ": 3000, "ТГ": 3000, "УГ": 2700, "ХБ": 2700}

S = {}                          # сцен
P = {}                          # өнгө
MATS = {}
GLOWS = []                      # [(зангилааны strength, үндсэн хүч, зураг дээрх дээд тод)]: чийдэн, абажурын гадаргуу
TUNE = []                       # [(зангилааны strength, зургийн дундаж тод, хүссэн тод)]: камерын тодоос хамаарч тааруулах дэлгэц, цонхны цаад тал
GEO = {}                        # (материал, ирмэгийн радиус, гөлгөр) → оройнууд ...


def rgb(h):
    """'C4A277' → шугаман өнгө."""
    if not isinstance(h, str):
        return h
    v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v)


def rgb1(v):
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def shade(c, k):
    return tuple(min(1.0, v * k) for v in rgb(c))


# ---------------------------------------------------------------- материал
class Nodes:
    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.b = self.t.nodes.get("Principled BSDF")

    def n(self, kind, **k):
        o = self.t.nodes.new("ShaderNode" + kind)
        for a, v in k.items():
            if a[0].isupper():
                o.inputs[a.replace("_", " ")].default_value = v
            else:
                setattr(o, a, v)
        return o

    def l(self, a, b):
        self.t.links.new(a, b)

    def uv(self, sx=1.0, sy=1.0, rot=0.0):
        mp = self.n("Mapping")
        mp.inputs["Scale"].default_value = (sx, sy, 1)
        mp.inputs["Rotation"].default_value = (0, 0, rot)
        self.l(self.n("UVMap", uv_map="UV").outputs[0], mp.inputs[0])
        return mp.outputs[0]

    def mix(self, a, b, fac, kind="MIX"):
        x = self.n("MixRGB", blend_type=kind)
        for sock, v in ((x.inputs[0], fac), (x.inputs[1], a), (x.inputs[2], b)):
            if hasattr(v, "links") or hasattr(v, "is_linked"):
                self.l(v, sock)
            else:
                sock.default_value = (*v, 1) if isinstance(v, tuple) else v
        return x.outputs[0]

    def ramp(self, src, *stops):
        r = self.n("ValToRGB")
        while len(r.color_ramp.elements) < len(stops):
            r.color_ramp.elements.new(0.5)
        for e, (p, c) in zip(r.color_ramp.elements, stops):
            e.position, e.color = p, (*c, 1) if isinstance(c, tuple) else (c, c, c, 1)
        self.l(src, r.inputs[0])
        return r.outputs[0]

    def noise(self, vec, scale, detail=6.0, dist=0.0):
        x = self.n("TexNoise", Scale=scale, Detail=detail, Distortion=dist)
        self.l(vec, x.inputs["Vector"])
        return x.outputs[0]

    def bricks(self, vec, w, h, gap, offset, a, b, mortar):
        x = self.n("TexBrick", offset=offset, squash=1.0, Scale=1.0, Mortar_Size=gap, Mortar_Smooth=0.1, Bias=0.0, Brick_Width=w, Row_Height=h)
        x.inputs["Color1"].default_value, x.inputs["Color2"].default_value, x.inputs["Mortar"].default_value = (*a, 1), (*b, 1), (*mortar, 1)
        self.l(vec, x.inputs["Vector"])
        return x.outputs["Color"], x.outputs["Fac"]

    def var(self, color):
        """Хэсэг бүрийн өнгөний бага зэргийн зөрүү (mesh attribute "var")."""
        a = self.n("Attribute", attribute_name="var")
        return self.mix(color, a.outputs["Color"], 1.0, "MULTIPLY")

    def out(self, color, rough=0.5, metal=0.0, bump=None, height=0.002, spec=None):
        for sock, v in ((self.b.inputs["Base Color"], color), (self.b.inputs["Roughness"], rough)):
            if isinstance(v, tuple):
                sock.default_value = (*v, 1)
            elif isinstance(v, (int, float)):
                sock.default_value = v
            else:
                self.l(v, sock)
        self.b.inputs["Metallic"].default_value = metal
        if spec is not None:
            self.b.inputs["Specular IOR Level"].default_value = spec
        if bump is not None:
            x = self.n("Bump", Strength=1.0, Distance=height)
            self.l(bump, x.inputs["Height"])
            self.l(x.outputs[0], self.b.inputs["Normal"])
        return self.m


LEAF = 0.24                            # нэг навч (veneer leaf), хавтангийн өргөн, м: хажуугийнх нь өөр модны огтлол


def grain(N, c, w=LEAF, uv=None, seed=None):
    """Модны судал U чиглэлд, өнгө c. Жинхэнэ модтой адил: гуалингийн жилийн цагиргийг хавтгайгаар огтолсон хэлбэр. Голоос хол огтлол шулуун судалтай, голыг нь
    дайрсан нь сунасан нуман хээтэй. w өргөн навч бүр өөр газраас огтлогдсон тул хээ давтагдахгүй. seed: нэмэлт санамсаргүй тоо (банз). → (өнгө, нүх сүвний өндөр)"""
    def m(op, a, b=None, q=None):
        x = N.n("Math", operation=op)
        for i, v in enumerate((a, b, q)):
            if v is not None:
                if isinstance(v, (int, float)):
                    x.inputs[i].default_value = v
                else:
                    N.l(v, x.inputs[i])
        return x.outputs[0]

    def xyz(x, y, z):
        q = N.n("CombineXYZ")
        for i, v in enumerate((x, y, z)):
            if isinstance(v, (int, float)):
                q.inputs[i].default_value = v
            else:
                N.l(v, q.inputs[i])
        return q.outputs[0]

    def noise(x, y, z, detail=2.0):
        return N.noise(xyz(x, y, z), 1.0, detail)
    sep = N.n("SeparateXYZ")
    N.l(uv or N.uv(), sep.inputs[0])
    u, v = sep.outputs[0], sep.outputs[1]
    leaf = m("FLOOR", m("DIVIDE", v, w))
    v = m("SUBTRACT", v, m("MULTIPLY", leaf, w))
    if seed is not None:
        leaf = m("MULTIPLY_ADD", seed, 517.0, leaf)
    rn = N.n("TexWhiteNoise", noise_dimensions="1D")
    N.l(leaf, rn.inputs["W"])
    rs = N.n("SeparateColor")
    N.l(rn.outputs["Color"], rs.inputs[0])
    r1, r2, r3 = rs.outputs[0], rs.outputs[1], rs.outputs[2]
    z = m("MULTIPLY", rn.outputs["Value"], 400.0)
    # цагираг: голоос зай (dv: хажуу тийш, d: гүн рүү; мод мурий, нарийсдаг тул уртын дагуу өөрчлөгдөнө)
    sway = m("MULTIPLY", m("SUBTRACT", noise(m("MULTIPLY", u, 0.9), m("MULTIPLY", v, 3.0), z), 0.5), 0.05)
    dv = m("ADD", m("SUBTRACT", v, m("MULTIPLY_ADD", m("SUBTRACT", r1, 0.5), 0.8, w / 2)), sway)
    d = m("ADD", m("MULTIPLY_ADD", r2, 0.05, 0.012), m("MULTIPLY", noise(m("MULTIPLY", u, 0.8), 7.0, z), 0.05))
    R = m("SQRT", m("ADD", m("MULTIPLY", dv, dv), m("MULTIPLY", d, d)))
    R = m("ADD", R, m("MULTIPLY", noise(m("MULTIPLY", u, 7.0), m("MULTIPLY", v, 60.0), z), 0.0022))
    ring = m("DIVIDE", R, m("MULTIPLY_ADD", r3, 0.0022, 0.0034))
    n = m("FLOOR", ring)
    t = m("SUBTRACT", ring, n)
    amp = N.n("TexWhiteNoise", noise_dimensions="2D")
    N.l(xyz(n, leaf, 0.0), amp.inputs["Vector"])
    late = m("MULTIPLY", N.ramp(t, (0.0, 0.25), (0.12, 0.0), (0.5, 0.18), (0.88, 1.0), (1.0, 0.25)), m("MULTIPLY_ADD", amp.outputs["Value"], 0.75, 0.25))
    fibre = noise(m("MULTIPLY", u, 9.0), m("MULTIPLY", v, 900.0), z, 3.0)
    pore = N.ramp(noise(m("MULTIPLY", u, 38.0), m("MULTIPLY", v, 1500.0), z, 1.0), (0.3, 1.0), (0.42, 0.0))
    tone = noise(m("MULTIPLY", u, 0.7), m("MULTIPLY", v, 9.0), z, 3.0)
    dark = sum(c) / 3 < 0.16                                # хушга, утсан царс: судал, бүдүүвч нь илүү ялгаатай
    k = m("ADD", m("ADD", m("MULTIPLY", late, 0.5 if dark else 0.42), m("MULTIPLY", pore, 0.2)), m("ADD", m("MULTIPLY_ADD", fibre, 0.7, -0.35), m("MULTIPLY_ADD", tone, 1.1 if dark else 0.7, -0.55 if dark else -0.35)))
    k = m("ADD", k, m("MULTIPLY_ADD", r2, 0.24, -0.02))     # навч бүр бага зэрэг өөр өнгөтэй
    low = tuple(x * q for x, q in zip(c, (0.5, 0.44, 0.4) if dark else (0.66, 0.58, 0.5)))      # бараан судал нь зөвхөн бүүдгэр биш, бага зэрэг улаавтар
    return N.mix(shade(c, 1.22 if dark else 1.16), low, N.ramp(k, (0.0, 0.0), (1.0, 1.0))), m("SUBTRACT", 1.0, pore)


def make(name):
    """Материалыг нэрээр нь үүсгэнэ. 'wood:HEX' хэлбэрээр өнгө дамжуулна."""
    kind, _, arg = name.partition(":")
    N = Nodes(name)
    c = rgb(arg) if len(arg) == 6 and kind != "image" else (0.8, 0.8, 0.8)
    if kind in ("wood", "parquet", "zigtile", "plank"):  # дулаан гэрэлд модны ханалт нэмэгдэж улбар болдог: урьдчилж зөөлрүүлнэ
        m = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
        c = tuple(m + (x - m) * 0.78 for x in c)
    if kind in ("wood", "parquet"):
        col, g = grain(N, c)
        return N.out(N.var(col), 0.48, 0, g, 0.00012)
    if kind == "zigtile":                                # модон хээтэй керамогранит
        col, g = grain(N, c)
        return N.out(N.var(col), 0.3, 0, g, 0.0002)
    if kind == "paint":
        g = N.noise(N.uv(), 260, 2)
        return N.out(c, 0.75, 0, g, 0.0003)
    if kind == "wallpaper":                               # обой: jarvis_wallpaper.dress-ийн зураг, ханын зүүн доод булангаас мм-ээрээ
        q = S["papers"][arg]
        t, bw = N.n("TexImage", extension="EXTEND" if "@" in arg else "REPEAT"), N.n("RGBToBW")
        t.image = bpy.data.images.load(q["file"])
        N.l(N.uv(1 / q["w"], 1 / q["h"]), t.inputs[0])
        N.l(t.outputs[0], bw.inputs[0])
        deep = {"stucco": 0.0022, "jute": 0.0016, "grass": 0.0014, "linen": 0.0008, "stria": 0.0008}.get(q["base"], 0.0003)
        return N.out(t.outputs[0], 0.42 if q["base"] == "silk" else 0.72, 0, bw.outputs[0], deep)
    if kind == "plaster":
        uv = N.uv()
        a, b = N.noise(uv, 1.3, 8, 0.8), N.noise(uv, 26, 7, 0.4)
        col = N.mix(shade(c, 0.955), shade(c, 1.03), N.ramp(a, (0.3, 0.0), (0.7, 1.0)))      # нарийн шавардлага: толботой, бохир харагдахгүй
        return N.out(col, N.ramp(a, (0.3, 0.62), (0.7, 0.8)), 0, b, 0.0009)
    if kind == "weave":                                  # даавуун хээтэй ламинат: нарийн сүлжмэл утас, бага зэргийн толботой
        w = [N.noise(N.uv(*s), 1.0, 2.0) for s in ((60, 1100), (1100, 60), (3.0, 3.0))]
        f = N.mix(N.mix(w[0], w[1], 0.5), w[2], 0.25)
        return N.out(N.var(N.ramp(f, (0.32, shade(c, 0.74)), (0.68, shade(c, 1.2)))), 0.6, 0)
    if kind == "cement":
        uv = N.uv()
        a, b = N.noise(uv, 0.9, 9, 1.5), N.noise(uv, 9, 6)
        return N.out(N.mix(shade(c, 0.78), shade(c, 1.12), N.ramp(a, (0.3, 0.0), (0.7, 1.0))), N.ramp(b, (0.0, 0.32), (1.0, 0.5)), 0, b, 0.0004)
    if kind in ("beton", "slabform", "board"):            # ил бетон: хана (хэвний заадас, татлагын нүх), таазны хучилт (заадас), банзан хэвний ул
        uv = N.uv()
        if kind == "board":                               # банзны судал нь бетонд үлдсэн
            mp = N.n("Mapping")
            mp.inputs["Scale"].default_value = (1.0, 26, 1)
            N.l(uv, mp.inputs[0])
            g = N.noise(mp.outputs[0], 1.8, 8, 0.35)
            m = sum(c[:3]) / 3
            c = tuple(m + (x - m) * 0.35 for x in c[:3])  # саармаг саарал: модон ханатай андуурахааргүй
            stain, pore = N.noise(uv, 1.3, 8, 1.2), N.noise(uv, 55, 5)
            col = N.mix(N.mix(shade(c, 0.76), shade(c, 1.1), N.ramp(stain, (0.3, 0.0), (0.7, 1.0))), N.ramp(g, (0.3, 0.9), (0.65, 1.0)), 1.0, "MULTIPLY")
            col = N.mix(col, N.ramp(pore, (0.27, 0.8), (0.34, 1.0)), 1.0, "MULTIPLY")
            return N.out(N.var(col), 0.85, 0, N.mix(g, pore, 0.35), 0.0022)
        w, h = (1.2, 2.4) if kind == "beton" else (2.4, 1.2)
        big, mid, pore = N.noise(uv, 0.55, 9, 1.3), N.noise(uv, 3.4, 9, 0.6), N.noise(uv, 95, 3)
        cell, f = N.bricks(uv, w, h, 0.0028, 0.0 if kind == "beton" else 0.5, shade(c, 0.93), shade(c, 1.07), shade(c, 0.5))
        col = N.mix(cell, N.ramp(big, (0.28, 0.74), (0.5, 0.97), (0.74, 1.12)), 1.0, "MULTIPLY")      # цутгалтын том толбо
        col = N.mix(col, N.ramp(mid, (0.3, 0.88), (0.7, 1.05)), 1.0, "MULTIPLY")
        spots = N.ramp(pore, (0.27, 0.72), (0.33, 1.0))   # жижиг хөндий
        col = N.mix(col, spots, 1.0, "MULTIPLY")
        inv = N.n("Invert")
        N.l(f, inv.inputs["Color"])
        high = N.mix(inv.outputs[0], spots, 0.12)
        if kind == "beton":                               # татлагын конус нүх: 600 мм тутамд
            sep, d = N.n("SeparateXYZ"), []
            N.l(uv, sep.inputs[0])
            for i in (0, 1):
                p, m = N.n("Math", operation="PINGPONG"), N.n("Math", operation="SUBTRACT")
                N.l(sep.outputs[i], p.inputs[0])
                p.inputs[1].default_value, m.inputs[1].default_value = 0.6, 0.3
                N.l(p.outputs[0], m.inputs[0])
                d.append(m.outputs[0])
            r, k = N.n("CombineXYZ"), N.n("VectorMath", operation="LENGTH")
            N.l(d[0], r.inputs[0])
            N.l(d[1], r.inputs[1])
            N.l(r.outputs[0], k.inputs[0])
            hole = N.ramp(k.outputs["Value"], (0.0115, 0.0), (0.0135, 1.0))
            col = N.mix(col, N.mix((0.3, 0.3, 0.3), (1.0, 1.0, 1.0), hole), 1.0, "MULTIPLY")
            high = N.mix(high, hole, 0.5, "MULTIPLY")
        return N.out(col, N.ramp(mid, (0.3, 0.5), (0.7, 0.68)), 0, high, 0.003)
    if kind == "spiral":                                  # спираль оёдолтой хоолой: ороомог нь уртын дагуу
        uv = N.uv(1, 1)
        x = N.n("TexWave", Scale=2.6, Distortion=0.0, wave_type="BANDS", bands_direction="Y")
        N.l(uv, x.inputs["Vector"])
        return N.out(c, 0.42, 0.55, N.ramp(x.outputs["Fac"], (0.9, 0.0), (0.98, 1.0)), 0.003)
    if kind == "plank":
        uv = N.uv()
        a, f = N.bricks(uv, 1.22, 0.18, 0.0012, 0.37, shade(c, 0.86), shade(c, 1.1), shade(c, 0.35))
        cell, _ = N.bricks(uv, 1.22, 0.18, 0.0012, 0.37, (0.0, 0.0, 0.0), (1.0, 1.0, 1.0), (0.0, 0.0, 0.0))      # банз бүр өөр судалтай
        row = N.n("SeparateColor")
        N.l(cell, row.inputs[0])
        a, h = grain(N, c, 0.18, uv, row.outputs[0])
        inv = N.n("Invert")
        N.l(f, inv.inputs["Color"])
        return N.out(N.mix(a, N.ramp(f, (0.0, 1.0), (1.0, 0.35)), 1.0, "MULTIPLY"), 0.4, 0, inv.outputs[0], 0.0008)
    if kind in ("tile", "bigtile"):
        uv = N.uv()
        w, h = (0.6, 0.3) if kind == "tile" else (0.6, 0.6)
        a, f = N.bricks(uv, w, h, 0.0015, 0.0, shade(c, 0.97), shade(c, 1.03), shade(c, 0.6))
        n = N.noise(uv, 5, 8)
        inv = N.n("Invert")
        N.l(f, inv.inputs["Color"])
        return N.out(N.mix(a, N.ramp(n, (0.3, 0.86), (0.7, 1.0)), 1.0, "MULTIPLY"), 0.28, 0, inv.outputs[0], 0.001)
    if kind in ("marble", "marblefloor"):
        uv = N.uv()
        n = N.noise(uv, 1.1, 9, 2.2)
        w = N.n("TexWave", Scale=0.55, Distortion=9.0, Detail=5.0, Detail_Scale=1.4, wave_type="BANDS", bands_direction="DIAGONAL")
        N.l(uv, w.inputs["Vector"])
        vein = N.ramp(w.outputs["Fac"], (0.0, 0.0), (0.035, 0.85), (0.16, 1.0))
        soft = N.ramp(n, (0.35, 0.86), (0.6, 1.0))
        col = N.mix(shade(c, 0.5), c, vein)
        col = N.mix(col, soft, 1.0, "MULTIPLY")
        if kind == "marble":
            return N.out(N.var(col), 0.3)
        _, f = N.bricks(uv, 1.2, 0.6, 0.001, 0.5, c, c, c)
        return N.out(N.mix(col, shade(c, 0.45), f), 0.16)
    if kind in ("slab", "slabfloor"):                     # судалтай гантиг: slab:<өнгө>_<судал>. Нарийн тасархай судал + бүдэг өргөн судал
        c, d = (rgb(v) for v in arg.split("_")[:2])
        uv = N.uv()
        if arg.endswith("_t"):                            # травертин: зэрэгцээ давхарга, жижиг нүх сүв
            mp = N.n("Mapping")
            mp.inputs["Scale"].default_value = (0.5, 7.0, 1)
            N.l(uv, mp.inputs[0])
            band, fine, pore = N.noise(mp.outputs[0], 1.6, 6, 0.5), N.noise(mp.outputs[0], 9.0, 5, 0.3), N.noise(uv, 55, 4)
            col = N.mix(c, d, N.ramp(band, (0.4, 0.0), (0.75, 0.34)))
            col = N.mix(col, N.ramp(fine, (0.3, 0.92), (0.65, 1.06)), 1.0, "MULTIPLY")
            hole = N.mix((1.0, 1.0, 1.0), N.ramp(pore, (0.33, 0.45), (0.4, 1.0)), N.ramp(fine, (0.42, 1.0), (0.55, 0.0)))
            return N.out(N.var(N.mix(col, hole, 1.0, "MULTIPLY")), 0.42, 0, hole, 0.0006)
        big, mask, thin = N.noise(uv, 0.9, 7, 1.6), N.noise(uv, 1.7, 3), N.noise(uv, 2.3, 9, 1.1)
        wide = N.ramp(big, (0.42, 0.0), (0.5, 0.3 if sum(c) > 0.6 else 0.05), (0.56, 0.0))
        line = N.ramp(big, (0.487, 0.0), (0.5, 1.0), (0.513, 0.0))
        hair = N.ramp(thin, (0.494, 0.0), (0.5, 0.55), (0.506, 0.0))
        part = N.ramp(mask, (0.42, 0.0), (0.6, 1.0))
        col = N.mix(N.mix(N.mix(c, d, wide), d, N.mix(line, part, 1.0, "MULTIPLY")), d, N.mix(hair, part, 1.0, "MULTIPLY"))
        if kind == "slab":
            return N.out(N.var(col), 0.16)
        _, f = N.bricks(uv, 1.2, 0.6, 0.0012, 0.5, c, c, c)
        return N.out(N.mix(col, shade(c, 0.55), f), 0.1)
    if kind in ("satin", "gloss", "matt"):                # будсан тавилгын нүүр
        pale = kind == "gloss" and sum(c) > 0.15             # цайвар лак: толь шиг биш, хавтгайдаа бага зэрэг бүдгэрч тусна
        N.b.inputs["Coat Weight"].default_value, N.b.inputs["Coat Roughness"].default_value = (0.5, 0.16) if pale else {"satin": (0.25, 0.25), "gloss": (0.9, 0.03), "matt": (0.0, 0.5)}[kind]
        return N.out(N.var(c), 0.34 if pale else {"satin": 0.36, "gloss": 0.16, "matt": 0.55}[kind])
    if kind == "leaf":
        a = N.noise(N.uv(), 40, 3)
        return N.out(N.var(N.mix(shade(c, 0.7), shade(c, 1.2), a)), 0.5)
    if kind == "rugtile":                                 # хивсэнцэр: jarvis_carpet.fibre-ийн 1x1 м нэхээс
        t, bw = N.n("TexImage"), N.n("RGBToBW")
        t.image = bpy.data.images.load(S["carpets"][arg])
        N.l(N.uv(), t.inputs[0])
        N.l(t.outputs[0], bw.inputs[0])
        N.b.inputs["Sheen Weight"].default_value = 0.15
        return N.out(N.var(t.outputs[0]), 0.95, 0, bw.outputs[0], 0.004 if arg.startswith("cut") else 0.0025, 0.1)
    if kind == "carpet":
        uv = N.uv()
        a, f = N.bricks(uv, 0.5, 0.5, 0.0008, 0.0, shade(c, 0.86), shade(c, 1.14), shade(c, 0.7))
        n = N.noise(uv, 420, 2)
        return N.out(N.mix(a, N.ramp(n, (0.3, 0.55), (0.7, 1.0)), 1.0, "MULTIPLY"), 0.95, 0, n, 0.003, 0.1)
    if kind == "mosaic":                                  # 25 мм мозайк: жижиг хавтан бүр өөр өнгөтэй
        uv = N.uv()
        a, f = N.bricks(uv, 0.026, 0.026, 0.0012, 0.0, shade(c, 0.6), shade(c, 1.35), shade((0.75, 0.73, 0.68), 0.9))
        inv = N.n("Invert")
        N.l(f, inv.inputs["Color"])
        return N.out(a, 0.12, 0, inv.outputs[0], 0.0015)
    if kind == "brick":
        uv = N.uv()
        a, f = N.bricks(uv, 0.25, 0.075, 0.006, 0.5, shade(c, 0.75), shade(c, 1.12), (0.55, 0.52, 0.48))
        n = N.noise(uv, 30, 8)
        inv = N.n("Invert")
        N.l(f, inv.inputs["Color"])
        h = N.mix(inv.outputs[0], n, 0.25)
        return N.out(N.mix(a, N.ramp(n, (0.3, 0.72), (0.7, 1.05)), 1.0, "MULTIPLY"), 0.85, 0, h, 0.008)
    if kind == "grid":                                    # 600x600 хавтантай тааз
        uv = N.uv()
        a, f = N.bricks(uv, 0.6, 0.6, 0.008, 0.0, c, shade(c, 0.985), shade(c, 0.72))
        n = N.noise(uv, 330, 2)
        return N.out(N.mix(a, N.ramp(n, (0.36, 0.86), (0.44, 1.0)), 1.0, "MULTIPLY"), 0.9)
    if kind == "artstone":                                # хиймэл чулуу: хэсэг бүр өөр өнгөтэй, барзгар
        uv = N.uv()
        a, b = N.noise(uv, 7, 10, 0.8), N.noise(uv, 38, 8)
        col = N.mix(shade(c, 0.62), shade(c, 1.15), N.ramp(a, (0.3, 0.0), (0.72, 1.0)))
        h = N.mix(a, b, 0.35)
        return N.out(N.var(col), 0.88, 0, h, 0.022)
    if kind == "stone":
        uv = N.uv()
        a, b = N.noise(uv, 2.2, 10, 2.5), N.noise(uv, 60, 6)
        return N.out(N.var(N.mix(shade(c, 0.74), shade(c, 1.1), N.ramp(a, (0.3, 0.0), (0.7, 1.0)))), 0.55, 0, b, 0.0008)
    if kind == "bamboo":
        uv = N.uv()
        mp = N.n("Mapping")
        mp.inputs["Scale"].default_value = (0.8, 60, 1)
        N.l(uv, mp.inputs[0])
        a = N.noise(mp.outputs[0], 1.6, 5)
        _, f = N.bricks(uv, 0.42, 0.021, 0.0006, 0.41, c, c, c)
        col = N.mix(N.mix(shade(c, 0.78), shade(c, 1.1), N.ramp(a, (0.35, 0.0), (0.65, 1.0))), shade(c, 0.55), N.mix((0.0, 0.0, 0.0), f, 0.7))
        return N.out(N.var(col), 0.38)
    if kind == "metal":
        return N.out(c, 0.32, 0.9)
    if kind == "steel":
        mp = N.uv(3, 260)
        a = N.noise(mp, 1.5, 3)
        return N.out((0.56, 0.57, 0.58), N.ramp(a, (0.3, 0.24), (0.7, 0.4)), 1.0)
    if kind == "powder":                                  # нунтаг будаг
        return N.out(c, 0.48, 0.1)
    if kind in ("fabric", "linen", "velvet", "boucle"):
        return cloth(N, kind, c)
    if kind in WEAR:
        return wear(N, kind, c)
    if kind == "leather":                                 # арьс: нарийн хагарал, элэгдсэн, гялалзсан хэсэг
        uv = N.uv()
        v = N.n("TexVoronoi", feature="DISTANCE_TO_EDGE", Scale=330.0)
        N.l(N.mix(uv, N.n("TexNoise", Scale=60.0).outputs["Color"], 0.02), v.inputs["Vector"])
        cell, big, mid = N.ramp(v.outputs["Distance"], (0.0, 0.0), (0.12, 1.0)), N.noise(uv, 5, 5, 0.8), N.noise(uv, 24, 5)
        col = N.mix(N.mix(shade(c, 0.78), shade(c, 1.16), N.ramp(big, (0.3, 0.0), (0.7, 1.0))), cell, 0.12, "MULTIPLY")
        return N.out(N.var(col), N.ramp(mid, (0.3, 0.36), (0.7, 0.52)), 0, N.mix(cell, mid, 0.55), 0.0007)
    if kind == "plastic":
        return N.out(c, 0.42)
    if kind == "ceramic":
        return N.out((0.86, 0.86, 0.85), 0.08)
    if kind == "mirror":
        return N.out((0.92, 0.93, 0.93), 0.01, 1.0)
    if kind == "moss":
        a = N.noise(N.uv(), 90, 8)
        return N.out(N.var(N.mix((0.03, 0.062, 0.014), (0.115, 0.17, 0.05), N.ramp(a, (0.3, 0.0), (0.7, 1.0)))), 1.0, 0, a, 0.012, 0.1)
    if kind == "glass":                                   # нимгэн шил: гэрэл саадгүй нэвтэрнэ (сүүдэр үүсгэхгүй)
        t = N.t
        tr, gl = N.n("BsdfTransparent"), N.n("BsdfGlossy", Roughness=0.0)
        tr.inputs[0].default_value = (*rgb(arg), 1) if arg else (0.94, 0.97, 0.96, 1)      # glass:8A6242 = өнгөт шил
        lw, pw, mx = N.n("LayerWeight", Blend=0.5), N.n("Math", operation="POWER"), N.n("MixShader")     # Fresnel зангилаа арын талдаа толь болдог
        pw.inputs[1].default_value = 5.0
        sm = N.n("Math", operation="MULTIPLY_ADD")
        sm.inputs[1].default_value, sm.inputs[2].default_value = 0.9, 0.035
        N.l(lw.outputs["Facing"], pw.inputs[0])
        N.l(pw.outputs[0], sm.inputs[0])
        N.l(sm.outputs[0], mx.inputs[0])
        N.l(tr.outputs[0], mx.inputs[1])
        N.l(gl.outputs[0], mx.inputs[2])
        N.l(mx.outputs[0], t.nodes.get("Material Output").inputs[0])
        return N.m
    if kind == "glow":                                    # гэрлийн харагдах гадаргуу: glow:<K>:<хүч>
        k, _, e = arg.partition("-")
        em = N.n("Emission", Strength=float(e))
        GLOWS.append((em.inputs[1], float(e), GLOW))
        em.inputs[0].default_value = (*(v ** (1.6 if int(k) < 3500 else 1.0) for v in KELVIN[int(k)]), 1)
        N.l(em.outputs[0], N.t.nodes.get("Material Output").inputs[0])
        return N.m
    if kind == "image":                                   # дэлгэц: S["screens"]-ийн зураг
        em, im = N.n("Emission"), N.n("TexImage", extension="EXTEND")
        im.image = bpy.data.images.load(S["screens"][arg])
        N.l(N.n("UVMap", uv_map="UV").outputs[0], im.inputs[0])
        if arg == "keys":
            return N.out(im.outputs[0], 0.4, 0.3)
        N.l(N.mix(im.outputs[0], (1.0, 0.87, 0.72), 1.0, "MULTIPLY") if arg.startswith("poster") else im.outputs[0], em.inputs[0])      # камерын цагааны тэнцвэрт хөхрөхгүй
        TUNE.append((em.inputs[1], 1.0, 1.05 if arg.startswith("poster") else 0.55 if S["evening"] else 0.8))      # зурагт гэрэлт хайрцаг илүү тод
        gl, mx = N.n("BsdfGlossy", Roughness=0.12), N.n("MixShader")
        mx.inputs[0].default_value = 0.04
        N.l(em.outputs[0], mx.inputs[1])
        N.l(gl.outputs[0], mx.inputs[2])
        N.l(mx.outputs[0], N.t.nodes.get("Material Output").inputs[0])
        return N.m
    if kind == "sheer":                                   # гэрэл нэвтэрдэг нимгэн хөшиг
        tl, df, tr = N.n("BsdfTranslucent"), N.n("BsdfDiffuse"), N.n("BsdfTransparent")
        a, b = N.n("MixShader"), N.n("MixShader")
        for q in (tl, df):
            q.inputs[0].default_value = (*c, 1)
        a.inputs[0].default_value, b.inputs[0].default_value = 0.4, 0.38
        for x, y in ((tl.outputs[0], a.inputs[1]), (df.outputs[0], a.inputs[2]), (a.outputs[0], b.inputs[1]), (tr.outputs[0], b.inputs[2]), (b.outputs[0], N.t.nodes.get("Material Output").inputs[0])):
            N.l(x, y)
        return N.m
    if kind == "shell":                                   # гэрэлтдэг бүрхүүл (сүүн шил, цаас, даавуу): shell:<өнгө>_<K>_<хүч>, ирмэг тийшээ бүдгэрнэ
        col, k, e = arg.split("_")
        lw, mr, em = N.n("LayerWeight", Blend=0.45), N.n("MapRange"), N.n("Emission")
        for i, v in ((1, 0.0), (2, 1.0), (3, float(e)), (4, float(e) * 0.45)):
            mr.inputs[i].default_value = v
        GLOWS.extend([(mr.inputs[3], float(e), 2.8), (mr.inputs[4], float(e) * 0.45, 1.5)])      # абажурын өнгө түлэгдэхгүй
        em.inputs[0].default_value = (*(a * b for a, b in zip(rgb(col), KELVIN[int(k)])), 1)
        N.l(lw.outputs["Facing"], mr.inputs[0])
        N.l(mr.outputs[0], em.inputs[1])
        N.l(em.outputs[0], N.t.nodes.get("Material Output").inputs[0])
        return N.m
    if kind == "display":
        N.b.inputs["Emission Color"].default_value = (*c, 1)
        N.b.inputs["Emission Strength"].default_value = 0.15 if S["evening"] else 0.7
        return N.out((0.01, 0.01, 0.012), 0.12)
    return N.out(c, 0.5)


WEAR = {"cotton": (0.12, 0.86, 0.15), "jersey": (0.2, 0.92, 0.1), "silk": (0.5, 0.36, 0.45), "wool": (0.45, 0.95, 0.08), "knit": (0.5, 0.97, 0.06), "denim": (0.15, 0.9, 0.12)}


def wear(N, kind, c):
    """Хувцасны даавуу: нарийн нэхээс (2 м-ээс харагдахгүй), зөөлөн үрчлээ, ирмэгийн сэвсгэр гялбаа."""
    uv, b = N.uv(), N.b.inputs
    sheen, rough, spec = WEAR[kind]
    if "Sheen Weight" in b:
        b["Sheen Weight"].default_value, b["Sheen Roughness"].default_value = sheen, 0.45
        if "Sheen Tint" in b:
            b["Sheen Tint"].default_value = (*(min(1.0, v * 1.4 + 0.1) for v in c), 1)
    soft = N.mix(N.noise(uv, 9, 4, 1.0), N.noise(uv, 34, 3, 0.6), 0.25)      # өмссөн, угаасан даавууны үрчлээ
    big = N.ramp(N.noise(uv, 4, 3, 0.5), (0.3, 0.0), (0.7, 1.0))
    col = N.mix(shade(c, 0.95), shade(c, 1.04), big)
    if kind == "knit":                                    # 4 мм-ийн босоо гогцоо
        rib, row = N.n("TexWave", Scale=78.0, Distortion=0.4, bands_direction="X"), N.n("TexWave", Scale=120.0, Distortion=1.2, bands_direction="Y")
        for q in (rib, row):
            N.l(uv, q.inputs["Vector"])
        h = N.mix(rib.outputs["Fac"], row.outputs["Fac"], 0.35)
        return N.out(N.var(N.mix(N.mix(shade(c, 0.66), shade(c, 0.95), h), col, 0.35)), rough, 0, h, 0.0022, spec)
    if kind in ("wool", "denim"):
        spot = N.noise(N.uv(1, 1) if kind == "wool" else N.uv(3, 0.6), 520, 3)
        col = N.mix(shade(c, 0.78 if kind == "wool" else 0.7), shade(c, 1.18 if kind == "wool" else 1.35), N.ramp(spot, (0.3, 0.0), (0.7, 1.0)))
        col = N.mix(col, N.mix((0.88, 0.88, 0.88), (1.05, 1.05, 1.05), big), 1.0, "MULTIPLY")
    return N.out(N.var(col), rough, 0, soft, {"silk": 0.006, "wool": 0.005}.get(kind, 0.01), spec)


def cloth(N, kind, c):
    """Даавуу: нэхээс, утасны өнгөний зөрүү, бүдүүн нарийн утас, ирмэгийн зөөлөн гялбаа. linen: орны даавуу, velvet: хилэн, boucle: унгарилсан."""
    uv, b = N.uv(), N.b.inputs
    sheen, rough = {"fabric": (0.25, 0.5), "linen": (0.12, 0.4), "velvet": (1.0, 0.3), "boucle": (0.35, 0.6)}[kind]
    if "Sheen Weight" in b:
        b["Sheen Weight"].default_value, b["Sheen Roughness"].default_value = sheen, rough
        if "Sheen Tint" in b:
            b["Sheen Tint"].default_value = (*(min(1.0, v * 1.6 + 0.12) for v in c), 1)
    big = N.ramp(N.noise(uv, 3.2, 4, 0.6), (0.3, 0.0), (0.7, 1.0))
    if kind == "velvet":                                  # үсний хэвтээ чиглэлээс хамаарсан бараан, цайвар толбо
        lw = N.n("LayerWeight", Blend=0.35)
        col = N.mix(N.mix(shade(c, 0.7), shade(c, 1.05), big), shade(c, 1.7), N.mix((0.0, 0.0, 0.0), lw.outputs["Facing"], 0.55))
        return N.out(N.var(col), 0.62, 0, N.noise(uv, 9, 5, 0.8), 0.0035, 0.25)
    if kind == "boucle":
        v = N.n("TexVoronoi", feature="SMOOTH_F1", Scale=135.0)
        N.l(N.mix(uv, N.n("TexNoise", Scale=40.0).outputs["Color"], 0.03), v.inputs["Vector"])
        loop = N.ramp(v.outputs["Distance"], (0.05, 1.0), (0.75, 0.0))
        col = N.mix(shade(c, 0.6), shade(c, 1.12), loop)
        return N.out(N.var(N.mix(col, N.mix((0.86, 0.86, 0.86), (1.0, 1.0, 1.0), big), 1.0, "MULTIPLY")), 0.95, 0, loop, 0.0045, 0.1)
    yarn = 165.0 if kind == "fabric" else 330.0            # 1.9 мм, 1 мм утас
    wx, wy = (N.n("TexWave", Scale=yarn, Distortion=0.6, Detail=1.0, bands_direction=d) for d in "XY")
    ck = N.n("TexChecker", Scale=yarn * 6.37)
    slub = []
    for sx, sy in ((30, 520), (520, 30)):                 # утас дагуух өнгө, бүдүүний зөрүү
        slub.append(N.noise(N.uv(sx, sy), 1.0, 3))
    for q in (wx, wy, ck):
        N.l(uv, q.inputs["Vector"])
    fac = ck.outputs["Fac"]
    weave, tone = N.mix(wx.outputs["Fac"], wy.outputs["Fac"], fac), N.mix(slub[0], slub[1], fac)
    if kind == "linen":
        fold = N.mix(N.noise(uv, 6, 5, 1.4), N.noise(uv, 19, 4, 0.8), 0.3)       # угаасан даавууны зөөлөн үрчлээ
        col = N.mix(shade(c, 0.93), shade(c, 1.03), N.ramp(tone, (0.35, 0.0), (0.65, 1.0)))
        return N.out(N.var(col), 0.88, 0, N.mix(fold, weave, 0.012), 0.02, 0.15)
    col = N.mix(shade(c, 0.76), shade(c, 1.2), N.ramp(tone, (0.3, 0.0), (0.7, 1.0)))
    col = N.mix(col, N.mix((0.72, 0.72, 0.72), (1.0, 1.0, 1.0), weave), 1.0, "MULTIPLY")
    col = N.mix(col, N.mix((0.9, 0.9, 0.9), (1.04, 1.04, 1.04), big), 1.0, "MULTIPLY")
    return N.out(N.var(col), 0.92, 0, N.mix(weave, tone, 0.4), 0.0011, 0.15)


def section(t):
    """Дэлгээс дээр зүсэгдсэн хайрцгийн дотор тал хар биш, цайвар саарал зүсэлт болж харагдана ("var"-ийн alpha=1 нь хайрцаг)."""
    n, l = t.nodes, t.links
    out = n.get("Material Output")
    was = out.inputs[0].links[0].from_socket
    geo, ray, at = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeLightPath"), n.new("ShaderNodeAttribute")
    at.attribute_name = "var"
    m1, m2, mx, em = n.new("ShaderNodeMath"), n.new("ShaderNodeMath"), n.new("ShaderNodeMixShader"), n.new("ShaderNodeEmission")
    m1.operation = m2.operation = "MULTIPLY"
    em.inputs[0].default_value = (0.42, 0.34, 0.26, 1)
    for a, b in ((geo.outputs["Backfacing"], m1.inputs[0]), (ray.outputs["Is Camera Ray"], m1.inputs[1]), (m1.outputs[0], m2.inputs[0]), (at.outputs["Alpha"], m2.inputs[1]),
                 (m2.outputs[0], mx.inputs[0]), (was, mx.inputs[1]), (em.outputs[0], mx.inputs[2]), (mx.outputs[0], out.inputs[0])):
        l.new(a, b)


def mat(name):
    if name not in MATS:
        MATS[name] = make(name)
        MATS[name].cycles.emission_sampling = "NONE"      # гадаргууг гэрлийн эх үүсвэр гэж түүвэрлэхгүй: гэрлийг lamp() өгнө (10 дахин хурдан)
        if name.partition(":")[0] not in ("glass", "glow", "shell", "image", "sheer") and any(v.get("ortho") for v in S["views"]):
            section(MATS[name].node_tree)
    return MATS[name]


# ---------------------------------------------------------------- геометр
rnd = random.Random(7)
F.use(lambda *a: _bin(*a), rnd)
ID = lambda u, v, z: (u, v, z)


def _bin(material, bevel, smooth=False):
    return GEO.setdefault((material, bevel, smooth), {"v": [], "f": [], "uv": [], "c": []})


def poly(material, pts, uv, var=1.0, bevel=0.0):
    g = _bin(material, bevel)
    n = len(g["v"])
    g["v"] += pts
    g["f"].append(tuple(range(n, n + len(pts))))
    g["uv"] += uv
    g["c"].append(var)


def own_leaf(uv):
    """Ташуу зүсэгдсэн банз: өргөнийх нь ирмэгээс эхэлсэн өөрийн навчтай."""
    v0, n = min(q[1] for q in uv), rnd.randrange(900)
    return [(u, v - v0 + n * LEAF + 0.0005) for u, v in uv]


def box(material, u0, v0, z0, u1, v1, z1, T=ID, bevel=0.0, var=1.0, along=None):
    """Тэгш өнцөгт хайрцаг. Модны судал хамгийн урт ирмэгийн дагуу (along: 'u','v','z' бол заасан зүгт)."""
    a, b = (min(u0, u1), min(v0, v1), min(z0, z1)), (max(u0, u1), max(v0, v1), max(z0, z1))
    d = [b[i] - a[i] for i in range(3)]
    if min(d) <= 0.0002:
        return
    g = _bin(material, bevel if bevel < min(d) * 0.45 else 0.0)
    main = {"u": 0, "v": 1, "z": 2}[along] if along else d.index(max(d))
    n = len(g["v"])
    cs = [(x, y, z) for z in (a[2], b[2]) for x, y in ((a[0], a[1]), (b[0], a[1]), (b[0], b[1]), (a[0], b[1]))]
    g["v"] += [T(*p) for p in cs]
    o1, o2 = rnd.random() * 7, rnd.random() * 7
    leaf = LEAF * rnd.randrange(900) if material.partition(":")[0] == "wood" else None      # мод: хэсэг бүр ирмэгээсээ эхэлсэн өөрийн навчтай
    if material.partition(":")[0] in ("paint", "tile", "plaster", "brick", "bigtile", "beton", "slabform"):
        o1 = o2 = 0.0
    for f, ax in (((0, 3, 2, 1), 2), ((4, 5, 6, 7), 2), ((0, 1, 5, 4), 1), ((2, 3, 7, 6), 1), ((1, 2, 6, 5), 0), ((3, 0, 4, 7), 0)):
        g["f"].append(tuple(n + i for i in f))
        q = [i for i in (0, 1, 2) if i != ax]
        if main in q:
            q = [main] + [i for i in q if i != main]
        g["uv"] += [(cs[i][q[0]] + o1, cs[i][q[1]] + o2 if leaf is None else cs[i][q[1]] - a[q[1]] + leaf + 0.0005) for i in f]
        g["c"].append((var, 1.0))


def turned(material, prof, c, T=ID, n=28, var=1.0, cap=True):
    """Эргэлтийн бие: prof = [(радиус, z)]."""
    g = _bin(material, 0.0, True)
    k = len(g["v"])
    for r, z in prof:
        g["v"] += [T(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n), z) for i in range(n)]
    for j in range(len(prof) - 1):
        for i in range(n):
            a, b = k + j * n + i, k + j * n + (i + 1) % n
            g["f"].append((a, b, b + n, a + n))
            r = max(prof[j][0], 0.01)
            g["uv"] += [(r * 6.28 * i / n, prof[j][1]), (r * 6.28 * (i + 1) / n, prof[j][1]), (r * 6.28 * (i + 1) / n, prof[j + 1][1]),
                        (r * 6.28 * i / n, prof[j + 1][1])]
            g["c"].append(var)
    if cap:
        for j in (0, len(prof) - 1):
            if prof[j][0] > 0.002:
                f = [k + j * n + i for i in range(n)]
                g["f"].append(tuple(f))
                g["uv"] += [(prof[j][0] * math.cos(6.28 * i / n), prof[j][0] * math.sin(6.28 * i / n)) for i in range(n)]
                g["c"].append(var)


def cyl(material, c, r, z0, z1, T=ID, n=24, r2=None):
    turned(material, [(r, z0), (r if r2 is None else r2, z1)], c, T, n)


def tube(material, a, b, r, n=10):
    """a → b нарийн хоолой."""
    from mathutils import Vector
    a, b = Vector(a), Vector(b)
    d = (b - a)
    if d.length < 1e-5:
        return
    q = d.to_track_quat("Z", "Y")
    g = _bin(material, 0.0, True)
    k = len(g["v"])
    for e in (a, b):
        g["v"] += [tuple(e + q @ Vector((r * math.cos(6.2832 * i / n), r * math.sin(6.2832 * i / n), 0))) for i in range(n)]
    for i in range(n):
        g["f"].append((k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i))
        g["uv"] += [(0, 0), (0.01, 0), (0.01, d.length), (0, d.length)]
        g["c"].append(1.0)


def path(material, pts, r, T=ID):
    pts = [T(*p) for p in pts]
    for a, b in zip(pts, pts[1:]):
        tube(material, a, b, r)


def flush():
    """Цуглуулсан геометрийг материал бүрээр нэг объект болгоно."""
    import bmesh
    for (material, bevel, smooth), g in GEO.items():
        me = bpy.data.meshes.new(material)
        me.from_pydata(g["v"], [], g["f"])
        uv = me.uv_layers.new(name="UV")
        flat = [c for p in g["uv"] for c in p]
        uv.data.foreach_set("uv", flat)
        at = me.attributes.new("var", "FLOAT_COLOR", "FACE")
        at.data.foreach_set("color", [q for c in g["c"] for q in ((c[0],) * 3 + (1.0,) if isinstance(c, tuple) else (c, c, c, 0.0))])
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        if smooth == 2:                                   # зөөлөн даавуу: бүх ирмэг гөлгөр
            me.shade_smooth()
        elif smooth:
            me.shade_auto_smooth(angle=math.radians(40)) if hasattr(me, "shade_auto_smooth") else me.shade_smooth()
        me.materials.append(mat(material))
        ob = bpy.data.objects.new(material, me)
        bpy.context.scene.collection.objects.link(ob)
        if bevel:
            m = ob.modifiers.new("b", "BEVEL")
            m.width, m.segments, m.limit_method, m.angle_limit = bevel, 2 if bevel < 0.02 else 4, "ANGLE", math.radians(40)
            m.harden_normals = False
            me.shade_smooth()
        if material.startswith(("glow", "shell")):
            ob.visible_diffuse = False
            ob.visible_shadow = False
        if material == "cement:9A9183" and S.get("_sky"):  # цонхны цаадах хотын зураг өөрийн газартай
            ob.visible_camera = ob.visible_glossy = ob.visible_transmission = False
    GEO.clear()


def frame(side, b):
    """Ханын дагуу (u), ханаас (v) координат → ертөнц. jarvis_acadpro._place_items-ийнхтэй ижил."""
    x0, y0, x1, y1 = b
    return {"back": lambda u, v, z: (x1 - u, y1 - v, z), "front": lambda u, v, z: (x0 + u, y0 + v, z),
            "left": lambda u, v, z: (x0 + v, y0 + u, z), "right": lambda u, v, z: (x1 - v, y1 - u, z)}[side]


def wall_frame(rect, side):
    """Дэлгээсийн координат: u зүүнээс баруун (дотроос харахад), v ханаас дотогш."""
    x0, y0, x1, y1 = rect
    return {"back": lambda u, v, z: (x0 + u, y1 - v, z), "right": lambda u, v, z: (x1 - v, y1 - u, z),
            "front": lambda u, v, z: (x1 - u, y0 + v, z), "left": lambda u, v, z: (x0 + v, y0 + u, z)}[side]


def facing(x, y, ang):
    """Сандал зэрэг: u = урагшаа, v = зүүн тийш."""
    c, s = math.cos(ang), math.sin(ang)
    return lambda u, v, z: (x + u * c - v * s, y + u * s + v * c, z)


def minus(r, holes):
    out = [r]
    for h in holes:
        nxt = []
        for x0, y0, x1, y1 in out:
            if h[2] <= x0 or h[0] >= x1 or h[3] <= y0 or h[1] >= y1:
                nxt.append((x0, y0, x1, y1))
                continue
            p, q, a, b = max(x0, h[0]), max(y0, h[1]), min(x1, h[2]), min(y1, h[3])
            nxt += [t for t in ((x0, y0, p, y1), (a, y0, x1, y1), (p, y0, a, q), (p, b, a, y1)) if t[2] - t[0] > 0.002 and t[3] - t[1] > 0.002]
        out = nxt
    return out


# ---------------------------------------------------------------- бүтэц
def structure():
    white = "paint:" + "E9E6DF"
    for w in S["walls"]:
        box(white, *w)
    for c in S.get("columns", []):
        box("powder:2A2A2C", *c)
    dark = "powder:2A2A2C"                                # цонх, шилэн хаалтын хүрээ
    for g in S["glass"]:
        x0, y0, z0, x1, y1, z1 = g["box"]
        ax = g["along"] == "x"
        L = (x1 - x0) if ax else (y1 - y0)
        c = (y0 + y1) / 2 if ax else (x0 + x1) / 2
        T = (lambda u, v, z, x0=x0, c=c: (x0 + u, c + v, z)) if ax else (lambda u, v, z, y0=y0, c=c: (c + v, y0 + u, z))
        box("glass", 0, -0.005, z0, L, 0.005, z1, T)
        n = max(1, int(round(L / 1.2)))
        for k in range(n + 1):
            u = min(max(L * k / n, 0.02), L - 0.02)
            box(dark, u - 0.02, -0.03, z0, u + 0.02, 0.03, z1, T)
        box(dark, 0, -0.03, z1 - 0.05, L, 0.03, z1, T)
        if z0 < 0.01:
            box(dark, 0, -0.03, 0, L, 0.03, 0.08, T)
    for d in S["doors"]:
        x0, y0, z0, x1, y1, z1 = d["box"]
        ax = d["side"] in ("front", "back")
        L, t = ((x1 - x0), (y1 - y0)) if ax else ((y1 - y0), (x1 - x0))
        T = (lambda u, v, z, x0=x0, y0=y0: (x0 + u, y0 + v, z)) if ax else (lambda u, v, z, x0=x0, y0=y0: (x0 + v, y0 + u, z))
        leaf = S.get("leaf") or "wood:" + P["wood"]
        fr = dark if d["ext"] or d.get("glass") else leaf
        f = 0.05
        for a, b, p, q in ((0, f, 0, z1), (L - f, L, 0, z1), (0, L, z1 - f, z1)):
            box(fr, a, -0.012, p, b, t + 0.012, q, T, 0.002, along="z" if b - a < 0.1 else "u")
        m = t / 2
        box(leaf if not d["ext"] else "metal:6E6C68", 0, 0, -0.03, L, t, 0.004, T)          # босго
        if d["ext"] or d.get("glass"):
            s = 0.07
            for a, b, p, q in ((f, f + s, 0.01, z1 - f), (L - f - s, L - f, 0.01, z1 - f), (f, L - f, 0.01, 0.12), (f, L - f, z1 - f - s, z1 - f)):
                box(dark, a, m - 0.025, p, b, m + 0.025, q, T, 0.002)
            box("glass", f + s, m - 0.004, 0.12, L - f - s, m + 0.004, z1 - f - s, T)
        else:
            box(leaf, f, m - 0.022, 0.008, L - f, m + 0.022, z1 - f, T, 0.002, along="z")
        for sg in (-1, 1):
            v = m + sg * 0.05
            if d["ext"]:
                path("steel", [(L - 0.16, m + sg * 0.02, 0.8), (L - 0.16, v + sg * 0.02, 0.8), (L - 0.16, v + sg * 0.02, 1.4), (L - 0.16, m + sg * 0.02, 1.4)], 0.011, T)
            else:
                path(dark, [(L - 0.11, m + sg * 0.02, 1.0), (L - 0.11, v + sg * 0.012, 1.0), (L - 0.24, v + sg * 0.012, 1.0)], 0.008, T)
    for w in S["windows"]:
        x0, y0, z0, x1, y1, z1 = w["box"]
        ax = w["side"] in ("front", "back")
        L, t = ((x1 - x0), (y1 - y0)) if ax else ((y1 - y0), (x1 - x0))
        inside = {"front": 1, "left": 1, "back": -1, "right": -1}[w["side"]]
        T = (lambda u, v, z, x0=x0, y0=y0: (x0 + u, y0 + v, z)) if ax else (lambda u, v, z, x0=x0, y0=y0: (x0 + v, y0 + u, z))
        out = 0.10 if inside > 0 else t - 0.17
        if w.get("look"):                                 # загвар сонгосон цонх (jarvis_window.scene)
            g = w["look"]
            rim = ("wood:" if g["wood"] else "plastic:" if g["mat"] == "pvc" else "powder:") + g["hex"]
            for a, p, b, q in g["bars"]:
                k = 0.0 if min(b - a, q - p) > 0.055 else 0.012
                box(rim, a, out + k, z0 + p, b, out + 0.07 - k, z0 + q, T, 0.002, along="z" if q - p > b - a else "u")
            for q in g["ring"]:
                for v in (out, out + 0.07):
                    poly(rim, [T(u, v, z0 + z) for u, z in q], [tuple(p) for p in q])
                for e, r in ((q[0], q[1]), (q[2], q[3])):
                    poly(rim, [T(*p) for p in ((e[0], out, z0 + e[1]), (r[0], out, z0 + r[1]), (r[0], out + 0.07, z0 + r[1]), (e[0], out + 0.07, z0 + e[1]))], [(0, 0), (0.05, 0), (0.05, 0.07), (0, 0.07)])
            v0, v1 = (t - 0.01, t + 0.03) if inside > 0 else (-0.03, 0.01)
            for m, k0, k1, quads in ((white, 0.0, t, g["fill"]), (rim, v0, v1, g["case"])):        # нуман ирмэг, дотор талын хүрээлэл
                for q in quads:
                    for v in (k0, k1):
                        poly(m, [T(u, v, z0 + z) for u, z in q], [tuple(p) for p in q])
                    for e, r in zip(q, q[1:] + q[:1]):
                        poly(m, [T(e[0], k0, z0 + e[1]), T(r[0], k0, z0 + r[1]), T(r[0], k1, z0 + r[1]), T(e[0], k1, z0 + e[1])], [(0, 0), (0.05, 0), (0.05, 0.07), (0, 0.07)])
            for v in (out + 0.03, out + 0.036):
                poly("glass", [T(u, v, z0 + z) for u, z in g["glass"]], [tuple(p) for p in g["glass"]])
            if g["sill"] > 0.1:
                a, b = (out + 0.07, t + 0.05) if inside > 0 else (-0.05, out)
                box("plastic:EFEDE8", -0.05, a, z0 - 0.03, L + 0.05, b, z0 + 0.001, T, 0.004)
            continue
        f, d = 0.06, 0.07
        bars = [(0, f, z0, z1), (L - f, L, z0, z1), (0, L, z0, z0 + f), (0, L, z1 - f, z1)]
        if L > 1.1:
            bars.append((L / 2 - 0.04, L / 2 + 0.04, z0, z1))
        for a, b, p, q in bars:
            box(dark, a, out, p, b, out + d, q, T, 0.003)
        box("glass", f, out + 0.03, z0 + f, L - f, out + 0.036, z1 - f, T)
        a, b = (out + d, t + 0.05) if inside > 0 else (-0.05, out)
        box("plastic:EFEDE8", -0.05, a, z0 - 0.03, L + 0.05, b, z0 + 0.001, T, 0.004)          # цонхны тавцан


# ---------------------------------------------------------------- шал, тааз, хана
def clip(pts, r):
    """Гүдгэр олон өнцөгтийг тэгш өнцөгтөөр хайчилна."""
    for ax, lim, sg in ((0, r[0], 1), (0, r[2], -1), (1, r[1], 1), (1, r[3], -1)):
        out = []
        for a, b in zip(pts, pts[1:] + pts[:1]):
            da, db = (a[ax] - lim) * sg, (b[ax] - lim) * sg
            if da >= 0:
                out.append(a)
            if da * db < 0:
                k = da / (da - db)
                out.append((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k))
        pts = out
        if len(pts) < 3:
            return []
    return pts


def floor_rect(material, r, z=0.0):
    long_x = S["size"][0] >= S["size"][1]
    x0, y0, x1, y1 = r
    p = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    poly(material, [(*q, z) for q in p], [q if long_x else (q[1], q[0]) for q in p])


def floor_mat(spec):
    kind, c = spec
    return {"tile": "bigtile:", "marble": "marblefloor:"}.get(kind, kind + ":") + c


def herringbone(r, c):
    """Ёлк паркет: 600x120 банз. Нэгж нь (хэвтээ, босоо) хос; (w, w) ба (2L, 0)-оор давтагдана."""
    L, w, z = 0.6, 0.12, 0.001
    k = math.sqrt(0.5)
    n = int((r[2] - r[0] + r[3] - r[1]) / w) + 12
    for i in range(-n, n):
        for j in range(-int(n / 5) - 2, int(n / 5) + 2):
            for flip in (0, 1):
                bx, by = i * w + j * 2 * L, i * w
                q = [(bx, by), (bx + L, by), (bx + L, by + w), (bx, by + w)] if not flip else \
                    [(bx + L, by + w - L), (bx + L + w, by + w - L), (bx + L + w, by + w), (bx + L, by + w)]
                pts = [(r[0] + (x - y) * k, r[1] + (x + y) * k) for x, y in q]
                if max(p[0] for p in pts) < r[0] or min(p[0] for p in pts) > r[2] or max(p[1] for p in pts) < r[1] or min(p[1] for p in pts) > r[3]:
                    continue
                pts = clip(pts, r)
                if pts:
                    a = math.radians(45 + 90 * flip)
                    ca, sa, o = math.cos(a), math.sin(a), rnd.random() * 9
                    poly("wood:" + c, [(*p, z) for p in pts], own_leaf([(p[0] * ca + p[1] * sa + o, -p[0] * sa + p[1] * ca + o) for p in pts]), rnd.uniform(0.9, 1.08))


def carpet(room):
    """Хивсэнцэр (jarvis_carpet.scene): хавтан бүр өөрийн чиг, өнгөөр, нарийн заадастай."""
    q, r = room["carpet"], room["rect"]
    if q["hole"]:                                         # барын доор хавтан шал
        floor_rect(floor_mat(P["wet"]), r)
    else:
        floor_rect("paint:" + tone_of(q["hex"][0], 0.45), r)
    mats = [f"rugtile:{m}" if m in (S.get("carpets") or {}) else f"carpet:{h}" for m, h in zip(q["mats"], q["hex"])]
    gap = 0.0 if q["roll"] else 0.0005
    for x0, y0, x1, y1, turn, c in q["tiles"]:
        p = [(x0 + gap, y0 + gap), (x1 - gap, y0 + gap), (x1 - gap, y1 - gap), (x0 + gap, y1 - gap)]
        a, b = (0.0, 0.0) if q["roll"] else (rnd.random(), rnd.random())
        poly(mats[c], [(*v, 0.001) for v in p], [(v[1] + a, v[0] + b) if turn else (v[0] + a, v[1] + b) for v in p], (0.94 if turn and not q["roll"] else 1.0) * (1 if q["roll"] else rnd.uniform(0.97, 1.03)))


def parquet(room):
    """Зигзаг шал (jarvis_parquet.scene): банз бүр өөрийн судлын чиг, өнгөний зөрүүтэй."""
    q, r = room["parquet"], room["rect"]
    floor_rect(floor_mat(P["wet"]) if q["hole"] else "paint:" + tone_of(q["hex"], 0.32), r)
    for pts, turn in q["planks"]:
        mx, my = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        k = 0.0006 / max(0.02, min(math.dist((mx, my), p) for p in pts))      # банз хоорондын нарийн заадас
        a = math.radians(turn)
        ca, sa, o = math.cos(a), math.sin(a), rnd.random() * 9
        poly(("parquet:" if q["mat"] == "wood" else "zigtile:") + q["hex"], [(x + (mx - x) * k, y + (my - y) * k, 0.001) for x, y in pts], own_leaf([(x * ca + y * sa + o, -x * sa + y * ca + o) for x, y in pts]), rnd.uniform(0.9, 1.08))


def floors(room):
    r = room["rect"]
    if room.get("carpet"):
        carpet(room)
        return
    if room.get("parquet"):
        parquet(room)
        return
    spec = P["wet"] if room["wet"] else P["floor"]
    if room.get("kit") and spec[0] == "tile" and S.get("style") not in ("soft_loft", "japandi", "japanese", "hanok", "scandinavian", "organic_modern", "mongolian", "mid_century"):             # айлын гал тогоо: ижил өнгийн, өнгөлсөн гантиг хээтэй том хавтан
        floor_rect(f"slabfloor:{tone_of(spec[1], 1.12)}_{tone_of(spec[1], 0.72)}", r)
        return
    if spec[0] == "herringbone":
        floor_rect("paint:" + "3A2A1C", r)
        herringbone(r, spec[1])
        return
    if room.get("bar"):                                   # барын хэсэгт хавтан
        b = room["bar"]
        floor_rect(floor_mat(P["wet"]), b)
        for q in minus(tuple(r), [b]):
            floor_rect(floor_mat(spec), q)
        return
    floor_rect(floor_mat(spec), r)


def plate(material, outer, holes, z):
    """Нүхтэй хэвтээ хавтан."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    pts = [q for ring in [outer] + holes for q in ring]
    for tri in tessellate_polygon([[Vector((*q, 0.0)) for q in ring] for ring in [outer] + holes]):
        p = [tuple(pts[i]) for i in tri]
        poly(material, [(*q, z) for q in p], p)


def skirt(material, ring, z0, z1):
    """Битүү шугамын дагуух босоо ирмэг."""
    for a, b in zip(ring, ring[1:] + ring[:1]):
        L = math.dist(a, b)
        poly(material, [(*a, z0), (*b, z0), (*b, z1), (*a, z1)], [(0, z0), (L, z0), (L, z1), (0, z1)])


def shaped_ceiling(room):
    """Таазны загвар (jarvis_ceiling.shape): нам хавтан, өндөр хавтан, LED-ийн хаалт, рейк, соронзон зам."""
    q, z, c = room["ceiling"], S["ceil"], "paint:" + P["ceil"]
    x0, y0, x1, y1 = room["rect"]
    corners = lambda r: [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]
    inner, loops, high = q["inner"], [[tuple(p) for p in l] for l in q["loops"]], z + q["rise"]
    if any(abs(a - b) > 0.01 for a, b in zip(inner, room["rect"])):          # хана шүргэх гэрлийн ховил
        box("paint:F4F2EC", x0, y0, z + VOID, x1, y1, z + VOID + 0.02)
        for a, b, edge in ((0, x0, (inner[0], inner[1], inner[0] + 0.012, inner[3])), (1, y0, (inner[0], inner[1], inner[2], inner[1] + 0.012)),
                           (2, x1, (inner[2] - 0.012, inner[1], inner[2], inner[3])), (3, y1, (inner[0], inner[3] - 0.012, inner[2], inner[3]))):
            if abs(inner[a] - b) > 0.01:
                box(c, edge[0], edge[1], z, edge[2], edge[3], z + 0.1)
    if q.get("raw") is not None:                          # гипсгүй: бетон хучилт нь өөрөө тааз
        slab = "slabform:" + (P["ceil"] if P["wall"][0] == "concrete" else "8E8B85" if P["ceil"] < "80" else "A9A6A0")
        plate(slab, corners(room["rect"]), [], high)
        for l in loops:                                   # хөвөгч хавтан: ханын өнгөөс цайвар, эсвэл модон
            plate("paint:" + ("26241F" if P["ceil"] < "80" else "EFECE6"), l, [], z)
            skirt("paint:" + ("26241F" if P["ceil"] < "80" else "EFECE6"), l, z, z + q["lip"])
            for u, v in ((u, v) for u in (0.2, 0.8) for v in (0.2, 0.8)):
                x, y = l[0][0] + (l[2][0] - l[0][0]) * u, l[0][1] + (l[2][1] - l[0][1]) * v
                tube("steel", (x, y, z + 0.02), (x, y, high), 0.002)
        services(q, z, high)
        return
    if q["wood"]:                                         # рейкний дээд дэвсгэр бараан
        plate(c, corners(inner), [corners(q["wood"])], z)
        skirt(c, corners(q["wood"]), z, z + q["slat_h"])
        plate("paint:2A2521", corners(q["wood"]), [], z + q["slat_h"])
        for s in q["slats"]:
            box(wood(), s[0], s[1], z, s[2], s[3], z + q["slat_h"], bevel=0.002)
    elif not loops:
        plate(c, corners(inner), [], z)
    elif q["up"] == "in":
        plate(c, corners(inner), loops, z)
        plate(c, corners(inner), [], high)
    else:
        for l in loops:
            plate(c, l, [], z)
        plate(c, corners(inner), [], high)
    for l in loops:
        skirt(c, l, z, z + (q["lip"] if q["back"] else q["rise"]))
    for l in q["back"]:
        skirt(c, [tuple(p) for p in l], z, high)
    for r in q["rails"]:
        box(RAIL_MAT(q), min(r[0], r[2]) - 0.014, min(r[1], r[3]) - 0.014, z - 0.002, max(r[0], r[2]) + 0.014, max(r[1], r[3]) + 0.014, z + 0.03)


def services(q, z, high):
    """Ил тааз: спираль хоолой, шатан тавиур, цахилгааны хоолой, дүүжин зам (jarvis_ceiling._raw)."""
    dark = "powder:18181A"
    for kind, d, (ax, ay, bx, by), outs in q["raw"]:
        L = math.hypot(bx - ax, by - ay)
        ux, uy, c = (bx - ax) / L, (by - ay) / L, high - 0.02 - d / 2
        T = lambda u, v, h, ax=ax, ay=ay, ux=ux, uy=uy: (ax + ux * u - uy * v, ay + uy * u + ux * v, h)
        if kind == "tray":
            zz = high - 0.11
            for s in (-1, 1):
                box(dark, 0, s * d / 2 - 0.004, zz, L, s * d / 2 + 0.004, zz + 0.05, T)
            for i in range(int(L / 0.3)):
                box(dark, 0.15 + 0.3 * i - 0.01, -d / 2, zz, 0.15 + 0.3 * i + 0.01, d / 2, zz + 0.012, T)
            for i, v in enumerate((-0.055, -0.03, -0.012, 0.02, 0.045)):      # кабелиуд
                tube(("plastic:202022", "plastic:2E3134", "plastic:202022")[i % 3], T(0, v, zz + 0.02), T(L, v, zz + 0.02), 0.007 + 0.002 * (i % 2), 8)
        else:
            tube("spiral:1D1D1F" if kind == "duct" else dark, T(0, 0, c), T(L, 0, c), d / 2, 40 if kind == "duct" else 14)
        n = max(2, int(L / 1.8))
        for i in range(n + 1):                            # дүүжин, хамут
            u = 0.25 + (L - 0.5) * i / n
            if kind == "duct":
                tube(dark, T(u - 0.015, 0, c), T(u + 0.015, 0, c), d / 2 + 0.003, 40)
                tube("steel", T(u, 0, c + d / 2), T(u, 0, high), 0.004)
            elif kind == "tray":
                for s in (-1, 1):
                    tube("steel", T(u, s * d / 2, high - 0.11), T(u, s * d / 2, high), 0.003)
            else:
                box(dark, u - 0.012, -0.022, c, u + 0.012, 0.022, high, T)
        for x, y in outs:                                 # хажуугийн агаарын тор
            u = (x - ax) * ux + (y - ay) * uy
            for s in (-1, 1):
                v = s * (d / 2 - 0.004)
                box(dark, u - 0.2, min(v, v + s * 0.02), c - 0.055, u + 0.2, max(v, v + s * 0.02), c + 0.055, T, 0.002)
                for k in range(5):
                    box("powder:3A3A3D", u - 0.185, min(v + s * 0.02, v + s * 0.026), c - 0.042 + 0.02 * k, u + 0.185, max(v + s * 0.02, v + s * 0.026), c - 0.034 + 0.02 * k, T)
    for ax, ay, bx, by in q["rails"]:
        box(RAIL_MAT(q), min(ax, bx) - 0.014, min(ay, by) - 0.014, z - 0.002, max(ax, bx) + 0.014, max(ay, by) + 0.014, z + 0.03)
        n = max(1, round(math.hypot(bx - ax, by - ay) / 1.6))
        for i in range(n + 1):
            x, y = ax + (bx - ax) * (0.04 + 0.92 * i / n), ay + (by - ay) * (0.04 + 0.92 * i / n)
            tube("steel", (x, y, z + 0.03), (x, y, high), 0.0016, 8)
            cyl(dark, (x, y), 0.02, high - 0.012, high)


def RAIL_MAT(q):
    return "powder:F1EFEA" if (q.get("mag") or {}).get("white") else "powder:141416"


def magnet(room):
    """Соронзон замын модулиуд (jarvis_ceiling.modules): чиглүүлэгч, урт шугаман, олон нүдтэй grille, унжсан цилиндр; хана руу буусан зам."""
    q = room["ceiling"]
    mag, z, body = q["mag"], S["ceil"], RAIL_MAT(q)
    g, t = S["groups"]["Г1"] / 100.0, kelvin(room, "СЗ")
    glow, W = max(0.05, g), g * LM * GENERAL()
    shine = lambda e: f"glow:{t}-{e * glow:.2f}"
    from mathutils import Matrix, Vector

    def bar(kind, T, zz=0.0):
        """Зам дотор суусан урт модуль. T(зам дагуу, хөндлөн, доош): дэлхийн цэг."""
        L = 0.3 if kind == "line" else 0.14
        box(body, -L, -0.0135, zz, L, 0.0135, zz + 0.028, T, 0.0015)
        if kind == "line":                                # сарниулагч нь бүтэн уртаараа
            box(shine(13), -L + 0.004, -0.0105, zz + 0.0275, L - 0.004, 0.0105, zz + 0.0295, T)
            return
        n = 10
        box("powder:0C0C0D", -L + 0.004, -0.0115, zz + 0.0275, L - 0.004, 0.0115, zz + 0.0285, T)
        for i in range(n):                                # нүд бүр гүн суусан тод цэг
            u = -L + 0.004 + (2 * L - 0.008) * (i + 0.5) / n
            box(shine(24), u - 0.0075, -0.0075, zz + 0.028, u + 0.0075, 0.0075, zz + 0.0292, T)

    def strip_light(at, aim, long, L, power, spread):
        o = lamp("AREA", at, power, t, shape="RECTANGLE", size=L, size_y=0.025)
        zax = -Vector(aim).normalized()
        xax = Vector(long).normalized()
        o.matrix_world = Matrix.Translation(at) @ Matrix((xax, zax.cross(xax).normalized(), zax)).transposed().to_4x4()
        o.data.spread = math.radians(spread)
        o.visible_glossy = False
    for kind, x, y, dx, dy in mag["heads"]:
        T = lambda u, v, h, x=x, y=y, dx=dx, dy=dy: (x + u * dx - v * dy, y + u * dy + v * dx, z - h)
        if kind in ("line", "grille"):
            bar(kind, T)
            if W > 0:
                strip_light((x, y, z - 0.034), (0, 0, -1), (dx, dy, 0), 0.58 if kind == "line" else 0.26, FLUX["СЗ-1" if kind == "line" else "СЗ-2"] * W * (1.0 if kind == "line" else 1.25), 165 if kind == "line" else 80)
            continue
        box(body, -0.05, -0.013, 0.0, 0.05, 0.013, 0.02, T, 0.0015)      # замд суудаг адаптер
        if kind == "spot":
            tube(body, (x, y, z - 0.018), (x, y, z - 0.045), 0.008, 16)
            tube(body, (x, y, z - 0.04), (x, y, z - 0.15), 0.026, 28)
            tube(shine(22), (x, y, z - 0.1505), (x, y, z - 0.151), 0.021, 24)
            low, power, cone = z - 0.16, FLUX["СЗ"] * 8, 80
        else:                                             # нарийн утастай цилиндр
            end = z - mag["hang"]
            tube(body, (x, y, z - 0.018), (x, y, end + 0.24), 0.0015, 8)
            tube(body, (x, y, end), (x, y, end + 0.24), 0.0225, 32)
            tube(LAMP_MATS["brass"], (x, y, end + 0.24), (x, y, end + 0.25), 0.0228, 32)
            tube(shine(22), (x, y, end - 0.0005), (x, y, end - 0.001), 0.0185, 24)
            low, power, cone = end - 0.01, FLUX["СЗ-3"] * 8, 70
        if W > 0:
            lamp("SPOT", (x, y, low), power * W, t, spot_size=math.radians(cone), spot_blend=0.85, shadow_soft_size=0.025)
    into = {"back": (0, -1), "front": (0, 1), "left": (1, 0), "right": (-1, 0)}
    for side, x, y, z0, z1 in mag["drops"]:               # хананы хэсэг: зам нь гадаргуутай тэгш, модуль нь голд
        nx, ny = into[side]
        mid = (z0 + z1) / 2
        T = lambda u, v, h, x=x, y=y, nx=nx, ny=ny, mid=mid: (x + nx * h - ny * v, y + ny * h + nx * v, mid + u)
        half = (z1 - z0) / 2
        box(body, -half, -0.014, -0.01, half, 0.014, 0.004, T)
        kind = "grille" if {h[0] for h in mag["heads"]} == {"grille"} else "line"
        bar(kind, T, 0.004)
        if W > 0:
            strip_light((x + nx * 0.045, y + ny * 0.045, mid), (nx, ny, 0), (0, 0, 1), 0.58 if kind == "line" else 0.26, FLUX["СЗ-1" if kind == "line" else "СЗ-2"] * W * 0.6, 170)


def kelvin(room, code):
    """Гэрлийн өнгө: төрлийнхөөрөө (TEMP), унтлагын өрөөнд бүгд 2700K. Хүйтэн аяс нэрлэсэн өрөөнд (3500K) бүгд тэр өнгөөр."""
    k = room.get("kelvin") or TEMP[code]
    return k if k > 3200 else min(k, TEMP[code])


def cove_light(room, s, code):
    """Таазны загварын LED: ХГ нь хаалтын ард, өндөр хавтан руу; ШЛ нь тааздаа шигтгэсэн, доош."""
    from mathutils import Matrix, Vector
    ax, ay, bx, by = s
    g, t, z = S["groups"][GROUP[code]] / 100.0, kelvin(room, code), S["ceil"]
    L = math.hypot(bx - ax, by - ay)
    if L < 0.02:
        return
    ux, uy, cx, cy = (bx - ax) / L, (by - ay) / L, (ax + bx) / 2, (ay + by) / 2
    if code == "ШЛ":
        w = 0.0175
        p = [(ax - uy * w, ay + ux * w), (ax + uy * w, ay - ux * w), (bx + uy * w, by - ux * w), (bx - uy * w, by + ux * w)]
        poly(f"glow:{t}-{11 * max(0.05, g):.2f}", [(*q, z - 0.0015) for q in p], p)
        aim, at, k, size = (0, 0, -1.0), z - 0.004, GENERAL(), 0.035
    else:
        q = room["ceiling"]
        near = min((p for l in q["loops"] for a, b in zip(l, l[1:] + l[:1]) for f in (0.0, 0.25, 0.5, 0.75) for p in [(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)]),
                   key=lambda p: math.dist(p, (cx, cy)))
        nx, ny = -uy, ux
        if (near[0] - cx) * nx + (near[1] - cy) * ny < 0:
            nx, ny = -nx, -ny
        aim, at, k, size = (nx, ny, 0.55), z + 0.035, 1.0, 0.015
    if g < 0.01:
        return
    o = lamp("AREA", (cx, cy, at), FLUX[code] * L * g * LM * k, t, shape="RECTANGLE", size=L, size_y=size)
    zax = -Vector(aim).normalized()                       # гэрэл -Z тийш
    xax = Vector((ux, uy, 0))
    yax = zax.cross(xax).normalized()
    o.matrix_world = Matrix.Translation((cx, cy, at)) @ Matrix((xax, yax, zax)).transposed().to_4x4()
    o.visible_glossy = False


def ceiling(room):
    if room.get("ceiling"):
        shaped_ceiling(room)
        return
    x0, y0, x1, y1 = room["rect"]
    z = S["ceil"]
    c = P["ceil"]
    if room["grid"]:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        p = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        poly("grid:" + c, [(*q, z) for q in p], [(q[0] - cx + 60, q[1] - cy + 60) for q in p])
        return
    lit = {s[1] for s in room["strips"]}
    a0, b0 = x0 + (SLOT if "left" in lit else 0), y0 + (SLOT if "front" in lit else 0)
    a1, b1 = x1 - (SLOT if "right" in lit else 0), y1 - (SLOT if "back" in lit else 0)
    box("paint:" + c, a0, b0, z, a1, b1, z + 0.025)
    if lit:
        box("paint:F4F2EC", x0, y0, z + VOID, x1, y1, z + VOID + 0.02)
        for s, q in (("left", (a0, b0, a0 + 0.012, b1)), ("right", (a1 - 0.012, b0, a1, b1)), ("front", (a0, b0, a1, b0 + 0.012)), ("back", (a0, b1 - 0.012, a1, b1))):
            if s in lit:
                box("paint:" + c, q[0], q[1], z, q[2], q[3], z + 0.1)


def courses(mat_, L, top):
    """Чулууны өрлөг: jarvis_finish.pattern-ийн бодит (1:50) хуваалттай ижил. [(u0, z0, u1, z1)]"""
    r = lambda i, j: ((i * 73 + j * 151 + i * j * 37) % 97) / 97
    out, z, k = [], 0.0, 0
    z = 0.08
    while z < top - 0.001:
        h = (0.15, 0.22, 0.18, 0.25)[k % 4] if mat_ == "artstone" else 0.6
        t = min(z + h, top)
        if mat_ == "artstone":
            cuts, x, i = [0.0], 0.25 + 0.4 * r(k, 3), 0
            while x < L - 0.001:
                cuts.append(x)
                x += 0.38 + 0.42 * r(k, i)
                i += 1
        else:
            cuts, x = [0.0], 0.6 if k % 2 else 1.2
            while x < L - 0.001:
                cuts.append(x)
                x += 1.2
        cuts.append(L)
        out += [(a, z, b, t) for a, b in zip(cuts, cuts[1:])]
        z, k = t, k + 1
    return out


def finish(room, w):
    """Нэг ханын өнгөлгөө: нүх, шилийг тойрсон хавтгай эсвэл товгор хавтан."""
    T = wall_frame(room["rect"], w["side"])
    raw = (room.get("ceiling") or {}).get("raw") is not None
    L, top = w["L"], S["ceil"] + (VOID if not raw and any(s[1] == w["side"] for s in room["strips"]) else room["ceiling"]["rise"] if (room.get("ceiling") or {}).get("up") == "out" else 0.0)
    holes = [tuple(h) for h in w["holes"]] + [(a, 0, b, S["ceil"]) for a, b in w["glass"]]
    e = 0.004

    def flat(material, z0, z1, off=e):
        for a, p, b, q in minus((0, z0, L, z1), holes):
            poly(material, [T(a, off, p), T(b, off, p), T(b, off, q), T(a, off, q)], [(a, p), (b, p), (b, q), (a, q)])

    def tiles(material, rects, depth, gap, bevel, vary=0.1, along=None, base=0.0):
        for a, p, b, q in rects:
            k, d = rnd.uniform(1 - vary, 1 + vary * 0.6), depth() if callable(depth) else depth
            for u0, z0, u1, z1 in minus((max(a, 0) + gap / 2, p + gap / 2, min(b, L) - gap / 2, q - gap / 2), holes):
                box(material, u0, base, z0, u1, base + d, z1, T, bevel, k, along)
    m = w["mat"]
    if w.get("design"):                                   # ханын загвар (jarvis_walls.shape): дэлгээстэй ижил хэсгүүд
        kind, c = skin_of(w)
        flat({"plaster": "plaster", "brick": "brick", "panel": "wood", "paper": "wallpaper", "concrete": "beton"}.get(kind, "paint") + ":" + c, 0, top)
        wall_design(w["design"], T, w)
    elif w["wet"]:
        flat("tile:" + "ECEAE4", 0, 2.1, 0.008)
        flat("paint:" + (w.get("paint") or ["", "F1EEE8"])[1], 2.1, top)
    elif m == "plaster":
        flat("plaster:" + P["plaster"], 0, top)
    elif m == "artstone":
        flat("paint:4B443B", 0, top)
        tiles("artstone:B7A48B", courses("artstone", L, top), lambda: rnd.uniform(0.022, 0.05), 0.005, 0.006, 0.2)
    elif m in ("stone", "panel"):
        b = S["boards"][m]
        size = b["size"] or ([1.035, 2.8] if m == "panel" else [])
        if m == "panel" or size and size[1] >= 1.5:       # том хавтан: jarvis_finish.pattern-ийн заадас
            off = (L % size[0]) / 2
            us = [0.0] + [off + size[0] * k for k in range(int(L / size[0]) + 2) if 0.06 < off + size[0] * k < L - 0.001] + [L]
            zs = [0.08] + [z for z in (0.08 + size[1] * k for k in range(1, 4)) if z < top] + [top]
            r = [(a, p, q, t) for a, q in zip(us, us[1:]) for p, t in zip(zs, zs[1:])]
        else:
            r = courses("stone", L, top)
        flat("paint:6A645A" if m == "stone" else "paint:2A241F", 0, top)
        if m == "panel":
            tiles(("wood:" if b["wood"] else "plastic:") + b["c"], r, 0.018, 0.003, 0.001, 0.05, "z")
        else:
            tiles("slab:" + "_".join(P["stone"]) if P.get("stone") else "stone:" + b["c"], r, 0.016, 0.003, 0.001, 0.07)
    elif m == "marble":
        flat("paint:77726A", 0, top)
        off, r = (L % 1.2) / 2, []
        us = [0.0] + [off + 1.2 * k for k in range(int(L / 1.2) + 2) if 0.001 < off + 1.2 * k < L - 0.001] + [L]
        for a, b in zip(us, us[1:]):
            r += [(a, 0.08, b, min(2.48, top))] + ([(a, 2.48, b, top)] if top > 2.48 else [])
        tiles("slab:" + "_".join(P["marble"]) if P.get("marble") else "marble:EAE5DB", r, 0.014, 0.002, 0.0008, 0.03, "u")
    elif m == "bamboo":
        g = w["sheets"]                                   # jarvis_veneer.layout: дэлгээстэй ижил хуваалт, металл залгаас
        flat("paint:3A3631", 0, top)
        tiles(g["m"], g["panels"], 0.012, 0.0, 0.0006, 0.04, g["along"])
        tiles("metal:" + g["trim"], g["strips"], 0.0135, 0.0, 0.0008, 0.0)
    elif m == "slat":
        flat("fabric:26241F", 0, top)
        tiles("wood:" + P["wood"], [(0.02 + 0.08 * k, 0.08, 0.06 + 0.08 * k, top) for k in range(int((L - 0.04) / 0.08) + 1)], 0.024, 0.0, 0.002, 0.12, "z", 0.009)
    elif m == "wood":
        flat("paint:1D1611", 0, top)
        off = (L % 0.6) / 2 % 0.1
        us = [0.0] + [off + 0.1 * k for k in range(int(L / 0.1) + 2) if 0.001 < off + 0.1 * k < L - 0.001] + [L]
        tiles("wood:" + P["wood"], [(a, 0.08, b, top) for a, b in zip(us, us[1:])], 0.018, 0.004, 0.002, 0.1, "z")
    else:
        kind, c = skin_of(w)
        if kind == "panel":                               # бараан модон хавтан, гуулин зураас
            flat("metal:" + P["metal"], 0, top)
            n = max(1, round(L / 0.9))
            tiles("wood:" + c, [(L * k / n, 0.08, L * (k + 1) / n, top) for k in range(n)], 0.012, 0.008, 0.001, 0.06, "z")
        else:
            flat({"molding": "paint", "brick": "brick", "plaster": "plaster", "paper": "wallpaper", "concrete": "beton"}.get(kind, "paint") + ":" + c, 0, top)
            if kind == "molding":                         # сонгодог хүрээ
                n = max(1, round(L / 1.1))
                for k in range(n):
                    a, b = L * k / n + 0.12, L * (k + 1) / n - 0.12
                    if b - a < 0.3 or any(h[0] < b + 0.05 and h[2] > a - 0.05 for h in holes):
                        continue
                    for p, q in ((0.18, 0.8), (0.92, S["ceil"] - 0.18)):
                        for u0, z0, u1, z1 in ((a, p, b, p + 0.03), (a, q - 0.03, b, q), (a, p, a + 0.03, q), (b - 0.03, p, b, q)):
                            box("paint:" + c, u0, e, z0, u1, e + 0.016, z1, T, 0.005)
    if not w["wet"]:                                      # плинтус h=80
        for a, p, b, q in minus((0, 0, L, 0.08), holes):
            box("powder:1D1D1F" if P["wall"][0] == "concrete" else "paint:F2F0EB" if P["ceil"] > "80" else "paint:" + P["ceil"], a, 0, 0, b, 0.016, 0.08, T, 0.003)
    for u, z, kind in w["dev"]:
        d = design_depth(w["design"], u, z) + 0.008 if w.get("design") else 0.032 if on_splash(room, T(u, 0, z)) else 0.028 if m in ("bamboo", "wood", "stone", "marble", "panel") else 0.05 if m in ("artstone", "slat") else e + 0.008
        box("plastic:F3F2EE", u - 0.042, 0.0, z - 0.042, u + 0.042, d, z + 0.042, T, 0.004)
        if kind == "socket":
            cyl("plastic:C9C7C1", (0, 0), 0.019, 0, 0.001, lambda a, b, zz, u=u, z=z, d=d: T(u + a, d + zz, z + b), 20)
        else:
            box("plastic:FAF9F6", u - 0.030, d, z - 0.032, u + 0.030, d + 0.004, z + 0.032, T, 0.002)


def wall_mat(name, deco=None):
    """Загварын материал (jarvis_walls) → рендерийн материал, өрөөний өнгөөр. deco: дэлгүүрээс сонгосон хавтангийн материал, модны оронд (jarvis_fronts)."""
    if deco and name in ("wood", "wood2"):
        kind, _, c = deco.partition(":")
        return deco if name == "wood" else f"{kind if kind == 'wood' else 'matt'}:{tone_of(c[:6], 0.5)}"
    if name in ("wood", "wood2", "bronze", "fabric", "leather", "metal", "plaster"):
        return {"wood": "wood:" + P["wood"], "wood2": "wood:" + tone_of(P["wood"], 0.5), "bronze": "metal:8A6A50", "fabric": "fabric:" + P["fabric"],
                "leather": "leather:" + P["seat"], "metal": "metal:" + P["metal"], "plaster": "plaster:" + P["plaster"]}[name]
    if name in ("marble", "stone") and P.get(name):       # хэрэглэгчийн зохицлын чулуу
        return "slab:" + "_".join(P[name])
    if name == "tint":                                    # jarvis_walls.tint_of
        kind, w = P["wall"][:2]
        rgb_ = lambda h: [int(h[i:i + 2], 16) for i in (0, 2, 4)]
        dark = kind in ("paint", "plaster", "concrete") and sum(rgb_(w)) < 459
        a, b, p, q = (P["fabric"], w, 0.2, 0.55) if dark else (P["fabric"], P["plaster"], 0.5, 0.5)
        return "paint:" + "".join(f"{round(x * p + y * q):02X}" for x, y in zip(rgb_(a), rgb_(b)))
    if name == "lacquer":                                 # ТВ ханын будсан нүүр: өрөөний шавардлагаас цайвар
        return "satin:" + "".join(f"{round(int(P['plaster'][i:i + 2], 16) * 0.35 + int('F1ECE2'[i:i + 2], 16) * 0.65):02X}" for i in (0, 2, 4))
    return {"marble2": "slab:EFEFEE_4E5058", "graphite": "satin:35363A", "glass": "glass", "marble": "slab:ECE8E0_8F877B", "stone": "stone:9A8F80", "black": "powder:1C1B1A", "moss": "moss", "brick": "brick:A9674B", "concrete": "cement:9C9A95", "board": "board:" + (P["wall"][1] if P["wall"][0] == "concrete" else "A3A09A"),
            "paper": f"shell:FFF0D8_2700_{4.0 * max(0.15, S['groups']['Г2'] / 100.0):.2f}"}[name]


def design_depth(d, u, z):
    """Загварын гадаргуу (u, z) цэг дээр ханаас хэдэн м гарсан."""
    out = 0.004
    for s in d["parts"]:
        r = s["r"] if s["k"] != "poly" else (min(p[0] for p in s["p"]), min(p[1] for p in s["p"]), max(p[0] for p in s["p"]), max(p[1] for p in s["p"]))
        if r[0] <= u <= r[2] and r[1] <= z <= r[3] and s["b"] + s["d"] < 0.1:
            out = max(out, s["b"] + s["d"])
    return out


def wall_design(d, T, w):
    """Ханын загварын хэсгүүд ба далд LED."""
    for s in d["parts"]:
        m, b, e, var = wall_mat(s["m"], d.get("deco")), s["b"], s["b"] + s["d"], 1.0 + rnd.uniform(-1, 1) * abs(s.get("var") or 0.0) * 0.5
        if s["k"] == "poly":
            p, c, sn = s["p"], math.cos(math.radians(s["turn"])), math.sin(math.radians(s["turn"]))
            o = rnd.random() * 7 if s["m"] in ("wood", "wood2") else 0.0
            uv = [(u * c + z * sn + o, -u * sn + z * c + o) for u, z in p]
            uv = own_leaf(uv) if s["m"] in ("wood", "wood2") else uv
            poly(m, [T(u, e, z) for u, z in p], uv, var)
            for (a, q), (g, h) in zip(p, p[1:] + p[:1]):
                n = math.hypot(g - a, h - q)
                if n > 0.0005:
                    poly(m, [T(a, b, q), T(g, b, h), T(g, e, h), T(a, e, q)], [(0, 0), (n, 0), (n, e - b), (0, e - b)], var * 0.95)
        elif s["k"] == "relief":
            relief(m, T, s)
        else:
            u0, z0, u1, z1 = s["r"]
            if s.get("flip") is not None:                  # толин хээ: эвхэгдсэн хавтангийн судал тусгалаараа
                box(m, u0, b, z0, u1, e - 0.0006, z1, T, 0.0, var, s["along"])
                k = [(u1 - u if s["flip"] else u - u0, z) for u, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))]
                poly(m, [T(u0, e, z0), T(u1, e, z0), T(u1, e, z1), T(u0, e, z1)], k, var)
            elif s["soft"]:
                pad(m, T, u0, z0, u1, z1, b, e, var)
            elif s["m"] in ("brick", "plaster", "tint") and s["b"] == 0:
                poly(m, [T(u0, e, z0), T(u1, e, z0), T(u1, e, z1), T(u0, e, z1)], [(u0, z0), (u1, z0), (u1, z1), (u0, z1)])
                for (a, q), (g, h) in (((u0, z0), (u1, z0)), ((u1, z0), (u1, z1)), ((u1, z1), (u0, z1)), ((u0, z1), (u0, z0))):
                    poly(m, [T(a, 0, q), T(g, 0, h), T(g, e, h), T(a, e, q)], [(a, q), (g, h), (g + e, h + e), (a + e, q + e)])
            else:
                box(m, u0, b, z0, u1, e, z1, T, s["bev"], var, s["along"])
    g = S["groups"]["Г2"] / 100.0
    for (u0, z0, u1, z1), (du, dz), v in d["leds"]:
        L = math.hypot(u1 - u0, z1 - z0)
        r = 0.004
        a, q = (u0, z0), (u1, z1)
        if not du and not dz:                              # хананд шигтгэсэн, гадаргуутай тэгш шугам: өрөө рүү гэрэлтэнэ
            box(f"glow:2700-{9 * max(0.05, g):.2f}", u0 - 0.009, v - 0.002, z0, u1 + 0.009, v, z1, T)
            if g > 0.01:
                from mathutils import Matrix, Vector
                c = Vector(T((u0 + u1) / 2, v + 0.012, (z0 + z1) / 2))
                z = (Vector(T(u0, v, z0)) - Vector(T(u0, v + 1, z0))).normalized()
                x = (Vector(T(u1, v, z1)) - Vector(T(u0, v, z0))).normalized()
                o = lamp("AREA", tuple(c), 420 * L * g * LM, 2700, shape="RECTANGLE", size=L, size_y=0.016)
                o.matrix_world = Matrix.Translation(c) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()
                o.visible_glossy = False
            continue
        tube(f"glow:2700-{9 * max(0.05, g):.2f}", T(a[0], v, a[1]), T(q[0], v, q[1]), r, 6)
        if g > 0.01:                                       # хана руу налуу, загвараас гадагш туссан туяа
            from mathutils import Matrix, Vector
            c = Vector(T((u0 + u1) / 2, v, (z0 + z1) / 2))
            to = Vector(T((u0 + u1) / 2 + du, v - 0.35, (z0 + z1) / 2 + dz)) - c
            x = (Vector(T(u1, v, z1)) - Vector(T(u0, v, z0))).normalized()
            z = -to.normalized()
            y = z.cross(x).normalized()
            o = lamp("AREA", tuple(c), 600 * L * g * LM, 2700, shape="RECTANGLE", size=L, size_y=0.012)
            o.matrix_world = Matrix.Translation(c) @ Matrix((x, y, z)).transposed().to_4x4()
            o.visible_glossy = False


def pad(m, T, u0, z0, u1, z1, b, e, var):
    """Дүүргэлттэй зөөлөн хавтан: ирмэг рүүгээ бөөрөнхийлсөн товгор."""
    w, h, n = u1 - u0, z1 - z0, 14
    edge = min(0.05, w * 0.35, h * 0.35)
    f = lambda t: math.sqrt(max(0.0, 1 - (1 - min(1.0, t / edge)) ** 2))
    at = lambda t, s: s * (0.5 - 0.5 * math.cos(math.pi * t))      # ирмэг рүүгээ нягт

    def p(a, c):
        u, z = at(a, w), at(c, h)
        k = f(min(u, w - u)) * f(min(z, h - z))
        return T(u0 + u, b + 0.004 + (e - b - 0.004) * (k * 0.86 + 0.14 * k * math.sin(math.pi * a) * math.sin(math.pi * c)), z0 + z)
    sheet(m, p, n, n if h < 1.0 else 24, w, h, var)


def relief(m, T, s):
    """Товгор гадаргуу: гофр, долгион, хөвдөн."""
    u0, z0, u1, z1 = s["r"]
    d, step, W, H = s["d"], s["step"], u1 - u0, z1 - z0
    if s["kind"] == "flute":
        n = max(1, round(W / step))
        f = lambda u, z: 0.004 + d * abs(math.sin(math.pi * u * n / W)) ** 0.75
        nu, nv = n * 10, 2
        if s.get("wrap"):                                 # бөөрөнхий булантай гофр шүүгээ: нэг талын булан нь ханаас дугуйрч гарна
            return fluted_body(m, T, u0, u1, z0, z1, s["wrap"]["d"], s["wrap"]["round"], step)
    elif s["kind"] == "wave":
        sway = lambda z: 0.07 * math.sin(z / 0.26) + 0.035 * math.sin(z / 0.11 + 1)      # jarvis_walls._sway
        f = lambda u, z: 0.004 + d * (0.5 + 0.5 * math.sin(2 * math.pi * (u + u0 - sway(z + z0)) / step))
        nu, nv = max(8, int(W / 0.02)), max(8, int(H / 0.03))
    else:
        f = lambda u, z: d * (0.55 + 0.45 * math.sin(u * 95 + 3 * math.sin(z * 41)) * math.sin(z * 83 + 2 * math.sin(u * 57))) * min(1.0, min(u, W - u) / 0.012)
        nu, nv = max(8, int(W / 0.01)), int(H / 0.012)
    sheet(m, lambda a, b: T(u0 + W * a, f(W * a, H * b), z0 + H * b), nu, nv, W, H)


def fluted_body(m, T, u0, u1, z0, z1, D, side, step=0.03, flute=0.008):
    """Гофр нүүртэй бие: side талын (-1 зүүн, 1 баруун) урд булан нь бөөрөнхий."""
    r = min(D - 0.01, u1 - u0 - 0.02)
    arc = [(u0 + r - r * math.sin(math.radians(a)), D - r + r * math.cos(math.radians(a))) for a in range(90, -1, -3)]
    pts = [(u0, 0.0)] + arc + [(u1, D)]
    if side > 0:
        pts = [(u0 + u1 - u, v) for u, v in pts]
    acc = [0.0]
    for a, b in zip(pts, pts[1:]):
        acc.append(acc[-1] + math.dist(a, b))
    n, out = max(4, round(acc[-1] / step)), []
    for i in range(n * 8 + 1):
        s = acc[-1] * i / (n * 8)
        k = min(next(j for j in range(len(acc)) if acc[j] >= s - 1e-9), len(acc) - 1) or 1
        f = (s - acc[k - 1]) / max(1e-9, acc[k] - acc[k - 1])
        (a, b), (c, d) = pts[k - 1], pts[k]
        nx, ny = (d - b), -(c - a)
        q = math.hypot(nx, ny) or 1.0
        nx, ny = (-nx / q, -ny / q) if side < 0 else (nx / q, ny / q)
        e = flute * (abs(math.sin(math.pi * i / 8)) ** 0.75 - 1)
        out.append((a + (c - a) * f + nx * e, b + (d - b) * f + ny * e))
    sheet(m, lambda a, b: T(*out[min(len(out) - 1, round(a * (len(out) - 1)))], z0 + (z1 - z0) * b), len(out) - 1, 2, acc[-1], z1 - z0)
    for z, up in ((z1, True), (z0, False)):
        ring = [(u, v) for u, v in out] + [(pts[-1][0], 0.0)]
        ring = ring if (side < 0) != up else ring[::-1]
        poly(m, [T(u, v, z) for u, v in ring], ring)


def tv_set(it, room, w):
    """ТВ ханын иж бүрдэл (jarvis_tvwall): тумба, дэлгэц, тавиурын эд зүйлс. Дэлгээсийн координатаар."""
    d, T = w["design"], wall_frame(room["rect"], w["side"])
    k, x0, x1, h, D = d["cab"], d["cab"]["x0"], d["cab"]["x1"], d["cab"]["h"], it["D"]
    mat = lambda n: wall_mat({"cream": "lacquer", "dark": "graphite"}.get(n, n), it.get("skin") or d.get("deco"))      # тумба нь бусад тавилгатайгаа ижил хавтангаар
    low = {"float": 0.17, "plinth": 0.07, "floor": 0.06}[k["base"]]
    a, b, rd = x0, x1, k.get("round")
    if rd:                                                # гофр бөөрөнхий үзүүр, дээр нь ижил хэлбэрийн тавцан
        q = min(0.55, (x1 - x0) * 0.17)
        a, b = (x0 + q, x1) if rd < 0 else (x0, x1 - q)
        u = (x0, a) if rd < 0 else (b, x1)
        fluted_body(mat(k["front"]), T, u[0], u[1], low, h - 0.03, D - 0.02, rd)
        r = min(D - 0.01, q - 0.02)
        arc = [(x0 + r - r * math.sin(math.radians(t)), D - r + r * math.cos(math.radians(t))) for t in range(90, -1, -5)]
        pts = [(x0, 0.0), (x1, 0.0), (x1, D)] + arc[::-1]
        pts = [(x0 + x1 - u_, v) for u_, v in pts][::-1] if rd > 0 else pts
        prism(mat(k["top"]), pts, h - 0.03, h, T)
    else:
        box(mat(k["top"]), x0, 0, h - 0.03, x1, D, h, T, 0.003, along="u")
    body, front_ = mat(k["body"]), mat(k["front"])
    for u in (a, b - 0.02):
        box(body, u, 0, low, u + 0.02, D - (0.0 if not rd else 0.02), h - 0.03, T, 0.001, along="z")
    box(body, a, 0, low, b, D - 0.03, low + 0.02, T, 0, along="u")
    n = max(2, round((b - a) / 0.65))
    gap = (1 if d["show"] and d["show"][0]["u"][0] < (x0 + x1) / 2 else n - 2) if k.get("open") and n > 3 else None
    for i in range(n):
        p, q = a + 0.02 + (b - a - 0.04) * i / n, a + 0.02 + (b - a - 0.04) * (i + 1) / n
        if i == gap:                                      # задгай хэсэг: бараан дотор, ном
            box("powder:1B1A19", p, 0, low + 0.02, q, 0.02, h - 0.032, T)
            for u in (p, q - 0.015):
                box("powder:1B1A19", u, 0, low + 0.02, u + 0.015, D - 0.005, h - 0.032, T, 0.001)
            box("powder:1B1A19", p, 0, low + 0.02, q, D - 0.005, low + 0.032, T)
            if S.get("dress"):
                shelf_things(T, p + 0.04, q - 0.04, low + 0.032, D * 0.55, h - low - 0.08, 0)
            continue
        box(body, p, 0.0, low + 0.02, q, D - 0.03, h - 0.03, T, 0, 0.7)
        front(T, front_, p, q, D - 0.002, low + 0.004, h - 0.045, "u")
    g = S["groups"]["Г2"] / 100.0
    if k["base"] == "float":                              # тумбын доод далд гэрэл
        led(T, x0 + 0.12, x1 - 0.12, D * 0.55, low - 0.004, 9.0 * max(0.05, g), 2700, 9.0 * max(0.05, g))
    else:
        box("powder:1B1A19" if k["base"] == "plinth" else body, x0 + 0.03, 0, 0, x1 - 0.03, D - (0.07 if k["base"] == "plinth" else 0.03), low, T)
    c, back = (x0 + x1) / 2, d["back"]
    V = lambda u, v, z: T(u, v + back, z)
    box("plastic:0C0C0E", c - 0.725, 0.012, 0.79, c + 0.725, 0.042, 1.61, V, 0.004)
    screen(V, c, 0.0432, 1.2, 1.436, 0.806, 1, "design")
    if not S.get("dress"):
        return
    box("plastic:161618", c - 0.45, 0.16, h, c + 0.45, 0.24, h + 0.06, T, 0.012)      # саундбар
    lo, hi = k["free"]
    side = lo + 0.24 if c - lo > hi - c - 0.01 else hi - 0.24      # өндөр шүүгээнээс хол талдаа ваартай ургамал
    M.put("vase", T, (side, 0.25, h), (0, 1), fit=(0.2, 0.2, 0.34), grow=True, i=2) or pampas(T, side, 0.25, h)
    pampas(T, side, 0.25, h + 0.2, stem=True)
    for e, s in enumerate(d["show"]):
        for i, z in enumerate(s["z"]):
            shelf_things(T, s["u"][0], s["u"][1], z, s["v"], s["h"], i + 2 * e)


def pampas(T, u, v, z, stem=False):
    """Хатаасан өвс: нарийн иш, сэвсгэр толгой."""
    if not stem:
        turned("satin:" + P["accent"] if "accent" in P else "ceramic", [(0.035, z), (0.07, z + 0.06), (0.06, z + 0.16), (0.028, z + 0.22), (0.034, z + 0.25)], (u, v), T, 32, cap=False)
    for i in range(7):
        a, n = i * 0.9, 0.06 + 0.02 * (i % 3)
        du, dv, hh = math.cos(a) * n, abs(math.sin(a)) * n * 0.8, 0.28 + 0.05 * (i % 4)
        pts = [(u + du * t ** 1.5, v + dv * t ** 1.5, z + hh * t) for t in (0, 0.3, 0.6, 1.0)]
        path("plaster:B79B6E", pts, 0.0016, T)
        e = pts[-1]
        for j in range(9):
            t = j / 8
            r = 0.016 * math.sin(math.pi * min(1, 0.15 + t * 0.85)) + 0.003
            p0 = (e[0] + du * 0.25 * t, e[1] + dv * 0.25 * t, e[2] - 0.05 + 0.15 * t)
            tube("fabric:D9C3A0", T(*p0), T(p0[0] + du * 0.05, p0[1] + dv * 0.05, p0[2] + 0.022), r, 8)


def shelf_things(T, a, b, z, v, h, i):
    """Тавиурын нэг нүдэнд 1-3 зүйл: ном, ваар, ургамал, аяга. Нүд бүр өөр, зайтай."""
    c, w, kind = (a + b) / 2, b - a, i % 4
    if kind == 0:
        u = a + w * 0.12
        for n in range(max(3, int(w * 0.5 / 0.035))):
            t, hh = 0.022 + 0.012 * ((n * 7 + i) % 3), min(h - 0.04, 0.17 + 0.03 * ((n * 5 + i) % 3))
            box("fabric:" + ("CFC6B6", "2F3437", "A08E78", "E4DFD5", "6E5A48")[(n + i) % 5], u, v - 0.07, z, u + t, v + 0.07, z + hh, T, 0.002)
            u += t + 0.002
        if w > 0.34:
            turned("metal:B48A4A", [(0.02, z), (0.036, z + 0.03), (0.022, z + 0.075), (0.01, z + 0.09)], (b - w * 0.18, v), T, 28)
    elif kind == 1:
        if not M.put("vase", T, (c, v, z), (0, 1), fit=(min(0.17, w - 0.06), 0.18, min(0.26, h - 0.04)), i=i):
            turned("ceramic", [(0.03, z), (0.055, z + 0.05), (0.045, z + 0.12), (0.02, z + 0.17), (0.026, z + 0.19)], (c, v), T, 32, cap=False)
    elif kind == 2:
        if not M.put("plant", T, (c - w * 0.12, v, z), (0, 1), fit=(w * 0.6, 0.2, min(0.24, h - 0.04))):
            herb(T, c - w * 0.15, v, z, min(0.8, h / 0.3))
        jar(T, b - w * 0.2, v, z, 0.03, 0.1, "B98B4E")
    else:
        for n in range(3):
            box("fabric:" + ("E4DFD5", "6E5A48", "2F3437")[n], c - 0.1 + 0.008 * n, v - 0.07, z + 0.026 * n, c + 0.1 - 0.006 * n, v + 0.07, z + 0.026 * (n + 1) - 0.001, T, 0.002)
        turned("metal:B48A4A", [(0.001, z + 0.079), (0.03, z + 0.085), (0.04, z + 0.115), (0.03, z + 0.145), (0.001, z + 0.155)], (c, v), T, 32)


def on_splash(room, p):
    """Цэг айлын гал тогооны чулуун ар хавтан дээр байна уу (залгуур хавтангийн гадна талд гарна)."""
    return bool(room.get("kit")) and 0.88 < p[2] < 1.45 and any(
        it["name"] == "kitchen" and it["room"] == room["idx"] and it["box"][0] - 0.1 < p[0] < it["box"][2] + 0.1 and it["box"][1] - 0.1 < p[1] < it["box"][3] + 0.1 for it in S["items"])


def art(room, w):
    """jarvis_finish.draw_art-ийн чимэглэл, ижил байрлал, хэмжээгээр."""
    T = wall_frame(room["rect"], w["side"])
    dark = gold = metal()
    for code, a, z0, b, z1 in w["art"]:
        c, m = (a + b) / 2, (z0 + z1) / 2
        disc = lambda u, v, z: T(c + u, z, m + v)          # хананд босоо дугуй
        if code == "ХЦ-1" and M.put("clock", T, (c, 0.004, m), (0, 1), fit=(b - a, None, None), center=True, back=True, grow=True):
            continue
        if code in ("ЗР-1", "ЗР-2", "ЗР-3") and M.ready("art_wide" if code == "ЗР-2" else "art_tall"):
            n, gap = (3 if code == "ЗР-3" else 1), 0.075
            q = (b - a - (n - 1) * gap) / n
            for k in range(n):
                u0 = a + k * (q + gap)
                M.put("art_wide" if code == "ЗР-2" else "art_tall", T, (u0 + q / 2, 0.006, z0 + 0.012), (0, 1), stretch=(q - 0.03, 0.024, z1 - z0 - 0.024), back=True, i=k if n > 1 else room["idx"])
                for r in ((u0, z0, u0 + q, z0 + 0.012), (u0, z1 - 0.012, u0 + q, z1), (u0, z0, u0 + 0.012, z1), (u0 + q - 0.012, z0, u0 + q, z1)):
                    box(trim(), r[0], 0.004, r[1], r[2], 0.03, r[3], T, 0.001)
            continue
        if code == "ТЛ-1":
            turned(gold, [(0.4, 0.004), (0.4, 0.03), (0.385, 0.03), (0.385, 0.018)], (0, 0), disc, 72, cap=False)
            cyl("mirror", (0, 0), 0.386, 0.016, 0.018, disc, 72)
        elif code == "ХЦ-1":
            cyl("plastic:F5F3EE", (0, 0), 0.195, 0.004, 0.02, disc, 64)
            turned(dark, [(0.2, 0.004), (0.2, 0.034), (0.188, 0.034), (0.188, 0.02)], (0, 0), disc, 64, cap=False)
            for h in range(12):
                q = math.pi * h / 6
                tube(dark, disc(0.155 * math.cos(q), 0.155 * math.sin(q), 0.021), disc(0.175 * math.cos(q), 0.175 * math.sin(q), 0.021), 0.003)
            tube(dark, disc(0, 0, 0.026), disc(0, 0.12, 0.026), 0.004)
            tube(dark, disc(0, 0, 0.026), disc(0.08, 0, 0.026), 0.005)
        elif code == "НХ-1":
            box("wood:" + P["wood"], a, 0.004, z0, b, 0.03, z1, T, 0.002)
            for i in range(420):
                u, z, r = rnd.uniform(a + 0.05, b - 0.05), rnd.uniform(z0 + 0.05, z1 - 0.05), rnd.uniform(0.03, 0.062)
                turned("moss", [(r, 0.0), (r * 0.94, r * 0.35), (r * 0.66, r * 0.7), (r * 0.25, r * 0.88), (0.002, r * 0.92)], (0, 0),
                       lambda p, q, h, u=u, z=z: T(u + p, 0.028 + h, z + q), 9, rnd.uniform(0.6, 1.5), False)
        elif code in (S.get("sconce_types") or {}):        # ханын гэрлийн сангийн төрөл
            library_sconce(T, S["sconce_types"][code], c, z0)
        elif code == "ХБ":
            box(dark, a, 0.01, z0, b, 0.09, z1, T, 0.004)
            for z in (z0 - 0.001, z1 - 0.001):
                box("glow:2700-14", a + 0.015, 0.02, z, b - 0.015, 0.08, z + 0.002, T)
        else:                                              # уулын зураг: хүрээ, цаасан хөвөө, давхарласан шугам
            n, gap = (3 if code == "ЗР-3" else 1), 0.075
            W = (b - a - (n - 1) * gap) / n
            hz = [(0, .32), (.22, .5), (.45, .36), (.7, .62), (1, .44)]

            def y(f, k, dz):
                i = next(i for i in range(4) if f <= hz[i + 1][0] or i == 3)
                (f0, v0), (f1, v1) = hz[i], hz[i + 1]
                return z0 + (z1 - z0) * ((v0 + (v1 - v0) * (f - f0) / (f1 - f0)) * k + dz + 0.1)
            for k in range(n):
                x0 = a + k * (W + gap)
                x1, p, q = x0 + W, x0 + 0.035, x0 + W - 0.035
                for r in ((x0, z0, x1, z0 + 0.022), (x0, z1 - 0.022, x1, z1), (x0, z0, x0 + 0.022, z1), (x1 - 0.022, z0, x1, z1)):
                    box(trim(), r[0], 0.004, r[1], r[2], 0.034, r[3], T, 0.002)
                box("paint:EFE6D6", x0 + 0.02, 0.004, z0 + 0.02, x1 - 0.02, 0.016, z1 - 0.02, T)
                for dz, sc_, col, off in ((0, 1.0, "A9B2AC", 0.0175), (-0.12, 0.7, P["fabric"], 0.019)):
                    us = [p] + [a + (b - a) * f for f, _ in hz if p < a + (b - a) * f < q] + [q]
                    for u0, u1 in zip(us, us[1:]):
                        g0, g1 = y((u0 - a) / (b - a), sc_, dz), y((u1 - a) / (b - a), sc_, dz)
                        poly("paint:" + col, [T(u0, off, z0 + 0.035), T(u1, off, z0 + 0.035), T(u1, off, g1), T(u0, off, g0)], [(u0, 0), (u1, 0), (u1, g1), (u0, g0)])
                sun = a + (b - a) * 0.8
                if p + 0.07 < sun < q - 0.07:
                    cyl("paint:C98B5A", (0, 0), 0.06, 0.0165, 0.0172, lambda u, v, h, s=sun: T(s + u, h, z0 + (z1 - z0) * 0.82 + v), 40)


# ---------------------------------------------------------------- гэрэл
def lamp(kind, loc, power, temp, **k):
    d = bpy.data.lights.new(kind, kind)
    d.energy, d.color = power, KELVIN[temp]
    o = bpy.data.objects.new(kind, d)
    o.location = loc
    aim = k.pop("aim", None)
    if aim:
        from mathutils import Vector
        o.rotation_euler = Vector(aim).to_track_quat("-Z", k.pop("up", "Y")).to_euler()
    for a, v in k.items():
        setattr(d, a, v)
    bpy.context.scene.collection.objects.link(o)
    o.visible_camera = False
    return o


LAMP_MATS = {"dark": "powder:1E1E20", "brass": "metal:B48A4A", "wood": "wood:A9794A", "rattan": "wood:C49A62", "white": "powder:F2EFE8", "glass": "glass",
             "clay": "satin:A98468", "marble": "slab:ECE8E0_8F877B", "chrome": "metal:C9CACC", "ink": "powder:1B1A19", "gold": "metal:C99A45"}
SHELLS = {"opal": ("FFF6E6", 5.0), "paper": ("FFEFD0", 3.2), "fabric": ("F3DFC0", 2.4), "linen": ("F4E6CE", 2.4), "terra": ("C9A08A", 0.9), "olive": ("A8A35E", 2.0), "amber": ("C2A07C", 0.5),
          "alab": ("F6E2C2", 3.2), "pearl": ("FBF1DF", 3.0), "jade": ("A9BDA2", 1.8)}


def pleated(material, prof, c, T, fold):
    """Хуниастай, долгиот ирмэгтэй эргэлтийн бие: радиус нь тойрог дагуу n удаа долгиолно, далайц нь доод ирмэгээс дээд рүү шилжинэ."""
    waves, a, b = fold
    n, z0, z1 = max(48, waves * 6), prof[0][1], prof[-1][1]
    if len(prof) < 5:                                     # богино дүрсийг нягтруулна: далайц нь жигд шилжинэ
        prof = [(p[0] + (q[0] - p[0]) * k / 4, p[1] + (q[1] - p[1]) * k / 4) for p, q in zip(prof, prof[1:]) for k in range(4)] + [prof[-1]]
    g = _bin(material, 0.0, True)
    k = len(g["v"])
    for r, z in prof:
        e = a + (b - a) * (z - z0) / ((z1 - z0) or 1)
        for i in range(n):
            t = 2 * math.pi * i / n
            q = r * (1 + e * math.cos(waves * t))
            g["v"].append(T(c[0] + q * math.cos(t), c[1] + q * math.sin(t), z))
    for j in range(len(prof) - 1):
        for i in range(n):
            p, q = k + j * n + i, k + j * n + (i + 1) % n
            g["f"].append((p, q, q + n, p + n))
            g["uv"] += [(i / n, prof[j][1]), ((i + 1) / n, prof[j][1]), ((i + 1) / n, prof[j + 1][1]), (i / n, prof[j + 1][1])]
            g["c"].append(1.0)


def lamp_mats(k, glow):
    return dict(LAMP_MATS, glow=f"glow:{k}-{11 * glow:.2f}", bulb=f"glow:{k}-{16 * glow:.2f}", **{n: f"shell:{c}_{k}_{e * glow:.2f}" for n, (c, e) in SHELLS.items()})


def library_shade(kind, T, u, v, z, room, flip=1):
    """Ширээний, шалны абажур (jarvis_lamps.SHADES): S["shades"][kind]-ээс өрөөгөөр ээлжилнэ. Байхгүй бол False. flip: нуман иш тонгойх тал."""
    rows = (S.get("shades") or {}).get(kind)
    if not rows:
        return False
    q = rows[room["idx"] % len(rows)]
    k = min(room.get("kelvin") or 2700, 2700) if (room.get("kelvin") or 0) <= 3200 else room["kelvin"]
    mats = lamp_mats(k, 0.9 if S["evening"] else 0.6)
    at = lambda a, b, h: T(u + a * flip, v + b, z + h)
    for p in q["parts"]:
        if p[0] == "turn":
            turned(mats[p[3]], [(max(r, 0.0005), h) for r, h in p[2]], p[1], at, 48, cap=p[4])
        elif p[0] == "pleat":
            pleated(mats[p[3]], p[2], p[1], at, p[4])
        else:
            tube(mats[p[4]], at(*p[1]), at(*p[2]), p[3], 12)
    W = (7.0 if S["evening"] else 3.5) * q["lm"] / 900
    lamp("POINT", at(q["reach"], 0, q["at"]), W, k, shadow_soft_size=0.06)
    return True


def library_lamps(room):
    """Гэрлийн сангийн төрлүүд (jarvis_lamps.scene): хэлбэр нь зургийнхтай яг ижил хэсгүүдээс, доод ирмэг нь дэлгээсийн өндөрт."""
    base, g = S["ceil"], S["groups"]["Г4"] / 100.0
    glow = max(0.05, g)
    for i, (key, x, y, z) in enumerate(room.get("lamps") or []):
        v, up = S["lamp_types"][key], (room.get("lamps_up") or [0] * (i + 1))[i]
        ceil = base + up                                  # шаталсан таазны өндөр хэсэгт
        z += up if v["flush"] else 0.0
        k, W = v["k"], v["lm"] * g * LM
        mats = lamp_mats(k, glow)
        at = lambda u, w, h, x=x, y=y, z=z, ceil=ceil: (x + u, y + w, min(z + h, ceil))
        bulbs = []
        for p in v["parts"]:
            if p[0] == "turn":
                (u, w), prof, m, closed = p[1], p[2], p[3], p[4]
                turned(mats[m], [(max(r, 0.0005), h) for r, h in prof], (u, w), at, 56 if v["d"] > 0.3 else 36, cap=closed)
                if m == "bulb":
                    bulbs.append((u, w, sum(h for _, h in prof) / len(prof)))
            elif p[0] == "pleat":
                pleated(mats[p[3]], p[2], p[1], at, p[4])
            else:
                a, b, r, m = p[1:]
                top = ceil - z
                if b[2] > top > a[2]:                     # татлага таазанд тулаад зогсоно
                    f = (top - a[2]) / (b[2] - a[2])
                    b = [a[i] + (b[i] - a[i]) * f for i in range(3)]
                tube(mats[m], at(*a), at(*b), r, 12)
        if not v["flush"] and z + v["top"] < ceil:
            tube(LAMP_MATS["dark"], (x, y, z + v["top"]), (x, y, ceil), 0.0025)
            cyl(LAMP_MATS["dark"], (x, y), 0.05, ceil - 0.02, ceil, n=28)
        if W <= 0.01:
            continue
        if v["emit"] == "down":
            lamp("SPOT", (x, y, z + 0.02), W * 6, k, spot_size=math.radians(125), spot_blend=0.6, shadow_soft_size=0.04)
            lamp("POINT", (x, y, z - 0.03), W * 0.12, k, shadow_soft_size=0.05)
            if key == "rattan":                           # завсраар нь хананд сүүдрийн хээ тусна
                lamp("POINT", (x, y, z + 0.1), W * 0.5, k, shadow_soft_size=0.02)
        elif bulbs and len(bulbs) > 1:
            for u, w, h in bulbs:
                lamp("POINT", (x + u, y + w, z + h), W / len(bulbs), k, shadow_soft_size=0.02)
        elif v["flush"]:
            lamp("AREA", (x, y, z - 0.004), W, k, shape="DISK", size=v["d"])
        else:
            h = bulbs[0][2] if bulbs else min(v["top"], max([q[1] for p in v["parts"] if p[0] != "rod" for q in p[2]])) * 0.45
            lamp("POINT", (x, y, z + h), W, k, shadow_soft_size=min(0.12, v["d"] * 0.3))


def library_sconce(T, v, c, z0):
    """Ханын гэрлийн төрөл (jarvis_sconce.scene): c нь хананы дагуух төв, z0 доод ирмэг."""
    from mathutils import Vector
    g = S["groups"]["Г4"] / 100.0
    glow, k, W = max(0.05, g), v["k"], v["lm"] * g * LM
    mats = dict(lamp_mats(k, glow), metal=metal())
    at = lambda u, w, h: T(c + u, max(w, 0.002), z0 + h)      # хананд орсон тал нь хананы гадаргууд хавтгайрна
    for p in v["parts"]:
        if p[0] == "box":
            u0, v0, h0, u1, v1, h1 = p[1]
            box(mats[p[2]], u0, max(v0, 0.002), h0, u1, v1, h1, at, 0.002 if p[2] in ("metal", "brass") else 0.0)
        elif p[0] == "rod":
            tube(mats[p[4]], at(*p[1]), at(*p[2]), p[3], 14)
        elif p[0] == "disc":                              # тэнхлэг нь ханаас өрөө рүү
            (u, h), prof = p[1], [(max(r, 0.0005), w) for r, w in p[2]]
            turned(mats[p[3]], prof, (0, 0), lambda a, b, w, u=u, h=h: at(u + a, w, h + b), 56, cap=p[4])
        else:
            turned(mats[p[3]], [(max(r, 0.0005), h) for r, h in p[2]], p[1], at, 40, cap=p[4])
    if W <= 0.01:
        return
    o = Vector(T(0, 0, 0))
    for q in v["lights"]:
        if q[0] == "spot":
            _, pos, way, ang, share = q
            aim = tuple(Vector(T(way[0], way[1], way[2])) - o)
            lamp("SPOT", at(*pos), W * 10 * share, k, aim=aim, spot_size=math.radians(ang), spot_blend=0.8, shadow_soft_size=0.03)
        else:
            lamp("POINT", at(*q[1]), W * q[2], k, shadow_soft_size=0.03)


def track(room):
    """Замтай чиглүүлэгч: мөр бүрийн дээгүүр зам, толгойнууд доош."""
    ceil, g, white = S["ceil"], S["groups"]["Г1"] / 100.0, LAMP_MATS["dark"]
    rows = {}
    for x, y in room.get("track") or []:
        rows.setdefault(round(y, 2), []).append(x)
    r = room["rect"]
    for y, xs in rows.items():
        box(white, max(r[0], min(xs) - 0.3), y - 0.018, ceil - 0.032, min(r[2], max(xs) + 0.3), y + 0.018, ceil - 0.001, bevel=0.002)
        for x in xs:
            cyl(white, (x, y), 0.012, ceil - 0.09, ceil - 0.032, n=16)
            tube(white, (x, y, ceil - 0.08), (x, y, ceil - 0.22), 0.034, 28)
            tube(f"glow:3000-{22 * max(0.05, g):.2f}", (x, y, ceil - 0.2205), (x, y, ceil - 0.221), 0.028, 24)
            if g > 0.01:
                lamp("SPOT", (x, y, ceil - 0.23), FLUX["ЦГ-1"] * g * LM * GENERAL() * 8, 3000, spot_size=math.radians(80), spot_blend=0.85, shadow_soft_size=0.03)


def shelf_light(s):
    """Барын ар тавиурын доорх LED тууз: шилийг ардаас нь, ар тавцанг дээрээс нь гэрэлтүүлнэ."""
    _, side, ax, ay, bx, by = s
    g, L = S["groups"]["Г3"] / 100.0, math.hypot(bx - ax, by - ay)
    if L < 0.2:
        return
    along = side in ("back", "front")
    for z in (1.5, 1.9):                                  # хоёр тавиур
        if along:
            box(f"glow:2700-{9 * max(0.05, g):.2f}", ax, ay - 0.006, z - 0.006, bx, ay + 0.006, z - 0.001)
        else:
            box(f"glow:2700-{9 * max(0.05, g):.2f}", ax - 0.006, ay, z - 0.006, ax + 0.006, by, z - 0.001)
        if g > 0.01:
            o = lamp("AREA", ((ax + bx) / 2, (ay + by) / 2, z - 0.01), 400 * L * g * LM, 2700, shape="RECTANGLE", size=L, size_y=0.02)
            o.rotation_euler = (0, 0, 0 if along else math.pi / 2)


def lights(room):
    library_lamps(room)
    mag = (room.get("ceiling") or {}).get("mag")
    if mag:
        magnet(room)
    track(room)
    heads = {(round(x, 2), round(y, 2)) for x, y in room.get("track") or []}
    base = S["ceil"]
    N = {"back": (0, 1), "front": (0, -1), "left": (-1, 0), "right": (1, 0)}
    white, dark = "paint:F2F0EA" if P["ceil"] > "80" else "paint:1B1B1D", metal()
    for (code, x, y, side), up in zip(room["fix"], room.get("fix_up") or [0.0] * len(room["fix"])):
        z = base + up
        if code == "УГ" and room.get("lamps") or code == "ЦГ-1" and (round(x, 2), round(y, 2)) in heads:
            continue                                      # дээр нь зурсан
        if mag and code.startswith("СЗ"):
            continue
        g, t = S["groups"][GROUP[code]] / 100.0, kelvin(room, code)
        W = FLUX[code] * g * LM * (GENERAL() if GROUP[code] == "Г1" else 1.0)
        glow = max(0.05, g)
        T = lambda u, v, h, x=x, y=y: (x + u, y + v, h)
        if code == "ГЛ":
            box(white, -0.3, -0.3, z - 0.012, 0.3, 0.3, z - 0.001, T)
            box(f"glow:{t}-{6 * glow:.2f}", -0.285, -0.285, z - 0.0135, 0.285, 0.285, z - 0.0125, T)
            if W > 0.01:
                lamp("AREA", (x, y, z - 0.02), W, t, shape="SQUARE", size=0.57)
        elif code in ("ЦГ-1", "ЦГ-2"):
            r = 0.045 if code == "ЦГ-1" else 0.075
            turned(white, [(r + 0.012, z - 0.001), (r + 0.012, z - 0.006), (r, z - 0.006)], (0, 0), T, 32, cap=False)
            cyl(f"glow:{t}-{22 * glow:.2f}", (0, 0), r, z - 0.0035, z - 0.003, T, 32)
            if W > 0.01:
                lamp("SPOT", (x, y, z - 0.02), W * 8, t, spot_size=math.radians(105), spot_blend=0.85, shadow_soft_size=r)
        elif code == "СЗ":                                # соронзон замын чиглүүлэгч
            box("powder:141416", -0.017, -0.017, z - 0.05, 0.017, 0.017, z, T)
            tube("powder:141416", (x, y, z - 0.045), (x, y, z - 0.16), 0.026, 24)
            tube(f"glow:{t}-{22 * glow:.2f}", (x, y, z - 0.1605), (x, y, z - 0.161), 0.021, 24)
            if W > 0.01:
                lamp("SPOT", (x, y, z - 0.17), W * 8, t, spot_size=math.radians(80), spot_blend=0.85, shadow_soft_size=0.025)
        elif code == "ОГ":                                # чиглүүлэгч: хана руу 30°
            nx, ny = N[side]
            r = room["rect"]
            d = {"back": r[3] - y, "front": y - r[1], "left": x - r[0], "right": r[2] - x}[side]
            cyl(dark, (0, 0), 0.05, z - 0.018, z - 0.001, T, 28)
            v = (nx * d, ny * d, 1.5 - (z - 0.07))
            n = math.sqrt(sum(c * c for c in v))
            e = tuple(c / n for c in v)
            tube(dark, (x - e[0] * 0.02, y - e[1] * 0.02, z - 0.06 - e[2] * 0.02), (x + e[0] * 0.1, y + e[1] * 0.1, z - 0.06 + e[2] * 0.1), 0.034, 24)
            tube(f"glow:{t}-{25 * glow:.2f}", (x + e[0] * 0.1, y + e[1] * 0.1, z - 0.06 + e[2] * 0.1), (x + e[0] * 0.101, y + e[1] * 0.101, z - 0.06 + e[2] * 0.101), 0.028, 24)
            if g > 0.01:
                lamp("SPOT", (x + e[0] * 0.11, y + e[1] * 0.11, z - 0.06 + e[2] * 0.11), 4 * math.pi * SPOT_CD * g * LM * 0.5, t, aim=e,
                     spot_size=math.radians(38), spot_blend=0.9, shadow_soft_size=0.03)
        elif code == "УГ":                                # унжсан гэрэл
            h = {"dining": 1.62, "meeting": 1.72, "reception": 1.8}.get(room["zone"], 2.05)
            path(dark, [(0, 0, z), (0, 0, h + 0.2)], 0.003, T)
            cyl(dark, (0, 0), 0.05, z - 0.02, z, T, 24)
            turned(dark, [(0.022, h + 0.21), (0.03, h + 0.17), (0.09, h + 0.13), (0.15, h + 0.05), (0.165, h)], (0, 0), T, 48, cap=False)
            turned("paint:F4EBDD", [(0.028, h + 0.166), (0.086, h + 0.127), (0.146, h + 0.048), (0.162, h)], (0, 0), T, 48, cap=False)
            turned(f"glow:{t}-{16 * glow:.2f}", [(0.002, h + 0.02), (0.028, h + 0.03), (0.038, h + 0.055), (0.028, h + 0.085), (0.014, h + 0.12)], (0, 0), T, 24, cap=False)
            if W > 0.01:
                lamp("SPOT", (x, y, h + 0.03), W * 6, t, spot_size=math.radians(125), spot_blend=0.6, shadow_soft_size=0.04)
                lamp("POINT", (x, y, h - 0.03), W * 0.12, t, shadow_soft_size=0.05)
        elif code == "ХБ" and W > 0.01 and not S.get("sconce_types"):
            nx, ny = N[side]
            for zz, up in ((1.58, -1), (1.87, 1)):
                lamp("SPOT", (x + nx * 0.0, y + ny * 0.0, zz), W * 5, t, aim=(nx * 0.12, ny * 0.12, up), spot_size=math.radians(95), spot_blend=0.8, shadow_soft_size=0.03)
    z = base
    for code, side, ax, ay, bx, by in room["strips"]:
        if side is None and code in ("ХГ", "ШЛ"):
            cove_light(room, (ax, ay, bx, by), code)
            continue
        if code == "БГ":
            shelf_light((code, side, ax, ay, bx, by))
            continue
        g, t = S["groups"][GROUP[code]] / 100.0, kelvin(room, code)
        L = math.hypot(bx - ax, by - ay)
        if code == "ШГ":                                  # ширээний дээгүүр урт унжсан гэрэл
            along = abs(bx - ax) >= abs(by - ay)
            cx, cy, h = (ax + bx) / 2, (ay + by) / 2, S["hang"]
            T = (lambda u, v, zz, x=cx, y=cy: (x + u, y + v, zz)) if along else (lambda u, v, zz, x=cx, y=cy: (x - v, y + u, zz))
            box(dark, -L / 2, -0.03, h, L / 2, 0.03, h + 0.07, T, 0.002)
            box(f"glow:{t}-{8 * max(0.05, g):.2f}", -L / 2 + 0.01, -0.024, h - 0.0015, L / 2 - 0.01, 0.024, h - 0.0005, T)
            n = max(1, math.ceil(L / 1.8))
            for k in range(n + 1):
                u = -L / 2 + 0.1 + (L - 0.2) * k / n
                up = room["ceiling"]["rise"] if (room.get("ceiling") or {}).get("key") == "concrete" else 0.0      # ил хучилт хүртэл
                path(dark, [(u, 0, h + 0.07), (u, 0, z + up)], 0.0015, T)
                cyl(dark, (u, 0), 0.03, z + up - 0.02, z + up, T, 20)
            if g > 0.01:
                o = lamp("AREA", (cx, cy, h - 0.004), FLUX[code] * L * g * LM, t, shape="RECTANGLE", size=L, size_y=0.05)
                o.rotation_euler = (0, 0, 0 if along else math.pi / 2)
                o = lamp("AREA", (cx, cy, h + 0.075), FLUX[code] * L * g * LM * 0.12, t, shape="RECTANGLE", size=L, size_y=0.04)      # таазанд туссан зөөлөн туяа
                o.rotation_euler = (math.pi, 0, 0 if along else math.pi / 2)
                o.visible_glossy = False
            continue
        if L < 0.2 or g < 0.01:
            continue
        nx, ny = N[side]
        r = room["rect"]
        off = 0.115
        cx, cy = (ax + bx) / 2, (ay + by) / 2
        if side in ("back", "front"):
            cy = r[3] - off if side == "back" else r[1] + off
        else:
            cx = r[2] - off if side == "right" else r[0] + off
        aim = (nx * 0.35, ny * 0.35, -1.0) if code == "ТГ" else (nx, ny, -0.45)
        W = FLUX[code] * L * g * LM
        if (room.get("ceiling") or {}).get("raw") is not None:      # ил таазанд ховилгүй: гэрлийг нуусан хар профайл
            q = (min(ax, bx), cy - 0.03, max(ax, bx), cy + 0.03) if side in ("back", "front") else (cx - 0.03, min(ay, by), cx + 0.03, max(ay, by))
            box("powder:18181A", q[0], q[1], z + 0.08, q[2], q[3], z + 0.12)
            for k in (0.05, 0.5, 0.95):
                p = (q[0] + (q[2] - q[0]) * k, cy) if side in ("back", "front") else (cx, q[1] + (q[3] - q[1]) * k)
                tube("steel", (*p, z + 0.12), (*p, z + room["ceiling"]["rise"]), 0.002)
        o = lamp("AREA", (cx, cy, z + 0.075), W, t, shape="RECTANGLE", size=L, size_y=0.02)
        from mathutils import Matrix, Vector
        zax = -Vector(aim).normalized()                   # гэрэл -Z тийш; X тэнхлэг ханын дагуу
        xax = Vector((1, 0, 0)) if side in ("back", "front") else Vector((0, 1, 0))
        yax = zax.cross(xax).normalized()
        o.matrix_world = Matrix.Translation((cx, cy, z + 0.075)) @ Matrix((xax, yax, zax)).transposed().to_4x4()
        o.visible_glossy = False


# ---------------------------------------------------------------- тавилга
def trim():
    """Зургийн хүрээ: айлд нимгэн хар эсвэл металл, бусад газарт мод."""
    return ("powder:2B2926" if int(P["metal"][:2], 16) < 0x70 else metal()) if S.get("calm") else "wood:" + P["wood"]


def wood():
    return "wood:" + P["wood"]


def metal():
    r, g, b = (int(P["metal"][i:i + 2], 16) for i in (0, 2, 4))
    return ("metal:" if max(r, g, b) > 110 else "powder:") + P["metal"]      # гууль, хром гялалзана; хар төмөр матт


def top():
    return "stone:" + P["top"]


def seat(slot, T):
    """Сангийн сандал: урд тал нь +u. Хүн босоод явсан мэт бага зэрэг эргэсэн (дэлгээст шулуун)."""
    return M.put(slot, T, (0, 0, 0), (1, 0), turn=rnd.uniform(-0.3, 0.3) if S.get("dress") and slot != "side" else 0.0)


def tone_of(c, k):
    """'RRGGBB' өнгийг цайруулж, бараан болгоно."""
    return "".join(f"{max(0, min(255, round(int(c[i:i + 2], 16) * k))):02X}" for i in (0, 2, 4))


PLUSH = {"velvet": ("luxury_modern", "modern_classic", "velvet_lounge", "speakeasy"), "boucle": ("organic_modern", "warm_minimal", "trend_2026")}


def uph(c):
    """Зөөлөн тавилгын бүрээс, хэв маягаар: хилэн, унгарилсан даавуу эсвэл энгийн нэхмэл."""
    st = S.get("style")
    if P.get("cloth") == "leather":                       # хэрэглэгчийн зохицолд арьс гэж нэрлэсэн
        return "leather:" + c
    return next((k for k, v in PLUSH.items() if st in v), "fabric") + ":" + c


def office_chair(T, slot="chair"):
    if seat(slot, T):
        return
    f, m = "fabric:" + P["seat"], metal()                  # ажлын сандал: үргэлж нэхмэл даавуу
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        path(m, [(0, 0, 0.09), (0.26 * math.cos(a), 0.26 * math.sin(a), 0.065)], 0.016, T)
        cyl("plastic:1A1A1C", (0.26 * math.cos(a), 0.26 * math.sin(a)), 0.026, 0.0, 0.052, T, 14)
    cyl(m, (0, 0), 0.026, 0.08, 0.42, T, 16)
    dish = lambda u, v, z: T(u, v, z + 0.35 * v * v - 0.25 * max(0.0, u - 0.12) ** 2)
    F.pad("plastic:1E1E20", -0.21, -0.215, 0.415, 0.21, 0.215, 0.44, dish, 0.008, 0.0, 0.0)
    F.pad(f, -0.24, -0.245, 0.435, 0.25, 0.245, 0.505, dish, 0.032, 0.01, welt=("z1",))
    tilt = lambda u, v, z: T(u - (z - 0.55) * 0.14 + 0.9 * v * v - 0.05 * math.sin((z - 0.57) * 6.0), v, z)      # биед таарсан муруй
    F.pad("plastic:1E1E20", -0.283, -0.2, 0.6, -0.262, 0.2, 0.98, tilt, 0.006, 0.0, 0.0)      # түшлэгтэйгээ хамт муруйна
    F.pad(f, -0.27, -0.22, 0.57, -0.215, 0.22, 1.01, tilt, 0.026, 0.008, welt=("u1",))
    path(m, [(-0.1, 0, 0.42), (-0.33, 0, 0.45), (-0.375, 0, 0.78)], 0.017, T)
    box("plastic:1E1E20", -0.375, -0.05, 0.7, -0.345, 0.05, 0.8, T, 0.006)
    for s in (-1, 1):
        path(m, [(-0.02, s * 0.24, 0.45), (-0.02, s * 0.28, 0.52), (-0.02, s * 0.28, 0.67)], 0.011, T)
        box("plastic:1E1E20", -0.13, s * 0.28 - 0.035, 0.67, 0.12, s * 0.28 + 0.035, 0.695, T, 0.01)


def side_chair(T):
    """Модон хөлтэй зөөлөн сандал (кофе шоп, хооллох)."""
    if seat("side", T):
        return
    w, f = wood(), uph(P["fabric"])
    for u in (-0.18, 0.18):
        for v in (-0.18, 0.18):
            path(w, [(u, v, 0.43), (u * 1.13, v * 1.13, 0.0)], 0.0145, T)
    box(w, -0.205, -0.205, 0.415, 0.205, 0.205, 0.435, T, 0.006)
    F.pad(f, -0.215, -0.22, 0.435, 0.22, 0.22, 0.485, T, 0.022, 0.014, welt=("z1",))
    for v in (-0.185, 0.185):
        path(w, [(-0.19, v, 0.42), (-0.235, v, 0.80)], 0.0135, T)
    F.pad(f, -0.262, -0.225, 0.6, -0.215, 0.225, 0.84, lambda u, v, z: T(u + 0.9 * v * v - (z - 0.6) * 0.12, v, z), 0.022, 0.006, welt=("u1",))


def stool(x, y):
    T = lambda u, v, z: (x + u, y + v, z)
    if M.put("stool", T, (0, 0, 0), (1, 0), fit=(None, None, 0.755), grow=True):
        return
    f = uph(P["fabric"])
    turned(f, [(0.168, 0.70), (0.18, 0.712), (0.182, 0.728), (0.176, 0.742), (0.15, 0.754), (0.09, 0.762), (0.002, 0.764)], (0, 0), T, 48)
    F.cord(f, [T(0.18 * math.cos(6.2832 * i / 48), 0.18 * math.sin(6.2832 * i / 48), 0.738) for i in range(48)], 0.003)
    cyl(wood(), (0, 0), 0.17, 0.68, 0.70, T, 40)
    for k in range(4):
        a = math.pi / 4 + math.pi / 2 * k
        path(metal(), [(0.12 * math.cos(a), 0.12 * math.sin(a), 0.68), (0.19 * math.cos(a), 0.19 * math.sin(a), 0)], 0.010, T)
    ring = [(0.168 * math.cos(6.2832 * i / 24), 0.168 * math.sin(6.2832 * i / 24), 0.27) for i in range(25)]
    path(metal(), ring, 0.007, T)


def candle(T, u, v, z):
    turned("glass", [(0.036, z + 0.002), (0.042, z + 0.09)], (u, v), T, 28, cap=False)
    cyl("plaster:F3E6CC", (u, v), 0.032, z + 0.001, z + 0.045, T, 24)
    turned("glow:2700-60", [(0.001, z + 0.048), (0.005, z + 0.056), (0.0035, z + 0.066), (0.0005, z + 0.078)], (u, v), T, 12, cap=False)
    lamp("POINT", T(u, v, z + 0.1), 0.5, 2700, shadow_soft_size=0.02)


def glass(T, u, v, z):
    """Дарстай хундага."""
    turned("glass", [(0.034, z + 0.001), (0.033, z + 0.003), (0.005, z + 0.008), (0.004, z + 0.085), (0.02, z + 0.1), (0.036, z + 0.13), (0.038, z + 0.155), (0.031, z + 0.205)], (u, v), T, 32, cap=False)
    turned("leather:4A0E14", [(0.003, z + 0.09), (0.019, z + 0.102), (0.035, z + 0.131), (0.0355, z + 0.14)], (u, v), T, 32)


def wood2():
    """Ялгарах хоёр дахь мод: бараан бол цайвар, цайвар бол бараан хүрэн."""
    r, g, b = (int(P["wood"][i:i + 2], 16) for i in (0, 2, 4))
    k = 0.55 if r + g + b > 330 else 1.75
    return "wood:" + "".join(f"{min(235, int(v * k)):02X}" for v in (r, g, b))


def screen(T, u, v, z, w, h, face, key):
    """Гэрэлтсэн дэлгэц: төв (u, v, z), face: үзэгч рүү чиглэсэн dv тэмдэг. Бичиг толины тусгал болохгүй."""
    if key not in (S.get("screens") or {}):
        a = 0.0005 * face
        return box("display:BFD2DC", u - w / 2, v - a, z - h / 2, u + w / 2, v + a, z + h / 2, T)
    o, n = T(u, v, z), T(u, v + face, z)
    d, e = (n[0] - o[0], n[1] - o[1]), T(u + 1, v, z)
    s = 1 if (e[0] - o[0]) * -d[1] + (e[1] - o[1]) * d[0] > 0 else -1        # үзэгчийн баруун гар тал аль u тийш вэ
    poly("image:" + key, [T(u - s * w / 2, v, z - h / 2), T(u + s * w / 2, v, z - h / 2), T(u + s * w / 2, v, z + h / 2), T(u - s * w / 2, v, z + h / 2)], [(0, 0), (1, 0), (1, 1), (0, 1)])


def monitor(T, u, v, z, key, w=0.61, face=-1):
    """27 инчийн нимгэн хүрээтэй дэлгэц, хөл. v: дэлгэцийн арын хавтгай."""
    h, k, f = w * 0.5625 + 0.018, "plastic:141517", face
    z0 = z + 0.12
    box(k, u - w / 2, v, z0, u + w / 2, v + f * 0.012, z0 + h, T, 0.003)
    box(k, u - w * 0.3, v - f * 0.028, z0 + h * 0.2, u + w * 0.3, v, z0 + h * 0.8, T, 0.012)
    screen(T, u, v + f * 0.0126, z0 + h / 2 + 0.005, w - 0.01, h - 0.02, f, key)
    al = "metal:A9ABAE"
    box(al, u - 0.028, v - f * 0.055, z + 0.006, u + 0.028, v - f * 0.03, z0 + h * 0.62, T, 0.006)
    box(al, u - 0.12, v - f * 0.12, z, u + 0.12, v + f * 0.09, z + 0.007, T, 0.003)


def keyboard(T, u, v, z, right=1, face=-1):
    if not M.put("keyboard", T, (u, v, z), (0, face), fit=(0.44, None, None)):
        box("plastic:DADAD8", u - 0.21, v - 0.06, z, u + 0.21, v + 0.06, z + 0.012, T, 0.004)
    if not M.put("mouse", T, (u + right * 0.31, v, z), (0, face), k=0.8):
        box("plastic:DADAD8", u + right * 0.31 - 0.03, v - 0.05, z, u + right * 0.31 + 0.03, v + 0.05, z + 0.03, T, 0.012)


def tower(T, u, v, z):
    """Ширээний доорх компьютер."""
    box("plastic:18191B", u - 0.1, v - 0.2, z + 0.01, u + 0.1, v + 0.2, z + 0.43, T, 0.006)
    box("metal:2C2E31", u - 0.092, v - 0.203, z + 0.02, u + 0.092, v - 0.199, z + 0.42, T, 0.002)
    box("glow:4000-3", u - 0.004, v - 0.2045, z + 0.385, u + 0.004, v - 0.2035, z + 0.393, T)


def laptop(T, u, v, z, face, key):
    """Хөнгөн цагаан зөөврийн компьютер. face: хэрэглэгч рүү чиглэсэн dv тэмдэг."""
    al, w, d = "metal:B9BBBE", 0.32, 0.22
    box(al, u - w / 2, v - d / 2, z, u + w / 2, v + d / 2, z + 0.013, T, 0.004)
    if "keys" in (S.get("screens") or {}):
        lay = lambda a, b, h: T(a, v - face * (h - z), z + 0.0135 + (b - v) * face)
        screen(lay, u, v, z, w - 0.012, d - 0.012, face, "keys")
    hinge = v - face * d / 2
    lean = lambda a, b, h: T(a, b - face * (h - z) * 0.32, h)
    box(al, u - w / 2, hinge - face * 0.006, z + 0.012, u + w / 2, hinge, z + 0.215, lean, 0.002)
    screen(lean, u, hinge + face * 0.0006, z + 0.116, w - 0.014, 0.186, face, key)


def notebook(T, u, v, z, face):
    """Дэвтэр, үзэг."""
    c = rnd.choice(("leather:2B2B2E", "leather:7A4E33", "leather:" + P["seat"]))
    box("paper:F4F1E8", u - 0.071, v - 0.102, z + 0.002, u + 0.071, v + 0.102, z + 0.013, T)
    box(c, u - 0.074, v - 0.105, z + 0.013, u + 0.074, v + 0.105, z + 0.0155, T, 0.001)
    box(c, u - 0.074, v - 0.105, z, u + 0.074, v + 0.105, z + 0.002, T)
    path("metal:1C1C1E", [(u + 0.095, v - 0.06, z + 0.005), (u + 0.105, v + 0.075, z + 0.005)], 0.0045, T)


def litter(T, c, L, D, z, side):
    """Ажлын ширээн дээрх амьд зүйлс: аяга, дэвтэр, цаас, ургамал. side: хулганын эсрэг тал."""
    if rnd.random() < 0.65:
        M.put("mug", T, (c + side * 0.36, 0.3 + rnd.uniform(-0.05, 0.08), z), (side, rnd.uniform(-1, 1)), k=0.85)
    if rnd.random() < 0.5:
        M.put("plant", T, (c + side * (L / 2 - 0.16), D - 0.16, z), (0, -1), k=rnd.uniform(0.6, 0.85))
    if rnd.random() < 0.6:
        notebook(T, c + side * (L / 2 - 0.16), 0.24, z, -1)
    if rnd.random() < 0.45:
        for i in range(3):
            box("paper:FBFAF6", c - side * 0.52 - 0.105 + i * 0.006, 0.38 - 0.148 + i * 0.004, z + 0.001 * i, c - side * 0.52 + 0.105 + i * 0.006, 0.38 + 0.148 + i * 0.004, z + 0.001 * (i + 1), T)


def desk(t):
    x0, y0, x1, y1, side, vert = t[1:7]
    L, D = ((y1 - y0), (x1 - x0)) if vert else ((x1 - x0), (y1 - y0))
    if vert:
        T = (lambda u, v, z: (x0 + v, y0 + u, z)) if side < 0 else (lambda u, v, z: (x1 - v, y0 + u, z))
    else:
        T = (lambda u, v, z: (x0 + u, y0 + v, z)) if side < 0 else (lambda u, v, z: (x0 + u, y1 - v, z))
    m = metal()
    box(wood(), 0.004, 0, 0.725, L - 0.004, D - 0.012, 0.75, T, 0.002, rnd.uniform(0.94, 1.06), "u")
    for u in (0.03, L - 0.07):
        for v in (0.04, D - 0.08):
            box(m, u, v, 0, u + 0.04, v + 0.04, 0.725, T, 0.002)
        box(m, u, 0.08, 0.685, u + 0.04, D - 0.08, 0.725, T)
    box(m, 0.07, D - 0.08, 0.685, L - 0.07, D - 0.04, 0.725, T)
    box("fabric:" + P["fabric"], 0.03, D - 0.012, 0.65, L - 0.03, D - 0.0005, 1.15, T, 0.004)      # дуу намсгах хаалт h=400
    c = L / 2
    flip = 1 if T(1, 0, 0)[0] + T(1, 0, 0)[1] - T(0, 0, 0)[0] - T(0, 0, 0)[1] > 0 else -1
    mirror = flip * (1 if T(0, 1, 0)[0] + T(0, 1, 0)[1] - T(0, 0, 0)[0] - T(0, 0, 0)[1] > 0 else -1) * (-1 if vert else 1)     # баруун гар талд хулгана
    monitor(T, c, D - 0.2, 0.75, rnd.choice(("cad", "cad", "table", "chart", "design")))
    keyboard(T, c, 0.26, 0.75, mirror)
    tower(T, c + mirror * (L / 2 - 0.2), D - 0.32, 0.0)
    if S.get("dress"):
        litter(T, c, L, D, 0.75, -mirror)


def meeting(t):
    x0, y0, x1, y1 = t[1:5]
    lx = x1 - x0 >= y1 - y0
    box(wood(), x0, y0, 0.72, x1, y1, 0.75, bevel=0.006, along="u" if lx else "v")
    L = max(x1 - x0, y1 - y0)
    n = 2 if L < 2.6 else 3
    for k in range(n):
        f = 0.2 + 0.6 * k / (n - 1)
        if lx:
            c, w = x0 + L * f, (y1 - y0) * 0.28
            box(metal(), c - 0.04, (y0 + y1) / 2 - w, 0, c + 0.04, (y0 + y1) / 2 + w, 0.72, bevel=0.004)
        else:
            c, w = y0 + L * f, (x1 - x0) * 0.28
            box(metal(), (x0 + x1) / 2 - w, c - 0.04, 0, (x0 + x1) / 2 + w, c + 0.04, 0.72, bevel=0.004)
    if S.get("dress"):                                    # хурал эхлэх гэж байгаа мэт
        W = min(x1 - x0, y1 - y0)
        T = (lambda u, v, z: (x0 + u, y0 + v, z)) if lx else (lambda u, v, z: (x1 - v, y0 + u, z))
        M.put("plant", T, (L / 2, W / 2, 0.75), (0, -1))
        laptop(T, L * 0.3, 0.24, 0.75, -1, "chart")
        for u, v, d in ((0.3, W - 0.24, 1), (0.72, 0.24, -1), (0.72, W - 0.24, 1)):
            notebook(T, L * u, v, 0.75, d)
            if rnd.random() < 0.75:
                M.put("mug", T, (L * u + 0.24, v, 0.75), (rnd.choice((-1, 1)), 0), k=0.85)


def table(t, two=False):
    """Кофе шопын ширээ: модон тавцан, ширэм суурь (дэталь зурагтай ижил)."""
    x0, y0, x1, y1 = t[1:5]
    lx = x1 - x0 >= y1 - y0
    box(wood(), x0, y0, 0.72, x1, y1, 0.75, bevel=0.005, along="u" if lx else "v")
    L = max(x1 - x0, y1 - y0)
    for f in ((0.5,) if two else (0.21, 0.79)):
        c = (x0 + L * f, (y0 + y1) / 2) if lx else ((x0 + x1) / 2, y0 + L * f)
        cyl(metal(), c, 0.21, 0.0, 0.016, n=40)
        cyl(metal(), c, 0.03, 0.016, 0.70, n=20)
        cyl(metal(), c, 0.12, 0.70, 0.72, n=24)
    if S.get("dress"):
        T = lambda u, v, z: (x0 + u, y0 + v, z)
        w, d = x1 - x0, y1 - y0
        night = "candle" in MOOD("props", ())
        if night:                                         # лаа, дарсны хундага
            candle(T, w / 2, d / 2, 0.75)
        else:
            M.put("plant", T, (w / 2, d / 2, 0.75), (0, -1), k=0.62)
        for u, v in ([(0.24, 0.3), (0.78, 0.72)] if two or rnd.random() < 0.6 else [(0.2, 0.28), (0.8, 0.28), (0.26, 0.74)]):
            if rnd.random() < 0.8:
                a = (w * u, d * v)
                if night:
                    glass(T, *a, 0.75)
                    continue
                turned("ceramic", [(0.03, 0.751), (0.072, 0.756), (0.075, 0.76)], a, T, 32)
                M.put("mug", T, (*a, 0.758), (rnd.uniform(-1, 1), 0.4), k=0.72)
                if rnd.random() < 0.55:
                    b = (w * u + (0.16 if u < 0.5 else -0.16) * (1 if lx else 0), d * v + (0 if lx else (0.16 if v < 0.5 else -0.16)))
                    turned("ceramic", [(0.05, 0.751), (0.095, 0.757), (0.1, 0.764)], b, T, 36)
                    M.put("cakes", T, (*b, 0.761), (rnd.uniform(-1, 1), 0.6), k=0.75)


def cabinet(T, u0, u1, v0, v1, z0, z1, n, material, handles=True, bevel=0.002):
    """Хаалгатай шүүгээ: их бие, хаалганы хавтан, бариул."""
    box(material, u0, v0, z0, u1, v1 - 0.02, z1, T, 0, 0.8)
    w = (u1 - u0) / n
    for k in range(n):
        a, b = u0 + w * k + 0.002, u0 + w * (k + 1) - 0.002
        box(material, a, v1 - 0.019, z0 + 0.002, b, v1, z1 - 0.002, T, bevel, rnd.uniform(0.95, 1.05), "z")
        if handles:
            h = b - 0.045 if k % 2 == 0 else a + 0.045
            zz = z1 - 0.2 if z0 < 1.0 else z0 + 0.06
            path(metal(), [(h, v1, zz), (h, v1 + 0.024, zz), (h, v1 + 0.024, zz + 0.13), (h, v1, zz + 0.13)], 0.0045, T)


def faucet(T, u, v, z, r=0.012):
    path("steel", [(u, v, z), (u, v, z + 0.24), (u, v + 0.03, z + 0.28), (u, v + 0.12, z + 0.28), (u, v + 0.14, z + 0.24)], r, T)


def sink(T, u, v, w, d, z):
    box("steel", u - w / 2, v - d / 2, z - 0.001, u + w / 2, v + d / 2, z + 0.004, T, 0.001)
    box("metal:3A3B3C", u - w / 2 + 0.025, v - d / 2 + 0.025, z + 0.002, u + w / 2 - 0.025, v + d / 2 - 0.025, z + 0.0052, T)


def windows_on(it):
    """Тухайн хананд энэ тавилгын дээгүүр цонх байгаа хэсгүүд (тавилгын u)."""
    b = it["box"]
    out = []
    for w in S["windows"] + S["doors"]:
        q = w["box"]
        near = {"back": abs(q[1] - b[3]), "front": abs(q[4] - b[1]), "left": abs(q[3] - b[0]), "right": abs(q[0] - b[2])}[it["side"]]
        if near < 0.12:
            s = it["side"]
            a = (b[2] - q[3], b[2] - q[0]) if s == "back" else (q[0] - b[0], q[3] - b[0]) if s == "front" else \
                (q[1] - b[1], q[4] - b[1]) if s == "left" else (b[3] - q[4], b[3] - q[1])
            out.append(a)
    return out


def kitchen(it, T, L, D, hob):
    """Оффисын цайны тавцан."""
    n = max(1, round(L / 0.6))
    h = 0.85 if it["name"] == "counter" else 0.88
    box("plastic:3A3A3A", 0.02, 0.0, 0, L - 0.02, D - 0.05, 0.1, T)
    cabinet(T, 0, L, 0, D, 0.1, h - 0.038, n, "plastic:E6E2DA" if P["ceil"] > "80" else wood())
    box(top(), 0, 0, h - 0.038, L, D + 0.02, h, T, 0.003)
    sink(T, L * 0.3, 0.3, 0.52, 0.4, h)
    faucet(T, L * 0.3, 0.08, h)
    busy = windows_on(it)
    for k in range(n):
        a, b = L * k / n, L * (k + 1) / n
        if not any(p < b and q > a for p, q in busy):
            cabinet(T, a, b, 0, 0.35, 1.45, 2.15, 1, wood())
    if hob and L >= 1.8:
        c = L * 0.72
        box("plastic:0C0C0D", c - 0.29, 0.04, h, c + 0.29, 0.56, h + 0.006, T, 0.002)


# ---------------------------------------------------------------- айлын гал тогоо (хэсэгчлэл: jarvis_kitchen, өнгө: jarvis_harmony)
def sheet(material, fn, nu, nv, w, d, var=1.0):
    """Гөлгөр гадаргуу: fn(a, b) → цэг, a, b нь 0-1. w, d: зургийн хэмжээ (м)."""
    g = _bin(material, 0.0, True)
    k = len(g["v"])
    g["v"] += [tuple(fn(i / nu, j / nv)) for j in range(nv + 1) for i in range(nu + 1)]
    for j in range(nv):
        for i in range(nu):
            q = k + j * (nu + 1) + i
            g["f"].append((q, q + 1, q + nu + 2, q + nu + 1))
            g["uv"] += [(w * (i + a) / nu, d * (j + b) / nv) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
            g["c"].append(var)


def soft(material, T, c, size, turn=0.0, lean=0.0, sq=0.45):
    """Дэр, жийргэвч: супер эллипсоид. c: төв, size: (өргөн, зузаан, өндөр), turn: босоо тэнхлэгээр, lean: ар тийш налалт."""
    p = lambda v, e: math.copysign(abs(v) ** e, v)
    ct, st, cl, sl = math.cos(turn), math.sin(turn), math.cos(lean), math.sin(lean)

    def at(a, b):
        t, f = 2 * math.pi * a, math.pi * (b - 0.5)
        x, z = size[0] / 2 * p(math.cos(t), sq) * p(math.cos(f), 0.9), size[2] / 2 * p(math.sin(t), sq) * p(math.cos(f), 0.9)
        y = size[1] / 2 * p(math.sin(f), 0.9)
        y, z = y * cl + z * sl * -1, z * cl + y * sl
        return T(c[0] + x * ct - y * st, c[1] + x * st + y * ct, c[2] + z)
    sheet(material, at, 40, 14, 2 * (size[0] + size[2]), size[1] * 2)


def nest(u, L, D, s):
    """Буйдангийн суудал, түшлэгийн жинхэнэ гадаргуу: дэр (v, z)-д суудалдаа сууж, түшлэгээ налж байрлана. Сангийн загвар бүр өөр гүн, өндөртэй."""
    own = M.parts("sofa")
    q = M.size(own[0]) if own else None
    if not q or not 0.72 < (q[0] / L if L > 2.0 else 1.0) < 1.25:
        return u, 0.36, 0.46                                 # өөрийн буйдан (couch)
    wide = 0.8 < L / q[0] < 1.25
    k, mid = (L / q[0], D / q[1], 1.0) if wide else (1.0, 1.0, 1.0), D / 2 if wide else min(D, q[1]) / 2 + 0.02
    down = lambda u: M.hit("sofa", ((L / 2 - u) / k[0], -0.12 * q[1], q[2] + 1), (0, 0, -1))      # put(): загварын урд тал -Y, тиймээс u нь -x
    flat = min([p[2] for p in (down(L / 2 + d) for d in (-0.35, 0.3)) if p] or [0])
    if not 0.25 < flat < 0.62:
        return u, 0.36, 0.46
    for _ in range(12):                                   # бариулан дээр биш, суудал дээр
        seat = [down(u + d) for d in (-s * 0.4, 0, s * 0.4)]
        if all(p and p[2] < flat + 0.07 for p in seat):
            break
        u += 0.04 if u < L / 2 else -0.04
    seat = seat[1] or (0, 0, flat)
    x = (L / 2 - u) / k[0]
    back = M.hit("sofa", (x, -0.1 * q[1], min(seat[2] + s * 0.55, q[2] - 0.06)), (0, 1, 0))
    return u, (mid - back[1] * k[1] + 0.02 if back else 0.3), seat[2] + 0.005


def cushion(T, u, v, z, s, c, turn=0.0):
    """Буйдангийн жийргэвч, түшлэг налсан."""
    n, half, a = 26, 0.085 * s / 0.46, 0.3                # ирмэг нь дотогшоо нуман, дунд нь зузаан, оёдол дээрээ нарийсна; дээд тал нь гараар цохисон шиг бага зэрэг хотгор
    ca, sa, ct, st, k0 = math.cos(a), math.sin(a), math.cos(turn), math.sin(turn), rnd.random() * 9
    chop = rnd.uniform(0.02, 0.06)
    g = _bin(("velvet:" if rnd.random() < 0.3 else "fabric:") + c, 0.0, True)

    def at(i, j, side):
        x, y = 2 * i / n - 1, 2 * j / n - 1
        x, y = math.copysign(1 - (1 - abs(x)) ** 1.5, x), math.copysign(1 - (1 - abs(y)) ** 1.5, y)      # ирмэг рүүгээ нягт тор
        puff = ((1 - x ** 2) * (1 - y ** 2)) ** 0.45
        ripple = 0.05 * math.sin(9 * x + 4 * y * y + k0) * (x * y) ** 2 + 0.02 * math.sin(5 * x - 3 * y + k0)
        h = side * (half * puff * (1 + ripple - 0.12 * y) + 0.002)
        q = 1 - 0.1 * (1 - y ** 2) * x * x                # хажуугийн нуман
        X, Z = x * s / 2 * q, y * s / 2 * (1 - 0.1 * (1 - x ** 2) * y * y) - chop * s * max(0.0, y) ** 3 * max(0.0, 1 - 2.2 * x * x)
        Y, Z = half + h, Z + s / 2
        Y, Z = Y * ca - Z * sa, Z * ca + Y * sa
        return T(u + X * ct - Y * st, v + 0.1 + X * st + Y * ct, z + Z)
    for side in (-1, 1):
        k = len(g["v"])
        for j in range(n + 1):
            g["v"] += [at(i, j, side) for i in range(n + 1)]
        for j in range(n):
            for i in range(n):
                f = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                f = f if side < 0 else f[::-1]
                g["f"].append(tuple(k + q * (n + 1) + p for p, q in f))
                g["uv"] += [(p * s / n, q * s / n) for p, q in f]
                g["c"].append(1.0)


def herb(T, u, v, z, s=1.0, pot="ceramic"):
    """Тавцан дээрх савтай ногоо."""
    turned(pot, [(0.042 * s, z), (0.055 * s, z + 0.09 * s), (0.05 * s, z + 0.09 * s), (0.048 * s, z + 0.08 * s)], (u, v), T, 28)
    for _ in range(int(130 * s)):
        a, r, h = rnd.uniform(0, 6.283), rnd.uniform(0.0, 0.1) * s, rnd.uniform(0.1, 0.25) * s
        r *= 0.5 + 1.3 * math.sin(min(1.0, (h / s - 0.08) / 0.17) * 2.4)
        b, w, l, t = rnd.uniform(0, 6.283), 0.011 * s, 0.034 * s, rnd.uniform(-0.6, 0.9)
        p = (u + r * math.cos(a), v + r * math.sin(a), z + h)
        d, n = (math.cos(b) * math.cos(t), math.sin(b) * math.cos(t), math.sin(t)), (-math.sin(b), math.cos(b), 0.0)
        q = lambda k, m: T(*(p[i] + d[i] * l * k + n[i] * w * m for i in range(3)))
        poly("leaf:4F7038", [q(0, 0), q(0.45, 1), q(1, 0), q(0.45, -1)], [(0, 0), (0.01, 0.01), (0.03, 0), (0.01, -0.01)], rnd.uniform(0.7, 1.35))


def bowl(T, u, v, z, r, h, m="ceramic"):
    turned(m, [(r * 0.45, z), (r * 0.8, z + h * 0.45), (r, z + h), (r * 0.95, z + h), (r * 0.74, z + h * 0.5), (r * 0.3, z + h * 0.14)], (u, v), T, 32)


def fruit(T, u, v, z):
    bowl(T, u, v, z, 0.13, 0.075, "satin:E9E3D6")
    for k in range(7):
        a, r = k * 1.05, 0.06 if k < 6 else 0.0
        e, zz = 0.031 + 0.004 * (k % 3), z + (0.062 if k < 6 else 0.1)
        turned("leather:" + ("D9A427", "C8862B", "A9B04A")[k % 3], [(0.002, zz - e)] + [(e * math.cos(t), zz + e * math.sin(t)) for t in (-1.1, -0.7, -0.3, 0, 0.3, 0.7, 1.1)] + [(0.002, zz + e)],
               (u + r * math.cos(a), v + r * math.sin(a)), T, 18, cap=False)


def pot(T, u, v, z, r=0.105, c="D8D2C6"):
    """Тагтай тогоо."""
    turned("satin:" + c, [(r * 0.94, z), (r, z + 0.012), (r, z + 0.1), (r * 1.03, z + 0.105)], (u, v), T, 40)
    turned("satin:" + c, [(r * 1.03, z + 0.106), (r * 0.75, z + 0.128), (0.012, z + 0.136), (0.01, z + 0.15), (0.02, z + 0.158), (0.018, z + 0.166)], (u, v), T, 40)
    for q in (-1, 1):
        path("satin:" + c, [(u + q * r, v - 0.03, z + 0.08), (u + q * (r + 0.028), v - 0.02, z + 0.083), (u + q * (r + 0.028), v + 0.02, z + 0.083), (u + q * r, v + 0.03, z + 0.08)], 0.0065, T)


def boards(T, u, z):
    """Ханыг налсан зүсэх банз."""
    for du, w, h, c, v in ((0.0, 0.24, 0.36, "A87B4C", 0.03), (0.13, 0.2, 0.28, "6B4A33", 0.055)):
        lean = lambda a, b, q, v=v: T(a, v + b + (0.4 - (q - z)) * 0.16 - 0.03, q)
        box("wood:" + c, u + du - w / 2, 0, z, u + du + w / 2, 0.018, z + h, lean, 0.006, along="z")
        box("wood:" + c, u + du - 0.02, 0, z + h, u + du + 0.02, 0.018, z + h + 0.09, lean, 0.006, along="z")


def jar(T, u, v, z, r=0.042, h=0.15, fill="B98B4E"):
    turned("glass", [(r, z), (r, z + h)], (u, v), T, 28)
    cyl("plaster:" + fill, (u, v), r * 0.93, z + 0.003, z + h * rnd.uniform(0.5, 0.85), T, 24)
    cyl("wood:A9794A", (u, v), r * 1.04, z + h, z + h + 0.018, T, 28)


def plates(T, u, v, z, r=0.105, n=5):
    for k in range(n):
        turned("ceramic", [(r * 0.55, z + 0.009 * k), (r, z + 0.009 * k + 0.012), (r, z + 0.009 * k + 0.015), (r * 0.5, z + 0.009 * k + 0.005)], (u, v), T, 36)


def tumbler(T, u, v, z):
    turned("glass", [(0.028, z), (0.034, z + 0.1), (0.032, z + 0.1), (0.027, z + 0.006)], (u, v), T, 24)


def display(T, a, b, zs, v, seed_):
    """Тавиур бүр дээр аяга таваг: zs тавиурын дээд түвшнүүд, v: гүний төв."""
    c, w = (a + b) / 2, b - a
    for i, z in enumerate(zs):
        kind = (i + seed_) % 4
        if kind == 0:
            plates(T, a + w * 0.3, v, z, min(0.1, w * 0.2), 6)
            bowl(T, a + w * 0.73, v, z, min(0.075, w * 0.17), 0.06, "satin:" + tone_of(P["accent"], 1.25))
            bowl(T, a + w * 0.73, v, z + 0.022, min(0.075, w * 0.17), 0.06)
        elif kind == 1:
            n = max(2, int(w / 0.115))
            for k in range(n):
                tumbler(T, a + w * (k + 0.5) / n, v + 0.03 * (-1) ** k, z)
        elif kind == 2:
            turned("satin:" + P["accent"], [(0.03, z), (0.062, z + 0.05), (0.052, z + 0.12), (0.02, z + 0.165), (0.026, z + 0.195)], (a + w * 0.28, v), T, 32, cap=False)
            for k in range(2):
                bowl(T, a + w * 0.7, v, z + 0.03 * k, min(0.09, w * 0.19), 0.07, "satin:CFC3B0")
        else:
            herb(T, a + w * 0.28, v, z, 0.72)
            for k in range(2):
                jar(T, c + w * (0.12 + 0.2 * k), v, z, 0.036, 0.13, ("B98B4E", "D9C9A5")[k])


def led(T, a, b, v, z, watt, kelvin, glow=9.0, down=True):
    """Далд LED тууз a..b хооронд: харагдах гэрэлтэгч ба жинхэнэ гэрэл."""
    box(f"glow:{kelvin}-{glow}", a, v - 0.004, z - 0.002, b, v + 0.004, z, T)
    p, q, c = T(a, v, z), T(b, v, z), T((a + b) / 2, v, z - 0.006 if down else z + 0.006)
    o = lamp("AREA", c, watt * abs(b - a), kelvin, shape="RECTANGLE", size=abs(b - a), size_y=0.02)
    o.rotation_euler = (0 if down else math.pi, 0, math.atan2(q[1] - p[1], q[0] - p[0]))
    return o


def lit_case(T, a, b, z0, z1, d, shelf_z, back, k, frame_=None, seed_=0, pane="glass"):
    """Гэрэлтэй задгай эсвэл шилэн шүүгээ: модон хайрцаг, тавиур, дээрээс нь ба тавиур бүрийн доороос LED, доторх эд зүйлс."""
    t = 0.018
    for u in (a, b - t):
        box(back, u, 0, z0, u + t, d, z1, T, 0.001, along="z")
    box(back, a, 0, z0, b, 0.012, z1, T, 0, 0.92, along="z")
    for z in (z0, z1 - t):
        box(back, a, 0, z, b, d, z + t, T, 0.001, along="u")
    for z in shelf_z:
        box("glass" if frame_ else back, a + t, 0.012, z, b - t, d - 0.03, z + (0.008 if frame_ else t), T, 0 if frame_ else 0.001, along="u")
    levels = [z0 + t] + [z + (0.008 if frame_ else t) for z in shelf_z]
    if frame_:
        for u in (a + t + 0.006, b - t - 0.006):          # шилэн шүүгээ: хоёр босоо LED
            box(f"glow:{k}-9", u - 0.004, 0.02, z0 + 0.03, u + 0.004, 0.026, z1 - 0.03, T)
        n = max(1, round((z1 - z0) / 0.7))
        for i in range(n):
            lamp("POINT", T((a + b) / 2, d * 0.55, z0 + (z1 - z0) * (i + 0.8) / n), 1.6, k, shadow_soft_size=0.05)
    else:
        for z in list(shelf_z) + [z1 - t]:
            led(T, a + t + 0.01, b - t - 0.01, 0.03, z, 3.2, k)
    if S.get("dress"):
        display(T, a + t, b - t, levels, d * 0.5, seed_)
    if frame_:
        f = 0.022
        for q in ((a, z0, a + f, z1), (b - f, z0, b, z1), (a, z0, b, z0 + f), (a, z1 - f, b, z1)):
            box(frame_, q[0] + 0.001, d - 0.018, q[1] + 0.001, q[2] - 0.001, d + 0.002, q[3] - 0.001, T, 0.001)
        box(pane, a + f, d - 0.01, z0 + f, b - f, d - 0.005, z1 - f, T)


def oven(T, a, b, z0, z1, d):
    """Суулгадаг зуух: хар шил, удирдлага, бариул."""
    box("plastic:0B0B0C", a + 0.004, 0.05, z0, b - 0.004, d + 0.002, z1, T, 0.003)
    box("gloss:050506", a + 0.03, d + 0.002, z0 + 0.03, b - 0.03, d + 0.005, z1 - 0.13, T, 0.001)
    box("display:BFD2DC", (a + b) / 2 - 0.05, d + 0.002, z1 - 0.07, (a + b) / 2 + 0.05, d + 0.0035, z1 - 0.04, T)
    for q in (a + 0.09, b - 0.09):
        cyl("steel", (0, 0), 0.017, 0, 0.02, lambda x, y, h, q=q: T(q + x, d + 0.002 + h, z1 - 0.055 + y), 24)
    path("steel", [(a + 0.06, d, z1 - 0.12), (a + 0.06, d + 0.04, z1 - 0.12), (b - 0.06, d + 0.04, z1 - 0.12), (b - 0.06, d, z1 - 0.12)], 0.0075, T)


def front(T, m, a, b, d, z0, z1, along="z"):
    """Нэг хаалга, шургуулганы нүүр: 3 мм завсартай, 20 мм зузаан."""
    box(m, a + 0.0015, d - 0.02, z0 + 0.0015, b - 0.0015, d, z1 - 0.0015, T, 0.0012, rnd.uniform(0.97, 1.02), along)


def home_kitchen(it, T, L, D, kit):
    """Бариулгүй, металл ховилтой нүүр; чулуун тавцан, ар хавтан; доод, дээд, цоколийн LED; гэрэлтэй тавиур; зуух, сорогч; ширээний эд зүйлс."""
    q, h, k = it["kit"], 0.88, kit["kelvin"]
    m, line = f"{kit['skin']}:{kit['front']}", "metal:" + kit["metal"] if kit["metal"] > "3" else "powder:" + kit["metal"]
    niche, stone, wall = "wood:" + kit["wood"], "slab:" + "_".join(kit["top"]), "slab:" + "_".join(kit["splash"])
    s0 = q["tall"][0][1] if q["tall"] else 0.0
    top_, dw = q["top"], 0.35
    tint = kit.get("glass")                                # хэрэглэгчийн өнгөт шил: жааз нь металлынхаа өнгөөр
    pane, rim = ("glass:" + tint, line) if tint else ("glass", "powder:1E1E20")
    if tint and not any(r[-1] == "glass" for r in q["wall"] + q["tall"]):      # шилэн шүүгээ байхгүй бол дээд нэг хаалгыг шилэн болгоно
        n = next((i for i, r in enumerate(q["wall"]) if r[-1] == "door" and r[2] < 1.6), None)
        q = dict(q, wall=[[*r[:4], "glass"] if i == n else r for i, r in enumerate(q["wall"])])
    # доод эгнээ
    box("plastic:1B1A19", s0 + 0.002, 0.0, 0, L - 0.002, D - 0.07, 0.1, T)
    box("plastic:211F1E", s0, 0.0, 0.1, L, D - 0.024, h - 0.022, T)
    box(line, s0, D - 0.05, h - 0.052, L, D - 0.022, h - 0.022, T)                       # тавцангийн доорх бариулын ховил
    led(T, s0 + 0.02, L - 0.02, D - 0.05, 0.098, 1.6, k, 7.0)
    for a, b, kind in q["base"]:
        if kind == "drawers":
            for z0, z1 in ((0.1, 0.46), (0.485, h - 0.05)):
                front(T, m, a, b, D, z0, z1, "u")
            box(line, a, D - 0.03, 0.46, b, D - 0.021, 0.485, T)
        elif kind == "oven":
            front(T, m, a, b, D, 0.1, 0.2, "u")
            oven(T, a, b, 0.205, h - 0.05, D)
        else:
            n = 2 if b - a > 0.62 else 1
            for i in range(n):
                front(T, m, a + (b - a) * i / n, a + (b - a) * (i + 1) / n, D, 0.1, h - 0.05)
    # тавцан, ар хавтан
    c = L * 0.3
    for a, b, v0, v1 in ((s0, c - 0.26, 0.0, D + 0.015), (c + 0.26, L, 0.0, D + 0.015), (c - 0.26, c + 0.26, 0.0, 0.1), (c - 0.26, c + 0.26, 0.5, D + 0.015)):
        box(stone, a, v0, h - 0.022, b, v1, h, T, 0.0, along="u")
    busy = windows_on(it)
    for a, _, b, _ in minus((s0, 0, L, 1), [(p, 0, r, 1) for p, r in busy]):
        box(wall, a, 0.0, h, b, 0.024, 1.45, T, 0.0, along="u")
    # угаалтуур, холигч
    for a, b, v0, v1 in ((c - 0.26, c - 0.25, 0.1, 0.5), (c + 0.25, c + 0.26, 0.1, 0.5), (c - 0.26, c + 0.26, 0.1, 0.11), (c - 0.26, c + 0.26, 0.49, 0.5)):
        box("steel", a, v0, h - 0.2, b, v1, h - 0.002, T)
    box("steel", c - 0.26, 0.1, h - 0.21, c + 0.26, 0.5, h - 0.2, T)
    tap = line if kit["metal"] > "3" else "powder:1A1A1C"
    path(tap, [(c, 0.06, h), (c, 0.06, h + 0.3)] + [(c, 0.06 + 0.09 * (1 - math.cos(t)), h + 0.3 + 0.09 * math.sin(t)) for t in (0.4, 0.8, 1.2, 1.57, 2.0, 2.4, 2.8, 3.14)] + [(c, 0.24, h + 0.24)], 0.011, T)
    path(tap, [(c + 0.012, 0.06, h + 0.05), (c + 0.07, 0.06, h + 0.07)], 0.006, T)
    # өндөр шүүгээ
    for a, b, kind in q["tall"]:
        box("plastic:1B1A19", a, 0, 0, b, D - 0.07, 0.1, T)
        if kind == "glass":
            zs = [0.1 + (top_ - 0.12) * i / 7 for i in range(1, 7)]
            lit_case(T, a, b, 0.1, top_ - 0.004, D, zs, niche, k, rim, 1, pane)
            continue
        box("plastic:211F1E", a, 0, 0.1, b, D - 0.024, top_ - 0.004, T)
        front(T, m, a, b, D, 0.1, 0.68)
        oven(T, a, b, 0.7, 1.28, D)
        oven(T, a, b, 1.3, 1.68, D)
        front(T, m, a, b, D, 1.7, top_ - 0.004)
        for u in (a, b - 0.018):
            box(m, u, 0, 0.1, u + 0.018, D - 0.021, top_ - 0.004, T, along="z")
    # дээд эгнээ
    ends = {round(p, 3) for p, r, *_ in q["wall"]} & {round(r, 3) for p, r, *_ in q["wall"]}
    for i, (a, b, z0, z1, kind) in enumerate(q["wall"]):
        z1 -= 0.004 if z1 >= top_ - 0.001 else 0
        if kind == "niche":
            lit_case(T, a, b, z0, z1, dw, [z0 + 0.35, z0 + 0.7] + ([z0 + 1.0] if z1 - z0 > 1.2 else []), niche, k, seed_=int(L * 10))
        elif kind == "glass":
            lit_case(T, a, b, z0, z1, dw, [z0 + 0.35], niche, k, rim, 1, pane)
        else:
            low = z0 + 0.11 if kind == "hood" else z0
            box(m, a, 0, low, b, dw - 0.021, z1, T, 0, along="z")
            front(T, m, a, b, dw, low, z1)
        if kind == "hood":                                 # налуу хар шилэн сорогч
            box("gloss:0A0A0B", a + 0.004, 0, z0 + 0.03, b - 0.004, 0.46, z0 + 0.1, T, 0.004)
            box("steel", a + 0.05, 0.08, z0 + 0.027, b - 0.05, 0.4, z0 + 0.031, T)
            box(f"glow:{k}-12", (a + b) / 2 - 0.12, 0.42, z0 + 0.026, (a + b) / 2 + 0.12, 0.435, z0 + 0.03, T)
            lamp("SPOT", T((a + b) / 2, 0.3, z0 + 0.02), 16, k, spot_size=math.radians(120), spot_blend=0.7, shadow_soft_size=0.04)
        elif z0 < 1.5:                                     # тавцанг гэрэлтүүлэх тууз
            led(T, a + 0.01, b - 0.01, 0.06, z0 - 0.001, 7.0, k)
    # плита
    if q["hob"]:
        a, b = q["hob"]
        box("gloss:08080A", a + 0.01, 0.06, h, b - 0.01, 0.56, h + 0.007, T, 0.002)
        for u, v, r in ((a + 0.16, 0.19, 0.075), (a + 0.44, 0.19, 0.095), (a + 0.16, 0.43, 0.095), (a + 0.44, 0.43, 0.075)):
            turned("plastic:5A5A5C", [(r, h + 0.0072), (r, h + 0.0076), (r - 0.0025, h + 0.0076), (r - 0.0025, h + 0.0072)], (u, v), T, 48, cap=False)
    if S.get("dress"):
        kitchen_life(T, L, h, s0, c, q)


def kitchen_life(T, L, h, s0, c, q):
    """Тавцан дээрх амьд зүйлс: сул хэсэгт л, угаалтуур, плитаг халхлахгүй."""
    if q["hob"]:
        a, b = q["hob"]
        pot(T, a + 0.44, 0.2, h + 0.008, 0.1, tone_of(P["linen"], 0.95))
        free = [(c + 0.32, a - 0.03), (b + 0.05, L - 0.04), (s0 + 0.04, c - 0.32)]
    else:
        free = [(c + 0.32, L - 0.04), (s0 + 0.04, c - 0.32)]
    todo = ["boards", "jars", "herb", "fruit", "oil"]
    for a, b in free:
        u = a
        while todo and b - u > 0.2:
            w = {"boards": 0.42, "jars": 0.32, "herb": 0.22, "fruit": 0.3, "oil": 0.2}[todo[0]]
            if b - u < w:
                fit = next((x for x in todo if {"boards": 0.42, "jars": 0.32, "herb": 0.22, "fruit": 0.3, "oil": 0.2}[x] <= b - u), None)
                if not fit:
                    break
                todo.remove(fit)
                todo.insert(0, fit)
                continue
            x, p = todo.pop(0), u + w / 2
            if x == "boards":
                boards(T, p - 0.06, h)
                herb(T, p + 0.14, 0.2, h, 0.85, "satin:" + P["accent"])
            elif x == "jars":
                for i in range(3):
                    jar(T, p - 0.1 + 0.1 * i, 0.13, h, 0.042, 0.12 + 0.035 * i, ("B98B4E", "D9C9A5", "6B4A33")[i])
            elif x == "herb":
                herb(T, p, 0.16, h, 1.1)
            elif x == "fruit":
                fruit(T, p, 0.27, h)
            else:
                for i, e in enumerate(("6E7A3A", "3A2A1C")):
                    turned("leather:" + e, [(0.03, h), (0.03, h + 0.15), (0.011, h + 0.2), (0.011, h + 0.25), (0.014, h + 0.26)], (p - 0.04 + 0.085 * i, 0.13), T, 24)
            u += w + 0.08


def built_fridge(T, L, D, top_, kit):
    """Гал тогооны нүүртэй суулгадаг хөргөгч, дээр нь шүүгээ."""
    m, line, d = f"{kit['skin']}:{kit['front']}", "metal:" + kit["metal"] if kit["metal"] > "3" else "powder:" + kit["metal"], min(D, 0.62)
    box("plastic:1B1A19", 0.0, 0, 0, L, d - 0.07, 0.1, T)
    box(m, 0, 0, 0.1, L, d - 0.021, top_ - 0.004, T, 0, 1.0, "z")
    for z0, z1 in ((0.1, 0.7), (0.7, 2.15), (2.15, top_ - 0.004)):
        if z1 - z0 > 0.08:
            front(T, m, 0, L, d, z0, z1)
    for z0, z1 in ((0.42, 0.68), (0.74, 1.5)):             # нарийн босоо бариул
        path(line, [(L - 0.05, d, z0), (L - 0.05, d + 0.035, z0), (L - 0.05, d + 0.035, z1), (L - 0.05, d, z1)], 0.007, T)


def pantry(T, L, D, it, room):
    """Таазанд тулсан агуулахын шүүгээ, голдоо гэрэлтэй кофены нүхтэй (jarvis_modern.elev-тэй ижил хэсэгчлэл)."""
    kit = room.get("kit")
    m = f"{kit['skin']}:{kit['front']}" if kit else wood()
    top_, n, d = it.get("top") or 2.5, it.get("doors") or max(1, round(L / 0.45)), D
    box("plastic:1B1A19", 0, 0, 0, L, d - 0.07, 0.1, T)
    for z0, z1 in ((0.1, 0.9), (1.35, top_ - 0.004)):
        box(m, 0, 0, z0, L, d - 0.021, z1, T, 0, 1.0, "z")
    box(m, 0, 0, 0.9, 0.02, d, 1.35, T, 0, 1.0, "z")
    box(m, L - 0.02, 0, 0.9, L, d, 1.35, T, 0, 1.0, "z")
    box(wood(), 0.02, 0, 0.9, L - 0.02, 0.02, 1.35, T, 0, 1.0, "u")
    box(wood(), 0.02, 0.02, 0.9, L - 0.02, d, 0.93, T, 0.001, 1.0, "u")
    for z0, z1 in ((0.1, 0.9), (1.35, 2.15), (2.15, top_ - 0.004)):
        if z1 - z0 > 0.08:
            for i in range(n):
                front(T, m, L * i / n, L * (i + 1) / n, d, z0, z1)
    box("glow:2700-3.00", 0.04, 0.06, 1.338, L - 0.04, 0.075, 1.349, T)
    lamp("AREA", T(L / 2, d * 0.5, 1.33), 3.0, 2700, shape="RECTANGLE", size=L * 0.8, size_y=0.05)
    c = min(L * 0.32, L - 0.3)                            # кофе чанагч
    box("plastic:1E1F21", c - 0.13, 0.12, 0.93, c + 0.13, 0.5, 0.97, T, 0.01)
    box("plastic:1E1F21", c - 0.13, 0.12, 0.97, c + 0.13, 0.28, 1.27, T, 0.012)
    box("steel", c - 0.13, 0.12, 1.18, c + 0.13, 0.48, 1.27, T, 0.012)
    turned("ceramic", [(0.028, 0.97), (0.038, 1.0), (0.04, 1.04)], (c, 0.4), T, 28, cap=False)
    if L > 0.7:
        for i in range(3):
            jar(T, L * 0.68 + 0.1 * i, 0.3, 0.93, 0.04, 0.14, ("6B4A33", "B98B4E", "D8C7A6")[i])


def outline(u0, v0, u1, v1, r, n=14):
    """Булан нь r радиустай тэгш өнцөгтийн хүрээ, цагийн зүүний эсрэг."""
    r = min(r, (u1 - u0) / 2, (v1 - v0) / 2)
    if r < 0.004:
        return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    return [(u + r * math.cos(math.radians(a + 90 * k / n)), v + r * math.sin(math.radians(a + 90 * k / n)))
            for u, v, a in ((u1 - r, v0 + r, -90), (u1 - r, v1 - r, 0), (u0 + r, v1 - r, 90), (u0 + r, v0 + r, 180)) for k in range(n + 1)]


def prism(material, pts, z0, z1, T=ID, caps=True, only=None):
    """Хүрээг босоо сунгасан бие. Чулууны судал тойрог дагаж тасралтгүй. only(u, v): зөвхөн тэр хэсгийн хажуу тал."""
    g, at = _bin(material, 0.0, True), 0.0
    m, k = len(pts), len(g["v"])
    g["v"] += [T(u, v, z) for z in (z0, z1) for u, v in pts]
    for i in range(m):
        a, b = pts[i], pts[(i + 1) % m]
        d = math.dist(a, b)
        if d > 1e-5 and (not only or only((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)):
            j = (i + 1) % m
            g["f"].append((k + i, k + j, k + m + j, k + m + i))
            g["uv"] += [(at, z0), (at + d, z0), (at + d, z1), (at, z1)]
            g["c"].append(1.0)
        at += d
    if caps:
        poly(material, [T(u, v, z1) for u, v in pts], list(pts))
        poly(material, [T(u, v, z0) for u, v in reversed(pts)], list(reversed(pts)))


def bar_chair(T, c, v, line):
    """Барын сандал: дугуй суудал, цувсан зөөлөн түшлэг (-v рүү харна), металл багана, суурь."""
    f = uph(P.get("chair") or P["linen"])                 # хэрэглэгчийн зохицолд нэрлэсэн даавуу
    turned(line, [(0.2, 0.0), (0.2, 0.012), (0.17, 0.022), (0.03, 0.032), (0.022, 0.06), (0.022, 0.56), (0.05, 0.58)], (c, v), T, 48)
    ring = [(c + 0.15 * math.cos(2 * math.pi * i / 28), v + 0.15 * math.sin(2 * math.pi * i / 28), 0.24) for i in range(29)]
    path(line, ring, 0.008, T)
    path(line, [(c - 0.15, v, 0.24), (c + 0.15, v, 0.24)], 0.006, T)
    turned(f, [(0.17, 0.575), (0.205, 0.595), (0.212, 0.63), (0.2, 0.66), (0.15, 0.678), (0.002, 0.684)], (c, v), T, 48)
    n = 13
    for i in range(n):
        a = math.radians(4 + 172 * i / (n - 1))
        x, y, h = c + 0.2 * math.cos(a), v + 0.2 * math.sin(a), 0.14 + 0.1 * math.sin(a)
        turned(f, [(0.012, 0.6), (0.0275, 0.62), (0.029, 0.66 + h / 2), (0.0275, 0.655 + h), (0.016, 0.67 + h), (0.002, 0.675 + h)], (x, y), T, 18)


def island(T, L, kit, D=1.3):
    """Арал (D: хүрээний гүн, 1.3 бол барын сандалтай, 0.8 бол сандалгүй): чулуун бүрээстэй дугуй үзүүр, гал тогооны талдаа шүүгээ, сандлын талдаа гэрэлтэй судалт хавтан, доогуураа металл хүрээ, далд гэрэл."""
    if not kit:
        kit = {"skin": "matt", "front": P["wood"], "top": ("ECE7DD", "B79B72"), "metal": P["metal"], "wood": P["wood"], "kelvin": 3000}
    m, line = f"{kit['skin']}:{kit['front']}", "metal:" + kit["metal"] if kit["metal"] > "3" else "powder:" + kit["metal"]
    stone, k = "slab:" + "_".join(kit["top"]), kit["kelvin"]
    r = 0.0 if kit.get("island") == "square" else 0.3
    e = 0.3 if r else 0.02                                 # чулуун үзүүрийн урт
    prism("plastic:1B1A19", outline(0.1, 0.1, L - 0.1, 0.54, r * 0.7), 0, 0.07, T)
    prism(f"glow:{k}-9", outline(0.07, 0.07, L - 0.07, 0.57, r * 0.8), 0.07, 0.082, T)
    for v in (0.0, 0.64):                 # шалан дээр туссан зөөлөн гэрэл
        c, p, q = T(L / 2, v, 0.075), T(0, v, 0), T(L, v, 0)
        o = lamp("AREA", c, 8.0 * L, k, shape="RECTANGLE", size=L - 0.2, size_y=0.03)
        o.rotation_euler = (0, 0, math.atan2(q[1] - p[1], q[0] - p[0]))
    prism(line, outline(0.015, 0.015, L - 0.015, 0.625, r), 0.082, 0.13, T)
    side = lambda u, v: u < e + 0.001 or u > L - e - 0.001
    prism(stone, outline(0.02, 0.02, L - 0.02, 0.62, r), 0.13, 0.84, T, True, side)
    box("plastic:211F1E", e, 0.045, 0.13, L - e, 0.585, 0.835, T)
    n = max(2, round((L - 2 * e) / 0.6))
    for i in range(n):
        a, b = e + (L - 2 * e) * i / n, e + (L - 2 * e) * (i + 1) / n
        S_ = lambda u, v, z: T(u, 0.045 - v, z)
        for z0, z1 in ((0.133, 0.46), (0.48, 0.805)):
            front(S_, m, a, b, 0.021, z0, z1, "u")
        box(line, a, 0.03, 0.46, b, 0.044, 0.48, T)
    box(line, e, 0.03, 0.805, L - e, 0.044, 0.84, T)
    ribs = max(8, round((L - 2 * e) / 0.042))              # сандлын тал: босоо судал
    box(m, e, 0.585, 0.13, L - e, 0.597, 0.84, T, along="z")
    for i in range(ribs):
        turned(m, [(0.0205, 0.13), (0.0205, 0.838)], (e + (L - 2 * e) * (i + 0.5) / ribs, 0.598), T, 16, cap=False)
    led(T, e, L - e, 0.655, 0.838, 3.2, k, 9.0)
    prism(stone, outline(0, 0, L, min(D, 0.9), r * 1.12), 0.84, 0.9, T)
    n = max(2, int(L / 0.6)) if D > 0.91 else 0
    for i in range(n):
        bar_chair(T, L * (i + 0.5) / n, 1.08, line)
    if S.get("dress"):
        fruit(T, L * 0.27, 0.42, 0.9)
        if not M.put("vase", T, (L * 0.6, 0.42, 0.9), (0, 1), fit=(0.2, 0.2, 0.34)):
            herb(T, L * 0.6, 0.42, 0.9, 1.4)
        plates(T, L * 0.8, 0.4, 0.9, 0.11, 4)


# ---------------------------------------------------------------- унтлага
def table_lamp(T, u, v, z, kelvin, room):
    """Орны хажуугийн чийдэн: керамик суурь, даавуун бүрхүүл."""
    if library_shade("table", T, u, v, z, room) or M.put("tlamp", T, (u, v, z), (0, 1), k=0.8):
        return
    turned("satin:" + P["accent"], [(0.045, z), (0.07, z + 0.05), (0.06, z + 0.12), (0.018, z + 0.17), (0.012, z + 0.21)], (u, v), T, 36)
    turned(f"shell:F6E8D0_{kelvin}_{2.4 if S['evening'] else 1.6}", [(0.125, z + 0.2), (0.1, z + 0.37)], (u, v), T, 44, cap=False)
    lamp("POINT", T(u, v, z + 0.28), 3.5 if S["evening"] else 1.8, kelvin, shadow_soft_size=0.06)


def bed(T, L, D, room):
    """Зөөлөн түшлэгтэй ор: хөнжил захаараа унжсан, эвхээс, дэр, өргөлт өнгийн бүтээлэг."""
    w, f = wood(), "fabric:" + P["fabric"]
    linen, acc = P.get("linen", "EDEAE3"), P.get("accent", P["seat"])
    f = uph(P["fabric"])
    box(f if S.get("calm") == "plain" else w, 0, 0.09, 0.08, L, D, 0.28, T, 0.012, along="v")
    n = max(4, round(L / 0.16))                           # босоо зүймэл түшлэг
    F.pad(f, 0, 0, 0.08, L, 0.05, 1.08, T, 0.012, 0.0)
    for i in range(n):
        a, b = L * i / n, L * (i + 1) / n
        F.pad(f, a + 0.0005, 0.02, 0.2, b - 0.0005, 0.088, 1.09, T, 0.03, 0.013, var=rnd.uniform(0.98, 1.02))
    F.pad("linen:F4F1EA", 0.015, 0.1, 0.28, L - 0.015, D - 0.015, 0.5, T, 0.05, 0.006, 0.003, welt=("z1", "z0"))
    if F.ready():                                         # физикээр бодсон дэр, хөнжил, бүтээлэг: матрасны хэмжээнд сунгана
        big = L > 1.2
        name, k = "bed2" if big else "bed1", (L / (1.6 if big else 0.9), D / 2.0, 1)
        flip = rnd.random() < 0.5
        at = (lambda u, v, z: (u + L, v, z)) if flip else None
        put = lambda part, m, **o: F.goods(f"{name}.{part}", T, m, k, at, flip=flip, **o)
        for i in range(2 if big else 1):
            put(f"pillow_a{i}", "linen:F7F4EE", seam=0.0022)
            put(f"pillow_b{i}", "linen:" + linen, seam=0.0022)
        put("accent", uph(acc), seam=0.003)
        put("duvet", "linen:" + linen, second="linen:F7F4EE", seam=0.002)
        put("throw", "fabric:" + acc)
        return

    def cover(v0, v1, z, over, amp, foot, gap=0.0):
        """Хөнжлийн гадаргуу: гурван талаараа унжина, бага зэрэг үрчлээстэй."""
        W, H = L + 2 * over, (v1 - v0) + (over if foot else 0)

        def at(a, b):
            u, v = -over + W * a, v0 + H * b
            out, down = 0.0, 0.0
            if u < 0 or u > L:
                down = -u if u < 0 else u - L
                out = 0.018 + gap + 0.012 * math.sin(v * 17)
                u = -out if u < 0 else L + out
            if foot and v > v1:
                down = max(down, v - v1)
                v = v1 + 0.018 + 0.012 * math.sin(u * 15)
            puff = 0.035 * min(1.0, min(u + 0.02, L + 0.02 - u) / 0.12) if down == 0 else 0.0
            e = amp * (math.sin(u * 9 + v * 4) * math.sin(v * 7 - u * 2) + 0.5 * math.sin(u * 23 + 3 * math.sin(v * 5)))
            return T(u, v, z + max(puff, 0.0) + (e if down == 0 else 0.0) - down)
        return at, W, H
    at, W, H = cover(0.72, D + 0.0, 0.505, 0.26, 0.006, True)
    sheet("fabric:" + linen, at, 70, 70, W, H)
    for i in range(3):                                    # эргүүлсэн захын эвхээс
        box("fabric:" + ("F7F4EE" if i == 2 else linen), -0.012, 0.6 + 0.02 * i, 0.5 + 0.022 * i, L + 0.012, 0.9 - 0.015 * i, 0.535 + 0.02 * i, T, 0.012)
    at, W, H = cover(D - 0.72, D - 0.18, 0.522, 0.3, 0.007, False, 0.016)
    sheet("fabric:" + acc, at, 60, 24, W, H)
    k = 2 if L > 1.2 else 1
    for i in range(k):
        c, q = L * (i + 0.5) / k, min(0.68, L / k - 0.08)
        soft("fabric:F7F4EE", T, (c, 0.2, 0.7), (q, 0.17, 0.44), 0, 0.35)
        soft("fabric:" + linen, T, (c, 0.34, 0.66), (q * 0.94, 0.16, 0.38), 0, 0.5)
    soft("fabric:" + acc, T, (L / 2, 0.48, 0.65), (0.46, 0.14, 0.3), 0, 0.5)


def wardrobe(T, L, D, w, whole=False):
    """Айлын хувцасны шүүгээ, h=2100 (зурагтай ижил): модон хүрээ, цайвар нүүр, нарийн босоо металл бариул, тал бүртээ нэг модон хаалга."""
    n, line = max(2, round(L / 0.5)), metal()
    box("plastic:1B1A19", 0.02, 0, 0, L - 0.02, D - 0.05, 0.08, T)
    for u in (0.0, L - 0.018):
        box(w, u, 0, 0.0, u + 0.018, D, 2.1, T, 0.001, along="z")
    box(w, 0.0, 0, 2.082, L, D, 2.1, T, 0.001, along="u")
    box("plastic:211F1E", 0.018, 0, 0.08, L - 0.018, D - 0.024, 2.082, T)
    a0, q = 0.02, (L - 0.04) / n
    for i in range(n):
        front(T, w if whole or i == (n - 1 if n % 2 else n // 2) and n > 2 else "satin:" + P["linen"], a0 + q * i, a0 + q * (i + 1), D - 0.002, 0.083, 2.08)
        h = a0 + q * (i + 1) - 0.045 if i % 2 == 0 else a0 + q * i + 0.045
        path(line, [(h, D - 0.002, 0.85), (h, D + 0.026, 0.85), (h, D + 0.026, 1.45), (h, D - 0.002, 1.45)], 0.006, T)


def tall_wardrobe(T, L, D, w, q, up=0.0, opened=False):
    """Таазанд тулсан хувцасны шүүгээ (jarvis_wardrobe.kit, зурагтай ижил хавтан, нүүр). opened: хаалга 84° нээлттэй, нэг шургуулга татаастай."""
    white, inner, line, d = "satin:" + P["linen"], "satin:EFE9DF", metal(), D - 0.02
    for u0, u1, v0, v1, z0, z1, role in q["panels"]:
        if role == "kick":
            box("plastic:1B1A19", u0, v0, z0, u1, v1, z1, T)
        elif role == "fill":
            box(white, u0, v0, z0, u1, v1, z1 + up, T, 0.001)
        elif role == "back":                                  # ханын өнгөлгөөтэй давхцахгүй
            box(w if opened else inner, u0, 0.008, z0, u1, 0.012, z1, T, 0, 1.0, "z")
        else:
            edge = role == "case" and u1 - u0 < 0.02 and (u0 < 0.001 or u1 > L - 0.001)      # гадна хажуу нь хаалгатай ижил
            box(white if edge else inner, u0, v0, z0, u1, v1, z1, T, 0.0008, 1.0, "z")
    pulled = next((i for i, s in enumerate(q["bays"]) if s["kind"] != "long"), 0)
    for (a, z0, b, z1, kind), h in zip(q["faces"], q["handles"]):
        n = next(i for i, s in enumerate(q["bays"]) if s["a"] - 0.001 <= a and b <= s["b"] + 0.001)
        s, out = q["bays"][n], 0.0
        if kind == "band":
            out = 0.32 if opened and n == pulled else 0.0
            M_ = lambda u, v, z, o=out: T(u, v + o, z)
            if out:                                           # шургуулганы хайрцаг, дотор нь эвхсэн хувцас
                for p in ((a + 0.03, 0.06, b - 0.03, 0.075), (a + 0.03, 0.06, a + 0.045, d), (b - 0.045, 0.06, b - 0.03, d)):
                    box(inner, p[0], p[1], z0 + 0.03, p[2], p[3], z1 - 0.045, M_, 0.0008)
                box(inner, a + 0.03, 0.06, z0 + 0.03, b - 0.03, d, z0 + 0.04, M_)
                k = max(1, int((b - a - 0.1) / 0.32))
                for i in range(k):
                    SHOP.fold(M_, a + (b - a) * (i + 0.5) / k, D - 0.2, z0 + 0.041, 3, 0.27, 0.24)
        elif opened:
            k = 1 if h[0] > (a + b) / 2 else -1               # бариул баруун талдаа бол нугас нь зүүн талд
            c0, ca, sa = a if k > 0 else b, math.cos(math.radians(84)), math.sin(math.radians(84))
            M_ = lambda u, v, z, c0=c0, k=k: T(c0 + (u - c0) * ca - k * sa * (v - D), D + k * (u - c0) * sa + ca * (v - D), z)
        else:
            M_ = T
        front(M_, w if kind == "band" else white, a, b, D, z0, z1, "u" if kind == "band" else "z")
        pts = [(h[0], D - 0.001, h[1]), (h[0], D + 0.026, h[1]), (h[2], D + 0.026, h[3]), (h[2], D - 0.001, h[3])]
        path(line, pts, 0.0055, M_)
    if not opened:
        return
    tones = rnd.sample(SHOP.CLOTH, 5)
    for s in q["bays"]:
        a, b, lo = s["a"] + 0.018, s["b"] - 0.018, q["band"] + 0.018
        led(T, a + 0.01, b - 0.01, d - 0.03, q["end"] - 0.019, 6.0, 3000)
        for u in (a + 0.003, b - 0.003):                      # хажуугийн босоо гэрэлт тууз
            box("glow:3000-5", u - 0.003, d - 0.03, lo + 0.02, u + 0.003, d - 0.022, q["end"] - 0.03, T)
        led(T, a + 0.01, b - 0.01, d - 0.03, q["base"] - 0.01, 3.0, 3000)
        below = lo
        for z in s["rails"]:
            lift = s["lift"] and abs(z - s["lift"]) < 0.001
            path(line, [(a + (0.03 if lift else 0), d / 2, z), (b - (0.03 if lift else 0), d / 2, z)], 0.0125, T)
            if lift:                                          # татдаг механизм: хоёр талын гар, голын татуурга
                for u, k in ((a, 1), (b, -1)):
                    box("steel", u, d / 2 - 0.05, z - 0.3, u + k * 0.028, d / 2 + 0.05, z - 0.14, T, 0.004)
                    path("steel", [(u + k * 0.03, d / 2, z - 0.22), (u + k * 0.03, d / 2, z)], 0.006, T)
                c = (a + b) / 2
                path("steel", [(c, d / 2, z), (c, d / 2 + 0.2, z - 0.06), (c, d / 2 + 0.2, z - 0.5)], 0.0045, T)
            SHOP.hang(T, a + 0.06, b - 0.06, d / 2, z, min(z - below - 0.1, 1.25 if s["kind"] == "long" else 0.8), tones, 0.5)
            below = z
        rows = [z + 0.018 for z in s["shelves"]]
        for z in rows:
            if s["rails"]:
                SHOP.bag(T, a + (b - a) * 0.3, d * 0.55, z, room=q["end"] - z - 0.06)
                SHOP.fold(T, a + (b - a) * 0.72, d * 0.55, z, 4, 0.27, 0.25)
        if s["kind"] == "shelf":
            for z in [lo] + rows:
                for i in range(max(1, int((b - a) / 0.36))):
                    SHOP.fold(T, a + 0.19 + 0.36 * i, d * 0.5, z, 5, 0.28, 0.25)
        for z in (q["kick"] + 0.018, (q["kick"] + q["base"]) / 2 + 0.018):
            k = max(1, int((b - a) / 0.27))
            for i in range(k):
                SHOP.shoes(T, a + (b - a) * (i + 0.5) / k, d - 0.2, z)


def shelf(T, L, D, w=None):
    w, n = w or wood(), max(1, round(L / 0.6))
    box("plastic:2A2A2A", 0.02, 0, 0, L - 0.02, D - 0.04, 0.1, T)
    cabinet(T, 0, L, 0, D, 0.1, 0.8, n, w)
    for u in [0.0] + [L * k / n - 0.009 for k in range(1, n)] + [L - 0.018]:
        box(w, u, 0, 0.8, u + 0.018, D, 2.0, T, 0.001, along="z")
    box(w, 0.018, 0, 0.8, L - 0.018, 0.008, 2.0, T, 0, 0.85, "z")
    for z in (0.8, 1.2, 1.6, 1.982):
        box(w, 0.0, 0.008, z, L, D, z + 0.018, T, 0.001, along="u")
    for z in (0.818, 1.218, 1.618):                       # хавтас, ном
        for k in range(n):
            u, end = L * k / n + 0.03, L * (k + 1) / n - 0.03
            stop = u + (end - u) * rnd.uniform(0.35, 0.85)
            books = M.parts("books")
            if books:
                if rnd.random() < 0.3:                    # зарим нүдэнд ном биш, ваар эсвэл ургамал
                    M.put(rnd.choice(("vase", "vase", "plant")), T, ((u + end) / 2, D * 0.5, z), (0, 1), fit=(0.2, D - 0.08, 0.3), i=rnd.randrange(9))
                    continue
                q = rnd.randrange(len(books))
                while True:
                    s = M.size(books[q % len(books)])
                    if s[0] > 0.08 or s[2] > 0.35:
                        q += 1
                        continue
                    if u + s[0] > stop:
                        break
                    M.put("books", T, (u + s[0] / 2, D - 0.05 - s[1] / 2 - rnd.uniform(0, 0.015), z), (0, 1), part=q)
                    u, q = u + s[0] + 0.001, q + 1
                if end - u > 0.17 and rnd.random() < 0.6:
                    M.put("vase", T, ((u + end) / 2 + 0.02, D * 0.5, z), (0, 1), fit=(end - u - 0.03, D - 0.08, 0.28), i=rnd.randrange(9))
                continue
            while u < stop - 0.05:
                t, hh = rnd.uniform(0.022, 0.055), rnd.uniform(0.2, 0.3)
                box("fabric:" + rnd.choice((P["fabric"], P["seat"], "CFC6B6", "E4DFD5", "A08E78")), u, 0.05, z, u + t, 0.05 + rnd.uniform(0.2, 0.26), z + hh, T, 0.002)
                u += t + 0.002


def sofa(T, L, D, seats=2):
    own = M.parts("sofa")
    if own and 0.8 < L / M.size(own[0])[0] < 1.25:        # үүнээс их сунгавал сангийн загвар гажна
        M.put("sofa", T, (L / 2, D / 2, 0), (0, 1), stretch=(L, D, M.size(own[0])[2]))
        return
    if own and 0.72 < M.size(own[0])[0] / L <= 0.8 and L > 2.0:      # арай богино бодит загвар: сунгахгүй, голд нь
        s = M.size(own[0])
        M.put("sofa", T, (L / 2, min(D, s[1]) / 2 + 0.02, 0), (0, 1))
        return
    couch(T, L, D, max(seats, round((L - 0.36) / 0.85)))


def couch(T, L, D, seats, h=0.8):
    """Буйдан, фотель: модон хөл, бүрээстэй их бие, гар, тусдаа суудал, түшлэгийн жийргэвч, оёдлын хөвөө."""
    f, w = uph(P["fabric"]), wood()
    a = 0.17 if L > 1.2 else 0.13
    for u in (0.09, L - 0.09):
        for v in (0.09, D - 0.09):
            q = 1 if u < L / 2 else -1
            tube(w, T(u, v, 0.14), T(u - 0.025 * q, v + (0.025 if v > D / 2 else -0.02), 0.0), 0.017, 14)
    F.pad(f, 0.01, 0.01, 0.13, L - 0.01, D - 0.02, 0.29, T, 0.02, 0.002)
    F.pad(f, 0.02, 0.0, 0.14, L - 0.02, 0.17, h - 0.03, lambda u, v, z: T(u, v - 0.05 * max(0.0, z - 0.3) + 0.025, z), 0.045, 0.006, welt=("v0",))
    for u in (0, L - a):
        F.pad(f, u, 0.0, 0.135, u + a, D, 0.6, T, 0.045, 0.007, 0.002, welt=("v1",))
    if not F.ready():
        q = (L - 2 * a) / seats
        for k in range(seats):
            F.pad(f, a + q * k + 0.003, 0.17, 0.28, a + q * (k + 1) - 0.003, D + 0.005, 0.44, T, 0.04, 0.015)
            F.pad(f, a + q * k + 0.006, 0.17, 0.43, a + q * (k + 1) - 0.006, 0.33, h + 0.02, T, 0.05, 0.02)
        return
    q = (L - 2 * a) / seats
    for k in range(seats):
        c = a + q * (k + 0.5)
        s = F.size("seat" + str(k % 2))
        dv = D + 0.01 - 0.15
        F.goods("seat" + str(k % 2), T, f, ((q + 0.004) / s[0], dv / s[1], 0.175 / s[2]), lambda x, y, z, c=c: (c + x, 0.15 + dv / 2 + y, 0.28 + z), 0.0032, flip=rnd.random() < 0.5)
        n = "back" + str((k + 1) % 2)
        s = F.size(n)
        t, b = 0.2, h + 0.05 - 0.435                      # түшлэгийн жийргэвч: босгож, хойш налуулна
        ca, sa = math.cos(t), math.sin(t)
        F.goods(n, T, f, ((q - 0.006) / s[0], b / s[1], 0.165 / s[2]), lambda x, y, z, c=c, b=b: (c + x, 0.25 + z * ca - (y + b / 2) * sa, 0.435 + (y + b / 2) * ca + z * sa), 0.0032, flip=rnd.random() < 0.5)


def appliance(it, T, L, D):
    """Кофе шоп, рестораны төхөөрөмж."""
    k = it["name"]
    z, H = it["z"]
    st, bl = "steel", "plastic:141416"
    if k in ("barsink", "handsink"):
        h = 0.9
        if k == "handsink":
            box("ceramic", 0, 0, 0.75, L, D, 0.9, T, 0.03)
            cyl("metal:3A3B3C", (L / 2, D / 2 + 0.03), 0.1, 0.9, 0.901, T)
            cyl("ceramic", (L / 2, 0.1), 0.06, 0.2, 0.75, T)
        else:
            sink(T, L / 2, D / 2, L - 0.1, D - 0.1, h)
        faucet(T, L / 2, 0.05, h)
        return
    if k == "espresso":
        box(st, 0, 0.02, z + 0.06, L, D * 0.72, z + 0.42, T, 0.02)
        box(st, 0, 0.02, z + 0.36, L, D, z + 0.44, T, 0.015)
        box(bl, 0.02, D * 0.72, z + 0.03, L - 0.02, D, z + 0.08, T, 0.006)
        for u in (0.06, L - 0.06):
            for v in (0.08, D - 0.08):
                cyl(st, (u, v), 0.018, z, z + 0.07, T, 14)
        for u in (0.3, 0.7):
            cyl(st, (L * u, D - 0.09), 0.036, z + 0.27, z + 0.36, T, 24)
            path(bl, [(L * u, D - 0.09, z + 0.265), (L * u, D + 0.07, z + 0.25)], 0.013, T)
        for i in range(5):
            for j in range(2):
                turned("ceramic", [(0.022, z + 0.44), (0.035, z + 0.475), (0.038, z + 0.5)], (0.1 + i * (L - 0.2) / 4, 0.14 + 0.14 * j), T, 20, cap=False)
        return
    if k == "grinder":
        box(bl, 0.03, 0.06, z, L - 0.03, D - 0.08, z + 0.33, T, 0.02)
        turned("glass", [(0.05, z + 0.33), (0.085, z + 0.4), (0.085, z + 0.53)], (L / 2, D / 2), T, 28)
        cyl("wood:3A2417", (L / 2, D / 2), 0.07, z + 0.36, z + 0.45, T, 28)
        return
    if k == "waterheater":
        cyl(st, (L / 2, D / 2), 0.105, z, z + 0.46, T, 36)
        return
    if k == "blender":
        cyl(bl, (L / 2, D / 2), 0.08, z, z + 0.18, T, 28)
        cyl("glass", (L / 2, D / 2), 0.055, z + 0.18, z + 0.4, T, 28, 0.075)
        cyl(bl, (L / 2, D / 2), 0.076, z + 0.4, z + 0.43, T, 28)
        return
    if k == "pos":
        z = 0.862
        box(bl, 0.08, 0.1, z, L - 0.08, 0.28, z + 0.012, T, 0.004)
        path(bl, [(L / 2, 0.2, z), (L / 2, 0.22, z + 0.2)], 0.014, T)
        lean = lambda u, v, q: T(u, v + (q - z - 0.2) * 0.25, q)
        box(bl, 0.04, 0.2, z + 0.12, L - 0.04, 0.215, z + 0.36, lean, 0.004)
        screen(lean, L / 2, 0.1988, z + 0.24, L - 0.1, 0.22, -1, "pos")
        return
    if k == "showcase":                                   # амттаны хөргөлттэй тавиур
        box(wood(), 0, 0, 0, L, D, 0.42, T, 0.002)
        for q in (0.42, 0.75, 1.02):
            box(st if q < 0.5 else "glass", 0.01, 0.03, q, L - 0.01, D - 0.05, q + 0.012, T)
        for a in ((0, 0, L, 0.02), (0, D - 0.012, L, D), (0, 0, 0.012, D), (L - 0.012, 0, L, D)):
            box("glass", a[0], a[1], 0.42, a[2], a[3], 1.27, T)
        box(st, 0, 0, 1.27, L, D, 1.3, T, 0.003)
        box("glow:3000-6", 0.05, D - 0.1, 1.264, L - 0.05, D - 0.08, 1.269, T)
        x, y, _ = T(L / 2, D * 0.6, 0)
        lamp("AREA", (x, y, 1.255), 2.4, 3000, shape="DISK", size=0.4)
        if M.ready("cakes"):
            for i, q in enumerate((0.434, 0.764, 1.034)):
                step = (0.13, 0.27, 0.27)[i] if i else 0.13
                for j in range(int((L - 0.16) / step)):
                    M.put("cakes", T, (0.08 + step * (j + 0.5), D * 0.5, q), (0.2, 1) if i else (1, 0.15), fit=(0.24, 0.24, None), i=i)
            return
        for q in (0.436, 0.764, 1.034):
            for i in range(int((L - 0.2) / 0.15)):
                u, c = 0.14 + 0.15 * i, rnd.choice(("5A3520", "D9A066", "EBDCC0", "B5533C"))
                turned("plaster:" + c, [(0.045, q), (0.048, q + 0.05), (0.03, q + 0.075), (0.002, q + 0.08)], (u, D * 0.6 + 0.04 * (i % 2)), T, 20)
        return
    if k == "hood":
        box(st, 0, 0, 2.0, L, D, 2.2, T, 0.004)
        box(st, 0.15, 0, 2.2, L - 0.15, D - 0.3, S["ceil"], T, 0.004)
        return
    if k == "microwave":
        box(st, 0, 0.02, z, L, D, z + 0.3, T, 0.006)
        box(bl, 0.03, D, z + 0.03, L * 0.72, D + 0.006, z + 0.27, T, 0.003)
        return
    if k == "sink3":
        box(st, 0, 0, 0.8, L, D, 0.85, T, 0.004)
        box(st, 0, 0, 0.85, L, 0.02, 1.0, T, 0.002)
        for i in range(3):
            c = L * (i + 0.5) / 3
            sink(T, c, D / 2 + 0.03, L / 3 - 0.1, D - 0.22, 0.85)
            box(st, c - L / 6 + 0.05, 0.12, 0.5, c + L / 6 - 0.05, D - 0.06, 0.8, T, 0.01)
            faucet(T, c, 0.06, 0.85)
        for u in (0.04, L - 0.04):
            for v in (0.05, D - 0.05):
                cyl(st, (u, v), 0.02, 0, 0.8, T, 14)
        return
    if k.startswith("worktable"):
        box(st, 0, 0, 0.86, L, D, 0.9, T, 0.004)
        box(st, 0.03, 0.03, 0.25, L - 0.03, D - 0.03, 0.27, T, 0.003)
        for u in (0.04, L - 0.04):
            for v in (0.05, D - 0.05):
                cyl(st, (u, v), 0.02, 0, 0.86, T, 14)
        return
    box(bl, 0.02, 0.02, z, L - 0.02, D - 0.03, z + 0.1, T)
    box(st, 0, 0, z + 0.1, L, D - 0.02, z + H, T, 0.004)
    n = 2 if k == "fridge2" else 2 if k == "ucfridge" else 1
    for i in range(n):
        a, b = L * i / n + 0.004, L * (i + 1) / n - 0.004
        box(st, a, D - 0.02, z + 0.11, b, D, z + H - 0.01, T, 0.004)
        if k in ("oven", "combi", "dishwasher"):
            box(bl, a + 0.08, D, z + H * 0.35, b - 0.08, D + 0.004, z + H * 0.8, T, 0.003)
        h = (b - 0.05) if i == 0 else (a + 0.05)
        path(st, [(h, D, z + H * 0.42), (h, D + 0.035, z + H * 0.42), (h, D + 0.035, z + H * 0.7), (h, D, z + H * 0.7)], 0.008, T)
    if k == "range":
        box(bl, 0.02, 0.04, z + H, L - 0.02, D - 0.05, z + H + 0.006, T)
    if k == "fryer":
        box("metal:3A3B3C", 0.06, 0.1, z + H, L - 0.06, D - 0.14, z + H + 0.004, T)


def front_bar(it, room):
    """Барын урд тавцан: зочны тал модон, тавцан чулуун. Касс (намхан хэсэг), амттаны тавиурын хэсгийг орхино."""
    s, b = room["bar_side"], it["box"]
    T = frame(s, b)
    L, D = it["L"], it["D"]
    loc = lambda q: sorted({"back": (b[2] - q[0], b[2] - q[2]), "front": (q[0] - b[0], q[2] - b[0]), "left": (q[1] - b[1], q[3] - b[1]),
                            "right": (b[3] - q[1], b[3] - q[3])}[s])
    show = [loc(i["box"]) for i in S["items"] if i["name"] == "showcase" and i["room"] == room["idx"]]
    pos = [loc(i["box"]) for i in S["items"] if i["name"] == "pos" and i["room"] == room["idx"]]
    low = (0.0, 0.92) if not pos or sum(pos[0]) / 2 < L / 2 else (L - 0.92, L)
    for a, _, e, _ in minus((0, 0, L, 1), [(p, 0, q, 1) for p, q in show]):
        for p, _, q, _ in minus((a, 0, e, 1), [(low[0], 0, low[1], 1)]) + [(max(a, low[0]), 0, min(e, low[1]), 1)]:
            if q - p < 0.03:
                continue
            is_low = low[0] - 0.01 <= p and q <= low[1] + 0.01
            h = 0.86 if is_low else 1.1
            box("steel", p, 0.04, 0, q, D - 0.04, 0.1, T)
            box("plastic:2A2724", p, 0.0, 0.1, q, D - 0.03, (h if is_low else 0.9) - 0.03, T)
            n = max(1, round((q - p) / 0.08))             # босоо рейктэй модон нүүр
            for k in range(n):
                u = p + (q - p) * k / n
                box(wood(), u + 0.002, D - 0.03, 0.1, u + (q - p) / n - 0.002, D - 0.004, h - 0.03, T, 0.003, rnd.uniform(0.88, 1.08), "z")
            box(top(), p, 0.0, (h if is_low else 0.9) - 0.03, q, D - (0.0 if is_low else 0.3), h if is_low else 0.9, T, 0.003)
            if not is_low:
                box(wood(), p, D - 0.3, 0.9, q, D - 0.28, 1.07, T, 0, along="u")
                box(top(), p, D - 0.3, 1.07, q, D + 0.04, 1.1, T, 0.003)


def item(it, room):
    k, b, L, D = it["name"], it["box"], it["L"], it["D"]
    T = frame(it["side"], b)
    V = lambda u, v, z: T(u, v + it.get("back", 0.0), z)      # дэлгэц: ханын загварын гадаргуу дээр
    m, w = metal(), it.get("skin") or wood()               # skin: дэлгүүрээс сонгосон тавилгын хавтан
    if k == "frontbar":
        return front_bar(it, room)
    if k in ("cafetable",):
        return None                                       # things-д table4-өөр орсон
    if SHOP.item(it, room, T, L, D):                  # дэлгүүр, салон, спа
        return None
    if it["z"]:
        return appliance(it, T, L, D)
    if k == "backbar":
        n = max(1, round(L / 0.6))
        box("steel", 0, 0.02, 0, L, D - 0.05, 0.1, T)
        under = []
        for i in S["items"]:
            if i["name"] in ("ucfridge", "icemaker", "glasswasher") and i["room"] == it["room"]:
                q = i["box"]
                if q[0] >= b[0] - 0.05 and q[2] <= b[2] + 0.05 and q[1] >= b[1] - 0.05 and q[3] <= b[3] + 0.05:
                    under.append((q[1] - b[1], q[3] - b[1]) if it["side"] == "left" else (b[3] - q[3], b[3] - q[1]) if it["side"] == "right" else
                                 (q[0] - b[0], q[2] - b[0]) if it["side"] == "front" else (b[2] - q[2], b[2] - q[0]))
        for a, _, e, _ in minus((0, 0, L, 1), [(p, 0, q, 1) for p, q in under]):
            if e - a > 0.08:
                cabinet(T, a, e, 0, D - 0.02, 0.1, 0.87, max(1, round((e - a) / 0.6)), w)
        box(top(), 0, 0, 0.87, L, D, 0.9, T, 0.003)
        for z in (1.5, 1.9):
            box(w, 0.05, 0.0, z, L - 0.05, 0.26, z + 0.04, T, 0.003, along="u")
            u = 0.14
            while u < L - 0.16:
                kind = rnd.random()
                if kind < 0.55 and M.put("mug", T, (u, 0.13, z + 0.04), (rnd.uniform(-1, 1), 1), k=0.8, i=0):
                    u += rnd.uniform(0.11, 0.16)
                    continue
                if kind >= 0.8 and M.put("bottles", T, (u, 0.13, z + 0.04), (0, 1), part=rnd.randrange(4), k=0.95):
                    u += rnd.uniform(0.09, 0.12)
                    continue
                if kind < 0.55:
                    turned("ceramic", [(0.024, z + 0.04), (0.038, z + 0.08), (0.04, z + 0.115)], (u, 0.13), T, 22, cap=False)
                elif kind < 0.8:
                    cyl("glass", (u, 0.13), 0.045, z + 0.04, z + 0.2, T, 22)
                    cyl("wood:3A2417", (u, 0.13), 0.041, z + 0.042, z + 0.15, T, 22)
                else:
                    turned("plastic:2E3A34", [(0.034, z + 0.04), (0.034, z + 0.2), (0.013, z + 0.25), (0.013, z + 0.3)], (u, 0.13), T, 22)
                u += rnd.uniform(0.1, 0.17)
    elif k == "banquette":
        f = "leather:" + P["seat"]
        box("plastic:1C1A18", 0.02, 0.03, 0, L - 0.02, D - 0.08, 0.1, T)
        box(w, 0, 0.0, 0.1, L, D - 0.03, 0.33, T, 0.002, along="u")
        n = max(1, round(L / 0.7))
        box(w, 0, 0.0, 0.33, L, 0.03, 1.12, T, 0.002, along="u")
        for i in range(n):
            a, e = L * i / n + 0.003, L * (i + 1) / n - 0.003
            F.pad(f, a, 0.09, 0.33, e, D, 0.45, T, 0.03, 0.016, 0.003, welt=("z1",))
            ribs = max(2, round((e - a) / 0.14))          # босоо зүймэл түшлэг
            for r in range(ribs):
                F.pad(f, a + (e - a) * r / ribs, 0.03, 0.455, a + (e - a) * (r + 1) / ribs, 0.105, 1.1, T, 0.03, 0.014)
    elif k == "highbar":
        box(w, 0, 0, 1.01, L, D, 1.05, T, 0.004, along="u")
        n = max(1, math.ceil(L / 1.5))
        for i in range(n + 1):
            u = min(max(L * i / n, 0.04), L - 0.04)
            box(m, u - 0.02, 0.05, 0, u + 0.02, D - 0.06, 0.03, T)
            box(m, u - 0.02, D - 0.1, 0, u + 0.02, D - 0.06, 1.01, T, 0.002)
            box(m, u - 0.02, 0.05, 0, u + 0.02, 0.09, 1.01, T, 0.002)
    elif k == "vestibule":
        h = min(2.4, S["ceil"])
        d0, d1 = L / 2 - 0.5, L / 2 + 0.5
        for u in (0.0, L):
            box("glass", u - 0.005 + (0.03 if u == 0 else -0.03), 0, 0.06, u + 0.005 + (0.03 if u == 0 else -0.03), D, h - 0.05, T)
        for a, e in ((0, d0), (d1, L), (d0 + 0.05, d1 - 0.05)):
            box("glass", a, D - 0.035, 0.06, e, D - 0.025, h - 0.05, T)
        for u in (0.03, d0, d1, L - 0.03):
            box(m, u - 0.025, D - 0.06, 0, u + 0.025, D, h, T, 0.002)
        for u in (0.03, L - 0.03):
            box(m, u - 0.025, 0, h - 0.05, u + 0.025, D, h, T)
            box(m, u - 0.025, 0, 0, u + 0.025, D, 0.06, T)
        for a, e, z0, z1 in ((0, L, h - 0.05, h), (0, d0, 0, 0.06), (d1, L, 0, 0.06), (d0, d1, 2.1, 2.15)):
            box(m, a, D - 0.06, z0, e, D, z1, T)
        path("steel", [(d1 - 0.12, D, 0.85), (d1 - 0.12, D + 0.05, 0.85), (d1 - 0.12, D + 0.05, 1.35), (d1 - 0.12, D, 1.35)], 0.011, T)
    elif k == "screen":
        h = L * 0.57 / 2
        box("plastic:101012", 0, 0.03, 1.4 - h, L, 0.075, 1.4 + h, V, 0.004)
        screen(V, L / 2, 0.0762, 1.4, L - 0.024, 2 * h - 0.024, 1, "menu" if S["purpose"] in ("cafe", "restaurant") else "chart")
    elif k == "front_desk":
        lo = L - 0.92 if L >= 1.6 else L
        n = max(1, round(lo / 0.5))
        box("plastic:2A2A2A", 0.04, 0.95, 0, L - 0.04, D - 0.05, 0.1, T)
        for i in range(n):
            box(wood2(), lo * i / n + 0.002, D - 0.02, 0.1, lo * (i + 1) / n - 0.002, D, 1.062, T, 0.002, rnd.uniform(0.93, 1.05), "z")
        for u in (0, lo - 0.018):
            box(w, u, 0.9, 0.0, u + 0.018, D - 0.02, 1.062, T, 0.001, along="z")
        box(top(), 0, D - 0.3, 1.062, lo, D + 0.04, 1.1, T, 0.004)
        box(w, 0, D - 0.3, 0.75, lo, D - 0.282, 1.062, T, 0, along="u")
        box(w, 0, 0.9, 0.712, lo, D - 0.02, 0.75, T, 0.003, along="u")
        if lo < L:
            box(w, lo, D - 0.02, 0.1, L, D, 0.822, T, 0.002, along="u")
            box(w, L - 0.018, 0.9, 0, L, D - 0.02, 0.822, T, 0.001, along="z")
            box(top(), lo, 0.9, 0.822, L, D + 0.04, 0.86, T, 0.004)
        c = lo / 2
        monitor(T, c, 1.14, 0.75, "table", 0.54)
        keyboard(T, c, 0.98, 0.75, 1)
        if S.get("dress"):
            M.put("vase", T, (0.2, D - 0.13, 1.1), (0, 1), fit=(0.2, 0.2, 0.32), grow=True)
            M.put("plant", T, (lo - 0.2, D - 0.13, 1.1), (0, 1))
        x, y, _ = T(L / 2, 0.55, 0)
        q = T(L / 2, 1.0, 0)
        office_chair(facing(x, y, math.atan2(q[1] - y, q[0] - x)))
    elif k in ("boss_set", "desk"):
        v0, v1 = (0.9, 1.7) if k == "boss_set" else (0, D)
        box(w, 0, v0, 0.71, L, v1, 0.75, T, 0.004, along="u")
        for u in (0.04, L - 0.08):
            box(m if k == "desk" else w, u, v0 + 0.05, 0, u + 0.04, v1 - 0.05, 0.71, T, 0.002, along="v")
        if k == "boss_set":
            box(w, 0.08, v1 - 0.14, 0.3, L - 0.08, v1 - 0.12, 0.71, T, 0.001, along="u")
            laptop(T, L / 2, 1.22, 0.75, -1, "chart")
            if S.get("dress"):
                M.put("tlamp", T, (0.24, v1 - 0.32, 0.75), (0.8, -1))
                M.put("mug", T, (L / 2 + 0.3, 1.18, 0.75), (1, 0.3), k=0.85)
                M.put("plant", T, (L - 0.2, v1 - 0.2, 0.75), (0, -1))
                notebook(T, L / 2 - 0.36, 1.16, 0.75, -1)
        else:
            monitor(T, L / 2, 0.2, 0.75, "design", 0.61, 1)
            keyboard(T, L / 2, D - 0.24, 0.75, 1, 1)
            if S.get("dress"):
                M.put("tlamp", T, (0.2, 0.2, 0.75), (0.7, 1), k=0.85)
                M.put("mug", T, (L / 2 + 0.38, D - 0.26, 0.75), (1, 0.3), k=0.85)
                M.put("plant", T, (L - 0.16, 0.16, 0.75), (0, 1))
        face = lambda u, v, d: (lambda p, q: facing(p[0], p[1], math.atan2(q[1] - p[1], q[0] - p[0])))(T(u, v, 0), T(u, v + d, 0))
        if k == "boss_set":
            office_chair(face(L / 2, 0.55, 1), "boss" if M.ready("boss") else "chair")
            side_chair(face(L / 2 - 0.4, 2.025, -1))
            side_chair(face(L / 2 + 0.4, 2.025, -1))
        else:
            office_chair(face(L / 2, D + 0.35, -1))
    elif k == "kitchen" and room.get("kit"):
        home_kitchen(it, T, L, D, room["kit"])
    elif k in ("counter", "kitchen"):
        kitchen(it, T, L, D, k == "kitchen")
    elif k == "island":
        island(T, L, room.get("kit"), D)
    elif k == "fridge" and it.get("built") and room.get("kit"):
        built_fridge(T, L, D, it["built"], room["kit"])
    elif k == "fridge":
        box("steel", 0, 0, 0.03, L, D - 0.05, 1.85, T, 0.006)
        for a, e in ((0.05, 1.195), (1.205, 1.845)):
            box("steel", 0.003, D - 0.048, a, L - 0.003, D, e, T, 0.008)
        path(m, [(0.05, D, 0.8), (0.05, D + 0.035, 0.8), (0.05, D + 0.035, 1.15), (0.05, D, 1.15)], 0.009, T)
    elif k == "shelf":
        shelf(T, L, D, w)
    elif k == "pantry":
        pantry(T, L, D, it, room)
    elif k == "rack":
        box("plastic:141416", 0, 0, 0, L, D, 2.0, T, 0.004)
        for i in range(9):
            box("plastic:26282B", 0.05, D, 0.15 + 0.2 * i, L - 0.05, D + 0.006, 0.31 + 0.2 * i, T, 0.002)
    elif k == "wardrobe":
        if it.get("closet") and "linen" in P:
            tall_wardrobe(T, L, D, w, it["closet"], it.get("up") or 0.0, bool(it.get("open")))
        elif "linen" in P:
            wardrobe(T, L, D, w, bool(it.get("skin")))
        else:
            cabinet(T, 0, L, 0, D, 0.08, 2.1, max(2, round(L / 0.5)), w)
            box("plastic:2A2A2A", 0.02, 0, 0, L - 0.02, D - 0.05, 0.08, T)
    elif k == "couch":
        sofa(T, L, D)
    elif k == "sofa_set":
        deep = D - 1.0 if D > 1.7 else 0.9                 # буйдангийн гүн: багцынхаас намхан ширээний зайг хассан
        sofa(T, L, deep, 3)
        if S.get("dress") and "accent" in P:
            edge = 0.0
            for u, c, a, q in ((0.36, P["accent"], 0.2, 0.46), (0.68, P["linen"], -0.12, 0.42), (L - 0.38, P["accent"], -0.2, 0.46)):
                u, v, z = nest(u, L, deep, q)
                if c == P["linen"]:                       # урд талын дэр ард нь байгаагаа нэвтлэхгүй, бага зэрэг халхална
                    u, v = max(u, edge + 0.34), v + 0.15
                edge = u
                cushion(T, u, v, z, q, c, a)
        if S.get("dress") and not (room or {}).get("carpet"):
            M.put("rug", T, (L / 2, 1.5, 0), (0, 1), fit=(max(L, 2.4), 2.2, None))
        if S.get("modern"):                               # хоёр дугуй ширээ: байр, хэмжээ нь планыхтай ижил (jarvis_modern.tables)
            low = w if S.get("calm") != "plain" else "plaster:" + tone_of(P["plaster"], 0.92)      # том ширээ нь цутгамал чулуу шиг, жижиг нь гантиган тавцантай
            leg = w if S.get("calm") != "plain" else "powder:33302C"
            for u, v, r, z, q in ((L / 2 - 0.17, deep + 0.7, 0.3, 0.38, low), (L / 2 + 0.33, deep + 0.78, 0.2, 0.47, "stone:" + P["top"] if "top" in P else w)):
                turned(q, [(0.001, z - 0.035), (r - 0.012, z - 0.035), (r, z - 0.024), (r, z - 0.008), (r - 0.008, z), (0.001, z)], (u, v), T, 72)
                turned(low if q == low else leg, [(r * 0.62, 0), (r * 0.5, z * 0.5), (r * 0.62, z - 0.035)], (u, v), T, 56)
            if S.get("dress"):                            # хоёр ном, ваар; нөгөө дээр нь аяга
                notebook(T, L / 2 - 0.08, deep + 0.68, 0.38, 1)
                M.put("vase", T, (L / 2 - 0.3, deep + 0.72, 0.38), (0, 1), fit=(0.15, 0.15, 0.24), i=1)
                turned("ceramic", [(0.02, 0.47), (0.03, 0.472), (0.062, 0.51), (0.066, 0.53), (0.06, 0.53), (0.028, 0.48), (0.001, 0.478)], (L / 2 + 0.33, deep + 0.78), T, 40)
            return None
        low = M.put("table", T, (L / 2, 1.6, 0), (0, 1), fit=(1.3, 0.75, None))
        if low:
            if S.get("dress"):
                z = M.top("table", 0, low[0], -0.15, -0.02)      # жижигрүүлсэн ширээний жинхэнэ гадаргуу
                M.put("vase", T, (L / 2 - 0.15, 1.62, z), (0, 1), fit=(0.18, 0.18, 0.26), i=1)
                notebook(T, L / 2 + 0.2, 1.58, z, 1)
            return None
        box(w, L / 2 - 0.6, 1.3, 0.38, L / 2 + 0.6, 1.9, 0.41, T, 0.006, along="u")
        for u in (L / 2 - 0.52, L / 2 + 0.52):
            for v in (1.38, 1.82):
                path(m, [(u, v, 0.38), (u, v, 0)], 0.012, T)
    elif k == "tv" and next((q for q in room["walls"] if q["side"] == it["side"] and (q.get("design") or {}).get("cab")), None):
        tv_set(it, room, next(q for q in room["walls"] if q["side"] == it["side"] and (q.get("design") or {}).get("cab")))
    elif k == "tv":
        cabinet(T, 0, L, 0, D, 0.08, 0.45, max(2, round(L / 0.6)), w, False)
        box("plastic:101012", L * 0.15, 0.02, 0.8, L * 0.85, 0.06, 1.5, V, 0.004)
        screen(V, L / 2, 0.0612, 1.15, L * 0.7 - 0.02, 0.68, 1, "design")
    elif k == "round_table":
        c = L / 2
        cyl(w, (c, c), 0.4, 0.72, 0.75, T, 64)
        cyl(m, (c, c), 0.03, 0.016, 0.72, T)
        cyl(m, (c, c), 0.23, 0, 0.016, T, 40)
        if S.get("dress"):
            M.put("vase", T, (c, c, 0.75), (0, 1), fit=(0.2, 0.2, 0.3))
        o = T(c, c, 0)
        for u, v in ((c, 0.225), (c, L - 0.225), (0.225, c), (L - 0.225, c)):
            x, y, _ = T(u, v, 0)
            side_chair(facing(x, y, math.atan2(o[1] - y, o[0] - x)))
    elif k == "dining":
        if S.get("modern"):                               # зууван тавцан, хоёр өргөн хөл
            prism(w, outline(0.45, 0.55, L - 0.45, D - 0.55, 0.4 if abs(L - 2.4) + abs(D - 1.9) < 0.01 else 0.06, 28), 0.715, 0.75, T)
            for u in (0.95, L - 0.95):
                turned(w, [(0.2, 0), (0.13, 0.36), (0.2, 0.715)], (u, D / 2), T, 56)
        else:
            box(w, 0.45, 0.55, 0.72, L - 0.45, D - 0.55, 0.75, T, 0.006, along="u")
        for u in () if S.get("modern") else (0.52, L - 0.52):
            for v in (0.62, D - 0.62):
                box(w, u - 0.03, v - 0.03, 0, u + 0.03, v + 0.03, 0.72, T, 0.003, along="z")
        if S.get("dress"):
            if "linen" in P:
                sheet("fabric:" + P["linen"], lambda a, b: T(L / 2 - 0.2 + 0.4 * a, 0.5 + (D - 1.0) * b, 0.7515 - 0.14 * max(0.0, abs(b - 0.5) - 0.5 + 0.05 / (D - 1.0)) * (D - 1.0) / 0.05), 8, 24, 0.4, D - 1.0)
                fruit(T, L / 2 + 0.42, D / 2, 0.75)
            for i, q in enumerate((-0.16, 0.12)):
                M.put("vase", T, (L / 2 + q, D / 2, 0.75), (0, 1), fit=(0.2, 0.2, 0.32), i=i)
        for i in range(3):
            u = 0.45 + (L - 0.9) * (i + 0.5) / 3
            for v, q in ((0.27, D / 2), (D - 0.27, D / 2)):
                x, y, _ = T(u, v, 0)
                e = T(u, q, 0)
                side_chair(facing(x, y, math.atan2(e[1] - y, e[0] - x)))
    elif k == "bed":
        bed(T, L, D, room)
    elif k == "toilet":
        c = L / 2
        box("ceramic", c - 0.19, 0, 0.38, c + 0.19, 0.17, 0.8, T, 0.02)
        oval = lambda u, v, z: T(c + u * 0.18, 0.42 + v * 0.25, z)
        turned("ceramic", [(0.55, 0.0), (0.5, 0.15), (0.75, 0.3), (1.0, 0.38), (1.0, 0.4)], (0, 0), oval, 40)
        turned("plastic:F4F3F0", [(1.03, 0.4), (1.03, 0.425), (0.9, 0.435)], (0, 0), oval, 40)
        box("ceramic", c - 0.12, 0.1, 0, c + 0.12, 0.35, 0.36, T, 0.03)
    elif k == "basin":
        box("ceramic", 0, 0, 0.7, L, D, 0.85, T, 0.025)
        oval = lambda u, v, z: T(L / 2 + u * L * 0.36, D / 2 + 0.02 + v * L * 0.23, z)
        cyl("plastic:BDBDBB", (0, 0), 1.0, 0.8505, 0.852, oval, 40)
        cyl("ceramic", (L / 2, D * 0.4), 0.07, 0, 0.7, T, 28)
        faucet(T, L / 2, 0.05, 0.85, 0.01)
        if not any(p < L and q > 0 for p, q in windows_on(it)):
            box("mirror", 0, 0.012, 1.05, L, 0.018, 1.85, T)
    elif k == "stall":
        n = max(1, int(L / 0.95 + 0.01))
        pn = "plastic:C9CCCB"
        for i in range(n + 1):
            u = min(max(L * i / n, 0.01), L - 0.01)
            box(pn, u - 0.01, 0, 0.15, u + 0.01, D, 2.0, T, 0.001)
        for i in range(n):
            a, e = L * i / n, L * (i + 1) / n
            box(pn, a, D - 0.02, 0.15, a + 0.14, D, 2.0, T)
            box(pn, e - 0.14, D - 0.02, 0.15, e, D, 2.0, T)
            box(w, a + 0.143, D - 0.02, 0.15, e - 0.143, D, 1.95, T, 0.001, along="z")
            cyl("steel", (0, 0), 0.02, 0, 0.03, lambda x, y, z, e=e: T(e - 0.22 + x, D + z, 1.0 + y), 20)
    elif k == "shower":
        box("ceramic", 0, 0, 0, L, D, 0.1, T, 0.01)
        box("glass", 0, D - 0.008, 0.1, L, D, 2.0, T)
        box("glass", L - 0.008, 0, 0.1, L, D, 2.0, T)
        path("steel", [(L / 2, 0.03, 1.0), (L / 2, 0.03, 2.05), (L / 2, 0.3, 2.05)], 0.012, T)
        cyl("steel", (L / 2, 0.3), 0.1, 2.02, 2.04, T)
    elif k == "bath":
        box("ceramic", 0, 0, 0, L, 0.07, 0.58, T, 0.02)
        box("ceramic", 0, D - 0.07, 0, L, D, 0.58, T, 0.02)
        box("ceramic", 0, 0, 0, 0.07, D, 0.58, T, 0.02)
        box("ceramic", L - 0.07, 0, 0, L, D, 0.58, T, 0.02)
        box("ceramic", 0.05, 0.05, 0.1, L - 0.05, D - 0.05, 0.16, T)
        faucet(T, L - 0.2, 0.06, 0.58)
    elif k == "nightstand":
        cabinet(T, 0, L, 0, D, 0.08, 0.5, 1, w)
        if S.get("dress") and "linen" in P:
            table_lamp(T, L / 2, D * 0.45, 0.5, room.get("kelvin") or 2700, room)
    elif k == "bench":
        box(w, 0, 0, 0.42, L, D, 0.46, T, 0.004, along="u")
        box(w, 0.02, 0.02, 0.18, L - 0.02, D - 0.02, 0.2, T, 0.002, along="u")
        for u in (0, L - 0.03):
            box(w, u, 0, 0, u + 0.03, D, 0.42, T, 0.002, along="z")
    elif k == "armchair" and M.parts("lounge"):           # сангийн фотель, өрөөний төв рүү бага зэрэг эргэсэн
        o, e = T(L / 2, 0, 0), T(L / 2 + 0.5, 0, 0)
        q = [(room["rect"][0] + room["rect"][2]) / 2, (room["rect"][1] + room["rect"][3]) / 2]
        right = (q[0] - o[0]) * (e[0] - o[0]) + (q[1] - o[1]) * (e[1] - o[1]) > 0
        M.put("lounge", T, (L / 2, D / 2 + 0.06, 0), (0.45 if right else -0.45, 1), fit=(L + 0.04, D + 0.1, None))
    elif k == "armchair":
        couch(T, L, D, 1, 0.8)
    elif k == "washer":
        box("plastic:F1F1EF", 0, 0, 0, L, D - 0.02, 0.85, T, 0.01)
        cyl("plastic:2C2E31", (L / 2, 0.42), 0.19, D - 0.02, D, lambda x, y, z: T(x, z, y), 36)
        box("plastic:2C2E31", L * 0.6, D - 0.02, 0.74, L - 0.05, D - 0.015, 0.8, T)
    elif k == "boiler":
        box("plastic:E4E4E1", 0, 0, 0, L, D, 1.4, T, 0.012)
        box("plastic:2C2E31", L * 0.25, D, 0.95, L * 0.75, D + 0.006, 1.2, T, 0.002)
        cyl("steel", (L / 2, 0.12), 0.06, 1.4, S["ceil"], T, 24)
    elif k == "tank":
        cyl("plastic:EDEDEA", (L / 2, D / 2), min(L, D) / 2 - 0.02, 0.12, 1.5, T, 40)
        for u in (L * 0.25, L * 0.75):
            box("plastic:2C2E31", u - 0.02, D / 2 - 0.02, 0, u + 0.02, D / 2 + 0.02, 0.12, T)
    elif k == "car":
        box("metal:5B6470", 0.05, 0.1, 0.3, L - 0.05, D - 0.1, 0.95, T, 0.12)
        box("plastic:101214", 0.2, 1.3, 0.9, L - 0.2, D - 0.7, 1.45, T, 0.15)
    return None


def stairs(room):
    x0, y0, x1, y1 = room["rect"]
    vert = y1 - y0 >= x1 - x0
    L = (y1 - y0) if vert else (x1 - x0)
    n = max(3, round(S["h"] / 0.17))
    k = min(n, int((L - 1.0) / 0.28))
    for i in range(max(k, 0)):
        a, z = 0.3 + 0.28 * i, S["h"] / n * (i + 1)
        if z > S["ceil"] - 0.1:
            break
        r = (x0 + 0.05, y0 + a, x1 - 0.05, y0 + a + 0.28) if vert else (x0 + a, y0 + 0.05, x0 + a + 0.28, y1 - 0.05)
        box("wood:" + P["wood"], r[0], r[1], max(0, z - 0.18), r[2], r[3], z, bevel=0.004)


def things():
    food = S["purpose"] in ("cafe", "restaurant")
    desks = [t for t in S["things"] if t[0] == "desk"]
    conf = [t for t in S["things"] if t[0] == "meeting"]
    for t in S["things"]:
        if t[0] == "desk":
            desk(t)
        elif t[0] == "meeting":
            meeting(t)
        elif t[0] in ("table4", "table2"):
            table(t, t[0] == "table2")
        elif t[0] == "stool":
            stool(t[1], t[2])
        elif t[0] == "chair":
            T = facing(*t[1:4])
            near = any(d[1] - 0.8 < t[1] < d[3] + 0.8 and d[2] - 0.8 < t[2] < d[4] + 0.8 for d in desks + conf)
            office_chair(T) if near and not food else side_chair(T)


# ---------------------------------------------------------------- гадна орчин
def MOOD(k, base):
    """Газрын төрлийн уур амьсгал: scene["mood"] (key, fill, contrast, kelvin, window, plants)."""
    v = (S.get("mood") or {}).get(k)
    return base if v is None else v


def GENERAL():
    """Ерөнхий гэрлийн хувь: өдөр цонхны гэрэл голлож, сүүдэр ялгарна. fill их байх тусам жигд."""
    return 0.3 + 0.6 * MOOD("fill", 0.6)


def sun_side():
    """Нарны зүг: рендерлэх өрөөнүүдийн цонхоор шууд тусах тал."""
    n = {}
    ids = {v["room"] for v in S["views"]}
    for r in S["rooms"]:
        if r["idx"] in ids:
            for w in r["walls"]:
                k = sum(h[2] - h[0] for h in w.get("win") or [q for q in w["holes"] if q[1] > 0.3])
                n[w["side"]] = n.get(w["side"], 0) + k
    side = max(n, key=n.get) if n and max(n.values()) > 0 else "front"
    return {"front": 0.0, "right": math.pi / 2, "back": math.pi, "left": -math.pi / 2}[side] + math.radians(32)


def backdrop(nt, bg):
    """Цонхны цаана жинхэнэ хот харагдана (Poly Haven, CC0): зөвхөн харагдах байдал, гэрэлтүүлэгт нөлөөлөхгүй."""
    e = (M.MODELS.get("city") or M.MODELS.get("city_evening") or [None])[0]
    if not e:
        return False
    try:
        im = bpy.data.images.load(e["file"])
        im.colorspace_settings.name = "Linear Rec.709"
        s = im.copy()
        s.scale(256, 128)
        px = list(s.pixels)
        band = [0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2] for i in range(256 * 60 * 4, 256 * 84 * 4, 4)]      # тэнгэрийн хаяа орчим
        avg = max(1e-4, sorted(band)[len(band) // 2])
        bpy.data.images.remove(s)
    except Exception as x:
        print(f"JARVIS_ROOM backdrop: {x!r}", flush=True)
        return False
    n = nt.nodes.new
    tx, b2, mx, lp, ad, ad2 = n("ShaderNodeTexEnvironment"), n("ShaderNodeBackground"), n("ShaderNodeMixShader"), n("ShaderNodeLightPath"), n("ShaderNodeMath"), n("ShaderNodeMath")
    tx.image = im
    ad.operation = ad2.operation = "MAXIMUM"
    for a, b in ((tx.outputs[0], b2.inputs[0]), (lp.outputs["Is Camera Ray"], ad.inputs[0]), (lp.outputs["Is Glossy Ray"], ad.inputs[1]), (ad.outputs[0], ad2.inputs[0]),
                 (lp.outputs["Is Transmission Ray"], ad2.inputs[1]), (ad2.outputs[0], mx.inputs[0]), (bg.outputs[0], mx.inputs[1]), (b2.outputs[0], mx.inputs[2]),
                 (mx.outputs[0], nt.nodes.get("World Output").inputs[0])):
        nt.links.new(a, b)
    b2.inputs[1].default_value = 1.0
    TUNE.append((b2.inputs[1], avg, 0.75 if M.MODELS.get("city") else 0.12))
    return True


def tune(ev, pretty):
    """Дэлгэц, цонхны цаад тал, чийдэнгийн гадаргууг камерын тодод тааруулна; гэрлийн зөөлөн туяа."""
    for sock, avg, want in TUNE:
        sock.default_value = want / avg / 2 ** ev
    for sock, e, cap in GLOWS:
        sock.default_value = min(e, cap / 2 ** ev)
    g = GLARE.get("node")
    bpy.context.scene.render.use_compositing = bool(pretty and g)
    if g:
        g.threshold = 3.0 / 2 ** ev


GLARE = {}                      # {"node": туяаны зангилаа}; болоогүй бол хоосон


def glare():
    """Гэрлийн эх үүсвэрийн эргэн тойрны зөөлөн туяа. Blender-ийн хувилбарт байхгүй бол алгасна."""
    sc = bpy.context.scene
    if bpy.app.version >= (5, 0, 0):                     # compositor нь видео карт шаардаж, байхгүй бол Blender бүхлээрээ унадаг: туяагүй рендерлэнэ
        return
    try:
        sc.use_nodes = True
        t = sc.node_tree
        t.nodes.clear()
        r, g, o = t.nodes.new("CompositorNodeRLayers"), t.nodes.new("CompositorNodeGlare"), t.nodes.new("CompositorNodeComposite")
        g.name, g.glare_type, g.quality, g.mix = "jarvis", "BLOOM", "MEDIUM", -0.75
        t.links.new(r.outputs[0], g.inputs[0])
        t.links.new(g.outputs[0], o.inputs[0])
        GLARE["node"] = g
    except Exception as x:
        print(f"JARVIS_ROOM glare: {x!r}", flush=True)
        sc.use_nodes = False


def world():
    ev = S["evening"]
    wd = bpy.data.worlds.new("Тэнгэр")
    bpy.context.scene.world = wd
    wd.use_nodes = True
    nt = wd.node_tree
    bg = nt.nodes.get("Background")
    tc, sep, ramp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs[2], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    el = ramp.color_ramp.elements
    el[0].position, el[1].position = 0.0, 0.55
    el[0].color, el[1].color = ((0.30, 0.24, 0.30, 1), (0.03, 0.06, 0.16, 1)) if ev else ((0.96, 0.88, 0.75, 1), (0.70, 0.74, 0.76, 1))
    bg.inputs[1].default_value = 0.5 if ev else 7.0
    g = "cement:9A9183"
    if backdrop(nt, bg):
        S["_sky"] = True
    w, d = S["size"]
    for r in ((-80, -80, w + 80, 0), (-80, d, w + 80, d + 80), (-80, 0, 0, d), (w, 0, w + 80, d)):
        poly(g, [(r[0], r[1], -0.1), (r[2], r[1], -0.1), (r[2], r[3], -0.1), (r[0], r[3], -0.1)], [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])])
    far = random.Random(3)                                # цонхоор харагдах хотын дүрс
    for i in range(0 if S.get("_sky") else 46):
        a, q = 6.2832 * i / 46, far.uniform(45, 75)
        x, y, e = w / 2 + q * math.cos(a), d / 2 + q * math.sin(a), far.uniform(5, 9)
        box("paint:" + far.choice(("B5AC9E", "C2B6A4", "A8A296", "CDC3B4")), x - e, y - e, -0.1, x + e, y + e, far.uniform(6, 22))
    if not ev:
        s = lamp("SUN", (0, 0, 20), 30.0 * MOOD("key", 0.6), 4000, angle=math.radians(0.8))
        s.data.color = (1.0, 0.76, 0.5)                  # камерын тэнцвэрт бага зэрэг шаргал; улбар болгохгүй
        s.rotation_euler = (math.radians(58), 0, sun_side())
    box("paint:DAD7D0", -0.05, -0.05, S["h"], w + 0.05, d + 0.05, S["h"] + 0.25)      # дээд хучилт


# ---------------------------------------------------------------- рендер
def device(cpu=False):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    ad = bpy.context.preferences.addons.get("cycles")
    if ad and not cpu:
        cp = ad.preferences
        for kind in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
            try:
                cp.compute_device_type = kind
                cp.get_devices()
                if any(x.type == kind for x in cp.devices):
                    for x in cp.devices:
                        x.use = x.type == kind
                    sc.cycles.device = "GPU"
                    return "GPU"
            except Exception:
                continue
    sc.cycles.device = "CPU"
    return "CPU"


QUALITY = "good"
SIZES = {"preview": (960, 540, 64), "good": (1920, 1080, 128), "final": (2560, 1440, 512)}
if os.environ.get("JARVIS_CHECK"):      # jarvis_health-ийн шалгалт: зураг гарч байгааг л харна
    SIZES = dict.fromkeys(SIZES, (384, 216, 8))


def setup(quality):
    global QUALITY
    QUALITY = quality
    sc = bpy.context.scene
    cy = sc.cycles
    w, h, n = SIZES[quality]
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    cy.samples, cy.use_adaptive_sampling, cy.adaptive_threshold = n, True, {"preview": 0.03, "good": 0.03, "final": 0.01}[quality]
    cy.use_denoising = True
    glare()
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transparent_max_bounces, cy.transmission_bounces = 10, 5, 4, 16, 6
    cy.sample_clamp_indirect, cy.sample_clamp_direct = 6.0, 0.0
    cy.caustics_reflective = cy.caustics_refractive = False
    cy.blur_glossy = 0.5
    for a, v in (("denoiser", "OPENIMAGEDENOISE"), ("denoising_use_gpu", True), ("use_light_tree", True)):
        try:
            setattr(cy, a, v)
        except (AttributeError, TypeError):
            pass
    sc.render.use_persistent_data = True
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - High Contrast" if MOOD("contrast", 0.5) >= 0.55 else "AgX - Medium High Contrast"
    except TypeError:
        pass


def shoot(path_):
    """Нэг зураг. Видео картны санах ой хүрэхгүй бол процессороор дахин оролдоно."""
    sc = bpy.context.scene
    sc.render.filepath = path_
    try:
        bpy.ops.render.render(write_still=True)
    except RuntimeError as e:
        if sc.cycles.device != "GPU":
            raise
        print(f"JARVIS_ROOM gpu failed: {str(e)[:200]}", flush=True)
        device(cpu=True)
        print("JARVIS_ROOM device=CPU", flush=True)
        bpy.ops.render.render(write_still=True)


CAP = 0.72                                                # айлд: зургийн хамгийн цайвар тавны нэгийн дээд тод


def expose(tmp, fixed=None):
    """Камерын тодыг жижиг туршилтын зургаар тааруулна (өрөө бүр өөр гэрэлтэй)."""
    sc = bpy.context.scene
    sc.render.use_compositing = False
    if fixed is not None:
        sc.view_settings.exposure = fixed
        return fixed
    keep = (sc.render.resolution_percentage, sc.cycles.samples, sc.view_settings.view_transform, sc.view_settings.look)
    sc.render.resolution_percentage = max(4, int(100 * 192 / max(sc.render.resolution_x, sc.render.resolution_y)))
    sc.cycles.samples = 24
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "Raw", "None", 0.0
    im = sc.render.image_settings
    im.file_format, im.color_depth = "OPEN_EXR", "32"
    try:
        shoot(tmp)
        img = bpy.data.images.load(tmp)
        px = list(img.pixels)
        bpy.data.images.remove(img)
        lum = sorted(0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2] for i in range(0, len(px), 4))
        body = lum[int(len(lum) * 0.05):int(len(lum) * 0.92)]      # цонх, гэрлийн толбыг тооцохгүй
        avg = math.exp(sum(math.log(max(v, 1e-4)) for v in body) / max(1, len(body)))
        ev = math.log2((0.22 if S["evening"] else 0.38) * (0.45 + 0.55 * min(1.0, MOOD("key", 1.0))) / max(avg, 1e-4))      # бар бараан, айл гэрэлтэй
        if S.get("tones"):                                # айлд бараан хана, цайвар чулуу зэрэгцэхэд цайвар нь түлэгдэхгүй
            ev = min(ev, math.log2(CAP / max(lum[int(len(lum) * 0.8)], 1e-4)))
        elif S["evening"]:                                # бар, лаунж, оройн гудамж: гэрэлтсэн хана цайрч түлэгдэхгүй, ихдээ 0.8 алхам бараан
            ev = max(ev - 0.8, min(ev, math.log2(0.5 / max(lum[int(len(lum) * 0.88)], 1e-4))))
    finally:
        im.file_format, im.color_depth = "PNG", "8"
        sc.render.resolution_percentage, sc.cycles.samples, sc.view_settings.view_transform, sc.view_settings.look = keep
        if os.path.exists(tmp):
            os.remove(tmp)
    sc.view_settings.exposure = max(-8.0, min(8.0, ev))
    try:                                                  # цагааны тэнцвэр: 4000K цагаан, 2700-3000K шаргал үлдэнэ
        sc.view_settings.use_white_balance = True
        sc.view_settings.white_balance_temperature = WHITE - (350 if S["evening"] and S["purpose"] != "office" else 0)      # оройд нүд дулаан гэрэлд дасдаг
        sc.view_settings.white_balance_tint = -4              # Blender-ийн 10 нь энэ гэрэлд шаргал хана, модыг ягаан туяатай болгодог
    except AttributeError:
        pass
    return ev


def camera(v):
    d, r = bpy.data.cameras.new("Камер"), bpy.context.scene.render
    r.resolution_x, r.resolution_y = SIZES[QUALITY][:2]
    if v.get("ortho"):                                    # ханын дэлгээс: эгц урдаас, 1 метр = тогтмол цэг
        w, h = v["ortho"]
        for ob in bpy.data.objects:
            if ob.name.startswith(("glow", "shell")):
                ob.visible_glossy = False                 # зүссэн хавтгайн ард үлдсэн чийдэн цонхонд тусахгүй
        k = min({"preview": 150, "good": 240, "final": 400}[QUALITY], 4096 / w)
        r.resolution_x, r.resolution_y = round(w * k), round(h * k)
        d.type, d.ortho_scale, d.clip_start = "ORTHO", max(w, h), 0.001
    else:
        d.sensor_width, d.angle, d.clip_start = 36, v["fov"], v.get("clip", 0.05)      # clip: өрөөний гаднаас, өмнөх ханыг зүсэж харна
    o = bpy.data.objects.new("Камер", d)
    o.location = v["pos"]
    o.rotation_euler = (math.radians(90) + v.get("pitch", 0.0), 0, v["yaw"] - math.pi / 2)       # түвшин: босоо шугам шулуун
    d.shift_y = 0.0 if v.get("ortho") or v.get("focus") else 0.1 if v.get("street") else -0.04
    if v.get("focus"):                                    # ойрын зураг: ард тал нь зөөлөн бүдгэрнэ
        d.dof.use_dof, d.dof.focus_distance, d.dof.aperture_fstop = True, v["focus"], v.get("fstop", 1.6)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o


def muted(h):
    """Том хөшгөнд: даавууны өнгийг бүдгэрүүлж, бараавтар болгоно."""
    return "".join(f"{round(int(h[i:i + 2], 16) * 0.5 + q * 0.5):02X}" for i, q in ((0, 74), (2, 62), (4, 54)))


def dress(room):
    """Зурагт байхгүй амьд зүйлс: булангийн мод, буйдангийн хивс, гэрэл, цонхны хөшиг. Зөвхөн ерөнхий үзэмжийн зурагт."""
    if room["zone"] in ("stairs", "server") or room["kind"] in ("wc", "server"):
        return
    x0, y0, x1, y1 = room["rect"]
    taken = [i["box"] for i in S["items"] if i["room"] == room["idx"]]
    taken += [(t[1] - 0.3, t[2] - 0.3, t[1] + 0.3, t[2] + 0.3) if t[0] in ("chair", "stool") else tuple(t[1:5]) for t in S["things"]]
    for d in S["doors"]:                                  # хаалганы өмнөх зай
        b = d["box"]
        taken.append((b[0] - 0.75, b[1] - 0.75, b[3] + 0.75, b[4] + 0.75))
    taken += [tuple(v["clear"]) for v in S["views"] if v["room"] == room["idx"] and v.get("clear")]
    eyes = [v["pos"] for v in S["views"] if v["room"] == room["idx"]]

    def free(x, y, r):
        return x0 + r <= x <= x1 - r and y0 + r <= y <= y1 - r and all(max(b[0] - x, 0, x - b[2]) ** 2 + max(b[1] - y, 0, y - b[3]) ** 2 > r * r for b in taken) \
            and all(math.dist((x, y), e[:2]) > r + 1.7 for e in eyes)
    for w in room["walls"]:                               # зураг, толь, цагийг халхлахгүй
        T = wall_frame(room["rect"], w["side"])
        for a in w["art"]:
            p, q = T(a[1] - 0.25, 0, 0), T(a[3] + 0.25, 0.5, 0)
            taken.append((min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])))
    want = min(MOOD("plants", 2 if room["area"] > 25 else 1 if room["area"] > 7 else 0), max(1, round(room["area"] / 14)))      # жижиг өрөөнд нэг л мод
    pots = []
    r = 0.3
    spots = [(x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)]
    spots += [(x0 + r + (x1 - x0 - 2 * r) * k / 8, y) for k in range(1, 8) for y in (y0 + r, y1 - r)] + [(x, y0 + r + (y1 - y0 - 2 * r) * k / 8) for k in range(1, 8) for x in (x0 + r, x1 - r)]
    big = sorted(range(len(M.parts("tree"))), key=lambda i: -M.size(M.parts("tree")[i])[2]) if M.ready("tree") else []
    if want:
        big = [i for i in big if M.size(M.parts("tree")[i])[0] > 0.6][:3]
        n = 0
        for x, y in spots:
            if n >= want:
                break
            if free(x, y, 0.27) and all(math.dist((x, y), q) > 2.4 for q in pots):
                pots.append((x, y))
                T = lambda u, v, z, x=x, y=y: (x + u, y + v, z)
                pot = M.put("pot", T, (0, 0, 0), (rnd.uniform(-1, 1), 1))
                h = pot[2] if pot else 0.4
                if not pot:
                    turned("ceramic", [(0.11, 0), (0.15, 0.38), (0.15, 0.4)], (0, 0), T, 36)
                cyl("plaster:3A2C20", (0, 0), (pot[0] if pot else 0.3) * 0.42, h - 0.08, h - 0.05, T, 28)
                if big:
                    p = big[(n + room["idx"]) % len(big)]
                    M.put("tree", T, (0, 0, h - 0.07), (rnd.uniform(-1, 1), rnd.uniform(-1, 1)), part=p, fit=(1.15, 1.15, 1.45))
                else:                                     # сан татагдаагүй бол өөрийн мод
                    leaf = NA.plant_mat("Тасалгааны навч", (0.02, 0.045, 0.014), (0.13, 0.19, 0.06), 0.3, 0.42)
                    NA.put(NA.potted((n + room["idx"]) % 3, leaf, mat("cement:6A5644")), *T(0, 0, h - 0.07), rnd.uniform(0, 6.3), rnd.uniform(0.95, 1.15))
                taken.append((x - 0.4, y - 0.4, x + 0.4, y + 0.4))
                n += 1
    for it in S["items"]:
        if it["room"] != room["idx"] or it["name"] not in ("couch", "sofa_set"):
            continue
        T, L, D = frame(it["side"], it["box"]), it["L"], it["D"]
        if it["name"] == "couch" and not room.get("carpet"):
            M.put("rug", T, (L / 2, D * 0.75 + 0.5, 0), (0, 1), fit=(max(1.8, L * 1.1), 1.7, None))
        for u in (-0.32, L + 0.32):
            x, y, _ = T(u, 0.32, 0)
            if free(x, y, 0.2):
                if library_shade("floor", T, u, 0.32, 0, room, 1 if u < 0 else -1):
                    taken.append((x - 0.25, y - 0.25, x + 0.25, y + 0.25))
                    break
                got = M.put("flamp", T, (u, 0.32, 0), (0.4 if u < 0 else -0.4, 1))
                if got:
                    lamp("POINT", T(u, 0.34, got[2] - 0.14), 5.0 if S["evening"] else 2.5, 2700, shadow_soft_size=0.12)
                    taken.append((x - 0.25, y - 0.25, x + 0.25, y + 0.25))
                break
    house = S["purpose"] not in ("office", "cafe", "restaurant", "shop")
    eats = S["purpose"] == "restaurant"                   # ресторан, бар, лаунж: хажуугийн зузаан хөшиг, өдөр нимгэн тюльтэй
    if S["purpose"] == "cafe" or S.get("shop") in ("boutique", "petshop", "cosmetics"):
        return
    for w in room["walls"]:
        if w["wet"]:
            continue
        T = wall_frame(room["rect"], w["side"])
        for a, z0, b, z1 in w.get("win") or [q for q in w["holes"] if q[1] >= 0.3]:
            if not house and not eats:                    # оффис: нээлттэй шахуу эвхэгдсэн хөшиг
                cyl("fabric:E9E6DF", (0, 0), 0.026, a - 0.04, b + 0.04, lambda p, q, h, T=T, z1=z1: T(h, 0.05 + p, z1 + 0.05 + q), 20)
                z = z1 - (z1 - z0) * 0.24
                box("sheer:E9E6DF", a - 0.03, 0.03, z, b + 0.03, 0.0315, z1 + 0.05, T)
                box("metal:C9C9C9", a - 0.03, 0.024, z - 0.02, b + 0.03, 0.038, z, T, 0.003)
                continue
            top_, floor_ = S["ceil"] - 0.03, 0.02
            cooks = room.get("kit") and any(i["name"] == "kitchen" and i["room"] == room["idx"] and i["side"] == w["side"] for i in S["items"])
            if not cooks and not (eats and S["evening"]):  # цагаан тюль: нарны гэрлийг сарниулна
                n = max(10, int((b - a + 0.2) / 0.012))
                pts = [(a - 0.1 + (b - a + 0.2) * i / n, 0.045 + 0.016 * math.sin(i * 0.012 * 2 * math.pi / 0.085) * (0.75 + 0.25 * math.sin(i * 0.11))) for i in range(n + 1)]
                low = max(floor_, z0 - 0.05)
                for p, q in zip(pts, pts[1:]):
                    poly("sheer:F2EEE6", [T(*p, low), T(*q, low), T(*q, top_), T(*p, top_)], [(p[0], low), (q[0], low), (q[0], top_), (p[0], top_)])
            path(metal(), [(a - 0.35, 0.09, top_), (b + 0.35, 0.09, top_)], 0.009, T)
            for e0, e1 in ((a - 0.3, a + (b - a) * 0.22), (b - (b - a) * 0.22, b + 0.3)) if not cooks else ():
                e0, e1 = max(e0, 0.02), min(e1, w["L"] - 0.02)
                x, y, _ = T((e0 + e1) / 2, 0.1, 0)
                low = max(floor_, z0 - 0.06) if any(q[0] - 0.05 < x < q[2] + 0.05 and q[1] - 0.05 < y < q[3] + 0.05 for q in taken) else floor_
                n = max(12, int((e1 - e0) / 0.008))
                pts = [(e0 + (e1 - e0) * i / n, 0.09 + 0.028 * math.sin((e0 + (e1 - e0) * i / n) * 2 * math.pi / 0.105) * (0.8 + 0.2 * math.sin(i * 0.3))) for i in range(n + 1)]
                for p, q in zip(pts, pts[1:]):
                    poly("fabric:" + P["curtain"] if "curtain" in P else "fabric:" + (muted(P["fabric"]) if S["evening"] else "D5C8B4") if eats else "sheer:EFE9DE", [T(*p, low), T(*q, low), T(*q, top_), T(*p, top_)], [(p[0], low), (q[0], low), (q[0], top_), (p[0], top_)])


def skin_of(w):
    """Ханын (төрөл, өнгө): дэлгүүрийн будаг эсвэл хэв маягийн өнгө."""
    if not w.get("paint"):
        return P["wall"]
    kind, c = w["paint"][:2]
    return (kind, quiet(c, 0.62)) if S.get("calm") and kind in ("", "paint", "plaster", "molding") else (kind, c)


def quiet(c, k):
    """'RRGGBB' өнгийн ханалтыг k дахин болгоно, тод байдал нь хэвээр."""
    v = [int(c[i:i + 2], 16) for i in (0, 2, 4)]
    m = 0.3 * v[0] + 0.59 * v[1] + 0.11 * v[2]
    return "".join(f"{max(0, min(255, round(m + (x - m) * k))):02X}" for x in v)


def enter(room=None):
    """Өрөө бүр өөрийн өнгөтэй (scene["rooms"][i]["pal"], jarvis_harmony). None: байшингийн үндсэн өнгө."""
    P.clear()
    P.update(S["palette"])
    P.update((room or {}).get("pal") or {})
    if S.get("calm"):                                     # хана, шалны гэрэл бие биедээ ойхдоо шар туяаг давхар хүчтэй болгодог: өнгийг нь тэр хэмжээгээр номхруулж, дээжтэйгээ ойр гаргана
        P.update(wall=[P["wall"][0], quiet(P["wall"][1], 0.62), *P["wall"][2:]] if P["wall"][0] in ("paint", "plaster", "molding", "paper") else P["wall"],
                 floor=[P["floor"][0], quiet(P["floor"][1], 0.72), *P["floor"][2:]] if P["floor"][0] in ("plank", "herringbone") else P["floor"],
                 plaster=quiet(P["plaster"], 0.62))


def build(scene):
    S.update(scene)
    enter()
    M.MODELS.update(scene.get("models") or {})
    if scene.get("calm"):                                 # айлын ханын зураг өрөөнийхөө өнгөнд номхорно
        M.TONE.update(art_tall=(0.5, 0.95), art_wide=(0.5, 0.95))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    NA.clear()
    structure()
    for q in S.get("slopes") or []:                       # мансард, A-frame: налуу тааз, люкарны хацар
        a, b, c = q[0], q[1], q[-1]
        e, f = [[(v[i] - a[i]) / max(math.dist(v, a), 1e-6) for i in range(3)] for v in (b, c)]
        poly("paint:" + P["ceil"], [tuple(p) for p in q], [tuple(sum((p[i] - a[i]) * d[i] for i in range(3)) for d in (e, f)) for p in q])
    for room in S["rooms"]:
        enter(room)
        floors(room)
        ceiling(room)
        for w in room["walls"]:
            finish(room, w)
            art(room, w)
        if room["zone"] == "stairs":
            stairs(room)
        lights(room)
        if S.get("dress"):
            dress(room)
    by = {r["idx"]: r for r in S["rooms"]}
    for it in S["items"]:
        enter(by[it["room"]])
        item(it, by[it["room"]])
    enter()
    things()
    if any(v.get("street") for v in S["views"]):          # дэлгүүрийн нүүр, гэрэлт хаяг
        SHOP.SIGN.street()
    world()
    flush()


def main(argv):
    with open(argv[0], encoding="utf-8") as f:
        scene = json.load(f)
    quality = argv[1] if len(argv) > 1 and argv[1] in SIZES else "good"
    build(scene)
    setup(quality)
    print(f"JARVIS_ROOM device={device()} quality={quality} views={len(S['views'])}", flush=True)
    if len(argv) > 2:
        camera(S["views"][0])
        bpy.ops.wm.save_as_mainfile(filepath=argv[2])
    same = {}                                             # нэг өрөөний дэлгээсүүд ижил тодтой
    for room in {v["room"] for v in S["views"] if v.get("ortho")}:
        evs = []
        for v in [v for v in S["views"] if v["room"] == room]:
            camera(v)
            evs.append(expose(os.path.splitext(v["out"])[0] + "_t.exr"))
        same[room] = sorted(evs)[len(evs) // 2]
    for i, v in enumerate(S["views"]):
        if v.get("street"):
            SHOP.SIGN.dusk(True)
        camera(v)
        ev = expose(os.path.splitext(v["out"])[0] + "_t.exr", fixed=same.get(v["room"]))
        tune(bpy.context.scene.view_settings.exposure, not v.get("ortho"))
        print(f"JARVIS_ROOM_START {i} exposure={ev:.2f}", flush=True)
        shoot(v["out"])
        if not v.get("ortho") and not GLARE.get("node"):
            NA.polish(v["out"])
        if v.get("street"):
            SHOP.SIGN.dusk(False)
        if os.path.exists(v["out"]):
            print(f"JARVIS_ROOM_DONE {i} {v['out']}", flush=True)


SHOP.use(globals())
if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if args:
        main(args)

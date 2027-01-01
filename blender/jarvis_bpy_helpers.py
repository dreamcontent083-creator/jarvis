# JARVIS Blender helper library (Blender 4.x / 5.x).
# JARVIS-ийн бичсэн скриптүүд эдгээр функцийг ашиглан мэргэжлийн түвшний сцен бүтээнэ.
import bpy
import math
import os
from mathutils import Vector


def clear_scene():
    """Сценийг бүрэн цэвэрлэнэ. Нээлттэй Blender дээр бол шинэ сцен аль хэдийн үүссэн тул хэрэглэгчийн ажлыг устгахгүй."""
    if globals().get("JARVIS_NEW_SCENE"):
        return
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras, bpy.data.curves):
        for item in list(block):
            if item.users == 0:
                block.remove(item)


def set_engine(kind="eevee"):
    scene = bpy.context.scene
    names = ["CYCLES"] if kind.lower() == "cycles" else ["BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"]
    for name in names:
        try:
            scene.render.engine = name
            return name
        except TypeError:
            continue
    return scene.render.engine


def set_render(res_x=1920, res_y=1080, samples=64, transparent=False):
    scene = bpy.context.scene
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = transparent
    if scene.render.engine == "CYCLES":
        scene.cycles.samples = samples
        try:
            scene.cycles.use_denoising = True
        except AttributeError:
            pass
    else:
        for attr in ("taa_render_samples",):
            if hasattr(scene.eevee, attr):
                setattr(scene.eevee, attr, samples)


def _bsdf_input(bsdf, *names):
    for n in names:
        if n in bsdf.inputs:
            return bsdf.inputs[n]
    return None


def pbr_material(name, color=(0.8, 0.8, 0.8), roughness=0.5, metallic=0.0,
                 emission=None, emission_strength=1.0, alpha=1.0):
    """Бодит (PBR) материал. color нь (r, g, b) 0-1 хооронд."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    rgba = (color[0], color[1], color[2], 1.0)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission:
        inp = _bsdf_input(bsdf, "Emission Color", "Emission")
        if inp:
            inp.default_value = (emission[0], emission[1], emission[2], 1.0)
        st = _bsdf_input(bsdf, "Emission Strength")
        if st:
            st.default_value = emission_strength
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
    mat.diffuse_color = rgba
    return mat


def toon_material(name, color=(0.9, 0.5, 0.4), shadow=0.55, steps=2):
    """Аниме/мультфильмын (cel/toon) материал. EEVEE дээр хамгийн сайн харагдана."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    diffuse = nodes.new("ShaderNodeBsdfDiffuse")
    to_rgb = nodes.new("ShaderNodeShaderToRGB")
    ramp = nodes.new("ShaderNodeValToRGB")
    mix = nodes.new("ShaderNodeMix") if hasattr(bpy.types, "ShaderNodeMix") else None
    emit = nodes.new("ShaderNodeEmission")
    ramp.color_ramp.interpolation = "CONSTANT"
    els = ramp.color_ramp.elements
    els[0].position = 0.0
    els[0].color = (shadow, shadow, shadow, 1.0)
    els[1].position = 0.5
    els[1].color = (1, 1, 1, 1)
    if steps >= 3:
        mid = els.new(0.25)
        m = (shadow + 1) / 2
        mid.color = (m, m, m, 1.0)
    links.new(diffuse.outputs["BSDF"], to_rgb.inputs["Shader"])
    links.new(to_rgb.outputs["Color"], ramp.inputs["Fac"])
    base = (color[0], color[1], color[2], 1.0)
    if mix is not None:
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        links.new(ramp.outputs["Color"], mix.inputs[6])
        mix.inputs[7].default_value = base
        links.new(mix.outputs[2], emit.inputs["Color"])
    else:
        mixrgb = nodes.new("ShaderNodeMixRGB")
        mixrgb.blend_type = "MULTIPLY"
        mixrgb.inputs[0].default_value = 1.0
        links.new(ramp.outputs["Color"], mixrgb.inputs[1])
        mixrgb.inputs[2].default_value = base
        links.new(mixrgb.outputs[0], emit.inputs["Color"])
    links.new(emit.outputs["Emission"], out.inputs["Surface"])
    mat.diffuse_color = base
    return mat


def outline_material(color=(0.02, 0.02, 0.03)):
    mat = bpy.data.materials.get("JARVIS_Outline")
    if mat:
        return mat
    mat = bpy.data.materials.new("JARVIS_Outline")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (color[0], color[1], color[2], 1.0)
    links.new(emit.outputs["Emission"], out.inputs["Surface"])
    mat.use_backface_culling = True
    mat.diffuse_color = (color[0], color[1], color[2], 1.0)
    return mat


def apply_material(obj, mat):
    if obj.data is None or not hasattr(obj.data, "materials"):
        return
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def add_outline(obj, thickness=0.02):
    """Аниме маягийн хар хүрээ (inverted hull)."""
    if obj.type != "MESH":
        return
    outline = outline_material()
    if outline.name not in [m.name for m in obj.data.materials if m]:
        obj.data.materials.append(outline)
    mod = obj.modifiers.new("JARVIS_Outline", "SOLIDIFY")
    mod.thickness = -abs(thickness)
    mod.use_flip_normals = True
    mod.material_offset = len(obj.data.materials) - 1
    mod.use_rim = False


def smooth(obj, subdivision=0):
    if obj.type != "MESH":
        return
    for poly in obj.data.polygons:
        poly.use_smooth = True
    if subdivision:
        mod = obj.modifiers.new("JARVIS_Subsurf", "SUBSURF")
        mod.levels = subdivision
        mod.render_levels = subdivision


def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def add_camera(location=(7, -7, 5), target=(0, 0, 1), lens=50):
    data = bpy.data.cameras.new("JARVIS_Camera")
    data.lens = lens
    cam = bpy.data.objects.new("JARVIS_Camera", data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = location
    look_at(cam, target)
    bpy.context.scene.camera = cam
    return cam


def add_light(kind="AREA", location=(4, -4, 6), energy=500, color=(1, 1, 1), size=3, target=(0, 0, 0)):
    data = bpy.data.lights.new("JARVIS_" + kind.title(), kind)
    data.energy = energy
    data.color = color
    if kind == "AREA":
        data.size = size
    light = bpy.data.objects.new(data.name, data)
    bpy.context.scene.collection.objects.link(light)
    light.location = location
    look_at(light, target)
    return light


def three_point_lighting(target=(0, 0, 1), strength=1.0):
    """Мэргэжлийн гурван цэгийн гэрэлтүүлэг (key, fill, rim)."""
    add_light("AREA", (5, -4, 6), 800 * strength, (1.0, 0.95, 0.9), 4, target)
    add_light("AREA", (-6, -3, 3), 250 * strength, (0.85, 0.9, 1.0), 6, target)
    add_light("AREA", (0, 6, 5), 500 * strength, (1, 1, 1), 3, target)


def set_world(color=(0.05, 0.05, 0.08), strength=1.0):
    world = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (color[0], color[1], color[2], 1.0)
        bg.inputs["Strength"].default_value = strength
    return world


def add_ground(size=30, color=(0.8, 0.8, 0.8), toon=False):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    ground = bpy.context.active_object
    ground.name = "JARVIS_Ground"
    apply_material(ground, toon_material("Ground", color) if toon else pbr_material("Ground", color, 0.8))
    return ground


def enable_freestyle(thickness=1.5):
    scene = bpy.context.scene
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    scene.render.line_thickness = thickness


def anime_style(freestyle=True):
    """Аниме/cel-shading рендерийн тохиргоо."""
    set_engine("eevee")
    try:
        bpy.context.scene.view_settings.view_transform = "Standard"
    except TypeError:
        pass
    if freestyle:
        enable_freestyle(1.2)


def cinematic_style():
    """Бодит харагдацтай кино маягийн тохиргоо."""
    set_engine("cycles")
    for vt in ("AgX", "Filmic"):
        try:
            bpy.context.scene.view_settings.view_transform = vt
            break
        except TypeError:
            continue
    for look in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            bpy.context.scene.view_settings.look = look
            break
        except TypeError:
            continue


def studio(target=(0, 0, 1), size=8.0, color=(0.62, 0.53, 0.43)):
    """Бараа, тавилга, дүрсний студи: заадасгүй муруй дэвсгэр, том зөөлөн гол гэрэл, дулаан арын гэрэл. size: зураглах зүйлсийн өргөн, м."""
    s, r, n = max(size, 1.0), max(size, 1.0) * 0.5, 24
    back, top, side = s * 0.9, s * 3.0, s * 6.0
    line = [(-s * 6.0, 0.0), (back, 0.0)] + [(back + r * math.sin(math.pi / 2 * i / n), r - r * math.cos(math.pi / 2 * i / n)) for i in range(1, n + 1)] + [(back + r, top)]
    verts = [(x, y, z) for y, z in line for x in (-side, side)]
    me = bpy.data.meshes.new("JARVIS_Studio")
    me.from_pydata(verts, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(line) - 1)])
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new("JARVIS_Studio", me)
    bpy.context.scene.collection.objects.link(ob)
    apply_material(ob, pbr_material("Studio", color, 0.7))
    k = (s / 8.0) ** 2
    x, y, z = target
    add_light("AREA", (x - s * 0.7, y - s * 0.55, z + s * 0.8), 1000 * k, (1.0, 0.93, 0.84), s * 0.55, target)
    add_light("AREA", (x + s * 0.9, y - s * 0.4, z + s * 0.3), 220 * k, (0.85, 0.92, 1.0), s * 0.8, target)
    add_light("AREA", (x + s * 0.55, y + s * 0.6, z + s * 0.7), 750 * k, (1.0, 0.8, 0.58), s * 0.25, target)
    set_world((0.9, 0.82, 0.74), 0.22)
    return ob


def sky(sun_elevation=28, sun_rotation=215, strength=1.0):
    """Гадна орчны тэнгэр, нар: бодит тэнгэрийн загвар."""
    world = set_world((0.5, 0.65, 0.9), 0.18 * strength)
    nt = world.node_tree
    tex = nt.nodes.new("ShaderNodeTexSky")
    for kind in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"):
        try:
            tex.sky_type = kind
            break
        except TypeError:
            continue
    try:
        tex.sun_elevation, tex.sun_rotation, tex.sun_disc = math.radians(sun_elevation), math.radians(sun_rotation), False
    except AttributeError:
        pass
    nt.links.new(tex.outputs[0], nt.nodes["Background"].inputs["Color"])
    sun = add_light("SUN", (0, 0, 20), 4.5 * strength, (1.0, 0.88, 0.72))
    sun.data.angle = math.radians(0.8)
    sun.rotation_euler = (math.pi / 2 - math.radians(sun_elevation), 0, math.radians(sun_rotation) + math.pi / 2)
    return world


def render_to(path):
    if os.environ.get("JARVIS_TEST"):
        return
    scene = bpy.context.scene
    if scene.camera is None:
        add_camera()
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = path
    if os.environ.get("JARVIS_CHECK"):      # jarvis_health-ийн шалгалт
        scene.render.resolution_percentage = 25
    bpy.ops.render.render(write_still=True)
    if scene.render.engine == "CYCLES" and not scene.render.film_transparent and globals().get("JARVIS_LIB"):      # бодит рендерт линзний зөөлөн туяа
        try:
            import sys
            sys.path.insert(0, JARVIS_LIB)              # noqa: F821
            import jarvis_nature
            jarvis_nature.polish(path)
        except Exception as e:
            print("JARVIS polish:", e)


def save_blend(path):
    if os.environ.get("JARVIS_TEST"):
        return
    bpy.ops.wm.save_as_mainfile(filepath=path)

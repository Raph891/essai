"""Rendu studio Blender (Cycles) de la figurine : cuivre rosé, lignes de couches, fond arrondi.

Usage :
  python3 statue/render_blender.py --stl statue/figurine_raphael.stl --out statue/rendu --samples 256
(nécessite `pip install bpy` ou lancer via `blender -b -P statue/render_blender.py -- ...`)
Produit : <out>_hero.png (portrait 3/4) et <out>_vues.png (face / 3/4 / dos).
"""
import argparse
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("--stl", default=os.path.join(os.path.dirname(__file__), "figurine_raphael.stl"))
ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "rendu"))
ap.add_argument("--samples", type=int, default=256)
ap.add_argument("--scale", type=float, default=1.0, help="facteur de résolution (0.5 = aperçu rapide)")
ap.add_argument("--only", choices=["hero", "vues", "all"], default="all")
args = ap.parse_args(argv)

# ---------------- scène vide ----------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"

# ---------------- figurine ----------------
bpy.ops.wm.stl_import(filepath=os.path.abspath(args.stl))
fig = bpy.context.selected_objects[0]
fig.name = "Figurine"
fig.scale = (0.01, 0.01, 0.01)          # 182 mm -> 1,82 unité
bpy.context.view_layer.objects.active = fig
bpy.ops.object.transform_apply(scale=True)
# centre XY, posé sur le sol
bb = [fig.matrix_world @ Vector(c) for c in fig.bound_box]
cx = (min(v.x for v in bb) + max(v.x for v in bb)) / 2
cy = (min(v.y for v in bb) + max(v.y for v in bb)) / 2
fig.location -= Vector((cx, cy, min(v.z for v in bb)))
H = max(v.z for v in bb) - min(v.z for v in bb)
# Facettes nettes, détails fins lissés
bpy.ops.object.shade_auto_smooth(angle=math.radians(14))


def principled(name, color, metallic, rough, **kw):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    for k, v in kw.items():
        b.inputs[k].default_value = v
    return m, b


# Cuivre rosé « silk PLA » + fines lignes de couches (0,16 mm) en relief
cu, bsdf = principled("CuivreSilk", (0.93, 0.50, 0.38), 1.0, 0.27)
nt = cu.node_tree
tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
mul.inputs[1].default_value = 2 * math.pi / 0.0016   # période 0,16 mm (unités après échelle 0,01)
sin = nt.nodes.new("ShaderNodeMath"); sin.operation = "SINE"
bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.12
bump.inputs["Distance"].default_value = 0.0004
nt.links.new(tc.outputs["Object"], sep.inputs[0])
nt.links.new(sep.outputs["Z"], mul.inputs[0])
nt.links.new(mul.outputs[0], sin.inputs[0])
nt.links.new(sin.outputs[0], bump.inputs["Height"])
nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
# légère variation de teinte pour un rendu moins « CG »
noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 6.0
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (0.82, 0.38, 0.26, 1)
ramp.color_ramp.elements[1].color = (0.93, 0.50, 0.36, 1)
nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
fig.data.materials.append(cu)

# ---------------- cyclorama (fond arrondi) ----------------
bm = bmesh.new()
W, R, depth, wall = 14.0, 2.2, 7.0, 8.0
prof = [(-depth, 0.0)]
for i in range(25):
    a = math.pi / 2 * i / 24
    prof.append((2.0 + R * math.sin(a), R - R * math.cos(a)))
prof.append((2.0 + R, wall))
rows = []
for x in (-W / 2, W / 2):
    rows.append([bm.verts.new((x, y, z - 0.065)) for (y, z) in prof])
for i in range(len(prof) - 1):
    bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
me = bpy.data.meshes.new("Cyclo"); bm.to_mesh(me); bm.free()
cyclo = bpy.data.objects.new("Cyclo", me); scene.collection.objects.link(cyclo)
for p in me.polygons:
    p.use_smooth = True
bg, _ = principled("Fond", (0.55, 0.50, 0.52), 0.0, 0.7)
cyclo.data.materials.append(bg)

# Socle en marbre clair sous la figurine (comme sur les photos de référence)
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=1.35, depth=0.06, location=(0, 0, -0.03))
plinth = bpy.context.object
mar, mb = principled("Marbre", (0.86, 0.84, 0.82), 0.0, 0.18)
mnt = mar.node_tree
wv = mnt.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 1.4
wv.inputs["Distortion"].default_value = 9.0; wv.inputs["Detail"].default_value = 8.0
mr = mnt.nodes.new("ShaderNodeValToRGB")
mr.color_ramp.elements[0].position = 0.0; mr.color_ramp.elements[0].color = (0.62, 0.60, 0.60, 1)
mr.color_ramp.elements[1].position = 0.22; mr.color_ramp.elements[1].color = (0.90, 0.88, 0.86, 1)
mnt.links.new(wv.outputs["Fac"], mr.inputs["Fac"])
mnt.links.new(mr.outputs["Color"], mb.inputs["Base Color"])
plinth.data.materials.append(mar)
bpy.ops.object.shade_smooth()

# ---------------- éclairage studio ----------------
def area(name, loc, target, size, power, color=(1, 1, 1), shape="RECTANGLE", sy=None):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = shape; ld.size = size; ld.size_y = sy or size
    ld.energy = power; ld.color = color
    ob = bpy.data.objects.new(name, ld); scene.collection.objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob

tgt = (0, 0, H * 0.55)
area("Key", (-3.2, -3.6, 4.0), tgt, 2.4, 420, (1.0, 0.96, 0.92))
area("Fill", (3.8, -2.6, 1.8), tgt, 3.0, 110, (0.92, 0.95, 1.0))
area("Rim", (1.8, 3.0, 4.2), tgt, 1.6, 300, (1.0, 0.92, 0.88))
area("Top", (0, -0.5, 6.0), (0, 0, 0), 3.5, 90)
area("Kicker", (-3.5, 2.2, 1.2), tgt, 1.2, 90)

world = bpy.data.worlds.new("World"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.78, 0.74, 0.75, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.12

# ---------------- rendu ----------------
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = args.samples
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 8
scene.cycles.glossy_bounces = 6
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except TypeError:
    pass
scene.render.film_transparent = False
scene.render.image_settings.file_format = "PNG"

cam_d = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam)
scene.camera = cam
cam_d.dof.use_dof = True
cam_d.dof.aperture_fstop = 5.6


def shoot(az_deg, el_deg, lens, dist, look_z, w, h, path):
    a, e = math.radians(az_deg), math.radians(el_deg)
    look = Vector((0, 0, look_z))
    cam.location = look + dist * Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_d.lens = lens
    cam_d.dof.focus_distance = (look - cam.location).length - 0.25
    scene.render.resolution_x, scene.render.resolution_y = int(w * args.scale), int(h * args.scale)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("Rendu :", path, flush=True)


out = os.path.abspath(args.out)
if args.only in ("hero", "all"):
    shoot(-24, 8, 70, 4.9, H * 0.52, 1600, 2000, out + "_hero.png")
if args.only in ("vues", "all"):
    parts = []
    # la caméra reste devant le fond : pour le dos, on tourne la figurine
    for i, (az, rot) in enumerate(((0, 0), (-40, 0), (-20, 180))):
        fig.rotation_euler.z = math.radians(rot)
        p = f"{out}_vue{i}.png"
        shoot(az, 6, 70, 5.0, H * 0.52, 900, 1200, p)
        parts.append(p)
    fig.rotation_euler.z = 0
    # planche 3 vues
    imgs = [bpy.data.images.load(p) for p in parts]
    w, h = imgs[0].size
    sheet = bpy.data.images.new("Planche", w * 3 + 40, h, alpha=False)
    import numpy as np
    px = np.ones((h, w * 3 + 40, 4), dtype=np.float32)
    for i, im in enumerate(imgs):
        a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
        px[:, i * (w + 20): i * (w + 20) + w] = a
    sheet.pixels = px.ravel()
    sheet.filepath_raw = out + "_vues.png"
    sheet.file_format = "PNG"
    sheet.save()
    for p in parts:
        os.remove(p)
    print("Planche :", out + "_vues.png", flush=True)

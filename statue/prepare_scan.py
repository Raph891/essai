"""Prépare un modèle GLB généré (photo -> 3D) pour l'impression sur Bambu Lab X2D.

- remet à l'échelle (hauteur cible en mm), centre et pose sur le plateau
- remaillage voxel => maillage fermé et manifold (aucun trou, prêt à trancher)
- aplanit le dessous du socle, réduit le nombre de triangles
- exporte STL (+ 3MF via trimesh si disponible)

Usage : python3 statue/prepare_scan.py modele.glb statue/figurine_raphael_v2 --hauteur 180 --voxel 0.3
"""
import argparse
import math
import os
import sys

import bpy  # noqa: E402  (bpy doit être importé avant bmesh)
import bmesh
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("glb")
ap.add_argument("out", help="chemin de sortie sans extension")
ap.add_argument("--hauteur", type=float, default=180.0, help="hauteur finale en mm")
ap.add_argument("--voxel", type=float, default=0.3, help="taille de voxel en mm")
ap.add_argument("--triangles", type=int, default=900_000)
a = ap.parse_args(argv)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(a.glb))
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
ob.parent = None
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
ob.data.materials.clear()

# échelle en mm
bb = [Vector(c) for c in ob.bound_box]
h = max(v.z for v in bb) - min(v.z for v in bb)
s = a.hauteur / h
ob.scale = (s, s, s)
bpy.ops.object.transform_apply(scale=True)
bb = [Vector(c) for c in ob.bound_box]
ob.location = Vector((-(min(v.x for v in bb) + max(v.x for v in bb)) / 2,
                      -(min(v.y for v in bb) + max(v.y for v in bb)) / 2,
                      -min(v.z for v in bb)))
bpy.ops.object.transform_apply(location=True)
print("Triangles d'origine :", len(ob.data.polygons), flush=True)

# remaillage voxel : maillage fermé garanti
ob.data.remesh_voxel_size = a.voxel
ob.data.remesh_voxel_adaptivity = 0.0
bpy.ops.object.voxel_remesh()
print("Après remaillage voxel :", len(ob.data.polygons), flush=True)

# dessous parfaitement plat : coupe 0,3 mm sous le socle et rebouche
bm = bmesh.new()
bm.from_mesh(ob.data)
cut = 0.3
geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, cut), plane_no=(0, 0, 1),
                             clear_inner=True)
edges = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
bmesh.ops.holes_fill(bm, edges=edges)
bmesh.ops.triangulate(bm, faces=bm.faces[:])
bm.to_mesh(ob.data)
bm.free()
ob.location.z -= cut
bpy.ops.object.transform_apply(location=True)

# réduction
if len(ob.data.polygons) > a.triangles:
    mod = ob.modifiers.new("Dec", "DECIMATE")
    mod.ratio = a.triangles / len(ob.data.polygons)
    bpy.ops.object.modifier_apply(modifier=mod.name)

# contrôle : arêtes non-manifold
bm = bmesh.new()
bm.from_mesh(ob.data)
nm = sum(1 for e in bm.edges if not e.is_manifold)
bm.free()
dims = ob.dimensions
print(f"Final : {len(ob.data.polygons)} faces | {dims.x:.1f} x {dims.y:.1f} x {dims.z:.1f} mm"
      f" | arêtes non-manifold : {nm}", flush=True)

out = os.path.abspath(a.out)
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.ops.wm.stl_export(filepath=out + ".stl", export_selected_objects=True, ascii_format=False)
print("Écrit :", out + ".stl", flush=True)

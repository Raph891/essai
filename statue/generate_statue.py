"""Génère une statue de hibou sur socle « X2D », imprimable sur Bambu Lab X2D.

Modélisation par champs de distance (SDF) + marching cubes => maillage étanche.
Unités : millimètres, Z vers le haut, face avant vers -Y.

Usage : python3 generate_statue.py [--res 0.4] [--scale 1.0]
Sortie : hibou_x2d.stl (dans le même dossier)
"""
import argparse
import os

import numpy as np
import trimesh
from skimage import measure


# ---------- primitives SDF ----------
def ellipsoid(p, c, r):
    q = (p - np.array(c)) / np.array(r)
    return (np.linalg.norm(q, axis=-1) - 1.0) * min(r)


def sphere(p, c, r):
    return np.linalg.norm(p - np.array(c), axis=-1) - r


def round_box(p, c, half, rad):
    q = np.abs(p - np.array(c)) - (np.array(half) - rad)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - rad


def capsule(p, a, b, r):
    a, b = np.array(a), np.array(b)
    pa, ba = p - a, b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(pa - h[..., None] * ba, axis=-1) - r


def union(*d):
    return np.minimum.reduce(d)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def subtract(a, b):
    return np.maximum(a, -b)


# ---------- texte « X2D » en relief (plan X-Z, extrudé en Y) ----------
def bar2d(x, z, x0, z0, x1, z1, w):
    """Segment épais en 2D (distance)."""
    px, pz = x - x0, z - z0
    bx, bz = x1 - x0, z1 - z0
    h = np.clip((px * bx + pz * bz) / (bx * bx + bz * bz), 0, 1)
    return np.hypot(px - h * bx, pz - h * bz) - w


def text_x2d(p, y_face, depth, z_mid, height):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    s = height / 2.0          # demi-hauteur de lettre
    w = height * 0.09         # demi-épaisseur de trait
    gap = height * 0.95       # pas entre lettres
    lo, hi = z_mid - s, z_mid + s

    # X
    cx = -gap
    dx = union(bar2d(x, z, cx - s * 0.6, lo, cx + s * 0.6, hi, w),
               bar2d(x, z, cx - s * 0.6, hi, cx + s * 0.6, lo, w))
    # 2
    cx = 0.0
    l, r = cx - s * 0.55, cx + s * 0.55
    d2 = union(bar2d(x, z, l, hi, r, hi, w),
               bar2d(x, z, r, hi, r, z_mid, w),
               bar2d(x, z, r, z_mid, l, z_mid, w),
               bar2d(x, z, l, z_mid, l, lo, w),
               bar2d(x, z, l, lo, r, lo, w))
    # D
    cx = gap
    l = cx - s * 0.55
    ring = np.abs(np.hypot((x - l) / 1.1, z - z_mid) - s) - w
    ring = np.where(x >= l, ring, 1e3)
    dd = union(bar2d(x, z, l, lo, l, hi, w), ring)

    d2d = union(dx, d2, dd)
    # extrusion : de l'intérieur du socle jusqu'à y_face - depth
    dy = np.abs(y - (y_face - depth / 2 + 0.5)) - (depth / 2 + 0.5)
    return np.maximum(d2d, dy)


# ---------- la statue ----------
def statue_sdf(p):
    # Socle arrondi
    base_h = 16.0
    base = round_box(p, (0, 0, base_h / 2), (36, 36, base_h / 2), 3.0)
    # Chanfrein décoratif : marche supérieure
    step = round_box(p, (0, 0, base_h + 1.5), (31, 31, 1.5), 1.2)
    base = union(base, step)
    top = base_h + 3.0

    # Corps + tête
    body = ellipsoid(p, (0, 0, top + 31), (24, 21, 32))
    head = ellipsoid(p, (0, -1, top + 70), (22, 19, 17))
    owl = smin(body, head, 7.0)

    # Aigrettes (oreilles)
    for sx in (-1, 1):
        ear = capsule(p, (sx * 12, 0, top + 80), (sx * 18, 2, top + 93), 3.2)
        owl = smin(owl, ear, 4.0)

    # Ailes repliées
    for sx in (-1, 1):
        wing = ellipsoid(p, (sx * 19.5, 3, top + 30), (7, 15, 25))
        owl = smin(owl, wing, 2.0)

    # Plumage du ventre : rangées d'écailles creusées
    for row, zz in enumerate(np.arange(top + 14, top + 48, 6.0)):
        offs = 3.0 if row % 2 else 0.0
        for xx in np.arange(-12 + offs, 13, 6.0):
            # point sur la surface avant de l'ellipsoïde du corps
            nz = (zz - (top + 31)) / 32
            nx = xx / 24
            k = max(1 - nx * nx - nz * nz, 0.05)
            yy = -21 * np.sqrt(k)
            owl = subtract(owl, sphere(p, (xx, yy - 2.2, zz - 1.2), 3.0))

    # Masque facial et yeux
    for sx in (-1, 1):
        socket = sphere(p, (sx * 9, -21, top + 71), 8.5)
        owl = subtract(owl, socket)
        rim = np.abs(sphere(p, (sx * 9, -18.5, top + 71), 9.0)) - 0.9
        rim = np.maximum(rim, -(p[..., 1] + 14))  # anneau visible seulement à l'avant
        owl = union(owl, np.maximum(rim, head - 0.5))
        eye = sphere(p, (sx * 9, -12.5, top + 71), 6.0)
        owl = union(owl, eye)
        pupil = sphere(p, (sx * 9, -15.5, top + 71), 3.2)
        owl = union(owl, pupil)

    # Bec
    beak = capsule(p, (0, -17, top + 68), (0, -19.5, top + 61), 2.4)
    owl = smin(owl, beak, 1.5)

    # Pattes / serres posées sur le socle
    for sx in (-1, 1):
        for t in (-1, 0, 1):
            claw = capsule(p, (sx * 8, -10, top + 2.5),
                           (sx * 8 + t * 3.0, -20, top + 1.8), 2.0)
            owl = smin(owl, claw, 1.5)

    statue = smin(base, owl, 5.0)

    # Texte X2D en relief sur la face avant du socle
    txt = text_x2d(p, y_face=-36.0, depth=1.2, z_mid=base_h / 2, height=9.0)
    return union(statue, txt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", type=float, default=0.4, help="taille de voxel (mm)")
    ap.add_argument("--scale", type=float, default=1.0, help="facteur d'échelle")
    args = ap.parse_args()

    r = args.res
    xs = np.arange(-40, 40 + r, r)
    ys = np.arange(-40, 40 + r, r)
    zs = np.arange(-2, 118 + r, r)
    vol = np.empty((len(xs), len(ys), len(zs)), dtype=np.float32)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    for k, z in enumerate(zs):  # tranche par tranche pour limiter la mémoire
        p = np.stack([X, Y, np.full_like(X, z)], axis=-1)
        vol[:, :, k] = statue_sdf(p)

    verts, faces, _, _ = measure.marching_cubes(vol, 0.0, spacing=(r, r, r))
    verts += np.array([xs[0], ys[0], zs[0]])
    mesh = trimesh.Trimesh(verts, faces[:, ::-1], process=True)  # normales sortantes
    mesh.update_faces(mesh.nondegenerate_faces())
    mesh.remove_unreferenced_vertices()
    trimesh.repair.fix_normals(mesh)
    mesh.apply_translation([0, 0, -mesh.bounds[0][2]])  # posé sur le plateau
    if args.scale != 1.0:
        mesh.apply_scale(args.scale)

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hibou_x2d.stl")
    mesh.export(out)
    ext = mesh.extents
    print(f"Écrit : {out}")
    print(f"Dimensions : {ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} mm")
    print(f"Triangles : {len(mesh.faces)}  | étanche : {mesh.is_watertight}"
          f"  | volume : {mesh.volume / 1000:.1f} cm³")


if __name__ == "__main__":
    main()

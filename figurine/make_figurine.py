"""Figurine chibi multicolore générée par SDF (signed distance fields).

Sortie : un STL par couleur dans ./stl/ (à importer ensemble dans Bambu Studio
comme "un seul objet avec plusieurs pièces").
Unités : mm. Z vers le haut, la figurine regarde vers -Y.
"""
import os
import numpy as np
import trimesh
from skimage import measure

RES = 0.3  # taille du voxel en mm
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stl")

# ---------------------------------------------------------------- grille
xs = np.arange(-33.07, 33 + RES, RES, dtype=np.float32)
ys = np.arange(-33.11, 33 + RES, RES, dtype=np.float32)
zs = np.arange(-1.13, 99 + RES, RES, dtype=np.float32)
X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")


# ---------------------------------------------------------------- primitives
def length(*c):
    return np.sqrt(sum(ci * ci for ci in c))


def sphere(c, r):
    return length(X - c[0], Y - c[1], Z - c[2]) - r


def ellipsoid(c, r):
    px, py, pz = (X - c[0]) / r[0], (Y - c[1]) / r[1], (Z - c[2]) / r[2]
    k0 = length(px, py, pz)
    k1 = length(px / r[0], py / r[1], pz / r[2])
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)


def capsule(a, b, r, P=None):
    px, py, pz = (X, Y, Z) if P is None else P
    a, b = np.asarray(a, np.float32), np.asarray(b, np.float32)
    ba = b - a
    pax, pay, paz = px - a[0], py - a[1], pz - a[2]
    h = np.clip((pax * ba[0] + pay * ba[1] + paz * ba[2]) / ba.dot(ba), 0, 1)
    return length(pax - ba[0] * h, pay - ba[1] * h, paz - ba[2] * h) - r


def cyl_z(c, r, z0, z1):
    d_r = length(X - c[0], Y - c[1]) - r
    d_z = np.maximum(z0 - Z, Z - z1)
    out = length(np.maximum(d_r, 0), np.maximum(d_z, 0))
    return out + np.minimum(np.maximum(d_r, d_z), 0)


def torus_z(c, R, r):
    q = length(X - c[0], Y - c[1]) - R
    return length(q, Z - c[2]) - r


def round_box_local(lx, ly, lz, half, rad):
    qx, qy, qz = np.abs(lx) - half[0] + rad, np.abs(ly) - half[1] + rad, np.abs(lz) - half[2] + rad
    out = length(np.maximum(qx, 0), np.maximum(qy, 0), np.maximum(qz, 0))
    return out + np.minimum(np.maximum(qx, np.maximum(qy, qz)), 0) - rad


def rot_x(deg):
    t = np.radians(deg)
    return np.array([[1, 0, 0], [0, np.cos(t), -np.sin(t)], [0, np.sin(t), np.cos(t)]], np.float32)


def rot_z(deg):
    t = np.radians(deg)
    return np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]], np.float32)


def to_local(c, R):
    qx, qy, qz = X - c[0], Y - c[1], Z - c[2]
    # local = R^T q
    return (R[0, 0] * qx + R[1, 0] * qy + R[2, 0] * qz,
            R[0, 1] * qx + R[1, 1] * qy + R[2, 1] * qz,
            R[0, 2] * qx + R[1, 2] * qy + R[2, 2] * qz)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def shell(d_surface, inner, outer):
    """Couche qui épouse une surface : de -inner (dedans) à +outer (dehors)."""
    return np.maximum(d_surface - outer, -inner - d_surface)


def capsule2d(u, v, a, b, r):
    a, b = np.asarray(a, np.float32), np.asarray(b, np.float32)
    ba = b - a
    pu, pv = u - a[0], v - a[1]
    h = np.clip((pu * ba[0] + pv * ba[1]) / ba.dot(ba), 0, 1)
    return length(pu - ba[0] * h, pv - ba[1] * h) - r


# ---------------------------------------------------------------- tête
print("tête...")
ax = np.abs(X)
front = Y  # masque : face avant seulement
# visage rond et plein, mâchoire large
head = ellipsoid((0, 0.5, 76), (17.5, 16, 17.5))
head = smin(head, ellipsoid((0, -3.0, 68.5), (15.5, 12.8, 10)), 3)

# cheveux courts, tempes dégarnies, un peu de volume devant
temple_recess = 2.8 * smoothstep(3.5, 9.0, ax) * (1 - smoothstep(11, 15, ax))
hair_line = 81.0 + 6.5 * (-Y / 16) + temple_recess * (-Y / 16) - 3.5 * smoothstep(11, 16, ax)
hair_noise = (np.sin(4.3 * X + 0.4) * np.sin(4.1 * Y + 1.3) * np.sin(3.7 * Z)).astype(np.float32)
hair_shape = smin(head - 1.1, ellipsoid((0, -2.0, 86.5), (14.5, 14.5, 9.5)), 2.5) - 0.15 * hair_noise
hair = np.maximum(hair_shape, hair_line - Z)
hair = np.maximum(hair, -(head + 0.5))

# barbe courte et taillée qui suit la mâchoire, joues dégagées
cheek_line = 70.0 + 7.5 * smoothstep(6, 15.5, ax)
beard_noise = (np.sin(3.6 * X + 0.9 * np.sin(1.1 * Z)) * np.sin(1.3 * Z + 0.7 * X)).astype(np.float32)
beard_shape = smin(head - 1.0, ellipsoid((0, -8.5, 61.8), (10.5, 7.2, 6.0)), 2.5) - 0.18 * beard_noise
beard = np.maximum(beard_shape, np.maximum(Z - cheek_line, Y - 4))
beard = np.maximum(beard, -(head + 0.5))
# poils gris sur le menton (poivre et sel)
grey_beard = np.maximum(beard_shape + 0.05, np.maximum(
    length((X - 0.5) / 5.5, (Z - 58.5) / 3.2) - 1.0 + 0.35 * np.sin(5.0 * X) * np.sin(4.0 * Z), Y + 2))

nose = smin(ellipsoid((0, -16.4, 72.8), (3.0, 3.3, 4.4)), sphere((0, -18.6, 70.4), 2.3), 1.2)
ears = np.minimum(ellipsoid((17.6, 1, 75), (2.4, 3.6, 4.8)), ellipsoid((-17.6, 1, 75), (2.4, 3.6, 4.8)))
neck = cyl_z((0, 0), 7.5, 53, 63)

# yeux en amande, un peu petits, paupières lourdes
eye2d = np.minimum(length((X - 6.2) / 1.75, (Z - 76.6) / 1.15), length((X + 6.2) / 1.75, (Z - 76.6) / 1.15)) - 1.0
eyes = np.maximum(np.maximum(eye2d, shell(head, 0.6, 0.35)), front)
lid2d = np.minimum(capsule2d(X, Z, (4.3, 77.9), (8.3, 77.9), 0.7), capsule2d(X, Z, (-4.3, 77.9), (-8.3, 77.9), 0.7))
lids = np.maximum(np.maximum(lid2d, shell(head, 0.5, 0.7)), front)
# sourcils épais, bas et droits
brow2d = np.minimum(capsule2d(X, Z, (2.6, 80.6), (9.8, 80.6), 1.1), capsule2d(X, Z, (-2.6, 80.6), (-9.8, 80.6), 1.1))
brows = np.maximum(np.maximum(brow2d, shell(head, 0.5, 1.0)), front)
# lunettes rondes fines (métal)
ring2d = np.minimum(np.abs(length(X - 6.2, Z - 76.6) - 4.6), np.abs(length(X + 6.2, Z - 76.6) - 4.6)) - 0.55
bridge2d = capsule2d(X, Z, (-1.7, 77.6), (1.7, 77.6), 0.5)
glasses = np.maximum(np.maximum(np.minimum(ring2d, bridge2d), shell(head, 0.4, 2.0)), front + 2)
temple = np.maximum(np.maximum(np.abs(Z - 77.6) - 0.5, shell(head, 0.4, 1.1)),
                    np.maximum(10.5 - ax, np.maximum(Y + 1.0, -Y - 13)))

# cigare au coin de la bouche
cig_a, cig_b = np.array([2.8, -13.8, 66.0]), np.array([11.0, -26.0, 63.5])
cdir = (cig_b - cig_a) / np.linalg.norm(cig_b - cig_a)
cigar = capsule(cig_a, cig_b, 1.35)
ash = capsule(cig_b - cdir * 1.6, cig_b + cdir * 0.2, 1.38)
mouth = capsule((-1.5, -15.8, 66.4), (3.0, -15.3, 66.2), 1.0)  # lèvres

# ---------------------------------------------------------------- corps (t-shirt gris col V, short kaki)
print("corps...")
torso = ellipsoid((0, 0.5, 45.5), (18, 14, 14.5))
belly = ellipsoid((0, -3.5, 40), (15, 12, 11))
hips = ellipsoid((0, 0, 33.5), (16, 12.5, 9))
short_legs = np.minimum(capsule((7.8, 0, 31), (8.4, -1.5, 23.0), 7.0), capsule((-7.8, 0, 31), (-8.4, -1.5, 23.0), 7.0))
body = smin(smin(smin(torso, belly, 4), hips, 4), short_legs, 3)
tshirt = np.maximum(body, 35.0 - Z)
shorts = np.maximum(body, Z - 35.0)
# col V : peau visible sur la poitrine
vneck2d = np.maximum(ax - 0.55 * (Z - 50.5), 50.5 - Z)
vneck = np.maximum(np.maximum(vneck2d, shell(torso, 0.8, 0.3)), front)
vneck_rim = np.maximum(np.maximum(np.abs(vneck2d + 0.9) - 0.8, shell(torso, 0.3, 0.6)), np.maximum(front, Z - 59))

legs = np.minimum(capsule((8.2, -1, 24), (8.4, -1.5, 11), 4.7), capsule((-8.2, -1, 24), (-8.4, -1.5, 11), 4.7))
shoe_shape = np.minimum(ellipsoid((8.7, -3.8, 10), (6.3, 10.5, 5.2)), ellipsoid((-8.7, -3.8, 10), (6.3, 10.5, 5.2)))
shoe_shape = np.maximum(shoe_shape, 5.0 - Z)
laces = np.maximum(shoe_shape - 0.4, np.maximum(np.abs(np.mod(Y + 20, 2.0) - 1.0) - 0.35,
                   np.maximum(np.abs(ax - 8.7) - 1.6, np.maximum(-Y - 9.5, Y + 3.5))))
laces = np.maximum(laces, 13.0 - Z)

base = cyl_z((0, 0), 27, 0.0, 5.5)
base = np.maximum(base, (length(X, Y) - 26.0) + (Z - 4.5))

# ---------------------------------------------------------------- bras (manches courtes)
print("bras...")
# bras droit (côté -X) : téléphone
r_sh, r_el, r_wr = np.array([-15, 0.5, 53]), np.array([-20.5, 1.0, 43]), np.array([-13.5, -10.5, 45.0])
# bras gauche (côté +X) : verre + montre
l_sh, l_el, l_wr = np.array([15, 0.5, 53]), np.array([20.5, 1.0, 43]), np.array([13.5, -9.5, 42.5])
sleeves = np.minimum(capsule(r_sh, r_sh + (r_el - r_sh) * 0.55, 5.3), capsule(l_sh, l_sh + (l_el - l_sh) * 0.55, 5.3))
arms = np.minimum(np.minimum(capsule(r_sh, r_el, 4.4), capsule(r_el, r_wr, 4.0)),
                  np.minimum(capsule(l_sh, l_el, 4.4), capsule(l_el, l_wr, 4.0)))

gc = (12.2, -16.6)
glass_out = cyl_z(gc, 4.3, 38.5, 49.5)
glass = np.maximum(glass_out, -cyl_z(gc, 3.4, 47.6, 51))
glass = smin(glass, cyl_z(gc, 4.6, 38.5, 39.8), 0.4)
glass_ribs = np.maximum(glass_out - 0.35, -(np.abs(np.mod(np.arctan2(Y - gc[1], X - gc[0]) * 4.3, 1.0) - 0.5) - 0.18))
glass_ribs = np.maximum(glass_ribs, np.maximum(40.5 - Z, Z - 48.5))
ang = np.arctan2(Y - gc[1], -(X - gc[0]))
fingers = np.maximum(length(length(X - gc[0], Y - gc[1]) - 4.5, Z - np.clip(Z, 41.0, 46.0)) - 1.15,
                     np.abs(ang + 0.35) - 1.25)
fingers = fingers + 0.35 * np.abs(np.sin(np.pi * (Z - 41.0) / 1.25))
l_hand = smin(sphere((12.0, -12.4, 43.5), 3.9), fingers, 1.2)
fore = l_wr - l_el
watch = capsule(l_el + fore * 0.80, l_el + fore * 0.84, 4.25)
watch = np.minimum(watch, sphere(l_el + fore * 0.82 + np.array([0.0, 0, 3.4]), 1.7))

r_hand = sphere((-11.8, -13.2, 46.2), 3.9)
R_phone = rot_z(12) @ rot_x(-32)
plx, ply, plz = to_local((-10.6, -15.6, 48.6), R_phone)
phone = round_box_local(plx, ply, plz, (3.4, 0.75, 6.6), 0.6)
cam = round_box_local(plx + 1.6, ply + 0.75, plz - 4.4, (1.3, 0.45, 1.3), 0.4)

skin_arms = smin(smin(r_hand, l_hand, 0.1), arms, 1.2)

# ---------------------------------------------------------------- assemblage (4 couleurs)
# (nom, sdf, couleur) – ordre = priorité décroissante
parts = [
    ("yeux", eyes, "noir"),
    ("lunettes", glasses, "gris"),
    ("sourcils", brows, "noir"),
    ("paupieres", lids, "peau"),
    ("cendre", ash, "gris"),
    ("cigare", cigar, "noir"),
    ("nez", nose, "peau"),
    ("camera", cam, "gris"),
    ("telephone", phone, "noir"),
    ("montre", watch, "gris"),
    ("mains_bras", skin_arms, "peau"),
    ("verre", glass, "gris"),
    ("oreilles", ears, "peau"),
    ("cheveux", hair, "noir"),
    ("barbe", beard, "noir"),
    ("branches", temple, "gris"),
    ("tete", head, "peau"),
    ("cou", neck, "peau"),
    ("col_v", vneck, "peau"),
    ("bord_col", vneck_rim, "gris"),
    ("manches", sleeves, "gris"),
    ("tshirt", tshirt, "gris"),
    ("short", shorts, "vert"),
    ("jambes", legs, "peau"),
    ("lacets", laces, "noir"),
    ("chaussures", shoe_shape, "noir"),
    ("socle", base, "noir"),
]

print("découpage des couleurs...")
taken = np.full(X.shape, np.inf, np.float32)
colors = {}
for name, d, col in parts:
    region = np.maximum(d, -taken)
    taken = np.minimum(taken, d)
    colors[col] = region if col not in colors else np.minimum(colors[col], region)

import shutil
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT, exist_ok=True)
order = ["peau", "noir", "gris", "vert"]
meshes = {}
for col in order:
    vol = np.pad(colors[col], 1, constant_values=10.0)
    verts, faces, _, _ = measure.marching_cubes(vol, 0.0, spacing=(RES, RES, RES))
    verts += np.array([xs[0], ys[0], zs[0]]) - RES
    m = trimesh.Trimesh(verts, faces[:, ::-1], process=True)
    comps = [c for c in m.split(only_watertight=False) if abs(c.volume) > 1.0]
    m = trimesh.util.concatenate(comps)
    trimesh.smoothing.filter_taubin(m, iterations=6)
    m.fix_normals()
    meshes[col] = m
    path = os.path.join(OUT, f"figurine_{order.index(col) + 1}_{col}.stl")
    m.export(path)
    print(f"{col:7s} {len(m.faces):8d} faces  watertight={m.is_watertight}  vol={m.volume/1000:.1f} cm3 -> {path}")

allm = trimesh.util.concatenate(list(meshes.values()))
print("bbox mm:", np.round(allm.bounds, 1))

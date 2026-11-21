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
head = ellipsoid((0, 0, 76), (17, 16, 18.5))
head = smin(head, ellipsoid((0, -3.5, 68), (14.5, 12.5, 10)), 3)  # joues / mâchoire
noise = (np.sin(1.9 * X + 0.3) * np.sin(2.1 * Y + 1.1) * np.sin(1.7 * Z + 2.0)).astype(np.float32)

ax = np.abs(X)
# cheveux : coque au-dessus d'une ligne de cheveux (front dégarni)
hair_line = 82.5 + 5.5 * (-Y / 16) - 3.0 * smoothstep(11, 16, ax)
hair_noise = (np.sin(3.1 * X + 0.4) * np.sin(3.3 * Y + 1.3) * np.sin(2.9 * Z)).astype(np.float32)
hair_shape = smin(head - 1.6, ellipsoid((0, 1.5, 84), (16.5, 16, 12.5)), 2) - 0.22 * hair_noise
hair = np.maximum(hair_shape, hair_line - Z)
hair = np.maximum(hair, -(head + 0.5))  # creux à l'intérieur

# barbe : coque + menton
beard_line = 69.6 + 10 * smoothstep(9, 16, ax)
beard_noise = (np.sin(2.7 * X + 0.9 * np.sin(0.8 * Z)) * np.sin(0.9 * Z + 0.5 * X)).astype(np.float32)
beard_shape = smin(head - 1.3, ellipsoid((0, -9.0, 61.0), (10.5, 7.5, 7.0)), 2.5) - 0.28 * beard_noise
beard = np.maximum(beard_shape, np.maximum(Z - beard_line, Y - 3))
beard = np.maximum(beard, -(head + 0.5))

nose = ellipsoid((0, -16.6, 73.3), (2.7, 2.8, 3.4))
ears = np.minimum(ellipsoid((17, 1, 75), (2.2, 3.6, 4.6)), ellipsoid((-17, 1, 75), (2.2, 3.6, 4.6)))
neck = cyl_z((0, 0), 6.5, 53, 63)

front = Y  # masque : face avant seulement
# yeux (petits ovales noirs)
eye2d = np.minimum(length((X - 6.3) / 1.5, (Z - 77) / 2.0), length((X + 6.3) / 1.5, (Z - 77) / 2.0)) - 1.0
eyes = np.maximum(np.maximum(eye2d, shell(head, 0.6, 0.5)), front)
# sourcils épais
brow2d = np.minimum(capsule2d(X, Z, (3.0, 82.6), (9.8, 82.0), 1.15), capsule2d(X, Z, (-3.0, 82.6), (-9.8, 82.0), 1.15))
brows = np.maximum(np.maximum(brow2d, shell(head, 0.5, 1.1)), front)
# lunettes rondes métal
ring2d = np.minimum(np.abs(length(X - 6.4, Z - 77.2) - 4.7), np.abs(length(X + 6.4, Z - 77.2) - 4.7)) - 0.75
bridge2d = capsule2d(X, Z, (-1.8, 78.3), (1.8, 78.3), 0.6)
lens = np.maximum(np.maximum(np.minimum(ring2d, bridge2d), shell(head, 0.4, 2.1)), front + 2)
temple = np.maximum(np.maximum(np.abs(Z - 78.2) - 0.6, shell(head, 0.4, 1.3)),
                    np.maximum(10.5 - ax, np.maximum(Y + 1.0, -Y - 13)))
glasses = lens

# cigare
cig_a, cig_b = np.array([2.5, -13.5, 66.3]), np.array([11.5, -26.0, 63.8])
cigar = capsule(cig_a, cig_b, 1.35)
tip = cig_b + (cig_b - cig_a) / np.linalg.norm(cig_b - cig_a) * 0.2
ash = capsule(cig_b - (cig_b - cig_a) / np.linalg.norm(cig_b - cig_a) * 1.6, tip, 1.36)

# ---------------------------------------------------------------- corps
print("corps...")
torso = ellipsoid((0, 0, 45), (17, 13.5, 14.5))
hips = ellipsoid((0, 0, 33.5), (15.5, 12.5, 9))
short_legs = np.minimum(capsule((7.6, 0, 31), (8, -1, 23.5), 6.6), capsule((-7.6, 0, 31), (-8, -1, 23.5), 6.6))
body = smin(smin(torso, hips, 4), short_legs, 3)
sweater_body = np.maximum(body, 35.0 - Z)
shorts = np.maximum(body, Z - 35.0)
collar = torus_z((0, 0, 58.6), 6.8, 1.7)

legs = np.minimum(capsule((8, -0.5, 25), (8.3, -1.5, 11), 4.6), capsule((-8, -0.5, 25), (-8.3, -1.5, 11), 4.6))
shoe_shape = np.minimum(ellipsoid((8.6, -3.8, 10), (6.2, 10.5, 5.2)), ellipsoid((-8.6, -3.8, 10), (6.2, 10.5, 5.2)))
shoe_shape = np.maximum(shoe_shape, 5.0 - Z)
sole = np.maximum(shoe_shape, Z - 7.0)
shoes = np.maximum(shoe_shape, 7.0 - Z)

# socle arrondi
base = cyl_z((0, 0), 27, 0.0, 5.5)
base = np.maximum(base, length(X, Y) - 27.0 + 0)
base_r = length(X, Y)
base = np.maximum(base, (base_r - 26.0) + (Z - 4.5) - 0.0)  # chanfrein du haut

# ---------------------------------------------------------------- bras
print("bras...")
# bras droit (côté -X) : verre de whisky
r_sh, r_el, r_wr = (-14, 0.5, 53), (-19.5, 1.0, 43), (-13.5, -9.5, 42.5)
sleeves = np.minimum(capsule(r_sh, r_el, 4.7), capsule(r_el, r_wr, 4.3))
ang = np.arctan2(Y + 16.6, X + 12.2)
fingers = np.maximum(length(length(X + 12.2, Y + 16.6) - 4.5, np.abs(np.mod(Z - 41.2, 2.3) - 1.15) * 0 + (Z - np.clip(Z, 41.0, 46.0))) - 1.15,
                     np.abs(ang + 0.35) - 1.25)
fingers = fingers + 0.35 * np.abs(np.sin(np.pi * (Z - 41.0) / 1.25))  # 4 doigts
r_hand = smin(sphere((-12.0, -12.4, 43.5), 3.9), fingers, 1.2)
glass_out = cyl_z((-12.2, -16.6), 4.3, 38.5, 49.5)
glass_in = cyl_z((-12.2, -16.6), 3.4, 47.6, 51)
glass = np.maximum(glass_out, -glass_in)
whisky = np.maximum(cyl_z((-12.2, -16.6), 3.45, 40, 47.6), glass_out + 0.5)
glass = smin(glass, cyl_z((-12.2, -16.6), 4.6, 38.5, 39.8), 0.4)  # pied du verre

# bras gauche (côté +X) : téléphone + montre
l_sh, l_el, l_wr = np.array([14, 0.5, 53]), np.array([19.5, 1.0, 43]), np.array([12.5, -10.5, 45.0])
fore = l_wr - l_el
sleeves = np.minimum(sleeves, capsule(l_sh, l_el, 4.7))
sleeves = np.minimum(sleeves, capsule(l_el, l_el + fore * 0.55, 4.3))
l_forearm_skin = capsule(l_el + fore * 0.5, l_wr, 3.4)
watch = capsule(l_el + fore * 0.80, l_el + fore * 0.83, 3.55)
watch_face = sphere(l_el + fore * 0.815 + np.array([0.0, 0, 3.0]), 1.5)
watch = np.minimum(watch, watch_face)
l_hand = sphere((11.8, -13.2, 46.2), 3.9)

R_phone = rot_z(-12) @ rot_x(-32)
ph_c = (10.6, -15.6, 48.6)
plx, ply, plz = to_local(ph_c, R_phone)
phone = round_box_local(plx, ply, plz, (3.4, 0.75, 6.6), 0.6)
cam = round_box_local(plx - 1.6, ply + 0.75, plz - 4.4, (1.3, 0.45, 1.3), 0.4)

hands = smin(smin(r_hand, l_hand, 0.1), l_forearm_skin, 1.5)

# ---------------------------------------------------------------- assemblage
# (nom, sdf, couleur) – ordre = priorité décroissante
parts = [
    ("yeux", eyes, "noir"),
    ("lunettes", glasses, "gris"),
    ("sourcils", brows, "marron"),
    ("cendre", ash, "gris"),
    ("cigare", cigar, "marron"),
    ("nez", nose, "peau"),
    ("camera", cam, "gris"),
    ("telephone", phone, "noir"),
    ("montre", watch, "gris"),
    ("whisky", whisky, "marron"),
    ("verre", glass, "gris"),
    ("mains", hands, "peau"),
    ("col", collar, "noir"),
    ("oreilles", ears, "peau"),
    ("cheveux", hair, "marron"),
    ("barbe", beard, "marron"),
    ("branches", temple, "gris"),
    ("tete", head, "peau"),
    ("cou", neck, "peau"),
    ("manches", sleeves, "noir"),
    ("pull", sweater_body, "noir"),
    ("short", shorts, "vert"),
    ("jambes", legs, "peau"),
    ("semelles", sole, "gris"),
    ("chaussures", shoes, "noir"),
    ("socle", base, "gris"),
]

print("découpage des couleurs...")
taken = np.full(X.shape, np.inf, np.float32)
colors = {}
for name, d, col in parts:
    region = np.maximum(d, -taken)
    taken = np.minimum(taken, d)
    colors[col] = region if col not in colors else np.minimum(colors[col], region)

os.makedirs(OUT, exist_ok=True)
order = ["peau", "noir", "marron", "vert", "gris"]
meshes = {}
for col in order:
    vol = colors[col]
    vol = np.pad(vol, 1, constant_values=10.0)
    verts, faces, _, _ = measure.marching_cubes(vol, 0.0, spacing=(RES, RES, RES))
    verts += np.array([xs[0], ys[0], zs[0]]) - RES
    m = trimesh.Trimesh(verts, faces[:, ::-1], process=True)
    # supprime les miettes isolées (< 1 mm3)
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

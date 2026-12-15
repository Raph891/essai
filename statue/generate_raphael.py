"""Figurine low-poly « RAPHAEL » (sombrero, poncho, maracas) pour Bambu Lab X2D.

Modélisation SDF + marching cubes, puis décimation pour l'effet facetté low-poly.
Trois groupes sont maillés séparément puis fusionnés (booléen manifold) :
  - corps   : forte décimation (grandes facettes)
  - détails : tête, lunettes, cheveux, mains, franges, maracas (décimation légère)
  - socle   : socle + texte « RAPHAEL » (pas de décimation)
Unités : mm, Z vers le haut, face avant vers -Y.

Usage : python3 generate_raphael.py [--name RAPHAEL] [--scale 1.0] [--facettes 9000]
"""
import argparse
import os

import manifold3d as mf
import numpy as np
import trimesh
from skimage import measure


# ---------------- primitives SDF ----------------
def V(*a):
    return np.array(a, dtype=np.float64)


def ellipsoid(p, c, r):
    q = (p - V(*c)) / V(*r)
    return (np.linalg.norm(q, axis=-1) - 1.0) * min(r)


def sphere(p, c, r):
    return np.linalg.norm(p - V(*c), axis=-1) - r


def capsule(p, a, b, r):
    a, b = V(*a), V(*b)
    pa, ba = p - a, b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(pa - h[..., None] * ba, axis=-1) - r


def cone_capsule(p, a, b, ra, rb):
    """Capsule à rayon variable (approximation)."""
    a, b = V(*a), V(*b)
    pa, ba = p - a, b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(pa - h[..., None] * ba, axis=-1) - (ra + (rb - ra) * h)


def round_box(p, c, half, rad):
    q = np.abs(p - V(*c)) - (V(*half) - rad)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - rad


def torus_z(p, c, R, r):
    q = p - V(*c)
    return np.hypot(np.hypot(q[..., 0], q[..., 1]) - R, q[..., 2]) - r


def union(*d):
    out = d[0]
    for x in d[1:]:
        out = np.minimum(out, x)
    return out


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def sub(a, b):
    return np.maximum(a, -b)


def rot_x(p, c, ang_deg):
    """Coordonnées locales d'un repère tourné de ang autour de X, origine c."""
    a = np.radians(ang_deg)
    q = p - V(*c)
    y = q[..., 1] * np.cos(a) + q[..., 2] * np.sin(a)
    z = -q[..., 1] * np.sin(a) + q[..., 2] * np.cos(a)
    return np.stack([q[..., 0], y, z], axis=-1)


# ---------------- dimensions générales ----------------
BASE_TOP = 18.0
POncho_TOP, PONCHO_HEM = 124.0, 74.0
PONCHO_R_TOP, PONCHO_R_HEM, PONCHO_Y = 21.0, 44.0, 0.72
HEAD_C, HEAD_R = (0, -1, 139), (12.5, 13, 15)
HAT_C, HAT_TILT = (0, 2, 148.5), -12.0
HEAD_S, HEAD_ANCHOR = 1.3, (0, -1, 127)   # grosse tête façon caricature

S1, E1, W1 = (-26, 0, 116), (-44, -6, 106), (-56, -12, 104)   # bras tendu
S2, E2, W2 = (26, 0, 116), (48, -5, 112), (62, -10, 124)      # bras levé
SLEEVE2 = (42, -4, 113)


def head_local(p):
    """Repère agrandi de la tête : les distances obtenues sont à multiplier par HEAD_S."""
    a = V(*HEAD_ANCHOR)
    return (p - a) / HEAD_S + a


def poncho_shell(p):
    x, y, z = p[..., 0], p[..., 1] / PONCHO_Y, p[..., 2]
    t = np.clip((POncho_TOP - z) / (POncho_TOP - PONCHO_HEM), 0, 1)
    R = PONCHO_R_TOP + (PONCHO_R_HEM - PONCHO_R_TOP) * t
    side = (np.hypot(x, y) - R) * 0.88
    d = np.maximum(np.maximum(side, z - POncho_TOP), PONCHO_HEM - z) * PONCHO_Y
    return d


# ---------------- groupe 1 : corps (low-poly fort) ----------------
def body_sdf(p):
    z = p[..., 2]
    # Jambes + bottes
    d = 1e3
    for sx in (-1, 1):
        leg = cone_capsule(p, (sx * 12, -1, 80), (sx * 15.5, -2, 30), 10.5, 8.5)
        boot = ellipsoid(p, (sx * 16, -6, 24), (9.5, 14, 7.5))
        sole = round_box(p, (sx * 16, -6.5, 20), (9.5, 14, 2.6), 1.5)
        d = union(d, smin(leg, union(boot, sole), 3.0))
    d = np.maximum(d, BASE_TOP - 0.8 - z)  # coupé juste sous le dessus du socle
    hips = ellipsoid(p, (0, 0, 80), (22, 14, 10))
    d = smin(d, hips, 3.0)

    # Poncho + épaules + manches drapées
    po = poncho_shell(p)
    po = smin(po, ellipsoid(p, (0, 0, 117), (30, 16, 9)), 6.0)
    po = smin(po, capsule(p, S1, E1, 9.0), 5.0)
    po = smin(po, capsule(p, S2, SLEEVE2, 9.0), 5.0)
    # Bandes décoratives en relief
    for zi in (80.0, 84.5, 95.0, 99.5, 109.0):
        po = union(po, np.maximum(po - 1.3, np.abs(z - zi) - 1.1))
    # Col
    po = union(po, torus_z(p, (0, -1, 124.5), 9.0, 2.4))
    d = union(d, po)

    # Avant-bras
    d = union(d, cone_capsule(p, E1, W1, 6.0, 4.6))
    d = union(d, cone_capsule(p, E2, W2, 6.0, 4.6))
    d = union(d, capsule(p, SLEEVE2, E2, 6.5))

    # Cou
    d = union(d, capsule(p, (0, -1, 118), (0, -1, 131), 7.5))

    # Sombrero (incliné vers l'arrière pour dégager le visage)
    q = rot_x(head_local(p), HAT_C, HAT_TILT)
    r = np.hypot(q[..., 0], q[..., 1])
    h = 0.0075 * np.maximum(r - 17, 0) ** 2
    brim = np.maximum(np.abs(q[..., 2] - h) - 1.5, r - 40)
    rim = np.hypot(r - 39.5, q[..., 2] - (0.0075 * 22.5 ** 2 + 0.5)) - 2.2
    crown = np.maximum(ellipsoid(q, (0, 0, 1), (16.5, 16.5, 20)), -q[..., 2])
    band = np.maximum(np.hypot(q[..., 0], q[..., 1]) - 17.6, np.abs(q[..., 2] - 2.5) - 2.5)
    hat = union(brim, rim, smin(crown, band, 1.0))
    d = union(d, hat * HEAD_S)
    return d


# ---------------- groupe 2 : détails ----------------
def rrect2d(u, v, hu, hv, rad):
    qu, qv = np.abs(u) - (hu - rad), np.abs(v) - (hv - rad)
    return np.hypot(np.maximum(qu, 0), np.maximum(qv, 0)) + np.minimum(np.maximum(qu, qv), 0) - rad


def face_sdf(p):
    """Tête complète (repère local non agrandi)."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    # Tête + mâchoire barbue
    head = ellipsoid(p, HEAD_C, HEAD_R)
    beard = ellipsoid(p, (0, -5, 132), (12, 10, 9.5))
    d = smin(head, beard, 4.0)
    # Oreilles
    for sx in (-1, 1):
        d = smin(d, ellipsoid(p, (sx * 12.6, -1, 139), (2.6, 4, 5)), 1.0)
    # Nez
    d = smin(d, ellipsoid(p, (0, -14.4, 138.3), (2.3, 2.6, 3.8)), 1.2)
    # Yeux (orbites + globes) et sourcils
    for sx in (-1, 1):
        d = sub(d, ellipsoid(p, (sx * 5.2, -14.6, 142), (2.6, 2.0, 1.6)))
        d = union(d, ellipsoid(p, (sx * 5.2, -12.6, 142), (1.6, 1.4, 1.2)))
        d = union(d, capsule(p, (sx * 2.8, -14.0, 145.6), (sx * 8.0, -12.6, 146.2), 0.9))
    # Moustache + sourire
    for sx in (-1, 1):
        d = union(d, capsule(p, (sx * 0.5, -15.0, 135.6), (sx * 4.5, -13.6, 134.3), 1.2))
        d = sub(d, capsule(p, (sx * 0.3, -14.8, 132.6), (sx * 4.0, -13.6, 133.4), 0.75))
    # Texture de barbe : petites bosses
    rng = np.random.default_rng(7)
    for _ in range(14):  # quelques mèches de barbe, discrètes
        a = rng.uniform(-1.1, 1.1)
        zz = rng.uniform(125.5, 131)
        px, py = 10.0 * np.sin(a), -5 - 8.6 * np.cos(a)
        d = smin(d, ellipsoid(p, (px, py, zz), (1.8, 1.4, 2.4)), 1.2)

    # Lunettes
    lens_y = -15.3
    for sx in (-1, 1):
        fr = np.abs(rrect2d(x - sx * 5.6, z - 142.2, 4.6, 3.7, 1.6)) - 0.7
        d = union(d, np.maximum(fr, np.abs(y - lens_y) - 0.8))
        d = union(d, capsule(p, (sx * 10.0, lens_y + 0.4, 143), (sx * 12.9, -2, 142.5), 0.8))
    d = union(d, capsule(p, (-1.2, lens_y, 143.3), (1.2, lens_y, 143.3), 0.75))

    # Cheveux bouclés (côtés, arrière, mèches sur le front)
    rng = np.random.default_rng(3)
    for _ in range(55):
        th = rng.uniform(-0.2 * np.pi, 1.2 * np.pi)  # côtés/arrière (+Y)
        zz = rng.uniform(133, 153)
        rr = 12.0 + rng.uniform(0, 0.8)
        px, py = rr * np.cos(th), -1 + 12.6 * np.sin(th)
        if py < -5 and zz < 148:
            continue  # ne pas couvrir le visage
        d = smin(d, ellipsoid(p, (px, py, zz), (2.8, 2.8, 2.0)), 1.6)
    for i, xx in enumerate(np.linspace(-8, 8, 5)):
        d = smin(d, ellipsoid(p, (xx, -11.2, 150.5 + (i % 2) * 0.8), (2.6, 2.0, 1.8)), 1.0)
    return d


def detail_sdf(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    d = face_sdf(head_local(p)) * HEAD_S

    # Main ouverte (paume vers le haut) + doigts
    hand = ellipsoid(p, (-61.5, -14.5, 104), (6, 5, 2.3))
    for off in (-3.3, -1.1, 1.1, 3.3):
        hand = union(hand, capsule(p, (-66, -14.5 + off, 104.4),
                                   (-71.5 + abs(off) * 0.6, -14.5 + off * 1.25, 106.5), 1.35))
    hand = union(hand, capsule(p, (-59.5, -19, 104.8), (-62.5, -22.5, 107.5), 1.5))
    # poignet : enfoncé profondément dans l'avant-bras (soudure franche après décimation)
    d = union(d, smin(hand, cone_capsule(p, (-50, -9, 105), (-58, -13, 104), 3.6, 4.2), 1.5))

    # Poing + maraca
    d = union(d, sphere(p, (64, -11, 128), 5.8))
    d = union(d, capsule(p, (64.3, -11.3, 121), (66, -12, 144), 2.3))
    d = union(d, ellipsoid(p, (67, -12.5, 152.5), (6.5, 6.5, 9)))

    # Franges du poncho
    xs, ys = p[..., 0], p[..., 1] / PONCHO_Y
    rho = np.hypot(xs, ys)
    th = np.arctan2(ys, xs)
    N = 72
    f = (th * N / (2 * np.pi)) % 1.0
    d_tan = np.abs(f - 0.5) * (2 * np.pi * rho / N) - 0.75
    d_rad = np.abs(rho - (PONCHO_R_HEM - 2.5)) - 2.0
    d_z = np.abs(z - (PONCHO_HEM - 1.5)) - 7.0   # remonte 5,5 mm dans le poncho
    fringe = np.maximum(np.maximum(d_tan, d_rad), d_z) * PONCHO_Y
    d = union(d, fringe)
    return d


# ---------------- groupe 3 : socle + texte ----------------
LETTERS = {
    "R": [(0, 0, 0, 1), (0, 1, .72, 1), (.72, 1, .9, .84), (.9, .84, .9, .66),
          (.9, .66, .72, .5), (.72, .5, 0, .5), (.45, .5, .92, 0)],
    "A": [(0, 0, .46, 1), (.46, 1, .92, 0), (.2, .38, .72, .38)],
    "P": [(0, 0, 0, 1), (0, 1, .72, 1), (.72, 1, .9, .84), (.9, .84, .9, .66),
          (.9, .66, .72, .5), (.72, .5, 0, .5)],
    "H": [(0, 0, 0, 1), (.9, 0, .9, 1), (0, .5, .9, .5)],
    "E": [(0, 0, 0, 1), (0, 1, .85, 1), (0, .5, .7, .5), (0, 0, .85, 0)],
    "L": [(0, 0, 0, 1), (0, 0, .85, 0)],
    "I": [(.45, 0, .45, 1)],
    "O": [(0, .2, 0, .8), (0, .8, .2, 1), (.2, 1, .7, 1), (.7, 1, .9, .8), (.9, .8, .9, .2),
          (.9, .2, .7, 0), (.7, 0, .2, 0), (.2, 0, 0, .2)],
    "N": [(0, 0, 0, 1), (0, 1, .9, 0), (.9, 0, .9, 1)],
    "M": [(0, 0, 0, 1), (0, 1, .45, .45), (.45, .45, .9, 1), (.9, 1, .9, 0)],
    "S": [(.9, 1, .15, 1), (.15, 1, 0, .85), (0, .85, 0, .65), (0, .65, .15, .5), (.15, .5, .75, .5),
          (.75, .5, .9, .35), (.9, .35, .9, .15), (.9, .15, .75, 0), (.75, 0, 0, 0)],
    "T": [(0, 1, .9, 1), (.45, 1, .45, 0)],
    "U": [(0, 1, 0, .15), (0, .15, .15, 0), (.15, 0, .75, 0), (.75, 0, .9, .15), (.9, .15, .9, 1)],
    "D": [(0, 0, 0, 1), (0, 1, .6, 1), (.6, 1, .9, .7), (.9, .7, .9, .3), (.9, .3, .6, 0), (.6, 0, 0, 0)],
    "C": [(.9, 1, .2, 1), (.2, 1, 0, .8), (0, .8, 0, .2), (0, .2, .2, 0), (.2, 0, .9, 0)],
    "B": [(0, 0, 0, 1), (0, 1, .7, 1), (.7, 1, .85, .85), (.85, .85, .85, .65), (.85, .65, .7, .5),
          (0, .5, .75, .5), (.75, .5, .9, .35), (.9, .35, .9, .15), (.9, .15, .75, 0), (.75, 0, 0, 0)],
    "G": [(.9, .8, .7, 1), (.7, 1, .2, 1), (.2, 1, 0, .8), (0, .8, 0, .2), (0, .2, .2, 0),
          (.2, 0, .9, 0), (.9, 0, .9, .45), (.9, .45, .5, .45)],
    "K": [(0, 0, 0, 1), (0, .45, .9, 1), (.3, .6, .9, 0)],
    "V": [(0, 1, .45, 0), (.45, 0, .9, 1)],
    "Y": [(0, 1, .45, .5), (.9, 1, .45, .5), (.45, .5, .45, 0)],
    "F": [(0, 0, 0, 1), (0, 1, .85, 1), (0, .5, .7, .5)],
    "J": [(.9, 1, .9, .2), (.9, .2, .7, 0), (.7, 0, .2, 0), (.2, 0, 0, .2)],
    "W": [(0, 1, .2, 0), (.2, 0, .45, .6), (.45, .6, .7, 0), (.7, 0, .9, 1)],
    "X": [(0, 0, .9, 1), (0, 1, .9, 0)],
    "Z": [(0, 1, .9, 1), (.9, 1, 0, 0), (0, 0, .9, 0)],
    "Q": [(0, .2, 0, .8), (0, .8, .2, 1), (.2, 1, .7, 1), (.7, 1, .9, .8), (.9, .8, .9, .2),
          (.9, .2, .7, 0), (.7, 0, .2, 0), (.2, 0, 0, .2), (.55, .3, .95, -.05)],
    " ": [],
}


def seg2d(x, z, x0, z0, x1, z1, w):
    px, pz, bx, bz = x - x0, z - z0, x1 - x0, z1 - z0
    h = np.clip((px * bx + pz * bz) / (bx * bx + bz * bz + 1e-9), 0, 1)
    return np.hypot(px - h * bx, pz - h * bz) - w


def base_sdf(p, name, base_hw):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    base = round_box(p, (0, 0, 8), (base_hw, 30, 8), 2.0)
    top = round_box(p, (0, 0, 16.5), (base_hw - 4, 26, 1.5), 1.0)
    d = union(base, top)
    # texte
    hgt, w = 10.0, 1.15
    width = hgt * 0.62
    pitch = width + 2.6
    total = pitch * len(name) - 2.6
    x0 = -total / 2
    t = 1e3
    for i, ch in enumerate(name):
        for (a, b, c, e) in LETTERS.get(ch, []):
            t = np.minimum(t, seg2d(x, z, x0 + i * pitch + a * width, 3 + b * hgt,
                                    x0 + i * pitch + c * width, 3 + e * hgt, w))
    face = -30.0
    t = np.maximum(t, np.abs(y - (face - 0.7 + 0.5)) - (0.7 + 0.5))
    return union(d, t)


# ---------------- maillage ----------------
def mesh_from_sdf(fn, bounds, res):
    (x0, y0, z0), (x1, y1, z1) = bounds
    # décalage irrationnel : évite les échantillons pile sur une surface plane (triangles dégénérés)
    x0, y0, z0 = x0 + 0.0173 * res, y0 + 0.0291 * res, z0 + 0.0137 * res
    xs, ys, zs = np.arange(x0, x1 + res, res), np.arange(y0, y1 + res, res), np.arange(z0, z1 + res, res)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    vol = np.empty((len(xs), len(ys), len(zs)), dtype=np.float32)
    for k, zz in enumerate(zs):
        vol[:, :, k] = fn(np.stack([X, Y, np.full_like(X, zz)], axis=-1))
    vol[0], vol[-1], vol[:, 0], vol[:, -1], vol[:, :, 0], vol[:, :, -1] = (1,) * 6  # fermé
    v, f, _, _ = measure.marching_cubes(vol, 0.0, spacing=(res,) * 3)
    m = trimesh.Trimesh(v + V(x0, y0, z0), f[:, ::-1], process=True)
    return clean(m)


def clean(m):
    """Garde uniquement les morceaux fermés (supprime les miettes)."""
    parts = [c for c in m.split(only_watertight=False) if c.is_watertight and len(c.faces) > 50]
    return trimesh.util.concatenate([orient(c) for c in parts])


def orient(c):
    """Normales vers l'extérieur (volume positif) pour chaque morceau."""
    if c.volume < 0:
        c.invert()
    return c


def decimate(m, target_faces):
    """Décimation par morceau ; on garde l'original si le résultat n'est plus étanche."""
    out = []
    total = len(m.faces)
    for c in m.split(only_watertight=False):
        tgt = max(int(target_faces * len(c.faces) / total), 60)
        d = c.simplify_quadric_decimation(face_count=tgt) if len(c.faces) > tgt else c
        d.merge_vertices()
        out.append(orient(d) if d.is_watertight else orient(c))
    return trimesh.util.concatenate(out)


def to_manifold(m):
    mesh = mf.Mesh(vert_properties=np.asarray(m.vertices, np.float32),
                   tri_verts=np.asarray(m.faces, np.uint32))
    mesh.merge()
    return mf.Manifold(mesh)


def cached(key, build):
    """Évite de recalculer un groupe déjà maillé (cache local, ignoré par git)."""
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache")
    os.makedirs(d, exist_ok=True)
    f = os.path.join(d, key + ".npz")
    if os.path.exists(f):
        z = np.load(f)
        return clean(trimesh.Trimesh(z["v"], z["f"], process=True))
    m = build()
    np.savez(f, v=m.vertices, f=m.faces)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="RAPHAEL", help="texte du socle (A-Z)")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--facettes", type=int, default=7000, help="triangles du corps low-poly")
    args = ap.parse_args()
    name = args.name.upper()
    base_hw = max(52.0, (10 * 0.62 + 2.6) * len(name) / 2 + 8)

    print("Corps…")
    body = decimate(cached("corps", lambda: mesh_from_sdf(
        body_sdf, ((-75, -50, BASE_TOP - 2), (76, 52, 195)), 0.6)), args.facettes)
    print("Détails…")
    det = cached("details", lambda: mesh_from_sdf(detail_sdf, ((-76, -42, 60), (78, 32, 172)), 0.3))
    det = decimate(det, len(det.faces) * 0.25)
    print("Socle…")
    base = mesh_from_sdf(lambda p: base_sdf(p, name, base_hw),
                         ((-base_hw - 2, -33, -1), (base_hw + 2, 32, 20)), 0.3)

    parts = []
    for m in (body, det, base):
        m.merge_vertices()
        mm = to_manifold(m)
        if mm.status() != mf.Error.NoError:
            raise SystemExit(f"Maillage non-manifold : {mm.status()}")
        parts.append(mm)
    res = parts[0] + parts[1] + parts[2]
    # supprime d'éventuelles miettes flottantes
    pieces = sorted(res.decompose(), key=lambda m: -m.volume())
    kept = [m for m in pieces if m.volume() > 2.0]
    if len(pieces) > 1:
        print(f"Morceaux : {len(pieces)} (gardés : {len(kept)}, volumes : "
              f"{[round(m.volume(), 1) for m in kept[:6]]})")
    res = mf.Manifold.compose(kept) if len(kept) > 1 else kept[0]
    out_mesh = res.to_mesh()
    # pas de fusion par position : manifold garde séparés les sommets des arêtes en contact
    mesh = trimesh.Trimesh(out_mesh.vert_properties[:, :3], out_mesh.tri_verts, process=False)
    mesh.apply_translation([0, 0, -mesh.bounds[0][2]])
    if args.scale != 1.0:
        mesh.apply_scale(args.scale)

    here = os.path.dirname(os.path.abspath(__file__))
    stem = f"figurine_{name.lower().replace(' ', '_')}"
    for ext in ("stl", "3mf"):
        mesh.export(os.path.join(here, f"{stem}.{ext}"))
    e = mesh.extents
    print(f"Écrit : {stem}.stl / .3mf")
    print(f"Dimensions : {e[0]:.1f} x {e[1]:.1f} x {e[2]:.1f} mm | triangles : {len(mesh.faces)}"
          f" | étanche : {mesh.is_watertight} | volume : {mesh.volume / 1000:.1f} cm³")


if __name__ == "__main__":
    main()

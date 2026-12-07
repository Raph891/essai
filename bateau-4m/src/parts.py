import numpy as np, math, json
from shapely.geometry import Polygon, LineString, Point, MultiPolygon
from shapely.ops import split
from shapely import affinity
from hull import *

KERF_NOTE = "Kerf laser ~0.2 mm non compensé"
STITCH_STEP, STITCH_IN, STITCH_D = 150.0, 10.0, 3.0
SHAFT_H = 385.0   # hauteur de tableau pour moteur arbre court (S = 15" = 381 mm)
STATIONS = {'C1': 900, 'C2': 2000, 'C3': 3100}

class Part:
    def __init__(s, name, poly, thick, qty, holes=(), marks=(), note=''):
        s.name, s.poly, s.thick, s.qty, s.holes, s.marks, s.note = name, poly, thick, qty, list(holes), list(marks), note
    def orient(s):
        """Tourne la pièce pour que son petit côté soit la largeur (axe Y) et la ramène à l'origine."""
        r = s.poly.minimum_rotated_rectangle; xs, ys = r.exterior.xy
        e = [(xs[i+1]-xs[i], ys[i+1]-ys[i]) for i in range(2)]
        lng = max(e, key=lambda v: math.hypot(*v)); ang = -math.degrees(math.atan2(lng[1], lng[0]))
        c = s.poly.centroid
        tf = lambda g: affinity.rotate(g, ang, origin=c)
        s.poly = tf(s.poly); s.holes = [tf(h) for h in s.holes]; s.marks = [(tf(m[0]), m[1]) for m in s.marks]
        minx, miny, _, _ = s.poly.bounds
        tr = lambda g: affinity.translate(g, -minx, -miny)
        s.poly = tr(s.poly); s.holes = [tr(h) for h in s.holes]; s.marks = [(tr(m[0]), m[1]) for m in s.marks]
        return s
    @property
    def size(s):
        a, b, c, d = s.poly.bounds; return c-a, d-b
    def mirrored(s, name):
        f = lambda g: affinity.scale(g, 1, -1, origin=(0,0))
        p = Part(name, f(s.poly), s.thick, s.qty, [f(h) for h in s.holes], [(f(m[0]), m[1]) for m in s.marks], s.note)
        minx, miny, _, _ = p.poly.bounds
        tr = lambda g: affinity.translate(g, -minx, -miny)
        p.poly = tr(p.poly); p.holes = [tr(h) for h in p.holes]; p.marks = [(tr(m[0]), m[1]) for m in p.marks]
        return p

def puzzle_line(poly, p0, direction):
    """Ligne de coupe en queues d'aronde (joint puzzle) traversant poly en p0, perpendiculaire à direction."""
    d = direction/np.linalg.norm(direction); n = np.array([-d[1], d[0]])
    seg = LineString([p0-n*5000, p0+n*5000]).intersection(poly)
    pts = np.array(seg.coords) if seg.geom_type == 'LineString' else np.array(max(seg.geoms, key=lambda g: g.length).coords)
    s0, s1 = sorted([np.dot(p-p0, n) for p in pts])
    span = s1 - s0; k = max(1, int((span-60)//110)); step = span/(k+1)
    path = [p0 + n*(s0-50)]
    for j in range(k):
        sc = s0 + step*(j+1); sg = 1 if j % 2 == 0 else -1
        for (ss, dd) in [(-12, 0), (-22, 30), (22, 30), (12, 0)]:
            path.append(p0 + n*(sc+ss) + d*dd*sg)
    path.append(p0 + n*(s1+50))
    return LineString(path)

def stitch_holes(poly, edge, skip_ends=40):
    holes = []; L = LineString(edge); total = L.length
    for s in np.arange(skip_ends, total-skip_ends, STITCH_STEP):
        p = np.array(L.interpolate(s).coords[0]); q = np.array(L.interpolate(min(s+1, total)).coords[0])
        t = (q-p)/max(np.linalg.norm(q-p),1e-9); nrm = np.array([-t[1], t[0]])
        for sg in (1, -1):
            c = p + nrm*sg*STITCH_IN
            if poly.buffer(-STITCH_IN+1).contains(Point(c)): holes.append(Point(c).buffer(STITCH_D/2, 16)); break
    return holes

def station_index(P, X):
    return np.interp(X, P[:,0], np.arange(len(P)))

def at(P2, idx):
    i = int(min(idx, len(P2)-2)); f = idx - i
    return P2[i]*(1-f) + P2[i+1]*f

def hull_panels():
    out = []
    spec = {'FOND': (9, 'Fond (demi)'), 'VIRURE_BASSE': (6, 'Virure basse'), 'VIRURE_HAUTE': (6, 'Virure haute')}
    for k, (A, B) in panels().items():
        a, b = develop(A, B)
        poly = Polygon(np.vstack([a, b[::-1]])).buffer(0)
        holes = stitch_holes(poly, a) + stitch_holes(poly, b)
        marks = []
        for sn, X in STATIONS.items():
            ia, ib = station_index(A, X), station_index(B, X)
            if ia < len(A)-1 and ib < len(B)-1:
                marks.append((LineString([at(a, ia), at(b, ib)]), sn))
        # joint puzzle à mi-longueur (décalé selon le panneau pour ne pas aligner les joints)
        shift = {'FOND': 0.47, 'VIRURE_BASSE': 0.53, 'VIRURE_HAUTE': 0.44}[k]
        chord = a[-1]-a[0]; p0 = a[0] + chord*shift; p0 = (p0 + (b[0] + (b[-1]-b[0])*shift))/2
        pieces = sorted(split(poly, puzzle_line(poly, p0, chord)).geoms, key=lambda g: g.centroid.x)
        th, label = spec[k]
        for j, g in enumerate(pieces):
            tag = 'AR' if j == 0 else 'AV'
            p = Part(f'{k}_{tag}_BABORD', g, th, 1,
                     [h for h in holes if g.contains(h)],
                     [(m[0].intersection(g), m[1]) for m in marks if m[0].intersects(g) and m[0].intersection(g).length > 20],
                     f'{label} — morceau {tag}')
            out.append(p.orient())
    return out

def transom():
    c1, c2, sh = [line(n)[0] for n in ('bouchain1', 'bouchain2', 'liston')]
    v = lambda z: (z - c1[2]) / math.cos(RAKE)
    half = [(0, v(c1[2])), (c1[1], v(c1[2])), (c2[1], v(c2[2])), (sh[1], v(sh[2]))]
    notch_h, notch_w = SHAFT_H, 260.0     # découpe moteur arbre court 15" (381 mm) + 4 mm
    pts = half + [(notch_w+60, v(sh[2])), (notch_w, notch_h), (0, notch_h)]
    full = [(x, y) for x, y in pts] + [(-x, y) for x, y in reversed(pts)]
    poly = Polygon(full).buffer(0)
    return Part('TABLEAU', poly, 12, 2, note='Tableau arrière — 2 couches de 12 mm contrecollées (24 mm)').orient()

def section_poly(X, ztop):
    p1, p2, p3 = [section(n, X) for n in ('bouchain1', 'bouchain2', 'liston')]
    pts = [(0, p1[2]), (p1[1], p1[2]), (p2[1], p2[2]), (p3[1], p3[2])]
    poly = Polygon(pts + [(0, p3[2])])
    clip = Polygon([(-10, -100), (2000, -100), (2000, ztop), (-10, ztop)])
    return poly.intersection(clip)

def bulkheads():
    out = []
    b1 = section_poly(STATIONS['C1'], 330)
    out.append(Part('CLOISON_C1_BABORD', b1, 9, 1, note='Cloison banc arrière (caisson étanche) — demi'))
    b2 = section_poly(STATIONS['C2'], 330)
    inner = b2.buffer(-70, join_style=2)
    ring = b2.difference(inner)
    # trous d'anguiller au pied
    z0 = b2.bounds[1]
    for yy in (150, 380):
        ring = ring.difference(Point(yy, z0).buffer(25, 16))
    out.append(Part('CLOISON_C2_BABORD', ring, 9, 1, note='Membrure banc central — demi (évidée)'))
    b3 = section_poly(STATIONS['C3'], 2000)
    out.append(Part('CLOISON_C3_BABORD', b3, 9, 1, note='Cloison avant (caisson étanche) — demi'))
    return [p.orient() for p in out]

def halfwidth_at(X, z):
    p1, p2, p3 = [section(n, X) for n in ('bouchain1', 'bouchain2', 'liston')]
    zs = [p1[2], p2[2], p3[2]]; ys = [p1[1], p2[2] and p2[1], p3[1]]
    return float(np.interp(z, zs, ys))

def seats():
    out = []
    # banc arrière : de x=500 à x=900, à z=330
    xs = np.linspace(500, 900, 9)
    hw = [halfwidth_at(x, 330) - 4 for x in xs]
    poly = Polygon([(x, 0) for x in xs[::-1]] + [(x, w) for x, w in zip(xs, hw)])
    out.append(Part('BANC_AR_BABORD', poly, 12, 1, note='Dessus banc arrière — demi'))
    # banc central : 260 mm de large centré sur C2
    xs = np.linspace(STATIONS['C2']-130, STATIONS['C2']+130, 7)
    hw = [halfwidth_at(x, 330) - 4 for x in xs]
    poly = Polygon([(x, -w) for x, w in zip(xs, hw)] + [(x, w) for x, w in zip(xs[::-1], hw[::-1])])
    out.append(Part('BANC_CENTRAL', poly, 12, 1, note='Banc central (une pièce)'))
    # pont avant : développé entre axe et liston, de C3 à l'étrave
    sh = line('liston', 200); sh = sh[sh[:,0] >= STATIONS['C3']]
    ax = sh.copy(); ax[:,1] = 0
    a, b = develop(ax, sh)
    out.append(Part('PONT_AV_BABORD', Polygon(np.vstack([a, b[::-1]])).buffer(0), 6, 1, note='Pont avant (caisson) — demi'))
    return [p.orient() for p in out]

def motor_parts():
    out = []
    # contre-plaque intérieure de serrage moteur (sous l'encoche) : tableau 24 + 12 = 36 mm
    out.append(Part('CONTRE_PLAQUE_MOTEUR', Polygon([(0,0),(560,0),(560,230),(0,230)]).buffer(-20).buffer(20), 12, 1,
                    note='Renfort intérieur du tableau, collé sous l\'encoche moteur (épaisseur totale 36 mm)'))
    # genoux de tableau (angle intérieur fond/tableau = 77° pour une quête de 13°)
    a = math.radians(13); g = Polygon([(0,0),(320,0),(260*math.sin(a), 260*math.cos(a))])
    g = g.difference(Point(0,0).buffer(22, 16))          # anguiller dans l'angle
    out.append(Part('GENOU_TABLEAU', g, 12, 2, note='Genoux reliant le tableau au fond, à ±250 mm de l\'axe'))
    # plaque constructeur gravée
    out.append(Part('PLAQUE_CONSTRUCTEUR', Polygon([(0,0),(220,0),(220,110),(0,110)]).buffer(-8).buffer(8), 6, 1,
                    note='Plaque gravée : puissance maxi / charge / construction amateur'))
    return [p.orient() for p in out]

def all_parts():
    parts = []
    for p in hull_panels() + bulkheads() + seats():
        parts.append(p)
        if 'BABORD' in p.name:
            parts.append(p.mirrored(p.name.replace('BABORD', 'TRIBORD')))
    parts.append(transom())
    parts += motor_parts()
    return parts

if __name__ == '__main__':
    tot = 0
    for p in all_parts():
        w, h = p.size; area = p.poly.area/1e6*p.qty; tot += area*p.thick
        print(f'{p.name:28s} {p.thick:2d}mm x{p.qty}  {w:6.0f} x {h:4.0f}  holes={len(p.holes):3d} marks={len(p.marks)}  {"OK" if h<=600 and w<=3000 else "TROP GRAND"}')

import ezdxf, numpy as np, math, csv
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from parts import *
OUT = '/home/user/essai/bateau-4m'
parts = all_parts()

def rings(g):
    gs = g.geoms if hasattr(g, 'geoms') else [g]
    for p in gs:
        yield list(p.exterior.coords)
        for i in p.interiors: yield list(i.coords)

def lines_of(g):
    gs = g.geoms if hasattr(g, 'geoms') else [g]
    return [list(x.coords) for x in gs if x.geom_type == 'LineString']

# ---------- DXF ----------
for p in parts:
    doc = ezdxf.new('R2010', setup=True); doc.units = ezdxf.units.MM
    doc.layers.add('DECOUPE', color=1); doc.layers.add('COUTURE', color=5); doc.layers.add('GRAVURE', color=3)
    msp = doc.modelspace()
    for r in rings(p.poly): msp.add_lwpolyline(r, close=True, dxfattribs={'layer': 'DECOUPE'})
    for h in p.holes:
        c = h.centroid; msp.add_circle((c.x, c.y), STITCH_D/2, dxfattribs={'layer': 'COUTURE'})
    for m, lab in p.marks:
        for l in lines_of(m):
            msp.add_lwpolyline(l, dxfattribs={'layer': 'GRAVURE'})
            msp.add_text(lab, height=25, dxfattribs={'layer': 'GRAVURE'}).set_placement((l[0][0]+8, l[0][1]+20))
    if p.name == 'PLAQUE_CONSTRUCTEUR':
        for k, txt in enumerate(['SKIFF ETE 4,00 m - CONSTRUCTION AMATEUR', 'PUISSANCE MAXI : 4,4 kW (6 CV)', 'CHARGE MAXI : 3 PERS. / 300 kg', 'ARBRE COURT 15 pouces (381 mm)']):
            msp.add_text(txt, height=8, dxfattribs={'layer': 'GRAVURE'}).set_placement((14, 84 - k*20))
        doc.saveas(f'{OUT}/dxf/{p.name}.dxf'); continue
    c = p.poly.representative_point()
    msp.add_text(f'{p.name} {p.thick}mm', height=22, dxfattribs={'layer': 'GRAVURE'}).set_placement((c.x-150, c.y))
    doc.saveas(f'{OUT}/dxf/{p.name}.dxf')

# ---------- liste de débit ----------
with open(f'{OUT}/liste_de_debit.csv', 'w', newline='') as f:
    w = csv.writer(f, delimiter=';'); w.writerow(['piece', 'epaisseur_mm', 'quantite', 'longueur_mm', 'largeur_mm', 'surface_m2', 'description'])
    for p in parts:
        L, W = p.size; w.writerow([p.name, p.thick, p.qty, round(L), round(W), round(p.poly.area/1e6*p.qty, 3), p.note])

# ---------- planches PDF / PNG ----------
c1, c2, sh = line('bouchain1'), line('bouchain2'), line('liston')
def plate_lines(pdf):
    fig = plt.figure(figsize=(16.5, 11.7)); fig.suptitle('SKIFF « ÉTÉ » 4,00 m — Plan de formes (cousu-collé, contreplaqué marine)', fontsize=16, weight='bold')
    ax1 = fig.add_axes([.05, .58, .9, .3]); ax2 = fig.add_axes([.05, .18, .62, .36]); ax3 = fig.add_axes([.7, .18, .27, .36])
    for P, col, lab in [(c1, '#1f5fa8', 'Bouchain bas'), (c2, '#c0392b', 'Bouchain haut'), (sh, '#222', 'Liston')]:
        ax1.plot(P[:,0], P[:,2], col, lw=2, label=lab); ax2.plot(P[:,0], P[:,1], col, lw=2); ax2.plot(P[:,0], -P[:,1], col, lw=2)
    ax1.plot([c1[0,0], sh[0,0]], [c1[0,2], sh[0,2]], 'k', lw=2)
    ax1.plot([c1[-1,0], c2[-1,0], sh[-1,0]], [c1[-1,2], c2[-1,2], sh[-1,2]], 'k', lw=2)
    for n, X in STATIONS.items():
        for ax in (ax1, ax2): ax.axvline(X, color='#888', ls='--', lw=.8)
        ax1.text(X+15, -60, n, color='#555')
    ax1.plot([0, 4000], [0, 0], color='#5dade2', lw=1, ls=':'); ax1.text(3950, 15, 'flottaison ~ 120 kg', ha='right', fontsize=8, color='#2e86c1')
    ax1.set_title('Profil'); ax1.legend(loc='upper left'); ax2.set_title('Vue en plan')
    for ax in (ax1, ax2): ax.set_aspect('equal'); ax.grid(alpha=.25); ax.set_xlabel('mm')
    # vue des couples
    for X in list(np.arange(200, 3900, 300)):
        try: pts = np.array([section(n, X) for n in ('bouchain1', 'bouchain2', 'liston')])
        except Exception: continue
        col = '#1f5fa8' if X > 2000 else '#c0392b'; s = 1 if X > 2000 else -1
        ax3.plot(s*np.r_[0, pts[:,1]], np.r_[pts[0,2], pts[:,2]], col, lw=1.2)
    ax3.axvline(0, color='k', lw=.8); ax3.set_aspect('equal'); ax3.set_title('Couples (AR à g. / AV à dr.)'); ax3.grid(alpha=.25)
    fig.text(.05, .06, 'Longueur hors-tout 4,00 m · Bau maxi 1,61 m · Creux au milieu 0,52 m · Poids coque estimé 75–90 kg · Charge 3 adultes / 300 kg · Hors-bord arbre court 15" (381 mm), 4 à 6 CV maxi (sans permis)\n'
             'Fond 9 mm · Bordés 6 mm · Cloisons 9 mm · Tableau 2×12 mm + contre-plaque 12 mm (36 mm au serrage) + 2 genoux · Assemblage cousu-collé époxy, joints congés + tissu verre 200 g/m² ext. · Caissons étanches AV et AR (réserve de flottabilité)', fontsize=10)
    fig.text(.97, .02, 'Plan d\'étude — à valider sur maquette 1:10 avant découpe', ha='right', fontsize=9, style='italic', color='#a00')
    pdf.savefig(fig); fig.savefig(f'{OUT}/images/plan_de_formes.png', dpi=110); plt.close(fig)

def draw_part(ax, p, dx, dy):
    for r in rings(p.poly):
        r = np.array(r); ax.fill(r[:,0]+dx, r[:,1]+dy, color='#e8c99a', ec='#6b4a1f', lw=.8) if r is not None else None
    for i in (p.poly.interiors if p.poly.geom_type == 'Polygon' else []):
        r = np.array(i.coords); ax.fill(r[:,0]+dx, r[:,1]+dy, color='white', ec='#6b4a1f', lw=.8)
    for h in p.holes: c = h.centroid; ax.plot(c.x+dx, c.y+dy, '.', color='#1f5fa8', ms=1.5)
    for m, lab in p.marks:
        for l in lines_of(m): l = np.array(l); ax.plot(l[:,0]+dx, l[:,1]+dy, color='#1e8449', lw=1)
    L, W = p.size
    ax.text(dx, dy+W+25, f'{p.name}  ·  {p.thick} mm  ·  {L:.0f}×{W:.0f}' + (f'  ·  ×{p.qty}' if p.qty > 1 else ''), fontsize=6.5)

def plate_parts(pdf):
    groups = [('Panneaux de coque (bâbord ; tribord = symétrique)', [p for p in parts if p.name.split('_')[0] in ('FOND', 'VIRURE') and 'BABORD' in p.name]),
              ('Cloisons, bancs, pont, tableau (bâbord + pièces uniques)', [p for p in parts if p.name.split('_')[0] in ('CLOISON', 'BANC', 'PONT', 'TABLEAU', 'CONTRE', 'GENOU', 'PLAQUE') and 'TRIBORD' not in p.name])]
    for gi, (title, ps) in enumerate(groups):
        fig, ax = plt.subplots(figsize=(16.5, 11.7)); fig.suptitle(f'Planche {gi+2} — {title}', fontsize=14, weight='bold')
        x = y = 0; rowh = 0
        for p in ps:
            L, W = p.size
            if x + L > 4300: x = 0; y -= rowh + 120; rowh = 0
            draw_part(ax, p, x, y - W); x += L + 120; rowh = max(rowh, W)
        ax.add_patch(plt.Rectangle((0, y-rowh-900), 3000, 600, fill=False, ec='r', ls='--', lw=1))
        ax.text(10, y-rowh-930, 'Gabarit R1 avec convoyeur : 3000 × 600 mm', color='r', fontsize=8, va='top')
        ax.set_aspect('equal'); ax.axis('off')
        fig.text(.05, .03, 'Brun : DÉCOUPE · Bleu : trous de couture Ø3 tous les 150 mm · Vert : GRAVURE repères de cloisons C1/C2/C3 · Joints puzzle en queue d\'aronde à coller à l\'époxy', fontsize=9)
        pdf.savefig(fig); fig.savefig(f'{OUT}/images/planche_{gi+2}.png', dpi=110); plt.close(fig)

with PdfPages(f'{OUT}/plans_skiff_4m.pdf') as pdf:
    plate_lines(pdf); plate_parts(pdf)

# bilan matière
for th in (6, 9, 12):
    a = sum(p.poly.area*p.qty for p in parts if p.thick == th)/1e6
    print(f'{th} mm : {a:.2f} m² net -> ~{math.ceil(a*1.35/(2.5*1.22))} plaques 2500x1220')

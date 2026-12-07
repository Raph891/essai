import bpy, bmesh, math, sys, numpy as np
from mathutils import Vector
sys.path.insert(0, __import__('os').path.dirname(__file__))
from hull import line, section, RAKE
from parts import section_poly, halfwidth_at, STATIONS, SHAFT_H
OUT = '/home/user/essai/bateau-4m'
S = 0.001  # mm -> m
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def mat(name, col, rough=.5, metal=0., coat=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat
    return m

def wood_mat(name, base, scale=6.):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .35; b.inputs['Coat Weight'].default_value = .6
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 18, 1)
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = scale; wv.inputs['Distortion'].default_value = 6
    wv.wave_type = 'BANDS'; wv.bands_direction = 'X'
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*[c*.72 for c in base], 1); cr.color_ramp.elements[1].color = (*base, 1)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    nt.links.new(wv.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    return m

M = {
 'coque': mat('Coque bleu marine', (.02, .07, .16), .25, coat=.8),
 'fond':  mat('Fond rouge brique', (.38, .07, .04), .55),
 'bois':  wood_mat('Okoumé verni', (.62, .36, .18)),
 'liston':wood_mat('Liston acajou', (.42, .18, .08), 10),
 'capot': mat('Capot', (.04, .045, .05), .3, coat=.5),
 'gris':  mat('Moteur gris', (.75, .76, .78), .35, .2),
 'noir':  mat('Noir', (.02, .02, .02), .4),
 'inox':  mat('Inox', (.8, .8, .82), .2, 1.),
}

def obj_from(name, verts, faces, material, thick=0., smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); ob.data.materials.append(material)
    if thick:
        md = ob.modifiers.new('ep', 'SOLIDIFY'); md.thickness = thick; md.offset = 0
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return ob

def strip(A, B, name, material, thick):
    n = len(A); objs = []
    for sgn in (1, -1):
        V = [(a[0]*S, sgn*a[1]*S, a[2]*S) for a in A] + [(b[0]*S, sgn*b[1]*S, b[2]*S) for b in B]
        F = [(i, i+1, n+i+1, n+i) if sgn > 0 else (i, n+i, n+i+1, i+1) for i in range(n-1)]
        objs.append(obj_from(f'{name}_{sgn}', V, F, material, thick*S, smooth=True))
    return objs

c1, c2, sh = line('bouchain1', 120), line('bouchain2', 120), line('liston', 120)
ax = c1.copy(); ax[:, 1] = 0
boat = []
boat += strip(ax, c1, 'Fond', M['fond'], 9)
boat += strip(c1, c2, 'VirureBasse', M['coque'], 6)
boat += strip(c2, sh, 'VirureHaute', M['coque'], 6)

def planar_poly(name, pts3, material, thick):
    ob = obj_from(name, [p*S for p in pts3], [list(range(len(pts3)))], material, thick*S); return ob

# tableau
p1, p2, p3 = c1[0], c2[0], sh[0]
def tpt(y, z): return np.array([z*math.tan(RAKE), y, z])
half = [tpt(p1[1], p1[2]), tpt(p2[1], p2[2]), tpt(p3[1], p3[2]), tpt(320, p3[2]), tpt(260, p1[2]+SHAFT_H*math.cos(RAKE))]
full = [tpt(0, p1[2])] + half + [tpt(-260, p1[2]+SHAFT_H*math.cos(RAKE)), tpt(-320, p3[2])] + [np.array([q[0], -q[1], q[2]]) for q in reversed(half[:3])]
boat.append(planar_poly('Tableau', full, M['bois'], 24))

# cloisons
for nm, X in STATIONS.items():
    g = section_poly(X, 330 if nm != 'C3' else 2000)
    if nm == 'C2':
        g = g.difference(g.buffer(-70, join_style=2))
    for sgn in (1, -1):
        polys = g.geoms if hasattr(g, 'geoms') else [g]
        for k, pg in enumerate(polys):
            pts = [np.array([X, sgn*y, z]) for y, z in list(pg.exterior.coords)[:-1]]
            if nm == 'C2':  # anneau : on triangule via bmesh
                me = bpy.data.meshes.new(nm); bm = bmesh.new()
                ext = [bm.verts.new((X*S, sgn*y*S, z*S)) for y, z in list(pg.exterior.coords)[:-1]]
                ints = [[bm.verts.new((X*S, sgn*y*S, z*S)) for y, z in list(r.coords)[:-1]] for r in pg.interiors]
                for loop in [ext] + ints:
                    for i in range(len(loop)): bm.edges.new((loop[i], loop[(i+1) % len(loop)]))
                bmesh.ops.triangle_fill(bm, edges=bm.edges[:], use_beauty=True)
                bm.to_mesh(me); bm.free()
                ob = bpy.data.objects.new(f'{nm}_{sgn}', me); bpy.context.collection.objects.link(ob); ob.data.materials.append(M['bois'])
                md = ob.modifiers.new('ep', 'SOLIDIFY'); md.thickness = 9*S; md.offset = 0; boat.append(ob)
            else:
                boat.append(planar_poly(f'{nm}_{sgn}_{k}', pts, M['bois'], 9))

# bancs
def bench(x0, x1, z, name):
    xs = np.linspace(x0, x1, 8); hw = [halfwidth_at(x, z) - 4 for x in xs]
    pts = [np.array([x, -w, z]) for x, w in zip(xs, hw)] + [np.array([x, w, z]) for x, w in zip(xs[::-1], hw[::-1])]
    boat.append(planar_poly(name, pts, M['bois'], 12))
bench(140, 3090, 128, 'Plancher'); bench(330*math.tan(RAKE)+15, 900, 336, 'BancAR'); bench(1870, 2130, 336, 'BancCentral')
# pont avant
shp = line('liston', 200); shp = shp[shp[:, 0] >= STATIONS['C3']]
axp = shp.copy(); axp[:, 1] = 0
boat += strip(axp, shp, 'PontAV', M['bois'], 6)

# listons (tube le long du liston)
for sgn in (1, -1):
    cu = bpy.data.curves.new('liston', 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('POLY')
    pts = line('liston', 80); sp.points.add(len(pts)-1)
    for i, p in enumerate(pts): sp.points[i].co = (p[0]*S, sgn*(p[1]+8)*S, (p[2]-10)*S, 1)
    cu.bevel_depth = .018; cu.bevel_resolution = 3
    ob = bpy.data.objects.new('Liston', cu); bpy.context.collection.objects.link(ob); ob.data.materials.append(M['liston']); boat.append(ob)

# moteur hors-bord 6 CV arbre court (générique, proportions réalistes)
tz = (c1[0][2]+SHAFT_H*math.cos(RAKE)); tx = tz*math.tan(RAKE)
def add(prim, loc, scale, material, rot=(0, 0, 0), smooth=True):
    getattr(bpy.ops.mesh, prim)(location=loc, rotation=rot); o = bpy.context.active_object; o.scale = scale; o.data.materials.append(material)
    if smooth: bpy.ops.object.shade_smooth()
    boat.append(o); return o
TX, TZ = tx*S, tz*S
X0 = TX - 0.13                       # axe de l'embase
ZP = c1[0][2]*S - 0.01               # plaque anti-cavitation au niveau du fond
add('primitive_cube_add', (TX-0.035, 0, TZ-0.05), (0.04, 0.085, 0.09), M['gris'], smooth=False)          # étrier de fixation
for sy in (-.05, .05):
    add('primitive_cylinder_add', (TX+0.03, sy, TZ-0.06), (0.009, 0.009, 0.05), M['inox'], (0, math.pi/2, 0))  # vis de serrage
    add('primitive_cylinder_add', (TX+0.08, sy, TZ-0.06), (0.03, 0.006, 0.006), M['inox'])                   # papillons
add('primitive_cube_add', (X0, 0, TZ+0.04), (0.075, 0.068, 0.10), M['gris'], smooth=False)            # carter intermédiaire
cw = add('primitive_cube_add', (X0-0.03, 0, TZ+0.29), (0.23, 0.15, 0.15), M['capot'])                 # capot
bv = cw.modifiers.new('bv', 'BEVEL'); bv.width = 0.45; bv.segments = 6; bv.limit_method = 'NONE'
add('primitive_cube_add', (X0, 0, (ZP+TZ)/2), (0.055, 0.03, (TZ-ZP)/2), M['gris'], smooth=False)         # jambe
add('primitive_cube_add', (X0-0.05, 0, ZP), (0.15, 0.085, 0.004), M['gris'], smooth=False)              # plaque anti-cavitation
add('primitive_cylinder_add', (X0-0.02, 0, ZP-0.11), (0.043, 0.043, 0.13), M['gris'], (0, math.pi/2, 0))  # torpille
add('primitive_cube_add', (X0+0.02, 0, ZP-0.21), (0.05, 0.007, 0.06), M['gris'], smooth=False)           # aileron
XP = X0 - 0.17
add('primitive_cylinder_add', (XP, 0, ZP-0.11), (0.03, 0.03, 0.04), M['noir'], (0, math.pi/2, 0))       # moyeu
for k in range(3):
    a = k*2*math.pi/3
    add('primitive_cube_add', (XP, 0.065*math.sin(a), ZP-0.11+0.065*math.cos(a)), (0.006, 0.04, 0.055), M['noir'], (a, 0.35, 0), smooth=False)
tl = add('primitive_cylinder_add', (X0+0.33, 0, TZ+0.16), (0.016, 0.016, 0.28), M['noir'], (0, math.pi/2-0.12, 0))  # barre franche
add('primitive_cylinder_add', (X0+0.63, 0, TZ+0.196), (0.022, 0.022, 0.07), M['noir'], (0, math.pi/2-0.12, 0))       # poignée
# nourrice 12 L
add('primitive_cube_add', (1.05, 0.38, 0.128+0.12), (0.19, 0.13, 0.12), mat('Nourrice', (.55, .03, .02), .45), smooth=False)

# avirons posés sur les bancs
for sgn in (1, -1):
    add('primitive_cylinder_add', (1.7, sgn*.45, .37), (.017, .017, 1.0), M['liston'], (0, math.pi/2, .06*sgn))
    add('primitive_cube_add', (2.66, sgn*.51, .37), (.18, .055, .004), M['liston'], (0, 0, .06*sgn))

for o in boat: o.location.x -= 2.0  # centre le bateau

# ---------------- scène ----------------
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
sky = world.node_tree.nodes.new('ShaderNodeTexSky')
try: sky.sky_type = 'MULTIPLE_SCATTERING'
except Exception: pass
sky.sun_elevation = math.radians(32); sky.sun_rotation = math.radians(140)
world.node_tree.links.new(sky.outputs['Color'], world.node_tree.nodes['Background'].inputs['Color'])
world.node_tree.nodes['Background'].inputs['Strength'].default_value = .22
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), 0, math.radians(140))); bpy.context.active_object.data.energy = 2.6
bpy.context.active_object.data.angle = math.radians(3)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0.11)); wa = bpy.context.active_object
wm = mat('Eau', (.01, .06, .07), .04); wm.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = 1.33
nt = wm.node_tree; nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.5; nz.inputs['Detail'].default_value = 6
bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .12
mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 3, 1); tc = nt.nodes.new('ShaderNodeTexCoord')
nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], nt.nodes['Principled BSDF'].inputs['Normal'])
wa.data.materials.append(wm)

cam_data = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_data); bpy.context.collection.objects.link(cam); sc.camera = cam
cam_data.lens = 45
def look(loc, target):
    cam.location = loc; d = Vector(target) - Vector(loc); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 64
sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = -0.6

views = {
  'rendu_3-4_avant': ((4.6, -3.6, 2.2), (0.1, 0, 0.25)),
  'rendu_interieur': ((-4.0, 2.2, 3.1), (0.3, 0, 0.1)),
  'rendu_profil':    ((0.4, -7.0, 1.1), (0.0, 0, 0.35)),
  'rendu_moteur':    ((-4.4, -2.5, 1.3), (-2.05, 0, 0.25)),
}
for name, (loc, tgt) in views.items():
    look(loc, tgt); sc.render.filepath = f'{OUT}/images/{name}.png'; bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/skiff_4m.blend')
print('DONE')

"""Skiff 4 m cousu-collé — géométrie paramétrique (mm). x: arrière->avant, y: demi-largeur, z: hauteur."""
import numpy as np, math
L = 4000.0
RAKE = math.radians(13)          # inclinaison du tableau arrière
N = 80

def interp(ts, vals, t):
    # spline cubique de Catmull-Rom (monotone suffisant ici)
    ts = np.asarray(ts); vals = np.asarray(vals, float)
    out = np.empty_like(t)
    for k, tt in enumerate(t):
        i = min(np.searchsorted(ts, tt, side='right') - 1, len(ts) - 2)
        i = max(i, 0)
        p0 = vals[max(i-1,0)]; p1 = vals[i]; p2 = vals[i+1]; p3 = vals[min(i+2,len(ts)-1)]
        h = ts[i+1]-ts[i]; u = (tt-ts[i])/h
        m1 = (p2-p0)/(ts[min(i+1,len(ts)-1)]-ts[max(i-1,0)]) * h
        m2 = (p3-p1)/(ts[min(i+2,len(ts)-1)]-ts[i]) * h
        out[k] = (2*u**3-3*u**2+1)*p1 + (u**3-2*u**2+u)*m1 + (-2*u**3+3*u**2)*p2 + (u**3-u**2)*m2
    return out

# Lignes : points de contrôle à t = 0 (tableau) ... 1 (étrave)
T = [0, .25, .5, .75, 1]
LINES = {
  # nom       : (x_fin étrave, [y...], [z...])
  'bouchain1': (3650, [470, 555, 535, 380, 0], [45, 5, 0, 55, 230]),    # fond / virure basse
  'bouchain2': (3850, [610, 720, 715, 520, 0], [235, 200, 205, 270, 450]),
  'liston':    (4000, [690, 795, 800, 600, 0], [570, 530, 520, 575, 800]),
}

def line(name, n=N):
    xe, ys, zs = LINES[name]
    t = np.linspace(0, 1, n)
    z = interp(T, zs, t); y = interp(T, ys, t)
    y[-1] = 0.0
    xs = z[0] * math.tan(RAKE)      # le tableau est incliné : x départ dépend de z
    x = xs + (xe - xs) * t
    return np.stack([x, y, z], 1)

def section(name, X):
    p = line(name, 2000)
    i = np.searchsorted(p[:,0], X)
    a, b = p[i-1], p[i]; f = (X-a[0])/(b[0]-a[0])
    return a + f*(b-a)

def develop(A, B):
    """Développe la surface réglée entre les polylignes A et B (triangulation)."""
    n = len(A); a2 = np.zeros((n,2)); b2 = np.zeros((n,2))
    a2[0] = (0,0); b2[0] = (0, np.linalg.norm(B[0]-A[0]))
    def place(P, Q, dP, dQ, side_ref):
        d = np.linalg.norm(Q-P); a = (dP**2 - dQ**2 + d**2)/(2*d)
        h = math.sqrt(max(dP**2 - a**2, 0)); e = (Q-P)/d; nrm = np.array([-e[1], e[0]])
        c1 = P + a*e + h*nrm; c2 = P + a*e - h*nrm
        # choisir le côté opposé au point de référence
        return c1 if np.dot(c1-P, nrm)*np.dot(side_ref-P, nrm) < 0 else c2
    for i in range(n-1):
        # A[i+1] à partir de A[i], B[i]
        a2[i+1] = place(a2[i], b2[i], np.linalg.norm(A[i+1]-A[i]), np.linalg.norm(A[i+1]-B[i]), b2[0]*0 + (a2[i-1] if i>0 else a2[i]-np.array([1,0])) )
        b2[i+1] = place(a2[i+1], b2[i], np.linalg.norm(B[i+1]-A[i+1]), np.linalg.norm(B[i+1]-B[i]), a2[i])
    return a2, b2

def panels():
    c1, c2, sh = line('bouchain1'), line('bouchain2'), line('liston')
    axis = c1.copy(); axis[:,1] = 0      # axe du fond (fond plat transversalement)
    return {
      'FOND':          (axis, c1),
      'VIRURE_BASSE':  (c1, c2),
      'VIRURE_HAUTE':  (c2, sh),
    }

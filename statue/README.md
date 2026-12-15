# Statue « Hibou X2D » pour Bambu Lab X2D

![Aperçu](apercu.png)

Hibou sur socle avec « X2D » en relief, modélisé en code (SDF + marching cubes).

- **Fichier à imprimer :** `hibou_x2d.3mf` (ouvrir directement dans Bambu Studio)
- **Taille :** 72 × 73 × 115 mm, maillage étanche, ~200 cm³ plein
- **Réglages conseillés :** PLA, couche 0,12–0,16 mm, 2–3 parois, remplissage 10–15 % gyroïde.
  Supports « arbre » seulement sous le bas du corps et le menton (seuils ~45°).
- **Astuce multicolore (AMS) :** changer de filament à la hauteur du dessus du socle (~19 mm),
  ou peindre les yeux / le texte « X2D » dans Bambu Studio.

## Régénérer / modifier

```bash
pip install numpy scikit-image trimesh
python3 statue/generate_statue.py            # écrit statue/hibou_x2d.stl
python3 statue/generate_statue.py --scale 1.5 --res 0.3   # plus grand et plus fin
```

---

# Figurine « RAPHAEL » (sombrero, poncho, maracas)

![Aperçu](apercu_raphael.png)

Figurine low-poly façon caricature, d'après les visuels fournis : grand sombrero, lunettes,
barbe, cheveux bouclés, poncho rayé à franges, une main tendue, une maraca levée,
socle avec « RAPHAEL » en relief.

- **Fichier à imprimer :** `figurine_raphael.3mf`
- **Taille :** 146 × 101 × 182 mm (tient sur le plateau de la X2D), maillage étanche, ~390 cm³ plein
- **Réglages conseillés :** PLA silk cuivre / « rose gold » pour le rendu des photos, couche 0,12–0,16 mm,
  3 parois, remplissage 10 % gyroïde.
- **Supports obligatoires** (arbre/« tree », de préférence en matériau d'interface si l'AMS est dispo) :
  dessous du sombrero, bras tendu et main, bras levé + maraca, bas du poncho et franges.
- Le visage est stylisé : ce n'est pas un portrait ressemblant (voir ci-dessous pour une version fidèle).

```bash
pip install numpy scikit-image trimesh manifold3d fast-simplification
python3 statue/generate_raphael.py                     # ~5 min, écrit .stl et .3mf
python3 statue/generate_raphael.py --name "MARIE"      # autre prénom sur le socle
python3 statue/generate_raphael.py --scale 0.8 --facettes 4000   # plus petit, plus « low-poly »
```

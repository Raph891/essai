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

# Figurine chibi : barbu, lunettes, cigare, whisky et téléphone

- `stl/` : un STL par couleur. Dans Bambu Studio, sélectionner les 5 fichiers et les glisser ensemble,
  puis répondre **Oui** à « charger comme un seul objet avec plusieurs pièces ».
  Assigner ensuite un filament à chaque pièce.
  1. peau (beige)  2. noir  3. marron foncé (cheveux, barbe, sourcils, cigare, whisky)
  4. vert olive (short)  5. gris/argent (lunettes, verre, montre, semelles, socle, cendre)
- Taille : 54 × 55 × 97 mm. Mettre à l'échelle dans le slicer si besoin.
- Réglages conseillés : couche de 0,12 mm, supports arbre (bras, cigare, téléphone), tour de purge activée.
- `make_figurine.py` régénère les STL (Python : numpy, scikit-image, trimesh).
- `viewer.html` : visualiseur 3D (le servir en HTTP local).

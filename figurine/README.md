# Figurine chibi : barbu, lunettes, cigare, verre et téléphone

- `stl/` : un STL par couleur (4 couleurs). Dans Bambu Studio, sélectionner les 4 fichiers et les glisser ensemble,
  puis répondre **Oui** à « charger comme un seul objet avec plusieurs pièces ».
  1. peau (beige)  2. noir (cheveux, barbe, sourcils, yeux, cigare, téléphone, chaussures, socle)
  3. gris (t-shirt col V, lunettes, verre, montre, cendre)  4. vert kaki (short)
- Taille : 54 × 55 × 97 mm. Mettre à l'échelle dans le slicer si besoin.
- Réglages conseillés : couche de 0,12 mm, supports arbre (bras, cigare, téléphone), tour de purge activée.
- `make_figurine.py` régénère les STL (Python : numpy, scikit-image, trimesh).
- `viewer.html` : visualiseur 3D (le servir en HTTP local).

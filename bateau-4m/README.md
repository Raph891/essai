# Skiff « Été » 4,00 m : plan d'étude pour découpe laser Bambu Lab R1

> ⚠️ **Plan d'étude original, non validé par un architecte naval.** Avant de découper le contreplaqué marine, découpez une **maquette au 1:10** (fichiers DXF mis à l'échelle 0,1, sur du carton ou du contreplaqué de 1 à 3 mm) pour vérifier que les panneaux se referment bien. Faites aussi vérifier la stabilité et la flottabilité par un professionnel.

## Caractéristiques

| | |
|---|---|
| Longueur hors-tout | 4,00 m |
| Largeur maximale | 1,61 m |
| Creux au milieu | 0,52 m |
| Poids de la coque (estimé) | 75 à 90 kg |
| Charge | 3 adultes, environ 300 kg |
| Propulsion | **hors-bord arbre court 15" (381 mm), 4 à 6 CV maxi** (sans permis) ; avirons en secours |
| Construction | cousu-collé : contreplaqué marine, époxy, tissu de verre |
| Sécurité | caissons étanches à l'avant (C3) et à l'arrière (sous le banc C1) |

## Contenu du dossier

- `plans_skiff_4m.pdf` : planche 1 (plan de formes : profil, vue en plan, couples), planche 2 (panneaux de coque), planche 3 (cloisons, bancs, pont, tableau, pièces moteur).
- `dxf/` : **27 fichiers DXF à l'échelle 1:1, en mm**, à importer dans le logiciel laser de Bambu Lab (vérifiez que l'import DXF est pris en charge, sinon convertissez en SVG). Chaque fichier contient trois calques :
  - `DECOUPE` (rouge) : coupe traversante ;
  - `COUTURE` (bleu) : trous Ø 3 mm tous les 150 mm, pour le fil de cuivre ou les colliers ;
  - `GRAVURE` (vert) : nom de la pièce et repères des cloisons C1, C2 et C3, en gravure légère.
- `liste_de_debit.csv` : liste des pièces avec épaisseurs, dimensions et surfaces.
- `skiff_4m.blend` : modèle 3D Blender.
- `images/` : plans en PNG et rendus 3D.

## Compatibilité avec la R1

Toutes les pièces font **moins de 600 mm de large et moins de 2 400 mm de long**. Elles passent donc toutes dans la R1 avec le convoyeur (3 000 × 600 mm). Les panneaux de coque mesurent environ 4 m : ils sont coupés en deux morceaux (AR et AV) reliés par un **joint puzzle en queue d'aronde**, collé à l'époxy puis stratifié des deux côtés. Les joints sont décalés d'un panneau à l'autre.

Débitez d'abord les plaques de 2 500 × 1 220 mm en **bandes de 600 mm** à la scie circulaire, puis passez chaque bande dans la R1.

| Épaisseur | Surface nette | Plaques 2 500 × 1 220 (avec chutes) |
|---|---|---|
| 6 mm (virures, pont) | 5,2 m² | 3 |
| 9 mm (fond, cloisons) | 4,3 m² | 2 |
| 12 mm (bancs, tableau ×2, renforts moteur) | 2,3 m² | 2 |

**Réglages laser :** faites des essais sur des chutes. Le 6 mm se coupe en principe en un seul passage. Le 9 et le 12 mm demandent probablement plusieurs passages. Les colles marines (WBP) fument beaucoup : l'extraction doit être efficace.
**Indispensable :** poncez les chants carbonisés (grain 80) avant tout collage à l'époxy.

## Pièces (bâbord, plus le miroir tribord)

| Pièce | Ép. | Qté |
|---|---|---|
| FOND AR / AV (demi-fond) | 9 | 2 + 2 |
| VIRURE BASSE AR / AV | 6 | 2 + 2 |
| VIRURE HAUTE AR / AV | 6 | 2 + 2 |
| CLOISON C1 (caisson arrière), demi | 9 | 2 |
| CLOISON C2 (membrure évidée du banc central), demi | 9 | 2 |
| CLOISON C3 (caisson avant), demi | 9 | 2 |
| BANC AR, demi | 12 | 2 |
| BANC CENTRAL | 12 | 1 |
| PONT AV, demi | 6 | 2 |
| TABLEAU (2 couches contrecollées = 24 mm, encoche moteur à 385 mm) | 12 | 2 |
| CONTRE-PLAQUE MOTEUR (renfort intérieur, 36 mm au serrage) | 12 | 1 |
| GENOU DE TABLEAU (tableau ↔ fond) | 12 | 2 |
| PLAQUE CONSTRUCTEUR gravée (puissance et charge maximales) | 6 | 1 |

## Étapes de construction

1. **Maquette au 1:10** découpée au laser : elle valide les formes en une soirée.
2. Découpe de toutes les pièces, puis **collage des joints puzzle** à plat sur un film plastique, avec de l'époxy épaissie. Stratifiez une bande de tissu de verre de 200 g/m² sur chaque face du joint.
3. Assemblage des demi-fonds sur l'axe : couture, puis joint collé.
4. Couture des virures basses sur le fond, puis des virures hautes. Mettez en place le tableau et les cloisons C1, C2 et C3 aux repères gravés, pour donner la forme.
5. Contrôle de la symétrie (diagonales, ligne d'axe), puis **points de colle époxy** entre les coutures.
6. Retrait des fils, puis **congés époxy** (époxy épaissie à la farine de bois) et bandes de tissu sur tous les joints intérieurs.
7. Retournement de la coque : arrondi des bouchains (rayon d'environ 10 mm), puis **stratification extérieure** en tissu de verre de 200 g/m² sur toute la coque.
8. Bancs, pont avant, plancher, listons en bois massif. Ajoutez des **trappes de visite** étanches dans les caissons.
9. Finition : primaire époxy, peinture polyuréthane à l'extérieur, vernis à l'intérieur.

**Matériaux en plus du bois :** environ 15 kg d'époxy, 12 m² de tissu de verre de 200 g/m², de la farine de bois, de la silice, du fil de cuivre ou des colliers, de la peinture et du vernis. Comptez au total **2 000 à 3 000 €** (hors moteur) et **150 à 300 h** de travail.

## Motorisation

### Caractéristiques à respecter

- **Arbre court « S » de 15 pouces (381 mm).** Le haut de l'encoche moteur est à 385 mm du fond, mesuré le long du tableau. La plaque anti-cavitation du moteur doit arriver au niveau du fond de la coque, ou 0 à 25 mm plus bas.
- **6 CV maximum (4,4 kW).** C'est la limite pour naviguer sans permis en France, et ce plan n'est pas prévu pour plus. Un 4 à 5 CV suffit pour se promener. Un 6 CV sert à naviguer chargé ou contre le courant.
- **Poids :** 25 à 27 kg conseillés. Évitez les bicylindres plus lourds, qui chargent trop l'arrière.
- **Barre franche** et démarrage au lanceur. Prévoyez une **nourrice de 12 L** posée sur le plancher, devant le banc arrière, si le réservoir intégré ne suffit pas.
- **Montage :** collez la contre-plaque et les deux genoux à l'époxy. Les vis de serrage du moteur portent alors sur 36 mm de bois. Ajoutez 2 boulons inox traversants pour éviter que le moteur ne se perde, et une **cordelette de sécurité**.

### Modèles compatibles (prix relevés chez des revendeurs français, à vérifier à l'achat)

| Moteur | Type | Poids | Prix indicatif |
|---|---|---|---|
| Tohatsu 6 CV monocylindre, arbre court | thermique 4 temps | ~25 kg | 999 € (promotion) à 2 190 € |
| Honda BF6, arbre court | thermique 4 temps | ~27 kg | ~1 580 à 1 665 € |
| Parsun F6 (F6ABMS), arbre court 381 mm | thermique 4 temps, petit budget | ~27 kg | ~1 150 à 1 230 € |
| ePropulsion Navy 3.0 Evo, arbre court | électrique 3 kW, équivalent 6 CV | ~24 kg plus la batterie | ~2 940 à 3 240 € (moteur seul) |

Autres modèles de 6 CV à arbre court et barre franche à comparer : Yamaha F6, Suzuki DF6A, Mercury 6 MH.

Pour l'électrique, comptez en plus la batterie : de 50 à 100 kg selon la capacité, et un budget important. Placez-la au centre, au pied du banc C2, pour garder le bateau bien équilibré.

### Performances attendues (estimation, non mesurée)

Avec un 6 CV, comptez environ 10 à 12 km/h chargé, à 2 ou 3 personnes. Seul et peu chargé, le skiff peut accrocher le déjaugeage et dépasser 15 à 20 km/h. Les essais trancheront.

## Réglementation en France (à vérifier auprès de la DDTM)

- **Marquage CE :** un bateau de construction amateur pour usage personnel en est dispensé, à condition de ne pas être vendu pendant 5 ans.
- **Immatriculation :** à 4 m, elle est nécessaire. Faites la déclaration de construction amateur auprès des services des Affaires maritimes.
- **Moteur :** jusqu'à 6 CV (4,5 kW), pas de permis bateau.
- **Sécurité :** emportez l'armement obligatoire (gilets, écope, etc.) selon la zone de navigation.

## Régénérer les plans

Le dossier `src/` contient les scripts. Ils sont paramétriques : modifiez les lignes dans `hull.py`, puis relancez :

```bash
pip install ezdxf shapely matplotlib numpy bpy
python3 src/parts.py    # contrôle des tailles
python3 src/export.py   # DXF, PDF, CSV
python3 src/blend.py 96 # modèle Blender et rendus
```

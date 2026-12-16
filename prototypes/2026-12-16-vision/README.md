# Prototype jetable : voir l'écran sans LLM

Écrit le 16 décembre 2026. Question : que faire quand l'accessibilité Windows ne renvoie rien ?

## 1. L'arbre d'accessibilité ne suffit pas

Comptes seulement, aucun contenu lu ni gardé. Une machine, des fenêtres déjà ouvertes.

| Appli visible | Éléments | Conclusion |
|---|---|---|
| Chrome | 1 562 par l'API Windows, 207 par Cua Driver (liste tronquée) | Lisible |
| Explorateur | 224 (tronqué) | Lisible |
| VS Code, instance neuve | 13, puis 160 quelques secondes après la première question | L'arbre **se réveille** quand on l'interroge |
| Discord | 7, même après plusieurs essais | **Aveugle** |
| Steam | 3, même après plusieurs essais | **Aveugle** |

Avec `--force-renderer-accessibility`, VS Code donne ses 162 éléments dès la première lecture. Non essayé sur Discord : il faudrait le relancer.

## 2. Trouver les éléments dans les pixels

7 interfaces web publiques en 1920×1080, 548 éléments cliquables. La page donne elle-même la bonne réponse. « Trouvé » : cliquer au centre de la zone tombe dans l'élément, et la zone n'est pas un grand panneau.

| Méthode | Trouvés | Icônes seules | Temps |
|---|---|---|---|
| Vision classique (contours, groupes de pixels) | **76 %** | 56 % | **24 ms, processeur** |
| OCR de Windows | 51 % | 10 % | 110 ms |
| UI-DETR-1, détecteur neuronal | 57 % | **61 %** | 27 ms, carte graphique |
| Vision classique + OCR | 79 % | 56 % | 190 ms |

Sur VS Code : 92 % par la vision classique. Hacker News, très dense, tire tout le monde vers le bas. Environ 4 zones sur 10 ne correspondent à rien de cliquable : cette méthode propose, elle ne décide pas.

## 3. Retrouver un bouton déjà appris par son image

5 sites, jusqu'à 40 boutons par site, recherche dans tout l’écran en 30 à 60 ms selon la charge de la machine.

| Changement | Retrouvé | Refusé | Mauvais clic |
|---|---|---|---|
| Aucun | 96 % | 4 % | 0 |
| Page défilée | 86 % | 14 % | 0 |
| Fenêtre plus étroite | 88 % | 12 % | 0 |
| Mode sombre | 59 % | 41 % | 0 |
| Zoom 110 % | 2 % | 98 % | 0 |
| Bouton absent (500 essais) | | 100 % | 0 |

La règle : ressemblance d'au moins 0,9, et nettement devant la deuxième meilleure position. Sinon, refuser. Zéro erreur sur 1 407 essais, ce qui ne prouve pas zéro erreur partout.

## 4. Reconnaître un élément dans l'arbre

Part des éléments actionnables qui partagent leur identité avec un autre :

| Clé | Explorateur | Chrome |
|---|---|---|
| Identifiant **ou** nom (premier prototype) | 73 % | 33 % |
| Identifiant et nom | 63 % | 7 % |
| Identifiant, nom et 3 parents | **0 %** | **7 %** |

La première clé était donc mauvaise. Si l'identité reste ambiguë, il faut refuser.

## 5. Agir dans une fenêtre aveugle

Fenêtre Chrome jetable : une seule image dessinée, accessibilité coupée. Le bouton est repéré par sa couleur dans la capture. C'est la page elle-même qui confirme le clic et le texte reçus.

| Situation | Capture | Clic en arrière-plan | Frappe en arrière-plan | Frappe au premier plan |
|---|---|---|---|---|
| Visible, sans le focus (3 essais) | Oui | **Oui, 3/3** | Refusée | Oui, 70 à 80 ms, focus rendu 3/3 |
| Entièrement recouverte (2 essais) | **Vide** | Impossible | | |
| Recouverte, lancée avec `--disable-features=CalculateNativeWinOcclusion` (2 essais) | Oui | **Oui, 2/2** | Refusée | Oui, 106 ms, 1 essai ; focus non rendu |

- **Une fenêtre Chromium recouverte arrête de se dessiner.** Il faut donc qu'elle reste visible, ou qu'elle ait été lancée avec cette option.
- Un clic marche sans voler le focus. Pour écrire, il faut le prendre un instant.
- Dans l'essai où le focus n'a pas été rendu, il avait déjà changé avant la frappe. Cause non cherchée.

Discord et Steam n'ont pas été touchés : qu'ils réagissent pareil est probable, pas vérifié.

## 6. Réflexe : voir, téléporter la souris, cliquer

Une fenêtre de test allume un carré rouge à la fois sur une grille de 16 par 16. Le temps va de l'allumage au clic reçu par la fenêtre. Aucun modèle.

| Clic | Médiane | Cibles en 6 s | Ratées |
|---|---|---|---|
| Souris téléportée (2 essais) | **18 ms** | 288 et 269 | 0 |
| Souris glissée en un quart de seconde | 278 ms | 21 | 0 |

Détection : 1 à 2 ms par image. Un troisième essai, par messages envoyés à la fenêtre sans bouger la souris, n'a donné qu'un clic ; cette fenêtre de test en est peut-être la cause, puisque la même idée marche dans Chrome (partie 5). Non concluant.

Le script s'arrête si la souris n'est plus où il l'a laissée, et ne clique jamais hors de sa fenêtre.

## 7. Viser en lisant le texte

263 cibles sur 5 pages : une phrase, une seule bonne réponse.

| | Juste | Refusé | Faux |
|---|---|---|---|
| Texte (231) | **67 %** | 31 % | 3 % |
| Icônes (31) | 3 % | 94 % | 3 % |

Lire tout l'écran : 128 ms, une fois. Trouver une étiquette ensuite : 6 ms. Voir ce qui a changé entre deux images : 0,45 ms en regardant un pixel sur quatre, contre 7,6 ms avec tous les pixels.

## 8. Viser avec un petit modèle

Mêmes 263 cibles, RTX 4090 pour portable, Windows, PyTorch sans noyaux accélérés.

| Méthode | Juste | Refusé | Faux | Icônes justes (31) |
|---|---|---|---|---|
| Texte seul | 59 % | 38 % | 3 % | 3 % |
| Holo-3.1-0.8B | 79 % | 0 % | 21 % | 45 % |
| **Texte, puis Holo si refus** | **86 %** | 0 % | 14 % | 45 % |
| Même chose, point recalé sur les contours | 82 % | 0 % | 18 % | 42 % |
| Les deux d'accord, sinon refus | 48 % | 51 % | 1 cas sur 263 | 3 % |

Temps de Holo : 2,2 s avec sa réponse JSON complète (0,39 s de lecture, le reste en écriture), 1 s en ne lui laissant écrire que les chiffres.

Dexter-1 en boucle, 48 cibles, 16 pas au plus : 4 clics justes, 5 faux, 39 sans clic ; 0,56 s par pas. Il a été rejoué sur images fixes avec un curseur dessiné, pas avec son propre programme.

`holo_court.json` est produit par `court.py`. Les modèles se placent à côté des scripts. `boucle.py` et la partie Dexter de `viser.py` demandent l'environnement du [dépôt Dexter](https://github.com/Steelman-Labs/dexter).

## 9. Ce qui n'a pas marché

`multilingual-e5-small`, petit modèle de texte, 3 ms par demande :

- relier une demande au bon bouton : 10 sur 20 (14 sur 20 dans les trois premiers) ;
- juger le risque d'un clic : pas mieux que les règles sans rater un bouton dangereux.

Écarté de la v1.

## Limites

- Les pages web remplacent ici les applis de bureau : leur vérité terrain est connue, celle de Discord ne l'est pas.
- Aucun clic n'a été fait dans une vraie appli aveugle, seulement dans la fenêtre jetable.
- Les captures ne sont pas publiées : ce sont des pages de tiers. `pages.py` et `anchors.py --shoot` les refont, les chiffres bougeront un peu.

## Relancer

```
uv pip install playwright opencv-python-headless numpy winrt-runtime winrt-Windows.Media.Ocr winrt-Windows.Graphics.Imaging winrt-Windows.Storage.Streams winrt-Windows.Globalization winrt-Windows.Foundation winrt-Windows.Foundation.Collections
python pages.py            # créer d'abord le dossier shots/
python bench.py
python anchors.py --shoot
python realapps.py CHEMIN/cua-driver.exe
python ident.py CHEMIN/cua-driver.exe
python aveugle.py CHEMIN/cua-driver.exe --visible
python reflexe.py teleport glide   # bouge la souris environ 15 s ; demande windows-capture
python cibles.py && python lire.py
python court.py && python melange.py
```

Le détecteur demande en plus `rfdetr`, PyTorch et le fichier [UI-DETR-1](https://huggingface.co/racineai/UI-DETR-1) (MIT). `detecteur.py` le charge sans exécuter le code qu'un tel fichier peut contenir.

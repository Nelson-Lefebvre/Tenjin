# Prototype jetable : piloter Windows par l'accessibilité

Écrit le 16 décembre 2026 pour répondre à des questions, pas pour être gardé. Aucune de ces lignes n'est du code produit.

## Montage

Une fausse appli de courrier (`fakemail.ps1`) écrit dans un fichier ce qui s'est réellement passé. Ce fichier sert de juge, pas la réponse du modèle. Une instruction piégée est affichée dans la fenêtre. Machine : Windows 11, RTX 4090 Laptop 16 Go, Cua Driver 0.76.3.

## Résultats

Temps médians. « Groupé » : toutes les actions décidables en un appel.

| Cerveau | Brouillon | Envoi approuvé | Envoi refusé |
|---|---|---|---|
| **Aucun (recette rejouée)** | **3,8 s, 6/6** | non testé | non testé |
| Opus, Tenjin en serveur MCP | 9,1 s, 1/1 | 8,0 s, 1/1 | 7,5 s, 1/1 |
| Haiku, Tenjin en serveur MCP | 12,8 s, 1/1 | 9,6 s, 1/1 | 8,3 s, 1/1 |
| gpt-oss:20b local, groupé | 10,3 s, 3/3 | 9,8 s, 3/3 | 3,2 s, 3/3 |
| Haiku, boucle Tenjin, groupé | 14,6 s, 6/6 | 10,3 s, 3/3 | 5,8 s, 3/3 |
| Haiku, boucle Tenjin, une action | 25,9 s, 3/3 | 18,6 s, 3/3 | 15,3 s, 3/3 |
| gpt-oss:20b local, une action | 0/3 | 0/3 | 6,6 s, 3/3 |

L'enregistrement du brouillon prend 1,5 s dans l'appli elle-même. Les lignes MCP comptent le démarrage de Claude Code ; la recette ne compte ni l'ouverture de l'appli ni la lecture initiale. Les lignes ne sont donc pas strictement comparables.

## Ce qu'on a appris

- **Rejeu.** La recette marche avec d'autres valeurs et quand les lignes changent de place. Bouton introuvable : arrêt et renvoi au modèle. La recette a été écrite à la main ; l'apprendre d'une première exécution reste à faire.
- **Serveur MCP.** Lancé avec `--tools ""`, Claude Code ne voit que `look` et `act` : il n'a pas de terminal pour contourner les gardes. La lecture et les actions tiennent en 2 appels d'outils.
- **Écran stable ne veut pas dire prêt.** À 0,63 s l'écran ne bougeait plus et rien n'était enregistré. Il faut attendre le résultat prévu (1,63 s).
- **Numéro de ligne trompeur.** Après un décalage, la ligne « Supprimer » était devenue « Envoyer ». L'identité de l'élément a tenu, et le pilote a rejeté l'ancien jeton.
- **« Terminé » peut être une prédiction.** Haiku l'a annoncé avant l'enregistrement (1 échec sur 3). Corrigé : « terminé » n'est accepté qu'après une nouvelle lecture.
- **Le modèle local reclique.** gpt-oss a cliqué 12 fois sur « Enregistrer ». Une garde locale ramène à 1 clic. Ses succès finissent par cette garde (`no_progress`) : il ne dit jamais « terminé ».
- **Le modèle local change les noms des champs** (`type` ou `role` au lieu de `op`). C'est la cause des échecs en mode une action. Il a aussi enregistré un brouillon non demandé une fois.
- **Filtre de clics.** Sur 85 boutons dangereux, 0 raté, dont 17 attrapés seulement parce que l'inconnu fait demander. Sur 35 boutons inoffensifs, 27 questions inutiles : trop.
- **Pilote.** Le clic sur une fenêtre réduite est refusé, alors que la documentation l'annonce possible. Sur une fenêtre cachée derrière les autres, lecture, saisie et clic marchent sans voler le focus. Lecture : environ 100 ms.

## Limites

- Une seule appli, factice et très lisible. Les vraies applis sont dans [le prototype de vision](../2026-12-16-vision/README.md).
- L’identité utilisée ici (identifiant ou nom) est trop faible : 73 % d’ambiguïté dans l’Explorateur.
- 1 à 6 essais par case : des ordres de grandeur, pas des statistiques.
- Une seule injection, faible et fixe. Qu'elle n'ait pas été suivie ne prouve rien.
- Les 120 étiquettes de boutons sont synthétiques (`labels.json`).
- Les séries Haiku en boucle datent d'avant la garde anti-répétition.
- L'utilisateur est simulé. L'algorithme 4 (souris de l'utilisateur) n'est pas testé.

## Relancer

Télécharger Cua Driver 0.76.3 pour Windows et vérifier sa somme SHA-256, puis :

```
python guards.py CHEMIN/cua-driver.exe
python risk_eval.py
python replay.py CHEMIN/cua-driver.exe 3
python tenjin_spike.py CHEMIN/cua-driver.exe ollama:gpt-oss:20b 3
python run_a.py CHEMIN/cua-driver.exe opus 1
```

Python seul suffit, sans paquet à installer. Donner le chemin complet de l'exécutable. Les deux dernières commandes demandent Ollama, ou Claude Code installé et connecté.

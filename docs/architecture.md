# Architecture de Tenjin

**Statut : proposition du 16 décembre 2026, à approuver avant d'écrire le produit.** Chiffres tirés de nos [prototypes](../prototypes/) sauf mention contraire. Contexte : [état de l'art](etat-de-l-art.md).

## But

Un agent qui utilise Windows à la place de l'utilisateur, **vite**, avec l'abonnement ou le modèle local qu'il a déjà. La vitesse vient des appels au modèle qu'on évite, pas d'un modèle plus gros.

- **Visé :** une tâche déjà faite se refait sans modèle ; une tâche nouvelle demande un ou deux appels.
- **Pas visé en v1 :** la voix, macOS et Linux, plusieurs agents à la fois, les jeux.
- **Échec, même si tout marche :** un clic dangereux sans accord, ou tant de questions que l'utilisateur dit oui sans lire.

## Approches comparées

| | Principe | Pour | Contre |
|---|---|---|---|
| **A, choisie** | Tenjin est un serveur MCP ; Claude Code ou un modèle local s'en sert | Abonnement de l'utilisateur, peu de code, testé 6 fois sur 6 | Interface à faire à part |
| B | Appli autonome avec sa propre boucle | Tout contrôler | Refaire ce que l'agent fait déjà |
| C | Plateforme complète, extensions, base vectorielle | Ambitieuse | Hors de portée d'une personne |

Au choix A s'ajoute le **rejeu de recettes**, qui marche aussi sans agent.

**Pourquoi ne pas reprendre un clone existant ?** [Freefall](https://github.com/walidboulanouar/freefall) (MIT, créé le 15 décembre 2026) fait déjà beaucoup : voix, modes, serveur MCP, gardes. Il vise d'abord macOS. Son client Windows est un aperçu : le mode qui pilote la vraie souris y est refusé, et ses auteurs disent que cette partie n'a pas encore tourné sur un vrai bureau. Tenjin n'a de sens que s'il fait mieux sur trois points : **Windows d'abord, visée locale, recettes sans modèle**. Sa licence permet de réutiliser son code en gardant la mention d'origine. À réévaluer avant l’étape 5, le corbeau.

## Vue d'ensemble

```
   Toi
    |  raccourci, texte                        corbeau : état, stop, accord
    v                                                   ^
+---------------------------- Tenjin (local) -----------|-------------+
|  Recettes ----> Exécuteur ----> Gardes ---------------+             |
|     ^               |             |                                 |
|     |               v             v                                 |
|     |            Vue de l'écran : arbre > image apprise > contours  |
+-----|---------------|-----------------------------------------------+
      |               v
  Claude Code     Cua Driver 0.76.3  ---->  applis Windows
  ou Ollama       (processus séparé)
  (tâche nouvelle seulement)
```

## Voir et viser, le cœur de Tenjin

Deux boucles séparées. **La lente décide quoi faire, la rapide trouve où et clique.** Le grand modèle ne donne jamais de coordonnées : il dit « clique sur Envoyer », et le code local trouve le bouton.

```
Boucle lente (0,5 à 9 s)     Claude, Ollama ou recette  -->  « clique sur Envoyer »
                                                                    |
Boucle rapide (quelques ms)  image > ce qui a changé > viser > garde > clic > vérifier
                                 ^________________________________________|
```

**Viser, du plus rapide au plus lent.** On passe au suivant seulement si le précédent refuse.

| Méthode | Temps | Résultat mesuré |
|---|---|---|
| Image apprise | 30 à 60 ms | 86 à 96 % en conditions proches, 0 mauvais clic sur 1 407 |
| Accessibilité Windows | 40 à 180 ms | Exact quand l'appli répond |
| Lire le texte à l'écran | 128 ms une fois par écran, puis 6 ms par demande | Texte : 67 % juste, 31 % refus, 3 % faux. Icônes : 3 % juste |
| Petit modèle de visée | non mesuré | Prévu pour les icônes et les doublons |
| Grand modèle avec capture | plusieurs secondes | Dernier recours |

Les 3 % d'erreurs du texte sont trop pour un clic dangereux : celui-ci exige deux méthodes d'accord.

**Cliquer.** Téléporter la souris, sans la faire glisser. Un seul envoi contient le déplacement et le clic.

| Réaction, de l'apparition d'une cible au clic reçu | Médiane | Cibles en 6 s |
|---|---|---|
| **Souris téléportée** | **18 ms** | 269 et 288, aucune ratée |
| Souris glissée en un quart de seconde | 278 ms | 21, aucune ratée |

C'est un réflexe sur un carré rouge, **sans modèle** : cela mesure la mécanique, pas la compréhension d'un écran. Le glissement coûterait 15 fois plus. Le corbeau montre où Tenjin agit, donc la souris n'a pas besoin de glisser pour être suivie.

Avant chaque clic : vérifier que le point appartient à la bonne fenêtre et que l'utilisateur n'a pas bougé la souris. Après : la souris revient où elle était. Si l'utilisateur travaille, utiliser le clic en arrière-plan, qui ne touche pas à la souris.

**Segmenter seulement ce qui change.** Comparer un pixel sur quatre prend 0,45 ms au lieu de 41 ms et trouve la même zone, à 4 pixels près. Un détail plus fin que 4 pixels peut être manqué.

**Le petit modèle de visée à essayer d'abord :** [Dexter-1](https://huggingface.co/SteelmanLabs/Dexter-1-0.8B), 0,8 milliard de paramètres, Apache-2.0, sorti le 10 décembre 2026. Il lit l'écran en vidéo et renvoie une position et un geste toutes les 133 ms environ sur une carte de classe 4090 (*auteurs*), et son dépôt contient un adaptateur Windows. Sa base, [Holo-3.1-0.8B](https://huggingface.co/Hcompany/Holo-3.1-0.8B), est aussi en Apache-2.0. **Ni l'un ni l'autre n'a encore été essayé ici.** Sans carte graphique, Tenjin doit marcher sans lui.

## L'échelle de vitesse

On descend d'une marche seulement si la précédente refuse.

| Marche | Quand | Coût mesuré |
|---|---|---|
| 1. Recette | Tâche déjà faite | 3,8 s pour un brouillon complet, dont 1,5 s d'attente de l'appli, **0 appel** |
| 2. Réparation locale | Un élément a bougé | 30 à 180 ms, **0 appel** |
| 3. Plan groupé | Tâche nouvelle | 7,5 à 9,1 s avec Opus, démarrage de Claude Code compris |
| 4. Nouveau regard | Une vérification échoue | Un appel de plus à chaque fois |

## Voir l'écran

Trois niveaux, du plus sûr au moins sûr. Aucun n'est un LLM.

1. **Arbre d'accessibilité**, 40 à 180 ms. Chrome, Explorateur et les applis Windows classiques. Certaines applis Electron dorment : on interroge, on attend 3 s, on redemande. VS Code passe ainsi de 13 à 160 éléments.
2. **Image apprise**, 30 à 60 ms. Pour les applis aveugles comme Discord et Steam. La recette garde une petite image du bouton et la recherche à l'écran. 0 mauvais clic sur 1 407 essais ; dans le doute, refus.
3. **Contours**, 24 ms, puis lecture du texte zone par zone, 3 à 5 ms chacune. Pour découvrir une appli aveugle la première fois. Trouve 76 % des éléments et propose des zones numérotées au modèle.

On choisit le niveau 2 ou 3 quand une fenêtre visible donne moins de 10 éléments utiles après le réveil. Ce seuil est provisoire.

**Agir dans une appli aveugle.** Essayé sur une fenêtre Chrome jetable :

- le clic en arrière-plan marche et laisse le focus à l'utilisateur ;
- la frappe en arrière-plan est refusée : Tenjin prend le focus environ 0,1 s, écrit, puis le rend ;
- une fenêtre Chromium **entièrement recouverte cesse de se dessiner**. Tenjin doit détecter la capture vide et demander de la découvrir, ou relancer l'appli avec l'option adaptée, avec l'accord de l'utilisateur.

**Segmentation dans le temps.** Entre deux images, seule la zone modifiée est relue. Voir plus haut.

## Reconnaître un élément

Identité = rôle + identifiant + nom + 3 parents. Dans l'Explorateur, l'ambiguïté passe de 73 % à 0 %. Si deux éléments correspondent encore, refuser et descendre d'une marche.

## Les recettes

Une recette est écrite après une réussite : on garde les étapes exécutées et vérifiées, sans le raisonnement.

```json
{
  "nom": "brouillon",
  "appli": "OUTLOOK.EXE",
  "champs": ["destinataire", "objet", "message"],
  "etapes": [
    {"faire": "saisir", "cible": {"role": "Edit", "id": "to", "nom": "À", "parents": ["…"]}, "champ": "destinataire"},
    {"faire": "cliquer", "cible": {"role": "Button", "id": "save", "nom": "Enregistrer"}, "attendre": "Brouillon enregistré"}
  ]
}
```

- **Jamais de valeurs saisies** dans le fichier, seulement le nom des champs. Les champs de mot de passe ne s'enregistrent pas.
- Chaque clic a un résultat attendu. Sans lui, la recette s'arrête et le modèle reprend depuis l'écran réel.
- Un envoi, un paiement ou une suppression **redemande toujours**, même dans une recette connue.
- L'utilisateur choisit la recette par son nom, ou l'agent le fait. Relier une phrase libre à une action avec un petit modèle de texte n'a réussi que 10 fois sur 20 : écarté.

## Les gardes

Du code fixe, dans Tenjin. Le modèle propose, les gardes décident.

1. **Effet du clic.** Sûr, dangereux ou inconnu ; seul « sûr » passe sans question. Pour éviter la lassitude, un clic inconnu accepté une fois est retenu pour ce bouton, dans cette appli. Jamais pour les clics dangereux.
2. **Écran prêt.** Attendre le résultat prévu, pas seulement une image immobile.
3. **Bon élément.** Voir ci-dessus.
4. **Reprise en main.** Windows marque les événements envoyés par un programme. Une vraie frappe ou un vrai clic **dans la fenêtre pilotée** met en pause. Ailleurs, l'utilisateur continue à travailler. Bouton stop et double Échap partout.
5. **Lot d'actions.** Chaque action du lot repasse les gardes. Même bouton, même état : pas de deuxième clic. Deux blocages de suite : arrêt.

**Périmètre.** Tenjin n'agit que dans la fenêtre de la tâche. Sa propre fenêtre d'accord est interdite au pilote, pour que l'agent ne puisse pas s'approuver lui-même.

## Brancher l'agent

Quatre outils, pas soixante-trois : `regarder`, `agir`, `recettes`, `lancer`. Petit vocabulaire, donc utilisable par un modèle local.

Claude Code est lancé avec `--tools ""` et une configuration MCP limitée à Tenjin. Vérifié : il ne voit que nos outils, donc ni terminal ni fichiers pour contourner les gardes. **Si l'utilisateur branche Tenjin dans un agent qui garde son terminal, cette protection disparaît** ; la documentation devra le dire.

Pour un modèle local : mêmes outils, réponses vérifiées, et tolérance aux noms de champs inventés.

## Le corbeau

Une petite fenêtre transparente, au-dessus des autres, qui laisse passer les clics sauf sur ses boutons. Comme la pastille de Skydive : un état, le nom de la tâche, un arrêt.

| État | Pose |
|---|---|
| Au repos / à l'écoute | sommeil / attentif |
| Lit l'écran / réfléchit | lecture / ampoule |
| Agit | ordinateur ou curseur |
| Demande / alerte | question / alerte |
| Réussi / en pause | étoiles / de dos |

Les réponses s'affichent à côté de l'élément concerné.

## Choix techniques

| Choix | Raison |
|---|---|
| **Python** | Tout est déjà prouvé avec. Le temps part dans l'appli et le modèle, pas dans le langage |
| **OpenCV et OCR de Windows** | Pas de carte graphique, pas de modèle à télécharger |
| **Cua Driver 0.76.3**, processus séparé | Épinglé, vérifié par somme SHA-256, télémétrie coupée |
| **Fichiers JSON locaux** pour les recettes | Lisibles, modifiables, sans base de données |

**Écarté après mesure :** le détecteur neuronal UI-DETR-1 (57 % contre 76 % pour les contours, et plus de 4 Go à installer), le petit modèle de texte (10 sur 20). Le détecteur reste une option pour les icônes, où il est un peu meilleur (61 % contre 56 %).

## Vie privée

Tout reste sur la machine, sauf ce que l'agent reçoit : avec Claude ou ChatGPT, **le texte de la fenêtre pilotée part chez leur fournisseur**. Avec Ollama ou une recette, rien ne sort. Les images de boutons sont découpées au plus près et jamais envoyées.

## Étapes

1. **Voir et viser** : capture, zone changée, trois méthodes de visée, clic téléporté, gardes 3 et 4. Essai de Dexter-1 sur les icônes.
2. **Recettes** sur le Bloc-notes et l'Explorateur : apprendre d'une exécution, rejouer, refuser.
3. **Applis aveugles** : recette par image de bout en bout dans la fenêtre jetable, puis dans Discord sur un salon privé, avec l'accord de l'utilisateur.
4. **Gardes** 1 et 4 avec la vraie fenêtre d'accord.
5. **Corbeau.**
6. **Mesure** sur 20 tâches réelles : temps, réussite, questions posées, clics dangereux.

Chaque étape doit marcher avant la suivante. On s'arrête pour revoir le plan si l'étape 3 échoue.

## Risques

- **Discord et Steam n'ont pas été pilotés.** Clic et frappe marchent dans une fenêtre jetable du même moteur, pas encore dans ces applis.
- La frappe au premier plan prend le focus : si l'utilisateur tape à ce moment, une lettre peut partir au mauvais endroit. À protéger par la garde 4.
- L'image apprise casse au changement de zoom (2 % retrouvés) et souvent en mode sombre (59 %) : il faut réapprendre.
- Lancer Claude Code depuis Tenjin n'est pas explicitement couvert par les règles d'Anthropic.
- Une instruction piégée dans une fenêtre peut toujours tromper le modèle. Les gardes limitent les dégâts, elles ne l'empêchent pas.
- Cua Driver change vite.
- Licence : GPLv3 aujourd'hui, choix commercial non tranché.

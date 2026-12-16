# Architecture de Tenjin

**Statut : étape 1 codée le 16 décembre 2026, le reste est une proposition.** Chiffres tirés de nos [prototypes](../prototypes/) sauf mention contraire. Contexte : [état de l'art](etat-de-l-art.md).

## But

Un agent qui utilise Windows à la place de l'utilisateur, **vite**, avec l'abonnement ou le modèle local qu'il a déjà. La vitesse vient des appels au modèle qu'on évite, pas d'un modèle plus gros.

- **Visé :** une tâche déjà faite se refait sans modèle ; une tâche nouvelle demande un ou deux appels.
- **Pas visé en v1 :** le suivi des yeux, macOS et Linux, jouer à des jeux d'action. Discord et Steam viennent avec la visée par image.
- **Échec, même si tout marche :** un clic dangereux sans accord, ou tant de questions que l'utilisateur dit oui sans lire.

## Approches comparées

| | Principe | Pour | Contre |
|---|---|---|---|
| **A, choisie** | Un moteur local, deux entrées : le corbeau avec Ollama, et un serveur MCP pour Claude Code ou Codex | Abonnement de l'utilisateur, testé 6 fois sur 6 côté MCP | Deux entrées à tenir |
| B | Appli autonome avec sa propre boucle | Tout contrôler | Refaire ce que l'agent fait déjà |
| C | Plateforme complète, extensions, base vectorielle | Ambitieuse | Hors de portée d'une personne |

Au choix A s'ajoute le **rejeu de recettes**, qui marche aussi sans agent.

**Pourquoi ne pas reprendre un clone existant ?** Les deux plus proches, regardés le 16 décembre 2026 :

| | [Freefall](https://github.com/walidboulanouar/freefall) 0.2.0 | [DeskDive](https://github.com/lymvista/DeskDive) 0.2.0 |
|---|---|---|
| Licence | MIT | MIT ou Apache-2.0 |
| Sous Windows | Aperçu ; la vraie souris est refusée | Se lance, diagnostic correct ; tâches non essayées |
| Comment il voit | Accessibilité et image | Image seulement, aucun code d'accessibilité trouvé |
| À reprendre | Plusieurs actions envoyées d'un coup, liste de mots dangereux en dix langues | Pastille exclue de ses propres captures, vérification après l'action |
| À ne pas refaire | Texte tapé deux fois puis « réussi » (1 essai sur 4) ; « ne l'envoie pas » bloque toute la tâche | À essayer |

Tenjin n'a de sens que s'il fait mieux sur ces points : **Windows d'abord, vérification réelle de chaque action, visée locale, recettes sans modèle**. Du code peut être repris en gardant la mention d'origine.

## L'expérience

**Le corbeau remplace le texte de réflexion.** On ne lit pas un raisonnement qui défile : la pose dit l'état, une bulle dit une phrase.

- **Parler :** micro ouvert, sans touche : chaque phrase est transcrite puis triée par le modèle local (demande, suite de la précédente, ou pas pour Tenjin). Ou taper dans un champ au-dessus du corbeau. Le son reste en mémoire le temps d'une phrase, et le micro se ferme d'un clic.
- **Couper :** « non, plutôt mercredi » corrige la tâche en cours sans la recommencer.
- **Suivre :** le corbeau se pose à côté de l'élément sur lequel il agit. La souris de l'utilisateur ne bouge pas quand l'appli l'accepte.
- **Accepter :** la question s'affiche à côté du bouton concerné, avec le contenu exact : « Envoyer à marie@… ? ». Interdire une action (« ne l'envoie pas ») la ferme, sans bloquer le reste.
- **Arrêter :** clic sur le corbeau ou double Échap.
- **Finir :** il annonce ce qu'il a **relu à l'écran**, pas ce que le modèle affirme.

## Temps réel

Le corbeau réagit avant le modèle, et la première action part pendant que le modèle écrit encore la suite. [Mesures](../prototypes/2026-12-16-temps-reel/README.md) :

| Moment | Temps | Objectif |
|---|---|---|
| Le corbeau bouge | à mesurer | moins de 0,1 s |
| Comprendre la voix, après la fin de la phrase | 135 ms, voix de synthèse | moins de 0,3 s |
| Première action décidée, liste de boutons en texte | 195 ms (qwen3.5:9b), 393 ms (gpt-oss:20b) | moins de 0,5 s |
| Brouillon fini et relu | à mesurer | moins de 3 s |

Trois règles en découlent :

- **Pas d'image quand l'appli donne sa liste de boutons.** Une image entière coûte 1 s.
- **Réponse en lignes simples, pas en JSON** : plan entier 5 fois plus rapide avec qwen, 1,4 fois avec gpt-oss, et plus juste.
- **Le modèle nomme l'élément, le code le retrouve.** Avec des numéros, « ouvre le dossier 12 » cliquait l'élément 12. Avec des repères de deux lettres, le petit modèle prenait le voisin : 0 dossier sur 5. En recopiant le nom : 5 sur 5.

## Accord : trois modes, au choix

Comme dans Claude Code, on change de mode à tout moment, et le corbeau montre lequel est actif.

| Mode | Actions ordinaires | Prendre la souris ou le clavier | Envoyer, payer, supprimer |
|---|---|---|---|
| **Demander** | Demande pour chaque lot | Demande | Demande |
| **Auto**, par défaut | Agit | Agit tout de suite | Demande |
| **Tout accepter** | Agit | Agit tout de suite | Agit, pour cette tâche seulement |

« Tout accepter » se coupe seul à la fin de la tâche. Les mots de passe ne sont jamais saisis, dans aucun mode. Les gardes décrites plus bas valent pour le mode Auto.

## Faire plusieurs choses à la fois

Une tâche par fenêtre. Lire plusieurs fenêtres et agir en arrière-plan se fait en parallèle. La souris et le clavier réels sont uniques : une seule tâche les prend à la fois.

Le modèle local, lui, **ne gagne rien** au parallélisme. Mesuré avec qwen3.5:9b sur une RTX 4090 pour portable : 1,1 s pour une image, 2 s pour deux, 4 s pour quatre. Les demandes y font donc la queue. En ligne, l'offre d'Ollama accepte 3 demandes à la fois.

## Regarder en continu

Skydive reçoit la vidéo de l'écran. Sans modèle vidéo ouvert équivalent, Tenjin envoie **seulement la zone qui vient de changer** :

| Ce que le modèle local regarde | Temps | Jetons |
|---|---|---|
| Écran 1920×1080 entier | 1 045 ms | 2 068 |
| Moitié de la taille | 327 ms | 538 |
| Zone de 640×400 | 187 ms | 268 |
| Zone de 320×200 | 150 ms | 88 |

Soit environ 5 regards par seconde, et aucun quand rien ne bouge. Médiane de 5 essais, question oui ou non. Usages : « préviens-moi quand l'export est fini », « clique dès que le bouton apparaît ».

## Chercher dans les documents

Windows tient déjà un index du contenu des fichiers. Essai sur une vraie machine : environ 300 000 éléments, réponse en 0,4 à 0,9 s, rien à installer. Tenjin s'en sert, lit les meilleurs documents et répond **en citant le fichier**.

- L'index trouve des mots, pas des idées : une phrase entière a donné 0 résultat. Le modèle la découpe d'abord en mots et synonymes.
- Une base vectorielle ne s'ajoute que si cela ne suffit pas, mesure à l'appui.
- Par défaut, les documents ne sont lus que par un modèle local. Les envoyer en ligne demande un accord.

## Comprendre l'utilisateur

Du plus sûr au plus flou : ce qu'il écrit, le texte sélectionné, la fenêtre active, l'élément sous la souris, ses recettes, un fichier de préférences **lisible et modifiable**. Pas d'enregistrement permanent de l'écran, pas de lecture du presse-papiers.

**Suivi des yeux : expérience pour la fin, coupée par défaut.** Une webcam se trompe d'environ [2,3 cm](https://arxiv.org/html/2508.19544v1) (chiffre des auteurs, sur téléphones et tablettes), plus large qu'un bouton. Elle ne peut donc pas viser. Elle peut dire quelle partie de l'écran est regardée, pour comprendre « résume ça ». La souris et la sélection le font déjà sans caméra : le regard n'est gardé que s'il fait mieux. Images traitées sur place, jamais enregistrées.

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
  Claude Code     Accessibilité de Windows  ---->  applis
  ou Ollama       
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
| Petit modèle de visée, Holo-3.1-0.8B | 1 s | 79 % juste, 21 % faux. Icônes : 45 % juste |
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

**Le petit modèle de visée : [Holo-3.1-0.8B](https://huggingface.co/Hcompany/Holo-3.1-0.8B)**, 0,8 milliard de paramètres, Apache-2.0, 2 Go de mémoire graphique. Essayé sur 263 cibles :

| Méthode | Juste | Refusé | Faux | Temps |
|---|---|---|---|---|
| Texte seul | 59 % | 38 % | 3 % | 6 ms |
| Holo seul | 79 % | 0 % | 21 % | 1 s |
| **Texte, puis Holo si refus** | **86 %** | 0 % | 14 % | 6 ms dans 62 % des cas, 1 s sinon |
| Seulement si les deux sont d'accord | 48 % | 51 % | 1 cas sur 263 | 1 s |

- **Holo ne refuse jamais : il se trompe en silence**, une fois sur cinq, et une fois sur deux sur les icônes. Son point n'est donc jamais cliqué sans contrôle : l'écran doit réagir comme prévu, et un clic dangereux exige l'accord des deux méthodes.
- **La lenteur vient de l'écriture.** Lire l'écran prend 0,39 s, écrire la réponse 1,8 s. En ne lui laissant écrire que les chiffres, on passe de 2,2 s à 1 s sans perte.
- Réduire l'image coûte cher : 82 % en pleine taille, 64 % aux deux tiers, 29 % à moitié.
- Recaler son point sur les contours n'aide pas : 82 % au lieu de 86 %. Écarté.
- Pistes pour descendre sous 0,5 s, non essayées : un moteur d'exécution plus rapide, et ne lui montrer que la zone qui a changé.

**[Dexter-1](https://huggingface.co/SteelmanLabs/Dexter-1-0.8B) : pas retenu pour l'instant.** C'est un pilote qui bouge la souris pas à pas, pas un viseur. Rejoué sur images fixes, il a cliqué juste 4 fois sur 48, à 0,56 s par pas au lieu des 0,13 s annoncées par ses auteurs. Notre rejeu n'est pas son vrai programme : ce résultat ne prouve pas qu'il est mauvais.

Sans carte graphique, Tenjin garde les trois premières méthodes.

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
- Un envoi, un paiement ou une suppression **redemande**, même dans une recette connue, sauf en mode « Tout accepter ».
- L'utilisateur choisit la recette par son nom, ou l'agent le fait. Relier une phrase libre à une action avec un petit modèle de texte n'a réussi que 10 fois sur 20 : écarté.

## Les gardes

Du code fixe, dans Tenjin. Le modèle propose, les gardes décident.

1. **Effet du clic.** Sûr, dangereux ou inconnu ; seul « sûr » passe sans question. Pour éviter la lassitude, un clic inconnu accepté une fois est retenu pour ce bouton, dans cette appli. Jamais pour les clics dangereux.
2. **Écran prêt.** Attendre le résultat prévu, pas seulement une image immobile.
3. **Bon élément.** Voir ci-dessus.
4. **Reprise en main.** Windows marque les événements envoyés par un programme. Une vraie frappe ou un vrai clic **dans la fenêtre pilotée** met en pause. Ailleurs, l'utilisateur continue à travailler. Bouton stop et double Échap partout.
5. **Lot d'actions.** Chaque action du lot repasse les gardes. Même bouton, même état : pas de deuxième clic. Deux blocages de suite : arrêt.

**Périmètre.** Tenjin n'agit que dans la fenêtre de la tâche. Sa propre fenêtre d'accord est interdite au pilote, pour que l'agent ne puisse pas s'approuver lui-même.

## Modèles et abonnements

| Choix | Comment | Coût |
|---|---|---|
| **Ollama local**, par défaut | Corbeau, modèle qui lit les images | Gratuit |
| **Ollama en ligne** | Même code, même adresse locale, modèle plus gros | [20 $/mois, 60 $ d'usage inclus](https://ollama.com/pricing), ou à l'usage |
| **Claude Code, Codex** | L'utilisateur y branche Tenjin par MCP | Son abonnement |

Le corbeau **ne se connecte pas lui-même à un compte Claude** : Anthropic [n'autorise pas](https://code.claude.com/docs/en/legal-and-compliance) une appli tierce à faire passer ses demandes par l'abonnement de ses utilisateurs. Le branchement MCP laisse Claude Code faire ses propres appels.

Le cerveau se choisit dans les réglages : **local** ou **Claude Code par MCP**. Tenjin ne passe jamais en ligne de lui-même. S'il bloque, le corbeau le dit.

**Entraîner un petit modèle local : plus tard, sur un besoin mesuré.** Le meilleur candidat est la visée des icônes, où Holo-3.1-0.8B ne réussit que 45 % du temps. Les recettes réussies et relues donnent des exemples vérifiés : une image, une demande, le bon endroit. Elles ne servent qu'avec l'accord de l'utilisateur et restent sur sa machine. Les réponses d'un modèle en ligne ne servent pas à entraîner sans avoir lu ses conditions. On garde le modèle entraîné seulement s'il bat l'original sur des applis qu'il n'a jamais vues.

## Brancher l'agent

Deux outils aujourd'hui, `regarder` et `agir` ; `recettes` viendra avec l'étape 2. Petit vocabulaire, donc utilisable par un modèle local.

Claude Code est lancé avec `--tools ""` et une configuration MCP limitée à Tenjin. Vérifié : il ne voit que nos outils, donc ni terminal ni fichiers pour contourner les gardes. **Si l'utilisateur branche Tenjin dans un agent qui garde son terminal, cette protection disparaît** ; la documentation devra le dire.

Pour un modèle local : mêmes outils, réponses vérifiées, et tolérance aux noms de champs inventés.

## Le corbeau

Une petite fenêtre transparente, au-dessus des autres, qui laisse passer les clics sauf sur ses boutons. Comme la pastille de Skydive : un état, le nom de la tâche, un arrêt.

| État | Pose |
|---|---|
| Au repos / à l'écoute | sommeil / attentif |
| Lit l'écran / réfléchit | lecture / ampoule |
| Cherche dans les documents | livre |
| Passe d'une appli à l'autre | vol |
| Agit | ordinateur ou curseur |
| Demande / alerte | question / alerte |
| Réussi / en pause | étoiles / de dos |

Les réponses s'affichent à côté de l'élément concerné.

## Choix techniques

| Choix | Raison |
|---|---|
| **Python** | Tout est déjà prouvé avec. Le temps part dans l'appli et le modèle, pas dans le langage |
| **OpenCV et OCR de Windows** | Pas de carte graphique, pas de modèle à télécharger |
| **Accessibilité de Windows en direct**, sans Cua Driver | Un appel lit toute la fenêtre. Ni programme à installer, ni télémétrie |
| **Fichiers JSON locaux** pour les recettes | Lisibles, modifiables, sans base de données |

**Écarté après mesure :** le détecteur neuronal UI-DETR-1 (57 % contre 76 % pour les contours, et plus de 4 Go à installer), le petit modèle de texte (10 sur 20). Le détecteur reste une option pour les icônes, où il est un peu meilleur (61 % contre 56 %).

## Vie privée

Tout reste sur la machine, sauf ce que l'agent reçoit : avec Claude ou ChatGPT, **le texte de la fenêtre pilotée part chez leur fournisseur**. Avec Ollama ou une recette, rien ne sort. Les images de boutons sont découpées au plus près et jamais envoyées.

## Étapes

1. **Le corbeau agit** : voix et texte, choix du cerveau, modes d'accord, actions groupées en arrière-plan, relecture après chaque action, accord, arrêt. Banc d'essai : la fausse appli de courrier, puis le Bloc-notes, Chrome et l'Explorateur.
2. **Recettes** : apprendre d'une réussite, rejouer sans modèle, refuser.
3. **Voir et viser** : zone changée, lecture du texte, Holo-3.1-0.8B en secours, clic téléporté. Applis aveugles, dont Discord avec l'accord de l'utilisateur.
4. **Plusieurs tâches** et **regarder en continu**.
5. **Documents** par l'index de Windows.
6. **Mesure** sur 20 tâches réelles, contre Freefall et DeskDive : temps, réussite, questions posées, clics dangereux.
7. **Essais** : entraîner la visée des icônes, suivi des yeux.

Chaque étape doit marcher avant la suivante. Objectif de l'étape 1 : 20 brouillons justes sur 20 dans la fausse appli, aucun texte doublé, aucun faux « réussi ».

## Risques

- **Discord et Steam n'ont pas été pilotés.** Clic et frappe marchent dans une fenêtre jetable du même moteur, pas encore dans ces applis.
- La frappe au premier plan prend le focus : si l'utilisateur tape à ce moment, une lettre peut partir au mauvais endroit. À protéger par la garde 4.
- L'image apprise casse au changement de zoom (2 % retrouvés) et souvent en mode sombre (59 %) : il faut réapprendre.
- Une instruction piégée dans une fenêtre peut toujours tromper le modèle. Les gardes limitent les dégâts, elles ne l'empêchent pas.
- La recherche de documents dépend de l'index de Windows : un dossier non indexé reste invisible.

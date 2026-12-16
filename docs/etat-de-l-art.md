# État de l'art : agents qui utilisent un ordinateur

Arrêté au 16 décembre 2026. Les projets et les modèles bougent chaque semaine : revérifier avant de s'appuyer sur un chiffre.

**Niveau de preuve.** *Mesuré* : testé ici, voir [le prototype](../prototypes/2026-12-16-boucle-uia/README.md). *Auteurs* : chiffre annoncé par ceux qui vendent ou publient l'outil. Pour les articles, seuls les résumés ont été lus, sauf mention contraire.

## 1. Ce qu'il faut retenir

1. **Le temps part dans les appels au modèle.** C'est la part principale de la latence selon [OSWorld-Human](https://arxiv.org/abs/2506.16042), et 65 à 74 % du temps total dans notre prototype avec Haiku (*mesuré*).
2. **Le meilleur gain vient des appels qu'on ne fait pas.** Rejouer une tâche apprise, compiler un plan entier, regrouper les actions. Un modèle plus rapide ne vient qu'ensuite.
3. **Un agent open source ne copiera pas Skydive.** Skydive repose sur un modèle qui voit l'écran en vidéo continue, sans équivalent ouvert que nous ayons trouvé. Tenjin doit gagner par la logique locale.
4. **L'injection d'instructions n'est pas résolue.** Les défenses confiées au modèle cèdent. Les contrôles doivent être du code, hors du modèle.

## 2. Aller vite sans dépendre du modèle

| Idée | Travaux | Résultat annoncé (*auteurs*) |
|---|---|---|
| Rejouer une démonstration, sans modèle | [GPA](https://arxiv.org/abs/2604.01676) | environ 10 fois plus rapide que Gemini 3 Pro avec outils d'écran, meilleur taux de réussite (essai pilote) |
| Enregistrer une fois, rejouer souvent | [AppAgent-Claw](https://arxiv.org/abs/2606.05171) | aucun appel au modèle pendant l'exécution |
| Compiler la tâche en code, avec conditions avant et après chaque outil | [Agent JIT](https://arxiv.org/abs/2605.21470) | 10,4 fois plus rapide que Browser-Use, précision +28 % |
| Réutiliser des plans | [Agentic Plan Caching](https://arxiv.org/abs/2506.14852) | coût −50 %, latence −27 % |
| Réutiliser des plans d'assistant | [AgentReuse](https://arxiv.org/abs/2512.21309) | environ 30 % des demandes réelles sont identiques ou similaires |
| Petit modèle qui agit, grand modèle qui relit aux étapes irréversibles | [HybridSpec-CUA](https://arxiv.org/abs/2612.00870) | −87,8 % de jetons du grand modèle sur OSWorld 2.0, 1,27 fois plus rapide, 2,24 points de moins |
| Prédire l'action suivante en parallèle | [Speculative Actions](https://arxiv.org/abs/2510.04371) | jusqu'à 20 % de latence en moins |
| Exécuter pendant que le modèle réfléchit | [Eidolon](https://arxiv.org/abs/2612.21689) | jusqu'à 1,44 fois plus rapide par étape |
| Plusieurs actions validées d'un coup sous Windows | [UFO2](https://arxiv.org/abs/2504.14603) | fusion de l'accessibilité Windows et de la vision |

**Lecture pour Tenjin.** Rejouer et compiler rapportent environ 10 fois ; deviner l'action suivante rapporte 1,2 à 1,4 fois et demande un bureau isolé. On commence par le rejeu.

Ordre proposé, du plus rapide au plus lent :

1. **Recette connue** : rejeu local, aucun modèle.
2. **Logique locale** : trouver l'élément, attendre que l'écran soit prêt, vérifier le résultat.
3. **Plan groupé** : un seul appel au modèle pour toutes les actions déjà décidables.
4. **Regarder à nouveau** : un appel de plus seulement si une vérification échoue.

## 3. Skydive, la référence

Sources : [page d'OpenAI](https://openai.com/fr-FR/index/meet-skydive/) et [vidéo de présentation](https://www.youtube.com/watch?v=PTuBIC_1tmc) (2 min 20, 14 décembre 2026), vue image par image avec l'audio anglais transcrit. La vidéo est une publicité montée : elle montre une intention, pas des temps réels.

| Moment | Ce qu'on voit | Leçon |
|---|---|---|
| 0:05 | Pastille en haut de l'écran, mot « Listening », bouton stop | L'interface tient en un symbole, un état et un arrêt |
| 0:12 | La réponse s'écrit en grand à côté de l'élément concerné | Répondre là où l'on regarde, pas dans une fenêtre de discussion |
| 0:24 | La webcam lit une recette manuscrite, la liste s'affiche par-dessus le calendrier | La caméra sert d'entrée ; hors sujet pour notre v1 |
| 0:32, 0:47, 1:21, 1:59 | Les applis s'ouvrent par la recherche du système | Passer par le clavier et la recherche plutôt que par des clics |
| 0:52 | Deux résumés placés à côté des messages | Annoter sans cacher le contenu |
| 1:14 | Les journées de marche sont dessinées sur un graphique | Dessiner par-dessus l'écran : utile, mais plus tard |
| 1:17 | La pastille dit « Screenshot hike profile » | Toujours nommer la tâche en cours |
| 1:24 | Le texte est saisi dans un vrai brouillon | L'utilisateur voit avant l'envoi |
| 1:27 | « Chaque fois que je claque des doigts, envoie » | Une autorisation permanente par un bruit : **à ne pas copier** |
| 1:40 | Modification du code, résultat visible à côté | Des consignes courtes, corrigées en continu |

La commande en ligne demandée à 0:31 n'est jamais montrée. Aucune confirmation n'apparaît dans la vidéo, alors que la page en annonce une avant un envoi ou une suppression définitive.

Selon OpenAI (*auteurs*) : macOS seulement, Windows « bientôt » ; offres Pro hors EEE, Royaume-Uni et Suisse, et Business Premium ; flux vidéo du bureau ; arrêt par bouton, double Échap ou raccourci ; bouger la souris rend la main.

**Ce qu'OpenAI a publié de technique** ([annonce](https://openai.com/index/meet-skydive/), [fiche de sécurité](https://deploymentsafety.openai.com/gpt-6-1-terra/skydive), [documentation](https://learn.chatgpt.com/codex/features/skydive), [aide](https://help.openai.com/articles/20001745), *auteurs*) :

- Modèle GPT-6.1 Terra, sur les serveurs d'OpenAI. Le Mac envoie une **vidéo continue de l'écran** et la voix en direct ; l'écran est vu aussi pendant les actions.
- Temps de réaction 17 à 26 fois plus court qu'avant avec le même modèle. Environ 2 minutes par tâche contre 11 sur OSWorld 2.1, à précision semblable. **Le gain vient de la boucle, pas d'un modèle plus intelligent.**
- macOS 26 minimum ; autorisations d'enregistrement d'écran, de contrôle et de micro.
- Usage limité : de 5 à 25 heures par semaine selon l'offre.
- Il commence à agir pendant que l'utilisateur parle encore. Il a son propre curseur, et la souris de l'utilisateur reste prioritaire. La vitesse d'action se règle : lente, équilibrée ou rapide.
- Non trouvé dans le texte des pages : cadence et taille de la vidéo, format des actions, segmentation, usage de l'accessibilité, résultats d'injection propres à Skydive.
- Un [clone ouvert](https://github.com/Rikinshah787/open-skydive) cite 271 ms et 178 ms de réaction comme chiffres publiés, contre 4 507 ms avant. Les rapports collent aux 17 et 26 fois d'OpenAI, mais nous n'avons pas retrouvé ces millisecondes dans le texte de la page.

**Les clones ouverts**, vus le 16 décembre 2026, deux jours après l'annonce :

| Projet | Licence | Comment il vise |
|---|---|---|
| [Freefall](https://github.com/walidboulanouar/freefall) | MIT | Accessibilité d'abord, puis modèle de visée. macOS ; Windows en aperçu |
| [Open Skydive, en Rust](https://github.com/Rikinshah787/open-skydive) | Apache-2.0 | Le modèle nomme la cible, l'accessibilité corrige le point. Réflexe local sans modèle : 42 ms (*auteurs*) |
| [opendive](https://github.com/BOT-HARI-01/opendive) | MIT | Coordonnées du modèle, puis comparaison de pixels avant de cliquer |
| [winfall](https://github.com/PrabhashNandan78/winfall) | MIT | Windows, accessibilité |

Leçon commune : **les grands modèles nomment bien et visent mal.** L'auteur d'Open Skydive a vu Gemini Live nommer le bon bouton 6 fois sur 6 et viser 240 à 440 points à côté. D'où nos deux boucles séparées.

## 4. Projets ouverts

Licence et dernière activité lues sur GitHub le 16 décembre 2026.

| Projet | Licence | Dernière activité | Pour Tenjin |
|---|---|---|---|
| [trycua/cua](https://github.com/trycua/cua) | MIT | 2026-12-16 | **Retenu** pour agir sous Windows |
| [simular-ai/Agent-S](https://github.com/simular-ai/Agent-S) | Apache-2.0 | 2026-12-14 | Idées d'interface adaptée au modèle |
| [microsoft/UFO](https://github.com/microsoft/UFO) | MIT | 2026-10-30 | Référence Windows, en Python |
| [CursorTouch/Windows-MCP](https://github.com/CursorTouch/Windows-MCP) | MIT | 2026-12-14 | Solution de repli |
| [bytedance/UI-TARS-desktop](https://github.com/bytedance/UI-TARS-desktop) | Apache-2.0 | 2026-10-09 | **Archivé** |
| [openinterpreter](https://github.com/openinterpreter/openinterpreter) | Apache-2.0 | 2026-12-14 | Devenu un agent de code en Rust |
| [browser-use](https://github.com/browser-use/browser-use) | MIT | 2026-12-16 | Navigateur seulement |
| [xlang-ai/OpenCUA](https://github.com/xlang-ai/OpenCUA) | MIT | 2026-05-25 | Modèles et données |
| [xlang-ai/OSWorld](https://github.com/xlang-ai/OSWorld) | Apache-2.0 | 2026-12-14 | Banc d'essai |
| [WindowsAgentArena](https://github.com/microsoft/WindowsAgentArena) | MIT | 2026-10-26 | Banc d'essai Windows |
| [microsoft/OmniParser](https://github.com/microsoft/OmniParser) | CC-BY-4.0 (dépôt) | 2026-11-25 | Lecture d'écran par vision, plus tard |

## 5. Modèles locaux

| Modèle | Licence | Taille Q4 | Tient dans 16 Go |
|---|---|---|---|
| Holo2-4B | Apache-2.0 | 2,7 Go | oui |
| GroundGUI-8B | Apache-2.0 | 5,0 Go + vision | oui |
| Qwen3.5-9B | Apache-2.0 | 5,7 Go + vision | oui |
| gpt-oss:20b | Apache-2.0 | 13 Go | oui (*mesuré*, sans vision) |
| Qwen3.8-27B | Apache-2.0 | 16,6 Go | non |
| Holo4-27B | **CC-BY-NC-4.0** | non relevée | à éviter |

Sur OSWorld V2, Agent S4 avec Qwen3.8-27B obtient 21,3 %, contre 13,0 % pour GPT-5.5 et 20,6 % pour Claude Opus 4.8 ([dépôt Agent-S](https://github.com/simular-ai/Agent-S), [article](https://arxiv.org/abs/2610.28601), *auteurs*). Deux conclusions : tous les modèles sont bas sur des tâches longues, et l'interface donnée au modèle compte autant que le modèle (score multiplié par 3,8 à modèle égal).

### Voir l'écran sans LLM

| Outil | Licence | Remarque |
|---|---|---|
| Vision classique (OpenCV) | Apache-2.0 | **Retenue** : 76 % des éléments en 24 ms (*mesuré*) |
| OCR de Windows | inclus dans Windows | Texte seulement (*mesuré*) |
| [UI-DETR-1](https://huggingface.co/racineai/UI-DETR-1) | MIT | 57 % chez nous (*mesuré*) ; 70,8 % contre 58,8 % pour OmniParser sur WebClick (*auteurs*) |
| [GPA-GUI-Detector](https://huggingface.co/Salesforce/GPA-GUI-Detector) | MIT annoncé, dérivé d'OmniParser | Non testé ; origine de la licence à vérifier |
| [TargetFinder](https://arxiv.org/abs/2607.19907) | non vérifiée | Détecteur pour interfaces de bureau, non testé |

Détails : [prototype de vision](../prototypes/2026-12-16-vision/README.md).

### Petits modèles qui visent

| Modèle | Taille | Licence | Remarque |
|---|---|---|---|
| [Dexter-1](https://huggingface.co/SteelmanLabs/Dexter-1-0.8B) | 0,8 B | Apache-2.0 | Vidéo vers souris, une décision toutes les 133 ms (*auteurs*). 4 clics justes sur 48 dans notre rejeu, peu concluant (*mesuré*) |
| [Holo-3.1](https://huggingface.co/Hcompany/Holo-3.1-0.8B) | 0,8 B et 4 B | Apache-2.0 | **Retenu en 0,8 B** : 79 % juste en 1 s (*mesuré*). Base de Dexter-1 |
| [GroundGUI-8B](https://huggingface.co/PrentisAI/GroundGUI-8B) | 8 B | Apache-2.0 | 63,9 % sur ScreenSpot-Pro ([article](https://arxiv.org/abs/2610.19100), *auteurs*) |
| [GroundAnything](https://huggingface.co/GroundingPI/GroundAnything) | 4 B | particulière, à lire | Décodage parallèle, 4,5 fois plus rapide que sa version classique ([article](https://arxiv.org/abs/2609.39600), *auteurs*) |

[GroundCascade](https://arxiv.org/abs/2611.13177) (*auteurs*) confirme une idée utile : viser sur l'écran entier, puis sur un agrandissement, et ne demander un second avis que si les deux diffèrent.

## 6. Abonnements

| Voie | État |
|---|---|
| ChatGPT Plus et Pro | Voie officielle pour une appli open source lancée en local ([documentation](https://developers.openai.com/siwc/token-sharing-open-source)). Texte, images et outils ; pas de voix ni d'outil natif de contrôle d'écran. Une appli payante ou hébergée demande un accord. |
| Claude Pro et Max | Interdit de proposer la connexion claude.ai dans une appli tierce ([règles](https://code.claude.com/docs/en/legal-and-compliance)). Lancer le Claude Code officiel, déjà installé et connecté par l'utilisateur, semble compatible, mais **le texte ne couvre pas ce cas explicitement**. |
| Local | Ollama ou llama.cpp, sans compte. |

## 7. Sécurité

- [OS-Harm](https://arxiv.org/abs/2506.14866), [AgentDojo](https://arxiv.org/abs/2406.13352) et [RedTeamCUA](https://arxiv.org/abs/2505.21936) : bancs d'essai d'injection et d'actions nuisibles.
- [StepJack](https://arxiv.org/abs/2608.06477) : une injection répartie sur plusieurs étapes réussit mieux sur 4 agents sur 7.
- [COBRA](https://arxiv.org/abs/2610.03089) : 90,5 % de réussite de l'attaque contre ReAct.
- [AI Agents May Always Fall for Prompt Injections](https://arxiv.org/abs/2605.17634) : une défense générale côté modèle est peu probable.
- [CSAgent](https://arxiv.org/abs/2509.22256), [RTBAS](https://arxiv.org/abs/2502.08966) : règles fixes selon le contexte et suivi des données, hors du modèle.

Conséquence : le modèle propose, le code autorise. La réponse « oui » vient d'une fenêtre de Tenjin, jamais du modèle.

## 8. Décisions figées

**Pilote : Cua Driver 0.76.3**, version épinglée. Télémétrie active par défaut, donc coupée : `CUA_DRIVER_RS_TELEMETRY_ENABLED=false`, `DO_NOT_TRACK=1`, `CUA_TELEMETRY=0`. L'extension de perception optionnelle est en AGPL : ne pas l'ajouter.

**Six algorithmes pour la v1**

1. Comprendre ce que fait un clic ; dans le doute, demander.
2. Savoir quand l'écran est prêt, en attendant le résultat prévu.
3. Reconnaître le même élément d'une lecture à l'autre.
4. Distinguer la souris de l'utilisateur de celle de l'agent.
5. Grouper les actions sûres, avec une vérification pour chacune.

6. Rejouer une tâche déjà réussie, sans modèle. Ajouté le même jour, puisque la vitesse est le but.

**Approche retenue :** Tenjin est un serveur MCP pour l'agent de l'utilisateur. Voir [l'architecture](architecture.md).

**Plus tard :** vision et lecture de texte à l'écran, résumé d'historique, suivi des données sensibles, annotations, voix.

**Écarté au départ :** base vectorielle, reclassement, extensions WASM, routeur de modèles, signature HMAC des actions.

## 9. Questions ouvertes

- Les vraies applis se lisent-elles assez bien par l'accessibilité Windows ? **Pas toutes** : Chrome, l'Explorateur et VS Code oui ; Discord et Steam non (*mesuré*). Clic et frappe marchent dans une fenêtre jetable aveugle ; Discord et Steam eux-mêmes restent à tester. [Une étude](https://arxiv.org/abs/2607.04334) montre que pixels et structure peuvent se contredire.
- Comment poser moins de questions inutiles sans rater un clic dangereux ?
- Licence : le dépôt est en GPLv3. Une offre commerciale ou un passage à Apache-2.0 reste à trancher.

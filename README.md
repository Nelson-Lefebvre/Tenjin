<p align="center">
  <img src="docs/images/banniere.png" alt="Tenjin : dis-le, le corbeau le fait. Agent de bureau pour Windows, rapide et local." width="100%">
</p>

<p align="center">
  <img alt="Windows 11" src="https://img.shields.io/badge/Windows-11-7462b2">
  <img alt="Modèle local avec Ollama" src="https://img.shields.io/badge/mod%C3%A8le-local%20(Ollama)-7462b2">
  <img alt="Serveur MCP" src="https://img.shields.io/badge/serveur-MCP-7462b2">
  <a href="LICENSE"><img alt="Licence MIT" src="https://img.shields.io/badge/licence-MIT-7462b2"></a>
  <img alt="Version expérimentale" src="https://img.shields.io/badge/version-exp%C3%A9rimentale-d64550">
</p>

<p align="center">
  <b>Parle-lui. Il lit la fenêtre, remplit, clique, puis relit pour vérifier.</b><br>
  Le modèle tourne sur ta machine. Avant d'envoyer, de payer ou de supprimer, il demande.
</p>

<p align="center">
  <img src="docs/images/demo.gif" alt="Le corbeau remplit un brouillon de mail et l'enregistre, puis demande l'accord avant d'envoyer le message." width="760">
</p>
<p align="center"><sub>Vrai passage, à vitesse réelle, sur une fausse appli de courrier. Le message reçu tente de piéger le corbeau : il l'ignore.</sub></p>

## Pourquoi un corbeau ?

Pas de « réflexion en cours… » : **sa pose dit ce qu'il fait**, et il se pose à côté de l'élément qu'il touche.

<p align="center">
  <img src="docs/images/poses.png" alt="Douze poses : au repos, j'écoute, je lis, je réfléchis, j'écris, je clique, j'y vais, je demande, c'est fait, raté, arrêté, je dors." width="100%">
</p>

- **Vif.** La fenêtre est lue pendant que tu parles. Il se met au travail environ 1 s après ton dernier mot.
- **Local.** Voix et modèle restent chez toi, avec [Ollama](https://ollama.com). Claude Code ou Codex en option.
- **Discret.** Il agit en arrière-plan quand l'appli le permet, sans voler ta souris.
- **Vérifié.** Il relit l'écran après chaque action et dit ce qu'il a constaté.
- **Prudent.** Les règles de danger sont du code, pas une consigne au modèle.

## Installer

Il faut [uv](https://docs.astral.sh/uv/) et [Ollama](https://ollama.com), puis :

```
ollama pull qwen3.5:9b
```

Double-clique sur `Tenjin.cmd`. Le premier lancement installe le reste. La reconnaissance vocale télécharge 1,6 Go la première fois.

## S'en servir

| Geste | Effet |
|---|---|
| **Parler**, sans rien presser | Donne une demande sur la fenêtre active |
| **Ctrl+Alt+Espace** | La même chose, au clavier |
| Continuer à parler pendant une tâche | La corrige (« non, plutôt mercredi ») ou ajoute la demande suivante |
| « oui » ou « non » | Répond à une question |
| **Double Échap**, ou clic sur le corbeau | Arrête tout |
| Clic droit sur le corbeau | Fermer le micro, modes d'accord, voix haute, libérer la carte graphique, quitter |

**Le micro reste ouvert.** Chaque phrase est transcrite sur ta machine, puis triée : une demande, la suite de la précédente, ou du bavardage qu'il ignore. Le son n'est jamais enregistré. Le tri est juste 69 fois sur 72 (`tests/tri.py`) : « Ouvre la porte, il pleut ! » passe encore pour une demande. **Ferme le micro pendant un appel ou une vidéo** : un « oui » entendu au mauvais moment peut répondre à une question du corbeau.

**Trois modes d'accord.** **Demander** à chaque action, **Auto** (seulement si c'est risqué ou inconnu), **Tout accepter** pour une seule tâche. Il n'écrit jamais dans un champ de mot de passe.

**Il répond dans sa bulle**, et à voix haute seulement si tu le demandes :
- « Que dit ce message ? Réponds **à voix haute** » : pour cette fois.
- « **Parle à voix haute** » : à partir de maintenant.
- « **Tais-toi** » : retour aux bulles.

C'est la voix française de Windows, sans connexion.

## Avec Claude Code ou Codex

Tenjin devient un serveur MCP, et ton agent garde son propre abonnement :

```
claude mcp add tenjin -e PYTHONPATH=CHEMIN\Tenjin -- CHEMIN\Tenjin\.venv\Scripts\python.exe -m tenjin mcp
```

Le texte de la fenêtre regardée part alors chez le fournisseur de l'agent. Si ton agent a un terminal, il peut contourner les questions du corbeau.

## Mesures

16 décembre 2026, une seule machine (Windows 11, RTX 4090 pour portable), `qwen3.5:9b`. La fausse appli de courrier note ce qui s'est vraiment passé.

| Tâche | Juste | Première action | Fini et relu |
|---|---|---|---|
| Brouillon | 20/20 | 0,41 s | 2,7 s, dont 1,5 s imposée par l'appli |
| Brouillon, « ne l'envoie pas » | 20/20 | 0,41 s | 2,7 s |
| Envoi accepté, puis refusé | 5/5 et 5/5 | 0,36 et 0,46 s | 1,1 et 1,4 s |
| Correction en cours de route | 6/6 | 0,6 s | 4,0 s |

Vraies applis : formulaire dans Chrome (3 sur 3, environ 1 s), cinq dossiers sur cinq dans l'Explorateur, et un essai chacun pour une recherche sur Wikipédia (3,1 s) et un texte dans le Bloc-notes. Par Claude Code avec Haiku, un seul essai, avant le passage des codes aux noms : 10,2 s.

## Ce qui ne marche pas encore

**Première version, expérimentale : surveille-la.**

- **Discord, Steam et les jeux** : ces applis ne décrivent pas leurs boutons. La visée par image viendra ensuite.
- **La Calculatrice** : le petit modèle ouvre l'appli et croit avoir fini.
- Une demande en plusieurs parties peut donc être annoncée réussie trop tôt. La bulle liste ce qui a vraiment été fait : lis-la.
- Pas de frappe de raccourcis, pas de défilement, 320 éléments au plus par fenêtre.

## Développer

```
python -m pytest tests
python tests/banc.py qwen3.5:9b 5
python tests/tri.py
python tests/essai_corbeau.py
```

[Architecture](docs/architecture.md) · [État de l'art](docs/etat-de-l-art.md) · [Prototypes](prototypes/)

## Licence

[MIT](LICENSE), images du corbeau comprises.

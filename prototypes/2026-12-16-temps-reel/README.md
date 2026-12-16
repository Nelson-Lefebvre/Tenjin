# Prototype jetable : est-ce que ça suit en temps réel ?

Écrit le 16 décembre 2026. RTX 4090 pour portable, 16 Go, Windows 11, Ollama.

## Voix en français (`voix.py`)

Whisper large-v3-turbo, sur la carte graphique. 8 phrases lues par la **voix de synthèse** de Windows : 7 reconnues au mot près, la dernière avec une faute sans effet (« Écrit » pour « Écris »). Médiane : **135 ms** après la fin de la phrase. Vraie voix, bruit et accent : pas essayés.

## Décider sans image (`plan.py`)

Le modèle reçoit la liste des 40 éléments de la fenêtre en texte. 6 demandes, 3 essais chacune, température 0, comparées à la réponse attendue par du code.

| Modèle | Format de réponse | Exactes | Première action | Plan entier |
|---|---|---|---|---|
| qwen3.5:9b | Lignes simples | 15/18 | **195 ms** | 234 ms |
| gpt-oss:20b | Lignes simples | **18/18** | 393 ms | 526 ms |
| qwen3.5:9b | JSON à grille imposée | 9/18 | 568 ms | 1 209 ms |
| gpt-oss:20b | JSON à grille imposée | 15/18 | 674 ms | 744 ms |

Temps médians. Les 3 erreurs de qwen viennent de la même demande, « Ouvre le dossier 12 » : il clique l'élément numéro 12. Avec la grille JSON, les deux modèles s'y trompent aussi. Les numéros d'éléments ne doivent donc pas ressembler à un nombre du texte.

Six demandes sur une seule fenêtre inventée, ce n'est pas une mesure de fiabilité. Le plan est jugé, rien n'est cliqué. Les trois essais d'une même demande diffèrent seulement par une espace.

## Regarder une zone (`zone.py`)

Écran entier 1 045 ms, moitié 327 ms, zone de 640×400 187 ms, zone de 320×200 150 ms, avec qwen3.5:9b.

## Mémoire

qwen3.5:9b et Whisper ensemble : 8,9 Go utilisés sur 16, bureau compris. Premier chargement : 4 à 5 s pour qwen, 3 à 4 s pour Whisper.

## Relancer

`voix.py` demande `faster-whisper`, `nvidia-cublas-cu12`, `nvidia-cudnn-cu12`, le modèle `deepdml/faster-whisper-large-v3-turbo-ct2` dans `hf/` et des fichiers `0.wav` à `7.wav` lus depuis `texte.txt`.

```
python plan.py qwen3.5:9b
python zone.py CAPTURE.png
python voix.py
```

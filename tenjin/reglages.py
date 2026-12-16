"""Réglages lisibles et modifiables : %APPDATA%/Tenjin/reglages.json"""
import json
import os
import pathlib

FICHIER = pathlib.Path(os.environ["APPDATA"]) / "Tenjin" / "reglages.json"
DEFAUT = {"modele": "qwen3.5:9b", "mode": "auto", "touche_voix": 0xA3, "perchoir": None, "voix_haute": False}  # 0xA3 : Ctrl droit


def charger():
    try:
        lu = json.loads(FICHIER.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        lu = {}
    r = {**DEFAUT, **{k: v for k, v in lu.items() if k in DEFAUT}}
    if r["mode"] not in ("demander", "auto"):  # « tout » ne survit jamais à une tâche
        r["mode"] = "auto"
    return r


def garder(r):
    FICHIER.parent.mkdir(parents=True, exist_ok=True)
    FICHIER.write_text(json.dumps({k: r[k] for k in DEFAUT}, ensure_ascii=False, indent=1), encoding="utf-8")

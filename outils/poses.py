"""Découpe le GIF du corbeau (16 poses) en images : python outils/poses.py CORBEAU.gif"""
import pathlib
import sys

from PIL import Image

NOMS = "repos content attentif dort question idee saute vole ordi curseur lit dossier etoiles alerte coeur dos".split()
gif = Image.open(sys.argv[1])
dest = pathlib.Path(__file__).resolve().parent.parent / "tenjin" / "poses"
dest.mkdir(exist_ok=True)
for i, nom in enumerate(NOMS):
    gif.seek(i)
    gif.convert("RGBA").save(dest / f"{nom}.png")

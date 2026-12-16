"""Bannière et poses du README, sur fond crème pour rester lisibles en mode nuit : python outils/images.py CORBEAU-HD.png"""
import pathlib
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

R = pathlib.Path(__file__).resolve().parent.parent
CREME, NUIT, VIOLET, GRIS = (250, 248, 245), (34, 30, 46), (116, 98, 178), (106, 98, 126)
police = lambda nom, t: ImageFont.truetype(nom, t)


def carte(l, h, rayon=36):
    i = Image.new("RGBA", (l, h))
    ImageDraw.Draw(i).rounded_rectangle((0, 0, l - 1, h - 1), rayon, (*CREME, 255))
    return i


hd = Image.open(sys.argv[1]).convert("RGB")


def decoupe(boite):
    """Le dessin sans son papier : la transparence suit l'écart avec la couleur du fond."""
    i = hd.crop(boite)
    r, v, b = ImageChops.difference(i, Image.new("RGB", i.size, CREME)).split()
    i.putalpha(ImageChops.lighter(ImageChops.lighter(r, v), b).point(lambda x: min(255, max(0, x - 12) * 6)))
    return i


b = carte(1600, 520)
for boite, h, x, y in (((240, 40, 750, 500), 430, 70, 50), ((850, 20, 1330, 500), 250, 1010, 22), ((850, 530, 1330, 965), 300, 1260, 195)):
    i = decoupe(boite)
    b.alpha_composite(i.resize((i.width * h // i.height, h), Image.LANCZOS), (x, y))
d = ImageDraw.Draw(b)
d.text((560, 150), "Tenjin", NUIT, police("seguibl.ttf", 132))
d.text((568, 322), "Dis-le. Le corbeau le fait.", VIOLET, police("seguisb.ttf", 44))
d.text((568, 384), "Agent de bureau pour Windows, rapide et local.", GRIS, police("segoeui.ttf", 30))
b.save(R / "docs/images/banniere.png", optimize=True)

POSES = (("repos", "Au repos"), ("attentif", "J'écoute"), ("lit", "Je lis"), ("idee", "Je réfléchis"), ("ordi", "J'écris"), ("curseur", "Je clique"),
         ("vole", "J'y vais"), ("question", "Je demande"), ("etoiles", "C'est fait"), ("alerte", "Raté"), ("dos", "Arrêté"), ("dort", "Je dors"))
L, H = 250, 220
g = carte(6 * L + 40, 2 * H + 40)
d = ImageDraw.Draw(g)
for k, (nom, texte) in enumerate(POSES):
    x, y = 20 + k % 6 * L, 20 + k // 6 * H
    i = Image.open(R / "tenjin/poses" / f"{nom}.png").convert("RGBa").resize((234, 156), Image.LANCZOS).convert("RGBA")
    g.alpha_composite(i, (x + 8, y + 4))
    d.text((x + L // 2, y + 186), texte, GRIS, police("seguisb.ttf", 25), anchor="mm")
g.save(R / "docs/images/poses.png", optimize=True)

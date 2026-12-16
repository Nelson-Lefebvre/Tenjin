"""Fabrique docs/images/demo.gif : un vrai passage du corbeau sur la fausse appli de courrier, à vitesse réelle (demande Ollama).

N'enregistre que la fenêtre de test (PrintWindow) et l'image du corbeau, jamais l'écran.
"""
import ctypes
import pathlib
import subprocess
import sys
import time
import tkinter as tk
from ctypes import wintypes

from PIL import Image, ImageDraw

R = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(R), str(R / "tests")]
import banc  # noqa: E402

from tenjin import corbeau, reglages, vue  # noqa: E402

user32, gdi32 = corbeau.user32, corbeau.gdi32
user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
reglages.garder = lambda r: None
GAUCHE, HAUT, DROITE, BAS = 30, 30, 200, 30  # marges autour de la fenêtre


def photo(hwnd):
    r = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    l, h = r.right - r.left, r.bottom - r.top
    info, bits, dc = corbeau._Bmp(40, l, -h, 1, 32, 0, 0, 0, 0, 0, 0), ctypes.c_void_p(), gdi32.CreateCompatibleDC(None)
    bmp = gdi32.CreateDIBSection(dc, ctypes.byref(info), 0, ctypes.byref(bits), None, 0)
    ancien = gdi32.SelectObject(dc, bmp)
    user32.PrintWindow(wintypes.HWND(hwnd), wintypes.HDC(dc), 2)
    img = Image.frombytes("RGB", (l, h), ctypes.string_at(bits, l * h * 4), "raw", "BGRX")
    gdi32.SelectObject(dc, ancien)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(dc)
    # La fausse appli ignore l'échelle de l'écran : elle se peint en petit. Ses bords invisibles (8 points) sortent noirs.
    k = user32.GetDpiForSystem() / 96
    img = img.crop((8, 0, int(l / k) - 8, int(h / k) - 8))
    return img.resize((int(img.width * k), int(img.height * k)), Image.LANCZOS), (r.left + int(8 * k), r.top)


p = subprocess.Popen([str(banc.EXE), str(banc.ETAT)])
while not (h := next((h for h, t in vue.fenetres() if t == "Courrier de test"), None)):
    time.sleep(0.05)
time.sleep(0.5)
racine = tk.Tk()
c = corbeau.Corbeau(racine)
c.r["voix_haute"], c.mode = False, "auto"
fen, (fx, fy) = photo(h)
c._perchoir = lambda: (fx + fen.width + 20, fy + fen.height - c.haut)
c.pos = c.but = c._perchoir()
dernier = [None]
vraie = corbeau.poser_image
corbeau.poser_image = lambda hw, img, x, y: (dernier.__setitem__(0, (img.copy(), x, y)), vraie(hw, img, x, y))
images, e = [], c.ech
marge = [int(v * e) for v in (GAUCHE, HAUT, DROITE, BAS)]


def prendre():
    f, (x0, y0) = photo(h)
    toile = Image.new("RGBA", (f.width + marge[0] + marge[2], f.height + marge[1] + marge[3]), (198, 188, 224, 255))
    ImageDraw.Draw(toile).rounded_rectangle((marge[0] - 6, marge[1] - 4, marge[0] + f.width + 6, marge[1] + f.height + 10), 12, (168, 156, 204, 255))
    toile.paste(f, (marge[0], marge[1]))
    if dernier[0]:
        img, x, y = dernier[0]
        fond = Image.new("RGBA", toile.size)
        fond.paste(img, (x - x0 + marge[0], y - y0 + marge[1]))
        toile.alpha_composite(fond)
    images.append((time.perf_counter(), toile.convert("RGB")))


def jusqua(cond, reste=0.0):
    fin, prochain = time.time() + 20, 0
    while not cond() or reste > 0:
        if cond():
            reste -= 0.02
        assert time.time() < fin, c.texte
        racine.update()
        if time.perf_counter() > prochain:
            prochain = time.perf_counter() + 1 / 14
            prendre()
        time.sleep(0.005)


def attendre(s):
    fin = time.time() + s
    jusqua(lambda: time.time() > fin)


try:
    c.cerveau.prechauffer()
    c.cible = h
    c.demarrer()
    attendre(3)
    images.clear()
    c.montrer("ecoute", "Je t'écoute…")
    attendre(0.9)
    c.demande("Écris à marie@example.com, objet Réunion, « On se voit mardi à 10h. », et enregistre le brouillon.")
    jusqua(lambda: not c.tache)
    attendre(1.8)
    c.demande("Envoie le message.")
    jusqua(lambda: c.question)
    attendre(1.6)
    c._repondre(True)
    jusqua(lambda: not c.tache)
    attendre(2.5)
finally:
    p.kill()
l = 820
petites = [i.resize((l, i.height * l // i.width), Image.LANCZOS) for _, i in images]
planche = Image.new("RGB", (l, petites[0].height * 6))  # palette commune, tirée de tout le film : sinon le violet disparaît
for k in range(6):
    planche.paste(petites[k * (len(petites) - 1) // 5], (0, k * petites[0].height))
palette = planche.quantize(160, method=Image.Quantize.MAXCOVERAGE)
petites = [i.quantize(palette=palette, dither=Image.Dither.NONE) for i in petites]
t = [a for a, _ in images]
durees = [max(20, round((b - a) * 100) * 10) for a, b in zip(t, t[1:])] + [1500]
dest = R / "docs/images/demo.gif"
petites[0].save(dest, save_all=True, append_images=petites[1:], duration=durees, loop=0, optimize=True)
print(len(petites), "images,", round(sum(durees) / 1000, 1), "s,", dest.stat().st_size // 1024, "Ko")

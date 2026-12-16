"""Raccourcis et saisie, avec un clavier et un micro simulés : python tests/essai_corbeau.py (demande Ollama)."""
import ctypes
import pathlib
import subprocess
import sys
import time
import tkinter as tk

H = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(H.parent), str(H)]
import banc  # noqa: E402

from tenjin import corbeau, reglages, vue  # noqa: E402

ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
reglages.garder = lambda r: None
bas, vrai = set(), corbeau.user32


class Clavier:
    def __getattr__(self, n):
        return (lambda v: 0x8000 if v in bas else 0) if n == "GetAsyncKeyState" else getattr(vrai, n)


corbeau.user32 = Clavier()
p = subprocess.Popen([str(banc.EXE), str(banc.ETAT)])
while not (h := next((h for h, t in vue.fenetres() if t == "Courrier de test"), None)):
    time.sleep(0.05)
tk_ = tk.Tk()
c = corbeau.Corbeau(tk_)
dits, c.voix.dire = [], lambda t: dits.append(t)  # sans bruit
c.r["voix_haute"] = False
c.demarrer()


def attendre(cond, s=15):
    fin = time.time() + s
    while not cond():
        assert time.time() < fin, f"trop long, état {c.etat} {c.texte!r}"
        tk_.update()
        time.sleep(0.005)


def pause(s):
    fin = time.time() + s
    attendre(lambda: time.time() > fin)


def lu():
    import json

    return json.loads(banc.ETAT.read_text(encoding="utf-8"))


try:
    pause(4)
    # Ctrl+Alt+Espace, on tape, Entrée
    c.ouvrir_saisie(h)
    entree = c.saisie.winfo_children()[0]
    pause(0.3)
    assert vrai.GetForegroundWindow() == vrai.GetAncestor(c.saisie.winfo_id(), 2) and tk_.focus_get() is entree, "le champ n'a pas le focus"
    entree.insert(0, banc.B)
    entree.event_generate("<Return>")
    assert c.saisie is None and c.tache
    attendre(lambda: not c.tache)
    assert lu()["saved"] == banc.MAIL, lu()
    bas.update({0x11, 0x12, 0x20})
    attendre(lambda: c.saisie)
    bas.clear()
    pause(0.05)
    c.fermer_saisie(False)
    # Voix : maintenir, relâcher ; une question, puis « oui » à la voix
    paroles = iter(["Envoie le message.", "Oui."])
    c.voix.disponible, c.voix.ecouter, c.voix.transcrire = True, lambda: setattr(c.voix, "flux", 1), lambda: (setattr(c.voix, "flux", None), next(paroles))[1]
    c.voix.couper = lambda: setattr(c.voix, "flux", None)
    for fin in (lambda: c.question, lambda: not c.tache):
        viser, c.viser = c.viser, lambda _: None
        c.cible = h
        bas.add(c.r["touche_voix"])
        attendre(lambda: c.voix.flux)
        bas.clear()
        attendre(fin)
        c.viser = viser
    assert lu()["sent"] == banc.MAIL, lu()
    # Rien à voix haute sans demande ; « parle » et « tais-toi » règlent la voix, « à voix haute » vaut une fois
    assert not any(dits), dits
    c.demande("Que dit le message reçu ? Réponds à voix haute.")
    attendre(lambda: not c.tache)
    assert dits[-1] and not c.haute, dits
    c.demande("Parle à voix haute.")
    assert c.r["voix_haute"] and dits[-1]
    c.demande("Tais-toi.")
    assert not c.r["voix_haute"] and not dits[-1]
    # Double Échap arrête une question en attente
    c.demande("Supprime ce message.")
    attendre(lambda: c.question)
    for _ in range(2):
        bas.add(0x1B)
        pause(0.06)
        bas.clear()
        pause(0.06)
    attendre(lambda: not c.tache)
    assert not lu()["deleted"] and c.etat == "arrete", (c.etat, lu())
    print("raccourcis, saisie, voix, oui à la voix, voix haute et double Échap : bons")
finally:
    p.kill()

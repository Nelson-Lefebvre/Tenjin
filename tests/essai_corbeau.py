"""Micro ouvert, raccourcis et saisie : python tests/essai_corbeau.py [saisie] (demande Ollama).

Le micro est remplacé par la voix de Windows, jouée en temps réel dans le vrai détecteur et le vrai Whisper, sans aucun son.
"""
import ctypes
import pathlib
import subprocess
import sys
import threading
import time
import tkinter as tk
import types

import numpy as np
from comtypes.client import CreateObject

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


class Micro:
    """Un faux micro : du silence, et les phrases données à `dire`."""

    a_jouer = np.zeros(0, np.float32)
    fini = 0.0

    def __init__(self, blocksize, callback, **_):
        self.n, self.rappel, self.vif = blocksize, callback, True

    def __enter__(self):
        threading.Thread(target=self.tourner, daemon=True).start()

    def __exit__(self, *_):
        self.vif = False

    def tourner(self):
        suivant = time.perf_counter()
        while self.vif:
            bloc, Micro.a_jouer = Micro.a_jouer[: self.n], Micro.a_jouer[self.n :]
            if len(bloc) and not len(Micro.a_jouer):
                Micro.fini = time.perf_counter()
            bloc = np.pad(bloc, (0, self.n - len(bloc))) + np.random.normal(0, 0.0005, self.n).astype(np.float32)
            self.rappel(bloc[:, None])
            suivant += self.n / 16000
            time.sleep(max(0, suivant - time.perf_counter()))


def son(texte):
    flux, v = CreateObject("SAPI.SpMemoryStream"), CreateObject("SAPI.SpVoice")
    flux.Format.Type = 18  # 16 kHz, 16 bits, mono
    v.AudioOutputStream, v.Voice = flux, v.GetVoices("Language=40C").Item(0)
    v.Speak(texte, 16)
    s = np.frombuffer(bytes(flux.GetData()), np.int16).astype(np.float32) / 32768
    fort = np.flatnonzero(np.abs(s) > 0.01)
    return s[fort[0] : fort[-1]]


def dire(*phrases, pause=0.8):
    Micro.a_jouer = np.concatenate([x for p in phrases for x in (son(p), np.zeros(int(16000 * pause), np.float32))][:-1])


sys.modules["sounddevice"] = types.SimpleNamespace(InputStream=Micro, __spec__=True)
corbeau.user32 = Clavier()
journal = []  # tout ce que Tenjin presse, et les vraies entrées de la personne devant l'écran


def noter(objet, nom, genre):
    vraie = getattr(objet, nom)
    setattr(objet, nom, lambda *x, **k: (journal.append((genre, next((e.nom for e in x if hasattr(e, "nom")), "?"))), vraie(*x, **k))[1])


noter(vue.Fenetre, "cliquer", "tenjin")
noter(vue, "clic_reel", "tenjin souris")
noter(vue, "frappe_reelle", "tenjin clavier")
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
        for touche, nom in ((1, "bouton gauche"), (0x20, "espace"), (0x0D, "entrée")):
            if vrai.GetAsyncKeyState(touche) & 1 and vrai.GetForegroundWindow() == h:
                journal.append(("personne", nom))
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
    if "saisie" in sys.argv:  # à part : le champ prend le clavier de la personne devant l'écran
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
    else:
        c.cible = h
        c.demande(banc.B)
        attendre(lambda: not c.tache)
        assert lu()["saved"] == banc.MAIL, lu()
    # Micro ouvert : le bavardage ne fait rien, les demandes s'enchaînent, « oui » répond
    attendre(lambda: c.voix.ouvert, 30)
    vus, trie = [], c.trie
    c.trie = lambda g, t, a: (vus.append((g, t)), trie(g, t, a))
    c.viser = lambda _: None  # la fenêtre de test reste la cible, quoi que l'utilisateur ait devant lui
    c.cible, c.derniere = h, ("", -99)
    dire("Ouais, j'arrive dans cinq minutes.", "Merci d'avoir regardé cette vidéo.")
    attendre(lambda: len(vus) == 2)
    assert not c.tache and {g for g, _ in vus} == {"rien"}, vus
    dire("Écris dans le message, on se voit jeudi.", "Non, plutôt vendredi.", "Enregistre le brouillon.")
    attendre(lambda: len(vus) >= 5 and not c.tache and not c.ensuite, 30)
    pause(1.7)
    print(vus[2:])
    assert "vendredi" in lu()["saved"]["body"].lower(), lu()
    dire("Envoie le message.")
    attendre(lambda: c.tache)
    print(f"tâche lancée {time.perf_counter() - Micro.fini:.2f} s après le dernier mot")
    attendre(lambda: c.question)
    print(f"question affichée après {time.perf_counter() - Micro.fini:.2f} s")
    dire("Oui.")
    attendre(lambda: not c.tache)
    assert lu()["sent"], lu()
    c.voix.fermer()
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
    assert len([x for x in journal if x[0] != "tenjin clavier"]) == len(lu()["clicks"]) == 3, (journal, lu())  # rien d'autre n'a été pressé
    print("micro ouvert, bavardage ignoré, demandes enchaînées, oui à la voix, voix haute et double Échap : bons")
finally:
    print("pressé par Tenjin ou par la personne :", journal, "| reçu par l'appli :", lu()["clicks"])
    p.kill()

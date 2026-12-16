"""Lancer une appli par son nom, ou passer à sa fenêtre."""
import difflib
import functools
import json
import os
import subprocess
import time

from .gardes import simple
from .vue import Refus, fenetres

SANS_CONSOLE = 0x08000000


@functools.cache
def installees():
    """{nom simplifié: (nom, AppID)} du menu Démarrer ; environ une seconde, une seule fois."""
    cmd = "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-StartApps | ConvertTo-Json -Compress"
    out = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, encoding="utf-8", creationflags=SANS_CONSOLE).stdout
    return {simple(a["Name"]): (a["Name"], a["AppID"]) for a in json.loads(out or "[]")}


def trouver(nom):
    apps, n = installees(), simple(nom)
    if n in apps:
        return apps[n]
    contient = sorted((k for k in apps if n in k.split() or k.startswith(n)), key=len)
    proche = contient or difflib.get_close_matches(n, apps, 1, 0.8)
    if not proche:
        raise Refus(f"Je ne trouve pas d'application « {nom} ».")
    return apps[proche[0]]


def ouvrir(nom, stop, maxi=15):
    n = simple(nom)
    deja = next((h for h, t in fenetres() if simple(t) == n or simple(t).endswith("- " + n)), None)
    if deja:
        return deja
    vrai, ident = trouver(nom)
    avant = {h for h, _ in fenetres()}
    os.startfile("shell:AppsFolder\\" + ident)
    fin = time.perf_counter() + maxi
    while time.perf_counter() < fin and not stop():
        neuves = [(h, t) for h, t in fenetres() if h not in avant]
        if neuves:
            time.sleep(0.4)  # l'écran de démarrage laisse la place à la vraie fenêtre
            neuves = [(h, t) for h, t in fenetres() if h not in avant] or neuves
            return next((h for h, t in neuves if simple(vrai) in simple(t)), neuves[0][0])
        time.sleep(0.1)
    raise Refus(f"« {vrai} » ne s'est pas ouvert en {maxi} s.")

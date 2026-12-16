"""Le corbeau : une image transparente posée sur l'écran. Sa pose dit l'état, sa bulle une phrase."""
import ctypes
import math
import pathlib
import queue
import threading
import time
import tkinter as tk
from ctypes import wintypes

from comtypes import COMError
from PIL import Image, ImageDraw, ImageFont

from . import boucle, gardes, reglages, vue
from .cerveau import CerveauAbsent, Ollama, decrire
from .voix import Voix, volonte

user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
POSES = pathlib.Path(__file__).parent / "poses"
ETATS = {"repos": "repos", "dort": "dort", "ecoute": "attentif", "lit": "lit", "pense": "idee", "ecrit": "ordi", "clique": "curseur",
         "vole": "vole", "demande": "question", "reussi": "etoiles", "echec": "alerte", "arrete": "dos"}
NUIT, VIOLET, PAPIER, ENCRE, GRIS = (29, 26, 38, 255), (116, 98, 178, 255), (252, 250, 255, 250), (34, 30, 46, 255), (120, 112, 140, 255)
OUI = {"oui", "vas-y", "vas y", "ok", "d'accord", "confirme", "envoie"}
NON = {"non", "annule", "stop", "arrete"}
ARRET = {"stop", "arrete", "arrete toi", "arrete-toi", "annule"}


class _Point(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


class _Melange(ctypes.Structure):
    _fields_ = [("op", ctypes.c_byte), ("f", ctypes.c_byte), ("alpha", ctypes.c_ubyte), ("fmt", ctypes.c_byte)]


class _Bmp(ctypes.Structure):
    _fields_ = [("taille", wintypes.DWORD), ("l", wintypes.LONG), ("h", wintypes.LONG), ("plans", wintypes.WORD), ("bits", wintypes.WORD),
                ("comp", wintypes.DWORD), ("octets", wintypes.DWORD), ("xp", wintypes.LONG), ("yp", wintypes.LONG), ("c1", wintypes.DWORD), ("c2", wintypes.DWORD)]


for f, args in ((user32.UpdateLayeredWindow, [wintypes.HWND, wintypes.HDC, ctypes.c_void_p, ctypes.c_void_p, wintypes.HDC, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]),
                (gdi32.CreateDIBSection, [wintypes.HDC, ctypes.c_void_p, wintypes.UINT, ctypes.c_void_p, wintypes.HANDLE, wintypes.DWORD]),
                (gdi32.SelectObject, [wintypes.HDC, wintypes.HGDIOBJ]), (gdi32.DeleteObject, [wintypes.HGDIOBJ]), (gdi32.DeleteDC, [wintypes.HDC]),
                (gdi32.CreateCompatibleDC, [wintypes.HDC])):
    f.argtypes = args
gdi32.CreateDIBSection.restype = gdi32.SelectObject.restype = wintypes.HGDIOBJ
gdi32.CreateCompatibleDC.restype = wintypes.HDC


def poser_image(hwnd, img, x, y):
    """Affiche une image avec sa vraie transparence ; les pixels vides laissent passer les clics."""
    l, h = img.size
    info = _Bmp(40, l, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    bits, dc = ctypes.c_void_p(), gdi32.CreateCompatibleDC(None)
    bmp = gdi32.CreateDIBSection(dc, ctypes.byref(info), 0, ctypes.byref(bits), None, 0)
    ctypes.memmove(bits, img.convert("RGBa").tobytes("raw", "BGRa"), l * h * 4)
    ancien = gdi32.SelectObject(dc, bmp)
    user32.UpdateLayeredWindow(hwnd, None, ctypes.byref(_Point(x, y)), ctypes.byref(_Point(l, h)), dc, ctypes.byref(_Point(0, 0)), 0, ctypes.byref(_Melange(0, 0, 255, 1)), 2)
    gdi32.SelectObject(dc, ancien)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(dc)


def _pose(nom, hauteur):
    f = POSES / f"{nom}.png"
    if f.exists():
        i = Image.open(f).convert("RGBA")
        return i.convert("RGBa").resize((i.width * hauteur // i.height, hauteur), Image.LANCZOS).convert("RGBA")
    i = Image.new("RGBA", (hauteur * 6, hauteur * 4))  # sans les images : un oiseau rond
    d = ImageDraw.Draw(i)
    u = hauteur * 4 // 10
    d.ellipse((u * 3, u, u * 11, u * 9), NUIT)
    for x in (4.2, 7.2):
        d.ellipse((u * x, u * 3, u * (x + 2), u * 5.6), (250, 248, 240, 255))
        d.ellipse((u * (x + .8), u * 3.4, u * (x + 1.9), u * 5.2), NUIT)
    d.polygon([(u * 6, u * 5.2), (u * 7.6, u * 5.2), (u * 6.6, u * 6.4)], VIOLET)
    return i.resize((hauteur * 3 // 2, hauteur), Image.LANCZOS)


class Corbeau:
    def __init__(self, racine):
        self.r = reglages.charger()
        self.tk, self.file = racine, queue.SimpleQueue()
        racine.withdraw()
        self.ech = user32.GetDpiForSystem() / 96
        self.haut = int(92 * self.ech)
        self.poses = {e: _pose(n, self.haut) for e, n in ETATS.items()}
        self.larg = self.poses["repos"].width
        police = lambda n, t: ImageFont.truetype(n, int(t * self.ech))
        self.p, self.pg = police("segoeui.ttf", 14), police("seguisb.ttf", 14)
        self.fen = tk.Toplevel(racine)
        self.fen.overrideredirect(True)
        self.fen.attributes("-topmost", True)
        self.fen.update_idletasks()
        self.hwnd = user32.GetAncestor(self.fen.winfo_id(), 2)
        # superposée, hors barre des tâches, ne prend jamais le focus
        user32.SetWindowLongW(self.hwnd, -20, user32.GetWindowLongW(self.hwnd, -20) | 0x80000 | 0x80 | 0x8000000)
        self.fen.bind("<Button-1>", self._clic)
        self.fen.bind("<B1-Motion>", self._tirer)
        self.fen.bind("<ButtonRelease-1>", self._lacher)
        self.fen.bind("<Button-3>", self._menu)
        self.etat, self.texte, self.entendu, self.boutons = "repos", "", "", False
        self.zones, self.fini_a, self.actif_a, self.dessin = {}, 0, time.monotonic(), None
        self.pos = self.but = self._perchoir()
        self.tache = self.question = self.saisie = self.glisse = None
        self.reponse = threading.Event()
        self.cible, self.vue_prete = None, None
        self.cerveau, self.voix = Ollama(self.r["modele"]), Voix()
        self.mode = self.r["mode"]
        self.haute = False  # cette demande seulement ; le réglage « voix_haute » vaut pour toutes
        self.esc = 0
        self.ensuite, self.derniere = [], ("", -99)  # demandes dites pendant une tâche ; dernière demande et son heure
        self.a_trier = queue.SimpleQueue()
        threading.Thread(target=self._trier, daemon=True).start()
        self.esc_bas = self.raccourci_bas = False

    # --- place et dessin ---
    def _ecran(self, x, y):
        class Info(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("tout", wintypes.RECT), ("libre", wintypes.RECT), ("f", wintypes.DWORD)]

        i = Info(cb=ctypes.sizeof(Info))
        user32.MonitorFromPoint.restype = wintypes.HANDLE
        user32.GetMonitorInfoW(wintypes.HANDLE(user32.MonitorFromPoint(wintypes.POINT(int(x), int(y)), 2)), ctypes.byref(i))
        return i.libre.left, i.libre.top, i.libre.right, i.libre.bottom

    def _borner(self, x, y):
        g, h, d, b = self._ecran(x, y)
        return max(g, min(x, d - self.larg)), max(h, min(y, b - self.haut))

    def _perchoir(self):
        if self.r["perchoir"]:
            return self._borner(*self.r["perchoir"])
        _, _, d, b = self._ecran(0, 0)
        return self._borner(d, b)

    def _bulle(self):
        """(image de la bulle, zones des boutons) ou (None, {})"""
        if not self.texte and not self.entendu:
            return None, {}
        e, maxi = self.ech, int(330 * self.ech)
        lignes = []
        for bloc, police, couleur in ((self.entendu and f"« {self.entendu} »", self.p, GRIS), (self.texte, self.pg if self.boutons else self.p, ENCRE)):
            for para in (bloc or "").split("\n"):
                ligne = ""
                for mot in para.split():
                    while police.getlength(mot) > maxi:
                        mot = mot[: len(mot) // 2] + "…"
                    if ligne and police.getlength(f"{ligne} {mot}") > maxi:
                        lignes.append((ligne, police, couleur))
                        ligne = mot
                    else:
                        ligne = f"{ligne} {mot}".strip()
                if ligne:
                    lignes.append((ligne, police, couleur))
        if len(lignes) > 9:
            lignes = lignes[:9] + [("…", self.p, GRIS)]
        pas, m = int(21 * e), int(14 * e)
        l = int(max([p.getlength(t) for t, p, _ in lignes] + [190 * e if self.boutons else 0])) + 2 * m
        h = len(lignes) * pas + 2 * m - int(4 * e) + (int(46 * e) if self.boutons else 0)
        img = Image.new("RGBA", (l, h))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((0, 0, l - 1, h - 1), int(14 * e), PAPIER, (205, 196, 228, 255), max(1, int(e)))
        for i, (t, p, c) in enumerate(lignes):
            d.text((m, m - int(4 * e) + i * pas), t, c, p)
        zones = {}
        if self.boutons:
            y, hb, lb = h - m - int(32 * e), int(32 * e), (l - 3 * m) // 2
            for i, (nom, fond, encre) in enumerate((("Oui", VIOLET, (255,) * 4), ("Non", (236, 231, 246, 255), ENCRE))):
                x = m + i * (lb + m)
                d.rounded_rectangle((x, y, x + lb, y + hb), int(9 * e), fond)
                d.text((x + lb // 2, y + hb // 2), nom, encre, self.pg, anchor="mm")
                zones[nom] = (x, y, x + lb, y + hb)
        return img, zones

    def dessiner(self):
        t = time.monotonic()
        dx, dy = self.but[0] - self.pos[0], self.but[1] - self.pos[1]
        loin = math.hypot(dx, dy)
        self.pos = self.but if loin < 3 else (self.pos[0] + dx * 0.3, self.pos[1] + dy * 0.3)
        etat = "vole" if loin > 120 * self.ech else self.etat
        bouge = etat not in ("repos", "dort", "arrete", "echec")
        saut = int(abs(math.sin(t * 6)) * 5 * self.ech) if bouge else 0
        bulle, zones = self._bulle()
        cle = (etat, self.texte, self.entendu, self.boutons, int(self.pos[0]), int(self.pos[1]), saut, self.mode, dx < 0)
        if cle == self.dessin:
            return
        self.dessin = cle
        oiseau = self.poses[etat]
        if etat == "vole" and dx < 0:
            oiseau = oiseau.transpose(Image.FLIP_LEFT_RIGHT)
        marge = int(6 * self.ech)
        bl, bh = bulle.size if bulle else (0, 0)
        L, H = max(self.larg, bl), self.haut + marge + (bh + marge if bulle else 0)
        img = Image.new("RGBA", (L, H))
        g, h, d, b = self._ecran(*self.pos)
        x = int(min(max(self.pos[0], g), max(g, d - L)))  # la fenêtre reste entière à l'écran
        dessous = bulle is not None and self.pos[1] - bh - 2 * marge < h
        oy = marge if dessous else H - self.haut
        ox = min(max(int(self.pos[0]) - x, 0), L - self.larg)
        img.alpha_composite(oiseau, (ox, max(0, oy - saut)))
        if self.mode != gardes.AUTO:
            c = (214, 69, 80, 255) if self.mode == gardes.TOUT else VIOLET
            dd, px, py = ImageDraw.Draw(img), ox + self.larg // 2, oy + self.haut - int(7 * self.ech)
            dd.rounded_rectangle((px - 48 * self.ech, py - 9 * self.ech, px + 48 * self.ech, py + 7 * self.ech), int(8 * self.ech), c)
            dd.text((px, py - self.ech), "tout accepter" if self.mode == gardes.TOUT else "demander", (255,) * 4, self.p.font_variant(size=int(11 * self.ech)), anchor="mm")
        self.zones = {}
        if bulle:
            by = oy + self.haut + marge if dessous else 0
            by = min(by, H - bh)
            bx = min(max(ox + self.larg // 2 - bl // 2, 0), L - bl)
            img.alpha_composite(bulle, (bx, by))
            self.zones = {n: (a + bx, c + by, e + bx, f + by) for n, (a, c, e, f) in zones.items()}
        self.origine = (x, int(self.pos[1]) - oy)
        poser_image(self.hwnd, img, *self.origine)

    # --- souris sur le corbeau ---
    def _clic(self, e):
        for nom, (a, b, c, d) in self.zones.items():
            if a <= e.x <= c and b <= e.y <= d:
                return self._repondre(nom == "Oui")
        self.glisse = (e.x_root - self.pos[0], e.y_root - self.pos[1], False)

    def _tirer(self, e):
        if self.glisse and not self.tache:
            self.pos = self.but = self._borner(e.x_root - self.glisse[0], e.y_root - self.glisse[1])
            self.glisse = (*self.glisse[:2], True)

    def _lacher(self, _):
        g, self.glisse = self.glisse, None
        if not g:
            return
        if g[2]:
            self.r["perchoir"] = [int(v) for v in self.pos]
            reglages.garder(self.r)
        elif self.tache:
            self.arreter()
        else:
            self.ouvrir_saisie(self.cible if self.cible and user32.IsWindow(self.cible) else user32.GetForegroundWindow())

    def _menu(self, e):
        m = tk.Menu(self.tk, tearoff=0)
        for nom, mode in (("Demander à chaque action", gardes.DEMANDER), ("Auto : demander si c'est risqué", gardes.AUTO), ("Tout accepter pour la prochaine tâche", gardes.TOUT)):
            m.add_command(label=("● " if mode == self.mode else "○ ") + nom, command=lambda v=mode: self.changer_mode(v))
        m.add_separator()
        m.add_command(label=("● " if self.voix.ouvert else "○ ") + "Micro ouvert : j'écoute en continu", command=lambda: self.regler_micro(not self.voix.ouvert))
        m.add_command(label=("● " if self.r["voix_haute"] else "○ ") + "Répondre à voix haute", command=lambda: self.regler_voix(not self.r["voix_haute"]))
        m.add_command(label="Dormir (libère la carte graphique)", command=self.dormir)
        m.add_command(label="Quitter", command=self.tk.quit)
        m.tk_popup(e.x_root, e.y_root)

    def changer_mode(self, mode):
        self.mode = mode
        if mode != gardes.TOUT:
            self.r["mode"] = mode
            reglages.garder(self.r)

    def regler_voix(self, haute):
        self.r["voix_haute"], self.haute = haute, False
        reglages.garder(self.r)
        self.dire("Je réponds à voix haute." if haute else "")
        if not self.tache:
            self.montrer("reussi" if haute else "repos", "Je réponds à voix haute. Dis « tais-toi » pour revenir aux bulles." if haute else "Je réponds dans ma bulle.", duree=4)

    def dire(self, texte):
        """À voix haute seulement si l'utilisateur l'a demandé ; la bulle, elle, est toujours là."""
        try:
            self.voix.dire(texte if self.haute or self.r["voix_haute"] else "")
        except (OSError, COMError):  # Windows sans voix installée ou sans haut-parleur : la bulle suffit
            pass

    def dormir(self):
        self.arreter()
        self.montrer("dort")
        self.voix.fermer()
        self.voix.liberer()

        def vider():
            try:
                self.cerveau.decharger()
            except CerveauAbsent:
                pass

        threading.Thread(target=vider, daemon=True).start()

    # --- état ---
    def montrer(self, etat, texte="", boutons=False, duree=None):
        self.etat, self.texte, self.boutons = etat, texte, boutons
        self.actif_a = time.monotonic()
        self.fini_a = self.actif_a + duree if duree else 0

    def aller(self, rect):
        """Se pose à côté de l'élément, sans le couvrir."""
        if rect:
            g, h, d, b = self._ecran(rect[0], rect[1])
            x = rect[2] + int(8 * self.ech)
            if x + self.larg > d:
                x = rect[0] - self.larg - int(8 * self.ech)
            self.but = self._borner(x, (rect[1] + rect[3]) // 2 - self.haut * 2 // 3)

    # --- raccourcis : on regarde l'état des touches, sans jamais les intercepter ---
    def touches(self):
        bas = lambda v: bool(user32.GetAsyncKeyState(v) & 0x8000)
        t = time.monotonic()
        if bas(0x1B) and not self.esc_bas:
            if t - self.esc < 0.45:
                self.arreter()
            self.esc = t
        self.esc_bas = bas(0x1B)
        rac = bas(0x11) and bas(0x12) and bas(0x20)
        if rac and not self.raccourci_bas:
            self.ouvrir_saisie(user32.GetForegroundWindow())
        self.raccourci_bas = rac

    def viser(self, hwnd):
        """Retient la fenêtre de l'utilisateur et la fait lire au modèle pendant qu'il parle ou tape."""
        if not hwnd or hwnd == self.hwnd or self.tache:
            return
        self.cible = hwnd

        def preparer():
            try:
                f = vue.Fenetre(hwnd)
                self.cerveau.prechauffer(decrire(f.titre, *f.lire_eveillee()))
            except (vue.Refus, CerveauAbsent):
                pass  # l'erreur sera dite au moment de la demande

        threading.Thread(target=preparer, daemon=True).start()

    # --- micro ouvert : tout s'entend, seul ce qui est pour Tenjin compte ---
    def regler_micro(self, ouvert):
        self.r["micro"] = ouvert
        reglages.garder(self.r)
        self.ouvrir_micro() if ouvert else self.voix.fermer()
        if not self.tache:
            self.montrer("ecoute" if ouvert else "dort", "Je t'écoute, parle quand tu veux." if ouvert else "Micro fermé.", duree=4)

    def ouvrir_micro(self):
        if self.voix.disponible and self.r["micro"]:
            self.voix.ouvrir(lambda *m: self.file.put(m))

    def entendre(self, texte, echo):
        mot = gardes.simple(texte).strip(" .!?,")
        occupe = self.tache or self.question or self.voix.parle()
        if occupe and (mot in ARRET or volonte(texte) is False):
            return self.arreter() if mot in ARRET else self.regler_voix(False)
        if self.question and mot in OUI | NON and not echo:
            return self._repondre(mot in OUI)
        if not mot or echo:
            return self._pas_pour_moi()
        if volonte(texte) is not None:
            return self.regler_voix(volonte(texte))
        self.a_trier.put((texte, self.avant()))

    def avant(self):
        """La demande que la phrase entendue peut compléter ou corriger."""
        return self.derniere[0] if self.tache or time.monotonic() - self.derniere[1] < 20 else ""

    def _trier(self):
        while True:
            texte, avant = self.a_trier.get()
            try:
                self.file.put(("trie", self.cerveau.trier(texte, avant), texte, avant))
            except CerveauAbsent as e:
                self.file.put(("trie", "rien", texte, avant))
                self.file.put(("micro", str(e)))

    def trie(self, genre, texte, avant):
        if genre == "rien":
            self._pas_pour_moi()
        elif genre == "suite":
            self.demande(avant, texte) if not self.tache else self.demande(texte)
        elif self.tache:
            self.ensuite.append(texte)
        else:
            self.demande(texte)

    def _pas_pour_moi(self):
        if self.etat == "ecoute" and not self.saisie:
            self.montrer("repos")

    def ouvrir_saisie(self, hwnd):
        if self.saisie:
            return self.fermer_saisie()
        self.viser(hwnd)
        s = self.saisie = tk.Toplevel(self.tk, bg="#7462b2", padx=2, pady=2)
        s.overrideredirect(True)
        s.attributes("-topmost", True)
        c = tk.Entry(s, font=("Segoe UI", 13), width=38, relief="flat", bg="#fcfaff", fg="#221e2e")
        c.pack(ipady=6, ipadx=8)
        s.update_idletasks()
        g, h, d, b = self._ecran(*self.pos)
        s.geometry(f"+{int(max(g, min(self.pos[0], d - s.winfo_width())))}+{int(max(h, self.pos[1] - s.winfo_height() - 8))}")
        c.bind("<Return>", lambda _: (t := c.get().strip(), self.fermer_saisie(), self.demande(t)))
        c.bind("<Escape>", lambda _: self.fermer_saisie())
        s.bind("<FocusOut>", lambda _: s.after(150, lambda: self._saisie_quittee(s)))
        s.update_idletasks()
        vue.premier_plan(user32.GetAncestor(s.winfo_id(), 2))
        c.focus_force()
        self.montrer("ecoute")

    def _saisie_quittee(self, s):
        """Tk annonce aussi une perte de focus quand il passe de la fenêtre à son champ : regarder qui est vraiment devant."""
        if self.saisie is s and user32.GetForegroundWindow() != user32.GetAncestor(s.winfo_id(), 2):
            self.fermer_saisie(False)

    def fermer_saisie(self, rendre=True):
        s, self.saisie = self.saisie, None
        if s:
            s.destroy()
            if rendre and self.cible:
                vue.premier_plan(self.cible)
            if not self.tache:
                self.montrer("repos")

    # --- tâche ---
    def demande(self, texte, correction=None):
        if not texte:
            if not self.tache:
                self.montrer("echec", "Je n'ai rien entendu.", duree=3)
            return
        if (haute := volonte(texte)) is not None:
            return self.regler_voix(haute)
        mot = gardes.simple(texte).strip(" .!,")
        if self.question and mot in OUI | NON:
            return self._repondre(mot in OUI)
        if mot in ARRET:
            return self.arreter()
        if self.tache:
            self.entendu = texte
            self.tache.correction = f"{self.tache.correction} {texte}" if self.tache.correction else texte
            if self.question:
                self._repondre(False)
            return
        if not self.cible:
            return self.montrer("echec", "Je ne sais pas dans quelle fenêtre travailler.", duree=4)
        self.entendu, self.haute = correction or texte, "a voix haute" in gardes.simple(texte)
        self.derniere = (texte, time.monotonic())
        self.montrer("lit")
        self.tache = boucle.Tache(self.cerveau, self.cible, lambda *a: self.file.put(("dire", *a)), self._demander, self.mode)
        self.tache.correction = correction
        threading.Thread(target=lambda t=self.tache: self.file.put(("bilan", *self._lancer(t, texte))), daemon=True).start()

    def _lancer(self, tache, texte):
        try:
            return tache.lancer(texte)
        except Exception as e:  # noqa: BLE001 - une panne se dit, elle ne tue pas le corbeau
            return False, f"Panne : {type(e).__name__}, {e}"[:200]

    def _demander(self, question, rect):
        """Appelé par la tâche ; attend Oui, Non ou l'arrêt."""
        self.reponse.clear()
        self.accord = False
        self.file.put(("question", question, rect))
        tache = self.tache
        while not self.reponse.wait(0.05):
            if tache and tache.stop:
                return False
        return self.accord

    def _repondre(self, oui):
        if self.question:
            self.dire("")
            self.question, self.accord = None, oui
            self.montrer("pense")
            self.reponse.set()

    def arreter(self):
        self.dire("")
        self.ensuite.clear()
        if self.tache:
            self.tache.stop = True
        self._repondre(False)

    def tour(self):
        self.touches()
        while not self.file.empty():
            m = self.file.get()
            if m[0] == "debut":
                if not self.tache and not self.saisie:
                    self.viser(user32.GetForegroundWindow())
                    if self.etat in ("repos", "dort"):
                        self.montrer("ecoute")
            elif m[0] == "entendu":
                self.entendre(m[1], m[2])
            elif m[0] == "trie":
                self.trie(*m[1:])
            elif m[0] == "micro":
                self.montrer("echec", m[1], duree=6)
            elif m[0] == "dire" and not self.question:
                self.montrer(m[1], m[2])
                self.aller(m[3])
            elif m[0] == "question":
                self.question = m[1]
                self.montrer("demande", m[1], boutons=True)
                self.dire(m[1])
                self.aller(m[2])
            elif m[0] == "bilan":
                if self.tache:
                    self.derniere = (getattr(self.tache, "demande", "") or self.derniere[0], time.monotonic())
                    if self.tache.correction and not self.tache.stop:  # dite juste au moment où la tâche finissait
                        reste, self.tache = self.tache.correction, None
                        self.demande(self.derniere[0], reste)
                        continue
                    if m[1] and self.ensuite:  # la demande suivante, dans la fenêtre où la tâche a fini
                        self.cible, self.tache = self.tache.hwnd, None
                        self.demande(self.ensuite.pop(0))
                        continue
                    if self.ensuite:
                        m = (*m[:2], m[2] + "\nPas fait ensuite : " + " ; ".join(self.ensuite))
                        self.ensuite.clear()
                self.tache = self.question = None
                if self.mode == gardes.TOUT:
                    self.mode = self.r["mode"]
                etat = "reussi" if m[1] else "arrete" if m[2].startswith("Arrêté") else "echec"
                self.montrer(etat, m[2], duree=4 + len(m[2]) / 25)
                self.dire(m[2])
                self.haute = False
            elif m[0] == "appel":
                m[1]()
        t = time.monotonic()
        self.voix.occupee = self.voix.parle()
        if self.fini_a and t > self.fini_a and not self.voix.parle():
            self.entendu = ""
            self.montrer("repos")
            self.but = self._perchoir()
        elif self.etat == "repos" and t - self.actif_a > 90 and not self.voix.ouvert:
            self.etat = "dort"
        self.dessiner()
        self.tk.after(16, self.tour)

    def demarrer(self):
        def chauffer():
            try:
                self.cerveau.prechauffer()
            except CerveauAbsent as e:
                self.file.put(("bilan", False, str(e)))
            self.voix.charger()
            self.file.put(("appel", self.ouvrir_micro))

        threading.Thread(target=chauffer, daemon=True).start()
        aide = "Parle, je t'écoute. Pour fermer le micro : clic droit sur moi." if self.voix.disponible and self.r["micro"] else "Ctrl+Alt+Espace pour m'écrire."
        self.montrer("repos", aide, duree=7)
        self.tour()

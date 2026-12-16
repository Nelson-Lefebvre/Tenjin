"""Une tâche : lire, laisser le modèle décider, agir pendant qu'il écrit, relire après chaque action."""
import time

from . import applis, gardes, vue
from .cerveau import CerveauAbsent, decrire, trouver

TOURS = 8


class Arret(Exception):
    pass


class Tache:
    """`dire(etat, texte, rect)` informe le corbeau ; `demander(question, rect)` rend True si l'utilisateur accepte."""

    def __init__(self, cerveau, hwnd, dire, demander, mode=gardes.AUTO):
        self.cerveau, self.hwnd, self.dire, self.demander, self.mode = cerveau, hwnd, dire, demander, mode
        self.stop = False
        self.correction = None
        self.faits = []  # actions vérifiées, dans l'ordre
        self.refuses = set()
        self.cliques = set()
        self.acceptes = set()  # boutons inconnus acceptés une fois ; jamais les dangereux
        self.t0 = time.perf_counter()
        self.premiere_action = None

    def _verifier_arret(self):
        if self.stop:
            raise Arret

    # --- retrouver un élément après que la fenêtre a bougé ---
    def _retrouver(self, el):
        memes = [e for e in self.els if e.cle == el.cle]
        if len(memes) == 1:
            return memes[0]
        if not memes:
            raise vue.Refus(f"« {el.nom} » a disparu.")
        avant = [e for e in self.vus if e.cle == el.cle]
        if len(avant) != len(memes):
            raise vue.Refus(f"Plusieurs « {el.nom} », je ne sais plus lequel.")
        return memes[next(i for i, e in enumerate(avant) if e is el)]

    def _lire(self):
        self.els, self.textes = self.f.lire()

    def _etat(self):
        return tuple((e.cle, e.valeur, e.actif, e.coche) for e in self.els), tuple(self.textes), self.f.titre

    def _accord(self, question, rect, risque):
        if not gardes.doit_demander(self.mode, risque):
            return True
        self._verifier_arret()
        ok = self.demander(question, rect)
        self._verifier_arret()
        return ok

    # --- actions ---
    def _ecrire(self, el, texte):
        if el.secret:
            raise vue.Refus("Je n'écris jamais dans un champ de mot de passe.")
        if el.valeur == texte:
            self.faits.append(f"« {el.nom} » contient déjà ce texte")
            return
        if not self._accord(f"Écrire « {texte[:120]} » dans « {el.nom} » ?", el.rect, None):
            raise PermissionError
        self.dire("ecrit", f"J'écris dans « {el.nom} »", el.rect)
        norme = lambda t: t.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n")
        for essai in ("fond", "clavier"):
            try:
                self.f.ecrire(el, texte) if essai == "fond" else vue.frappe_reelle(self.f, el, texte)
            except vue.Refus:
                if essai == "clavier":
                    raise
                continue
            fin = time.perf_counter() + 0.5
            while True:
                self._lire()
                lu = self._retrouver(el).valeur
                if norme(lu) == norme(texte):
                    self.faits.append(f"{el.nom} : « {texte[:80]} »")
                    return
                if time.perf_counter() > fin:
                    break
                time.sleep(0.03)
            self._verifier_arret()
        raise vue.Refus(f"J'ai écrit dans « {el.nom} », mais je relis « {lu[:60]} ».")

    def _cliquer(self, el):
        etat = self._etat()
        if (el.cle, etat) in self.cliques:
            return  # même bouton, même écran : le modèle radote
        risque = gardes.danger(el.role, el.nom)
        if risque == "inconnu" and (gardes.nomme(self.demande, el.nom) or el.cle in self.acceptes):
            risque = None
        contenu = " ; ".join(f"{e.nom} : {e.valeur[:60]}" for e in self.els if e.role == "champ" and e.valeur and not e.secret)[:220]
        question = f"Cliquer sur « {el.nom} » ?" + (f"\n{contenu}" if risque in ("envoyer", "payer") and contenu else "")
        if not self._accord(question, el.rect, risque):
            raise PermissionError
        if risque == "inconnu":
            self.acceptes.add(el.cle)
        self._lire()  # l'écran a pu changer pendant la question
        el2 = self._retrouver(el)
        self.dire("clique", f"Je clique sur « {el.nom} »", el2.rect)
        self.cliques.add((el.cle, etat))
        try:
            self.f.cliquer(el2)
        except vue.Refus:
            if not el2.actif:
                raise
            vue.clic_reel(self.f.hwnd, el2)
        self._attendre(etat)
        apres = self._etat()
        self.faits.append(f"cliqué sur « {el.nom} »" + (" (rien n'a bougé à l'écran)" if apres == etat else f", la fenêtre est maintenant « {apres[2][:80]} »" if apres[2] != etat[2] else ""))

    def _attendre(self, avant, maxi=3.0):
        """Attend que l'écran réagisse, puis qu'il n'annonce plus de travail en cours."""
        fin, dernier = time.perf_counter() + maxi, None
        debut = time.perf_counter()
        while time.perf_counter() < fin:
            self._verifier_arret()
            try:
                self._lire()
            except vue.Refus:
                return  # la fenêtre s'est fermée : c'est peut-être l'effet voulu
            e = self._etat()
            occupe = any(t.endswith(("…", "...")) and t not in avant[1] for t in self.textes)
            if e == dernier and not occupe and (e != avant or time.perf_counter() - debut > 1.2):
                return
            dernier = e
            time.sleep(0.04)

    def _ouvrir(self, nom):
        if not self._accord(f"Ouvrir « {nom} » ?", None, None):
            raise PermissionError
        self.dire("vole", f"J'ouvre « {nom} »", None)
        self.hwnd = applis.ouvrir(nom, lambda: self.stop)
        self._verifier_arret()
        self.f = vue.Fenetre(self.hwnd)
        self.els, self.textes = self.f.lire_eveillee()
        self.faits.append(f"ouvert « {self.f.titre[:60]} »")

    def _agir(self, c):
        """Exécute une commande. Rend False s'il faut relire avant de continuer le plan."""
        if c[0] == "ouvrir":
            self._ouvrir(c[1])
            return False
        el = trouver(self.vus, c[1], c[0] == "ecrire")
        if el is None:
            raise vue.Refus(f"Rien ne s'appelle « {c[1][0]} » dans cette fenêtre.")
        if el.cle in self.refuses:
            return True
        try:
            if c[0] == "ecrire":
                self._ecrire(el, c[2])
            else:
                self._cliquer(el)
        except PermissionError:
            self.refuses.add(el.cle)
            self.faits.append(f"REFUSÉ par l'utilisateur : « {el.nom} », ne pas réessayer")
            return False
        return True

    def lancer(self, demande):
        """Rend (réussi, phrase). La phrase liste ce qui a été relu, jamais la seule parole du modèle."""
        self.demande = demande
        try:
            self.f = vue.Fenetre(self.hwnd)
            probleme, deja = "", None
            for tour in range(TOURS):
                try:
                    self.els, self.textes = self.f.lire_eveillee() if tour == 0 else self.f.lire()
                except vue.Refus:
                    if tour:
                        raise
                    self.els, self.textes = [], []  # pas de fenêtre au départ : « ouvre la calculatrice » reste possible
                self.vus = self.els
                if self.correction:
                    neuve, self.correction = self.correction, None
                    demande = self.demande = self.cerveau.corriger(demande, neuve)
                    self.faits = []  # ce qui était juste ne l'est peut-être plus ; un champ déjà bon n'est pas réécrit
                    self.cliques.clear()
                suivi = demande if not self.faits and not probleme else (
                    f"{demande}\n\nDéjà fait et vérifié, ne le refais pas :\n" + "\n".join("- " + x for x in self.faits)
                    + (f"\nProblème : {probleme}" if probleme else "") + "\nContinue, ou écris fini.")
                avant, probleme, nb = (self._etat(), len(self.faits)), "", len(self.faits)
                self.dire("pense", "", None)
                fin = None
                for c in self.cerveau.penser(vue_texte(self), f"Demande de l'utilisateur : {suivi}", lambda: self.stop or self.correction):
                    self._verifier_arret()
                    if self.correction:
                        break
                    if c[0] in ("suite", "fini"):
                        fin = c
                        break
                    if self.premiere_action is None:
                        self.premiere_action = time.perf_counter() - self.t0
                    try:
                        if not self._agir(c):
                            break
                    except vue.Refus as e:
                        probleme = str(e)
                        break
                self._verifier_arret()
                if self.correction:
                    continue
                if fin and fin[0] == "fini":
                    return self._bilan(fin[1])
                if (self._etat(), len(self.faits)) == avant and nb == len(self.faits):
                    if deja:
                        return False, probleme or "Je n'avance plus, je m'arrête."
                    deja = True
                    probleme = probleme or "tu n'as rien fait. L'écran ne changera pas tout seul : écris l'action maintenant"
                else:
                    deja = None
            return False, "Trop d'étapes, je m'arrête. Fait : " + " ; ".join(self.faits)
        except Arret:
            return False, "Arrêté." + (" Déjà fait : " + " ; ".join(self.faits) if self.faits else "")
        except (vue.Refus, CerveauAbsent) as e:
            return False, str(e)

    def _bilan(self, phrase):
        if not self.faits:
            return True, phrase or "Rien à faire."  # une réponse à une question
        refuse = [x for x in self.faits if x.startswith("REFUSÉ")]
        neufs = [t for t in self.textes if t not in self.vue_depart] if hasattr(self, "vue_depart") else []
        return not refuse, "\n".join([*self.faits, *(f"À l'écran : {t}" for t in neufs[-1:])])


def vue_texte(t):
    if not hasattr(t, "vue_depart"):
        t.vue_depart = list(t.textes)
    return decrire(t.f.titre, t.els, t.textes)

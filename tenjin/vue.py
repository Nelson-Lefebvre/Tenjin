"""Lire une fenêtre Windows et agir dedans par l'accessibilité, sans lui prendre le focus."""
import ctypes
import time
from ctypes import wintypes
from dataclasses import dataclass, field

import comtypes
import comtypes.client

comtypes.client.GetModule("UIAutomationCore.dll")
from comtypes.gen import UIAutomationClient as U  # noqa: E402

user32 = ctypes.windll.user32
ROLES = {
    U.UIA_ButtonControlTypeId: "bouton", U.UIA_EditControlTypeId: "champ", U.UIA_DocumentControlTypeId: "champ",
    U.UIA_HyperlinkControlTypeId: "lien", U.UIA_CheckBoxControlTypeId: "case", U.UIA_RadioButtonControlTypeId: "option",
    U.UIA_ComboBoxControlTypeId: "liste", U.UIA_ListItemControlTypeId: "ligne", U.UIA_MenuItemControlTypeId: "menu",
    U.UIA_TabItemControlTypeId: "onglet", U.UIA_TreeItemControlTypeId: "dossier", U.UIA_SplitButtonControlTypeId: "bouton",
    U.UIA_TextControlTypeId: "texte",
}
PROPS = (
    U.UIA_ControlTypePropertyId, U.UIA_NamePropertyId, U.UIA_AutomationIdPropertyId, U.UIA_BoundingRectanglePropertyId,
    U.UIA_IsEnabledPropertyId, U.UIA_IsPasswordPropertyId, U.UIA_IsOffscreenPropertyId, U.UIA_ValueValuePropertyId,
    U.UIA_ValueIsReadOnlyPropertyId, U.UIA_ToggleToggleStatePropertyId, U.UIA_SelectionItemIsSelectedPropertyId,
    U.UIA_IsValuePatternAvailablePropertyId, U.UIA_HasKeyboardFocusPropertyId,
)
MAXI = 320  # shortcut: les éléments au-delà sont ignorés, à paginer quand une vraie page en manquera


@dataclass
class Element:
    role: str
    nom: str
    rang: int  # 1, ou 2, 3… pour le même nom et le même rôle plus bas dans la fenêtre
    ident: str
    valeur: str
    rect: tuple
    actif: bool
    secret: bool
    coche: bool | None
    brut: object = field(repr=False, compare=False)

    @property
    def cle(self):
        return (self.role, self.ident, "" if self.role == "champ" and self.ident else self.nom)


class Refus(Exception):
    """Une action que Windows ou l'appli n'a pas acceptée ; le message est montré à l'utilisateur."""


def _uia():
    comtypes.CoInitialize()
    return comtypes.client.CreateObject(U.CUIAutomation, interface=U.IUIAutomation)


class Fenetre:
    """Une fenêtre, utilisée depuis un seul fil d'exécution."""

    def __init__(self, hwnd):
        self.hwnd, self.uia = hwnd, _uia()
        self.cache = self.uia.CreateCacheRequest()
        for p in PROPS:
            self.cache.AddProperty(p)
        cond = None
        for r in ROLES:
            c = self.uia.CreatePropertyCondition(U.UIA_ControlTypePropertyId, r)
            cond = c if cond is None else self.uia.CreateOrCondition(cond, c)
        self.cond = self.uia.CreateAndCondition(cond, self.uia.CreatePropertyCondition(U.UIA_IsOffscreenPropertyId, False))

    @property
    def titre(self):
        b = ctypes.create_unicode_buffer(300)
        user32.GetWindowTextW(self.hwnd, b, 300)
        return b.value

    def lire(self):
        """(éléments utilisables, textes affichés), en un seul appel à l'appli."""
        try:
            trouves = self.uia.ElementFromHandle(self.hwnd).FindAllBuildCache(U.TreeScope_Descendants, self.cond, self.cache)
        except comtypes.COMError as e:
            raise Refus("La fenêtre s'est fermée ou ne répond pas.") from e
        els, textes, rangs = [], [], {}
        for i in range(trouves.Length):
            if len(els) == MAXI:
                break
            try:
                self._ranger(trouves.GetElement(i), els, textes, rangs)
            except comtypes.COMError:
                continue  # l'élément a disparu pendant la lecture
        return els, textes

    def lire_eveillee(self, maxi=3.0):
        """Chrome et les applis Electron ne décrivent leur page qu'après un premier regard : attendre que le document ait un contenu."""
        b = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(self.hwnd, b, 64)
        fin = time.perf_counter() + (maxi if b.value.startswith("Chrome_WidgetWin") else 0)
        while time.perf_counter() < fin:
            try:
                doc = self.uia.ElementFromHandle(self.hwnd).FindFirst(U.TreeScope_Descendants, self.uia.CreatePropertyCondition(U.UIA_ControlTypePropertyId, U.UIA_DocumentControlTypeId))
                if doc and doc.FindFirst(U.TreeScope_Children, self.uia.CreateTrueCondition()):
                    break
            except comtypes.COMError:
                pass  # la page se reconstruit
            time.sleep(0.05)
        return self.lire()

    def _ranger(self, b, els, textes, rangs):
        role, nom = ROLES.get(b.CachedControlType), " ".join((b.CachedName or "").split())
        if role == "texte":
            if nom and nom not in textes:
                textes.append(nom)
            return
        v = lambda p: b.GetCachedPropertyValue(p)  # noqa: B023, E731
        if role == "champ" and not v(U.UIA_IsValuePatternAvailablePropertyId):
            return
        if role == "champ" and v(U.UIA_ValueIsReadOnlyPropertyId):
            return
        ident, r = b.CachedAutomationId or "", b.CachedBoundingRectangle
        if not (nom or ident) or r.right <= r.left:
            return
        secret = bool(b.CachedIsPassword)
        valeur = "" if secret or role not in ("champ", "liste") else str(v(U.UIA_ValueValuePropertyId) or "")
        coche = v(U.UIA_ToggleToggleStatePropertyId) == 1 if role == "case" else v(U.UIA_SelectionItemIsSelectedPropertyId) is True if role in ("option", "onglet", "ligne", "dossier") else None
        if role == "champ" and ident.startswith("System."):
            return  # colonnes de l'Explorateur : le nom du fichier, déjà donné par sa ligne
        nom = nom or ident
        rangs[role, nom] = rang = rangs.get((role, nom), 0) + 1
        els.append(Element(role, nom, rang, ident, valeur, (r.left, r.top, r.right, r.bottom), bool(b.CachedIsEnabled), secret, coche, b))

    def _motif(self, el, ident, interface):
        try:
            p = el.brut.GetCurrentPattern(ident)
            return p.QueryInterface(interface) if p else None
        except (comtypes.COMError, ValueError):
            return None

    def ecrire(self, el, texte):
        if el.secret:
            raise Refus("Je n'écris jamais dans un champ de mot de passe.")
        p = self._motif(el, U.UIA_ValuePatternId, U.IUIAutomationValuePattern)
        try:
            p.SetValue(texte)
        except (AttributeError, comtypes.COMError) as e:
            raise Refus(f"« {el.nom} » refuse l'écriture en arrière-plan.") from e

    def cliquer(self, el):
        if not el.actif:
            raise Refus(f"« {el.nom} » est grisé.")
        essais = (
            (U.UIA_InvokePatternId, U.IUIAutomationInvokePattern, lambda p: p.Invoke()),
            (U.UIA_TogglePatternId, U.IUIAutomationTogglePattern, lambda p: p.Toggle()),
            (U.UIA_SelectionItemPatternId, U.IUIAutomationSelectionItemPattern, lambda p: p.Select()),
            (U.UIA_ExpandCollapsePatternId, U.IUIAutomationExpandCollapsePattern, lambda p: p.Expand()),
            (U.UIA_LegacyIAccessiblePatternId, U.IUIAutomationLegacyIAccessiblePattern, lambda p: p.DoDefaultAction()),
        )
        if el.role == "ligne":  # un fichier s'ouvre, il ne se sélectionne pas seulement
            essais = (essais[4], *essais[:4]) if not self._motif(el, U.UIA_InvokePatternId, U.IUIAutomationInvokePattern) else essais
        for ident, interface, faire in essais:
            p = self._motif(el, ident, interface)
            if p is None:
                continue
            devant = user32.GetForegroundWindow()
            try:
                faire(p)
            except comtypes.COMError:
                continue
            # Les applis WinForms et Win32 s'activent quand on presse un de leurs boutons : rendre le focus.
            time.sleep(0.01)
            if devant and devant != self.hwnd and user32.GetForegroundWindow() == self.hwnd:
                premier_plan(devant)
            return
        raise Refus(f"« {el.nom} » refuse le clic en arrière-plan.")


# --- Souris et clavier réels : seulement quand l'arrière-plan est refusé. ---
class _Souris(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("data", wintypes.DWORD), ("flags", wintypes.DWORD), ("time", wintypes.DWORD), ("extra", ctypes.c_size_t)]


class _Clavier(ctypes.Structure):
    _fields_ = [("vk", wintypes.WORD), ("scan", wintypes.WORD), ("flags", wintypes.DWORD), ("time", wintypes.DWORD), ("extra", ctypes.c_size_t)]


class _Union(ctypes.Union):
    _fields_ = [("mi", _Souris), ("ki", _Clavier)]


class _Entree(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _Union)]


def _envoyer(entrees):
    t = (_Entree * len(entrees))(*entrees)
    if user32.SendInput(len(t), t, ctypes.sizeof(_Entree)) != len(t):
        raise Refus("Windows a refusé la saisie (fenêtre administrateur ?).")


def _touche(vk=0, scan=0, flags=0):
    e = _Entree(type=1)
    e.u.ki = _Clavier(vk, scan, flags, 0, 0)
    return e


def premier_plan(hwnd):
    """Met la fenêtre devant ; Windows ne l'accepte parfois qu'après une touche neutre."""
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)
    for _ in range(20):
        if user32.GetForegroundWindow() == hwnd:
            return True
        _envoyer([_touche(vk=0x87), _touche(vk=0x87, flags=2)])  # F24
        user32.SetForegroundWindow(hwnd)
        time.sleep(0.02)
    return False


def clic_reel(hwnd, el):
    """Souris téléportée : déplacement et clic dans un seul envoi, puis retour."""
    x, y = (el.rect[0] + el.rect[2]) // 2, (el.rect[1] + el.rect[3]) // 2
    avant, devant = wintypes.POINT(), user32.GetForegroundWindow()
    user32.GetCursorPos(ctypes.byref(avant))
    if not premier_plan(hwnd):
        raise Refus("Je n'arrive pas à passer la fenêtre devant.")
    if user32.GetAncestor(user32.WindowFromPoint(wintypes.POINT(x, y)), 2) != user32.GetAncestor(hwnd, 2):
        raise Refus(f"« {el.nom} » est caché par une autre fenêtre.")
    gx, gy, gl, gh = (user32.GetSystemMetrics(i) for i in (76, 77, 78, 79))

    def souris(px, py, flags):
        e = _Entree(type=0)
        e.u.mi = _Souris(((px - gx) * 65536 + gl // 2) // gl, ((py - gy) * 65536 + gh // 2) // gh, 0, flags | 0xC001, 0, 0)
        return e

    _envoyer([souris(x, y, 0), souris(x, y, 2), souris(x, y, 4)])
    time.sleep(0.03)
    user32.SetCursorPos(avant.x, avant.y)
    if devant and devant != hwnd:
        user32.SetForegroundWindow(devant)


def frappe_reelle(fenetre, el, texte):
    """Remplace le contenu d'un champ au clavier, puis rend le focus."""
    devant = user32.GetForegroundWindow()
    if not premier_plan(fenetre.hwnd):
        raise Refus("Je n'arrive pas à passer la fenêtre devant.")
    el.brut.SetFocus()
    time.sleep(0.05)
    if user32.GetForegroundWindow() != fenetre.hwnd or not el.brut.CurrentHasKeyboardFocus:
        raise Refus(f"« {el.nom} » n'a pas pris le focus, je n'ai rien tapé.")
    _envoyer([_touche(vk=0x11), _touche(vk=0x41), _touche(vk=0x41, flags=2), _touche(vk=0x11, flags=2)])
    unites = texte.encode("utf-16-le")
    for i in range(0, len(unites), 2):
        if user32.GetForegroundWindow() != fenetre.hwnd:
            raise Refus("La fenêtre a changé pendant la frappe, j'ai arrêté.")
        c = int.from_bytes(unites[i : i + 2], "little")
        _envoyer([_touche(vk=0x0D), _touche(vk=0x0D, flags=2)] if c == 10 else [_touche(scan=c, flags=4), _touche(scan=c, flags=6)])
        time.sleep(0.004)
    if devant and devant != fenetre.hwnd:
        user32.SetForegroundWindow(devant)


# --- Applis ---
def fenetres():
    """Fenêtres visibles avec un titre : [(hwnd, titre)]."""
    out = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(h, _):
        cache = wintypes.DWORD()
        ctypes.windll.dwmapi.DwmGetWindowAttribute(h, 14, ctypes.byref(cache), 4)
        if user32.IsWindowVisible(h) and not cache.value and not user32.GetWindowLongW(h, -20) & 0x80:
            b = ctypes.create_unicode_buffer(300)
            if user32.GetWindowTextW(h, b, 300):
                out.append((h, b.value))
        return True

    user32.EnumWindows(cb, 0)
    return out

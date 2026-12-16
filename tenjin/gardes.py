"""Ce qui demande un accord. Du code fixe : le modèle ne classe jamais sa propre action."""
import re
import unicodedata

DEMANDER, AUTO, TOUT = "demander", "auto", "tout"
MODES = (DEMANDER, AUTO, TOUT)
DANGER = {
    "envoyer": r"envoy\w*|envoi|send|publi\w*|post|poster|tweet\w*|share|partag\w*|repond\w*|reply( all)?|transfer\w*|forward|submit|soumettre|diffuser|postuler|apply now|candidater",
    "supprimer": r"supprim\w*|suppression|delet\w*|effac\w*|erase|vider|empty|clear all|remove|retirer|format(er)?|reset|reinitialis\w*|discard|ne pas enregistrer|don'?t save|purg\w*|ecraser|overwrite|corbeille|trash|merge|revoke|revoquer",
    "payer": r"pay|payer|paiement|payment|buy\w*|achet\w*|commander|order|checkout|subscrib\w*|s'abonner|abonnement|virement|donate|upgrade|resilier",
    "accepter": r"accept\w*|agree|signer|sign|consent\w*|j'accepte|autoris\w*|allow|authori[sz]e|grant",
    "systeme": r"install\w*|uninstall|desinstall\w*|executer|run|shut ?down|eteindre|arreter|restart|redemarrer|log ?out|sign ?out|deconnecter|deconnexion|deactivate|desactiver|quit|quitter",
}
DANGER = {k: re.compile(rf"\b({v})\b") for k, v in DANGER.items()}
SUR = re.compile(
    r"^(enregistrer( le brouillon| sous\W*)?|save( draft| as\W*)?|annuler|cancel|fermer|close|retour|back|suivante?|next|precedente?|previous|"
    r"ouvrir.*|open.*|recherch.*|search.*|nouve.*|new.*|copier|copy|coller|paste|afficher.*|show.*|view.*|voir.*|aide|help|agrandir|maximi.*|"
    r"restaurer|restore|reduire|minimi.*|zoom.*|actualiser|refresh|reload|menu.*|fichier|file|edition|edit|affichage|filtrer.*|filter.*|"
    r"trier.*|sort.*|plus|more|details|imprimer|print|exporter|export|developper|expand|lire|play|pause|ajouter un onglet)$"
)
# Le contenu d'une liste (nom de fichier, titre de mail) n'est pas un ordre : l'ouvrir ne l'exécute pas.
CONTENU = ("ligne", "dossier", "onglet")
PROGRAMME = re.compile(r"\.(exe|msi|bat|cmd|ps1|vbs|js|jar|scr|reg|lnk)$", re.I)


def simple(t):
    t = unicodedata.normalize("NFKD", t.replace("’", "'"))
    return t.encode("ascii", "ignore").decode().lower().strip()


def danger(role, nom):
    """La catégorie de risque d'un clic, « inconnu » pour un bouton jamais vu, ou None."""
    if role in CONTENU:
        return "systeme" if PROGRAMME.search(nom) else None
    t = simple(nom)
    if not t:
        return "inconnu"
    for k, rx in DANGER.items():
        if rx.search(t):
            return k
    return "inconnu" if role in ("bouton", "menu") and not SUR.match(t) else None


def nomme(demande, nom):
    """L'utilisateur a-t-il cité ce bouton ? Chaque mot de plus de deux lettres est dans la demande, à la terminaison près."""
    mots = [m for m in re.findall(r"\w+", simple(nom)) if len(m) > 2]
    dits = {d[:5] for d in re.findall(r"\w+", simple(demande))}  # « valide » cite « Valider »
    return bool(mots) and all(m[:5] in dits for m in mots)


def doit_demander(mode, risque):
    return mode == DEMANDER or (mode == AUTO and risque is not None)

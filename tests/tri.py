"""Le micro ouvert agit-il pour les bonnes phrases ? python tests/tri.py [modèle] (demande Ollama)"""
import collections
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from tenjin.cerveau import Ollama  # noqa: E402

MAIL = "Écris à marie@example.com, objet Réunion."
CAS = [(p, "", "demande") for p in (
    "Ouvre le bloc-notes.", "Écris bonjour, ceci est un essai.", "Enregistre le brouillon.", "Clique sur Envoyer.", "Cherche Grand Corbeau dans Wikipédia.",
    "Que dit cette fenêtre ?", "Ferme l'onglet.", "Tu peux me lire ce mail ?", "Résume-moi cette page.", "Va dans le dossier Factures.", "Mets Lyon dans Ville et valide.",
    "Tenjin, envoie le message.", "Remplis le formulaire avec mon nom, Durand.", "Combien de mails non lus j'ai ?", "Lance Discord.", "Euh, ouvre Chrome s'il te plaît.",
    "Supprime ce fichier.", "Coche la case et continue.", "J'aimerais que tu ouvres la calculatrice.", "Réponds-lui que je suis d'accord.")]
CAS += [(p, MAIL, "suite") for p in (
    "Et dans le message, on se voit mardi à dix heures.", "Non, plutôt mercredi.", "En fait, l'objet c'est Déjeuner.", "Avec Paul en copie.", "On se voit mardi à 10h.",
    "Pardon, marie point durand.", "À 11 heures.", "Non, pas Réunion, Rendez-vous.")]
CAS += [(p, MAIL, "demande") for p in ("Enregistre le brouillon.", "Maintenant ouvre Chrome.", "Envoie-le.", "Ouvre le dossier Photos.")]
CAS += [(p, a, "rien") for a in ("", MAIL) for p in (
    "Ouais, j'arrive dans cinq minutes.", "Merci d'avoir regardé cette vidéo.", "Sous-titres réalisés par la communauté d'Amara.org", "Abonnez-vous et activez la cloche.",
    "Ouvre la porte, il pleut !", "Attention, il est derrière toi, tire !", "T'as mangé quoi ce midi ?", "Non mais c'est n'importe quoi ce match.", "Haha, trop drôle.",
    "Le président a annoncé de nouvelles mesures ce matin.", "Maman, tu peux fermer la fenêtre, j'ai froid.", "Je crois que je vais aller me coucher.", "Dans cet épisode, nous allons voir comment fonctionne un moteur.",
    "Passe-moi le sel.", "Hum.", "Attends, je suis au téléphone.", "D'accord, on fait comme ça, à demain.", "Rejoins-moi sur le serveur.", "Il a dit qu'il viendrait mardi.", "Envoie la balle !")]


def main():
    c = Ollama(sys.argv[1] if len(sys.argv) > 1 else "qwen3.5:9b")
    c.trier("Bonjour.")
    bon, vus, faux, t = collections.Counter(), collections.Counter(), [], []
    for phrase, avant, attendu in CAS:
        z = time.perf_counter()
        r = c.trier(phrase, avant)
        t.append(time.perf_counter() - z)
        vus[attendu] += 1
        bon[attendu] += r == attendu
        if r != attendu:
            faux.append(f"   attendu {attendu}, rendu {r}{' (après une demande)' if avant else ''} : {phrase}")
    print(" | ".join(f"{k} {bon[k]}/{vus[k]}" for k in vus), f"| {sorted(t)[len(t) // 2] * 1000:.0f} ms")
    print("\n".join(faux))


if __name__ == "__main__":
    main()

"""Écouter en continu, transcrire sur la machine, et répondre à voix haute si on le demande."""
import importlib.util
import os
import pathlib
import queue
import re
import threading

from .gardes import simple

MODELE = "deepdml/faster-whisper-large-v3-turbo-ct2"
PARLE = {"parle", "parle moi", "parle a voix haute", "reponds a voix haute", "reponds moi a voix haute", "active la voix", "a voix haute"}
SILENCE = {"tais toi", "chut", "silence", "ne parle plus", "arrete de parler", "reponds en silence", "coupe la voix", "desactive la voix"}


def volonte(texte):
    """True : « parle à voix haute », False : « tais-toi », None : une vraie demande."""
    t = " ".join(re.findall(r"\w+", simple(texte)))
    return True if t in PARLE else False if t in SILENCE else None


BLOC = 1536  # 96 ms à 16 kHz


class Decoupe:
    """Coupe le son du micro en phrases, d'après la probabilité de parole de chaque bloc."""

    AVANT, FIN, MAXI = 6, 5, 200  # en blocs : 0,6 s gardées avant la parole, 0,5 s de silence pour finir, 19 s au plus

    def __init__(self):
        self.tampon, self.parle, self.compte = [], False, 0

    def avancer(self, bloc, p):
        """Rend "debut", les blocs d'une phrase finie, ou None."""
        self.tampon.append(bloc)
        if not self.parle:
            self.tampon = self.tampon[-self.AVANT :]
            self.compte = self.compte + 1 if p > 0.5 else 0
            if self.compte < 2:
                return None
            self.parle, self.compte = True, 0
            return "debut"
        self.compte = 0 if p > 0.35 else self.compte + 1
        if self.compte < self.FIN and len(self.tampon) < self.MAXI:
            return None
        phrase = self.tampon
        self.__init__()
        return phrase


class Voix:
    """Le micro est ouvert entre `ouvrir` et `fermer`. Le son reste en mémoire, le temps d'une phrase."""

    def __init__(self):
        self.disponible = all(importlib.util.find_spec(m) for m in ("faster_whisper", "sounddevice"))
        self.modele, self.verrou, self.bouche = None, threading.Lock(), None
        self.ouvert = None  # l'arrêt du micro en cours
        self.occupee = False  # Tenjin parle : ce que le micro entend peut être sa propre voix

    def dire(self, texte):
        """Lit un texte avec la voix de Windows, sans attendre la fin ; une chaîne vide fait taire."""
        if not self.bouche:
            if not texte:
                return
            from comtypes.client import CreateObject

            self.bouche = CreateObject("SAPI.SpVoice")
            francaises = self.bouche.GetVoices("Language=40C")
            if francaises.Count:
                self.bouche.Voice = francaises.Item(0)
        # 1 sans attendre, 2 coupe la phrase en cours, 16 le texte n'est jamais lu comme des balises
        self.bouche.Speak(re.sub(r"[«»]", "", texte).replace("\n", ". "), 1 | 2 | 16)

    def parle(self):
        return bool(self.bouche) and self.bouche.Status.RunningState == 2

    def charger(self):
        if not self.disponible:
            return
        with self.verrou:
            if self.modele:
                return
            for d in ("cublas", "cudnn"):
                if spec := importlib.util.find_spec("nvidia." + d):
                    b = str(pathlib.Path(next(iter(spec.submodule_search_locations))) / "bin")
                    os.add_dll_directory(b)
                    os.environ["PATH"] = b + os.pathsep + os.environ["PATH"]
            from faster_whisper import WhisperModel

            try:
                self.modele = WhisperModel(MODELE, device="cuda", compute_type="int8_float16")
            except (RuntimeError, ValueError):  # pas de carte NVIDIA
                self.modele = WhisperModel("small", device="cpu", compute_type="int8")

    def liberer(self):
        with self.verrou:
            self.modele = None

    def ouvrir(self, dire):
        """dire("debut") dès qu'on parle, dire("entendu", texte, echo) à chaque phrase, dire("micro", raison) si le micro lâche."""
        self.fermer()
        arret = self.ouvert = threading.Event()

        def ecouter():
            try:
                self._ecouter(arret, dire)
            except Exception as e:  # noqa: BLE001 - pilote audio : on dit pourquoi
                if not arret.is_set():
                    self.ouvert = None
                    dire("micro", "Le micro ne répond plus." if isinstance(e, queue.Empty) else f"Le micro ne s'ouvre pas : {e}"[:160])

        threading.Thread(target=ecouter, daemon=True).start()

    def fermer(self):
        if self.ouvert:
            self.ouvert.set()
            self.ouvert = None

    def _ecouter(self, arret, dire):
        import numpy as np
        import sounddevice as sd
        from faster_whisper.vad import get_vad_model

        vad, sons, recents, decoupe = get_vad_model(), queue.Queue(), [], Decoupe()
        with sd.InputStream(samplerate=16000, channels=1, dtype="float32", blocksize=BLOC, callback=lambda d, *_: sons.put(d[:, 0].copy())):
            while not arret.is_set():
                bloc = sons.get(timeout=3)
                recents = [*recents[-7:], bloc]  # le détecteur a besoin d'un peu de passé
                r = decoupe.avancer((bloc, self.occupee), float(vad(np.concatenate(recents))[-3:].max()))
                if r == "debut":
                    dire("debut")
                elif r and not arret.is_set():
                    echo = sum(o for _, o in r) > len(r) / 2  # surtout la voix de Tenjin dans les haut-parleurs
                    dire("entendu", self.texte(np.concatenate([b for b, _ in r])), echo)

    def texte(self, son):
        """Texte d'un son à 16 kHz, vide s'il n'y a pas de parole."""
        if len(son) < 4800:  # moins de 0,3 s
            return ""
        self.charger()
        # vad_filter : sur du silence, Whisper invente des phrases.
        segments, _ = self.modele.transcribe(son, language="fr", beam_size=1, condition_on_previous_text=False, vad_filter=True)
        return " ".join(s.text.strip() for s in segments).strip()

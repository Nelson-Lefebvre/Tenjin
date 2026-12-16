"""Écouter pendant l'appui, transcrire sur la machine, et répondre à voix haute si on le demande."""
import importlib.util
import os
import pathlib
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


class Voix:
    """Le micro n'est ouvert qu'entre `ecouter` et `transcrire`."""

    def __init__(self):
        self.disponible = all(importlib.util.find_spec(m) for m in ("faster_whisper", "sounddevice"))
        self.modele, self.flux, self.sons, self.verrou = None, None, [], threading.Lock()
        self.bouche = None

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

    def ecouter(self):
        import sounddevice as sd

        self.sons = []
        self.flux = sd.InputStream(samplerate=16000, channels=1, dtype="float32", callback=lambda d, *_: self.sons.append(d.copy()))
        self.flux.start()

    def couper(self):
        if self.flux:
            self.flux.stop()
            self.flux.close()
            self.flux = None

    def transcrire(self):
        import numpy as np

        self.couper()
        son = np.concatenate(self.sons)[:, 0] if self.sons else np.zeros(0, np.float32)
        self.sons = []
        return self.texte(son)

    def texte(self, son):
        """Texte d'un son à 16 kHz, vide s'il n'y a pas de parole."""
        if len(son) < 4800:  # moins de 0,3 s
            return ""
        self.charger()
        # vad_filter : sur du silence, Whisper invente des phrases.
        segments, _ = self.modele.transcribe(son, language="fr", beam_size=1, condition_on_previous_text=False, vad_filter=True)
        return " ".join(s.text.strip() for s in segments).strip()

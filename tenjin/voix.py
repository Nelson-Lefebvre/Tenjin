"""Écouter pendant l'appui, transcrire sur la machine."""
import importlib.util
import os
import pathlib
import threading

MODELE = "deepdml/faster-whisper-large-v3-turbo-ct2"


class Voix:
    """Le micro n'est ouvert qu'entre `ecouter` et `transcrire`."""

    def __init__(self):
        self.disponible = all(importlib.util.find_spec(m) for m in ("faster_whisper", "sounddevice"))
        self.modele, self.flux, self.sons, self.verrou = None, None, [], threading.Lock()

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

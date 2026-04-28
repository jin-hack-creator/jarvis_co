# ============================================================
#  JINHUYK — Reconnaissance vocale (optimisé Linux desktop)
# ============================================================
import speech_recognition as sr
from jarvis.config import LANGUAGE

recognizer = sr.Recognizer()
recognizer.energy_threshold      = 250
recognizer.dynamic_energy_threshold = True
recognizer.pause_threshold       = 0.8

def listen(timeout=8, log_callback=None):
    """Écoute le micro et retourne le texte reconnu, ou None."""
    if log_callback:
        log_callback("🎤 En écoute...", "dim")
    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=12)

        text = recognizer.recognize_google(audio, language=LANGUAGE)
        if log_callback:
            log_callback(f"Vous : {text}", "user")
        return text.lower().strip()

    except sr.WaitTimeoutError:
        if log_callback:
            log_callback("⏱ Timeout — rien entendu.", "dim")
        return None
    except sr.UnknownValueError:
        if log_callback:
            log_callback("❓ Son incompréhensible.", "dim")
        return None
    except sr.RequestError as e:
        if log_callback:
            log_callback(f"❌ Erreur réseau : {e}", "error")
        return None
    except OSError as e:
        if log_callback:
            log_callback(f"❌ Micro inaccessible : {e}", "error")
        return None

# ============================================================
#  JINHUYK — Synthèse vocale (optimisé Linux desktop)
# ============================================================
import subprocess
import threading
import platform

OS = platform.system()
_lock = threading.Lock()
_current_proc = None

def speak(text: str, log_callback=None):
    """Prononce le texte via espeak-ng sur Linux, pyttsx3 sur Windows."""
    global _current_proc
    if log_callback:
        log_callback(f"JINHUYK : {text}", "jinhuyk")

    with _lock:
        if OS == "Linux":
            # espeak-ng : pas besoin de display X11, fonctionne direct via PulseAudio/ALSA
            for cmd in [
                ["espeak-ng", "-v", "fr", "-s", "148", "-a", "180", text],
                ["espeak",    "-v", "fr", "-s", "148", "-a", "180", text],
            ]:
                try:
                    _current_proc = subprocess.Popen(
                        cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                    )
                    _current_proc.wait()
                    return
                except FileNotFoundError:
                    continue
            if log_callback:
                log_callback("⚠ espeak-ng manquant → sudo apt install espeak-ng", "error")
        else:
            import pyttsx3
            engine = pyttsx3.init()
            engine.setProperty('rate', 150)
            engine.setProperty('volume', 1.0)
            for v in engine.getProperty('voices'):
                if 'fr' in v.id.lower() or 'french' in v.name.lower():
                    engine.setProperty('voice', v.id)
                    break
            engine.say(text)
            engine.runAndWait()

def stop_speaking():
    global _current_proc
    if _current_proc and _current_proc.poll() is None:
        _current_proc.terminate()

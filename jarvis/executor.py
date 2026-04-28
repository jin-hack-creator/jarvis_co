# ============================================================
#  JINHUYK — Exécuteur Phase 2 (Linux desktop + Vision)
# ============================================================
import subprocess
import shutil
import platform
import os
import time

OS = platform.system()

_pyautogui_ok = False
try:
    import pyautogui
    pyautogui.PAUSE    = 0.25
    pyautogui.FAILSAFE = True
    _pyautogui_ok = True
except Exception:
    pass


def execute(action: str, params: dict, log_callback=None) -> str | None:
    """
    Exécute l'action. Retourne une string de résultat si pertinent.
    """
    def log(msg, tag="action"):
        if log_callback:
            log_callback(f"⚙ {msg}", tag)

    # ── VISION ────────────────────────────────────────────────
    if action == "see_screen":
        from jarvis.vision import see_and_describe
        log("Capture et analyse de l'écran...", "action")
        result = see_and_describe()
        if result["success"]:
            cv = result["cv_data"]
            log(f"Écran {cv.get('width','?')}×{cv.get('height','?')} — "
                f"{cv.get('elements_detected','?')} éléments détectés", "action")
            log(f"Vision IA : {result['description'][:200]}...", "jinhuyk")
        else:
            log(result.get("error", "Erreur vision"), "error")
        return result.get("description", "")

    elif action == "read_screen":
        from jarvis.vision import see_and_describe
        question = params.get("question", None)
        log("Lecture de l'écran en cours...", "action")
        result = see_and_describe(question=question)
        if result["success"]:
            log(f"Résultat : {result['description'][:200]}", "jinhuyk")
        return result.get("description", "")

    elif action == "find_and_click":
        from jarvis.vision import find_element_with_ai
        element = params.get("element", "")
        log(f"Recherche visuelle : {element}", "action")

        data = find_element_with_ai(element)
        if data.get("found") and _pyautogui_ok:
            x, y = data["x"], data["y"]
            log(f"Trouvé à ({x},{y}) — clic", "action")
            pyautogui.click(x, y)
            return f"Cliqué sur '{element}' à ({x},{y})"
        else:
            log(f"'{element}' non trouvé", "error")
            return f"Je n'ai pas trouvé '{element}' sur l'écran."

    elif action == "watch_and_do":
        from jarvis.vision import see_and_describe
        task = params.get("task", "")
        log(f"Observation pour : {task}", "action")
        result = see_and_describe(question=f"Pour accomplir cette tâche: '{task}', que faut-il faire ?")
        return result.get("description", "")

    # ── CONTRÔLE PC ───────────────────────────────────────────
    elif action == "open_app":
        app = params.get("app", "")
        log(f"Ouverture : {app}")
        try:
            if OS == "Windows":
                os.startfile(app)
            else:
                subprocess.Popen(
                    ["xdg-open", app] if app.startswith("/") or "." in app else [app],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                )
        except Exception as e:
            log(f"Erreur ouverture : {e}", "error")

    elif action in ("click", "double_click", "right_click"):
        if not _pyautogui_ok:
            log("PyAutoGUI indisponible", "error"); return
        x, y = params.get("x"), params.get("y")
        if x is not None and y is not None:
            log(f"{action} ({x},{y})")
            if action == "double_click":
                pyautogui.doubleClick(x, y)
            elif action == "right_click":
                pyautogui.rightClick(x, y)
            else:
                pyautogui.click(x, y)
        else:
            pyautogui.click()

    elif action == "move_mouse":
        if not _pyautogui_ok: return
        x, y = params.get("x", 0), params.get("y", 0)
        log(f"Souris → ({x},{y})")
        pyautogui.moveTo(x, y, duration=0.3)

    elif action == "type_text":
        if not _pyautogui_ok: return
        text = params.get("text", "")
        log(f"Frappe : {text}")
        if OS == "Linux":
            try:
                subprocess.run(["xdotool", "type", "--clearmodifiers", text], timeout=5)
            except Exception:
                pyautogui.write(text, interval=0.01)
        else:
            pyautogui.write(text, interval=0.01)

    elif action == "hotkey":
        if not _pyautogui_ok: return
        keys = params.get("keys", [])
        log(f"Raccourci : {'+'.join(keys)}")
        pyautogui.hotkey(*keys)

    elif action == "scroll":
        if not _pyautogui_ok: return
        x  = params.get("x", None)
        y  = params.get("y", None)
        cl = params.get("clicks", 3)
        if x and y:
            pyautogui.scroll(cl, x=x, y=y)
        else:
            pyautogui.scroll(cl)

    elif action == "drag":
        if not _pyautogui_ok: return
        x1,y1 = params.get("x1",0), params.get("y1",0)
        x2,y2 = params.get("x2",0), params.get("y2",0)
        log(f"Drag ({x1},{y1}) → ({x2},{y2})")
        pyautogui.moveTo(x1, y1)
        pyautogui.dragTo(x2, y2, duration=0.5, button="left")

    elif action == "move_file":
        src, dst = params.get("src",""), params.get("dst","")
        log(f"Déplace {src} → {dst}")
        try:
            shutil.move(src, dst)
        except Exception as e:
            log(f"Erreur : {e}", "error")

    elif action == "delete_file":
        path = params.get("path","")
        log(f"Supprime : {path}")
        try:
            if os.path.isdir(path):
                shutil.rmtree(path)
            else:
                os.remove(path)
        except Exception as e:
            log(f"Erreur : {e}", "error")

    elif action == "create_folder":
        path = params.get("path","")
        os.makedirs(path, exist_ok=True)
        log(f"Dossier créé : {path}")

    elif action == "screenshot":
        from jarvis.vision import capture_screen
        path = capture_screen()
        if path:
            log(f"Screenshot : {path}")
        else:
            log("Échec screenshot", "error")

    elif action == "run_command":
        cmd = params.get("cmd", "")
        log(f"Commande shell : {cmd}")
        try:
            result = subprocess.run(
                cmd, shell=True, capture_output=True,
                text=True, timeout=15
            )
            output = (result.stdout or result.stderr or "").strip()
            if output:
                log(f"Sortie : {output[:300]}", "jinhuyk")
            return output
        except subprocess.TimeoutExpired:
            log("Timeout commande", "error")
        except Exception as e:
            log(f"Erreur : {e}", "error")

    elif action == "get_info":
        info = params.get("info", "time")
        import datetime
        try:
            import psutil
        except ImportError:
            psutil = None

        if info == "time":
            now = datetime.datetime.now().strftime("%H:%M — %A %d %B %Y")
            log(f"Heure : {now}", "jinhuyk")
            return now
        
        elif info == "battery":
            if psutil:
                bat = psutil.sensors_battery()
                res = f"{bat.percent}%" if bat else "Non disponible"
                log(f"Batterie : {res}", "jinhuyk")
                return res
            return "psutil non installé"

        elif info == "cpu":
            if psutil:
                pct = psutil.cpu_percent(interval=0.5)
                log(f"CPU : {pct}%", "jinhuyk")
                return f"{pct}%"
            return "psutil non installé"

        elif info == "disk":
            if psutil:
                usage = psutil.disk_usage('/') if OS != "Windows" else psutil.disk_usage('C:')
                res = f"{usage.percent}% utilisé"
                log(f"Disque : {res}", "jinhuyk")
                return res
            return "psutil non installé"

    elif action == "volume_control":
        level = params.get("level", 50) # 0-100
        log(f"Volume → {level}%")
        try:
            if OS == "Windows":
                from ctypes import cast, POINTER
                from comtypes import CLSCTX_ALL
                from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
                devices = AudioUtilities.GetSpeakers()
                interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                volume = cast(interface, POINTER(IAudioEndpointVolume))
                # Conversion 0-100 en scalaire -65.25 a 0.0
                volume.SetMasterVolumeLevelScalar(level / 100.0, None)
            else:
                subprocess.run(["amixer", "set", "Master", f"{level}%"], 
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return f"Volume réglé à {level}%"
        except Exception as e:
            log(f"Erreur volume : {e}", "error")

    elif action == "brightness_control":
        level = params.get("level", 50)
        log(f"Luminosité → {level}%")
        try:
            import screen_brightness_control as sbc
            sbc.set_brightness(level)
            return f"Luminosité réglée à {level}%"
        except Exception as e:
            log(f"Erreur luminosité : {e}", "error")

    elif action == "toggle_game":
        from jarvis.game import toggle_game_mode
        game = params.get("game", "jeu")
        # On passe l'app Tkinter pour les logs (on verra ça dans main.py)
        # Mais pour l'instant on utilise un callback global
        import __main__
        if hasattr(__main__, 'app'):
            toggle_game_mode(__main__.app, game)
            return f"Mode jeu {game} activé/désactivé."
        return "Impossible d'accéder à l'application principale."

    elif action == "web_search":
        query = params.get("query", "")
        log(f"Recherche Google : {query}")
        url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
        if OS == "Windows":
            os.startfile(url)
        else:
            subprocess.Popen(["xdg-open", url], 
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return f"J'ai lancé la recherche pour : {query}"

    else:
        log(f"Action inconnue : {action}", "error")

    return None

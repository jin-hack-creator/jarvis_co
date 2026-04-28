# ============================================================
#  JINHUYK — Phase 3 : Mode Combat (Naruto / Nen Impact)
# ============================================================
import time
import threading
import cv2
import numpy as np
from jarvis.vision import capture_fast
from jarvis.executor import execute

from jarvis.speaker import speak

class GameController:
    def __init__(self, app):
        self.app = app
        self.active = False
        self.current_game = ""
        self.loop_thread = None

    def start(self, game_name):
        self.active = True
        self.current_game = game_name.lower()
        self.app._set_state("combat") # Passe l'interface en rouge
        self.app.log(f"🔥 MODE COMBAT : {game_name.upper()} ACTIVÉ !", "action")
        speak(f"Azy, je surveille ton jeu {game_name}. Fais pas n'importe quoi wesh.", self.app.log)
        self.loop_thread = threading.Thread(target=self._combat_loop, daemon=True)
        self.loop_thread.start()

    def stop(self):
        self.active = False
        self.app._set_state("idle")
        self.app.log("❄️ Mode combat désactivé. On respire.", "system")
        speak("C'est bon, on repasse en chill.", self.app.log)

    def _combat_loop(self):
        """Boucle de détection ultra-rapide locale."""
        while self.active:
            # 1. Capture rapide via mss (locales, pas de cloud ici pour la vitesse)
            img_pil = capture_fast()
            if not img_pil: continue
            
            frame = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
            
            # 2. Logique spécifique selon le jeu
            if "naruto" in self.current_game:
                self._analyze_naruto(frame)
            elif "nen" in self.current_game or "hunter" in self.current_game:
                self._analyze_nen(frame)
            
            time.sleep(0.1) # 10 scans par seconde

    def _analyze_naruto(self, frame):
        """Détecte les opportunités dans Naruto Storm."""
        # Exemple : détection de la couleur rouge/orange des barres de permutation vides
        # Ici on ajoutera les coordonnées précises des jauges
        pass

    def _analyze_nen(self, frame):
        """Logique de combat auto pour Nen Impact."""
        # Pour l'instant on fait simple : on spam des combos si le mode est actif
        # et on surveille la vie.
        
        # 1. Surveillance Vie (Top Left)
        p1_hp_zone = frame[50:100, 50:400]
        if np.mean(p1_hp_zone) < 40:
            self.app.log("⚠️ Vie critique ! Je switch !", "error")
            self.do_combo("switch")
            time.sleep(1) # Pause pour le switch

        # 2. IA Offensive (Auto-combo de base)
        # On simule un joueur qui cherche l'ouverture
        import random
        chance = random.random()
        
        if chance > 0.7: # 30% de chance de lancer une attaque à chaque scan
            action = random.choice(["light", "medium", "rush", "combo_2"])
            self.do_combo(action)
        
        if chance > 0.95: # Coup spécial si on a de la chance (barre de nen supposée pleine)
            self.do_combo("ulti")

    def do_combo(self, combo_name):
        """Macros Nen Impact basées sur tes vraies touches."""
        keys = {
            "light": "u",
            "medium": "i",
            "heavy": "o",
            "nen_stance": "p",
            "arts": "j",
            "assist_1": "q",
            "assist_2": "e",
            "rush": "shiftleft",
            "combo_1": "k",
            "combo_2": "l"
        }

        if combo_name == "switch":
            # On utilise Assist 1 pour switcher par défaut
            execute("hotkey", {"keys": [keys["assist_1"]]})
        elif combo_name == "ulti":
            # On utilise ta combinaison Nen + Arts (K)
            execute("hotkey", {"keys": [keys["combo_1"]]})
        elif combo_name == "rush":
            execute("hotkey", {"keys": [keys["rush"]]})
        
        self.app.log(f"⚔️ Action NEN : {combo_name}", "action")

game_engine = None

def toggle_game_mode(app, game_name="jeu"):
    global game_engine
    if not game_engine: game_engine = GameController(app)
    if game_engine.active: game_engine.stop()
    else: game_engine.start(game_name)

def get_engine():
    return game_engine

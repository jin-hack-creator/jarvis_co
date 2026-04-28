# ============================================================
#  JINHUYK — Phase 2 | Interface particules + Vision temps réel
#  Vocal + Saisie texte | Linux/Windows
# ============================================================
import tkinter as tk
from tkinter import scrolledtext
import threading
import time
import math
import random
import sys
import os
from PIL import Image, ImageTk

from jarvis.config   import WAKE_WORD, GROQ_API_KEY, SCREENSHOT_DIR
from jarvis.speaker  import speak, stop_speaking
from jarvis.listener import listen
from jarvis.brain    import ask_jinhuyk, clear_history
from jarvis.executor import execute
from jarvis.vision   import capture_fast

# ── Palette ───────────────────────────────────────────────────
BG      = "#04060f"
BG2     = "#070b18"
BG3     = "#060c18"
C_CYAN  = "#00d4ff"
C_BLUE  = "#0055ff"
C_PURP  = "#8833ff"
C_GREEN = "#00ffaa"
C_RED   = "#ff2255"
C_WHITE = "#ddeeff"
C_DIM   = "#1a2840"
C_GOLD  = "#ffcc44"

FONT_LOG = ("Courier New", 10)
FONT_SM  = ("Courier New", 10)
FONT_XS  = ("Courier New", 8)

# ══════════════════════════════════════════════════════════════
#  Particule
# ══════════════════════════════════════════════════════════════
class Particle:
    COLORS = [C_CYAN, C_BLUE, C_PURP, "#ffffff", "#88ccff", "#aa55ff"]

    def __init__(self, w, h):
        self._w = w; self._h = h
        self._randomize()

    def _randomize(self):
        self.x      = random.uniform(0, self._w)
        self.y      = random.uniform(0, self._h)
        self.vx     = random.uniform(-0.28, 0.28)
        self.vy     = random.uniform(-0.28, 0.28)
        self.r      = random.uniform(1.1, 2.8)
        self.phase  = random.uniform(0, math.pi * 2)
        self.speed  = random.uniform(0.007, 0.022)
        self.color  = random.choice(self.COLORS)
        self.base_a = random.uniform(0.3, 1.0)

    def update(self, state, pulse):
        # Vitesse de base
        self.x += self.vx
        self.y += self.vy
        self.phase += self.speed
        
        # Réaction si l'IA parle (S_SPEAKING)
        if state == "speaking":
            # Les particules sont attirées vers le centre et vibrent
            target_x = self._w / 2
            target_y = 170 # Centre approximatif du titre
            dx = target_x - self.x
            dy = target_y - self.y
            dist = math.sqrt(dx*dx + dy*dy)
            
            # Force d'attraction + vibration
            if dist > 50:
                self.x += (dx / dist) * 1.5
                self.y += (dy / dist) * 1.5
            
            # Vibration "onde sonore"
            vibration = 4 * math.sin(pulse * 10 + self.phase)
            self.x += vibration
            self.y += vibration
            
        # Bounce/Wrap
        if self.x < 0: self.x = self._w
        if self.x > self._w: self.x = 0
        if self.y < 0: self.y = self._h
        if self.y > self._h: self.y = 0

    def alpha(self):
        return self.base_a * (0.5 + 0.5 * math.sin(self.phase))

def blend(col, a, bg=(4, 6, 15)):
    r = int(col[1:3], 16); g = int(col[3:5], 16); b = int(col[5:7], 16)
    r2 = int(bg[0] + (r - bg[0]) * a)
    g2 = int(bg[1] + (g - bg[1]) * a)
    b2 = int(bg[2] + (b - bg[2]) * a)
    return f"#{r2:02x}{g2:02x}{b2:02x}"

# ══════════════════════════════════════════════════════════════
#  App principale
# ══════════════════════════════════════════════════════════════
class JinhuykApp(tk.Tk):

    S_IDLE      = "idle"
    S_LISTENING = "listening"
    S_THINKING  = "thinking"
    S_SPEAKING  = "speaking"
    S_VISION    = "vision"
    S_COMBAT    = "combat"

    def __init__(self):
        super().__init__()
        self.title("JINHUYK  —  Phase 2  |  Vision Temps Réel")
        self.geometry("980x720")
        self.configure(bg=BG)
        self.resizable(True, True)

        self._state     = self.S_IDLE
        self._running   = True
        self._streaming = True
        self._sentinel_active = True
        self._last_visual_desc = ""
        self._W = 980; self._H = 480
        self._particles = []
        self._pulse     = 0.0
        self._ring_r    = 0.0

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(200, self._init_particles)
        self.after(400, self._animate)
        self.after(500, self._vision_loop)
        self.after(5000, self._sentinel_loop)
        self.after(900, self._start_loop)

    # ── Construction UI ───────────────────────────────────────
    def _build_ui(self):
        self._canvas = tk.Canvas(self, bg=BG, highlightthickness=0, height=340)
        self._canvas.pack(fill="x", side="top")
        self._canvas.bind("<Configure>", self._on_resize)

        tk.Frame(self, bg=C_BLUE, height=1).pack(fill="x")

        bottom = tk.Frame(self, bg=BG2)
        bottom.pack(fill="both", expand=True)

        # Journal
        left = tk.Frame(bottom, bg=BG2)
        left.pack(side="left", fill="both", expand=True, padx=(4,2), pady=4)

        tk.Label(left, text="JOURNAL", font=("Courier New", 8, "bold"),
                 fg=C_DIM, bg=BG2).pack(anchor="w", padx=4)

        self._log = scrolledtext.ScrolledText(
            left, bg=BG3, fg=C_WHITE, font=FONT_LOG,
            relief="flat", state="disabled", wrap="word",
            height=12, padx=8, pady=6
        )
        self._log.pack(fill="both", expand=True)
        for tag, col in [
            ("system", C_CYAN), ("jinhuyk", "#ffffff"),
            ("user", C_GREEN),  ("action", C_GOLD),
            ("vision", "#cc88ff"), ("error", C_RED),
            ("dim", C_DIM)
        ]:
            self._log.tag_config(tag, foreground=col)

        # Vision et contrôles
        right = tk.Frame(bottom, bg=BG2, width=280)
        right.pack(side="right", fill="y", padx=(2,4), pady=4)
        right.pack_propagate(False)

        tk.Label(right, text="VISION ÉCRAN", font=("Courier New", 8, "bold"),
                 fg=C_DIM, bg=BG2).pack(anchor="w", padx=4, pady=(0,2))

        self._vision_frame = tk.Frame(right, bg="#0a0f1e",
                                       highlightthickness=1,
                                       highlightbackground=C_DIM,
                                       height=180)
        self._vision_frame.pack(fill="x", padx=2)
        self._vision_frame.pack_propagate(False)

        self._vision_lbl = tk.Label(
            self._vision_frame,
            text="[ Initialisation... ]",
            font=("Courier New", 8), fg=C_DIM, bg="#0a0f1e"
        )
        self._vision_lbl.pack(fill="both", expand=True)

        vbtn = tk.Frame(right, bg=BG2)
        vbtn.pack(fill="x", padx=2, pady=(4,0))

        tk.Button(vbtn, text="🗑 Vider",
                  font=("Courier New", 9), bg="#0a1530", fg=C_DIM,
                  relief="flat", cursor="hand2",
                  command=lambda: self.log("Historique effacé.", "system") or clear_history()
                  ).pack(fill="x")

        tk.Frame(right, bg=C_DIM, height=1).pack(fill="x", pady=6, padx=2)

        tk.Label(right, text="SAISIE TEXTE", font=("Courier New", 8, "bold"),
                 fg=C_DIM, bg=BG2).pack(anchor="w", padx=4)

        self._entry = tk.Text(
            right, bg=BG3, fg=C_WHITE, font=FONT_LOG,
            relief="flat", height=4, padx=8, pady=6,
            insertbackground=C_CYAN, wrap="word",
            highlightthickness=1, highlightcolor=C_CYAN,
            highlightbackground=C_DIM
        )
        self._entry.pack(fill="x", padx=2, pady=(2,4))
        self._entry.bind("<Return>",       self._on_text_enter)

        tk.Button(right, text="▶  ENVOYER",
                  font=("Courier New", 10, "bold"),
                  bg=C_BLUE, fg="white", relief="flat",
                  cursor="hand2", pady=6,
                  command=self._send_text
                  ).pack(fill="x", padx=2, pady=(0,4))

        status_bar = tk.Frame(self, bg="#050912", height=28)
        status_bar.pack(fill="x", side="bottom")
        status_bar.pack_propagate(False)

        self._dot = tk.Label(status_bar, text="●", font=("Courier New", 13),
                             fg=C_DIM, bg="#050912")
        self._dot.pack(side="left", padx=(10,4))

        self._status_lbl = tk.Label(
            status_bar,
            text=f"Prêt — dites « {WAKE_WORD.upper()} »",
            font=FONT_SM, fg=C_DIM, bg="#050912"
        )
        self._status_lbl.pack(side="left")

    def _vision_loop(self):
        if not self._running or not self._streaming: return
        try:
            img = capture_fast()
            if img:
                w, h = img.size
                ratio = 270 / w
                new_size = (270, int(h * ratio))
                img_small = img.resize(new_size, Image.Resampling.LANCZOS)
                tk_img = ImageTk.PhotoImage(img_small)
                self._vision_lbl.config(image=tk_img, text="")
                self._vision_lbl.image = tk_img
        except Exception: pass
        self.after(150, self._vision_loop)

    def _sentinel_loop(self):
        if not self._running or not self._sentinel_active: return
        if self._state == self.S_IDLE:
            def _look():
                from jarvis.vision import see_and_describe
                from jarvis.brain import add_to_history
                res = see_and_describe("Résume en une phrase courte ce qui est sur l'écran.")
                if res["success"]:
                    self._last_visual_desc = res["description"]
                    add_to_history("system", f"[MÉMOIRE VISUELLE]: {res['description']}")
            threading.Thread(target=_look, daemon=True).start()
        self.after(25000, self._sentinel_loop)

    def _on_resize(self, event):
        self._W = event.width
        self._H = event.height
        self._init_particles()

    def _init_particles(self):
        self._particles = [Particle(self._W, self._H) for _ in range(120)]

    def _animate(self):
        if not self._running: return
        c = self._canvas
        c.delete("all")
        
        st = self._state
        self._pulse += 0.05
        
        for p in self._particles:
            p.update(st, self._pulse)
            
        # Connexions constellation (uniquement en veille)
        if st == self.S_IDLE:
            pts = self._particles
            for i in range(len(pts)):
                for j in range(i + 1, len(pts)):
                    dx = pts[i].x - pts[j].x
                    dy = pts[i].y - pts[j].y
                    d  = dx*dx + dy*dy
                    if d < 6400: # 80^2
                        col = blend(C_BLUE, (1 - math.sqrt(d)/80) * 0.25)
                        c.create_line(pts[i].x, pts[i].y, pts[j].x, pts[j].y, fill=col, width=0.5)

        # Dessin des particules
        for p in self._particles:
            col = blend(p.color, p.alpha())
            r = p.r
            # Si l'IA parle, les particules sont un peu plus lumineuses/grosses
            if st == self.S_SPEAKING:
                r += 0.5 * math.sin(self._pulse * 15 + p.phase)
            c.create_oval(p.x-r, p.y-r, p.x+r, p.y+r, fill=col, outline="")
        
        # ── Aura centrale ────────────────────────────────────
        cx, cy = self._W // 2, 170
        
        # Couleur selon l'état
        if st == self.S_LISTENING: rc = C_GREEN
        elif st == self.S_THINKING: rc = C_PURP
        elif st == self.S_SPEAKING: rc = C_CYAN
        elif st == self.S_VISION: rc = C_GOLD
        elif st == self.S_COMBAT: rc = C_RED
        else: rc = C_BLUE
        
        # Onde sonore si l'IA parle ou mode combat
        if st == self.S_SPEAKING or st == self.S_COMBAT:
            for i in range(3):
                wave_r = 45 + (30 if st != self.S_COMBAT else 50) * math.sin(self._pulse * (8 if st != self.S_COMBAT else 12) + i)
                alpha = max(0, 0.4 - (wave_r-45)/50)
                c.create_oval(cx-wave_r, cy-wave_r, cx+wave_r, cy+wave_r, outline=blend(rc, alpha), width=2)

        # Titre central avec "lueur"
        br = 42 + 3 * math.sin(self._pulse * 3)
        c.create_text(cx, cy, text="J I N H U Y K", font=("Courier New", 22, "bold"), fill=rc)
        
        self.after(40, self._animate)

    def log(self, message, tag="dim"):
        def _do():
            self._log.configure(state="normal")
            self._log.insert("end", f"[{time.strftime('%H:%M:%S')}] {message}\n", tag)
            self._log.see("end")
            self._log.configure(state="disabled")
        self.after(0, _do)

    def _set_state(self, state):
        self._state = state
        col = C_GREEN if state == self.S_LISTENING else (C_PURP if state == self.S_THINKING else C_DIM)
        self._dot.config(fg=col)

    def _on_text_enter(self, event):
        self._send_text()
        return "break"

    def _send_text(self):
        text = self._entry.get("1.0", "end").strip()
        if text:
            self._entry.delete("1.0", "end")
            threading.Thread(target=self._process, args=(text,), daemon=True).start()

    def _start_loop(self):
        threading.Thread(target=self._voice_loop, daemon=True).start()

    def _voice_loop(self):
        while self._running:
            self._set_state(self.S_IDLE)
            text = listen(timeout=8)
            if text and WAKE_WORD in text:
                self.log("Activation vocale.", "system")
                self._set_state(self.S_LISTENING)
                cmd = text.replace(WAKE_WORD, "").strip()
                if not cmd:
                    speak("Oui ?", None)
                    cmd = listen(timeout=8)
                if cmd: self._process(cmd)

    def _process(self, command):
        self.log(f"Vous : {command}", "user")
        self._set_state(self.S_THINKING)
        try:
            from jarvis.brain import ask_jinhuyk
            result = ask_jinhuyk(command)
            resp = result.get("response", "Compris.")
            action = result.get("action", "talk")
            params = result.get("params", {})

            self._set_state(self.S_SPEAKING)
            speak(resp, self.log)

            if action != "talk":
                self.log(f"→ {action}", "action")
                extra = execute(action, params, log_callback=self.log)
                if extra:
                    feedback = f"[SYSTÈME]: Résultat de '{action}' : {extra}. Si c'est une erreur, propose autre chose."
                    retry = ask_jinhuyk(feedback)
                    if retry.get("action") != "talk":
                        speak(retry.get("response"), self.log)
                        execute(retry["action"], retry["params"], log_callback=self.log)
                    else:
                        if retry.get("response"): speak(retry["response"], self.log)
        except Exception as e:
            self.log(f"Erreur : {e}", "error")
        finally:
            self._set_state(self.S_IDLE)

    def _on_close(self):
        self._running = False
        self.destroy()
        sys.exit(0)

if __name__ == "__main__":
    app = JinhuykApp()
    app.mainloop()

# ============================================================
#  JINHUYK — Phase 2 : Vision écran
#  Capture + analyse OpenCV + description IA (Groq vision)
# ============================================================
import subprocess
import os
import base64
import datetime
import json
import requests

from jarvis.config import SCREENSHOT_DIR, GROQ_API_KEY, GROQ_VISION_MODEL

# ── Tentative import OpenCV (optionnel mais recommandé) ───────
try:
    import cv2
    import numpy as np
    CV2_OK = True
except ImportError:
    CV2_OK = False

try:
    from PIL import Image, ImageGrab
    PIL_OK = True
except ImportError:
    PIL_OK = False

try:
    import mss
    MSS_OK = True
except ImportError:
    MSS_OK = False

# ─────────────────────────────────────────────────────────────
#  Capture rapide (mss)
# ─────────────────────────────────────────────────────────────
def capture_fast() -> Image.Image | None:
    """Capture d'écran ultra-rapide avec mss (retourne une PIL.Image)."""
    if not (MSS_OK and PIL_OK):
        return None
    try:
        with mss.mss() as sct:
            # Capture l'écran principal
            monitor = sct.monitors[1]
            sct_img = sct.grab(monitor)
            return Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
    except Exception:
        return None


# ─────────────────────────────────────────────────────────────
#  Capture d'écran
# ─────────────────────────────────────────────────────────────
def capture_screen(filename: str = None) -> str | None:
    """
    Capture l'écran et retourne le chemin du fichier PNG.
    Essaie : gnome-screenshot → scrot → PIL ImageGrab
    """
    if filename is None:
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = os.path.join(SCREENSHOT_DIR, f"screen_{ts}.png")

    # 1. dbus (recommandé sur Ubuntu/Wayland moderne)
    try:
        cmd = [
            "gdbus", "call", "--session", "--dest", "org.gnome.Shell.Screenshot",
            "--object-path", "/org/gnome/Shell/Screenshot",
            "--method", "org.gnome.Shell.Screenshot.Screenshot",
            "true", "false", filename
        ]
        result = subprocess.run(cmd, capture_output=True, timeout=10)
        if result.returncode == 0 and os.path.exists(filename):
            return filename
    except Exception:
        pass

    # 2. gnome-screenshot (X11)
    try:
        result = subprocess.run(
            ["gnome-screenshot", "-f", filename],
            capture_output=True, timeout=10, env=os.environ.copy()
        )
        if result.returncode == 0 and os.path.exists(filename):
            return filename
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    # 2. scrot (X11)
    try:
        result = subprocess.run(
            ["scrot", "-z", filename],
            capture_output=True, timeout=10, env=os.environ.copy()
        )
        if result.returncode == 0 and os.path.exists(filename):
            return filename
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    # 3. import (ImageMagick)
    try:
        result = subprocess.run(
            ["import", "-window", "root", filename],
            capture_output=True, timeout=10, env=os.environ.copy()
        )
        if result.returncode == 0 and os.path.exists(filename):
            return filename
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    # 4. PIL ImageGrab (dernier recours)
    if PIL_OK:
        try:
            img = ImageGrab.grab()
            img.save(filename)
            return filename
        except Exception:
            pass

    return None


# ─────────────────────────────────────────────────────────────
#  Analyse OpenCV — détecter des éléments visuels
# ─────────────────────────────────────────────────────────────
def analyze_screen_cv(image_path: str) -> dict:
    """
    Analyse locale via OpenCV :
    - Dimensions de l'écran
    - Détection de zones claires (boutons, fenêtres)
    - Position des éléments sombres/clairs
    Retourne un dict de métadonnées visuelles.
    """
    if not CV2_OK:
        return {"error": "OpenCV non installé", "width": 0, "height": 0}

    img = cv2.imread(image_path)
    if img is None:
        return {"error": "Image non lisible"}

    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Détecter les contours (fenêtres, boutons)
    edges = cv2.Canny(gray, 50, 150)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    # Garder seulement les grands contours (boutons, fenêtres)
    big_contours = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area > 1000:
            x, y, cw, ch = cv2.boundingRect(cnt)
            big_contours.append({
                "x": int(x), "y": int(y),
                "w": int(cw), "h": int(ch),
                "cx": int(x + cw // 2),
                "cy": int(y + ch // 2),
                "area": int(area)
            })

    # Trier par taille décroissante
    big_contours.sort(key=lambda c: c["area"], reverse=True)

    # Couleur dominante (5 zones de l'écran)
    zones = {}
    for name, (y1, y2, x1, x2) in [
        ("top",    (0,    h//5,   0,    w)),
        ("bottom", (4*h//5, h,   0,    w)),
        ("left",   (0,    h,     0,    w//5)),
        ("right",  (0,    h,     4*w//5, w)),
        ("center", (2*h//5, 3*h//5, 2*w//5, 3*w//5)),
    ]:
        zone_img = img[y1:y2, x1:x2]
        if zone_img.size > 0:
            mean_color = zone_img.mean(axis=(0,1))
            zones[name] = {
                "b": int(mean_color[0]),
                "g": int(mean_color[1]),
                "r": int(mean_color[2]),
                "brightness": int(mean_color.mean())
            }

    return {
        "width": w,
        "height": h,
        "elements_detected": len(big_contours),
        "top_elements": big_contours[:10],
        "zones": zones
    }


# ─────────────────────────────────────────────────────────────
#  Description IA via Groq Vision
# ─────────────────────────────────────────────────────────────
def describe_screen(image_path: str, question: str = None) -> str:
    """
    Envoie le screenshot à Groq Vision (Llama 4 Scout multimodal).
    Retourne une description textuelle de l'écran.
    """
    if not os.path.exists(image_path):
        return "Screenshot introuvable."

    # Encoder l'image en base64
    with open(image_path, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode("utf-8")

    prompt = question or (
        "Analyse cet écran d'ordinateur de manière ultra-factuelle en français. "
        "Dis exactement ce que tu vois : quels noms de fenêtres sont visibles, "
        "quels textes précis sont affichés, et quelles icônes tu identifies avec certitude. "
        "NE RIEN INVENTER. Si tu ne vois pas une application, ne la cite pas. "
        "Si l'image est sombre ou illisible, dis-le. "
        "Sois très précis sur les noms des dossiers et fichiers si tu en vois."
    )

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": GROQ_VISION_MODEL,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{img_b64}"
                        }
                    },
                    {
                        "type": "text",
                        "text": prompt
                    }
                ]
            }
        ],
        "max_tokens": 600,
        "temperature": 0.2,
    }

    try:
        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers=headers, json=payload, timeout=30
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except requests.exceptions.Timeout:
        return "Délai dépassé pour l'analyse visuelle."
    except Exception as e:
        return f"Erreur vision IA : {e}"


# ─────────────────────────────────────────────────────────────
#  Localisation visuelle IA (Phase 2+)
# ─────────────────────────────────────────────────────────────
def find_element_with_ai(element_desc: str) -> dict:
    """
    Demande à l'IA de localiser un élément sur l'écran.
    Retourne {'x', 'y', 'found'}
    """
    path = capture_screen()
    if not path: return {"found": False}

    prompt = (
        f"Ton but est de m'aider à cliquer sur '{element_desc}'. "
        "Analyse cet écran. Trouve l'élément demandé (icône, texte, bouton, dossier). "
        "Réponds UNIQUEMENT avec ce format JSON : "
        "{\"x\": pixel_x, \"y\": pixel_y, \"found\": true/false, \"reason\": \"ce que tu as trouvé\"}. "
        "Les coordonnées doivent être le CENTRE exact de l'élément."
    )
    
    raw_res = describe_screen(path, prompt)
    try:
        import json as _json
        start = raw_res.find("{")
        end = raw_res.rfind("}") + 1
        return _json.loads(raw_res[start:end])
    except:
        return {"found": False}


# ─────────────────────────────────────────────────────────────
#  Pipeline complet : capture + analyse + description
# ─────────────────────────────────────────────────────────────
def see_and_describe(question: str = None) -> dict:
    """
    Pipeline complet :
    1. Capture l'écran
    2. Analyse OpenCV locale
    3. Description IA (Groq Vision)
    Retourne un dict avec tout.
    """
    path = capture_screen()
    if not path:
        return {
            "success": False,
            "error": "Impossible de capturer l'écran.",
            "description": "Je n'arrive pas à voir l'écran.",
            "cv_data": {}
        }

    cv_data     = analyze_screen_cv(path)
    
    # Vérifier si l'image est noire (moyenne de luminosité très basse)
    is_black = False
    if cv_data and "zones" in cv_data:
        center_bright = cv_data["zones"].get("center", {}).get("brightness", 255)
        if center_bright < 10: # Presque noir
            is_black = True
            
    if is_black:
        description = "Je vois un écran totalement noir. Il y a peut-être un problème de permissions de capture d'écran."
    else:
        description = describe_screen(path, question)

    return {
        "success": True,
        "path": path,
        "description": description,
        "cv_data": cv_data
    }

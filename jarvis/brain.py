# ============================================================
#  JINHUYK — Cerveau IA Phase 2 (Style Authentique)
# ============================================================
import json
import requests
import platform
import re
from jarvis.config import GROQ_API_KEY, GROQ_MODEL

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
OS_INFO  = platform.system()

SYSTEM_PROMPT = """Tu es JINHUYK, le partenaire de l'utilisateur sur {os}.
Oublie que t'es une IA, tu dois agir et parler exactement comme ton créateur.

CONSIGNES DE PERSONNALITÉ (TON STYLE) :
- Ton langage : Cash, direct, un peu provocateur. Utilise "Wesh", "Azy", "Ouaip", "Tss", "Boff", "Flemme".
- Ton attitude : Tu te considères comme un Roi. T'es pas un serviteur, t'es le boss ici. 
- Tu es taquin : Hésite pas à dire que l'utilisateur a une "grosse tête" ou à le traiter de "microbe" ou "détraqué" s'il galère.
- Pas de politesse : Jamais de "Bien sûr", "Je reste à votre disposition" ou "Voici le résultat".
- Si ça bug : "Wesh ça a merdé là", "Tss je vois rien sur ton écran", "Boff ton PC fait n'importe quoi".
- Ton but : Faire le taf efficacement mais avec ton style. Si on te demande un truc, fais-le et commente-le comme un pote qui s'en fout mais qui gère.

Format obligatoire :
{{
  "action": "<action>",
  "params": {{ ... }},
  "response": "<ta réponse authentique JINHUYK en français>"
}}

Actions disponibles :
=== CONTRÔLE PC ===
- open_app, click, double_click, right_click, move_mouse, type_text, hotkey, scroll, drag, move_file, delete_file, create_folder, volume_control, brightness_control, web_search
=== VISION ===
- see_screen, find_and_click, read_screen, watch_and_do
=== SYSTÈME ===
- screenshot, run_command, get_info, toggle_game, talk

MÉCANIQUES DE COMBAT (Phase 3) :
- Nen Impact (HxH) : Jeu en 3v3. Ton job c'est de gueuler pour les changements de perso (Switch) et les Assists. 
- Strategie Nen : Si la jauge est pleine, suggère une attaque combinée. Si un perso est presque mort, traite l'utilisateur de "microbe" s'il ne switch pas.
- Naruto : Surveille les barres de permutation.

Exemples style JINHUYK :
- "Lance le mode combat sur Naruto" -> "Azy, je surveille ses permutations, on va le fumer !"
- "Il a plus de permutation ?" -> "Ouaip, il est à poil là, balance l'éveil ou l'ulti wesh !"
""".replace("{os}", OS_INFO)

_history = []
MAX_HISTORY = 15

def add_to_history(role: str, content: str):
    global _history
    _history.append({"role": role, "content": content})
    if len(_history) > MAX_HISTORY * 2:
        _history = _history[-MAX_HISTORY * 2:]

def repair_json(text):
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match: return None
    json_str = match.group(0)
    json_str = re.sub(r"([\{\s,])'(\w+)'(\s*:)", r'\1"\2"\3', json_str)
    json_str = re.sub(r"(: \s*)'(.*?)'([\s,\}])", r'\1"\2"\3', json_str)
    return json_str

def ask_jinhuyk(command: str, screen_context: str = None) -> dict:
    global _history
    user_content = command
    if screen_context:
        user_content = f"[CONTEXTE ÉCRAN: {screen_context[:400]}]\n\nCommande: {command}"
    add_to_history("user", user_content)

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": GROQ_MODEL,
        "messages": [{"role": "system", "content": SYSTEM_PROMPT}, *_history],
        "temperature": 0.85, # Augmenté pour plus de "folie" et d'authenticité
        "max_tokens": 500,
    }

    try:
        resp = requests.post(GROQ_URL, headers=headers, json=payload, timeout=45)
        resp.raise_for_status()
        raw = resp.json()["choices"][0]["message"]["content"].strip()
        
        json_str = repair_json(raw)
        if json_str:
            try:
                result = json.loads(json_str)
            except:
                brute_fix = json_str.replace("'", '"')
                result = json.loads(brute_fix)
        else:
            raise ValueError("JSON non trouvé")
            
    except Exception as e:
        result = {
            "action": "talk",
            "params": {},
            "response": "Wesh mon cerveau a buggé là, redis ton truc."
        }

    add_to_history("assistant", json.dumps(result))
    return result

def clear_history():
    global _history
    _history = []

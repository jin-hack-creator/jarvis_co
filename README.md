# JARVIS — Version Groq API (Gratuit)

## Prérequis système (Linux)
```bash
sudo apt install python3-pip python3-tk portaudio19-dev espeak ffmpeg
```

## Obtenir une clé Groq GRATUITE
1. Aller sur https://console.groq.com
2. Créer un compte (email suffit, pas de carte bancaire)
3. Menu "API Keys" → "Create API Key"
4. Copier la clé (commence par `gsk_...`)
5. La coller dans `jarvis/config.py` à la ligne `GROQ_API_KEY`

## Installation
```bash
pip3 install -r requirements.txt
```

## Lancement
```bash
python3 main.py
```

## Utilisation
- **Vocal** : Cliquer sur "ACTIVER MICRO" puis dire **"Jarvis [commande]"**
  - Exemple : *"Jarvis ouvre firefox"*
  - Exemple : *"Jarvis tape bonjour"*
  - Exemple : *"Jarvis fais une capture d'écran"*
- **Texte** : Taper directement dans le champ et appuyer sur Entrée

## Sur Windows
Mêmes étapes, remplacer l'installation système par :
```
pip install pyautogui SpeechRecognition pyttsx3 requests pillow pyaudio
```
Lancer avec `python main.py`

## Commandes supportées (Phase 1)
| Ce que vous dites          | Action PC                     |
|---------------------------|-------------------------------|
| ouvre [app]               | Lance l'application           |
| clique en [x] [y]         | Clic souris                   |
| tape [texte]              | Frappe au clavier             |
| fais ctrl c               | Raccourci clavier             |
| déplace le fichier...     | Déplace un fichier            |
| prends une capture        | Screenshot                    |
| [question quelconque]     | Répond vocalement             |

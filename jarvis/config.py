

#GROQ_API_KEY  = "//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" 
#GROQ_MODEL    = "llama-3.3-70b-versatile"

#GROQ_VISION_MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"

WAKE_WORD     = "jinhuyk"
LANGUAGE      = "fr-FR"
SPEECH_RATE   = 148
SPEECH_VOLUME = 1.0

# Dossier où sauvegarder les screenshots
import os
SCREENSHOT_DIR = os.path.join(os.path.expanduser("~"), "jinhuyk_screenshots")
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

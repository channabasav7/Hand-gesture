# multi_language.py — Feature #8: Multi-Language Voice Support
#
# Supports switching between languages at runtime via voice or UI.
# Say "switch to Hindi" / "switch to Telugu" / "switch to English"
#
# Each language pack maps spoken phrases to the same internal
# function names used by app_commands.py — so the rest of the
# system works unchanged.

LANGUAGE_NAMES = {
    "english":   "en-US",
    "hindi":     "hi-IN",
    "telugu":    "te-IN",
    "tamil":     "ta-IN",
    "kannada":   "kn-IN",
    "malayalam": "ml-IN",
    "bengali":   "bn-IN",
    "marathi":   "mr-IN",
    "gujarati":  "gu-IN",
    "french":    "fr-FR",
    "spanish":   "es-ES",
    "german":    "de-DE",
    "japanese":  "ja-JP",
    "chinese":   "zh-CN",
    "arabic":    "ar-SA",
    "portuguese":"pt-BR",
}

# ── Per-language voice command overrides ──────────────────────────────────────
# Only list phrases that differ from English — the English base is always
# merged in as fallback.

LANGUAGE_COMMANDS = {

    "hi-IN": {  # Hindi
        "अगली स्लाइड":       "ppt_next_slide",
        "पिछली स्लाइड":      "ppt_prev_slide",
        "प्रस्तुति शुरू करो": "ppt_start",
        "प्रस्तुति बंद करो":  "ppt_end",
        "स्क्रीनशॉट लो":     "system_screenshot",
        "वॉल्यूम बढ़ाओ":      "system_volume_up",
        "वॉल्यूम घटाओ":       "system_volume_down",
        "बोल्ड करो":          "word_bold",
        "सेव करो":            "word_save",
        "पूर्ववत करो":        "word_undo",
        "विंडो बंद करो":      "system_close_window",
        "छोटा करो":           "system_minimize",
    },

    "te-IN": {  # Telugu
        "తదుపరి స్లైడ్":      "ppt_next_slide",
        "మునుపటి స్లైడ్":     "ppt_prev_slide",
        "ప్రెజెంటేషన్ ప్రారంభించు": "ppt_start",
        "స్క్రీన్‌షాట్ తీయి": "system_screenshot",
        "వాల్యూమ్ పెంచు":     "system_volume_up",
        "వాల్యూమ్ తగ్గించు":   "system_volume_down",
        "సేవ్ చేయి":          "word_save",
        "చెల్లించు":          "word_undo",
    },

    "ta-IN": {  # Tamil
        "அடுத்த ஸ்லைடு":     "ppt_next_slide",
        "முந்தைய ஸ்லைடு":    "ppt_prev_slide",
        "திரைப்படம் எடு":    "system_screenshot",
        "ஒலி அதிகரி":       "system_volume_up",
        "ஒலி குறை":         "system_volume_down",
        "சேமி":              "word_save",
    },

    "fr-FR": {  # French
        "diapositive suivante":    "ppt_next_slide",
        "diapositive précédente":  "ppt_prev_slide",
        "commencer la présentation": "ppt_start",
        "capture d'écran":         "system_screenshot",
        "volume plus":             "system_volume_up",
        "volume moins":            "system_volume_down",
        "gras":                    "word_bold",
        "italique":                "word_italic",
        "sauvegarder":             "word_save",
        "annuler":                 "word_undo",
        "fermer":                  "system_close_window",
    },

    "es-ES": {  # Spanish
        "siguiente diapositiva":   "ppt_next_slide",
        "diapositiva anterior":    "ppt_prev_slide",
        "iniciar presentación":    "ppt_start",
        "captura de pantalla":     "system_screenshot",
        "subir volumen":           "system_volume_up",
        "bajar volumen":           "system_volume_down",
        "negrita":                 "word_bold",
        "cursiva":                 "word_italic",
        "guardar":                 "word_save",
        "deshacer":                "word_undo",
        "cerrar ventana":          "system_close_window",
    },

    "de-DE": {  # German
        "nächste folie":           "ppt_next_slide",
        "vorherige folie":         "ppt_prev_slide",
        "präsentation starten":    "ppt_start",
        "bildschirmfoto":          "system_screenshot",
        "lauter":                  "system_volume_up",
        "leiser":                  "system_volume_down",
        "fett":                    "word_bold",
        "kursiv":                  "word_italic",
        "speichern":               "word_save",
        "rückgängig":              "word_undo",
        "fenster schließen":       "system_close_window",
    },
}

# Switch phrases — say one of these to change language
SWITCH_PHRASES = {
    "switch to english":    "en-US",
    "switch to hindi":      "hi-IN",
    "switch to telugu":     "te-IN",
    "switch to tamil":      "ta-IN",
    "switch to kannada":    "kn-IN",
    "switch to french":     "fr-FR",
    "switch to spanish":    "es-ES",
    "switch to german":     "de-DE",
    "english mode":         "en-US",
    "hindi mode":           "hi-IN",
    "telugu mode":          "te-IN",
    "french mode":          "fr-FR",
    "spanish mode":         "es-ES",
}


class MultiLanguageManager:
    def __init__(self, default_language: str = "en-US"):
        self.current_lang  = default_language
        self.current_cmds  = {}
        self._update_commands()

    def _update_commands(self):
        from config import VOICE_COMMANDS
        # Start with English base
        self.current_cmds = dict(VOICE_COMMANDS)
        # Merge language-specific overrides
        lang_cmds = LANGUAGE_COMMANDS.get(self.current_lang, {})
        self.current_cmds.update(lang_cmds)
        print(f"[Lang] Active: {self.current_lang} "
              f"({len(self.current_cmds)} commands)")

    def try_switch(self, text: str) -> bool:
        """Returns True if a language switch was triggered."""
        text = text.lower().strip()
        for phrase, lang_code in SWITCH_PHRASES.items():
            if phrase in text:
                self.switch(lang_code)
                return True
        return False

    def switch(self, lang_code: str):
        if lang_code not in LANGUAGE_NAMES.values():
            print(f"[Lang] Unknown language code: {lang_code}")
            return
        self.current_lang = lang_code
        self._update_commands()

    def get_commands(self) -> dict:
        return self.current_cmds

    def get_recognizer_language(self) -> str:
        return self.current_lang

    @staticmethod
    def list_languages() -> list:
        return list(LANGUAGE_NAMES.keys())

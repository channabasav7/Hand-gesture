# nlp_matcher.py — Feature #17: NLP Intent Matching
#
# Instead of exact phrase matching, uses semantic similarity so that:
#   "can you please go to the next slide" → matches "next slide"
#   "make this text bold please" → matches "bold"
#   "turn it up" → matches "volume up"
#
# Falls back to simple substring matching if spaCy is unavailable.

import re

try:
    import spacy
    _nlp = spacy.load("en_core_web_sm")
    SPACY_AVAILABLE = True
except Exception:
    SPACY_AVAILABLE = False
    print("[NLP] spaCy not available — using keyword fallback matching.")

from config import VOICE_COMMANDS


class NLPMatcher:
    # Synonyms / paraphrases that map to canonical command phrases
    SYNONYMS = {
        "next slide":        ["next", "forward", "advance", "go forward", "move on"],
        "previous slide":    ["back", "previous", "go back", "last slide", "prior"],
        "bold":              ["make bold", "bold this", "bold text"],
        "italic":            ["italics", "make italic", "slanted"],
        "underline":         ["underline this", "add underline"],
        "volume up":         ["louder", "turn up", "increase volume", "turn it up"],
        "volume down":       ["quieter", "turn down", "lower volume", "softer"],
        "mute":              ["silence", "quiet", "no sound"],
        "take screenshot":   ["capture screen", "screenshot", "capture", "screen capture"],
        "close window":      ["close this", "exit", "close app", "shut this"],
        "save document":     ["save", "save this", "save file"],
        "undo":              ["go back", "undo that", "revert"],
        "play":              ["resume", "unpause", "start playing"],
        "pause":             ["stop playing", "freeze", "hold"],
        "switch window":     ["other app", "switch app", "alt tab"],
        "select all":        ["grab all", "highlight all", "choose all"],
        "start presentation":["begin slideshow", "run slides", "present"],
        "end presentation":  ["stop slides", "quit slideshow", "stop presenting"],
        "start dictation":   ["start typing", "dictation on", "type for me"],
        "stop dictation":    ["stop typing", "dictation off", "done dictating"],
    }

    def __init__(self):
        self.commands = VOICE_COMMANDS
        self._build_synonym_index()

    def _build_synonym_index(self):
        """Build a flat mapping: synonym phrase → canonical command."""
        self._syn_map = {}
        for canonical, synonyms in self.SYNONYMS.items():
            for syn in synonyms:
                self._syn_map[syn] = canonical

    # ── Match pipeline ────────────────────────────────────────────────────────

    def match(self, text: str) -> tuple:
        """
        Returns (fn_name, arg) or (None, None).

        Pipeline:
        1. Exact match against VOICE_COMMANDS
        2. Synonym match
        3. spaCy similarity (if available)
        4. Keyword/token overlap fallback
        """
        text = text.lower().strip()

        # 1. Exact match (longest phrase first)
        result = self._exact_match(text)
        if result[0]:
            return result

        # 2. Synonym match
        result = self._synonym_match(text)
        if result[0]:
            return result

        # 3. spaCy similarity
        if SPACY_AVAILABLE:
            result = self._spacy_match(text)
            if result[0]:
                return result

        # 4. Token overlap fallback
        result = self._token_match(text)
        return result

    def _exact_match(self, text: str) -> tuple:
        best_match  = None
        best_length = 0
        arg         = None
        for phrase, fn_name in self.commands.items():
            if phrase in text and len(phrase) > best_length:
                best_match  = fn_name
                best_length = len(phrase)
                if fn_name == "ppt_goto_slide":
                    nums = re.findall(r'\d+', text)
                    arg  = int(nums[0]) if nums else None
        return best_match, arg

    def _synonym_match(self, text: str) -> tuple:
        for syn, canonical in self._syn_map.items():
            if syn in text:
                fn_name = self.commands.get(canonical)
                if fn_name:
                    print(f"[NLP] Synonym match: '{syn}' → '{canonical}'")
                    return fn_name, None
        return None, None

    def _spacy_match(self, text: str, threshold: float = 0.72) -> tuple:
        try:
            doc_input = _nlp(text)
            best_fn    = None
            best_score = 0.0
            for phrase, fn_name in self.commands.items():
                doc_phrase = _nlp(phrase)
                score      = doc_input.similarity(doc_phrase)
                if score > best_score and score >= threshold:
                    best_score = score
                    best_fn    = fn_name
            if best_fn:
                print(f"[NLP] spaCy match (score {best_score:.2f}): {best_fn}")
                return best_fn, None
        except Exception as e:
            print(f"[NLP] spaCy error: {e}")
        return None, None

    def _token_match(self, text: str) -> tuple:
        """Simple token overlap — useful when spaCy isn't available."""
        tokens    = set(text.split())
        best_fn   = None
        best_score = 0
        for phrase, fn_name in self.commands.items():
            phrase_tokens = set(phrase.split())
            overlap       = len(tokens & phrase_tokens)
            if overlap > best_score:
                best_score = overlap
                best_fn    = fn_name
        if best_score >= 2:   # At least 2 tokens must match
            print(f"[NLP] Token overlap match ({best_score}): {best_fn}")
            return best_fn, None
        return None, None

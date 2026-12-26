"""Small rule-based English understanding. Deterministic, so it cannot invent content."""
import re
from ..schemas import Understanding

WH = {"what", "where", "when", "who", "why", "how", "which", "whose"}
AUX = {"is", "are", "am", "was", "were", "do", "does", "did", "can", "could", "will", "would", "should", "shall", "have", "has", "may", "must"}
EMERGENCY = {"fire", "emergency", "ambulance", "evacuate", "bleeding", "earthquake"}
WARNING = {"warning", "danger", "caution", "beware", "careful"}
IMPERATIVE = {"open", "close", "click", "go", "come", "read", "write", "stop", "start", "listen", "watch", "please", "submit", "press"}
STOP = AUX | {"a", "an", "the", "to", "of", "and", "or", "be", "it", "this", "that", "in", "on", "at", "for"}
CONTRACTIONS = {"can't": "can not", "won't": "will not", "what's": "what is", "where's": "where is", "i'm": "i am", "that's": "that is",
                "whats": "what is", "wheres": "where is", "im": "i am", "cant": "can not", "cannot": "can not",
                "wont": "will not", "dont": "do not", "doesnt": "does not", "didnt": "did not", "isnt": "is not",
                "arent": "are not"}


def tokenize(text: str) -> list[str]:
    t = text.lower().replace("’", "'")
    for k, v in CONTRACTIONS.items():
        t = re.sub(rf"\b{re.escape(k)}\b", v, t)
    t = re.sub(r"n't\b", " not", t)
    # keep every letter/digit run (any script) so no spoken word silently disappears
    return [w for w in re.split(r"[^\w\u0900-\u097f']+", t) if w]


def understand(text: str) -> Understanding:
    words = tokenize(text)
    s = set(words)
    is_q = text.strip().endswith("?")
    negated = bool(s & {"not", "no", "never"})
    urgent = False
    if s & EMERGENCY:
        intent, urgent = "emergency", True
    elif s & WARNING:
        intent, urgent = "warning", True
    elif words and (words[0] in WH or (is_q and s & WH)):
        intent = "question-wh"
    elif is_q or (len(words) > 1 and words[0] in AUX):
        intent = "question-yesno"
    elif s & {"hello", "hi", "namaste"}:
        intent = "greeting"
    elif words and words[0] in IMPERATIVE:
        intent = "instruction"
    else:
        intent = "statement"
    entities = re.findall(r"(?<!^)(?<![.!?]\s)\b[A-Z][a-z]{2,}\b|\b\d+(?:[.,]\d+)*\b", text)
    keywords = [w for w in dict.fromkeys(words) if w not in STOP]
    return Understanding(intent=intent, negated=negated, keywords=keywords, entities=entities, urgent=urgent)

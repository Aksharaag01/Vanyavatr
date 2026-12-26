"""Heuristic English -> ISL-style gloss ordering for SHORT, SIMPLE sentences.

NOT a validated ISL grammar. Rules applied (all need review by ISL experts):
articles/copulas dropped; time words first; WH-word last; negation last;
non-manual markers attached for questions and negation. Spatial reference and
verb agreement are not modelled.
"""
from ..schemas import GlossPlan, NonManual, Understanding
from .understanding import WH, tokenize

# Words that carry no sign of their own in these simple patterns. Modals (can, must, will...)
# and tense words are deliberately NOT here: dropping them changes meaning.
DROP = {"a", "an", "the", "is", "are", "am", "be", "do", "does", "to", "please"}
TIME = {"today", "tomorrow", "yesterday", "now", "later", "morning", "evening", "night"}


def to_gloss(text: str, u: Understanding, lexicon: dict[str, str], max_words: int = 9) -> GlossPlan:
    words = tokenize(text)
    joined = " ".join(words).replace("thank you", "thank_you")
    words = joined.split()
    glosses: list[str] = []
    unsupported: list[str] = []
    time, body, wh, neg = [], [], [], []
    for w in words:
        if w in DROP:
            continue
        key = w.replace("_", " ")
        gloss = lexicon.get(key)
        if gloss is None:
            unsupported.append(key)
        elif key in TIME:
            time.append(gloss)
        elif key in WH:
            wh.append(gloss)
        elif key in {"not", "never"} or (key == "no" and len(words) > 1 and words[0] != "no"):
            neg.append(gloss)
        else:
            body.append(gloss)
    if len(words) > max_words:
        unsupported.append("(sentence too long for the prototype grammar)")
    glosses = time + body + neg + wh
    brows = {"question-yesno": "raised", "question-wh": "furrowed"}.get(u.intent, "neutral")
    return GlossPlan(glosses=glosses, unsupported=unsupported,
                     non_manual=NonManual(brows=brows, headshake=u.negated))

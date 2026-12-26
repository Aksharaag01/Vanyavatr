"""Caption translation. A missing translator is reported, never faked."""
from typing import Protocol
from ..schemas import Caption, Transcript


class Translator(Protocol):
    def translate(self, text: str, source: str, target: str) -> str | None: ...


class NoTranslator:
    def translate(self, text: str, source: str, target: str) -> str | None:
        return None


class ArgosTranslator:
    """Optional offline provider (pip install argostranslate + a language package). Untested here."""

    def translate(self, text: str, source: str, target: str) -> str | None:
        try:
            import argostranslate.translate as at
            out = at.translate(text, source, target)
        except Exception:
            return None
        return out if out and out != text else None


def caption_for(t: Transcript, target: str, translator: Translator) -> Caption:
    if target == t.language:
        return Caption(language=target, text=t.text)
    if target == "en" and t.english:
        return Caption(language="en", text=t.english)
    out = translator.translate(t.english or t.text, "en" if t.english else t.language, target)
    if out:
        return Caption(language=target, text=out)
    return Caption(language=t.language, text=t.text, available=False,
                   note=f"No '{target}' translator installed; showing the original.")

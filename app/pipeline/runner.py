import time
from ..schemas import PipelineResult, Transcript
from .gesture_planner import GestureLibrary
from .isl_grammar import to_gloss
from .translate import Translator, caption_for
from .understanding import understand
import re


class Pipeline:
    def __init__(self, library: GestureLibrary, translator: Translator):
        self.library, self.translator = library, translator

    def run(self, t: Transcript, uid: int, caption_language="en", validated_only=False,
            latency: dict[str, float] | None = None, demo_mode=False) -> list[PipelineResult]:
        """One result per sentence, so one unsupported sentence does not block its neighbours."""
        sentences = [s for s in re.split(r"(?<=[.!?।])\s+", t.text.strip()) if s]
        english = [s for s in re.split(r"(?<=[.!?।])\s+", (t.english or "").strip()) if s]
        if t.language == "en":
            english = sentences
        if len(english) != len(sentences):
            sentences, english = [t.text], [t.english or ""]
        out = []
        for i, (src, en) in enumerate(zip(sentences, english)):
            lat = dict(latency or {})
            one = t.model_copy(update={"text": src, "english": en or (src if t.language == "en" else None)})
            clock = time.perf_counter()

            def mark(name):
                nonlocal clock
                now = time.perf_counter()
                lat[name] = round((now - clock) * 1000, 2)
                clock = now

            caption = caption_for(one, caption_language, self.translator); mark("translate")
            basis = one.english or ""
            u = understand(basis); mark("understand")
            gloss = to_gloss(basis, u, self.library.lexicon); mark("grammar")
            if not basis:
                gloss.unsupported = ["(no English translation available)"]
            plan = self.library.plan(gloss, u, validated_only, demo_mode); mark("gesture_plan")
            out.append(PipelineResult(utterance_id=uid * 100 + i, transcript=one, caption=caption,
                                      understanding=u, plan=plan, latency_ms=lat))
        return out

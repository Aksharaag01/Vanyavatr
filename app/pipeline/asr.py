"""Speech recognition + language identification (faster-whisper, loaded lazily)."""
from typing import Protocol
import numpy as np
from ..schemas import Transcript


class Recognizer(Protocol):
    def transcribe(self, audio: np.ndarray, language: str | None, final: bool) -> Transcript | None: ...


class WhisperRecognizer:
    def __init__(self, model: str = "small", device: str = "cpu"):
        self.model_name, self.device, self._model = model, device, None

    def load(self):
        if self._model is None:
            from faster_whisper import WhisperModel
            self._model = WhisperModel(self.model_name, device=self.device,
                                       compute_type="int8" if self.device == "cpu" else "float16")
        return self._model

    def _run(self, audio, language, task):
        segments, info = self.load().transcribe(audio, language=language, task=task, beam_size=1,
                                                vad_filter=True, condition_on_previous_text=False)
        return " ".join(s.text.strip() for s in segments if s.no_speech_prob < 0.6).strip(), info

    def transcribe(self, audio, language, final):
        text, info = self._run(audio, language, "transcribe")
        if not text:
            return None
        lang = info.language
        english = text if lang == "en" else (self._run(audio, lang, "translate")[0] if final else None)
        return Transcript(text=text, language=lang, english=english,
                          language_probability=float(info.language_probability), final=final)

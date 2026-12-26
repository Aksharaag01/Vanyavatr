"""Turns a 16 kHz mono PCM stream into partial and final utterances using signal energy."""
from dataclasses import dataclass
import numpy as np

RATE = 16000


@dataclass
class Segment:
    audio: np.ndarray
    final: bool


class Segmenter:
    def __init__(self, threshold=0.008, silence_s=0.6, max_s=8.0, partial_s=1.5, min_voiced_s=0.3):
        self.threshold, self.silence_s, self.max_s = threshold, silence_s, max_s
        self.partial_s, self.min_voiced_s = partial_s, min_voiced_s
        self.reset()

    def reset(self):
        self.chunks, self.total, self.voiced, self.quiet, self.since_partial = [], 0.0, 0.0, 0.0, 0.0

    def push(self, pcm16: bytes) -> Segment | None:
        x = np.frombuffer(pcm16[: len(pcm16) // 2 * 2], dtype="<i2").astype(np.float32) / 32768.0
        if not x.size:
            return None
        dur = x.size / RATE
        loud = float(np.sqrt(np.mean(x * x))) >= self.threshold
        if not self.chunks and not loud:
            return None
        self.chunks.append(x)
        self.total += dur
        self.since_partial += dur
        self.voiced += dur if loud else 0
        self.quiet = 0 if loud else self.quiet + dur
        if self.quiet >= self.silence_s or self.total >= self.max_s:
            return self.flush()
        if self.since_partial >= self.partial_s and self.voiced >= self.min_voiced_s:
            self.since_partial = 0
            return Segment(np.concatenate(self.chunks), False)
        return None

    def flush(self) -> Segment | None:
        seg = Segment(np.concatenate(self.chunks), True) if self.chunks and self.voiced >= self.min_voiced_s else None
        self.reset()
        return seg

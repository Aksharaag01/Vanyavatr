"""Runtime configuration, read from environment variables only (no secrets in code)."""
import os
from dataclasses import dataclass, field


def _list(name: str) -> list[str]:
    return [x.strip() for x in os.getenv(name, "").split(",") if x.strip()]


@dataclass
class Config:
    whisper_model: str = field(default_factory=lambda: os.getenv("VAANY_WHISPER_MODEL", "small"))
    whisper_device: str = field(default_factory=lambda: os.getenv("VAANY_WHISPER_DEVICE", "cpu"))
    # Exact extension origins, e.g. chrome-extension://abcd... . Empty = any extension origin (dev only).
    allowed_origins: list[str] = field(default_factory=lambda: _list("VAANY_ALLOWED_ORIGINS"))

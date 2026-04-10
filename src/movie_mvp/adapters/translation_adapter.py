from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TranslationConfig:
    mode: str = "placeholder"


class TranslationAdapter:
    """Placeholder translator for offline MVP.

    TODO: Plug in Marian/NLLB/LLM local model.
    """

    def __init__(self, config: TranslationConfig | None = None) -> None:
        self.config = config or TranslationConfig()

    def paraphrase_to_korean(self, text: str) -> str:
        if not text.strip():
            return ""
        return f"[KO 의역] {text}"

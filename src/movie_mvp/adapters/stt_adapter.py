from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class STTResult:
    language: str
    segments: list[dict[str, Any]]


class BaseSTTAdapter:
    def transcribe(self, wav_path: Path, model_size: str = "small") -> STTResult:
        raise NotImplementedError


class FasterWhisperAdapter(BaseSTTAdapter):
    def transcribe(self, wav_path: Path, model_size: str = "small") -> STTResult:
        from faster_whisper import WhisperModel  # type: ignore

        model = WhisperModel(model_size, device="cpu", compute_type="int8")
        segments, info = model.transcribe(str(wav_path), language="en")
        out = []
        for i, seg in enumerate(segments):
            out.append(
                {
                    "id": i,
                    "start": float(seg.start),
                    "end": float(seg.end),
                    "text": seg.text.strip(),
                    "speaker": None,
                }
            )
        return STTResult(language=(info.language or "en"), segments=out)


class WhisperAdapter(BaseSTTAdapter):
    def transcribe(self, wav_path: Path, model_size: str = "small") -> STTResult:
        import whisper  # type: ignore

        model = whisper.load_model(model_size)
        res = model.transcribe(str(wav_path), language="en")
        out = []
        for i, seg in enumerate(res.get("segments", [])):
            out.append(
                {
                    "id": i,
                    "start": float(seg["start"]),
                    "end": float(seg["end"]),
                    "text": seg["text"].strip(),
                    "speaker": None,
                }
            )
        return STTResult(language=res.get("language", "en"), segments=out)


class STTService:
    def __init__(self) -> None:
        self._adapter = self._select_adapter()

    def _select_adapter(self) -> BaseSTTAdapter:
        try:
            import faster_whisper  # noqa: F401

            return FasterWhisperAdapter()
        except Exception:
            return WhisperAdapter()

    def transcribe(self, wav_path: Path, model_size: str = "small") -> STTResult:
        return self._adapter.transcribe(wav_path, model_size=model_size)

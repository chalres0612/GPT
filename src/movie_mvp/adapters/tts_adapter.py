from __future__ import annotations

import wave
from dataclasses import dataclass
from pathlib import Path


@dataclass
class TTSResult:
    audio_path: Path
    backend: str


class BaseTTSAdapter:
    def synthesize(self, text: str, out_path: Path) -> TTSResult:
        raise NotImplementedError


class MockKoreanTTSAdapter(BaseTTSAdapter):
    """Generates silent WAV placeholders for narration slots."""

    def synthesize(self, text: str, out_path: Path) -> TTSResult:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        framerate = 16000
        duration_sec = max(1, min(8, len(text) // 12 + 1))
        frames = b"\x00\x00" * framerate * duration_sec
        with wave.open(str(out_path), "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(framerate)
            wav_file.writeframes(frames)
        return TTSResult(audio_path=out_path, backend="mock_silence")


class TTSService:
    def __init__(self, mode: str = "mock") -> None:
        self.mode = mode
        self.adapter = MockKoreanTTSAdapter()

    def synthesize(self, text: str, out_path: Path) -> TTSResult:
        return self.adapter.synthesize(text, out_path)

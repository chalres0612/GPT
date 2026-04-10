from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class Settings:
    project_id: str = "default_project"
    ffmpeg_path: str = "ffmpeg"
    ffprobe_path: str = "ffprobe"
    reuse_outputs: bool = True
    stt_model_size: str = "small"
    preview_duration: int = 6
    max_scene_duration: float = 45.0
    subtitle_mode: str = "paraphrase"
    narration_style: str = "neutral documentary"
    tts_mode: str = "mock"

    def project_root(self) -> Path:
        return Path("data") / "projects" / self.project_id


DEFAULT_SETTINGS = Settings()

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from movie_mvp.utils.io_utils import ensure_dir


@dataclass
class ProjectPaths:
    root: Path

    @property
    def input_dir(self) -> Path:
        return ensure_dir(self.root / "input")

    @property
    def audio_dir(self) -> Path:
        return ensure_dir(self.root / "audio")

    @property
    def metadata_dir(self) -> Path:
        return ensure_dir(self.root / "metadata")

    @property
    def intermediate_dir(self) -> Path:
        return ensure_dir(self.root / "intermediate")

    @property
    def thumbnails_dir(self) -> Path:
        return ensure_dir(self.root / "thumbnails")

    @property
    def previews_dir(self) -> Path:
        return ensure_dir(self.root / "previews")

    @property
    def subtitles_dir(self) -> Path:
        return ensure_dir(self.root / "subtitles")

    @property
    def narration_audio_dir(self) -> Path:
        return ensure_dir(self.root / "narration_audio")

    @property
    def output_dir(self) -> Path:
        return ensure_dir(self.root / "output")

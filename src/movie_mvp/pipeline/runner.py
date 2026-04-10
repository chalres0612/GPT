from __future__ import annotations

import logging
from pathlib import Path
from typing import Callable

from movie_mvp.config import Settings
from movie_mvp.pipeline.project_paths import ProjectPaths
from movie_mvp.pipeline import steps


class PipelineRunner:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.paths = ProjectPaths(settings.project_root())
        self.logger = self._setup_logger()

    def _setup_logger(self) -> logging.Logger:
        logger = logging.getLogger(f"movie_mvp.{self.settings.project_id}")
        logger.setLevel(logging.INFO)
        if not logger.handlers:
            log_file = self.paths.metadata_dir / "run.log"
            handler = logging.FileHandler(log_file, encoding="utf-8")
            formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        return logger

    def run_step(self, name: str, video_path: Path) -> str:
        mapping: dict[str, Callable[[], object]] = {
            "extract_audio": lambda: steps.extract_audio(video_path, self.paths, self.settings),
            "stt": lambda: steps.run_stt(self.paths, self.settings),
            "detect_candidates": lambda: steps.detect_shots_and_candidates(video_path, self.paths, self.settings),
            "thumb_preview": lambda: steps.generate_thumbnails_and_previews(video_path, self.paths, self.settings),
            "summarize": lambda: steps.summarize_candidates(self.paths),
            "subtitles": lambda: steps.generate_subtitles(self.paths),
            "plan_narration": lambda: steps.plan_narration(self.paths, self.settings),
            "tts": lambda: steps.generate_tts(self.paths, self.settings),
            "render": lambda: steps.render_final(video_path, self.paths, self.settings),
        }
        if name not in mapping:
            raise ValueError(f"Unknown step: {name}")
        try:
            result = mapping[name]()
            self.logger.info("Step %s completed: %s", name, result)
            return f"✅ {name} completed"
        except Exception as exc:
            self.logger.exception("Step %s failed", name)
            return f"❌ {name} failed: {exc}"

    def run_remaining(self, video_path: Path) -> list[str]:
        outputs = []
        for step_name in [
            "extract_audio",
            "stt",
            "detect_candidates",
            "thumb_preview",
            "summarize",
            "subtitles",
            "plan_narration",
            "tts",
            "render",
        ]:
            outputs.append(self.run_step(step_name, video_path))
        return outputs

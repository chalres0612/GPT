from __future__ import annotations

import subprocess
from pathlib import Path


class FFmpegError(RuntimeError):
    """Raised when ffmpeg command fails."""


def run_ffmpeg(args: list[str], ffmpeg_path: str = "ffmpeg") -> subprocess.CompletedProcess[str]:
    cmd = [ffmpeg_path, "-y", *args]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise FFmpegError(
            f"ffmpeg failed with code {result.returncode}\n"
            f"stdout:\n{result.stdout}\n"
            f"stderr:\n{result.stderr}"
        )
    return result


def ffprobe_duration(input_video: Path, ffprobe_path: str = "ffprobe") -> float:
    cmd = [
        ffprobe_path,
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(input_video),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        return 0.0
    try:
        return float(result.stdout.strip())
    except ValueError:
        return 0.0

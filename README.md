# Modular Movie Processing MVP

Windows-first, local-first Streamlit MVP for modular movie processing.

## Features

- MP4 input ingestion
- FFmpeg-based audio extraction (`audio/raw_audio.wav`)
- English STT via `faster-whisper` fallback to `openai-whisper`
- Shot detection via PySceneDetect + candidate grouping
- Candidate thumbnail/preview generation
- Candidate metadata summarization (heuristic, deterministic fallback)
- Candidate review UI (keep/drop/hold) with persisted `selection_state.json`
- Korean subtitle generation (`transcript_ko.json`, `.srt`)
- Korean narration planning (`narration_script.json`)
- Pluggable TTS adapter (mock mode implemented)
- Render planning + ffmpeg concat output (`output/final_cut.mp4`)

## Project Layout

```text
data/projects/<project_id>/
  input/
  audio/
  metadata/
  intermediate/
  thumbnails/
  previews/
  subtitles/
  narration_audio/
  output/
```

## Requirements

- Python 3.10+
- FFmpeg and FFprobe installed and available in PATH (or set absolute paths in Streamlit sidebar)
- Optional model downloads:
  - faster-whisper model (auto-download on first run)
  - whisper model (fallback)

## Windows Setup

1. Install Python 3.10+.
2. Install FFmpeg:
   - Recommended: `choco install ffmpeg`
   - Or download from official FFmpeg builds and add `ffmpeg.exe` / `ffprobe.exe` to PATH.
3. Create and activate virtual env:
   - `python -m venv .venv`
   - `.venv\Scripts\activate`
4. Install dependencies:
   - `pip install -r requirements.txt`
5. Install package editable mode:
   - `pip install -e .`
6. Run app:
   - `streamlit run app.py`

## Notes

- Translation/TTS adapters are intentionally pluggable. Current implementation includes safe local placeholder behavior if no real backend is configured.
- Every major step writes intermediate JSON metadata for inspectability and reruns.
- Reuse behavior is controlled in UI (`Reuse existing outputs`).

## Known Limitations / TODO

- Speaker diarization metadata is reserved but not fully wired.
- Burn-in subtitle rendering path is not fully enabled; soft subtitle path is prepared.
- Mock TTS writes silent WAV placeholders until real Korean TTS backend is connected.

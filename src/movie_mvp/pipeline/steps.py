from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import srt
from scenedetect import ContentDetector, SceneManager, open_video

from movie_mvp.adapters.stt_adapter import STTService
from movie_mvp.adapters.translation_adapter import TranslationAdapter
from movie_mvp.adapters.tts_adapter import TTSService
from movie_mvp.config import Settings
from movie_mvp.pipeline.project_paths import ProjectPaths
from movie_mvp.utils.ffmpeg_utils import ffprobe_duration, run_ffmpeg
from movie_mvp.utils.io_utils import read_json, should_skip, write_json


def _metadata(status: str, details: dict) -> dict:
    return {
        "version": "1.0",
        "timestamp": datetime.utcnow().isoformat(),
        "status": status,
        "details": details,
    }


def extract_audio(video_path: Path, paths: ProjectPaths, settings: Settings) -> Path:
    out_wav = paths.audio_dir / "raw_audio.wav"
    meta_path = paths.metadata_dir / "audio_extract.json"
    if should_skip(out_wav, settings.reuse_outputs):
        return out_wav
    run_ffmpeg(["-i", str(video_path), "-vn", "-ac", "1", "-ar", "16000", str(out_wav)], settings.ffmpeg_path)
    write_json(meta_path, _metadata("ok", {"input": str(video_path), "output": str(out_wav)}))
    return out_wav


def run_stt(paths: ProjectPaths, settings: Settings) -> Path:
    wav_path = paths.audio_dir / "raw_audio.wav"
    out_json = paths.intermediate_dir / "transcript_en.json"
    meta_path = paths.metadata_dir / "stt.json"
    if should_skip(out_json, settings.reuse_outputs):
        return out_json
    stt = STTService()
    result = stt.transcribe(wav_path, settings.stt_model_size)
    write_json(out_json, {"version": "1.0", "language": result.language, "segments": result.segments})
    write_json(meta_path, _metadata("ok", {"model_size": settings.stt_model_size, "segments": len(result.segments)}))
    return out_json


def detect_shots_and_candidates(video_path: Path, paths: ProjectPaths, settings: Settings) -> tuple[Path, Path]:
    shots_path = paths.intermediate_dir / "shots.json"
    candidates_path = paths.intermediate_dir / "candidates.json"
    if should_skip(candidates_path, settings.reuse_outputs) and should_skip(shots_path, settings.reuse_outputs):
        return shots_path, candidates_path

    video = open_video(str(video_path))
    scene_manager = SceneManager()
    scene_manager.add_detector(ContentDetector())
    scene_manager.detect_scenes(video)
    scenes = scene_manager.get_scene_list()
    shots = []
    for i, (start, end) in enumerate(scenes):
        shots.append({"shot_id": i, "start_time": start.get_seconds(), "end_time": end.get_seconds()})
    write_json(shots_path, {"version": "1.0", "shots": shots})

    transcript = read_json(paths.intermediate_dir / "transcript_en.json", default={"segments": []})
    segs = transcript.get("segments", [])
    candidates = []
    current = []
    cid = 0
    for shot in shots:
        if not current:
            current.append(shot)
            continue
        duration = shot["end_time"] - current[0]["start_time"]
        if duration <= settings.max_scene_duration:
            current.append(shot)
        else:
            candidates.append(_candidate_from_shots(cid, current, segs))
            cid += 1
            current = [shot]
    if current:
        candidates.append(_candidate_from_shots(cid, current, segs))

    write_json(candidates_path, {"version": "1.0", "candidates": candidates})
    return shots_path, candidates_path


def _candidate_from_shots(candidate_id: int, shots: list[dict], segments: list[dict]) -> dict:
    start = shots[0]["start_time"]
    end = shots[-1]["end_time"]
    excerpt = " ".join(
        s.get("text", "")
        for s in segments
        if s.get("start", 0) < end and s.get("end", 0) > start
    )
    excerpt = excerpt[:260].strip()
    return {
        "candidate_id": candidate_id,
        "shot_ids": [s["shot_id"] for s in shots],
        "start_time": start,
        "end_time": end,
        "duration": max(0.0, end - start),
        "transcript_excerpt": excerpt,
        "thumbnail_path": "",
        "preview_path": "",
        "summary_short": "",
        "summary_dialogue": "",
        "emotion_tags": [],
        "function_tags": [],
        "importance_scores": {"story": 0.0, "dialogue": 0.0, "emotion": 0.0, "visual": 0.0},
    }


def generate_thumbnails_and_previews(video_path: Path, paths: ProjectPaths, settings: Settings) -> Path:
    candidates_path = paths.intermediate_dir / "candidates.json"
    data = read_json(candidates_path, default={"candidates": []})
    for c in data.get("candidates", []):
        cid = c["candidate_id"]
        mid = c["start_time"] + (c["duration"] / 2)
        thumb = paths.thumbnails_dir / f"cand_{cid:04d}.jpg"
        preview = paths.previews_dir / f"cand_{cid:04d}.mp4"
        if not thumb.exists() or not settings.reuse_outputs:
            run_ffmpeg(["-ss", str(mid), "-i", str(video_path), "-frames:v", "1", str(thumb)], settings.ffmpeg_path)
        if not preview.exists() or not settings.reuse_outputs:
            run_ffmpeg(
                ["-ss", str(c["start_time"]), "-i", str(video_path), "-t", str(settings.preview_duration), "-c", "copy", str(preview)],
                settings.ffmpeg_path,
            )
        c["thumbnail_path"] = str(thumb)
        c["preview_path"] = str(preview)
    write_json(candidates_path, data)
    return candidates_path


def summarize_candidates(paths: ProjectPaths) -> Path:
    candidates_path = paths.intermediate_dir / "candidates.json"
    data = read_json(candidates_path, default={"candidates": []})
    for c in data.get("candidates", []):
        excerpt = c.get("transcript_excerpt", "")
        c["summary_short"] = excerpt[:100] or "(No dialogue)"
        c["summary_dialogue"] = excerpt[:180]
        c["emotion_tags"] = ["neutral"] if excerpt else []
        c["function_tags"] = ["dialogue"] if excerpt else ["visual"]
        c["importance_scores"] = {
            "story": min(1.0, len(excerpt) / 180),
            "dialogue": min(1.0, len(excerpt) / 200),
            "emotion": 0.3 if excerpt else 0.1,
            "visual": 0.4,
        }
    write_json(candidates_path, data)
    return candidates_path


def generate_subtitles(paths: ProjectPaths) -> tuple[Path, Path]:
    transcript_path = paths.intermediate_dir / "transcript_en.json"
    ko_path = paths.intermediate_dir / "transcript_ko.json"
    srt_path = paths.subtitles_dir / "subtitles_ko.srt"
    tr = TranslationAdapter()
    en = read_json(transcript_path, default={"segments": []})
    ko_segments = []
    srt_items = []
    for i, seg in enumerate(en.get("segments", []), start=1):
        ko_text = tr.paraphrase_to_korean(seg.get("text", ""))
        ko_seg = {**seg, "text_ko": ko_text}
        ko_segments.append(ko_seg)
        srt_items.append(
            srt.Subtitle(index=i, start=timedelta(seconds=float(seg["start"])), end=timedelta(seconds=float(seg["end"])), content=ko_text)
        )
    write_json(ko_path, {"version": "1.0", "language": "ko", "segments": ko_segments})
    srt_path.parent.mkdir(parents=True, exist_ok=True)
    with srt_path.open("w", encoding="utf-8") as f:
        f.write(srt.compose(srt_items))
    return ko_path, srt_path


def plan_narration(paths: ProjectPaths, settings: Settings) -> Path:
    candidates = read_json(paths.intermediate_dir / "candidates.json", default={"candidates": []}).get("candidates", [])
    selection = read_json(paths.intermediate_dir / "selection_state.json", default={})
    kept = [c for c in candidates if selection.get(str(c["candidate_id"]), "hold") == "keep"]
    script = []
    for i in range(len(kept) - 1):
        gap = kept[i + 1]["start_time"] - kept[i]["end_time"]
        if gap > 2.5:
            script.append(
                {
                    "insertion_id": len(script),
                    "insertion_time": kept[i]["end_time"] + min(1.0, gap / 2),
                    "insertion_range": [kept[i]["end_time"], kept[i + 1]["start_time"]],
                    "reason": "time_gap",
                    "style": settings.narration_style,
                    "korean_text": "[나레이션] 다음 장면으로 넘어갑니다.",
                    "source_context": [kept[i]["candidate_id"], kept[i + 1]["candidate_id"]],
                }
            )
    out = paths.intermediate_dir / "narration_script.json"
    write_json(out, {"version": "1.0", "narration": script})
    return out


def generate_tts(paths: ProjectPaths, settings: Settings) -> Path:
    script = read_json(paths.intermediate_dir / "narration_script.json", default={"narration": []})
    service = TTSService(mode=settings.tts_mode)
    items = []
    for item in script.get("narration", []):
        out_wav = paths.narration_audio_dir / f"narr_{item['insertion_id']:04d}.wav"
        res = service.synthesize(item.get("korean_text", ""), out_wav)
        items.append({"insertion_id": item["insertion_id"], "audio_path": str(res.audio_path), "backend": res.backend})
    meta = paths.metadata_dir / "tts.json"
    write_json(meta, {"version": "1.0", "mode": settings.tts_mode, "items": items})
    return meta


def render_final(video_path: Path, paths: ProjectPaths, settings: Settings) -> Path:
    candidates = read_json(paths.intermediate_dir / "candidates.json", default={"candidates": []}).get("candidates", [])
    selection = read_json(paths.intermediate_dir / "selection_state.json", default={})
    keep = [c for c in candidates if selection.get(str(c["candidate_id"]), "hold") == "keep"]
    if not keep:
        raise RuntimeError("No kept candidates to render.")
    clips = []
    for c in keep:
        clip = paths.output_dir / f"clip_{c['candidate_id']:04d}.mp4"
        run_ffmpeg(["-ss", str(c["start_time"]), "-i", str(video_path), "-t", str(c["duration"]), "-c", "copy", str(clip)], settings.ffmpeg_path)
        clips.append(clip)
    concat_list = paths.output_dir / "concat_list.txt"
    concat_list.write_text("\n".join([f"file '{c.as_posix()}'" for c in clips]), encoding="utf-8")
    final_mp4 = paths.output_dir / "final_cut.mp4"
    subtitle_file = paths.subtitles_dir / "subtitles_ko.srt"
    run_ffmpeg(["-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(final_mp4)], settings.ffmpeg_path)
    plan = {
        "version": "1.0",
        "video_duration": ffprobe_duration(video_path, settings.ffprobe_path),
        "kept_candidates": [c["candidate_id"] for c in keep],
        "clips": [str(c) for c in clips],
        "subtitle_path": str(subtitle_file) if subtitle_file.exists() else None,
        "final_output": str(final_mp4),
        "note": "Soft subtitle path prepared. Burn-in can be added via dedicated ffmpeg filter path.",
    }
    plan_path = paths.intermediate_dir / "render_plan.json"
    write_json(plan_path, plan)
    return final_mp4

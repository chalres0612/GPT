from __future__ import annotations

import json
from pathlib import Path
from typing import Any

try:
    from PIL import Image, ImageDraw
except ModuleNotFoundError:  # pragma: no cover - optional dependency fallback
    Image = None
    ImageDraw = None


SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_data"
THUMB_DIR = SAMPLE_DIR / "thumbnails"


def _write_json_if_missing(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _safe_load_json(path: Path, fallback: Any) -> Any:
    if not path.exists():
        return fallback
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError, ValueError):
        return fallback


def _create_placeholder_thumbnail(path: Path, label: str) -> None:
    if Image is None or ImageDraw is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return

    img = Image.new("RGB", (512, 288), color=(34, 44, 64))
    draw = ImageDraw.Draw(img)
    draw.rectangle((20, 20, 492, 268), outline=(92, 192, 255), width=4)
    draw.text((35, 120), label, fill=(225, 238, 255))
    img.save(path)


def _default_candidates() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for idx in range(1, 11):
        thumb_path = THUMB_DIR / f"cand_{idx:02d}.png"
        _create_placeholder_thumbnail(thumb_path, f"Candidate {idx:02d}")
        start = (idx - 1) * 26
        end = start + 18 + (idx % 4)
        rows.append(
            {
                "candidate_id": f"CAND-{idx:02d}",
                "start_time": f"00:{start//60:02d}:{start%60:02d}",
                "end_time": f"00:{end//60:02d}:{end%60:02d}",
                "duration": end - start,
                "thumbnail_path": str(thumb_path.relative_to(SAMPLE_DIR.parent)),
                "summary_short": f"핵심 장면 {idx}: 주요 이벤트 요약과 시각 포인트.",
                "summary_dialogue": f"대사 요약 {idx}: 발표자와 인터뷰이의 핵심 멘트.",
                "emotion_tags": ["긴장", "집중"] if idx % 2 else ["환호", "몰입"],
                "function_tags": ["hook", "context"] if idx % 3 else ["highlight", "transition"],
                "importance_scores": {
                    "story": round(0.45 + idx * 0.04, 2),
                    "dialogue": round(0.40 + (idx % 5) * 0.1, 2),
                    "emotion": round(0.35 + (idx % 4) * 0.12, 2),
                    "visual": round(0.50 + (idx % 3) * 0.11, 2),
                },
                "story": round(0.45 + idx * 0.04, 2),
                "dialogue": round(0.40 + (idx % 5) * 0.1, 2),
                "emotion": round(0.35 + (idx % 4) * 0.12, 2),
                "visual": round(0.50 + (idx % 3) * 0.11, 2),
            }
        )
    return rows


def _default_selection(candidates: list[dict[str, Any]]) -> list[dict[str, str]]:
    choices = ["keep", "hold", "drop"]
    return [
        {"candidate_id": row["candidate_id"], "decision": choices[(i + 1) % len(choices)]}
        for i, row in enumerate(candidates)
    ]


def _default_transcript() -> dict[str, Any]:
    return {
        "subtitle_blocks": [
            {
                "block_id": "SUB-01",
                "range": "00:00:08 - 00:00:16",
                "lines": ["오늘 영상의 핵심은 현장감입니다.", "중요 장면을 압축해 전달합니다."],
            },
            {
                "block_id": "SUB-02",
                "range": "00:00:30 - 00:00:40",
                "lines": ["인터뷰 포인트를 자막으로 강조합니다.", "맥락 설명은 간결하게 유지합니다."],
            },
        ]
    }


def _default_narration() -> dict[str, Any]:
    return {
        "insertions": [
            {
                "insertion_id": "NAR-01",
                "after_candidate_id": "CAND-03",
                "reason": "맥락 연결",
                "style": "connective",
                "korean_text": "이 장면 이후 상황이 급변하며 관객의 집중이 높아집니다.",
            },
            {
                "insertion_id": "NAR-02",
                "after_candidate_id": "CAND-07",
                "reason": "핵심 해설",
                "style": "explanatory",
                "korean_text": "여기서 제시된 수치가 이번 프로젝트의 성과를 보여줍니다.",
            },
        ]
    }


def _default_render_plan() -> dict[str, Any]:
    return {
        "timeline": [
            {"order": 1, "type": "segment", "candidate_id": "CAND-01"},
            {"order": 2, "type": "segment", "candidate_id": "CAND-03"},
            {"order": 3, "type": "narration", "insertion_id": "NAR-01"},
            {"order": 4, "type": "segment", "candidate_id": "CAND-05"},
        ]
    }


def ensure_mock_data() -> None:
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)

    candidates = _default_candidates()
    _write_json_if_missing(SAMPLE_DIR / "candidates.json", candidates)
    _write_json_if_missing(SAMPLE_DIR / "selection_state.json", _default_selection(candidates))
    _write_json_if_missing(SAMPLE_DIR / "transcript_ko.json", _default_transcript())
    _write_json_if_missing(SAMPLE_DIR / "narration_script.json", _default_narration())
    _write_json_if_missing(SAMPLE_DIR / "render_plan.json", _default_render_plan())


def load_mock_payload() -> dict[str, Any]:
    ensure_mock_data()

    candidates = _safe_load_json(SAMPLE_DIR / "candidates.json", _default_candidates())
    if not isinstance(candidates, list):
        candidates = _default_candidates()

    selection_state = _safe_load_json(
        SAMPLE_DIR / "selection_state.json", _default_selection(candidates)
    )
    if not isinstance(selection_state, list):
        selection_state = _default_selection(candidates)

    transcript = _safe_load_json(SAMPLE_DIR / "transcript_ko.json", _default_transcript())
    narration = _safe_load_json(SAMPLE_DIR / "narration_script.json", _default_narration())
    render_plan = _safe_load_json(SAMPLE_DIR / "render_plan.json", _default_render_plan())

    return {
        "candidates": candidates,
        "selection_state": selection_state,
        "transcript": transcript,
        "narration": narration,
        "render_plan": render_plan,
        "sample_dir": SAMPLE_DIR,
    }

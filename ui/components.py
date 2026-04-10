from __future__ import annotations

from pathlib import Path
from typing import Any

import streamlit as st


STATUS_COLOR = {
    "keep": "#dcfce7",
    "hold": "#f3f4f6",
    "drop": "#e5e7eb",
}


def inject_css() -> None:
    st.markdown(
        """
        <style>
        .block-container {padding-top: 1rem; padding-bottom: 1.5rem; max-width: 100%;}
        .panel-card {padding: 1rem; border: 1px solid #d1d5db; border-radius: 14px; background: #ffffff; margin-bottom: 0.8rem;}
        .candidate-card {padding: 0.9rem; border-radius: 14px; border: 1px solid #cbd5e1; margin-bottom: 1rem;}
        .meta-chip {display: inline-block; font-size: 0.8rem; background: #f1f5f9; border-radius: 8px; padding: 0.2rem 0.45rem; margin-right: 0.25rem; margin-bottom: 0.2rem;}
        .small-muted {font-size: 0.82rem; color: #64748b;}
        button[kind="secondary"] {min-height: 44px;}
        button[kind="primary"] {min-height: 46px;}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_summary_metrics(candidates: list[dict[str, Any]], state_map: dict[str, str]) -> None:
    counts = {"keep": 0, "hold": 0, "drop": 0}
    duration_total = 0
    for cand in candidates:
        cid = cand.get("candidate_id")
        decision = state_map.get(cid, "hold")
        counts[decision] += 1
        if decision == "keep":
            duration_total += int(cand.get("duration", 0) or 0)

    cols = st.columns(4)
    cols[0].metric("Keep", counts["keep"])
    cols[1].metric("Hold", counts["hold"])
    cols[2].metric("Drop", counts["drop"])
    cols[3].metric("Selected Duration (sec)", duration_total)


def _preview_image(path_str: str | None) -> str | Path:
    if not path_str:
        return "https://placehold.co/512x288?text=Preview"
    p = Path(path_str)
    return p if p.exists() else "https://placehold.co/512x288?text=No+Image"


def render_candidate_card(
    cand: dict[str, Any],
    state_map: dict[str, str],
    show_dialogue: bool,
    show_scores: bool,
) -> str | None:
    cid = cand.get("candidate_id", "unknown")
    decision = state_map.get(cid, "hold")
    bg = STATUS_COLOR.get(decision, "#f8fafc")

    st.markdown(
        f"<div class='candidate-card' style='background:{bg};'>",
        unsafe_allow_html=True,
    )
    st.image(_preview_image(cand.get("thumbnail_path")), use_container_width=True)
    st.markdown(f"**{cid}** · `{cand.get('start_time')} - {cand.get('end_time')}`")
    st.write(cand.get("summary_short", "요약 없음"))

    if show_dialogue and cand.get("summary_dialogue"):
        st.caption(f"대사 요약: {cand['summary_dialogue']}")

    tags = (cand.get("emotion_tags", []) or []) + (cand.get("function_tags", []) or [])
    st.markdown("".join([f"<span class='meta-chip'>{tag}</span>" for tag in tags]), unsafe_allow_html=True)

    if show_scores:
        score = cand.get("importance_scores", {}) or {}
        st.markdown(
            f"<div class='small-muted'>Story {score.get('story', 0)} · Dialogue {score.get('dialogue', 0)} · Emotion {score.get('emotion', 0)} · Visual {score.get('visual', 0)}</div>",
            unsafe_allow_html=True,
        )

    st.caption("Preview placeholder: 향후 영상 클립/오디오 프리뷰 연결")
    b1, b2, b3 = st.columns(3)
    chosen = None
    if b1.button("Keep", key=f"keep-{cid}", use_container_width=True):
        chosen = "keep"
    if b2.button("Hold", key=f"hold-{cid}", use_container_width=True):
        chosen = "hold"
    if b3.button("Drop", key=f"drop-{cid}", use_container_width=True):
        chosen = "drop"

    st.markdown("</div>", unsafe_allow_html=True)
    return chosen


def render_subtitle_preview(transcript: dict[str, Any]) -> None:
    st.markdown("### Korean Subtitle Preview")
    for block in transcript.get("subtitle_blocks", [])[:6]:
        st.markdown("<div class='panel-card'>", unsafe_allow_html=True)
        st.markdown(f"**{block.get('block_id', '-') }** · {block.get('range', '-')}")
        for line in block.get("lines", []):
            st.write(f"- {line}")
        st.markdown("</div>", unsafe_allow_html=True)


def render_narration_preview(narration: dict[str, Any]) -> None:
    st.markdown("### Narration Preview")
    for row in narration.get("insertions", [])[:8]:
        st.markdown("<div class='panel-card'>", unsafe_allow_html=True)
        st.markdown(f"**{row.get('insertion_id', '-') }** · after `{row.get('after_candidate_id', '-')}`")
        st.caption(f"사유: {row.get('reason', '-') } · 스타일: {row.get('style', '-')}")
        st.write(row.get("korean_text", ""))
        st.markdown("</div>", unsafe_allow_html=True)


def render_outline(
    candidates: list[dict[str, Any]],
    state_map: dict[str, str],
    narration: dict[str, Any],
) -> None:
    st.markdown("### Final Edit Outline")
    kept = [c for c in candidates if state_map.get(c.get("candidate_id"), "hold") == "keep"]
    nar_map = {n.get("after_candidate_id"): n for n in narration.get("insertions", [])}

    if not kept:
        st.info("Keep된 세그먼트가 아직 없습니다.")
        return

    for i, seg in enumerate(kept, start=1):
        cid = seg.get("candidate_id")
        st.markdown(
            f"{i}. **{cid}** ({seg.get('start_time')} - {seg.get('end_time')}) — {seg.get('summary_short')}"
        )
        if cid in nar_map:
            n = nar_map[cid]
            st.caption(f"↳ Narration `{n.get('insertion_id')}`: {n.get('korean_text')}")

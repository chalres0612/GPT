from __future__ import annotations

from pathlib import Path

import streamlit as st

from data.mock_loader import load_mock_payload
from data.state_manager import (
    apply_mock_auto_selection,
    load_state,
    normalize_state,
    save_state,
)
from ui.components import (
    inject_css,
    render_candidate_card,
    render_narration_preview,
    render_outline,
    render_subtitle_preview,
    render_summary_metrics,
)


st.set_page_config(page_title="Workstation Review UI", page_icon="🎬", layout="wide")
inject_css()
st.title("🎬 Candidate Review Workstation (Mock UI)")

payload = load_mock_payload()
candidates = payload["candidates"]
selection_rows = payload["selection_state"]
transcript = payload["transcript"]
narration = payload["narration"]
sample_dir = Path(payload["sample_dir"])
selection_file = sample_dir / "selection_state.json"

if "selection_map" not in st.session_state:
    st.session_state.selection_map = normalize_state(candidates, selection_rows)

if "status_filter" not in st.session_state:
    st.session_state.status_filter = "all"

left, center, right = st.columns([1.0, 1.45, 1.15], gap="large")

with left:
    st.markdown("### Project & Controls")
    st.selectbox("Project", ["Demo Project A", "Demo Project B"], index=0)

    with st.expander("Visible Metadata", expanded=True):
        show_range = st.toggle("show time range", value=True)
        show_short = st.toggle("show short summary", value=True)
        show_dialogue = st.toggle("show dialogue summary", value=True)
        show_emotion_tags = st.toggle("show emotion tags", value=True)
        show_function_tags = st.toggle("show function tags", value=True)
        show_scores = st.toggle("show scores", value=True)

    st.markdown("#### Structure Mode")
    structure_mode = st.radio("", ["story", "highlight", "hybrid"], horizontal=True)
    st.markdown("#### Narration Mode")
    narration_mode = st.radio("", ["connective", "explanatory", "minimal"], horizontal=True)

    st.markdown("#### Candidate / Sort / Tag Filter")
    candidate_count = st.select_slider("candidate count", options=[6, 8, 10, 12], value=10)
    sorting = st.selectbox("sorting", ["time", "importance", "emotion", "function"])
    tag_filter = st.multiselect("filter by tag", ["hook", "context", "highlight", "transition", "긴장", "환호", "몰입", "집중"])

    st.markdown("#### Workflow Steps")
    if st.button("load mock project", use_container_width=True):
        st.session_state.selection_map = normalize_state(candidates, selection_rows)
        st.success("Mock project loaded")

    if st.button("save current selection", use_container_width=True):
        try:
            save_state(selection_file, st.session_state.selection_map)
            st.success("selection_state.json 저장 완료")
        except OSError:
            st.warning("선택 상태 저장에 실패했습니다.")

    if st.button("reset selection", use_container_width=True):
        st.session_state.selection_map = {
            row.get("candidate_id"): "hold"
            for row in candidates
            if row.get("candidate_id")
        }
        st.info("모든 결정을 hold로 초기화했습니다.")

    if st.button("export review snapshot", use_container_width=True):
        st.info("다음 단계에서 export 형식(JSON/CSV) 연결 예정")

    if st.button("reload selection from file", use_container_width=True):
        st.session_state.selection_map = load_state(selection_file, st.session_state.selection_map)
        st.success("selection_state.json에서 불러왔습니다.")

with center:
    st.markdown("### Candidate Review")
    render_summary_metrics(candidates, st.session_state.selection_map)

    f1, f2, f3 = st.columns([1.2, 1, 1])
    status_filter = f1.selectbox("show only", ["all", "keep", "hold", "drop"])
    if f2.button("apply mock auto-selection", use_container_width=True):
        st.session_state.selection_map = apply_mock_auto_selection(candidates)
        st.toast("Mock auto-selection applied")
    if f3.button("clear all decisions", use_container_width=True):
        st.session_state.selection_map = {
            c.get("candidate_id"): "hold" for c in candidates if c.get("candidate_id")
        }

    rows = list(candidates)
    if sorting == "importance":
        rows.sort(key=lambda c: c.get("importance_scores", {}).get("story", 0), reverse=True)
    elif sorting == "emotion":
        rows.sort(key=lambda c: c.get("importance_scores", {}).get("emotion", 0), reverse=True)
    elif sorting == "function":
        rows.sort(key=lambda c: ",".join(c.get("function_tags", [])))

    rows = rows[:candidate_count]

    filtered: list[dict] = []
    for cand in rows:
        cid = cand.get("candidate_id")
        decision = st.session_state.selection_map.get(cid, "hold")

        if status_filter != "all" and decision != status_filter:
            continue

        if tag_filter:
            tags = set(cand.get("emotion_tags", []) + cand.get("function_tags", []))
            if tags.isdisjoint(tag_filter):
                continue

        view_cand = dict(cand)
        if not show_emotion_tags:
            view_cand["emotion_tags"] = []
        if not show_function_tags:
            view_cand["function_tags"] = []
        if not show_short:
            view_cand["summary_short"] = "(hidden)"
        if not show_range:
            view_cand["start_time"] = "--:--:--"
            view_cand["end_time"] = "--:--:--"

        filtered.append(view_cand)

    if not filtered:
        st.warning("필터 조건에 해당하는 후보가 없습니다.")

    for cand in filtered:
        changed = render_candidate_card(
            cand,
            st.session_state.selection_map,
            show_dialogue=show_dialogue,
            show_scores=show_scores,
        )
        if changed:
            st.session_state.selection_map[cand.get("candidate_id")] = changed
            st.rerun()

with right:
    st.markdown("### Review Detail")
    render_subtitle_preview(transcript)
    render_narration_preview(narration)
    render_outline(candidates, st.session_state.selection_map, narration)

st.caption(
    f"Current modes → structure: {structure_mode}, narration: {narration_mode}. "
    "Future pipeline files: candidates.json / selection_state.json / transcript_ko.json / narration_script.json / render_plan.json"
)

from __future__ import annotations

from pathlib import Path

import streamlit as st

from movie_mvp.config import Settings
from movie_mvp.pipeline.runner import PipelineRunner
from movie_mvp.utils.io_utils import read_json, write_json

st.set_page_config(layout="wide", page_title="Movie Processing MVP")
st.title("🎬 Modular Movie Processing MVP")

with st.sidebar:
    st.header("Settings")
    project_id = st.text_input("Project ID", value="demo_project")
    ffmpeg_path = st.text_input("ffmpeg path", value="ffmpeg")
    ffprobe_path = st.text_input("ffprobe path", value="ffprobe")
    reuse_outputs = st.checkbox("Reuse existing outputs", value=True)
    stt_model_size = st.selectbox("STT model size", ["small", "medium", "large-v3"], index=0)
    preview_duration = st.slider("Preview duration (sec)", 3, 10, 6)
    narration_style = st.text_input("Narration style", value="neutral documentary")
    subtitle_mode = st.selectbox("Subtitle mode", ["paraphrase", "literal"], index=0)

settings = Settings(
    project_id=project_id,
    ffmpeg_path=ffmpeg_path,
    ffprobe_path=ffprobe_path,
    reuse_outputs=reuse_outputs,
    stt_model_size=stt_model_size,
    preview_duration=preview_duration,
    narration_style=narration_style,
    subtitle_mode=subtitle_mode,
)
runner = PipelineRunner(settings)
paths = runner.paths

video_file = st.file_uploader("Upload English MP4", type=["mp4"])
video_path: Path | None = None
if video_file:
    input_path = paths.input_dir / video_file.name
    if not input_path.exists() or not reuse_outputs:
        input_path.write_bytes(video_file.getbuffer())
    video_path = input_path
    st.success(f"Loaded: {input_path}")

if video_path:
    st.subheader("Step Execution")
    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        if st.button("Extract Audio"):
            st.info(runner.run_step("extract_audio", video_path))
        if st.button("Run STT"):
            st.info(runner.run_step("stt", video_path))
    with col2:
        if st.button("Detect Shots/Candidates"):
            st.info(runner.run_step("detect_candidates", video_path))
        if st.button("Thumb/Preview"):
            st.info(runner.run_step("thumb_preview", video_path))
    with col3:
        if st.button("Summarize"):
            st.info(runner.run_step("summarize", video_path))
        if st.button("Subtitles"):
            st.info(runner.run_step("subtitles", video_path))
    with col4:
        if st.button("Plan Narration"):
            st.info(runner.run_step("plan_narration", video_path))
        if st.button("Generate TTS"):
            st.info(runner.run_step("tts", video_path))
    with col5:
        if st.button("Render Final"):
            st.info(runner.run_step("render", video_path))
        if st.button("Run All Remaining"):
            for msg in runner.run_remaining(video_path):
                st.write(msg)

    st.subheader("Candidate Review")
    candidates_data = read_json(paths.intermediate_dir / "candidates.json", default={"candidates": []})
    candidates = candidates_data.get("candidates", [])
    state_path = paths.intermediate_dir / "selection_state.json"
    selection = read_json(state_path, default={})

    filter_choice = st.selectbox("Filter", ["all", "keep", "drop", "hold"], index=0)
    sort_choice = st.selectbox("Sort", ["time_asc", "duration_desc"], index=0)
    show_dialogue = st.checkbox("Show dialogue summary", value=True)
    show_scores = st.checkbox("Show importance scores", value=True)

    if sort_choice == "duration_desc":
        candidates.sort(key=lambda x: x.get("duration", 0), reverse=True)
    else:
        candidates.sort(key=lambda x: x.get("start_time", 0))

    counts = {"keep": 0, "drop": 0, "hold": 0}
    for value in selection.values():
        if value in counts:
            counts[value] += 1
    st.write(f"Selected counts → keep: {counts['keep']} / drop: {counts['drop']} / hold: {counts['hold']}")

    for c in candidates:
        cid = str(c["candidate_id"])
        current = selection.get(cid, "hold")
        counts[current] = counts.get(current, 0)
        if filter_choice != "all" and current != filter_choice:
            continue
        with st.container(border=True):
            c1, c2 = st.columns([1, 2])
            with c1:
                thumb = c.get("thumbnail_path")
                if thumb and Path(thumb).exists():
                    st.image(thumb)
                prev = c.get("preview_path")
                if prev and Path(prev).exists():
                    st.video(prev)
            with c2:
                st.markdown(f"### Candidate #{cid}")
                st.write(f"Time: {c['start_time']:.2f} ~ {c['end_time']:.2f} ({c['duration']:.2f}s)")
                st.write(f"Summary: {c.get('summary_short', '')}")
                if show_dialogue:
                    st.write(f"Dialogue: {c.get('summary_dialogue', '')}")
                st.write(f"Tags: {c.get('emotion_tags', [])} / {c.get('function_tags', [])}")
                if show_scores:
                    st.json(c.get("importance_scores", {}))
                b1, b2, b3 = st.columns(3)
                if b1.button("Keep", key=f"keep_{cid}"):
                    selection[cid] = "keep"
                if b2.button("Drop", key=f"drop_{cid}"):
                    selection[cid] = "drop"
                if b3.button("Hold", key=f"hold_{cid}"):
                    selection[cid] = "hold"

    write_json(state_path, selection)

    st.subheader("Inspection")
    t1, t2, t3, t4, t5 = st.tabs(["Transcript", "Candidates", "Selection", "Narration", "Render Plan"])
    with t1:
        st.json(read_json(paths.intermediate_dir / "transcript_en.json", default={}))
    with t2:
        st.json(candidates_data)
    with t3:
        st.json(selection)
    with t4:
        st.json(read_json(paths.intermediate_dir / "narration_script.json", default={}))
    with t5:
        st.json(read_json(paths.intermediate_dir / "render_plan.json", default={}))

    st.subheader("Subtitle Preview")
    st.text(read_json(paths.intermediate_dir / "transcript_ko.json", default={}))
else:
    st.info("Upload an MP4 file to start.")

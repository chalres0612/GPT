from __future__ import annotations

import json
from pathlib import Path
from typing import Any


VALID_DECISIONS = {"keep", "hold", "drop"}


def normalize_state(
    candidates: list[dict[str, Any]], selection_rows: list[dict[str, str]]
) -> dict[str, str]:
    state_map = {
        row.get("candidate_id", ""): row.get("decision", "hold")
        for row in selection_rows
        if isinstance(row, dict)
    }
    normalized: dict[str, str] = {}
    for cand in candidates:
        cid = cand.get("candidate_id")
        if not cid:
            continue
        decision = state_map.get(cid, "hold")
        normalized[cid] = decision if decision in VALID_DECISIONS else "hold"
    return normalized


def serialize_state(state_map: dict[str, str]) -> list[dict[str, str]]:
    return [
        {"candidate_id": cid, "decision": decision}
        for cid, decision in state_map.items()
        if decision in VALID_DECISIONS
    ]


def save_state(path: Path, state_map: dict[str, str]) -> None:
    path.write_text(
        json.dumps(serialize_state(state_map), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def load_state(path: Path, fallback: dict[str, str]) -> dict[str, str]:
    if not path.exists():
        return fallback
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError, ValueError):
        return fallback

    if not isinstance(rows, list):
        return fallback

    state = dict(fallback)
    for row in rows:
        if not isinstance(row, dict):
            continue
        cid = row.get("candidate_id")
        decision = row.get("decision")
        if cid in state and decision in VALID_DECISIONS:
            state[cid] = decision
    return state


def apply_mock_auto_selection(candidates: list[dict[str, Any]]) -> dict[str, str]:
    sorted_rows = sorted(
        candidates,
        key=lambda c: (
            c.get("importance_scores", {}).get("story", 0)
            + c.get("importance_scores", {}).get("emotion", 0)
            + c.get("importance_scores", {}).get("visual", 0)
        ),
        reverse=True,
    )

    result: dict[str, str] = {}
    keep_cut = max(1, len(sorted_rows) // 3)
    hold_cut = max(2, (len(sorted_rows) * 2) // 3)

    for idx, cand in enumerate(sorted_rows):
        cid = cand.get("candidate_id")
        if not cid:
            continue
        if idx < keep_cut:
            result[cid] = "keep"
        elif idx < hold_cut:
            result[cid] = "hold"
        else:
            result[cid] = "drop"
    return result

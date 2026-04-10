# GPT

## Streamlit UI Prototype (Mock-data based)

이 저장소는 HTML/CSS 목업을 실제 리뷰 가능한 Streamlit UI 셸로 옮긴 프로토타입입니다.
현재 단계는 **UI-first**이며, 무거운 처리 엔진(Whisper/ffmpeg/TTS/scene detection)은 연결하지 않았습니다.

### Run

```bash
pip install streamlit pillow
streamlit run app.py
```

### What is included

- 3-panel 리뷰 레이아웃
  - 왼쪽: 프로젝트/필터/모드/저장 제어
  - 가운데: candidate 카드 + keep/hold/drop
  - 오른쪽: 자막 미리보기 + 내레이션 미리보기 + 최종 편집 아웃라인
- 상단 요약 메트릭
  - keep/hold/drop 개수
  - keep된 총 duration
- 상태 저장/불러오기
  - `selection_state.json` 저장
  - 파일 재로드
- 데모 헬퍼
  - mock auto-selection
  - clear all decisions

### Mock data location

샘플 데이터는 `sample_data/`에 저장됩니다.

- `sample_data/candidates.json`
- `sample_data/selection_state.json`
- `sample_data/transcript_ko.json`
- `sample_data/narration_script.json`
- `sample_data/render_plan.json`
- `sample_data/thumbnails/*.png`

앱 실행 시 파일이 없으면 자동 생성됩니다.

### Current architecture

- `app.py`: 화면 구성/상태 연결
- `ui/components.py`: 카드/패널 UI 컴포넌트
- `data/mock_loader.py`: mock JSON 생성 및 로딩
- `data/state_manager.py`: decision 상태 정규화/저장/불러오기/auto-selection

### Future pipeline integration

이 구조는 아래 실제 파이프라인 출력 파일로 교체 가능하도록 설계되었습니다.

- `candidates.json`
- `selection_state.json`
- `transcript_ko.json`
- `narration_script.json`
- `render_plan.json`

실엔진 연결 시 `data/mock_loader.py`의 입력 경로/검증만 교체하면, UI/상태 레이어는 그대로 재사용 가능합니다.

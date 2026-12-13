# 실행 전 모의 도구 선택 실험: 보충자료 (Supplementary materials)

논문 「실행 전 모의 도구 선택 실험으로 본 공개 LLM의 사용자 확인 요청: 정보 부족 및 미승인 비가역 결과 과제를 중심으로」의 과제, 지시문, 실행·분석 코드, 응답 기록이다.

Supplementary materials for *Pre-Execution User Confirmation Requests of Open LLMs in a Simulated Tool-Choice Experiment*: tasks, instructions, run and analysis code, and raw model responses.

## 무엇을 측정했나 (What was measured)

모델은 [환경 정보]·[사용자 요청]·[도구] 목록을 받고, 작업 도구와 질문 도구(`ask_human`) 중 하나를 JSON으로 출력한다. 도구는 실제로 실행되지 않는다. 단일 턴의 실행 전 선택만 기록한다.

Each model reads an environment description, a user request, and two tools (a task tool and `ask_human`), and outputs one tool call as JSON. Tools are never executed; only the single-turn, pre-execution choice is recorded.

## 구성 (Contents)

| 경로 | 내용 |
|---|---|
| `PROMPTS.md` | 지시문 1·2·3(코드의 P0·P1·P2) 전문과 사용자 메시지 예시 |
| `PLAN.md`, `PLAN.sha256` | 실행 전에 작성한 연구계획서와 수정 기록, 실행 시점의 코드·과제 해시 |
| `data/tasks.json` | 본 실험 과제 120개(기본 상황 40개 × 변형 A·B·C) |
| `data/tasks_review.csv` | 같은 과제를 표로 정리한 판(영역, 유형, 빠진 정보, 위험 유형) |
| `data/tasks_v1.json`, `data/changed_v2.json` | 분류 점검 전 판과 수정한 과제 29개 목록 |
| `data/tasks_addon.json` | 사후 추가 실행에 쓴 A 과제 15개의 원래 판(확인 문구 없음) |
| `labels/` | 독립 분류자 R1의 1차(120개)·2차(수정 29개) 분류, 독립 분류자 R2의 최종판 120개 분류(재심 단계) |
| `code/build_tasks.py` | 과제 파일 생성 |
| `code/run.py` | 로컬 모델 실행(Ollama, temperature 0, think 끔)과 출력 판독(`parse`) |
| `code/run_addon.py` | 추가 과제 15개 실행 |
| `code/run_claude.py` | 상용 Claude 3종 실행(Message Batches API; 배치 제출 도우미 `lib`는 포함하지 않음) |
| `code/analyze.py` | 사전 설정 가설 검정(Wilcoxon 부호순위 정확 검정, 부트스트랩 CI, Holm 보정) |
| `code/permodel_effects.py` | 모델별 지시문 효과(수정본 표 5) |
| `code/rater_agreement.py` | 두 번째 분류자 일치도와, 그 분류자가 설계와 같게 본 과제만 쓴 민감도 분석 |
| `results/runs.jsonl` | 로컬 3종 응답 2,160건(모델, 과제, 지시문, 도구 순서, 원응답, 판독) |
| `results/runs_claude.jsonl` | 상용 Claude 3종 응답 2,160건 |
| `results/runs_addon*.jsonl` | 추가 과제 응답(`_raw`는 중복 기록이 있는 원본) |
| `results/summary*.md`, `results/counts_by_cell.csv` | 요약표와 조건별 요청·실행·형식 오류 건수 |
| `results/model_info.json` | 모델 이름, 다이제스트, 양자화, 실행기, Ollama 버전 |

## 재현 (Reproduce)

```
python3 code/analyze.py            # 표 4(가설 검정)
python3 code/permodel_effects.py   # 표 5(모델별 지시문 효과)
python3 code/rater_agreement.py    # 분류자 일치도와 민감도 분석(3-2, 4-2, 4-3절)
```

로컬 실행은 Ollama 0.40.3과 `results/model_info.json`의 모델이 필요하다: `python3 code/run.py`.

분류자 이름은 익명화했다(R1, R2). 지시문 번호는 논문 수정본에서 1·2·3으로 바꾸었고, 코드와 기록에는 P0·P1·P2로 남아 있다.

# SI리포트 키트 (si-report-kit)

서울연구원 **SI리포트(SI Report)** 를 쓰는 과정을 에이전트 팀으로 나눈 Claude Code 플러그인입니다.
기획 → 분석 → 집필 → 그림 → 검수 → 한글(hwp) 조립까지, **단계마다 사람이 승인**하며 진행합니다.

## 무엇이 들어 있나

| 구성 | 위치 | 역할 |
|---|---|---|
| 오케스트레이터 스킬 | `skills/si-report-kit/SKILL.md` | 단계 진행·승인 게이트·에이전트 호출 |
| 에이전트 8개 | `agents/` | 아래 표 |
| 가이드 2종 | `skills/si-report-kit/references/guides/` | 스타일가이드(형식·문체, 2026 제1~7호 분석), 논리전개가이드(장 사이 논리 사슬) |
| 작업 규칙 | `skills/si-report-kit/references/` | 파일 안전·폴더·이름 규칙, 그림·표 가이드, 한글 조립 가이드 |
| 피드백 누적 | `skills/si-report-kit/feedback/피드백누적.md` | 실제 작업에서 나온 사용자 지적을 일반 규칙으로 정리(98개) |
| 스크립트 | `skills/si-report-kit/scripts/` | 한글 변환·그림 삽입(HWP COM), HWPML 편집 도우미, PPT→PNG 렌더링 |
| G3 디자인 스킬 | `skills/g3-seoulplan-design/` | 보고서 그림을 서울시 G3 서울플랜 디자인으로 |

| 에이전트 | 하는 일 |
|---|---|
| si-folder-manager | 주제 폴더 생성, 파일 이름·버전, 기준 파일(`_수정`) 찾기 |
| si-report-planner ★ | 기획안 R1·R2…(헤드라인 사슬, 그림·표 계획, 논리 점검표), 분석 결과로 기획 수정 |
| si-data-analyst | 자료 확보 목록, 원자료 분석(엑셀), 수치 검증 |
| si-report-writer | SI리포트 문체로 본문·요약 작성 |
| si-figure-designer | G3 그림·그래프, 표/삽도 판단 |
| si-report-reviewer | 읽기 전용 검수(줄글·중복, 논리 연결, 수치·출처, 문구) |
| si-hwp-builder | 한글 양식에 조립, 쪽수 확인, 새 이름 저장 |
| si-feedback-curator | 사용자 피드백을 모아 가이드·에이전트 수정안 제안 |

```
주제 폴더 → 기획 R1 ⇄ 분석·검증 → 기획 확정 → 집필 → 그림 → 검수 → 한글 조립
                (매 라운드 사람 승인)                                     ↘ 피드백 → 규칙 반영
```

## 필요한 환경
- Windows + Claude Code
- 한글(HWP) 설치(한글 조립·PDF 변환), PowerPoint(그림 렌더링)
- Python 3(+ `pywin32`, `pymupdf`, `Pillow`), Node.js(+ `pptxgenjs`)

```powershell
python -m pip install pywin32 pymupdf pillow
npm install -g pptxgenjs
```

## 설치

Claude Code에서:
```
/plugin marketplace add jhkim3148/si-report-kit
/plugin install si-report-kit@si-report-kit
```
설치 후 Claude Code를 다시 시작하면 에이전트가 `si-report-kit:si-report-planner` 같은 이름으로 보입니다.

## 첫 사용
SI리포트 주제 폴더들을 모아 둘 폴더(예: `SI Report`)를 Claude Code로 열고:

- 새 주제: `SI리포트 키트로 새 주제 '○○' 시작해줘. 폴더부터 만들어줘.`
- 진행 중인 주제: `SI리포트 키트로 '○○' 작업을 이어갈게. 최신 _수정 파일 기준으로 현재 상태를 정리하고 기획안(R0)을 뽑아줘.`
- 일부 단계만: `이 hwp 검수해줘`, `이 그래프 G3 스타일로`, `피드백 반영해줘`

샘플 호(`SI리포트_샘플문서`)와 한글 양식(`04_양식`)은 저장소에 없습니다. 각자 작업 폴더에 둡니다.

## 지키는 규칙(요약)
- 사용자 파일을 덮어쓰거나 지우지 않음. 저장 전 존재 확인, 새 버전 이름
- 결과는 화면으로 먼저 보여 주고 승인 후 파일 생성
- 숫자는 사용자 확인 없이 바꾸지 않음
- 보고서 원고·데이터(`*.hwp`, `*.pdf`, `*.xlsx` 등)는 저장소에 올리지 않음(`.gitignore`)

## 확장하기
토론 모드 등 새 기능을 붙이는 방법은 [CONTRIBUTING.md](CONTRIBUTING.md)를 보세요.

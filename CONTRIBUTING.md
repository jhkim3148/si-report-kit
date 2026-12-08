# 함께 개발하기

## 작업 흐름 (이슈 → 브랜치 → PR)
1. 할 일을 **이슈**로 엽니다(예: `#1 토론 모드 추가`).
2. 저장소를 내 PC로 받고 브랜치를 만듭니다.
   ```powershell
   git clone https://github.com/jhkim3148/si-report-kit.git
   cd si-report-kit
   git switch -c feature/debate-mode
   ```
3. **내 PC에서 바로 시험**: 받은 폴더를 로컬 마켓플레이스로 추가해 설치합니다.
   ```
   /plugin marketplace add C:\경로\si-report-kit
   /plugin install si-report-kit@si-report-kit
   ```
   파일을 고친 뒤에는 `/plugin` 메뉴에서 업데이트하거나 다시 설치하고 Claude Code를 재시작합니다.
4. 커밋 → 푸시 → **Pull Request**(본문에 `Closes #1`). 리뷰 후 main에 합칩니다.
5. 기능이 바뀌면 `plugin.json`·`marketplace.json`의 `version`을 올립니다(0.1.0 → 0.2.0).

## 구조를 바꿀 때 지킬 것
- **에이전트는 서로를 부르지 못합니다.** 여러 에이전트를 잇는 일은 오케스트레이터(`skills/si-report-kit/SKILL.md`)가 합니다. 새 에이전트를 만들면 SKILL.md의 '단계와 담당' 표에 단계를 추가합니다.
- 경로는 고정 경로(`C:\Users\...`) 대신 약칭을 씁니다: `<작업 루트>`, `<PLUGIN>`, `<KIT>`, `<G3>` (정의: `references/작업규칙.md` 0절).
- 공통 규칙(덮어쓰기 금지, 화면 먼저·승인 후 생성, 숫자 불변, 피드백 기록)은 새 에이전트도 따릅니다. 에이전트 첫머리에 `작업규칙.md`를 읽게 하세요.
- 읽기만 하는 역할은 frontmatter에 `tools: Read, Grep, Glob, Bash`처럼 쓰기 도구를 빼서 권한을 줄입니다(예: si-report-reviewer).
- 보고서 원고·데이터·내부 메모는 커밋하지 않습니다.

## 예: 토론 모드 붙이기(제안)
목적: 기획안이나 초안을 놓고 서로 다른 관점의 에이전트가 토론해, 논리의 빈틈과 반론을 사람이 승인 전에 미리 보게 하기.

| 넣을 곳 | 할 일 |
|---|---|
| `agents/si-debate-*.md` | 토론 역할 에이전트(예: 찬성 측, 반대·비판 측, 정책 결정자 관점, 진행·정리자). 보고서 파일은 읽기만 |
| `skills/si-report-kit/SKILL.md` | 단계 표에 '토론' 추가: 예) 기획 R(n) 직후 또는 검수 직전. 라운드 수, 종료 조건, 결과를 사람에게 보여 주는 게이트 |
| 산출물 | 주제 폴더 `00_기획/[주제]_토론기록_YYMMDD_R[n].md`: 쟁점 → 각 측 주장·근거 → 정리자 판정 → 기획안·초안에 반영할 제안 |
| 연결 | 토론 결과 중 채택된 것은 planner(기획 수정)나 writer(문장 수정)로 넘기고, 반복되는 지적은 `99_피드백`에 기록 |

토론 에이전트끼리 직접 대화할 수 없으므로, 오케스트레이터가 라운드마다 앞 발언을 다음 에이전트 프롬프트에 넣어 주는 방식으로 진행합니다.

## 사례: 합성 시민 패널 점검(4S) 붙이기
기획 확정 직전에 요청 시에만 도는 단계를 위 방식으로 붙인 사례입니다. 설계는 `docs/합성패널점검_설계서_v5.md`.

| 넣은 곳 | 한 일 |
|---|---|
| `agents/si-panel-sampler.md`, `si-panel-persona.md`, `si-panel-synthesizer.md` | 층 구성·추출, 페르소나 응답, 취합. persona는 `disallowedTools`로 파일·셸·웹 도구를 막음 |
| `skills/si-report-kit/SKILL.md` | 단계 표에 4S-1~3, 2절 3-1, 3절 트리거 |
| `skills/si-report-kit/references/합성패널점검_가이드.md`, `scripts/persona/` | 절차·실패 규칙, 데이터 점검·추출·검증 스크립트 |
| 기존 에이전트(planner·analyst·writer·reviewer) | 합성 응답을 근거·인용으로 쓰지 않는 규칙 |
| `tests/` | 스크립트 시험과 점검 기록·게이트 2 자동 검사 |

에이전트가 사용자 승인을 기다릴 수 없으므로 sampler는 게이트 1 전후로 나누어 부르고, persona 호출·응답 저장·synthesizer 호출의 연결은 오케스트레이터가 합니다.

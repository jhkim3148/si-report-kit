"""게이트 2 상태·근거 연결 검사. 0=형식상 확정 가능, 5=불가.
실제 근거의 타당성과 기획안 반영 여부는 planner/reviewer가 확인한다.
"""
import json
import re
import sys
from pathlib import Path

HEADERS = ["제안", "종류", "게이트 2 결정", "처리 상태", "반영 라운드", "실제 근거", "처리 메모"]
ALLOWED = {
    "채택": {"반영 완료", "확인 중", "미반영(자료와 불일치)", "미반영(확인할 자료 없음)", "처리 보류"},
    "미채택": {"해당 없음"}, "보류": {"결정 대기"},
}
EMPTY = {"", "-", "—", "없음", "해당 없음", "미정"}


def check(md):
    rows, problems, active, found = [], [], False, 0
    for line in md.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells[:3] == HEADERS[:3]:
            found += 1
            active = True
            if cells != HEADERS:
                problems.append("게이트 2 표 열이 v5 규격과 다름")
            continue
        if not active:
            continue
        if not line.strip().startswith("|"):
            active = False
            continue
        if all(re.fullmatch(r":?-+:?", c) for c in cells):
            continue
        if len(cells) != len(HEADERS):
            problems.append("게이트 2 행의 열 수 오류")
            continue
        rows.append(dict(zip(HEADERS, cells)))
    if found != 1:
        problems.append("게이트 2 표가 없거나 둘 이상임")
    if not rows:
        problems.append("제안 행 없음: 제안 0건 여부를 사용자에게 별도 확인")
    seen = set()
    for r in rows:
        name, kind, decision, state, rnd, evidence, memo = (r[h] for h in HEADERS)
        def fail(message):
            problems.append(f"{name or '(제안명 없음)'}: {message}")
        if not name or name in seen:
            fail("제안명 누락 또는 중복")
        seen.add(name)
        if kind not in {"표현·구성", "추가 확인"}:
            fail("종류 오류")
        if state not in ALLOWED.get(decision, set()):
            fail("결정·처리 상태 조합 오류")
        if state == "확인 중":
            fail("실제 자료 확인 진행 중")
        if state == "반영 완료":
            if not re.fullmatch(r"R\d+", rnd):
                fail("반영 라운드 필요(R숫자)")
            if kind == "추가 확인" and (evidence in EMPTY or "합성" in evidence):
                fail("독립된 실제 자료의 출처·위치 필요")
        elif rnd not in {"", "-", "—"}:
            fail("미반영 상태에 반영 라운드가 있음")
        if state == "미반영(자료와 불일치)" and (evidence in EMPTY or "합성" in evidence):
            fail("불일치를 확인한 실제 자료 필요")
        if state in {"결정 대기", "처리 보류"}:
            if "미반영" not in memo or "남은 일" not in memo:
                fail("미반영 확인 및 남은 일 기록 위치 필요")
            if state == "처리 보류" and "사용자" not in memo:
                fail("처리 보류의 사용자 결정 기록 필요")
        if state == "해당 없음" and "미반영" not in memo:
            fail("미채택 제안의 미반영 확인 필요")
        if state == "미반영(확인할 자료 없음)" and memo in EMPTY:
            fail("자료 확인 시도 기록 필요")
    return {"제안 수": len(rows), "값 오류": problems, "확정 가능": not problems,
            "검사 범위": "형식·상태 연결만 검사. 실제 근거와 기획안 대조는 별도 필요"}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    result = check(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if result["확정 가능"] else 5)

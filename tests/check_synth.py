"""T19 보조 검사. 전체 response_id와 합성 표시, 빈도·서열 표현을 검사한다.
정규식 통과는 의미 검토를 대체하지 않는다. 정책 자체의 우선순위는 허용한다.
"""
import json
import re
import sys
from pathlib import Path

RID = r"(?<![\w-])(?:\d{6}-\d+-)?[0-9a-f]{8}-q[1-5](?:-t\d+)?(?![\w-])"


def check(md, records):
    ids = {r["response_id"] for r in records}
    used = set(re.findall(RID, md))
    runs = {r["run_id"] for r in records}
    exact = bool(used) and used <= ids and len(runs) == 1
    body = re.sub(RID, "", md)
    body = re.sub(r"[0-9a-f]{32,40}", "", body)
    section = re.search(r"(?m)^(?:#{1,6}\s*)?1[.\s].*쟁점", body)
    if section:
        body = body[section.start():]
    body = body.replace("비율·순위·인원수", "")
    patterns = {
        "퍼센트": r"\d+(?:\.\d+)?\s*%|퍼센트",
        "응답 인원": r"\d+\s*명|명 가운데",
        "응답 다수": r"대부분|대다수|과반|절반|소수만|다수(?!의 층)",
        "응답 서열": r"\d+\s*위\b|(?<!우선)순위|최다|가장\s*(?:많|자주)",
        "빈도 기반 우선순위": r"(?:응답|빈도|언급|지지|다수)[^\n.]{0,60}우선순위|우선순위[^\n.]{0,60}(?:빈도|언급|지지|다수)",
    }
    results = []
    for name, pattern in patterns.items():
        hits = [m.group() for m in re.finditer(pattern, body)]
        results.append((name, not hits, hits[:5]))
    results.append(("전체 response_id 및 단일 실행 연결", exact, sorted(used - ids)))
    first = md.lstrip("\ufeff").splitlines()[0] if md else ""
    results.append(("첫 줄 합성 표시", "AI 생성 합성 데이터" in first, []))
    return results


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    md = Path(sys.argv[1]).read_text(encoding="utf-8-sig")
    records = [json.loads(l) for l in Path(sys.argv[2]).read_text(encoding="utf-8-sig").splitlines() if l.strip()]
    results = check(md, records)
    print(json.dumps(results, ensure_ascii=False, indent=2))
    print("자동 점검 결과이며 문맥·의미 검토는 별도로 필요합니다.")
    sys.exit(0 if all(r[1] for r in results) else 1)

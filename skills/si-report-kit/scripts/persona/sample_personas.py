"""층 구성표(json)에 따라 합성 페르소나 패널을 추출한다.

종료 코드
  0 정상
  1 데이터 없음, 입력 오류
  2 출력 파일이 이미 있음(덮어쓰지 않음)
  3 필수 층의 후보가 최소 유효 인원 미만(아무것도 저장하지 않음)

사용
  python sample_personas.py --persona-dir <PERSONA> --strata 구성표.json --count-only
  python sample_personas.py --persona-dir <PERSONA> --strata 구성표.json --seed 261208-1 --out 패널.json

층 구성표 형식
{
  "population": {"province": {"in": ["서울"]}, "age": {"between": [19, 89]}},
  "min_valid": 2,
  "strata": [
    {"name": "19~34세 혼자 거주", "required": true, "n": 3,
     "conditions": {"age": {"between": [19, 34]}, "family_type": {"in": ["혼자 거주"]}}}
  ]
}
조건 연산자: in(값 목록), not_in(값 목록), between([최소, 최대], 양끝 포함)
"""
import argparse
import json
import platform
import random
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (DOWNLOAD_HELP, FILTER_COLUMNS, REQUIRED_COLUMNS, parquet_files,  # noqa: E402
                     read_revision, script_commit, utf8_stdout)

PROFILE_COLUMNS = [c for c in REQUIRED_COLUMNS if c != "uuid"]


def build_mask(tbl, conditions):
    import pyarrow as pa
    import pyarrow.compute as pc
    mask = pa.array([True] * tbl.num_rows)
    for col, cond in conditions.items():
        if col not in tbl.column_names:
            raise ValueError(f"조건에 쓸 수 없는 컬럼: {col} (쓸 수 있는 컬럼: {FILTER_COLUMNS})")
        if not isinstance(cond, dict) or len(cond) != 1:
            raise ValueError(f"{col}: 조건은 {{연산자: 값}} 하나여야 합니다")
        op, val = next(iter(cond.items()))
        arr = tbl[col]
        if op == "in":
            m = pc.is_in(arr, value_set=pa.array(val))
        elif op == "not_in":
            m = pc.invert(pc.is_in(arr, value_set=pa.array(val)))
        elif op == "between":
            lo, hi = val
            m = pc.and_(pc.greater_equal(arr, lo), pc.less_equal(arr, hi))
        else:
            raise ValueError(f"{col}: 모르는 연산자 {op}")
        mask = pc.and_(mask, pc.fill_null(m, False))
    return mask


def load(persona_dir, columns):
    import pyarrow.dataset as ds
    files = parquet_files(persona_dir)
    if not files:
        return None
    return ds.dataset([str(f) for f in files], format="parquet").to_table(columns=columns)


def main():
    utf8_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("--persona-dir", required=True)
    ap.add_argument("--strata", required=True)
    ap.add_argument("--seed")
    ap.add_argument("--out")
    ap.add_argument("--count-only", action="store_true")
    args = ap.parse_args()

    persona_dir = Path(args.persona_dir)
    spec = json.loads(Path(args.strata).read_text(encoding="utf-8"))
    strata = spec.get("strata") or []
    min_valid = int(spec.get("min_valid", 2))
    if not strata:
        print("[오류] 층이 없습니다.")
        return 1
    names = [s["name"] for s in strata]
    if len(set(names)) != len(names):
        print("[오류] 층 이름이 중복됩니다.")
        return 1

    if not args.count_only:
        if not args.seed or not args.out:
            print("[오류] 추출에는 --seed와 --out이 필요합니다.")
            return 1
        out = Path(args.out)
        if out.exists():
            print(f"[중단] 출력 파일이 이미 있습니다: {out} (덮어쓰지 않음. 새 버전 이름으로 다시 부르세요)")
            return 2

    tbl = load(persona_dir, FILTER_COLUMNS)
    if tbl is None:
        print(DOWNLOAD_HELP)
        return 1

    import pyarrow.compute as pc
    try:
        pop_mask = build_mask(tbl, spec.get("population", {}))
        pop = tbl.filter(pop_mask)
        # uuid 오름차순 정렬: 파일 읽는 순서와 무관하게 같은 결과
        pop = pop.take(pc.sort_indices(pop, sort_keys=[("uuid", "ascending")]))
        cand = []
        for s in strata:
            m = build_mask(pop, s.get("conditions", {}))
            cand.append(pop.filter(m)["uuid"].to_pylist())
    except ValueError as e:
        print("[오류]", e)
        return 1

    if args.count_only:
        rows = []
        for s, c in zip(strata, cand):
            n = int(s.get("n", 3))
            if s.get("required") and len(c) < min_valid:
                status = "불가"
            elif len(c) < n:
                status = "일부만 가능"
            else:
                status = "가능"
            rows.append({"층": s["name"], "필수": bool(s.get("required")), "후보 수": len(c),
                         "뽑을 인원": n, "추출 가능 여부": status})
        print(json.dumps({"population_rows": pop.num_rows, "min_valid": min_valid,
                          "strata": rows,
                          "note": "후보 수는 층별 단독 집계이며, 위쪽 층에 먼저 뽑힌 uuid는 실제 추출 때 빠진다"},
                         ensure_ascii=False, indent=2))
        return 0

    rng = random.Random(args.seed)  # seed 문자열로 한 번만 초기화, 층 순서대로 이어서 씀
    used = set()
    panel, shortfalls = [], []
    for s, c in zip(strata, cand):
        n = int(s.get("n", 3))
        avail = [u for u in c if u not in used]
        if s.get("required") and len(avail) < min_valid:
            print(f"[중단] 필수 층 '{s['name']}'의 후보가 {len(avail)}명으로 최소 유효 인원 {min_valid}명 미만입니다. "
                  "아무것도 저장하지 않았습니다. 게이트 1로 돌아가 구성안을 다시 승인받으세요.")
            return 3
        k = min(n, len(avail))
        picked = rng.sample(avail, k)
        if k < n:
            shortfalls.append({"층": s["name"], "요청": n, "추출": k, "부족": n - k})
        used.update(picked)
        for u in picked:
            panel.append({"uuid": u, "stratum": s["name"]})

    full = load(persona_dir, ["uuid"] + PROFILE_COLUMNS)
    import pyarrow as pa
    sel = full.filter(pc.is_in(full["uuid"], value_set=pa.array([p["uuid"] for p in panel])))
    prof = {r["uuid"]: {k: v for k, v in r.items() if k != "uuid"} for r in sel.to_pylist()}
    for p in panel:
        p["profile"] = prof[p["uuid"]]

    result = {
        "label": "AI 생성 합성 데이터",
        "synthetic": True,
        "meta": {
            "seed": args.seed,
            "data_revision": read_revision(persona_dir),
            "sort_key": "uuid ascending",
            "rng": "python random.Random(seed 문자열), 층 순서대로 이어서 사용",
            "python": platform.python_version(),
            "pyarrow": pa.__version__,
            "script_commit": script_commit(Path(__file__)),
            "created": datetime.now().isoformat(timespec="seconds"),
            "population": spec.get("population", {}),
            "min_valid": min_valid,
        },
        "strata": strata,
        "shortfalls": shortfalls,
        "panel": panel,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "x", encoding="utf-8") as f:  # x: 있으면 실패(경합 방지)
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({"saved": str(out), "panel_size": len(panel), "shortfalls": shortfalls,
                      "uuids": [p["uuid"] for p in panel]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

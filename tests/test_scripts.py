"""설계서 v4의 T1~T5(+T2 데이터 없음)를 스크립트 수준에서 시험한다.
사용: python -I test_scripts.py <소표본 폴더> <작업 폴더>
"""
import io
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "skills" / "si-report-kit" / "scripts" / "persona"
SAMPLE = Path(sys.argv[1])
WORK = Path(sys.argv[2])
if WORK.exists():
    shutil.rmtree(WORK)
WORK.mkdir(parents=True)
results = []


def run(script, *args):
    p = subprocess.run([sys.executable, "-I", str(SCRIPTS / script), *map(str, args)],
                       capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout + p.stderr


def check(tid, name, ok, detail=""):
    results.append((tid, name, "PASS" if ok else "FAIL", detail))


def strata_file(name, spec):
    f = WORK / name
    f.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    return f


POP = {"province": {"in": ["서울"]}, "age": {"between": [19, 89]}}
BASE = {"population": POP, "min_valid": 2, "strata": [
    {"name": "65~89세 혼자 거주", "required": True, "n": 3,
     "conditions": {"age": {"between": [65, 89]}, "family_type": {"in": ["혼자 거주", "혼자 거주 (배우자 별거)"]}}},
    {"name": "19~39세 혼자 거주", "required": True, "n": 3,
     "conditions": {"age": {"between": [19, 39]}, "family_type": {"in": ["혼자 거주"]}}},
    {"name": "40~64세 배우자·자녀와 거주", "required": True, "n": 3,
     "conditions": {"age": {"between": [40, 64]}, "family_type": {"in": ["배우자·자녀와 거주"]}}},
]}
base = strata_file("base.json", BASE)

# T2 데이터 없음
code, out = run("check_dataset.py", "--persona-dir", WORK / "no_data")
check("T2", "check_dataset: 데이터 없음 → 안내 후 종료 코드 1, 내려받지 않음",
      code == 1 and "hf download" in out and not (WORK / "no_data").exists(), f"exit={code}")
code, out = run("sample_personas.py", "--persona-dir", WORK / "no_data", "--strata", base, "--count-only")
check("T2", "sample_personas: 데이터 없음 → 종료 코드 1", code == 1, f"exit={code}")

# count-only
code, out = run("sample_personas.py", "--persona-dir", SAMPLE, "--strata", base, "--count-only")
check("G1", "--count-only가 층별 후보 수를 출력", code == 0 and '"후보 수"' in out, out[:400])

# T1 재현성(같은 입력 두 번 + 파일 순서를 바꾼 사본)
a, b = WORK / "p_a.json", WORK / "p_b.json"
run("sample_personas.py", "--persona-dir", SAMPLE, "--strata", base, "--seed", "261208-1", "--out", a)
run("sample_personas.py", "--persona-dir", SAMPLE, "--strata", base, "--seed", "261208-1", "--out", b)
ua = [p["uuid"] for p in json.loads(a.read_text(encoding="utf-8"))["panel"]]
ub = [p["uuid"] for p in json.loads(b.read_text(encoding="utf-8"))["panel"]]
shuf = WORK / "shuffled"; shuf.mkdir()
t = pq.read_table(SAMPLE / "sample-00000.parquet")
rev = t.take(pa.array(list(range(t.num_rows - 1, -1, -1))))
half = rev.num_rows // 2
pq.write_table(rev.slice(0, half), shuf / "z-part.parquet")
pq.write_table(rev.slice(half), shuf / "a-part.parquet")
shutil.copy(SAMPLE / "revision.txt", shuf / "revision.txt")
c = WORK / "p_c.json"
run("sample_personas.py", "--persona-dir", shuf, "--strata", base, "--seed", "261208-1", "--out", c)
uc = [p["uuid"] for p in json.loads(c.read_text(encoding="utf-8"))["panel"]]
check("T1", "같은 구성표·seed·데이터 → 같은 uuid 목록(파일 순서·분할이 달라도)",
      ua == ub == uc and len(ua) == 9, f"n={len(ua)}")
d = WORK / "p_d.json"
run("sample_personas.py", "--persona-dir", SAMPLE, "--strata", base, "--seed", "261208-2", "--out", d)
ud = [p["uuid"] for p in json.loads(d.read_text(encoding="utf-8"))["panel"]]
check("T22", "seed 실행 순번이 바뀌면(-2) 다른 패널", ud != ua, f"겹침 {len(set(ua) & set(ud))}명")
meta = json.loads(a.read_text(encoding="utf-8"))["meta"]
check("4.6", "출력 json에 revision·Python·pyarrow·seed·커밋 기록",
      all(meta.get(k) for k in ("data_revision", "python", "pyarrow", "seed", "script_commit")), str(meta)[:200])

# T5 덮어쓰기 거부
before = a.read_bytes()
code, out = run("sample_personas.py", "--persona-dir", SAMPLE, "--strata", base, "--seed", "999", "--out", a)
check("T5", "출력 파일이 있으면 종료 코드 2, 파일 그대로", code == 2 and a.read_bytes() == before, f"exit={code}")

# T4 중복 금지(조건이 완전히 겹치는 두 층)
ov = strata_file("overlap.json", {"population": POP, "strata": [
    {"name": "A 전체", "required": True, "n": 40, "conditions": {}},
    {"name": "B 전체", "required": True, "n": 40, "conditions": {}}]})
e = WORK / "p_e.json"
run("sample_personas.py", "--persona-dir", SAMPLE, "--strata", ov, "--seed", "1", "--out", e)
ue = [p["uuid"] for p in json.loads(e.read_text(encoding="utf-8"))["panel"]]
check("T4", "겹치는 두 층에 같은 uuid 없음", len(ue) == 80 and len(set(ue)) == 80, f"n={len(ue)}, 고유={len(set(ue))}")

# T3 후보 부족: 픽스처(특정 구에 1명만 있게 값 변경)
fx = WORK / "fixture"; fx.mkdir()
rows = t.slice(0, 200).to_pylist()
rows[0]["district"] = "서울-시험구"; rows[0]["province"] = "서울"; rows[0]["age"] = 50
pq.write_table(pa.Table.from_pylist(rows, schema=t.schema), fx / "f.parquet")
(fx / "revision.txt").write_text("fixture\n", encoding="utf-8")
one = strata_file("one.json", {"population": POP, "strata": [
    {"name": "시험구 거주", "required": True, "n": 3, "conditions": {"district": {"in": ["서울-시험구"]}}}]})
f1 = WORK / "p_one.json"
code, out = run("sample_personas.py", "--persona-dir", fx, "--strata", one, "--seed", "1", "--out", f1)
check("T3", "필수 층 후보 1명 → 종료 코드 3, 저장 없음", code == 3 and not f1.exists(), f"exit={code}")
code, out = run("sample_personas.py", "--persona-dir", fx, "--strata", one, "--count-only")
check("T3", "필수 층 후보 1명 → count-only에서 '불가'", code == 0 and '"불가"' in out, "")
zero = strata_file("zero.json", {"population": POP, "strata": [
    {"name": "없는 구", "required": True, "n": 3, "conditions": {"district": {"in": ["서울-없는구"]}}}]})
f0 = WORK / "p_zero.json"
code, out = run("sample_personas.py", "--persona-dir", fx, "--strata", zero, "--seed", "1", "--out", f0)
check("T3", "필수 층 후보 0명 → 종료 코드 3, 저장 없음", code == 3 and not f0.exists(), f"exit={code}")
opt = strata_file("opt.json", {"population": POP, "strata": [
    {"name": "전체", "required": True, "n": 3, "conditions": {}},
    {"name": "시험구(선택)", "required": False, "n": 3, "conditions": {"district": {"in": ["서울-시험구"]}}}]})
fo = WORK / "p_opt.json"
code, out = run("sample_personas.py", "--persona-dir", fx, "--strata", opt, "--seed", "7", "--out", fo)
sf = json.loads(fo.read_text(encoding="utf-8"))["shortfalls"] if fo.exists() else []
check("T3", "선택 층 후보 부족 → 있는 만큼 뽑고 부족 수 기록", code == 0 and sf and sf[0]["부족"] >= 2, str(sf))

# 잘못된 조건 컬럼(없는 속성 추정 금지)
bad = strata_file("bad.json", {"population": POP, "strata": [
    {"name": "저소득", "required": True, "n": 3, "conditions": {"income": {"in": ["저소득"]}}}]})
code, out = run("sample_personas.py", "--persona-dir", SAMPLE, "--strata", bad, "--count-only")
check("4.2", "없는 컬럼(income) 조건 → 오류로 거부", code == 1 and "쓸 수 없는 컬럼" in out, f"exit={code}")

# 모집단 상한 89 적용
ages = [p["profile"]["age"] for p in json.loads(e.read_text(encoding="utf-8"))["panel"]]
provs = {p["profile"]["province"] for p in json.loads(e.read_text(encoding="utf-8"))["panel"]}
check("4.1", "기본 모집단(서울, 19~89세)만 추출", max(ages) <= 89 and min(ages) >= 19 and provs == {"서울"},
      f"age {min(ages)}~{max(ages)}, {provs}")

print("| 시험 | 내용 | 결과 | 비고 |\n|---|---|---|---|")
for r in results:
    print(f"| {r[0]} | {r[1]} | {r[2]} | {r[3].replace('|', '/')[:120]} |")
fails = [r for r in results if r[2] == "FAIL"]
print(f"\n통과 {len(results) - len(fails)} / 전체 {len(results)}")
sys.exit(1 if fails else 0)

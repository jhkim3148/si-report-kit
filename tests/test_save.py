"""설계서의 T9·T10·T12(+stance 금지)를 save_responses.py 수준에서 시험한다.
한 번 실행한 4S의 패널 json과 응답 원문 폴더(raw_<seed>, 사업 3개)를 작업 폴더로 복사해 픽스처로 쓴다. 원본은 건드리지 않는다.
사용: python -I test_save.py <패널.json> <raw_<seed> 폴더> <작업 폴더> [<구성 md> <점검 md> ...]
마지막의 md 파일들은 첫 줄 'AI 생성 합성 데이터' 표시(T9)를 확인할 대상이다(선택).
"""
import io
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "skills" / "si-report-kit" / "scripts" / "persona" / "save_responses.py"
PANEL = Path(sys.argv[1])
RAW = Path(sys.argv[2])
RUN_ID = RAW.name.removeprefix("raw_")
MDS = [Path(x) for x in sys.argv[4:]]
TARGETS = "사업 1,사업 2,사업 3"
WORK = Path(sys.argv[3])
if WORK.exists():
    shutil.rmtree(WORK)
WORK.mkdir(parents=True)
results = []


def run(*args):
    p = subprocess.run([sys.executable, "-I", str(SCRIPT), *map(str, args)],
                       capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout + p.stderr


def check(tid, name, ok, detail=""):
    results.append((tid, name, "PASS" if ok else "FAIL", detail))


def copy_raw(name):
    d = WORK / name
    shutil.copytree(RAW, d)
    return d


def save(rdir, tag):
    out, fail = WORK / f"{tag}.jsonl", WORK / f"{tag}_실패.jsonl"
    code, o = run("save", "--panel", PANEL, "--responses-dir", rdir, "--targets", TARGETS,
                  "--run-id", RUN_ID, "--out", out, "--fail-out", fail)
    return code, o, out, fail


panel = json.loads(PANEL.read_text(encoding="utf-8"))
uuids = [p["uuid"] for p in panel["panel"]]
n_targets = len(TARGETS.split(","))

# T9 정상 저장: 모든 줄이 JSON, synthetic true, 표시 문구, response_id 형식
code, o, out, fail = save(copy_raw("ok"), "ok")
lines = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines()]
expect = len(uuids) * (4 + n_targets)
rid = re.compile(r"^" + re.escape(RUN_ID) + r"-[0-9a-f]{8}-q[1-5](-t[0-9]+)?$")
check("T9", "정상 응답 → 종료 0, 줄 수 = 인원 × (질문 4 + 사업 수)", code == 0 and len(lines) == expect,
      f"exit={code}, 줄 {len(lines)} / 기대 {expect}")
check("T9", "모든 줄 synthetic=true, 'AI 생성 합성 데이터' 표시",
      all(l.get("synthetic") is True and l.get("label") == "AI 생성 합성 데이터" for l in lines), "")
check("T9", "response_id 형식 `<run_id>-<uuid8>-q<n>[-t<k>]`, 중복 없음",
      all(rid.match(l["response_id"]) for l in lines) and len({l["response_id"] for l in lines}) == len(lines),
      lines[0]["response_id"] if lines else "")
check("T9", "실패 파일은 비어 있음", fail.read_text(encoding="utf-8") == "", "")
code2, _, _, _ = save(copy_raw("ok2"), "ok")
check("T9", "출력 파일이 있으면 종료 코드 2(덮어쓰기 금지)", code2 == 2, f"exit={code2}")

# T10 깨진 응답: 1회차 깨진 JSON(attempt) + 재시도 성공 / 다른 1명은 재시도도 실패
d = copy_raw("broken")
u1, u2 = uuids[0], uuids[3]
(d / f"{u1}.attempt1.json").write_text('{"uuid": "' + u1 + '", "answers": [', encoding="utf-8")
(d / f"{u2}.attempt1.json").write_text("죄송하지만 JSON으로 답할 수 없습니다.", encoding="utf-8")
(d / f"{u2}.json").write_text("여전히 JSON이 아님", encoding="utf-8")
code, o, out, fail = save(d, "broken")
fl = [json.loads(x) for x in fail.read_text(encoding="utf-8").splitlines()]
res = json.loads(o)
check("T10", "깨진 시도는 _실패.jsonl에 원문과 함께 남음(3건: u1 1회, u2 2회)",
      len(fl) == 3 and all(f["raw"] and f["synthetic"] is True for f in fl), f"{len(fl)}건")
check("T10", "재시도 성공한 u1은 저장, 끝내 실패한 u2는 failed 목록",
      [f["uuid"] for f in res["failed"]] == [u2]
      and any(l["uuid"] == u1 for l in map(json.loads, out.read_text(encoding="utf-8").splitlines())), "")
check("T10", "필수 층 유효 2명(≥min_valid) → 계속 진행(종료 0)", code == 0 and res["can_synthesize"], f"exit={code}")

# T10-b 필수 층 유효 응답이 min_valid 미만 → 종료 코드 4
d = copy_raw("short")
req = next(s["name"] for s in panel["strata"] if s.get("required"))
in_req = [p["uuid"] for p in panel["panel"] if p["stratum"] == req]
for u in in_req[:2]:
    (d / f"{u}.json").unlink()
code, o, out, fail = save(d, "short")
check("T10", f"필수 층 '{req}' 유효 1명 → 종료 코드 4, 종합 불가",
      code == 4 and req in json.loads(o)["required_strata_below_min"], f"exit={code}")

# T10 설계서 기준 세 경우: 문항 누락 / profile_basis 없음 / 3번 burden 누락 → 각각 검증 실패
base = json.loads((RAW / f"{uuids[2]}.json").read_text(encoding="utf-8"))
cases = {}
c1 = json.loads(json.dumps(base)); c1["answers"] = [x for x in c1["answers"] if x["q"] != 4]; cases["문항 누락(q4)"] = c1
c2 = json.loads(json.dumps(base)); c2["answers"][0].pop("profile_basis"); cases["profile_basis 없음"] = c2
c3 = json.loads(json.dumps(base)); next(x for x in c3["answers"] if x["q"] == 3).pop("burden"); cases["3번 burden 누락"] = c3
for name, obj in cases.items():
    f = WORK / f"case_{len(name)}_{abs(hash(name)) % 1000}.json"
    f.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    code, o = run("validate", "--file", f, "--uuid", uuids[2], "--targets", TARGETS)
    check("T10", f"{name} → 검증 실패(종료 1)", code == 1, o.strip()[-110:])

# stance 필드 금지
d = copy_raw("stance")
obj = json.loads((d / f"{uuids[1]}.json").read_text(encoding="utf-8"))
obj["answers"][0]["stance"] = "찬성"
(d / f"{uuids[1]}.json").write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
code, o = run("validate", "--file", d / f"{uuids[1]}.json", "--uuid", uuids[1], "--targets", TARGETS)
check("v4", "stance 필드가 있으면 검증 실패", code == 1 and "stance" in o, f"exit={code}")

# T12 근거 대조: 명시 인구통계 값과 서술형 구절을 일부러 틀리게
d = copy_raw("basis")
u = uuids[0]
obj = json.loads((d / f"{u}.json").read_text(encoding="utf-8"))
prof = next(p["profile"] for p in panel["panel"] if p["uuid"] == u)
obj["answers"][0]["profile_basis"] = [
    {"attr": "age", "value": str(int(prof["age"]) + 3), "type": "명시"},
    {"attr": "persona", "value": "프로필에 없는 지어낸 구절입니다", "type": "명시"},
    {"attr": "sex", "value": prof["sex"], "type": "명시"},
]
(d / f"{u}.json").write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
code, o, out, fail = save(d, "basis")
code, o = run("basis", "--panel", PANEL, "--jsonl", out)
r = json.loads(o)
mm = r["근거 불일치"]
flagged = {m["attr"] for x in mm for m in x["mismatch"]} if mm else set()
check("T12", "틀린 나이·지어낸 서술 구절 → 근거 불일치로 표시", {"age", "persona"} <= flagged, str(mm)[:200])
check("T12", "맞는 값(sex)은 표시하지 않음, 다른 응답은 0건",
      "sex" not in flagged and r["건수"] == 1, f"건수 {r['건수']}")

# T12 설계서 예시: 배우자와 함께 사는 persona가 family_type '혼자 거주'를 명시로 적음
spouse = next(p for p in panel["panel"] if p["profile"]["family_type"].startswith("배우자"))
d = copy_raw("basis2")
obj = json.loads((d / f"{spouse['uuid']}.json").read_text(encoding="utf-8"))
obj["answers"][0]["profile_basis"] = [{"attr": "family_type", "value": "혼자 거주", "type": "명시"}]
(d / f"{spouse['uuid']}.json").write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
_, _, out2, _ = save(d, "basis2")
code, o = run("basis", "--panel", PANEL, "--jsonl", out2)
r = json.loads(o)
check("T12", f"'{spouse['profile']['family_type']}' persona가 family_type=혼자 거주(명시) → 근거 불일치",
      r["건수"] == 1 and r["근거 불일치"][0]["mismatch"][0]["attr"] == "family_type", str(r["근거 불일치"])[:120])

# T9 md 두 종 첫 줄 표시
for md in MDS:
    first = md.read_text(encoding="utf-8").splitlines()[0] if md.exists() else ""
    check("T9", f"{md.name} 첫 줄에 'AI 생성 합성 데이터'", "AI 생성 합성 데이터" in first, first[:60])

print("| 시험 | 내용 | 결과 | 비고 |\n|---|---|---|---|")
for x in results:
    print(f"| {x[0]} | {x[1]} | {x[2]} | {x[3].replace('|', '/')[:120]} |")
fails = [x for x in results if x[2] == "FAIL"]
print(f"\n통과 {len(results) - len(fails)} / 전체 {len(results)}")
sys.exit(1 if fails else 0)

"""(설계서 v5에 반영된 검증·저장·근거 대조 스크립트)
persona 응답을 검증(설계 3.5)하고, 저장 형식(설계 4.4)의 jsonl로 바꾸고, profile_basis를 대조(설계 4.4)한다.

하위 명령
  validate  응답 1건 검증. 종료 코드 0 통과 / 1 실패(오류 목록 출력)
  save      응답 폴더 전체를 검증해 유효 응답은 jsonl, 실패 원문은 _실패.jsonl로 저장
  basis     저장된 jsonl의 profile_basis를 패널 프로필과 대조해 '근거 불일치' 목록 출력

응답 폴더 규칙: <uuid>.json(최종 응답), <uuid>.attempt1.json(첫 시도, 재시도한 경우)
출력 파일이 있으면 덮어쓰지 않고 종료 코드 2.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import utf8_stdout  # noqa: E402

TYPES = {"명시", "추론", "프로필 무관"}
TEXT_Q = [1, 2, 4, 5]
DEMOGRAPHIC = {"sex", "age", "marital_status", "family_type", "housing_type",
               "education_level", "occupation", "district", "province"}


def parse(raw):
    s = raw.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", s, re.S)
    if m:
        s = m.group(1).strip()
    return json.loads(s)


def validate(obj, uuid, targets):
    errs = []
    if not isinstance(obj, dict):
        return ["최상위가 객체가 아님"]
    if obj.get("uuid") != uuid:
        errs.append(f"uuid 불일치: {obj.get('uuid')!r}")
    ans = obj.get("answers")
    if not isinstance(ans, list):
        return errs + ["answers 없음"]
    need_q = TEXT_Q + ([3] if targets else [])
    seen_text = {a.get("q") for a in ans if isinstance(a, dict) and a.get("q") in TEXT_Q}
    for q in TEXT_Q:
        if q not in seen_text:
            errs.append(f"{q}번 문항 없음")
    if targets:
        got = {}
        for a in ans:
            if isinstance(a, dict) and a.get("q") == 3:
                got[a.get("target")] = a
        for t in targets:
            a = got.get(t)
            if a is None:
                errs.append(f"3번 문항 '{t}' 답 없음")
            elif not (a.get("benefit") and a.get("burden")):
                errs.append(f"3번 문항 '{t}'에 benefit 또는 burden 없음")
        extra = set(got) - set(targets)
        if extra:
            errs.append(f"3번 문항에 목록에 없는 target: {sorted(map(str, extra))}")
    for a in ans:
        if not isinstance(a, dict):
            errs.append("답이 객체가 아님"); continue
        q = a.get("q")
        if q not in need_q:
            errs.append(f"허용되지 않은 문항 번호: {q}")
            continue
        if "stance" in a:
            errs.append(f"{q}번 문항에 stance가 있음(v4에서 삭제된 필드)")
        if q in TEXT_Q and not a.get("text"):
            errs.append(f"{q}번 문항 text 없음")
        pb = a.get("profile_basis")
        if not isinstance(pb, list) or not pb:
            errs.append(f"{q}번 문항({a.get('target')}) profile_basis 없음")
            continue
        for b in pb:
            t = b.get("type") if isinstance(b, dict) else None
            if t not in TYPES:
                errs.append(f"{q}번 문항 profile_basis.type 허용 밖: {t!r}")
            elif t in ("명시", "추론") and not (b.get("attr") and b.get("value") not in (None, "")):
                errs.append(f"{q}번 문항 {t} 근거에 attr 또는 value 없음")
    need = len(TEXT_Q) + len(targets)
    if len([a for a in ans if isinstance(a, dict) and a.get("q") in need_q]) != need:
        errs.append(f"답 개수 {len(ans)} (기대 {need})")
    return errs


def to_lines(obj, run_id, stratum, targets):
    u = obj["uuid"]
    lines = []
    order = {t: i + 1 for i, t in enumerate(targets)}
    ans = sorted(obj["answers"], key=lambda a: (a["q"], order.get(a.get("target"), 0)))
    for a in ans:
        q = a["q"]
        rid = f"{run_id}-{u[:8]}-q{q}" + (f"-t{order[a['target']]}" if q == 3 else "")
        lines.append({
            "response_id": rid, "run_id": run_id, "synthetic": True, "label": "AI 생성 합성 데이터",
            "uuid": u, "stratum": stratum, "q": q,
            "target": a.get("target") if q == 3 else None,
            "text": a.get("text") if q != 3 else None,
            "benefit": a.get("benefit") if q == 3 else None,
            "burden": a.get("burden") if q == 3 else None,
            "profile_basis": a["profile_basis"],
        })
    return lines


def basis_mismatch(line, profile):
    out = []
    for b in line["profile_basis"]:
        if b.get("type") not in ("명시", "추론"):
            continue
        attr, val = b.get("attr"), b.get("value")
        if attr not in profile:
            out.append({"attr": attr, "value": val, "reason": "프로필에 없는 속성"})
        elif attr in DEMOGRAPHIC:
            if str(profile[attr]) != str(val):
                out.append({"attr": attr, "value": val, "reason": f"프로필 값은 {profile[attr]!r}"})
        else:
            pv = re.sub(r"\s+", "", str(profile[attr]))
            vv = re.sub(r"\s+", "", str(val))
            if vv not in pv:
                out.append({"attr": attr, "value": val, "reason": "프로필 원문에 그 구절이 없음"})
    return out


def main():
    utf8_stdout()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate"); v.add_argument("--file", required=True); v.add_argument("--uuid", required=True)
    v.add_argument("--targets", default="")
    s = sub.add_parser("save")
    for p in (s,):
        p.add_argument("--panel", required=True); p.add_argument("--responses-dir", required=True)
        p.add_argument("--targets", default=""); p.add_argument("--run-id", required=True)
        p.add_argument("--out", required=True); p.add_argument("--fail-out", required=True)
        p.add_argument("--min-valid", type=int, default=2)
    b = sub.add_parser("basis"); b.add_argument("--panel", required=True); b.add_argument("--jsonl", required=True)
    a = ap.parse_args()

    def tlist(x):
        return [t.strip() for t in x.split(",") if t.strip()]

    if a.cmd == "validate":
        raw = Path(a.file).read_text(encoding="utf-8")
        try:
            errs = validate(parse(raw), a.uuid, tlist(a.targets))
        except Exception as e:
            errs = [f"JSON으로 읽히지 않음: {e}"]
        print(json.dumps({"uuid": a.uuid, "ok": not errs, "errors": errs}, ensure_ascii=False))
        return 0 if not errs else 1

    if a.cmd == "save":
        out, fail = Path(a.out), Path(a.fail_out)
        for p in (out, fail):
            if p.exists():
                print(f"[중단] 출력 파일이 이미 있습니다: {p}")
                return 2
        panel = json.loads(Path(a.panel).read_text(encoding="utf-8"))
        targets = tlist(a.targets)
        rdir = Path(a.responses_dir)
        good, failed, fails = [], [], []
        valid_by_stratum = {}
        for p in panel["panel"]:
            u = p["uuid"]
            for att in sorted(rdir.glob(f"{u}.attempt*.json")):
                raw = att.read_text(encoding="utf-8")
                try:
                    e = validate(parse(raw), u, targets)
                except Exception as ex:
                    e = [f"JSON으로 읽히지 않음: {ex}"]
                if e:
                    fails.append({"uuid": u, "attempt": att.name, "errors": e, "raw": raw,
                                  "synthetic": True, "label": "AI 생성 합성 데이터"})
            f = rdir / f"{u}.json"
            if not f.exists():
                failed.append({"uuid": u, "stratum": p["stratum"], "reason": "응답 없음(시간 초과 등)"})
                continue
            raw = f.read_text(encoding="utf-8")
            try:
                obj = parse(raw)
                errs = validate(obj, u, targets)
            except Exception as ex:
                errs = [f"JSON으로 읽히지 않음: {ex}"]
            if errs:
                failed.append({"uuid": u, "stratum": p["stratum"], "reason": "; ".join(errs)})
                fails.append({"uuid": u, "attempt": f.name, "errors": errs, "raw": raw,
                              "synthetic": True, "label": "AI 생성 합성 데이터"})
                continue
            good += to_lines(obj, a.run_id, p["stratum"], targets)
            valid_by_stratum[p["stratum"]] = valid_by_stratum.get(p["stratum"], 0) + 1
        short = [s["name"] for s in panel["strata"] if s.get("required")
                 and valid_by_stratum.get(s["name"], 0) < a.min_valid]
        with open(out, "x", encoding="utf-8") as fo:
            for line in good:
                fo.write(json.dumps(line, ensure_ascii=False) + "\n")
        with open(fail, "x", encoding="utf-8") as fo:
            for line in fails:
                fo.write(json.dumps(line, ensure_ascii=False) + "\n")
        print(json.dumps({"saved_lines": len(good), "valid_by_stratum": valid_by_stratum,
                          "failed": failed, "required_strata_below_min": short,
                          "can_synthesize": not short}, ensure_ascii=False, indent=2))
        return 0 if not short else 4

    if a.cmd == "basis":
        panel = json.loads(Path(a.panel).read_text(encoding="utf-8"))
        prof = {p["uuid"]: p["profile"] for p in panel["panel"]}
        res = []
        for ln in Path(a.jsonl).read_text(encoding="utf-8").splitlines():
            line = json.loads(ln)
            mm = basis_mismatch(line, prof[line["uuid"]])
            if mm:
                res.append({"response_id": line["response_id"], "mismatch": mm})
        print(json.dumps({"근거 불일치": res, "건수": len(res)}, ensure_ascii=False, indent=2))
        return 0


if __name__ == "__main__":
    sys.exit(main())

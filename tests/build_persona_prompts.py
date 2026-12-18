"""오케스트레이터 보조: 패널 json + 구성안 md에서 persona 프롬프트를 조립한다(시험용).
프롬프트에는 persona 지시문, 프로필 1건, 기획 요약, 사업 목록, 질문지만 넣는다.
사용: python -I build_persona_prompts.py <persona.md> <구성안.md> <패널.json> <출력폴더>
"""
import io
import json
import re
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
agent_md, plan_md, panel_json, outdir = map(Path, sys.argv[1:5])
outdir.mkdir(parents=True, exist_ok=True)

body = agent_md.read_text(encoding="utf-8").split("---", 2)[2].strip()
plan = plan_md.read_text(encoding="utf-8")


def section(title_prefix):
    m = re.search(rf"^## {re.escape(title_prefix)}.*?$\n(.*?)(?=^## |\Z)", plan, re.S | re.M)
    return m.group(1).strip()


summary = section("2. 기획 요약")
targets = section("3. 사업 목록")
quest = section("4. 질문지 전문")
quest = "\n".join(l for l in quest.splitlines() if "--targets" not in l).strip()

panel = json.loads(panel_json.read_text(encoding="utf-8"))
ORDER = ["sex", "age", "marital_status", "family_type", "housing_type", "education_level",
         "occupation", "district", "province", "persona", "professional_persona", "family_persona",
         "cultural_background", "hobbies_and_interests"]
leaks = []
for p in panel["panel"]:
    prof = "\n".join(f"- {k}: {p['profile'][k]}" for k in ORDER)
    text = (f"{body}\n\n---\n\n## 너의 프로필 (uuid: {p['uuid']})\n{prof}\n\n"
            f"## 기획 요약\n{summary}\n\n## 사업 목록\n{targets}\n\n## 질문지\n{quest}\n\n"
            "위 반환 형식의 JSON 하나만 답한다. 도구를 쓰지 않는다.")
    if re.search(r"[A-Za-z]:\\|run_가상주제|00_기획|03_데이터|\.jsonl", text):
        leaks.append(p["uuid"])
    (outdir / f"{p['uuid']}.txt").write_text(text, encoding="utf-8")
print(json.dumps({"prompts": len(panel["panel"]), "path_leaks(T8)": leaks,
                  "chars": [len((outdir / f"{p['uuid']}.txt").read_text(encoding='utf-8')) for p in panel["panel"]]},
                 ensure_ascii=False))

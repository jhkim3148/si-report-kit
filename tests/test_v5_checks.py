"""v5 경계 사례 회귀검사. 실제 자료를 조회하거나 에이전트를 호출하지 않는다."""
import importlib.util
import unittest
from pathlib import Path


def module(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


confirm = module("check_confirm")
synth = module("check_synth")


def table(decision="채택", state="반영 완료", rnd="R2", evidence="실제자료.pdf p.3", memo="검토 완료", kind="추가 확인"):
    return "| " + " | ".join(confirm.HEADERS) + " |\n|" + "---|" * 7 + "\n| 제안 1 | " + " | ".join([kind, decision, state, rnd, evidence, memo]) + " |\n"


class ConfirmTests(unittest.TestCase):
    def ok(self, text):
        return confirm.check(text)["확정 가능"]

    def test_missing_table(self):
        self.assertFalse(self.ok("일반 문서"))

    def test_empty_table(self):
        self.assertFalse(self.ok("\n".join(table().splitlines()[:2])))

    def test_duplicate_table(self):
        self.assertFalse(self.ok(table() + "\n" + table()))

    def test_wrong_column_count(self):
        self.assertFalse(self.ok(table().replace("| 검토 완료 |", "|")))

    def test_undecided(self):
        self.assertFalse(self.ok(table(decision="", state="")))

    def test_rejected_applied(self):
        self.assertFalse(self.ok(table(decision="미채택")))

    def test_pending_applied(self):
        self.assertFalse(self.ok(table(decision="보류")))

    def test_checking(self):
        self.assertFalse(self.ok(table(state="확인 중", rnd="-")))

    def test_missing_evidence(self):
        self.assertFalse(self.ok(table(evidence="-")))

    def test_synthetic_evidence(self):
        self.assertFalse(self.ok(table(evidence="합성패널응답.jsonl")))

    def test_missing_round(self):
        self.assertFalse(self.ok(table(rnd="-")))

    def test_accepted_with_evidence(self):
        self.assertTrue(self.ok(table()))

    def test_expression_only(self):
        self.assertTrue(self.ok(table(kind="표현·구성", evidence="-")))

    def test_rejected_valid(self):
        self.assertTrue(self.ok(table(decision="미채택", state="해당 없음", rnd="-", evidence="-", memo="기획안 미반영 확인")))

    def test_pending_valid(self):
        self.assertTrue(self.ok(table(decision="보류", state="결정 대기", rnd="-", evidence="-", memo="미반영 확인; 남은 일: 작업일지 3번")))

    def test_deferred_requires_user(self):
        self.assertFalse(self.ok(table(state="처리 보류", rnd="-", memo="미반영; 남은 일 3번")))
        self.assertTrue(self.ok(table(state="처리 보류", rnd="-", memo="사용자 결정 기록 2번; 미반영; 남은 일 3번")))

    def test_not_applied_round_forbidden(self):
        self.assertFalse(self.ok(table(decision="미채택", state="해당 없음", memo="미반영")))


class SynthTests(unittest.TestCase):
    def run_check(self, text="사업의 우선순위를 검토하자", rid="261209-2-a1b2c3d4-q1", first="AI 생성 합성 데이터"):
        records = [{"response_id": "261209-2-a1b2c3d4-q1", "run_id": "261209-2"}]
        return synth.check(f"{first}\n## 1. 쟁점 목록\n{text}\n{rid}\n", records)

    def test_new_run_and_policy_priority(self):
        self.assertTrue(all(r[1] for r in self.run_check()))

    def test_short_id(self):
        self.assertFalse(all(r[1] for r in self.run_check(rid="a1b2c3d4-q1")))

    def test_wrong_run(self):
        self.assertFalse(all(r[1] for r in self.run_check(rid="261208-1-a1b2c3d4-q1")))

    def test_percentage(self):
        self.assertFalse(all(r[1] for r in self.run_check(text="70%가 지지")))

    def test_response_priority(self):
        self.assertFalse(all(r[1] for r in self.run_check(text="언급 빈도에 따라 정책 우선순위를 정했다")))

    def test_ranking(self):
        self.assertFalse(all(r[1] for r in self.run_check(text="응답에서 가장 많이 나온 사업을 선정")))

    def test_label_not_first(self):
        self.assertFalse(all(r[1] for r in self.run_check(first="제목\nAI 생성 합성 데이터")))


if __name__ == "__main__":
    unittest.main(verbosity=2)

"""persona 스크립트 공용 함수. 표준 라이브러리 + pyarrow만 쓴다."""
import io
import subprocess
import sys
from pathlib import Path

REQUIRED_COLUMNS = [
    "uuid", "persona", "professional_persona", "family_persona", "cultural_background",
    "hobbies_and_interests", "sex", "age", "marital_status", "family_type", "housing_type",
    "education_level", "occupation", "district", "province",
]
FILTER_COLUMNS = [
    "uuid", "sex", "age", "marital_status", "family_type", "housing_type",
    "education_level", "occupation", "district", "province",
]
DOWNLOAD_HELP = """데이터가 없습니다. 아래처럼 한 번 직접 내려받으세요(약 2GB, 자동으로 받지 않습니다).
  pip install -U huggingface_hub
  hf download nvidia/Nemotron-Personas-Korea --repo-type dataset --local-dir <PERSONA>
<PERSONA>는 Drive 동기화 폴더 밖의 로컬 경로로 두고 작업규칙.md 0절에 적습니다.
라이선스: CC BY 4.0(저작자 표시 필요)."""


def utf8_stdout():
    if hasattr(sys.stdout, "buffer"):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")


def parquet_files(persona_dir: Path):
    return sorted(p for p in persona_dir.rglob("*.parquet") if ".cache" not in p.parts)


def read_revision(persona_dir: Path):
    """revision.txt가 있으면 그 값, 없으면 hf download --local-dir가 남긴 메타데이터의 커밋 해시."""
    rev_file = persona_dir / "revision.txt"
    if rev_file.exists():
        v = rev_file.read_text(encoding="utf-8").strip()
        if v:
            return v
    meta_dir = persona_dir / ".cache" / "huggingface" / "download"
    if meta_dir.exists():
        hashes = set()
        for m in meta_dir.rglob("*.metadata"):
            first = m.read_text(encoding="utf-8").splitlines()[:1]
            if first and first[0].strip():
                hashes.add(first[0].strip())
        if len(hashes) == 1:
            return hashes.pop()
        if len(hashes) > 1:
            return "MIXED:" + ",".join(sorted(hashes))
    return None


def script_commit(path: Path):
    try:
        out = subprocess.run(["git", "-C", str(path.parent), "rev-parse", "HEAD"],
                             capture_output=True, text=True, timeout=10)
        if out.returncode == 0:
            return out.stdout.strip()
    except Exception:
        pass
    return "unknown(git 저장소 아님)"

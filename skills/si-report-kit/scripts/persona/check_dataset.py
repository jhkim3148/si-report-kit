"""<PERSONA> 폴더의 Nemotron-Personas-Korea 데이터를 점검한다.

종료 코드: 0 정상, 1 데이터 없음·컬럼 부족·revision 없음
자동으로 내려받지 않는다.

사용: python check_dataset.py --persona-dir <PERSONA>
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import DOWNLOAD_HELP, REQUIRED_COLUMNS, parquet_files, read_revision, utf8_stdout  # noqa: E402


def main():
    utf8_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("--persona-dir", required=True)
    args = ap.parse_args()
    d = Path(args.persona_dir)

    files = parquet_files(d) if d.exists() else []
    if not files:
        print(f"[없음] {d}에 parquet 파일이 없습니다.")
        print(DOWNLOAD_HELP)
        return 1

    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.dataset as ds

    dset = ds.dataset([str(f) for f in files], format="parquet")
    cols = dset.schema.names
    missing = [c for c in REQUIRED_COLUMNS if c not in cols]
    revision = read_revision(d)
    tbl = dset.to_table(columns=["age", "province"])
    age_mm = pc.min_max(tbl["age"]).as_py()
    seoul = pc.sum(pc.equal(tbl["province"], "서울")).as_py() or 0

    report = {
        "persona_dir": str(d),
        "parquet_files": len(files),
        "rows": tbl.num_rows,
        "columns": len(cols),
        "missing_columns": missing,
        "revision": revision,
        "age_min": age_mm["min"],
        "age_max": age_mm["max"],
        "seoul_rows": seoul,
        "pyarrow": pa.__version__,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))

    if missing:
        print(f"[오류] 필요한 컬럼이 없습니다: {missing}")
        return 1
    if not revision or revision.startswith("MIXED:"):
        print("[오류] 데이터 revision을 확인할 수 없습니다. hf download --local-dir로 받거나 "
              "<PERSONA>/revision.txt에 Hugging Face 커밋 해시를 적으세요.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

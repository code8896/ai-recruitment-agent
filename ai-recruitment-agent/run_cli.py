from __future__ import annotations

import argparse
from pathlib import Path

from recruitment_agent.export import dataframe_to_csv, result_to_dataframe, result_to_json
from recruitment_agent.pipeline import RecruitmentPipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="AI 招聘简历筛选 Agent CLI")
    parser.add_argument("--jd", required=True, help="岗位 JD txt 文件路径")
    parser.add_argument("--resumes", nargs="+", required=True, help="候选人简历路径，支持 txt/pdf/docx")
    parser.add_argument("--out", default="outputs", help="输出目录")
    args = parser.parse_args()

    jd_text = Path(args.jd).read_text(encoding="utf-8", errors="ignore")
    pipeline = RecruitmentPipeline()
    result = pipeline.analyze_files(jd_text, args.resumes)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    df = result_to_dataframe(result)
    (out_dir / "candidate_ranking.csv").write_text(dataframe_to_csv(df), encoding="utf-8-sig")
    (out_dir / "analysis_result.json").write_text(result_to_json(result), encoding="utf-8")

    print(df.to_string(index=False))
    print(f"\n结果已保存到：{out_dir.resolve()}")


if __name__ == "__main__":
    main()

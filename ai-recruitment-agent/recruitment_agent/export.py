from __future__ import annotations

import json
from io import StringIO

import pandas as pd

from .schemas import PipelineResult


def result_to_dataframe(result: PipelineResult) -> pd.DataFrame:
    rows = []
    for match in result.matches:
        profile = next((c for c in result.candidates if c.candidate_name == match.candidate_name), None)
        rows.append(
            {
                "候选人": match.candidate_name,
                "评分": match.score,
                "建议": match.recommendation,
                "邮箱": profile.email if profile else "",
                "电话": profile.phone if profile else "",
                "年限": profile.years_experience if profile else "",
                "匹配技能": ", ".join(match.matched_skills),
                "缺失技能": ", ".join(match.missing_skills),
                "优势": "；".join(match.strengths),
                "不足/风险": "；".join(match.weaknesses + match.risk_flags),
                "评分说明": match.rationale,
            }
        )
    return pd.DataFrame(rows)


def result_to_json(result: PipelineResult) -> str:
    return result.model_dump_json(indent=2, ensure_ascii=False)


def dataframe_to_csv(df: pd.DataFrame) -> str:
    buffer = StringIO()
    df.to_csv(buffer, index=False)
    return buffer.getvalue()

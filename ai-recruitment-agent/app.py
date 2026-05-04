from __future__ import annotations

import tempfile
from pathlib import Path

import streamlit as st

from recruitment_agent.export import dataframe_to_csv, result_to_dataframe, result_to_json
from recruitment_agent.parsers import read_resume_file
from recruitment_agent.pipeline import RecruitmentPipeline

st.set_page_config(page_title="AI 招聘简历筛选 Agent", page_icon="🤖", layout="wide")

st.title("🤖 AI 招聘简历筛选与面试题生成 Agent")
st.caption("输入 JD，上传多份简历，自动完成 JD 解析、简历结构化、匹配评分、候选人排序和面试题生成。")

with st.sidebar:
    st.header("使用说明")
    st.write("1. 在主区域粘贴岗位 JD。")
    st.write("2. 上传 .txt、.pdf 或 .docx 简历。")
    st.write("3. 点击开始分析，下载 CSV/JSON 结果。")
    st.divider()
    st.info("不配置 OPENAI_API_KEY 也能运行规则版 Demo；配置后会自动启用 LLM Agent。")

example_jd = """后端开发工程师 / AI 应用方向
岗位要求：
- 3 年以上 Python 后端开发经验，熟悉 FastAPI、PostgreSQL、Redis。
- 熟悉 LLM、RAG、Agent 工作流，有 OpenAI 或 LangChain 项目经验优先。
- 能独立设计接口、数据库表结构和异步任务流程。
- 熟悉 Docker、Linux、Git，有线上问题排查经验。
主要职责：
- 负责 AI 招聘产品的后端 API、简历解析流程和评分服务。
- 与前端和算法同学协作，提升系统稳定性和响应速度。
"""

jd_text = st.text_area("岗位 JD", value=example_jd, height=240)
uploaded_files = st.file_uploader(
    "上传候选人简历，可多选",
    type=["txt", "pdf", "docx"],
    accept_multiple_files=True,
)

if st.button("开始分析", type="primary", disabled=not jd_text.strip()):
    if not uploaded_files:
        st.warning("请至少上传一份简历。")
        st.stop()

    with st.spinner("Agent 正在解析和评估候选人，请稍等..."):
        resumes: dict[str, str] = {}
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            for uploaded in uploaded_files:
                file_path = tmp_path / uploaded.name
                file_path.write_bytes(uploaded.getvalue())
                try:
                    resumes[uploaded.name] = read_resume_file(file_path)
                except Exception as exc:
                    st.error(f"读取 {uploaded.name} 失败：{exc}")

        pipeline = RecruitmentPipeline()
        result = pipeline.analyze_texts(jd_text, resumes)
        df = result_to_dataframe(result)

    st.success("分析完成")

    st.subheader("岗位需求解析")
    col1, col2, col3 = st.columns(3)
    col1.metric("岗位", result.job.role)
    col2.metric("最低年限", f"{result.job.min_years_experience:g} 年")
    col3.metric("核心技能数", len(result.job.must_have_skills))
    st.write("**核心技能：**", ", ".join(result.job.must_have_skills) or "未识别")
    st.write("**职责摘要：**", "；".join(result.job.responsibilities) or result.job.summary)

    st.subheader("候选人排序")
    st.dataframe(df, use_container_width=True, hide_index=True)

    csv_data = dataframe_to_csv(df)
    json_data = result_to_json(result)
    col_download_1, col_download_2 = st.columns(2)
    col_download_1.download_button("下载 CSV 排序表", data=csv_data, file_name="candidate_ranking.csv", mime="text/csv")
    col_download_2.download_button("下载 JSON 全量结果", data=json_data, file_name="analysis_result.json", mime="application/json")

    st.subheader("候选人详情与面试题")
    for match in result.matches:
        with st.expander(f"{match.candidate_name}｜{match.score} 分｜{match.recommendation}", expanded=match.score >= 70):
            st.write("**评分说明：**", match.rationale)
            st.write("**优势：**", "；".join(match.strengths) or "暂无")
            st.write("**不足/风险：**", "；".join(match.weaknesses + match.risk_flags) or "暂无")
            st.write("**证据片段：**")
            for evidence in match.evidence:
                st.code(evidence)
            st.write("**建议面试问题：**")
            for idx, question in enumerate(match.interview_questions, start=1):
                st.write(f"{idx}. {question}")

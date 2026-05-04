from recruitment_agent.pipeline import RecruitmentPipeline


def test_pipeline_runs_with_sample_texts():
    jd = "Python FastAPI Redis 3 年以上 LLM RAG Agent Docker Linux"
    resumes = {
        "candidate.txt": "王同学 Python FastAPI Redis Docker Linux 4 年经验，做过 LLM RAG Agent 项目。邮箱 test@example.com"
    }
    result = RecruitmentPipeline().analyze_texts(jd, resumes)
    assert result.matches
    assert result.matches[0].score >= 50
    assert result.matches[0].interview_questions

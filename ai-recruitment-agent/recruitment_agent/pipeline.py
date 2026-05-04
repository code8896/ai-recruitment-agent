from __future__ import annotations

from pathlib import Path
from typing import Iterable

from .agents import InterviewAgent, JDParserAgent, MatchingAgent, QualityCheckAgent, ResumeParserAgent
from .config import load_settings
from .llm import LLMClient
from .parsers import read_resume_file
from .schemas import PipelineResult


class RecruitmentPipeline:
    def __init__(self):
        settings = load_settings()
        self.llm = LLMClient(settings.openai_api_key, settings.openai_model)
        self.jd_agent = JDParserAgent(self.llm)
        self.resume_agent = ResumeParserAgent(self.llm)
        self.matching_agent = MatchingAgent(self.llm)
        self.interview_agent = InterviewAgent(self.llm)
        self.qc_agent = QualityCheckAgent()

    def analyze_texts(self, jd_text: str, resumes: dict[str, str]) -> PipelineResult:
        job = self.jd_agent.run(jd_text)
        candidates = []
        matches = []

        for filename, resume_text in resumes.items():
            fallback_name = Path(filename).stem
            candidate = self.resume_agent.run(resume_text, fallback_name=fallback_name)
            match = self.matching_agent.run(job, candidate, resume_text)
            questions = self.interview_agent.run(job, candidate, match)
            match.interview_questions = questions
            match = self.qc_agent.run(match, candidate)
            candidates.append(candidate)
            matches.append(match)

        matches.sort(key=lambda item: item.score, reverse=True)
        return PipelineResult(job=job, candidates=candidates, matches=matches)

    def analyze_files(self, jd_text: str, resume_paths: Iterable[str | Path]) -> PipelineResult:
        resumes = {Path(p).name: read_resume_file(p) for p in resume_paths}
        return self.analyze_texts(jd_text, resumes)

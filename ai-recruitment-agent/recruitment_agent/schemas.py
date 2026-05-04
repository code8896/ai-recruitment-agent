from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


class JobRequirement(BaseModel):
    role: str = Field(default="未识别岗位")
    seniority: str = Field(default="未指定")
    summary: str = Field(default="")
    must_have_skills: list[str] = Field(default_factory=list)
    nice_to_have_skills: list[str] = Field(default_factory=list)
    min_years_experience: float = Field(default=0)
    responsibilities: list[str] = Field(default_factory=list)
    hard_requirements: list[str] = Field(default_factory=list)


class CandidateProfile(BaseModel):
    candidate_name: str = Field(default="未知候选人")
    email: str = Field(default="")
    phone: str = Field(default="")
    skills: list[str] = Field(default_factory=list)
    years_experience: float = Field(default=0)
    education: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    work_experience: list[str] = Field(default_factory=list)
    risk_flags: list[str] = Field(default_factory=list)
    evidence_snippets: list[str] = Field(default_factory=list)


class MatchResult(BaseModel):
    candidate_name: str
    score: int = Field(ge=0, le=100)
    recommendation: Literal["强烈推荐", "推荐面试", "待定", "不推荐"]
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    risk_flags: list[str] = Field(default_factory=list)
    rationale: str = Field(default="")
    evidence: list[str] = Field(default_factory=list)
    interview_questions: list[str] = Field(default_factory=list)


class PipelineResult(BaseModel):
    job: JobRequirement
    candidates: list[CandidateProfile]
    matches: list[MatchResult]

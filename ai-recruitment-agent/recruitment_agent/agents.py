from __future__ import annotations

import re
from collections import Counter

from pydantic import ValidationError

from .llm import LLMClient
from .schemas import CandidateProfile, JobRequirement, MatchResult

COMMON_SKILLS = [
    "Python", "Java", "Go", "C++", "JavaScript", "TypeScript", "React", "Vue", "Node.js",
    "Django", "Flask", "FastAPI", "Spring", "MySQL", "PostgreSQL", "MongoDB", "Redis",
    "Docker", "Kubernetes", "AWS", "Azure", "GCP", "Linux", "Git", "CI/CD", "Terraform",
    "Machine Learning", "Deep Learning", "NLP", "LLM", "RAG", "LangChain", "Agent", "OpenAI",
    "Pandas", "NumPy", "Spark", "Kafka", "Airflow", "Tableau", "Power BI", "SQL",
    "A/B Test", "Data Analysis", "Product Management", "Figma", "SEO", "SEM",
]

EDU_KEYWORDS = ["本科", "硕士", "博士", "学士", "研究生", "Bachelor", "Master", "PhD", "大学", "学院"]


def normalize_skill(skill: str) -> str:
    return skill.strip().replace("／", "/")


def find_skills(text: str) -> list[str]:
    lower = text.lower()
    found = []
    for skill in COMMON_SKILLS:
        if skill.lower() in lower:
            found.append(skill)
    # 额外提取一些以逗号分隔的中文技能短语
    extra_patterns = [r"技能[:：]\s*([^\n]+)", r"技术栈[:：]\s*([^\n]+)"]
    for pattern in extra_patterns:
        for match in re.findall(pattern, text, flags=re.I):
            for item in re.split(r"[,，/、|；;]", match):
                item = item.strip()
                if 1 < len(item) <= 30:
                    found.append(item)
    return sorted(set(normalize_skill(s) for s in found if s.strip()))


def infer_years(text: str) -> float:
    candidates: list[float] = []
    patterns = [
        r"(\d+(?:\.\d+)?)\s*年(?:以上)?(?:[^，。\n]{0,12})?(?:工作|开发|项目|经验)",
        r"(\d+(?:\.\d+)?)\s*年(?:以上)?",
        r"(\d+(?:\.\d+)?)\+?\s*years?(?:\s+of)?(?:\s+[^,.\n]{0,20})?(?:experience|exp)?",
        r"经验\s*(\d+(?:\.\d+)?)\s*年",
    ]
    for pattern in patterns:
        for value in re.findall(pattern, text, flags=re.I):
            try:
                candidates.append(float(value))
            except ValueError:
                pass
    return max(candidates) if candidates else 0


def extract_email(text: str) -> str:
    match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    return match.group(0) if match else ""


def extract_phone(text: str) -> str:
    match = re.search(r"(?:\+?86[-\s]?)?1[3-9]\d{9}", text)
    if match:
        return match.group(0)
    match = re.search(r"\+?\d[\d\s\-()]{7,}\d", text)
    return match.group(0) if match else ""


def guess_name(text: str, fallback: str) -> str:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    for line in lines[:8]:
        if any(token in line.lower() for token in ["email", "phone", "电话", "邮箱", "简历", "resume"]):
            continue
        if 2 <= len(line) <= 24 and not re.search(r"[@:：/\\]", line):
            return line
    return fallback


def pick_lines(text: str, keywords: list[str], limit: int = 5) -> list[str]:
    lines = [re.sub(r"\s+", " ", l).strip() for l in text.splitlines()]
    picked = []
    for line in lines:
        if len(line) < 6:
            continue
        if any(k.lower() in line.lower() for k in keywords):
            picked.append(line[:220])
        if len(picked) >= limit:
            break
    return picked


class JDParserAgent:
    def __init__(self, llm: LLMClient):
        self.llm = llm

    def run(self, jd_text: str) -> JobRequirement:
        schema = JobRequirement().model_dump()
        data = self.llm.complete_json(
            "你是资深招聘负责人，擅长从岗位 JD 中抽取结构化招聘需求。",
            jd_text,
            schema,
        )
        if data:
            try:
                return JobRequirement(**data)
            except ValidationError:
                pass
        return self._heuristic(jd_text)

    def _heuristic(self, jd_text: str) -> JobRequirement:
        lines = [l.strip() for l in jd_text.splitlines() if l.strip()]
        role = lines[0][:50] if lines else "未识别岗位"
        skills = find_skills(jd_text)
        years = infer_years(jd_text)
        responsibilities = pick_lines(jd_text, ["负责", "参与", "设计", "搭建", "优化", "develop", "build"], 6)
        hard_requirements = pick_lines(jd_text, ["必须", "要求", "熟悉", "精通", "required", "must"], 6)
        return JobRequirement(
            role=role,
            seniority="根据 JD 自动判断",
            summary=(jd_text[:220] + "...") if len(jd_text) > 220 else jd_text,
            must_have_skills=skills[:10],
            nice_to_have_skills=skills[10:18],
            min_years_experience=years,
            responsibilities=responsibilities,
            hard_requirements=hard_requirements,
        )


class ResumeParserAgent:
    def __init__(self, llm: LLMClient):
        self.llm = llm

    def run(self, resume_text: str, fallback_name: str) -> CandidateProfile:
        schema = CandidateProfile(candidate_name=fallback_name).model_dump()
        data = self.llm.complete_json(
            "你是招聘简历解析 Agent。只根据简历原文抽取事实，不要编造。",
            resume_text,
            schema,
        )
        if data:
            try:
                if not data.get("candidate_name") or data.get("candidate_name") == "未知候选人":
                    data["candidate_name"] = fallback_name
                return CandidateProfile(**data)
            except ValidationError:
                pass
        return self._heuristic(resume_text, fallback_name)

    def _heuristic(self, resume_text: str, fallback_name: str) -> CandidateProfile:
        skills = find_skills(resume_text)
        education = pick_lines(resume_text, EDU_KEYWORDS, 5)
        projects = pick_lines(resume_text, ["项目", "project", "系统", "平台", "agent", "模型", "数据"], 6)
        work = pick_lines(resume_text, ["工作", "实习", "公司", "负责", "开发", "优化", "experience"], 6)
        risk_flags = []
        if len(resume_text) < 300:
            risk_flags.append("简历内容较短，信息不足")
        if not skills:
            risk_flags.append("未识别到明确技能栈")
        snippets = []
        for skill in skills[:5]:
            lines = pick_lines(resume_text, [skill], 1)
            snippets.extend(lines)
        return CandidateProfile(
            candidate_name=guess_name(resume_text, fallback_name),
            email=extract_email(resume_text),
            phone=extract_phone(resume_text),
            skills=skills,
            years_experience=infer_years(resume_text),
            education=education,
            projects=projects,
            work_experience=work,
            risk_flags=risk_flags,
            evidence_snippets=snippets[:6],
        )


class MatchingAgent:
    def __init__(self, llm: LLMClient):
        self.llm = llm

    def run(self, job: JobRequirement, candidate: CandidateProfile, resume_text: str) -> MatchResult:
        schema = MatchResult(candidate_name=candidate.candidate_name, score=70, recommendation="待定").model_dump()
        user_prompt = f"""
岗位需求 JSON：
{job.model_dump_json(ensure_ascii=False)}

候选人结构化简历 JSON：
{candidate.model_dump_json(ensure_ascii=False)}

简历原文：
{resume_text[:6000]}
""".strip()
        data = self.llm.complete_json(
            "你是招聘匹配评估 Agent。请基于证据给候选人与 JD 的匹配评分，禁止无依据推断。",
            user_prompt,
            schema,
        )
        if data:
            try:
                return MatchResult(**data)
            except ValidationError:
                pass
        return self._heuristic(job, candidate)

    def _heuristic(self, job: JobRequirement, candidate: CandidateProfile) -> MatchResult:
        required = {s.lower(): s for s in job.must_have_skills}
        candidate_skills = {s.lower(): s for s in candidate.skills}

        matched = [required[k] for k in required if k in candidate_skills]
        missing = [required[k] for k in required if k not in candidate_skills]

        skill_score = 0 if not required else round(60 * len(matched) / max(len(required), 1))
        years_score = 20 if candidate.years_experience >= job.min_years_experience else round(
            20 * min(candidate.years_experience / max(job.min_years_experience, 1), 1)
        )
        project_score = min(15, 3 * len(candidate.projects))
        evidence_score = min(5, len(candidate.evidence_snippets))
        penalty = 5 * len(candidate.risk_flags)
        score = max(0, min(100, int(skill_score + years_score + project_score + evidence_score - penalty)))

        if score >= 85:
            recommendation = "强烈推荐"
        elif score >= 70:
            recommendation = "推荐面试"
        elif score >= 50:
            recommendation = "待定"
        else:
            recommendation = "不推荐"

        strengths = []
        if matched:
            strengths.append(f"匹配核心技能：{', '.join(matched[:8])}")
        if candidate.years_experience:
            strengths.append(f"识别到约 {candidate.years_experience:g} 年相关经验")
        if candidate.projects:
            strengths.append("简历中包含项目/系统建设经历")

        weaknesses = []
        if missing:
            weaknesses.append(f"缺少或未明确体现：{', '.join(missing[:8])}")
        if candidate.years_experience < job.min_years_experience:
            weaknesses.append("年限低于 JD 最低要求或未明确体现")

        rationale = (
            f"规则评分：技能 {skill_score}/60，年限 {years_score}/20，项目 {project_score}/15，"
            f"证据 {evidence_score}/5，风险扣分 {penalty}。"
        )

        return MatchResult(
            candidate_name=candidate.candidate_name,
            score=score,
            recommendation=recommendation,
            matched_skills=matched,
            missing_skills=missing,
            strengths=strengths or ["简历中存在部分与岗位相关的信息"],
            weaknesses=weaknesses,
            risk_flags=candidate.risk_flags,
            rationale=rationale,
            evidence=candidate.evidence_snippets[:6],
            interview_questions=[],
        )


class InterviewAgent:
    def __init__(self, llm: LLMClient):
        self.llm = llm

    def run(self, job: JobRequirement, candidate: CandidateProfile, match: MatchResult) -> list[str]:
        schema = {"interview_questions": ["问题1", "问题2", "问题3", "问题4", "问题5"]}
        user_prompt = f"""
岗位：{job.model_dump_json(ensure_ascii=False)}
候选人：{candidate.model_dump_json(ensure_ascii=False)}
匹配结果：{match.model_dump_json(ensure_ascii=False)}
请生成 6 个面试问题：技术题、项目追问、风险核验、行为面试各覆盖一些。
""".strip()
        data = self.llm.complete_json(
            "你是面试官 Agent，擅长根据 JD 和简历生成针对性问题。",
            user_prompt,
            schema,
        )
        if data and isinstance(data.get("interview_questions"), list):
            return [str(q) for q in data["interview_questions"][:8] if str(q).strip()]
        return self._heuristic(job, candidate, match)

    def _heuristic(self, job: JobRequirement, candidate: CandidateProfile, match: MatchResult) -> list[str]:
        questions = []
        for skill in match.matched_skills[:3]:
            questions.append(f"请结合一个真实项目，说明你如何使用 {skill} 解决具体问题？遇到的最大技术难点是什么？")
        for skill in match.missing_skills[:2]:
            questions.append(f"JD 中要求 {skill}，你的简历中没有明显体现。请说明你是否有相关经验，达到什么程度？")
        if candidate.projects:
            questions.append(f"请详细讲一个你最有代表性的项目：背景、你的职责、技术方案、结果指标分别是什么？")
        questions.append("当业务需求不清晰但交付时间很紧时，你通常如何拆解问题并推动落地？")
        questions.append("请举例说明你如何处理线上故障、性能瓶颈或跨团队协作冲突。")
        return questions[:8]


class QualityCheckAgent:
    def run(self, result: MatchResult, candidate: CandidateProfile) -> MatchResult:
        # 简单质检：没有证据时降低推荐强度，避免看起来过度肯定。
        if not result.evidence and candidate.evidence_snippets:
            result.evidence = candidate.evidence_snippets[:4]
        if not result.evidence and result.score > 75:
            result.score = 75
            result.risk_flags.append("缺少可核验证据，已自动下调评分")
            result.recommendation = "推荐面试" if result.score >= 70 else "待定"

        # 去重清洗
        result.risk_flags = _dedupe(result.risk_flags)
        result.strengths = _dedupe(result.strengths)
        result.weaknesses = _dedupe(result.weaknesses)
        result.evidence = _dedupe(result.evidence)
        result.interview_questions = _dedupe(result.interview_questions)
        return result


def _dedupe(items: list[str]) -> list[str]:
    seen = set()
    output = []
    for item in items:
        clean = str(item).strip()
        if clean and clean not in seen:
            seen.add(clean)
            output.append(clean)
    return output

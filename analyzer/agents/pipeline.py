import os

from pydantic import BaseModel, Field
from google.adk.agents import LlmAgent, SequentialAgent

from .tools import calculate_ats_overlap, extract_tech_keywords

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


class GapAnalysisOutput(BaseModel):
    ats_match_score: int = Field(
        ge=0,
        le=100,
        description="ATS match percentage from 0 to 100.",
    )
    matched_skills: list[str] = Field(
        default_factory=list,
        description="Normalized technical skills present in both resume and job description.",
    )
    missing_skills: list[str] = Field(
        default_factory=list,
        description="Normalized technical skills required by the job description but missing from the resume.",
    )
    resume_improvement_tips: list[str] = Field(
        default_factory=list,
        description="Concrete, actionable bullet points to improve the candidate's resume for this role.",
    )


class PrepMilestoneItem(BaseModel):
    day_number: int = Field(ge=1, le=5, description="Day index from 1 to 5.")
    topic: str = Field(description="Focused study topic for this day.")
    skill_tag: str = Field(description="Primary skill or technology tag addressed on this day.")
    interview_question: str = Field(description="Realistic technical interview question.")
    model_answer: str = Field(description="Clear, structured model answer for the question.")


class PrepRoadmapOutput(BaseModel):
    milestones: list[PrepMilestoneItem] = Field(
        description="Ordered 5-day interview preparation roadmap (day_number 1 through 5)."
    )


gap_analyzer_agent = LlmAgent(
    name="gap_analyzer_agent",
    model=GEMINI_MODEL,
    description="Extracts technical skills from resume and JD, computes ATS match score, and gives resume tips.",
    instruction=(
        "You are an expert Technical Recruiter and ATS Resume Analyzer.\n"
        "1. Call `extract_tech_keywords` on the candidate's resume text.\n"
        "2. Call `extract_tech_keywords` on the job description text.\n"
        "3. Call `calculate_ats_overlap` with the extracted `resume_skills` and `jd_skills`.\n"
        "4. Use the exact `ats_match_score`, `matched_skills`, and `missing_skills` from `calculate_ats_overlap`.\n"
        "5. Provide 4 to 6 specific, high-impact `resume_improvement_tips` tailored to the target role, "
        "missing skills, and measurable project outcomes.\n"
        "Return only valid JSON matching the GapAnalysisOutput schema."
    ),
    tools=[extract_tech_keywords, calculate_ats_overlap],
    output_schema=GapAnalysisOutput,
    output_key="gap_analysis_result",
)


interview_prep_agent = LlmAgent(
    name="interview_prep_agent",
    model=GEMINI_MODEL,
    description="Creates a 5-day interview preparation roadmap with questions and model answers.",
    instruction=(
        "You are a Senior Technical Interview Coach.\n"
        "Read the gap analysis from session state:\n"
        "{gap_analysis_result}\n\n"
        "Design a structured 5-day interview preparation roadmap (`day_number` 1 to 5) "
        "prioritizing the candidate's `missing_skills` first, then reinforcing core `matched_skills` "
        "relevant to the target role.\n"
        "For each day (1 through 5), provide:\n"
        "- `day_number`: integer 1..5\n"
        "- `topic`: concise, practical study focus\n"
        "- `skill_tag`: single primary skill name\n"
        "- `interview_question`: realistic technical or system design interview question\n"
        "- `model_answer`: thorough, interview-ready model answer\n"
        "Return exactly 5 milestones in JSON matching PrepRoadmapOutput."
    ),
    output_schema=PrepRoadmapOutput,
    output_key="prep_roadmap_result",
)


hireflow_orchestrator = SequentialAgent(
    name="hireflow_orchestrator",
    description="Orchestrates ATS gap analysis followed by 5-day interview preparation roadmap generation.",
    sub_agents=[gap_analyzer_agent, interview_prep_agent],
)

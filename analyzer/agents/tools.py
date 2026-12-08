import re
from typing import Iterable

# Canonical skill name -> regex patterns for matching variants in resumes and JDs.
SKILL_PATTERNS: dict[str, list[str]] = {
    "Python": [r"\bpython\b", r"\bpy\b"],
    "Django": [r"\bdjango\b"],
    "DRF": [r"\bdrf\b", r"\bdjango\s+rest\s+framework\b", r"\bdjango-rest-framework\b"],
    "FastAPI": [r"\bfastapi\b", r"\bfast\s+api\b"],
    "Flask": [r"\bflask\b"],
    "SQL": [r"\bsql\b"],
    "MySQL": [r"\bmysql\b"],
    "PostgreSQL": [r"\bpostgres(?:ql)?\b"],
    "SQLite": [r"\bsqlite3?\b"],
    "Redis": [r"\bredis\b"],
    "Celery": [r"\bcelery\b"],
    "React": [r"\breact(?:\.js|js)?\b"],
    "Next.js": [r"\bnext(?:\.js|js)\b"],
    "JS": [r"\bjavascript\b", r"\bjs\b", r"\becmascript\b"],
    "TypeScript": [r"\btypescript\b", r"\bts\b"],
    "HTML": [r"\bhtml5?\b"],
    "CSS": [r"\bcss3?\b"],
    "Tailwind CSS": [r"\btailwind(?:\s*css)?\b"],
    "Docker": [r"\bdocker\b"],
    "Kubernetes": [r"\bkubernetes\b", r"\bk8s\b"],
    "REST API": [r"\brest(?:ful)?\s*apis?\b", r"\brest\b"],
    "GraphQL": [r"\bgraphql\b"],
    "LLMs": [r"\bllms?\b", r"\blarge\s+language\s+models?\b", r"\bgemini\b", r"\bopenai\b"],
    "RAG": [r"\brag\b", r"\bretrieval[-\s]+augmented\s+generation\b"],
    "Google ADK": [r"\bgoogle\s+adk\b", r"\badk\b", r"\bagent\s+development\s+kit\b"],
    "LangChain": [r"\blangchain\b"],
    "OOPs": [r"\boops?\b", r"\bobject[-\s]+oriented\s+programming\b"],
    "DSA": [r"\bdsa\b", r"\bdata\s+structures(?:\s+and\s+algorithms)?\b"],
    "System Design": [r"\bsystem\s+design\b", r"\bdistributed\s+systems\b"],
    "ML": [r"\bmachine\s+learning\b", r"\bml\b", r"\bscikit-learn\b", r"\bsklearn\b"],
    "Deep Learning": [r"\bdeep\s+learning\b", r"\bpytorch\b", r"\btensorflow\b"],
    "Git": [r"\bgit\b", r"\bgithub\b", r"\bgitlab\b"],
    "CI/CD": [r"\bci/cd\b", r"\bgithub\s+actions\b", r"\bjenkins\b"],
    "AWS": [r"\baws\b", r"\bamazon\s+web\s+services\b"],
    "GCP": [r"\bgcp\b", r"\bgoogle\s+cloud(?:\s+platform)?\b"],
    "Linux": [r"\blinux\b", r"\bbash\b"],
    "Pytest": [r"\bpytest\b", r"\bunittest\b"],
}

CANONICAL_LOOKUP: dict[str, str] = {
    canonical.lower(): canonical for canonical in SKILL_PATTERNS
}
CANONICAL_LOOKUP.update(
    {
        "django rest framework": "DRF",
        "javascript": "JS",
        "ts": "TypeScript",
        "k8s": "Kubernetes",
        "large language models": "LLMs",
        "large language model": "LLMs",
        "llm": "LLMs",
        "retrieval augmented generation": "RAG",
        "adk": "Google ADK",
        "object oriented programming": "OOPs",
        "oop": "OOPs",
        "data structures and algorithms": "DSA",
        "machine learning": "ML",
        "postgres": "PostgreSQL",
        "tailwind": "Tailwind CSS",
        "restful api": "REST API",
        "rest apis": "REST API",
    }
)


def _normalize_skill_name(skill: str) -> str:
    cleaned = re.sub(r"\s+", " ", skill.strip())
    if not cleaned:
        return ""
    return CANONICAL_LOOKUP.get(cleaned.lower(), cleaned)


def _dedupe_skills(skills: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for raw in skills:
        normalized = _normalize_skill_name(str(raw))
        if not normalized:
            continue
        key = normalized.lower()
        if key not in seen:
            seen.add(key)
            result.append(normalized)
    return result


def extract_tech_keywords(text: str) -> dict:
    """
    Extract normalized technical skills from resume or job description text.

    Args:
        text: Raw resume text or job description text.

    Returns:
        A dictionary containing normalized `skills` and `count`.
    """
    if not text or not text.strip():
        return {"skills": [], "count": 0}

    found_skills: list[str] = []
    for canonical, patterns in SKILL_PATTERNS.items():
        if any(re.search(pattern, text, flags=re.IGNORECASE) for pattern in patterns):
            found_skills.append(canonical)

    return {"skills": found_skills, "count": len(found_skills)}


def calculate_ats_overlap(resume_skills: list[str], jd_skills: list[str]) -> dict:
    """
    Calculate ATS match percentage, matched skills, and missing skills.

    Args:
        resume_skills: List of technical skills extracted from the candidate's resume.
        jd_skills: List of technical skills extracted from the job description.

    Returns:
        Dictionary with `ats_match_score`, `matched_skills`, `missing_skills`,
        `matched_count`, and `jd_skill_count`.
    """
    normalized_resume = _dedupe_skills(resume_skills or [])
    normalized_jd = _dedupe_skills(jd_skills or [])

    resume_keys = {skill.lower() for skill in normalized_resume}
    matched_skills = [s for s in normalized_jd if s.lower() in resume_keys]
    missing_skills = [s for s in normalized_jd if s.lower() not in resume_keys]

    if normalized_jd:
        ats_match_score = round((len(matched_skills) / len(normalized_jd)) * 100)
    else:
        ats_match_score = 0

    return {
        "ats_match_score": ats_match_score,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "matched_count": len(matched_skills),
        "jd_skill_count": len(normalized_jd),
    }

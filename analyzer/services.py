import asyncio
import json
import os
import re
import uuid
from typing import Any

from django.conf import settings
from google.adk.runners import InMemoryRunner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from pydantic import BaseModel

from .agents.pipeline import (
    GapAnalysisOutput,
    PrepRoadmapOutput,
    hireflow_orchestrator,
)

APP_NAME = "hireflow_ai"
PLACEHOLDER_KEYS = {"", "your_api_key_here", "replace_with_your_gemini_api_key"}


class MissingGeminiAPIKeyError(RuntimeError):
    """Raised when GEMINI_API_KEY is missing or still set to a placeholder."""


class PipelineExecutionError(RuntimeError):
    """Raised when the Google ADK pipeline fails or returns invalid output."""


def _ensure_api_key() -> str:
    api_key = getattr(settings, "GEMINI_API_KEY", "") or os.getenv("GEMINI_API_KEY", "")
    api_key = api_key.strip()
    if api_key.lower() in PLACEHOLDER_KEYS:
        raise MissingGeminiAPIKeyError(
            "GEMINI_API_KEY is not configured. Please set a valid Gemini API key in your .env file."
        )
    os.environ["GEMINI_API_KEY"] = api_key
    return api_key


def _parse_json_payload(raw_value: Any) -> dict[str, Any]:
    """Safely parse dict, Pydantic model, or JSON/markdown-fenced string."""
    if raw_value is None:
        return {}
    if isinstance(raw_value, BaseModel):
        return raw_value.model_dump()
    if isinstance(raw_value, dict):
        return raw_value
    if isinstance(raw_value, str):
        cleaned = raw_value.strip()
        fence_match = re.search(r"```(?:json)?\s*(.*?)\s*```", cleaned, flags=re.DOTALL)
        if fence_match:
            cleaned = fence_match.group(1).strip()
        try:
            parsed = json.loads(cleaned)
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            return {}
    return {}


async def _execute_adk_pipeline_async(prompt: str) -> dict[str, Any]:
    session_service = InMemorySessionService()
    runner = InMemoryRunner(
        agent=hireflow_orchestrator,
        app_name=APP_NAME,
    )
    # Attach explicit InMemorySessionService if runner allows, or use runner's session_service
    active_session_service = runner.session_service or session_service

    user_id = f"candidate-{uuid.uuid4().hex[:8]}"
    session = await active_session_service.create_session(
        app_name=APP_NAME,
        user_id=user_id,
    )

    content = types.Content(
        role="user",
        parts=[types.Part(text=prompt)],
    )

    async for _event in runner.run_async(
        user_id=user_id,
        session_id=session.id,
        new_message=content,
    ):
        pass

    final_session = await active_session_service.get_session(
        app_name=APP_NAME,
        user_id=user_id,
        session_id=session.id,
    )
    if final_session is None:
        raise PipelineExecutionError("ADK session could not be retrieved after execution.")

    raw_gap = final_session.state.get("gap_analysis_result")
    raw_prep = final_session.state.get("prep_roadmap_result")

    gap_dict = _parse_json_payload(raw_gap)
    prep_dict = _parse_json_payload(raw_prep)

    if not gap_dict:
        raise PipelineExecutionError("Gap analyzer agent did not produce valid structured output.")
    if not prep_dict or not prep_dict.get("milestones"):
        raise PipelineExecutionError("Interview prep agent did not produce valid 5-day milestones.")

    validated_gap = GapAnalysisOutput.model_validate(gap_dict)
    validated_prep = PrepRoadmapOutput.model_validate(prep_dict)

    milestones = sorted(
        [m.model_dump() for m in validated_prep.milestones],
        key=lambda item: item["day_number"],
    )[:5]

    return {
        "gap_analysis": validated_gap.model_dump(),
        "milestones": milestones,
    }


def run_hireflow_pipeline(
    *,
    full_name: str,
    target_role: str,
    resume_text: str,
    company_name: str,
    role_title: str,
    job_description: str,
) -> dict[str, Any]:
    """Run the HireFlow SequentialAgent pipeline synchronously for Django views."""
    _ensure_api_key()

    prompt = (
        f"Candidate Name: {full_name}\n"
        f"Target Role: {target_role}\n"
        f"Company: {company_name}\n"
        f"Applying For: {role_title}\n\n"
        f"=== RESUME TEXT ===\n{resume_text}\n\n"
        f"=== JOB DESCRIPTION ===\n{job_description}\n"
    )

    try:
        return asyncio.run(_execute_adk_pipeline_async(prompt))
    except (MissingGeminiAPIKeyError, PipelineExecutionError):
        raise
    except Exception as exc:
        raise PipelineExecutionError(f"ADK pipeline execution failed: {exc}") from exc

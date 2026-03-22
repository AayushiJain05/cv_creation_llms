"""
resume_tailorer.py - Resume Tailoring & Generation Module
==========================================================
Uses the LLM to align the candidate's experience with job requirements,
generate ATS-optimized CV content, and provide compatibility feedback.
"""

import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import (
    TAILOR_RESUME_PROMPT,
    REFINE_SECTION_PROMPT,
    ATS_REVIEW_PROMPT,
)
from modules.llm_engine import LLMEngine


class ResumeTailorer:
    """Tailors a parsed resume to a target job description using an LLM."""

    def __init__(self, llm_engine: LLMEngine = None):
        self.llm = llm_engine or LLMEngine()

    def tailor(self, candidate_data: dict, job_data: dict) -> dict:
        """
        Generate a tailored resume from candidate info + job requirements.
        Returns a structured JSON with the rewritten, ATS-friendly content.
        """
        result = self.llm.invoke_json(
            TAILOR_RESUME_PROMPT,
            {
                "candidate_json": json.dumps(candidate_data, indent=2),
                "job_json": json.dumps(job_data, indent=2),
            },
        )
        return result

    def refine_section(
        self,
        section_content: str,
        user_feedback: str,
        job_keywords: list,
    ) -> str:
        """
        Refine a specific section of the resume based on user feedback.
        Returns the refined section content.
        """
        raw = self.llm.invoke(
            REFINE_SECTION_PROMPT,
            {
                "section_content": section_content,
                "user_feedback": user_feedback,
                "job_keywords": json.dumps(job_keywords),
            },
        )
        return raw.strip()

    def ats_review(self, tailored_resume: dict, job_data: dict) -> dict:
        """
        Provide an ATS compatibility report for the tailored resume.
        Returns a JSON report with scores and recommendations.
        """
        result = self.llm.invoke_json(
            ATS_REVIEW_PROMPT,
            {
                "resume_json": json.dumps(tailored_resume, indent=2),
                "job_json": json.dumps(job_data, indent=2),
            },
        )
        return result

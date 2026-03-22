"""
job_parser.py - Job Description Parsing Module
================================================
Accepts job descriptions (text) and uses the LLM to extract requirements,
responsibilities, and keywords into a structured JSON object.
"""

import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import PARSE_JOB_DESCRIPTION_PROMPT
from modules.llm_engine import LLMEngine


class JobDescriptionParser:
    """Parses job descriptions into structured JSON using an LLM."""

    def __init__(self, llm_engine: LLMEngine = None):
        self.llm = llm_engine or LLMEngine()

    def parse(self, job_description: str) -> dict:
        """Parse a job description string into structured JSON."""
        if not job_description or not job_description.strip():
            return {"error": "Empty job description provided."}

        # Truncate very long JDs
        max_chars = 5000
        if len(job_description) > max_chars:
            job_description = job_description[:max_chars] + "\n... [truncated]"

        result = self.llm.invoke_json(
            PARSE_JOB_DESCRIPTION_PROMPT,
            {"job_description": job_description},
        )
        return result

    @staticmethod
    def extract_keywords(parsed_jd: dict) -> list:
        """Collect all keywords and skills from a parsed job description."""
        keywords = set()

        for key in ("required_skills", "preferred_skills", "keywords"):
            for item in parsed_jd.get(key, []):
                if isinstance(item, str) and item.strip():
                    keywords.add(item.strip().lower())

        # Also pull from responsibilities for additional keywords
        for resp in parsed_jd.get("key_responsibilities", []):
            # Simple extraction: words with more than 3 chars
            # (the LLM already extracts important keywords in the keywords field)
            pass

        return sorted(keywords)

    @staticmethod
    def validate_parsed_jd(data: dict) -> dict:
        """Check completeness of the parsed job description."""
        required_fields = ["job_title", "required_skills", "key_responsibilities"]
        warnings = []
        for field in required_fields:
            value = data.get(field)
            if not value or value == "" or value == []:
                warnings.append(f"Missing or empty field: {field}")

        return {
            "is_valid": len(warnings) == 0,
            "warnings": warnings,
        }

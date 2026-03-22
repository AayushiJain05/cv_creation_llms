"""
config.py - Central Configuration for CV Creation using LLMs
=============================================================
Manages LLM model settings, prompt templates, and application constants.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ── Ollama / LLM Settings ──────────────────────────────────────────────
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
DEFAULT_MODEL = os.getenv("LLM_MODEL", "gemma3:1b")   # Gemma 3 1B via Ollama
TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.3"))
MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "4096"))

# ── File paths ──────────────────────────────────────────────────────────
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")
TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "templates")
SAMPLE_DIR = os.path.join(os.path.dirname(__file__), "sample_data")

# ── Prompt Templates ───────────────────────────────────────────────────

EXTRACT_RESUME_PROMPT = """You are an expert resume parser. Extract the following fields from the resume text below and return ONLY valid JSON (no markdown, no explanation).

Resume Text:
{resume_text}

Return a JSON object with these keys:
{{
  "name": "Full name",
  "email": "Email address or empty string",
  "phone": "Phone number or empty string",
  "location": "City/Country or empty string",
  "linkedin": "LinkedIn URL or empty string",
  "summary": "Professional summary or empty string",
  "education": [
    {{
      "degree": "Degree name",
      "institution": "School name",
      "year": "Graduation year or range",
      "details": "GPA, honours, etc."
    }}
  ],
  "experience": [
    {{
      "title": "Job title",
      "company": "Company name",
      "duration": "Start - End",
      "responsibilities": ["bullet point 1", "bullet point 2"]
    }}
  ],
  "skills": ["skill1", "skill2"],
  "certifications": ["cert1"],
  "projects": [
    {{
      "name": "Project name",
      "description": "Brief description"
    }}
  ],
  "achievements": ["achievement1"]
}}

Important: Return ONLY the JSON object, nothing else."""


PARSE_JOB_DESCRIPTION_PROMPT = """You are an expert job posting analyzer. Parse the job description below and return ONLY valid JSON (no markdown, no explanation).

Job Description:
{job_description}

Return a JSON object with these keys:
{{
  "job_title": "Title of the position",
  "company": "Company name or empty string",
  "location": "Job location or empty string",
  "employment_type": "Full-time/Part-time/Contract or empty string",
  "required_skills": ["skill1", "skill2"],
  "preferred_skills": ["skill1", "skill2"],
  "required_experience_years": "Number or range or empty string",
  "education_requirements": ["requirement1"],
  "key_responsibilities": ["responsibility1", "responsibility2"],
  "keywords": ["keyword1", "keyword2", "keyword3"]
}}

Important: Return ONLY the JSON object, nothing else."""


TAILOR_RESUME_PROMPT = """You are a professional resume writer and ATS optimization expert.

Given the candidate's information and the target job requirements below, create an ATS-optimized, tailored resume content.

## Candidate Information:
{candidate_json}

## Target Job Requirements:
{job_json}

## Instructions:
1. Rewrite the professional summary to align with the target role.
2. Reorganize and rephrase experience bullet points to highlight relevant skills and keywords from the job description.
3. Prioritize skills that match the job requirements.
4. Ensure all important keywords from the job posting appear naturally in the resume.
5. Keep the content truthful — do not fabricate experience or qualifications.
6. Use strong action verbs and quantify achievements where possible.

Return ONLY a valid JSON object (no markdown, no explanation) with this structure:
{{
  "name": "Candidate name",
  "email": "email",
  "phone": "phone",
  "location": "location",
  "linkedin": "linkedin url",
  "tailored_summary": "A 3-4 sentence professional summary tailored to the job",
  "experience": [
    {{
      "title": "Job title",
      "company": "Company name",
      "duration": "Start - End",
      "responsibilities": ["Tailored bullet point 1", "Tailored bullet point 2"]
    }}
  ],
  "education": [
    {{
      "degree": "Degree",
      "institution": "Institution",
      "year": "Year",
      "details": "Details"
    }}
  ],
  "skills": {{
    "matching": ["skills that match the job"],
    "additional": ["other relevant skills"]
  }},
  "certifications": ["cert1"],
  "projects": [
    {{
      "name": "Project name",
      "description": "Tailored description"
    }}
  ],
  "achievements": ["Tailored achievement 1"],
  "ats_score_estimate": 85,
  "keyword_coverage": ["matched keyword1", "matched keyword2"],
  "missing_keywords": ["keyword not covered1"]
}}

Important: Return ONLY the JSON object, nothing else."""


REFINE_SECTION_PROMPT = """You are a professional resume writer. The user wants to refine a specific section of their tailored resume.

## Current Section Content:
{section_content}

## User Feedback:
{user_feedback}

## Target Job Keywords:
{job_keywords}

## Instructions:
- Incorporate the user's feedback into the section.
- Ensure ATS-relevant keywords are naturally included.
- Keep the tone professional and concise.
- Use action verbs and quantify achievements where possible.

Return the refined section content as a JSON value (string or array of strings). Return ONLY the JSON, nothing else."""


ATS_REVIEW_PROMPT = """You are an ATS (Applicant Tracking System) expert. Analyze the tailored resume against the job requirements and provide a compatibility report.

## Tailored Resume:
{resume_json}

## Job Requirements:
{job_json}

Return ONLY a valid JSON report (no markdown, no explanation):
{{
  "overall_score": 85,
  "keyword_match_percentage": 80,
  "matched_keywords": ["keyword1", "keyword2"],
  "missing_keywords": ["keyword3"],
  "strengths": ["strength1", "strength2"],
  "improvements": ["suggestion1", "suggestion2"],
  "section_scores": {{
    "summary": 90,
    "experience": 85,
    "skills": 80,
    "education": 95
  }},
  "recommendations": ["recommendation1", "recommendation2"]
}}

Important: Return ONLY the JSON object, nothing else."""

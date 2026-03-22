"""
resume_parser.py - Resume Data Extraction Module
==================================================
Converts user CVs from PDF / DOCX to structured text, then uses the LLM
to extract key resume fields into a structured JSON object.
"""

import os
import json
import pdfplumber
from docx import Document

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import EXTRACT_RESUME_PROMPT
from modules.llm_engine import LLMEngine


# ── Document-to-Text Converters ─────────────────────────────────────────

def pdf_to_text(file_path: str) -> str:
    """Extract text from a PDF file using pdfplumber."""
    text_parts = []
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n\n".join(text_parts)


def docx_to_text(file_path: str) -> str:
    """Extract text from a DOCX file using python-docx."""
    doc = Document(file_path)
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    # Also extract text from tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                cell_text = cell.text.strip()
                if cell_text:
                    paragraphs.append(cell_text)
    return "\n".join(paragraphs)


def extract_text_from_file(file_path: str) -> str:
    """Auto-detect file type and extract text."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        return pdf_to_text(file_path)
    elif ext in (".docx", ".doc"):
        return docx_to_text(file_path)
    elif ext == ".txt":
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    else:
        raise ValueError(f"Unsupported file format: {ext}")


def extract_text_from_bytes(content: bytes, filename: str) -> str:
    """Extract text from uploaded file bytes (for Streamlit uploads)."""
    import tempfile
    ext = os.path.splitext(filename)[1].lower()
    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
        tmp.write(content)
        tmp_path = tmp.name
    try:
        return extract_text_from_file(tmp_path)
    finally:
        os.unlink(tmp_path)


# ── LLM-based Structured Extraction ────────────────────────────────────

class ResumeParser:
    """Parses resume documents into structured JSON using an LLM."""

    def __init__(self, llm_engine: LLMEngine = None):
        self.llm = llm_engine or LLMEngine()

    def parse_file(self, file_path: str) -> dict:
        """Parse a resume file (PDF/DOCX/TXT) into structured JSON."""
        raw_text = extract_text_from_file(file_path)
        return self.parse_text(raw_text)

    def parse_uploaded(self, content: bytes, filename: str) -> dict:
        """Parse an uploaded resume (bytes) into structured JSON."""
        raw_text = extract_text_from_bytes(content, filename)
        return self.parse_text(raw_text)

    def parse_text(self, resume_text: str) -> dict:
        """Send resume text to the LLM for structured extraction."""
        if not resume_text or not resume_text.strip():
            return {"error": "Empty resume text provided."}

        # Truncate very long resumes to stay within context window
        max_chars = 6000
        if len(resume_text) > max_chars:
            resume_text = resume_text[:max_chars] + "\n... [truncated]"

        result = self.llm.invoke_json(
            EXTRACT_RESUME_PROMPT,
            {"resume_text": resume_text},
        )
        return result

    @staticmethod
    def validate_parsed_resume(data: dict) -> dict:
        """Check completeness of parsed resume and flag missing fields."""
        required_fields = ["name", "education", "experience", "skills"]
        warnings = []
        for field in required_fields:
            value = data.get(field)
            if not value or value == "" or value == []:
                warnings.append(f"Missing or empty field: {field}")

        return {
            "is_valid": len(warnings) == 0,
            "warnings": warnings,
            "field_count": sum(
                1 for v in data.values()
                if v and v != "" and v != [] and v != {}
            ),
        }

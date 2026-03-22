"""
document_generator.py - CV Document Generation Module
=======================================================
Generates professional DOCX and PDF output from tailored resume JSON,
using template engines for clean formatting.
"""

import os
import sys
import json
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import OUTPUT_DIR, TEMPLATE_DIR


def generate_docx(resume_data: dict, output_filename: str = None) -> str:
    """
    Generate a formatted DOCX resume from tailored resume JSON.
    Returns the path to the generated file.
    """
    from docx import Document
    from docx.shared import Pt, Inches, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    if not output_filename:
        name = resume_data.get("name", "Resume").replace(" ", "_")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"{name}_CV_{timestamp}.docx"

    output_path = os.path.join(OUTPUT_DIR, output_filename)

    doc = Document()

    # ── Page margins ────────────────────────────────────────────────
    for section in doc.sections:
        section.top_margin = Inches(0.6)
        section.bottom_margin = Inches(0.6)
        section.left_margin = Inches(0.7)
        section.right_margin = Inches(0.7)

    style = doc.styles["Normal"]
    font = style.font
    font.name = "Calibri"
    font.size = Pt(10.5)
    font.color.rgb = RGBColor(0x33, 0x33, 0x33)

    # ── Helper functions ────────────────────────────────────────────
    def add_heading_styled(text, level=1):
        h = doc.add_heading(text, level=level)
        for run in h.runs:
            run.font.color.rgb = RGBColor(0x1A, 0x5C, 0x8A)
        return h

    def add_separator():
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run("─" * 70)
        run.font.size = Pt(7)
        run.font.color.rgb = RGBColor(0xAA, 0xAA, 0xAA)

    # ── Header: Name & Contact ──────────────────────────────────────
    name = resume_data.get("name", "")
    name_para = doc.add_heading(name, level=0)
    name_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in name_para.runs:
        run.font.color.rgb = RGBColor(0x1A, 0x5C, 0x8A)

    contact_parts = []
    for key in ("email", "phone", "location", "linkedin"):
        val = resume_data.get(key, "")
        if val:
            contact_parts.append(str(val))
    if contact_parts:
        contact_para = doc.add_paragraph(" | ".join(contact_parts))
        contact_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        contact_para.paragraph_format.space_after = Pt(4)

    add_separator()

    # ── Professional Summary ────────────────────────────────────────
    summary = resume_data.get("tailored_summary") or resume_data.get("summary", "")
    if summary:
        add_heading_styled("Professional Summary", level=2)
        doc.add_paragraph(summary)

    # ── Experience ──────────────────────────────────────────────────
    experience = resume_data.get("experience", [])
    if experience:
        add_heading_styled("Professional Experience", level=2)
        for exp in experience:
            title_company = f"{exp.get('title', '')} — {exp.get('company', '')}"
            p = doc.add_paragraph()
            run_title = p.add_run(title_company)
            run_title.bold = True
            run_title.font.size = Pt(11)

            duration = exp.get("duration", "")
            if duration:
                dur_para = doc.add_paragraph(duration)
                dur_para.paragraph_format.space_before = Pt(0)
                for run in dur_para.runs:
                    run.italic = True
                    run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)

            for resp in exp.get("responsibilities", []):
                bullet = doc.add_paragraph(resp, style="List Bullet")
                bullet.paragraph_format.space_before = Pt(1)
                bullet.paragraph_format.space_after = Pt(1)

    # ── Education ───────────────────────────────────────────────────
    education = resume_data.get("education", [])
    if education:
        add_heading_styled("Education", level=2)
        for edu in education:
            line = f"{edu.get('degree', '')} — {edu.get('institution', '')}"
            p = doc.add_paragraph()
            run_edu = p.add_run(line)
            run_edu.bold = True
            year = edu.get("year", "")
            details = edu.get("details", "")
            if year or details:
                sub = doc.add_paragraph(f"{year}  {details}".strip())
                sub.paragraph_format.space_before = Pt(0)

    # ── Skills ──────────────────────────────────────────────────────
    skills = resume_data.get("skills", [])
    if skills:
        add_heading_styled("Skills", level=2)
        if isinstance(skills, dict):
            matching = skills.get("matching", [])
            additional = skills.get("additional", [])
            if matching:
                doc.add_paragraph(f"Core: {', '.join(matching)}")
            if additional:
                doc.add_paragraph(f"Additional: {', '.join(additional)}")
        elif isinstance(skills, list):
            doc.add_paragraph(", ".join(skills))

    # ── Certifications ──────────────────────────────────────────────
    certs = resume_data.get("certifications", [])
    if certs and any(c for c in certs if c):
        add_heading_styled("Certifications", level=2)
        for cert in certs:
            if cert:
                doc.add_paragraph(cert, style="List Bullet")

    # ── Projects ────────────────────────────────────────────────────
    projects = resume_data.get("projects", [])
    if projects:
        add_heading_styled("Projects", level=2)
        for proj in projects:
            p = doc.add_paragraph()
            run_proj = p.add_run(proj.get("name", ""))
            run_proj.bold = True
            desc = proj.get("description", "")
            if desc:
                doc.add_paragraph(desc)

    # ── Achievements ────────────────────────────────────────────────
    achievements = resume_data.get("achievements", [])
    if achievements and any(a for a in achievements if a):
        add_heading_styled("Achievements", level=2)
        for ach in achievements:
            if ach:
                doc.add_paragraph(ach, style="List Bullet")

    # ── Save ────────────────────────────────────────────────────────
    doc.save(output_path)
    return output_path


def generate_pdf(resume_data: dict, output_filename: str = None) -> str:
    """
    Generate a formatted PDF resume from tailored resume JSON using fpdf2.
    Returns the path to the generated file.
    """
    from fpdf import FPDF

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    if not output_filename:
        name = resume_data.get("name", "Resume").replace(" ", "_")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"{name}_CV_{timestamp}.pdf"

    output_path = os.path.join(OUTPUT_DIR, output_filename)

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # ── Fonts ───────────────────────────────────────────────────────
    font_path = os.path.join(os.path.dirname(__file__), "DejaVuSans.ttf")
    font_path = os.path.abspath(font_path)
    pdf.add_font("DejaVu", "", font_path, uni=True)
    pdf.add_font("DejaVu", "B", font_path, uni=True)
    pdf.add_font("DejaVu", "I", font_path, uni=True)
    pdf.set_font("DejaVu", size=10)

    def section_heading(text):
        pdf.set_font("DejaVu", "B", 13)
        pdf.set_text_color(26, 92, 138)
        pdf.cell(0, 8, text, new_x="LMARGIN", new_y="NEXT")
        pdf.set_draw_color(26, 92, 138)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(3)
        pdf.set_text_color(51, 51, 51)
        pdf.set_font("DejaVu", size=10)

    def body_text(text):
        pdf.set_font("DejaVu", size=10)
        pdf.multi_cell(0, 5, text)
        pdf.ln(1)

    def bold_text(text, size=11):
        pdf.set_font("DejaVu", "B", size)
        pdf.cell(0, 6, text, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("DejaVu", size=10)

    def italic_text(text):
        pdf.set_font("DejaVu", "I", 9)
        pdf.set_text_color(100, 100, 100)
        pdf.cell(0, 5, text, new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(51, 51, 51)
        pdf.set_font("DejaVu", size=10)

    def bullet_text(text):
         pdf.set_font("DejaVu", size=10)
         pdf.set_x(15)  # left margin for bullets
         pdf.cell(5, 5, "•", new_x="RIGHT", new_y="TOP")
         pdf.multi_cell(0, 5, text)
         pdf.ln(1)
    # ── Header ──────────────────────────────────────────────────────
    name = resume_data.get("name", "")
    pdf.set_font("DejaVu", "B", 20)
    pdf.set_text_color(26, 92, 138)
    pdf.cell(0, 12, name, new_x="LMARGIN", new_y="NEXT", align="C")

    contact_parts = []
    for key in ("email", "phone", "location", "linkedin"):
        val = resume_data.get(key, "")
        if val:
            contact_parts.append(str(val))
    if contact_parts:
        pdf.set_font("DejaVu", size=9)
        pdf.set_text_color(80, 80, 80)
        pdf.cell(0, 6, " | ".join(contact_parts), new_x="LMARGIN", new_y="NEXT", align="C")

    pdf.set_text_color(51, 51, 51)
    pdf.ln(4)

    # ── Summary ─────────────────────────────────────────────────────
    summary = resume_data.get("tailored_summary") or resume_data.get("summary", "")
    if summary:
        section_heading("Professional Summary")
        body_text(summary)
        pdf.ln(2)

    # ── Experience ──────────────────────────────────────────────────
    experience = resume_data.get("experience", [])
    if experience:
        section_heading("Professional Experience")
        for exp in experience:
            bold_text(f"{exp.get('title', '')} | {exp.get('company', '')}")
            duration = exp.get("duration", "")
            if duration:
                italic_text(duration)
            for resp in exp.get("responsibilities", []):
                bullet_text(resp)
            pdf.ln(1)

    # ── Education ───────────────────────────────────────────────────
    education = resume_data.get("education", [])
    if education:
        section_heading("Education")
        for edu in education:
            bold_text(f"{edu.get('degree', '')} - {edu.get('institution', '')}")
            year = edu.get("year", "")
            details = edu.get("details", "")
            if year or details:
                italic_text(f"{year}  {details}".strip())
            pdf.ln(2)

    # ── Skills ──────────────────────────────────────────────────────
    skills = resume_data.get("skills", [])
    if skills:
        section_heading("Skills")
        if isinstance(skills, dict):
            matching = skills.get("matching", [])
            additional = skills.get("additional", [])
            if matching:
                body_text(f"Core: {', '.join(matching)}")
            if additional:
                body_text(f"Additional: {', '.join(additional)}")
        elif isinstance(skills, list):
            body_text(", ".join(skills))
        pdf.ln(2)

    # ── Certifications ──────────────────────────────────────────────
    certs = resume_data.get("certifications", [])
    if certs and any(c for c in certs if c):
        section_heading("Certifications")
        for cert in certs:
            if cert:
                bullet_text(cert)
        pdf.ln(2)

    # ── Projects ────────────────────────────────────────────────────
    projects = resume_data.get("projects", [])
    if projects:
        section_heading("Projects")
        for proj in projects:
            bold_text(proj.get("name", ""), size=10)
            desc = proj.get("description", "")
            if desc:
                body_text(desc)
        pdf.ln(2)

    # ── Achievements ────────────────────────────────────────────────
    achievements = resume_data.get("achievements", [])
    if achievements and any(a for a in achievements if a):
        section_heading("Achievements")
        for ach in achievements:
            if ach:
                bullet_text(ach)

    # ── Save ────────────────────────────────────────────────────────
    pdf.output(output_path)
    return output_path

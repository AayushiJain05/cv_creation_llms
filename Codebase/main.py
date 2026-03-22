"""
main.py - CV Creation using LLMs — Streamlit Application
==========================================================
A full-featured web UI for:
  1. Uploading / pasting resume content
  2. Entering a target job description
  3. Extracting structured data via LLM
  4. Tailoring the resume to the job (ATS-optimized)
  5. Reviewing, editing, and refining sections
  6. Downloading the final CV as DOCX or PDF

Run:  streamlit run main.py
"""

import os
import sys
import json
import streamlit as st

# ── Ensure project root is on the path ──────────────────────────────────
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from config import DEFAULT_MODEL, OUTPUT_DIR
from modules.llm_engine import LLMEngine
from modules.resume_parser import ResumeParser, extract_text_from_bytes
from modules.job_parser import JobDescriptionParser
from modules.resume_tailorer import ResumeTailorer
from modules.document_generator import generate_docx, generate_pdf


# ── Page Config ─────────────────────────────────────────────────────────
st.set_page_config(
    page_title="CV Creation using LLMs",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ──────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-header {
        text-align: center;
        padding: 1rem 0;
    }
    .step-header {
        background: linear-gradient(90deg, #1a5c8a, #2980b9);
        color: white;
        padding: 0.5rem 1rem;
        border-radius: 8px;
        margin-bottom: 0.5rem;
    }
    .score-card {
        background: #f0f9ff;
        border: 1px solid #1a5c8a;
        border-radius: 10px;
        padding: 1rem;
        text-align: center;
    }
    .keyword-matched { color: #27ae60; font-weight: bold; }
    .keyword-missing { color: #e74c3c; font-weight: bold; }
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════
# SESSION STATE INITIALIZATION
# ══════════════════════════════════════════════════════════════════════════
def init_state():
    defaults = {
        "step": 1,
        "llm_engine": None,
        "resume_text": "",
        "parsed_resume": None,
        "job_text": "",
        "parsed_job": None,
        "tailored_resume": None,
        "ats_report": None,
        "model_name": DEFAULT_MODEL,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_state()


# ══════════════════════════════════════════════════════════════════════════
# SIDEBAR — Model Settings & Navigation
# ══════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/resume.png", width=60)
    st.title("⚙️ Settings")
    st.markdown("---")

    # Model selector
    model_name = st.text_input(
        "Ollama Model Name",
        value=st.session_state.model_name,
        help="e.g., gemma3:1b, llama2, mistral",
    )
    if model_name != st.session_state.model_name:
        st.session_state.model_name = model_name
        st.session_state.llm_engine = None   # reinitialise

    temperature = st.slider("Temperature", 0.0, 1.0, 0.3, 0.05)

    # Connection check
    if st.button("🔌 Test Ollama Connection"):
        engine = LLMEngine(model_name=model_name, temperature=temperature)
        if engine.health_check():
            st.success(f"✅ Connected — model **{model_name}** is available.")
        else:
            available = engine.list_available_models()
            if available:
                st.warning(
                    f"⚠️ Model '{model_name}' not found. Available models:\n"
                    + "\n".join(f"- {m}" for m in available)
                )
            else:
                st.error("❌ Cannot reach Ollama. Is it running at http://localhost:11434 ?")

    st.markdown("---")

    # Navigation
    st.subheader("📌 Navigation")
    steps = {
        1: "📤 Upload Resume",
        2: "📋 Job Description",
        3: "✨ Tailor Resume",
        4: "📝 Review & Refine",
        5: "📥 Download CV",
    }
    for num, label in steps.items():
        if st.button(label, key=f"nav_{num}", use_container_width=True):
            st.session_state.step = num

    st.markdown("---")
    st.caption("Capstone Project — CV Creation using LLMs")
    st.caption(f"Model: {st.session_state.model_name}")


# ── Helper: Get or create LLM engine ────────────────────────────────────
def get_engine() -> LLMEngine:
    if st.session_state.llm_engine is None:
        st.session_state.llm_engine = LLMEngine(
            model_name=st.session_state.model_name,
            temperature=temperature,
        )
    return st.session_state.llm_engine


# ══════════════════════════════════════════════════════════════════════════
# MAIN CONTENT AREA
# ══════════════════════════════════════════════════════════════════════════
st.markdown('<div class="main-header"><h1>📄 CV Creation using LLMs</h1>'
            '<p>Automate professional, ATS-optimized CV generation with open-source LLMs</p></div>',
            unsafe_allow_html=True)

# Progress bar
progress = (st.session_state.step - 1) / 4
st.progress(progress, text=f"Step {st.session_state.step} of 5")


# ══════════════════════════════════════════════════════════════════════════
# STEP 1 — UPLOAD / PASTE RESUME
# ══════════════════════════════════════════════════════════════════════════
if st.session_state.step == 1:
    st.markdown('<div class="step-header"><h3>Step 1: Upload Your Resume</h3></div>',
                unsafe_allow_html=True)

    tab_upload, tab_paste, tab_manual = st.tabs([
        "📁 Upload File", "📋 Paste Text", "✏️ Enter Manually"
    ])

    with tab_upload:
        uploaded = st.file_uploader(
            "Upload your resume (PDF, DOCX, or TXT)",
            type=["pdf", "docx", "doc", "txt"],
        )
        if uploaded:
            with st.spinner("Extracting text from file..."):
                text = extract_text_from_bytes(uploaded.read(), uploaded.name)
                st.session_state.resume_text = text
            st.success(f"✅ Extracted {len(text)} characters from **{uploaded.name}**")
            with st.expander("Preview extracted text"):
                st.text(text[:3000])

    with tab_paste:
        pasted = st.text_area(
            "Paste your resume text here",
            height=300,
            value=st.session_state.resume_text,
        )
        if pasted:
            st.session_state.resume_text = pasted

    with tab_manual:
        st.info("Fill in your details below. The LLM will format them into a professional CV.")
        with st.form("manual_entry"):
            col1, col2 = st.columns(2)
            with col1:
                m_name = st.text_input("Full Name")
                m_email = st.text_input("Email")
                m_phone = st.text_input("Phone")
                m_location = st.text_input("Location")
            with col2:
                m_linkedin = st.text_input("LinkedIn URL")
                m_summary = st.text_area("Professional Summary", height=100)

            m_education = st.text_area("Education (one entry per line)", height=80)
            m_experience = st.text_area("Work Experience (describe each role)", height=150)
            m_skills = st.text_input("Skills (comma separated)")
            m_certs = st.text_input("Certifications (comma separated)")
            m_projects = st.text_area("Projects (name: description, one per line)", height=80)

            if st.form_submit_button("Build Resume Text"):
                parts = []
                if m_name: parts.append(f"Name: {m_name}")
                if m_email: parts.append(f"Email: {m_email}")
                if m_phone: parts.append(f"Phone: {m_phone}")
                if m_location: parts.append(f"Location: {m_location}")
                if m_linkedin: parts.append(f"LinkedIn: {m_linkedin}")
                if m_summary: parts.append(f"\nSummary:\n{m_summary}")
                if m_education: parts.append(f"\nEducation:\n{m_education}")
                if m_experience: parts.append(f"\nExperience:\n{m_experience}")
                if m_skills: parts.append(f"\nSkills: {m_skills}")
                if m_certs: parts.append(f"\nCertifications: {m_certs}")
                if m_projects: parts.append(f"\nProjects:\n{m_projects}")
                st.session_state.resume_text = "\n".join(parts)
                st.success("✅ Resume text built from manual entry.")

    st.markdown("---")

    col_left, col_right = st.columns(2)
    with col_left:
        if st.button("🤖 Extract Resume Data with LLM", type="primary",
                      disabled=not st.session_state.resume_text):
            with st.spinner("Sending resume to LLM for structured extraction..."):
                engine = get_engine()
                parser = ResumeParser(engine)
                result = parser.parse_text(st.session_state.resume_text)
                st.session_state.parsed_resume = result

            if result.get("_parse_error"):
                st.warning("⚠️ LLM returned non-JSON. Showing raw response.")
                st.code(result.get("raw_response", ""))
            else:
                validation = parser.validate_parsed_resume(result)
                if validation["is_valid"]:
                    st.success(f"✅ Successfully extracted {validation['field_count']} fields.")
                else:
                    st.warning("⚠️ Some fields are missing:")
                    for w in validation["warnings"]:
                        st.write(f"  - {w}")

                with st.expander("View Extracted Data (JSON)", expanded=True):
                    st.json(result)

    with col_right:
        if st.button("Next → Job Description", disabled=not st.session_state.parsed_resume):
            st.session_state.step = 2
            st.rerun()


# ══════════════════════════════════════════════════════════════════════════
# STEP 2 — JOB DESCRIPTION PARSING
# ══════════════════════════════════════════════════════════════════════════
elif st.session_state.step == 2:
    st.markdown('<div class="step-header"><h3>Step 2: Enter Target Job Description</h3></div>',
                unsafe_allow_html=True)

    job_text = st.text_area(
        "Paste the job description here",
        height=300,
        value=st.session_state.job_text,
        placeholder="Paste the complete job posting text here...",
    )
    st.session_state.job_text = job_text

    col_left, col_right = st.columns(2)

    with col_left:
        if st.button("🤖 Parse Job Description with LLM", type="primary",
                      disabled=not st.session_state.job_text):
            with st.spinner("Analyzing job description..."):
                engine = get_engine()
                jd_parser = JobDescriptionParser(engine)
                result = jd_parser.parse(st.session_state.job_text)
                st.session_state.parsed_job = result

            if result.get("_parse_error"):
                st.warning("⚠️ LLM returned non-JSON. Showing raw response.")
                st.code(result.get("raw_response", ""))
            else:
                validation = jd_parser.validate_parsed_jd(result)
                if validation["is_valid"]:
                    st.success("✅ Job description parsed successfully.")
                else:
                    st.warning("⚠️ Some fields are missing:")
                    for w in validation["warnings"]:
                        st.write(f"  - {w}")

                # Show extracted keywords prominently
                keywords = jd_parser.extract_keywords(result)
                if keywords:
                    st.subheader("🔑 Extracted Keywords")
                    st.write(", ".join(f"`{k}`" for k in keywords))

                with st.expander("View Parsed Job Data (JSON)", expanded=True):
                    st.json(result)

    with col_right:
        if st.button("Next → Tailor Resume",
                      disabled=not st.session_state.parsed_job):
            st.session_state.step = 3
            st.rerun()

    if st.button("← Back to Resume"):
        st.session_state.step = 1
        st.rerun()


# ══════════════════════════════════════════════════════════════════════════
# STEP 3 — RESUME TAILORING
# ══════════════════════════════════════════════════════════════════════════
elif st.session_state.step == 3:
    st.markdown('<div class="step-header"><h3>Step 3: Tailor Your Resume</h3></div>',
                unsafe_allow_html=True)

    if not st.session_state.parsed_resume or not st.session_state.parsed_job:
        st.warning("⚠️ Please complete Steps 1 and 2 first.")
    else:
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("👤 Your Profile")
            st.json(st.session_state.parsed_resume)
        with col2:
            st.subheader("🎯 Target Job")
            st.json(st.session_state.parsed_job)

        st.markdown("---")

        if st.button("🚀 Generate Tailored Resume", type="primary"):
            with st.spinner("LLM is tailoring your resume to the job description... This may take a minute."):
                engine = get_engine()
                tailorer = ResumeTailorer(engine)
                result = tailorer.tailor(
                    st.session_state.parsed_resume,
                    st.session_state.parsed_job,
                )
                st.session_state.tailored_resume = result

            if result.get("_parse_error"):
                st.warning("⚠️ LLM returned non-JSON. Showing raw response.")
                st.code(result.get("raw_response", ""))
            else:
                st.success("✅ Resume tailored successfully!")

                # Show ATS score estimate
                ats_est = result.get("ats_score_estimate", "N/A")
                kw_covered = result.get("keyword_coverage", [])
                kw_missing = result.get("missing_keywords", [])

                sc1, sc2, sc3 = st.columns(3)
                with sc1:
                    st.metric("ATS Score Estimate", f"{ats_est}%")
                with sc2:
                    st.metric("Keywords Matched", len(kw_covered))
                with sc3:
                    st.metric("Keywords Missing", len(kw_missing))

                if kw_covered:
                    st.markdown("**✅ Matched Keywords:** " +
                                ", ".join(f'<span class="keyword-matched">{k}</span>'
                                          for k in kw_covered),
                                unsafe_allow_html=True)
                if kw_missing:
                    st.markdown("**❌ Missing Keywords:** " +
                                ", ".join(f'<span class="keyword-missing">{k}</span>'
                                          for k in kw_missing),
                                unsafe_allow_html=True)

                with st.expander("View Tailored Resume (JSON)", expanded=True):
                    st.json(result)

        if st.session_state.tailored_resume and not st.session_state.tailored_resume.get("_parse_error"):
            if st.button("Next → Review & Refine"):
                st.session_state.step = 4
                st.rerun()

    if st.button("← Back to Job Description"):
        st.session_state.step = 2
        st.rerun()


# ══════════════════════════════════════════════════════════════════════════
# STEP 4 — REVIEW & ITERATIVE REVISION
# ══════════════════════════════════════════════════════════════════════════
elif st.session_state.step == 4:
    st.markdown('<div class="step-header"><h3>Step 4: Review & Refine</h3></div>',
                unsafe_allow_html=True)

    if not st.session_state.tailored_resume:
        st.warning("⚠️ Please complete Step 3 first.")
    else:
        resume = st.session_state.tailored_resume

        # ── ATS Compatibility Review ────────────────────────────────
        st.subheader("📊 ATS Compatibility Review")
        if st.button("🔍 Run ATS Analysis", type="primary"):
            with st.spinner("Analyzing ATS compatibility..."):
                engine = get_engine()
                tailorer = ResumeTailorer(engine)
                report = tailorer.ats_review(
                    st.session_state.tailored_resume,
                    st.session_state.parsed_job,
                )
                st.session_state.ats_report = report

        if st.session_state.ats_report and not st.session_state.ats_report.get("_parse_error"):
            report = st.session_state.ats_report

            m1, m2, m3 = st.columns(3)
            with m1:
                st.metric("Overall Score", f"{report.get('overall_score', 'N/A')}%")
            with m2:
                st.metric("Keyword Match", f"{report.get('keyword_match_percentage', 'N/A')}%")
            with m3:
                matched_count = len(report.get("matched_keywords", []))
                missing_count = len(report.get("missing_keywords", []))
                st.metric("Keywords", f"{matched_count} / {matched_count + missing_count}")

            section_scores = report.get("section_scores", {})
            if section_scores:
                st.subheader("Section Scores")
                cols = st.columns(len(section_scores))
                for i, (section, score) in enumerate(section_scores.items()):
                    with cols[i]:
                        st.metric(section.title(), f"{score}%")

            strengths = report.get("strengths", [])
            improvements = report.get("improvements", [])
            recommendations = report.get("recommendations", [])

            if strengths:
                with st.expander("💪 Strengths", expanded=True):
                    for s in strengths:
                        st.write(f"✅ {s}")
            if improvements:
                with st.expander("🔧 Areas for Improvement", expanded=True):
                    for imp in improvements:
                        st.write(f"⚠️ {imp}")
            if recommendations:
                with st.expander("💡 Recommendations"):
                    for rec in recommendations:
                        st.write(f"→ {rec}")

        st.markdown("---")

        # ── Section-by-Section Editing ──────────────────────────────
        st.subheader("✏️ Edit & Refine Sections")

        editable_sections = [
            ("tailored_summary", "Professional Summary"),
            ("experience", "Experience"),
            ("skills", "Skills"),
            ("education", "Education"),
            ("projects", "Projects"),
            ("achievements", "Achievements"),
        ]

        for key, label in editable_sections:
            content = resume.get(key)
            if content:
                with st.expander(f"📝 {label}"):
                    current = json.dumps(content, indent=2) if isinstance(content, (dict, list)) else str(content)
                    edited = st.text_area(
                        f"Edit {label}",
                        value=current,
                        height=150,
                        key=f"edit_{key}",
                    )
                    feedback = st.text_input(
                        f"Feedback for LLM refinement (optional)",
                        key=f"feedback_{key}",
                        placeholder="e.g., Add more quantified achievements, emphasize leadership",
                    )

                    c1, c2 = st.columns(2)
                    with c1:
                        if st.button(f"💾 Save Changes", key=f"save_{key}"):
                            try:
                                parsed = json.loads(edited)
                                st.session_state.tailored_resume[key] = parsed
                            except json.JSONDecodeError:
                                st.session_state.tailored_resume[key] = edited
                            st.success(f"✅ {label} updated!")

                    with c2:
                        if st.button(f"🤖 Refine with LLM", key=f"refine_{key}"):
                            if not feedback:
                                st.warning("Please provide feedback for the LLM.")
                            else:
                                with st.spinner(f"Refining {label}..."):
                                    engine = get_engine()
                                    tailorer = ResumeTailorer(engine)
                                    job_keywords = []
                                    if st.session_state.parsed_job:
                                        job_keywords = (
                                            st.session_state.parsed_job.get("required_skills", []) +
                                            st.session_state.parsed_job.get("keywords", [])
                                        )
                                    refined = tailorer.refine_section(
                                        current, feedback, job_keywords
                                    )
                                st.write("**Refined content:**")
                                st.code(refined)
                                st.info("Review the refined content above and paste it into the edit box if satisfied.")

        st.markdown("---")

        if st.button("Next → Download CV"):
            st.session_state.step = 5
            st.rerun()

    if st.button("← Back to Tailoring"):
        st.session_state.step = 3
        st.rerun()


# ══════════════════════════════════════════════════════════════════════════
# STEP 5 — DOWNLOAD CV
# ══════════════════════════════════════════════════════════════════════════
elif st.session_state.step == 5:
    st.markdown('<div class="step-header"><h3>Step 5: Download Your CV</h3></div>',
                unsafe_allow_html=True)

    if not st.session_state.tailored_resume:
        st.warning("⚠️ Please complete the previous steps first.")
    else:
        resume = st.session_state.tailored_resume

        st.subheader("📄 Final Resume Preview")
        with st.expander("View Final Resume Data", expanded=True):
            st.json(resume)

        st.markdown("---")
        st.subheader("📥 Generate & Download")

        col1, col2 = st.columns(2)

        with col1:
            if st.button("📄 Generate DOCX", type="primary", use_container_width=True):
                with st.spinner("Generating DOCX..."):
                    try:
                        path = generate_docx(resume)
                        st.success(f"✅ DOCX generated!")
                        with open(path, "rb") as f:
                            st.download_button(
                                "⬇️ Download DOCX",
                                data=f.read(),
                                file_name=os.path.basename(path),
                                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                                use_container_width=True,
                            )
                    except Exception as e:
                        st.error(f"Error generating DOCX: {e}")

        with col2:
            if st.button("📑 Generate PDF", type="primary", use_container_width=True):
                with st.spinner("Generating PDF..."):
                    try:
                        path = generate_pdf(resume)
                        st.success(f"✅ PDF generated!")
                        with open(path, "rb") as f:
                            st.download_button(
                                "⬇️ Download PDF",
                                data=f.read(),
                                file_name=os.path.basename(path),
                                mime="application/pdf",
                                use_container_width=True,
                            )
                    except Exception as e:
                        st.error(f"Error generating PDF: {e}")

        st.markdown("---")

        # Also allow downloading the JSON
        st.subheader("📋 Export Data")
        json_str = json.dumps(resume, indent=2)
        st.download_button(
            "📋 Download Resume JSON",
            data=json_str,
            file_name="tailored_resume.json",
            mime="application/json",
            use_container_width=True,
        )

    st.markdown("---")
    if st.button("← Back to Review"):
        st.session_state.step = 4
        st.rerun()

    if st.button("🔄 Start Over"):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()


# ══════════════════════════════════════════════════════════════════════════
# FOOTER
# ══════════════════════════════════════════════════════════════════════════
st.markdown("---")
st.markdown(
    "<div style='text-align:center; color:#888; font-size:0.85rem;'>"
    "Capstone Project: CV Creation using LLMs | "
    "Powered by Gemma 3 1B (Ollama) + LangChain"
    "</div>",
    unsafe_allow_html=True,
)

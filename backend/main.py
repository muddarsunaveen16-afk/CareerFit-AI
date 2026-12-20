"""CareerFit AI API — resume-only analysis + Google Gemini career assistant."""
from __future__ import annotations

import os
import re
import logging
from io import BytesIO
from pathlib import Path
from typing import Any

import fitz
from docx import Document
from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=True)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("careerfit")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip().removeprefix("models/")
MAX_UPLOAD = 5 * 1024 * 1024

app = FastAPI(title="CareerFit AI API", version="3.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173", "http://localhost:5173",
        "http://127.0.0.1:5174", "http://localhost:5174",
    ],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

SKILLS: dict[str, list[str]] = {
    "Python": ["python"], "Java": ["java"], "JavaScript": ["javascript", "js"],
    "C++": ["c++", "cpp"], "C": ["c programming", "c language"],
    "React": ["react", "react.js", "reactjs"], "Node.js": ["node.js", "nodejs"],
    "Express.js": ["express", "express.js", "expressjs"], "FastAPI": ["fastapi"],
    "Django": ["django"], "Flask": ["flask"], "HTML": ["html", "html5"],
    "CSS": ["css", "css3"], "SQL": ["sql", "structured query language"],
    "MySQL": ["mysql"], "MongoDB": ["mongodb", "mongo db"],
    "Machine Learning": ["machine learning", "ml"], "Deep Learning": ["deep learning"],
    "Artificial Intelligence": ["artificial intelligence", "ai"],
    "Data Analysis": ["data analysis", "data analytics"], "Pandas": ["pandas"],
    "NumPy": ["numpy"], "Scikit-learn": ["scikit-learn", "sklearn"],
    "TensorFlow": ["tensorflow"], "PyTorch": ["pytorch"], "Git": ["git", "github"],
    "REST API": ["rest api", "rest apis", "restful api", "restful apis"],
    "Communication": ["communication", "presentation skills"],
    "Problem Solving": ["problem solving", "problem-solving"],
    "Teamwork": ["teamwork", "team collaboration"],
    "Data Structures": ["data structures", "dsa"], "Algorithms": ["algorithms"],
    "AWS": ["aws", "amazon web services"], "Docker": ["docker"],
    "Power BI": ["power bi"], "Tableau": ["tableau"],
}
PROJECT_WORDS = ["project", "developed", "built", "created", "implemented", "designed", "deployed", "application", "system", "github", "internship", "experience", "worked on"]
WEAK_WORDS = ["familiar", "basic knowledge", "beginner", "learning", "exposure", "understanding of", "coursework"]

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    profile: dict[str, Any] = Field(default_factory=dict)


def extract_text(filename: str, content: bytes) -> str:
    name = (filename or "").lower()
    try:
        if name.endswith(".pdf"):
            with fitz.open(stream=content, filetype="pdf") as pdf:
                return "\n".join(page.get_text("text") for page in pdf)
        if name.endswith(".docx"):
            doc = Document(BytesIO(content))
            parts = [p.text for p in doc.paragraphs]
            for table in doc.tables:
                for row in table.rows:
                    parts.append(" ".join(cell.text for cell in row.cells))
            return "\n".join(parts)
        if name.endswith(".txt"):
            return content.decode("utf-8-sig", errors="ignore")
    except Exception as exc:
        logger.exception("Resume extraction failed")
        raise HTTPException(400, f"Could not read this resume: {type(exc).__name__}. Try exporting it again as PDF or DOCX.")
    raise HTTPException(400, "Unsupported file type. Upload a PDF, DOCX or TXT file.")


def occurrences(text: str, aliases: list[str]) -> list[int]:
    lowered = text.lower()
    found: set[int] = set()
    for alias in aliases:
        pattern = r"(?<![a-z0-9])" + re.escape(alias.lower()) + r"(?![a-z0-9])"
        found.update(match.start() for match in re.finditer(pattern, lowered))
    return sorted(found)


def analyse_resume_text(text: str) -> dict[str, Any]:
    clean = " ".join(text.split())
    assessments = []
    for skill, aliases in SKILLS.items():
        positions = occurrences(clean, aliases)
        if not positions:
            assessments.append({"skill": skill, "status": "Not demonstrated", "level": 0,
                "evidence": "No clear mention found in the uploaded resume.",
                "reason": "The resume does not currently provide searchable evidence for this skill."})
            continue
        best_level, best_evidence = 1, ""
        for pos in positions:
            evidence = clean[max(0, pos - 100):min(len(clean), pos + len(skill) + 130)]
            context = evidence.lower()
            if any(word in context for word in PROJECT_WORDS) and not any(word in context for word in WEAK_WORDS):
                best_level, best_evidence = 2, evidence
                break
            if not best_evidence:
                best_evidence = evidence
        level = best_level
        assessments.append({"skill": skill,
            "status": "Demonstrated" if level == 2 else "Partially demonstrated",
            "level": level, "evidence": best_evidence,
            "reason": "Project, implementation or experience context found." if level == 2 else "Mentioned, but stronger practical evidence would improve confidence."})

    detected = [a for a in assessments if a["level"] > 0]
    demonstrated = [a for a in detected if a["level"] == 2]
    partial = [a for a in detected if a["level"] == 1]
    missing = [a for a in assessments if a["level"] == 0]
    score = round((len(demonstrated) + .5 * len(partial)) / len(SKILLS) * 100)
    names = {a["skill"] for a in detected}
    if names.intersection({"React", "JavaScript", "HTML", "CSS", "Node.js"}):
        role = "Web / Full-Stack Development"
    elif names.intersection({"Machine Learning", "Scikit-learn", "TensorFlow", "PyTorch", "Artificial Intelligence"}):
        role = "AI / Machine Learning"
    elif names.intersection({"Data Analysis", "Pandas", "NumPy", "Power BI", "Tableau"}):
        role = "Data Analytics"
    else:
        role = "Software / Technical Profile"

    ideas = {
        "Python": "Build a Python automation or data-processing tool.",
        "SQL": "Create a database-backed student or inventory management project.",
        "REST API": "Build and document a REST API with validation and error handling.",
        "React": "Create a responsive dashboard with reusable React components.",
        "Machine Learning": "Train and evaluate a small ML model on a real dataset.",
        "AWS": "Deploy a small application using an AWS hosting service.",
        "Docker": "Containerise an existing application and document how to run it.",
        "Git": "Publish a project with clear commits and a useful README.",
    }
    improve = [a["skill"] for a in partial]
    recommendations = [{"skill": s, "action": ideas.get(s, f"Add a practical mini-project that demonstrates {s}.")} for s in improve[:6]]
    if not recommendations:
        recommendations = [
            {"skill": "Project evidence", "action": "Add 2–3 genuine projects with tools used, your contribution and measurable outcomes."},
            {"skill": "Resume clarity", "action": "Use clear sections for skills, projects, education, experience and certifications."},
            {"skill": "Technical depth", "action": "Explain how you built, tested and improved each project."},
        ]
    roadmap = [
        {"week": "Week 1", "title": "Strengthen skill evidence", "description": "Choose one partially demonstrated skill and complete guided exercises."},
        {"week": "Week 2", "title": "Build a practical project", "description": "Create a small project that uses the selected skill in a real scenario."},
        {"week": "Week 3", "title": "Publish and document", "description": "Add a README, screenshots, GitHub link and honest measurable outcomes."},
        {"week": "Week 4", "title": "Polish your resume", "description": "Rewrite project bullets with action verbs and prepare to explain your decisions."},
    ]
    summary = ("Your resume contains a useful base of skills. Improve practical evidence and project descriptions."
        if score >= 35 else "Your resume shows some skills. Add practical examples and clearer project details."
        if score >= 15 else "Make your technical skills and project experience easier to find. Add genuine examples.")
    return {
        "score": score, "summary": summary, "role_family": role,
        "matched_count": len(demonstrated), "partial_count": len(partial),
        "missing_count": len(missing), "total_skills": len(SKILLS),
        "total_job_skills": len(SKILLS), "detected_count": len(detected),
        "strengths": [a["skill"] for a in demonstrated],
        "partial_skills": [a["skill"] for a in partial],
        "gaps": [a["skill"] for a in missing], "assessments": assessments,
        "priority_skills": improve, "recommendations": recommendations, "roadmap": roadmap,
        "note": "This is a resume evidence-coverage indicator over CareerFit AI's built-in skill catalogue, not a job-match score, trained semantic assessment or hiring probability. 'Not demonstrated' means searchable evidence was not found; it does not mean you lack the skill."
    }


@app.get("/")
def root():
    return {"name": "CareerFit AI", "status": "running", "docs": "/docs"}

@app.get("/health")
def health():
    return {"status": "healthy", "version": "3.0.0", "ai_configured": bool(GEMINI_API_KEY)}

@app.get("/api/ai-status")
def ai_status():
    return {"configured": bool(GEMINI_API_KEY), "model": GEMINI_MODEL,
            "message": "Gemini key loaded." if GEMINI_API_KEY else "Add GEMINI_API_KEY to backend/.env and restart the backend."}

@app.post("/api/analyse")
async def analyse_resume(resume: UploadFile = File(...)):
    filename = resume.filename or "resume"
    content = await resume.read()
    if not content:
        raise HTTPException(400, "The selected resume is empty. Choose another file.")
    if len(content) > MAX_UPLOAD:
        raise HTTPException(400, "Resume is larger than 5 MB. Compress it or export a smaller PDF.")
    text = extract_text(filename, content)
    if len(text.strip()) < 30:
        raise HTTPException(400, "We could not find enough readable text. If this is a scanned PDF, run OCR and upload it again.")
    return analyse_resume_text(text)

@app.post("/api/analyse-text")
async def analyse_text(payload: dict):
    text = payload.get("resume_text", "")
    if not isinstance(text, str) or len(text.strip()) < 30:
        raise HTTPException(400, "Please provide at least 30 characters of readable resume text.")
    return analyse_resume_text(text)

@app.post("/api/chat")
async def career_chat(payload: ChatRequest):
    if not payload.message.strip():
        raise HTTPException(400, "Type a question before sending it.")
    if not GEMINI_API_KEY:
        raise HTTPException(503, "Gemini API key is not configured. Add a new Google AI Studio API key to backend/.env, then restart the backend.")
    try:
        from google import genai
        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = f"""You are CareerFit AI, a practical and encouraging career mentor. Help with resumes, software development, AI/ML, internships, projects, interviews and learning plans. Give clear actionable advice, never invent qualifications, and explain technical topics simply.\n\nCandidate profile (may be empty): {payload.profile}\n\nQuestion: {payload.message}"""
        # Gemini 3.x is supported through the Interactions API. Keep the
        # conversation stateless so resume/chat content is not stored by Google.
        interaction = client.interactions.create(
            model=GEMINI_MODEL,
            input=prompt,
            store=False,
        )
        reply = getattr(interaction, "output_text", None)
        if not reply:
            raise RuntimeError("Google returned an empty response. Check model access and API quota.")
        return {"reply": reply, "model": GEMINI_MODEL}
    except Exception as exc:
        # Log the provider diagnostic in the backend terminal; return a useful but safe message to UI.
        logger.exception("Gemini request failed")
        diagnostic = str(exc).lower()
        if "api_key_invalid" in diagnostic or "invalid api key" in diagnostic or "api key not valid" in diagnostic or "401" in diagnostic or "403" in diagnostic:
            detail = "Google rejected this API key. Create a fresh key at Google AI Studio, enable the Gemini API for its project, update backend/.env, and restart the backend."
        elif "429" in diagnostic or "quota" in diagnostic or "resource_exhausted" in diagnostic:
            detail = "Gemini quota or rate limit reached. Check API usage and billing/quota in Google AI Studio or Google Cloud."
        elif "404" in diagnostic or "not found" in diagnostic:
            detail = (f"Gemini model '{GEMINI_MODEL}' is unavailable to this API key. "
                      "Set GEMINI_MODEL=gemini-3.5-flash-lite in backend/.env, save, "
                      "and restart Uvicorn. Confirm the key was created in Google AI Studio.")
        else:
            detail = f"Gemini request failed ({type(exc).__name__}). Check the backend terminal for the Google API diagnostic, then verify your key, model and network."
        raise HTTPException(502, detail)

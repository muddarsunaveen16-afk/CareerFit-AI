
# CareerFit AI — Resume Intelligence Dashboard (rewritten)

A React + Vite frontend and FastAPI backend. This version analyses a resume **without requiring a job description**. It extracts readable text from PDF, DOCX and TXT files, checks it against a built-in skill catalogue, and presents separate dashboard views for the skill profile, gaps, evidence, recommendations and roadmap.

## Features
- Resume-only analysis; no job-description field or requirement.
- PDF, DOCX and TXT upload (5 MB limit).
- Overview, Skill Profile, Skills to Add, Resume Evidence, Recommendations, Roadmap and Gemini AI Assistant.
- Light, Dark and System appearance controls. The selection is remembered in the browser.
- Animated backgrounds, cards, charts and hover transitions; respects reduced-motion preferences.
- Backend connection indicator and Gemini configuration status.
- Google Gemini API key stays in the backend `.env`; it is never sent to the browser.

## Requirements
- Python 3.10+
- Node.js 18+

## Backend setup (Windows PowerShell)
Open a terminal in the `backend` folder:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `backend/.env` and add a **new** key created at https://aistudio.google.com/app/apikey:

```env
GEMINI_API_KEY=YOUR_NEW_GOOGLE_AI_STUDIO_KEY
GEMINI_MODEL=gemini-3.5-flash-lite
```

Start the backend:

```powershell
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Check `http://127.0.0.1:8000/health` and `http://127.0.0.1:8000/docs`.

## Frontend setup (second terminal)
Keep the backend terminal running. Open a SECOND VS Code terminal in the `frontend` folder:

```powershell
npm install
npm run dev
```

Open http://127.0.0.1:5173. Vite proxies `/api` and `/health` to FastAPI on port 8000, so the frontend and backend use one consistent origin.

## Gemini API troubleshooting
1. Create a fresh API key in Google AI Studio. Do not use a key copied from an old project, screenshot, chat or frontend file.
2. In Google AI Studio, confirm the key is associated with a project that has Gemini API access.
3. Paste the key only into `backend/.env`, without quotes or spaces around the `=` sign.
4. Stop and restart Uvicorn after changing `.env`.
5. Visit `http://127.0.0.1:8000/api/ai-status`. It should return `configured: true` and model `gemini-3.5-flash-lite`.
6. This project uses the Gemini Interactions API with `store=False` and requires `google-genai>=2.3.0`. If chat fails, read the backend terminal diagnostic. A 401/403 usually means an invalid/restricted key or API access issue; 429 indicates quota/rate limit; 404 indicates the model is unavailable for that key.

## Important notes
- The uploaded resume is processed in memory and is not written to disk by this app.
- The score is an explainable keyword/context evidence-coverage indicator over the built-in catalogue. It is not a job-match score, trained semantic assessment or hiring probability.
- “Not demonstrated” means searchable evidence was not found in the resume; it does not mean the candidate lacks that skill.
- Keep `.env` private. Never upload it to GitHub or share it in screenshots.

## Updated dashboard experience
- A wide top navigation replaces the left sidebar, with the dashboard sections available across the top.
- Dark charcoal + vivid magenta styling follows the supplied Techsnap reference. Light mode switches the full page palette; Dark and System are also available.
- Optional profile modal stores only a display name and optional email in this browser's local storage. It is not account authentication and no password is collected. The dashboard works without it.
- Learning Route prioritises partially demonstrated skills before skills not detected in the resume. Select a skill to open YouTube lessons, practice searches and project tutorials.
- Learning links are live search links so the learner can choose current videos and the language or teaching style they prefer.

# CareerFit-AI
AI-powered career guidance and resume builder platform
 54d7b9d51c76c6ffda97ddea81cc8be165068eeb

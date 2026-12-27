# AiRojgar AI Agent

React + Django + LangChain RAG + Groq. 100,000 **synthetic** jobs (fake companies and apply links).

## Run in VS Code (Python 3.12+, Node 22+)

Terminal 1 (backend):

    cd backend
    python -m venv .venv
    .venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
    pip install -r requirements.txt
    copy .env.example .env          # Mac/Linux: cp .env.example .env
    python manage.py seed_jobs
    python manage.py runserver

Terminal 2 (frontend):

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173. Add your free Groq key in `backend/.env`, then restart the backend.

Tests: `python manage.py test jobs`

## Deploy free (Render)

1. Push this folder to a new GitHub repo.
2. Render dashboard -> New -> Blueprint -> select the repo.
3. Enter `GROQ_API_KEY` when asked, then Apply.

Free plan: sleeps after 15 idle minutes (first request then takes about a minute), 512 MB RAM.

## How the RAG works

Question -> parse role, city, skills, experience -> retrieve jobs with SQLite FTS5 (BM25) and notes by tags
-> LangChain prompt with that context -> Groq LLM. This is keyword retrieval, not vector embeddings,
chosen so it fits a free server. It routes and retrieves; it is not a multi-step tool-calling agent.

Resume: read in memory, never saved. Score = skill overlap (70) + role fit (15) + experience (10) + city (5).
It is a ranking aid, not a hiring probability.

## Real jobs

    python manage.py import_jobs jobs.csv

Columns: title,company,city,type,min_exp,max_exp,salary,skills,description,apply_url,posted
(`type` is `Full-time` or `Internship`). Only use data you are allowed to use.
For deployment, commit the CSV and change the `seed_jobs` line in the Dockerfile to import it.
Also remove the "Demo data" footer in `frontend/src/App.jsx`.

If Groq retires the model, change `GROQ_MODEL` (see console.groq.com/docs/models).

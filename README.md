# AiRojgar AI Agent

A chat-based career advisor: React + Django + LangChain RAG + Groq.
Jobs are **synthetic demo data** (fake companies and apply links).

## Features

- Sign up and log in; each user sees only their own chat history (search, rename, delete).
- One chat page. Job cards appear only when you ask for vacancies; click a card for details and apply.
- `+` menu: documents (PDF, DOCX, TXT, MD, CSV), images and screenshots, website links, plugin switches.
- Resume upload: best jobs with reasons and skills to learn.

## Structure

    backend/
      config/            Django settings and URLs
      api/               HTTP endpoints, login, history, rate limits
      chats/             saved conversations and messages
      jobs/              job database, skill catalog, seed/import commands
      rag/
        ingestion/       loaders.py (files, images, links), chunker.py
        embeddings.py    local embedding model
        vector_store.py  Chroma
        knowledge.py     indexes data/knowledge and job profiles
        uploads.py       per-chat file index (memory only)
        retrievers.py    hybrid search
        intent.py        filters, and "is the user asking for jobs?"
        prompts.py, llm.py, pipeline.py
      data/knowledge/    put your own notes, PDFs or DOCX here
      tests/
    frontend/src/
      components/  hooks/  services/  styles/

## RAG pipeline

    Indexing:  data -> loader -> chunking -> embeddings -> Chroma
    Answering: question -> hybrid retrieval -> prompt template -> LLM -> answer + sources

Job listings are searched with SQLite BM25 plus vectors over unique role/skill profiles.

## Run (Python 3.12+, Node 22+)

    cd backend
    python -m venv .venv
    .venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
    pip install -r requirements.txt
    copy .env.example .env          # add GROQ_API_KEY
    python manage.py migrate
    python manage.py seed_jobs
    python manage.py build_index    # run again after changing data/knowledge
    python manage.py runserver

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173. Tests: `python manage.py test tests`

## Deploy free (Render)

Create a free Postgres database (for example at neon.com) and copy its connection string.
Push to GitHub, then Render -> New -> Blueprint -> select the repo and enter `GROQ_API_KEY` and `DATABASE_URL`.
Without `DATABASE_URL`, accounts and chats are lost whenever the free server restarts.
The free plan sleeps after 15 idle minutes and has 512 MB RAM. If it runs out of memory, set `VECTOR_SEARCH=off`.

## Limits and privacy

- Chats are stored in the database. Whoever runs the server can read them.
- There is no password reset yet (no email is collected).
- Attached files are held in server memory for up to 2 hours and deleted on "New chat" or restart. Keep one worker.
- File excerpts and images are sent to Groq to generate answers. Emails and phone numbers are masked in text
  excerpts, but not inside images.
- 3 MB per file, 5 files per chat, about the first 40,000 characters of a long file are indexed.
- "Plugins" are the built-in job search and knowledge base switches, not third-party plugins.

## Real jobs

    python manage.py import_jobs jobs.csv

Columns: title,company,city,type,min_exp,max_exp,salary,skills,description,apply_url,posted

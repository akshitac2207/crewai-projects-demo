# 🤖 CrewAI Projects Demo

One web app that runs **5 CrewAI projects** (Crews and Flows) on free tools: **Groq** (LLM) and **Serper** (web search).
Pick a project in the sidebar, enter an input (or click a sample), and see the agents' output.

| # | Project | Type | Input | Output |
|---|---------|------|-------|--------|
| 01 | Blog Post Crew | Crew · Sequential | Topic | `blog_post.md` |
| 03 | Meeting Notes Crew | Crew · Parallel tasks (`async_execution=True`) | Transcript | `notes.md` |
| 05 | Customer Support Flow | Flow · Router | Support ticket | Category, priority, team, reply |
| 06 | Resume Screening Flow | Flow · Router | Job description + resumes (PDF/TXT) | `results.csv` + summaries / rejection emails |
| 08 | Content Repurposing Flow | Flow + Crews · `and_` | Article text or URL | LinkedIn post, tweet thread, newsletter |

## 📁 Folder structure

```
crewai_projects_demo/
├── app.py                          # Streamlit web app (UI for all 5 projects)
├── projects/
│   ├── blog_post_crew.py           # 01 - Crew, sequential
│   ├── meeting_notes_crew.py       # 03 - Crew, parallel tasks
│   ├── customer_support_flow.py    # 05 - Flow with @router
│   ├── resume_screening_flow.py    # 06 - Flow with @router + Summary Crew
│   └── content_repurposing_flow.py # 08 - Flow + 3 Crews joined with and_
├── samples/                        # Sample inputs for the demo
├── outputs/                        # Generated files are saved here
├── requirements.txt
├── .env.example                    # Copy to .env and add your keys
└── .streamlit/secrets.toml.example # Same keys, for Streamlit Cloud
```

Each file in `projects/` also runs on its own from the terminal, for example `python projects/blog_post_crew.py`.

## ▶️ Run on your laptop

```bash
pip install -r requirements.txt
copy .env.example .env        # Windows  (Mac/Linux: cp .env.example .env)
# open .env and paste your GROQ_API_KEY and SERPER_API_KEY
streamlit run app.py
```

The app opens at http://localhost:8501.

Get free keys here:
- Groq: https://console.groq.com/keys
- Serper: https://serper.dev (2,500 free searches)

## 🚀 Deploy (free) so anyone can open it with a link

**1. Push to GitHub**
```bash
git init
git add .
git commit -m "CrewAI projects demo"
git branch -M main
git remote add origin https://github.com/<your-username>/crewai-projects-demo.git
git push -u origin main
```
`.env` is in `.gitignore`, so your keys are **not** uploaded. Check that `.env` does not appear on GitHub.

**2. Deploy on Streamlit Community Cloud**
1. Go to https://share.streamlit.io and sign in with GitHub.
2. Click **Create app**, then **Deploy a public app from GitHub**.
3. Repository: `crewai-projects-demo` · Branch: `main` · Main file: `app.py`.
4. Open **Advanced settings**: set Python version **3.12** and paste this into **Secrets**:
   ```toml
   GROQ_API_KEY = "your_groq_key"
   SERPER_API_KEY = "your_serper_key"
   GROQ_MODEL = "groq/llama-3.1-8b-instant"
   ```
5. Click **Deploy**. The first build takes about 5 minutes. You then get a link like
   `https://crewai-projects-demo.streamlit.app` to share.

> **Why not Vercel?** Vercel runs Python as short serverless functions (10-60 s limit, 250 MB size limit).
> CrewAI is larger than that, and a crew run takes 1-3 minutes, so it fails there. Streamlit Cloud runs the app
> as a normal Python server, which suits CrewAI and is free.

## ⚙️ Notes

- **Model:** the default is `groq/llama-3.1-8b-instant` (same as in class). For better quality, set
  `GROQ_MODEL=groq/llama-3.3-70b-versatile` in `.env` or Secrets.
- **Rate limits:** Groq's free tier limits tokens per minute. If you see a rate-limit error, wait about a minute and run again.
  Long inputs are trimmed automatically to stay within the limit.
- **Groq fix:** every project includes the same `mark_cache_breakpoint` patch used in the notebook.
- **Outputs:** files are saved in `outputs/`. They also have download buttons in the app, because Streamlit Cloud
  does not keep saved files after a restart.

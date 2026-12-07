# ============================================================
# CrewAI Projects Demo - one web app for 5 CrewAI projects
# Run locally :  streamlit run app.py
# ============================================================

import os
import streamlit as st
from dotenv import load_dotenv

st.set_page_config(page_title="CrewAI Projects Demo", page_icon="🤖", layout="wide")

# ---------- API keys ----------
# Locally: from .env   |   On Streamlit Cloud: from the app's "Secrets"
load_dotenv()
try:
    for key in ["GROQ_API_KEY", "SERPER_API_KEY", "GROQ_MODEL"]:
        if key in st.secrets and not os.getenv(key):
            os.environ[key] = str(st.secrets[key])
except Exception:
    pass

# No CrewAI tracing prompts / telemetry inside a web app
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

SAMPLES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples")


def read_sample(name: str) -> str:
    with open(os.path.join(SAMPLES, name), "r", encoding="utf-8") as f:
        return f.read()


def set_sample(state_key: str, file_name: str):
    st.session_state[state_key] = read_sample(file_name)


# ---------- Simple styling (change freely later) ----------
st.markdown(
    """
    <style>
    .flow {display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:6px 0 18px;}
    .step {background:#F6F6F7;border:1px solid #E4E4E7;border-radius:8px;
           padding:6px 10px;font-size:13px;color:#1A1A1A;}
    .step b {color:#C93A31;}
    .arrow {color:#7A7A7A;}
    .tag {display:inline-block;background:#FF5A50;color:white;border-radius:6px;
          padding:2px 8px;font-size:12px;margin-right:6px;}
    </style>
    """,
    unsafe_allow_html=True,
)


def show_flow(steps):
    parts = []
    for i, (title, sub) in enumerate(steps):
        parts.append(f'<div class="step"><b>{title}</b><br>{sub}</div>')
        if i < len(steps) - 1:
            parts.append('<span class="arrow">➜</span>')
    st.markdown(f'<div class="flow">{"".join(parts)}</div>', unsafe_allow_html=True)


def header(number, title, tags, problem, steps):
    st.markdown(f"## {number} · {title}")
    st.markdown("".join(f'<span class="tag">{t}</span>' for t in tags), unsafe_allow_html=True)
    st.markdown(f"**Problem:** {problem}")
    show_flow(steps)


def keys_ok(need_serper=False) -> bool:
    if not os.getenv("GROQ_API_KEY"):
        st.error("GROQ_API_KEY is missing. Add it to your .env file (local) or the app Secrets (Streamlit Cloud).")
        return False
    if need_serper and not os.getenv("SERPER_API_KEY"):
        st.error("SERPER_API_KEY is missing. Add it to your .env file (local) or the app Secrets (Streamlit Cloud).")
        return False
    return True


def show_error(e: Exception):
    msg = str(e)
    st.error(f"Something went wrong: {msg[:500]}")
    if "rate" in msg.lower() or "429" in msg:
        st.info("Groq free-tier rate limit reached. Wait about a minute and try again.")


# ============================================================
# Page 1 - Blog Post Crew
# ============================================================
def page_blog():
    header(
        "01", "Blog Post Crew", ["Crew", "Sequential"],
        "Writing a well-researched blog post takes hours of searching, drafting and editing for every single topic.",
        [("Input", "topic"), ("Researcher", "Serper search"), ("Analyst", "Outline"),
         ("Writer", "600-word draft"), ("Editor", "Polish"), ("Output", "blog_post.md")],
    )

    topic = st.text_input("Blog topic", placeholder="e.g. AI in farming")

    if st.button("🚀 Write blog post", type="primary", disabled=not topic):
        if keys_ok(need_serper=True):
            from projects.blog_post_crew import run_blog_crew
            with st.spinner("4 agents are researching, outlining, writing and editing... (1-3 min)"):
                try:
                    st.session_state["blog_result"] = run_blog_crew(topic)
                except Exception as e:
                    show_error(e)

    if "blog_result" in st.session_state:
        st.divider()
        st.markdown(st.session_state["blog_result"])
        st.download_button("⬇️ Download blog_post.md", st.session_state["blog_result"], "blog_post.md")


# ============================================================
# Page 2 - Meeting Notes Crew
# ============================================================
def page_meeting():
    header(
        "03", "Meeting Notes Crew", ["Crew", "Parallel tasks"],
        "After every meeting someone must write the summary and chase action items, and details get lost.",
        [("Input", "transcript"), ("Summarizer ‖ Action Finder ‖ Decision Logger", "async_execution=True"),
         ("Formatter", "Waits for all three"), ("Output", "notes.md")],
    )

    st.button("Use sample transcript", on_click=set_sample, args=("transcript", "transcript.txt"))
    uploaded = st.file_uploader("Upload transcript (.txt)", type=["txt"])
    if uploaded is not None:
        st.session_state["transcript"] = uploaded.read().decode("utf-8", errors="ignore")
    transcript = st.text_area("Or paste the meeting transcript", key="transcript", height=250)

    if st.button("🚀 Create meeting notes", type="primary", disabled=not transcript.strip()):
        if keys_ok():
            from projects.meeting_notes_crew import run_meeting_crew
            with st.spinner("3 agents are working in parallel, then the formatter combines them..."):
                try:
                    st.session_state["meeting_result"] = run_meeting_crew(transcript[:12000])
                except Exception as e:
                    show_error(e)

    if "meeting_result" in st.session_state:
        st.divider()
        st.markdown(st.session_state["meeting_result"])
        st.download_button("⬇️ Download notes.md", st.session_state["meeting_result"], "notes.md")


# ============================================================
# Page 3 - Customer Support Flow
# ============================================================
def page_support():
    header(
        "05", "Customer Support Flow", ["Flow", "Router"],
        "Support tickets arrive mixed together, and each one has to be read, sorted and sent to the right person.",
        [("@start", "receive_ticket"), ("@listen", "categorize_ticket"), ("@router", "route_by_category"),
         ("billing / account_access / other", "One label wins"), ("@listen(or_)", "resolve_ticket")],
    )

    c1, c2, c3 = st.columns(3)
    c1.button("Sample: billing", on_click=set_sample, args=("ticket", "ticket_billing.txt"))
    c2.button("Sample: account access", on_click=set_sample, args=("ticket", "ticket_access.txt"))
    c3.button("Sample: feature request", on_click=set_sample, args=("ticket", "ticket_feature.txt"))

    name = st.text_input("Customer name", value="Meera")
    ticket = st.text_area("Ticket text", key="ticket", height=150)

    if st.button("🚀 Process ticket", type="primary", disabled=not ticket.strip()):
        if keys_ok():
            from projects.customer_support_flow import run_support_flow
            with st.spinner("Flow is categorizing, routing and resolving the ticket..."):
                try:
                    st.session_state["support_result"] = run_support_flow(name, ticket)
                except Exception as e:
                    show_error(e)

    if "support_result" in st.session_state:
        r = st.session_state["support_result"]
        st.divider()
        m1, m2, m3 = st.columns(3)
        m1.metric("Category", r["category"])
        m2.metric("Priority", r["priority"])
        m3.metric("Routed to", r["team"])
        st.markdown("#### Reply to customer")
        st.markdown(r["resolution"])


# ============================================================
# Page 4 - Resume Screening Flow
# ============================================================
def page_resume():
    header(
        "06", "Resume Screening Flow", ["Flow", "Router"],
        "One job post brings hundreds of resumes, and reading each one takes recruiters days.",
        [("@start", "load_resume"), ("@listen", "score_resume (0-10)"), ("@router", "Score 7 or more?"),
         ("shortlist → Summary Crew", "reject → draft_rejection"), ("@listen(or_)", "results.csv")],
    )

    st.button("Use sample job description", on_click=set_sample, args=("jd", "job_description.txt"))
    jd = st.text_area("Job description", key="jd", height=180)

    files = st.file_uploader("Upload resumes (.pdf or .txt) - you can select many", type=["pdf", "txt"],
                             accept_multiple_files=True)
    use_samples = st.checkbox("Or use the 2 sample resumes")

    if st.button("🚀 Screen resumes", type="primary", disabled=not jd.strip()):
        if keys_ok():
            from projects.resume_screening_flow import run_resume_flow, read_resume_file

            resumes = []
            if files:
                resumes = [(f.name, read_resume_file(f)) for f in files]
            elif use_samples:
                folder = os.path.join(SAMPLES, "resumes")
                resumes = [(n, read_sample(os.path.join("resumes", n))) for n in sorted(os.listdir(folder))]

            if not resumes:
                st.warning("Upload at least one resume or tick 'use the sample resumes'.")
            else:
                results = []
                progress = st.progress(0.0)
                for i, (resume_name, text) in enumerate(resumes):
                    with st.spinner(f"Screening {resume_name}..."):
                        try:
                            results.append(run_resume_flow(jd, resume_name, text))
                        except Exception as e:
                            show_error(e)
                    progress.progress((i + 1) / len(resumes))
                st.session_state["resume_results"] = results

    if st.session_state.get("resume_results"):
        import pandas as pd
        results = st.session_state["resume_results"]
        df = pd.DataFrame(results)[["resume", "score", "decision", "reason"]]
        st.divider()
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button("⬇️ Download results.csv", df.to_csv(index=False), "results.csv")

        for r in results:
            icon = "✅" if r["decision"] == "Shortlisted" else "✉️"
            with st.expander(f"{icon} {r['resume']} - {r['score']}/10 - {r['decision']}"):
                st.markdown(r["summary"] or r["rejection_email"])


# ============================================================
# Page 5 - Content Repurposing Flow
# ============================================================
def page_content():
    header(
        "08", "Content Repurposing Flow", ["Flow + Crews", "and_"],
        "One long article should become a LinkedIn post, a tweet thread and a newsletter, but rewriting it three times wastes a day.",
        [("@start", "load_article"), ("@listen", "extract_points"),
         ("LinkedIn ‖ Twitter ‖ Newsletter Crews", "Run side by side"), ("@listen(and_)", "publish_pack")],
    )

    url = st.text_input("Article URL (optional)", placeholder="https://...")
    st.button("Use sample article", on_click=set_sample, args=("article", "article.txt"))
    article = st.text_area("Or paste the article text", key="article", height=220)

    if st.button("🚀 Repurpose content", type="primary", disabled=not (url.strip() or article.strip())):
        if keys_ok():
            from projects.content_repurposing_flow import run_content_flow
            with st.spinner("Extracting key points, then 3 crews write side by side..."):
                try:
                    st.session_state["content_result"] = run_content_flow(
                        article_text=article.strip(), article_url=url.strip()
                    )
                except Exception as e:
                    show_error(e)

    if "content_result" in st.session_state:
        r = st.session_state["content_result"]
        st.divider()
        with st.expander("Key points extracted"):
            st.markdown(r["key_points"])
        t1, t2, t3 = st.tabs(["LinkedIn post", "Twitter thread", "Newsletter"])
        for tab, key, file_name in [(t1, "linkedin_post", "linkedin_post.md"),
                                    (t2, "twitter_thread", "twitter_thread.md"),
                                    (t3, "newsletter", "newsletter.md")]:
            with tab:
                st.markdown(r[key])
                st.download_button(f"⬇️ Download {file_name}", r[key], file_name, key=f"dl_{key}")


# ============================================================
# Sidebar navigation
# ============================================================
PAGES = {
    "01 · Blog Post Crew": page_blog,
    "03 · Meeting Notes Crew": page_meeting,
    "05 · Customer Support Flow": page_support,
    "06 · Resume Screening Flow": page_resume,
    "08 · Content Repurposing Flow": page_content,
}

with st.sidebar:
    st.title("🤖 CrewAI Projects")
    st.caption("5 projects built with CrewAI Crews and Flows, on free tools (Groq + Serper).")
    choice = st.radio("Choose a project", list(PAGES.keys()))
    st.divider()
    st.caption(f"Model: `{os.getenv('GROQ_MODEL', 'groq/llama-3.1-8b-instant')}`")

PAGES[choice]()

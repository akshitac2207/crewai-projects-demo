# ============================================================
# Project 06 - Resume Screening Flow  (Flow, Router)
# Problem : One job post brings hundreds of resumes, and reading each
#           one takes recruiters days.
# Flow    : load_resume -> score_resume (0-10) -> check_score
#           -> "shortlist": Summary Crew (strengths and gaps)
#           -> "reject"   : draft_rejection (polite email)
#           -> save_results (or_) -> results.csv
# ============================================================

import os
import re
import csv
import json
from dotenv import load_dotenv
from pydantic import BaseModel
from pypdf import PdfReader

from crewai import Agent, Task, Crew, Process, LLM
from crewai.flow.flow import Flow, start, listen, router, or_

# ✅ Fix for Groq + CrewAI cache_breakpoint issue
import crewai.llms.cache as crewai_cache
crewai_cache.mark_cache_breakpoint = lambda msg: msg

load_dotenv()

llm = LLM(
    model=os.getenv("GROQ_MODEL", "groq/llama-3.1-8b-instant"),
    api_key=os.getenv("GROQ_API_KEY"),
    temperature=0.1
)

SHORTLIST_SCORE = 7
RESULTS_FILE = "outputs/results.csv"


# ---------- Helper: read a resume file (PDF or text) ----------
def read_resume_file(path_or_file) -> str:
    """Reads text from a .pdf or .txt resume. Accepts a path or an uploaded file object."""
    name = getattr(path_or_file, "name", str(path_or_file)).lower()
    if name.endswith(".pdf"):
        reader = PdfReader(path_or_file)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if hasattr(path_or_file, "read"):
        return path_or_file.read().decode("utf-8", errors="ignore")
    with open(path_or_file, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


# ---------- Flow state ----------
class ResumeState(BaseModel):
    job_description: str = ""
    resume_name: str = ""
    resume_text: str = ""
    score: int = 0
    score_reason: str = ""
    decision: str = ""
    summary: str = ""
    rejection_email: str = ""


hiring_analyst = Agent(
    role="Hiring Analyst Agent",
    goal="Explain a candidate's strengths and gaps against the job description.",
    backstory=(
        "You are an experienced technical recruiter. You give fair, "
        "evidence-based summaries a hiring manager can act on quickly."
    ),
    llm=llm,
    verbose=True
)


class ResumeScreeningFlow(Flow[ResumeState]):

    @start()
    def load_resume(self):
        # Keep prompts small for the free Groq tier
        self.state.resume_text = self.state.resume_text[:6000]
        self.state.job_description = self.state.job_description[:3000]
        print(f"📄 Loaded resume: {self.state.resume_name}")

    @listen(load_resume)
    def score_resume(self):
        # Direct LLM call, score 0 to 10
        prompt = (
            "You are screening a resume for a job.\n\n"
            f"JOB DESCRIPTION:\n{self.state.job_description}\n\n"
            f"RESUME:\n{self.state.resume_text}\n\n"
            "Score how well the resume matches the job from 0 to 10. "
            'Reply ONLY with JSON like: {"score": 7, "reason": "one sentence"}'
        )
        response = str(llm.call(prompt))

        try:
            data = json.loads(re.search(r"\{.*\}", response, re.S).group())
            score = int(data.get("score", 0))
            reason = str(data.get("reason", ""))
        except Exception:
            numbers = re.findall(r"\b(10|[0-9])\b", response)
            score = int(numbers[0]) if numbers else 0
            reason = response[:200]

        self.state.score = max(0, min(10, score))
        self.state.score_reason = reason
        print(f"⭐ Score: {self.state.score}/10")

    @router(score_resume)
    def check_score(self):
        if self.state.score >= SHORTLIST_SCORE:
            return "shortlist"
        return "reject"

    @listen("shortlist")
    def summary_crew(self):
        self.state.decision = "Shortlisted"

        summary_task = Task(
            description=(
                f"JOB DESCRIPTION:\n{self.state.job_description}\n\n"
                f"RESUME:\n{self.state.resume_text}\n\n"
                "Write a short candidate summary for the hiring manager."
            ),
            expected_output=(
                "Markdown with three headings: Strengths (3 bullets), "
                "Gaps (2 bullets), Interview questions (2 bullets)."
            ),
            agent=hiring_analyst
        )

        crew = Crew(
            agents=[hiring_analyst],
            tasks=[summary_task],
            process=Process.sequential,
            verbose=True
        )

        result = crew.kickoff()
        self.state.summary = str(result.raw)

    @listen("reject")
    def draft_rejection(self):
        self.state.decision = "Rejected"

        # Direct LLM call for a polite email
        prompt = (
            "Write a short, polite rejection email (under 100 words) to the candidate "
            "below. Thank them, do not list weaknesses, and encourage them to apply again.\n\n"
            f"Candidate resume (for their name):\n{self.state.resume_text[:1500]}"
        )
        self.state.rejection_email = str(llm.call(prompt)).strip()

    @listen(or_(summary_crew, draft_rejection))
    def save_results(self):
        os.makedirs("outputs", exist_ok=True)
        new_file = not os.path.exists(RESULTS_FILE)

        with open(RESULTS_FILE, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if new_file:
                writer.writerow(["resume", "score", "decision", "reason"])
            writer.writerow([
                self.state.resume_name,
                self.state.score,
                self.state.decision,
                self.state.score_reason,
            ])

        print(f"✅ Saved: {self.state.resume_name} -> {self.state.decision}")
        return self.state.decision


def run_resume_flow(job_description: str, resume_name: str, resume_text: str) -> dict:
    flow = ResumeScreeningFlow()
    flow.kickoff(inputs={
        "job_description": job_description,
        "resume_name": resume_name,
        "resume_text": resume_text,
    })
    return {
        "resume": flow.state.resume_name,
        "score": flow.state.score,
        "decision": flow.state.decision,
        "reason": flow.state.score_reason,
        "summary": flow.state.summary,
        "rejection_email": flow.state.rejection_email,
    }


if __name__ == "__main__":
    jd_path = input("Job description file (e.g. samples/job_description.txt): ")
    folder = input("Folder with resumes (.pdf / .txt) (e.g. samples/resumes): ")

    job_description = read_resume_file(jd_path)

    for file_name in os.listdir(folder):
        if file_name.lower().endswith((".pdf", ".txt")):
            text = read_resume_file(os.path.join(folder, file_name))
            result = run_resume_flow(job_description, file_name, text)
            print(f"\n{file_name}: {result['score']}/10 -> {result['decision']}")

    print(f"\n================ Results saved to {RESULTS_FILE} ================")

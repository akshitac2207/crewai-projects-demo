# ============================================================
# Project 08 - Content Repurposing Flow  (Flow + Crews, and_)
# Problem : One long article should become a LinkedIn post, a tweet
#           thread and a newsletter, but rewriting it three times
#           wastes a day.
# Flow    : load_article -> extract_points
#           -> LinkedIn Crew | Twitter Crew | Newsletter Crew (side by side)
#           -> publish_pack (and_) -> 3 files saved
# ============================================================

import os
from dotenv import load_dotenv
from pydantic import BaseModel

from crewai import Agent, Task, Crew, Process, LLM
from crewai.flow.flow import Flow, start, listen, and_
from crewai_tools import ScrapeWebsiteTool

# ✅ Fix for Groq + CrewAI cache_breakpoint issue
import crewai.llms.cache as crewai_cache
crewai_cache.mark_cache_breakpoint = lambda msg: msg

load_dotenv()

llm = LLM(
    model=os.getenv("GROQ_MODEL", "groq/llama-3.1-8b-instant"),
    api_key=os.getenv("GROQ_API_KEY"),
    temperature=0.5
)


# ---------- Flow state ----------
class ContentState(BaseModel):
    article_url: str = ""
    article_text: str = ""
    key_points: str = ""
    linkedin_post: str = ""
    twitter_thread: str = ""
    newsletter: str = ""


linkedin_writer = Agent(
    role="LinkedIn Content Writer",
    goal="Turn key points into an engaging LinkedIn post.",
    backstory=(
        "You write professional LinkedIn posts with a strong opening hook "
        "and a clear takeaway."
    ),
    llm=llm,
    verbose=True
)

twitter_writer = Agent(
    role="Twitter Thread Writer",
    goal="Turn key points into a punchy 6-tweet thread.",
    backstory=(
        "You write viral, easy-to-read tweet threads. Every tweet is under "
        "280 characters."
    ),
    llm=llm,
    verbose=True
)

newsletter_writer = Agent(
    role="Newsletter Writer",
    goal="Turn key points into a short email newsletter section.",
    backstory=(
        "You write friendly newsletters that readers actually open: "
        "a short intro and scannable bullets."
    ),
    llm=llm,
    verbose=True
)


def run_single_agent_crew(agent, description, expected_output) -> str:
    """Small helper: a crew with one agent and one task."""
    task = Task(description=description, expected_output=expected_output, agent=agent)
    crew = Crew(agents=[agent], tasks=[task], process=Process.sequential, verbose=True)
    return str(crew.kickoff().raw)


class ContentRepurposingFlow(Flow[ContentState]):

    @start()
    def load_article(self):
        # URL or pasted text
        if self.state.article_url and not self.state.article_text:
            scrape_tool = ScrapeWebsiteTool(website_url=self.state.article_url)
            self.state.article_text = str(scrape_tool.run())
        # Keep prompts small for the free Groq tier
        self.state.article_text = self.state.article_text[:8000]
        print(f"📰 Article loaded ({len(self.state.article_text)} characters)")

    @listen(load_article)
    def extract_points(self):
        # Direct LLM call
        prompt = (
            "Extract the 5 most important key points from this article as short bullets. "
            "Keep facts and numbers exactly as written.\n\n"
            f"ARTICLE:\n{self.state.article_text}"
        )
        self.state.key_points = str(llm.call(prompt)).strip()

    # ----- These three run side by side after extract_points -----
    @listen(extract_points)
    def linkedin_crew(self):
        self.state.linkedin_post = run_single_agent_crew(
            linkedin_writer,
            f"Write a LinkedIn post from these key points:\n{self.state.key_points}",
            "A LinkedIn post of about 150 words that starts with a hook and ends with a question.",
        )

    @listen(extract_points)
    def twitter_crew(self):
        self.state.twitter_thread = run_single_agent_crew(
            twitter_writer,
            f"Write a tweet thread from these key points:\n{self.state.key_points}",
            "Exactly 6 numbered tweets (1/6 ... 6/6), each under 280 characters.",
        )

    @listen(extract_points)
    def newsletter_crew(self):
        self.state.newsletter = run_single_agent_crew(
            newsletter_writer,
            f"Write a newsletter section from these key points:\n{self.state.key_points}",
            "A subject line, a 2-3 sentence intro, and 3 bullet points.",
        )

    # ----- Runs only when ALL three crews are done -----
    @listen(and_(linkedin_crew, twitter_crew, newsletter_crew))
    def publish_pack(self):
        os.makedirs("outputs", exist_ok=True)
        files = {
            "outputs/linkedin_post.md": self.state.linkedin_post,
            "outputs/twitter_thread.md": self.state.twitter_thread,
            "outputs/newsletter.md": self.state.newsletter,
        }
        for path, content in files.items():
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
        print("✅ 3 files saved in outputs/")
        return list(files.keys())


def run_content_flow(article_text: str = "", article_url: str = "") -> dict:
    flow = ContentRepurposingFlow()
    flow.kickoff(inputs={"article_text": article_text, "article_url": article_url})
    return {
        "key_points": flow.state.key_points,
        "linkedin_post": flow.state.linkedin_post,
        "twitter_thread": flow.state.twitter_thread,
        "newsletter": flow.state.newsletter,
    }


if __name__ == "__main__":
    source = input("Paste an article URL, or a path to a .txt file: ").strip()

    if source.startswith("http"):
        result = run_content_flow(article_url=source)
    else:
        with open(source, "r", encoding="utf-8") as f:
            result = run_content_flow(article_text=f.read())

    for key, value in result.items():
        print(f"\n================ {key.upper()} ================\n")
        print(value)

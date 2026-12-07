# ============================================================
# Project 01 - Blog Post Crew  (Crew, Sequential)
# Problem : Writing a well-researched blog post takes hours of
#           searching, drafting and editing for every topic.
# Flow    : topic -> Researcher -> Analyst -> Writer -> Editor -> blog_post.md
# ============================================================

import os
from dotenv import load_dotenv

from crewai import Agent, Task, Crew, Process, LLM
from crewai_tools import SerperDevTool

# ✅ Fix for Groq + CrewAI cache_breakpoint issue
import crewai.llms.cache as crewai_cache
crewai_cache.mark_cache_breakpoint = lambda msg: msg

load_dotenv()

search_tool = SerperDevTool()

llm = LLM(
    model=os.getenv("GROQ_MODEL", "groq/llama-3.1-8b-instant"),
    api_key=os.getenv("GROQ_API_KEY"),
    temperature=0.3
)

researcher = Agent(
    role="Senior Research Agent",
    goal="Research the topic and collect accurate, useful information.",
    backstory=(
        "You are an expert researcher. You collect key facts, trends, "
        "examples, and references from reliable sources."
    ),
    tools=[search_tool],
    llm=llm,
    verbose=True
)

analyst = Agent(
    role="Content Analyst Agent",
    goal="Analyze the research and extract the most important insights.",
    backstory=(
        "You are an expert content strategist. You convert raw research "
        "into structured insights, key points, and a clear content outline."
    ),
    llm=llm,
    verbose=True
)

writer = Agent(
    role="Blog Writer Agent",
    goal="Write a beginner-friendly blog post from the analyzed insights.",
    backstory=(
        "You are a clear and practical blog writer. You explain complex "
        "topics in simple language with examples."
    ),
    llm=llm,
    verbose=True
)

editor = Agent(
    role="Editor Agent",
    goal="Improve clarity, grammar, flow, and final presentation.",
    backstory=(
        "You are an experienced editor. You polish content and make it "
        "easy to read, structured, and professional."
    ),
    llm=llm,
    verbose=True
)


def build_blog_crew(topic: str):
    research_task = Task(
        description=(
            f"Research the topic: {topic}. "
            "Collect important facts, use cases, beginner-friendly examples, "
            "and useful references."
        ),
        expected_output=(
            "A structured research summary with key facts, examples, "
            "use cases, and references."
        ),
        agent=researcher
    )

    analysis_task = Task(
        description=(
            f"Analyze the research for the topic: {topic}. "
            "Create a clear blog outline with key sections and main points."
        ),
        expected_output=(
            "A blog outline with introduction, main sections, examples, "
            "and conclusion."
        ),
        agent=analyst,
        context=[research_task]
    )

    writing_task = Task(
        description=(
            f"Write a complete beginner-friendly blog post (about 600 words) on: {topic}. "
            "Use the outline and research. Keep it simple, structured, "
            "and practical."
        ),
        expected_output=(
            "A complete blog post in markdown with title, introduction, headings, "
            "examples, and conclusion."
        ),
        agent=writer,
        context=[research_task, analysis_task]
    )

    editing_task = Task(
        description=(
            "Review and improve the blog post. Fix grammar, improve flow, "
            "make it more readable, and add a strong final summary. "
            "Return ONLY the final blog post in markdown."
        ),
        expected_output=(
            "Final polished blog post in markdown, ready to publish."
        ),
        agent=editor,
        context=[writing_task]
    )

    crew = Crew(
        agents=[researcher, analyst, writer, editor],
        tasks=[research_task, analysis_task, writing_task, editing_task],
        process=Process.sequential,
        verbose=True
    )

    return crew


def run_blog_crew(topic: str) -> str:
    """Runs the crew and saves the result to outputs/blog_post.md"""
    crew = build_blog_crew(topic)
    result = crew.kickoff()
    blog = str(result.raw)

    os.makedirs("outputs", exist_ok=True)
    with open("outputs/blog_post.md", "w", encoding="utf-8") as f:
        f.write(blog)

    return blog


if __name__ == "__main__":
    topic = input("Enter blog topic: ")
    result = run_blog_crew(topic)

    print("\n\n================ FINAL BLOG ================\n")
    print(result)

# ============================================================
# Project 03 - Meeting Notes Crew  (Crew, Parallel tasks)
# Problem : After every meeting someone must write the summary and
#           chase action items, and details get lost.
# Flow    : transcript -> [Summarizer | Action Finder | Decision Logger]
#           (async_execution=True)  -> Formatter -> notes.md
# ============================================================

import os
from dotenv import load_dotenv

from crewai import Agent, Task, Crew, Process, LLM

# ✅ Fix for Groq + CrewAI cache_breakpoint issue
import crewai.llms.cache as crewai_cache
crewai_cache.mark_cache_breakpoint = lambda msg: msg

load_dotenv()

llm = LLM(
    model=os.getenv("GROQ_MODEL", "groq/llama-3.1-8b-instant"),
    api_key=os.getenv("GROQ_API_KEY"),
    temperature=0.2
)

summarizer = Agent(
    role="Meeting Summarizer Agent",
    goal="Summarize the meeting in exactly 5 short lines.",
    backstory=(
        "You are an executive assistant who writes crisp meeting summaries "
        "that busy people can read in 20 seconds."
    ),
    llm=llm,
    verbose=True
)

action_finder = Agent(
    role="Action Item Finder Agent",
    goal="Find every action item with its owner and due date.",
    backstory=(
        "You are a project manager. You never miss a task that someone "
        "agreed to do, and you always note who owns it and when it is due."
    ),
    llm=llm,
    verbose=True
)

decision_logger = Agent(
    role="Decision Logger Agent",
    goal="List every decision that was made in the meeting.",
    backstory=(
        "You are a careful note-taker who records final decisions, "
        "not discussions or ideas that were only suggested."
    ),
    llm=llm,
    verbose=True
)

formatter = Agent(
    role="Notes Formatter Agent",
    goal="Combine the summary, action items and decisions into clean meeting notes.",
    backstory=(
        "You are a documentation expert. You turn rough notes into a neat, "
        "well-structured markdown document."
    ),
    llm=llm,
    verbose=True
)


def build_meeting_crew(transcript: str):
    summary_task = Task(
        description=(
            "Read this meeting transcript and write a 5-line summary.\n\n"
            f"TRANSCRIPT:\n{transcript}"
        ),
        expected_output="Exactly 5 bullet lines summarizing the meeting.",
        agent=summarizer,
        async_execution=True
    )

    action_task = Task(
        description=(
            "Read this meeting transcript and list every action item. "
            "For each one give: task, owner, due date (write 'Not set' if missing).\n\n"
            f"TRANSCRIPT:\n{transcript}"
        ),
        expected_output="A markdown table with columns: Task | Owner | Due date.",
        agent=action_finder,
        async_execution=True
    )

    decision_task = Task(
        description=(
            "Read this meeting transcript and list every decision that was made.\n\n"
            f"TRANSCRIPT:\n{transcript}"
        ),
        expected_output="A bullet list of decisions made in the meeting.",
        agent=decision_logger,
        async_execution=True
    )

    format_task = Task(
        description=(
            "Combine the summary, action items and decisions into final meeting notes. "
            "Use these headings: ## Summary, ## Action Items, ## Decisions. "
            "Do not invent anything that is not in the inputs."
        ),
        expected_output="Final meeting notes in markdown with the three headings.",
        agent=formatter,
        context=[summary_task, action_task, decision_task]   # waits for all three
    )

    crew = Crew(
        agents=[summarizer, action_finder, decision_logger, formatter],
        tasks=[summary_task, action_task, decision_task, format_task],
        process=Process.sequential,
        verbose=True
    )

    return crew


def run_meeting_crew(transcript: str) -> str:
    """Runs the crew and saves the result to outputs/notes.md"""
    crew = build_meeting_crew(transcript)
    result = crew.kickoff()
    notes = str(result.raw)

    os.makedirs("outputs", exist_ok=True)
    with open("outputs/notes.md", "w", encoding="utf-8") as f:
        f.write(notes)

    return notes


if __name__ == "__main__":
    path = input("Enter transcript file path (e.g. samples/transcript.txt): ")
    with open(path, "r", encoding="utf-8") as f:
        transcript = f.read()

    result = run_meeting_crew(transcript)

    print("\n\n================ MEETING NOTES ================\n")
    print(result)

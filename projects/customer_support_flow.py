# ============================================================
# Project 05 - Customer Support Flow  (Flow, Router)
# Problem : Support tickets arrive mixed together, and each one has to
#           be read, sorted and sent to the right person.
# Flow    : receive_ticket -> categorize_ticket -> route_by_category
#           -> handle_billing / handle_access / handle_other
#           -> resolve_ticket (or_)
# ============================================================

import os
from dotenv import load_dotenv
from pydantic import BaseModel

from crewai import Agent, Task, Crew, Process, LLM
from crewai.flow.flow import Flow, start, listen, router, or_

# ✅ Fix for Groq + CrewAI cache_breakpoint issue
import crewai.llms.cache as crewai_cache
crewai_cache.mark_cache_breakpoint = lambda msg: msg

load_dotenv()

llm = LLM(
    model=os.getenv("GROQ_MODEL", "groq/llama-3.1-8b-instant"),
    api_key=os.getenv("GROQ_API_KEY"),
    temperature=0.2
)

CATEGORIES = ["billing", "account_access", "technical", "feature_request"]


# ---------- Flow state (plain Python state) ----------
class TicketState(BaseModel):
    customer_name: str = ""
    ticket_text: str = ""
    category: str = ""
    priority: str = ""
    team: str = ""
    resolution: str = ""


support_agent = Agent(
    role="Customer Support Agent",
    goal="Write a helpful, polite reply that resolves the customer's ticket.",
    backstory=(
        "You are a friendly senior support agent. You give clear next steps "
        "and never promise things you cannot do."
    ),
    llm=llm,
    verbose=True
)


class CustomerSupportFlow(Flow[TicketState]):

    @start()
    def receive_ticket(self):
        # State is filled from kickoff(inputs={...})
        print(f"📩 Ticket received from {self.state.customer_name}")

    @listen(receive_ticket)
    def categorize_ticket(self):
        # Direct LLM call (no agent needed for a simple label)
        prompt = (
            "Classify this customer support ticket into exactly ONE category: "
            f"{', '.join(CATEGORIES)}.\n"
            "Reply with only the category word, nothing else.\n\n"
            f"Ticket: {self.state.ticket_text}"
        )
        response = str(llm.call(prompt)).strip().lower()

        category = "technical"
        for c in CATEGORIES:
            if c in response.replace(" ", "_"):
                category = c
                break

        self.state.category = category
        print(f"🏷️ Category: {category}")

    @router(categorize_ticket)
    def route_by_category(self):
        if self.state.category == "billing":
            return "billing"
        elif self.state.category == "account_access":
            return "account_access"
        else:
            return "other"          # technical, feature_request

    @listen("billing")
    def handle_billing(self):
        self.state.priority = "high"
        self.state.team = "Billing Team"

    @listen("account_access")
    def handle_access(self):
        self.state.priority = "high"
        self.state.team = "Account Security Team"

    @listen("other")
    def handle_other(self):
        if self.state.category == "technical":
            self.state.priority = "medium"
            self.state.team = "Technical Support Team"
        else:
            self.state.priority = "low"
            self.state.team = "Product Team"

    @listen(or_(handle_billing, handle_access, handle_other))
    def resolve_ticket(self):
        reply_task = Task(
            description=(
                f"Customer name: {self.state.customer_name}\n"
                f"Ticket category: {self.state.category}\n"
                f"Assigned team: {self.state.team}\n"
                f"Ticket: {self.state.ticket_text}\n\n"
                "Write a short reply email to the customer that acknowledges the issue, "
                "gives clear next steps, and mentions which team is handling it."
            ),
            expected_output="A short, polite reply email (under 150 words).",
            agent=support_agent
        )

        crew = Crew(
            agents=[support_agent],
            tasks=[reply_task],
            process=Process.sequential,
            verbose=True
        )

        result = crew.kickoff()
        self.state.resolution = str(result.raw)
        return self.state.resolution


def run_support_flow(customer_name: str, ticket_text: str) -> dict:
    flow = CustomerSupportFlow()
    flow.kickoff(inputs={"customer_name": customer_name, "ticket_text": ticket_text})
    return {
        "category": flow.state.category,
        "priority": flow.state.priority,
        "team": flow.state.team,
        "resolution": flow.state.resolution,
    }


if __name__ == "__main__":
    name = input("Customer name: ")
    ticket = input("Ticket text: ")
    result = run_support_flow(name, ticket)

    print("\n\n================ TICKET RESULT ================\n")
    for key, value in result.items():
        print(f"{key.upper()}: {value}\n")

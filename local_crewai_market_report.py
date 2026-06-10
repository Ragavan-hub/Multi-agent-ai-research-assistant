"""
Production-ready local CrewAI market research workflow powered by Ollama.

This script uses:
- CrewAI for agent orchestration
- CrewAI LLM with Ollama backend
- A sequential two-agent pipeline that researches and writes a report
"""

from __future__ import annotations

import sys
from typing import Any, Dict

try:
    from crewai import Agent, Crew, Process, Task, LLM
except ImportError as exc:
    missing_package_hint = (
        "Required dependencies are missing. Install them with:\n"
        "pip install crewai"
    )
    raise SystemExit(f"{missing_package_hint}\n\nOriginal error: {exc}") from exc


# Configuration
OLLAMA_MODEL_NAME = "ollama/llama3.1"
OLLAMA_BASE_URL = "http://localhost:11434"
OUTPUT_FILE = "ai_market_report.md"


def build_local_llm() -> LLM:
    """
    Create the local Ollama-backed LLM shared by every agent.
    """
    return LLM(
        model=OLLAMA_MODEL_NAME,
        base_url=OLLAMA_BASE_URL,
        temperature=0.2,
    )


def build_agents(llm: LLM) -> tuple[Agent, Agent]:
    """
    Construct the research and writing agents.
    """

    analyst = Agent(
        role="Senior Market Research Analyst",
        goal=(
            "Analyze trends and provide structured insights "
            "about a given topic."
        ),
        backstory=(
            "A veteran market analyst who identifies trends, "
            "opportunities, risks, and future outlooks."
        ),
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )

    writer = Agent(
        role="Professional Tech Writer",
        goal=(
            "Transform research into clear, engaging, and "
            "well-structured reports."
        ),
        backstory=(
            "An expert technical writer who converts research "
            "into polished business-ready documentation."
        ),
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )

    return analyst, writer


def build_tasks(
    analyst: Agent,
    writer: Agent,
) -> tuple[Task, Task]:
    """
    Define research and writing tasks.
    """

    research_task = Task(
        description=(
            "Research the topic '{topic}' and identify:\n"
            "1. Top 3 growth/adoption drivers.\n"
            "2. Major challenges.\n"
            "3. Future outlook.\n\n"
            "Provide concise and structured findings."
        ),
        expected_output=(
            "A structured bullet-point research summary."
        ),
        agent=analyst,
    )

    writing_task = Task(
        description=(
            "Using the research findings, create a professional "
            "markdown report about '{topic}'.\n\n"
            "The report must contain:\n"
            "- Executive Summary\n"
            "- Key Findings\n"
            "- Challenges\n"
            "- Future Outlook\n"
            "- Conclusion"
        ),
        expected_output=(
            "A complete markdown report."
        ),
        agent=writer,
        context=[research_task],
        output_file=OUTPUT_FILE,
    )

    return research_task, writing_task


def build_crew() -> Crew:
    """
    Assemble CrewAI workflow.
    """

    llm = build_local_llm()

    analyst, writer = build_agents(llm)

    research_task, writing_task = build_tasks(
        analyst,
        writer,
    )

    return Crew(
        agents=[analyst, writer],
        tasks=[research_task, writing_task],
        process=Process.sequential,
        verbose=True,
    )


def run_workflow(inputs: Dict[str, Any]) -> str:
    """
    Execute workflow and return final report.
    """

    crew = build_crew()

    result = crew.kickoff(inputs=inputs)

    return str(result)

if __name__ == "__main__":

    topic = input("\nEnter a topic for research: ")

    user_inputs = {
        "topic": topic
    }

    print("[STARTUP] Initializing CrewAI workflow...")
    print(
        f"[STARTUP] Connecting to {OLLAMA_MODEL_NAME} "
        f"at {OLLAMA_BASE_URL}"
    )

    try:
        final_report = run_workflow(user_inputs)

        print("\n[SUCCESS] Workflow completed.")
        print(f"[SUCCESS] Report saved to: {OUTPUT_FILE}")

        print("\n===== FINAL REPORT =====\n")
        print(final_report)

    except Exception as exc:
        print(
            f"[ERROR] Workflow execution failed: {exc}",
            file=sys.stderr,
        )
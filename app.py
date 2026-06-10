from crewai import Agent, Crew, Process, Task, LLM
import streamlit as st

# Configuration
OLLAMA_MODEL_NAME = "ollama/llama3.1"
OLLAMA_BASE_URL = "http://localhost:11434"


def build_local_llm():
    return LLM(
        model=OLLAMA_MODEL_NAME,
        base_url=OLLAMA_BASE_URL,
        temperature=0.2,
    )


def build_agents(llm):
    analyst = Agent(
        role="Senior Market Research Analyst",
        goal="Analyze trends and provide structured insights about a given topic.",
        backstory="A veteran market analyst who identifies trends, opportunities, risks, and future outlooks.",
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )

    writer = Agent(
        role="Professional Tech Writer",
        goal="Transform research into clear, engaging, and structured reports.",
        backstory="An expert technical writer who converts research into polished documentation.",
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )

    return analyst, writer


def build_tasks(analyst, writer):
    research_task = Task(
        description=(
            "Research the topic '{topic}' and identify:\n"
            "1. Top 3 growth/adoption drivers.\n"
            "2. Major challenges.\n"
            "3. Future outlook."
        ),
        expected_output="A structured bullet-point research summary.",
        agent=analyst,
    )

    writing_task = Task(
        description=(
            "Using the research findings, create a professional markdown report "
            "about '{topic}' with Executive Summary, Key Findings, "
            "Challenges, Future Outlook, and Conclusion."
        ),
        expected_output="A complete markdown report.",
        agent=writer,
        context=[research_task],
    )

    return research_task, writing_task


def run_workflow(topic):
    llm = build_local_llm()

    analyst, writer = build_agents(llm)

    research_task, writing_task = build_tasks(
        analyst,
        writer,
    )

    crew = Crew(
        agents=[analyst, writer],
        tasks=[research_task, writing_task],
        process=Process.sequential,
        verbose=True,
    )

    result = crew.kickoff(
        inputs={
            "topic": topic
        }
    )

    return str(result)


# ---------------- STREAMLIT UI ----------------

st.set_page_config(
    page_title="Multi-Agent AI Research Assistant",
    page_icon="🤖",
)

st.title("🤖 Multi-Agent AI Research Assistant")
st.write(
    "Generate professional market research reports using CrewAI + Ollama"
)

topic = st.text_input(
    "Enter a research topic",
    placeholder="Example: Future of AI in Healthcare"
)

if st.button("Generate Report"):
    if topic.strip():

        with st.spinner("Research Agent and Writer Agent are working..."):

            report = run_workflow(topic)

        st.success("Report Generated Successfully!")

        st.markdown(report)

    else:
        st.warning("Please enter a topic.")
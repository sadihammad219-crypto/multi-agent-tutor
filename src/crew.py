
from crewai import Crew, Process

from src.agent import create_agents
from src.tasks import create_learning_tasks, create_evaluation_task


def build_learning_crew() -> Crew:
    """
    Build Leo's sequential learning crew.
    """

    # Initialize all four agents
    agents = create_agents()

    # Create Coordinator, Explainer and Quiz Master tasks
    tasks = create_learning_tasks(agents)

    # Configure sequential orchestration
    learning_crew = Crew(
        agents=list(agents.values()),
        tasks=tasks,
        process=Process.sequential,
        verbose=True,
    )

    return learning_crew


def run_learning_session(
    student_name: str,
    topic: str,
    learning_level: str = "beginner",
    memory_context: str = "No previous learning history.",
):
    """
    Execute one complete teaching and quiz session.
    """

    if not student_name.strip():
        raise ValueError("Student name cannot be empty.")

    if not topic.strip():
        raise ValueError("Topic cannot be empty.")

    learning_crew = build_learning_crew()

    result = learning_crew.kickoff(
        inputs={
            "student_name": student_name,
            "topic": topic,
            "learning_level": learning_level,
            "memory_context": memory_context,
        }
    )

    return result


def build_evaluation_crew() -> Crew:
    """Build a separate crew for student answer evaluation."""

    agents = create_agents()

    evaluation_task = create_evaluation_task(agents)

    evaluation_crew = Crew(
        agents=[agents["evaluator"]],
        tasks=[evaluation_task],
        process=Process.sequential,
        verbose=True,
    )

    return evaluation_crew


def run_evaluation(
    student_name: str,
    topic: str,
    quiz_json: str,
    answers_json: str,
):
    """Submit the quiz and student's answers to the Evaluator."""

    if not student_name.strip():
        raise ValueError("Student name cannot be empty.")

    if not topic.strip():
        raise ValueError("Topic cannot be empty.")

    if not quiz_json.strip() or not answers_json.strip():
        raise ValueError("Quiz and student answers are required.")

    evaluation_crew = build_evaluation_crew()

    result = evaluation_crew.kickoff(
        inputs={
            "student_name": student_name,
            "topic": topic,
            "quiz_json": quiz_json,
            "answers_json": answers_json,
        }
    )

    return result

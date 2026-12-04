
from crewai import Crew, Process

from src.agent import create_agents
from src.tasks import create_reteaching_tasks
from src.schemas import EvaluationReport, LessonOutput, QuizOutput


def build_reteaching_crew() -> Crew:
    """Build the targeted re-teaching crew."""

    agents = create_agents()

    tasks = create_reteaching_tasks(agents)

    return Crew(
        agents=[
            agents["explainer"],
            agents["quiz_master"],
        ],
        tasks=tasks,
        process=Process.sequential,
        verbose=True,
    )


def run_reteaching_session(
    student_name: str,
    topic: str,
    learning_level: str,
    evaluation_report: EvaluationReport,
    previous_lesson: LessonOutput,
):
    """Run targeted re-teaching and generate a fresh quiz."""

    if not evaluation_report.areas_to_improve:
        raise ValueError("No weak areas found for re-teaching.")

    if not evaluation_report.needs_reteaching:
        raise ValueError("Re-teaching is not required.")

    if not evaluation_report.question_results:
        raise ValueError("Evaluation report contains no results.")

    weak_areas = evaluation_report.areas_to_improve

    crew = build_reteaching_crew()

    result = crew.kickoff(
        inputs={
            "student_name": student_name,
            "topic": topic,
            "learning_level": learning_level,

            "evaluation_json": (
                evaluation_report.model_dump_json(indent=2)
            ),

            "previous_lesson_json": (
                previous_lesson.model_dump_json(indent=2)
            ),

            "weak_areas_json": str(weak_areas),
        }
    )

    remedial_lesson = result.tasks_output[0].pydantic
    new_quiz = result.tasks_output[1].pydantic

    if not isinstance(remedial_lesson, LessonOutput):
        raise RuntimeError("Remedial lesson generation failed.")

    if not isinstance(new_quiz, QuizOutput):
        raise RuntimeError("Re-teaching quiz generation failed.")

    return remedial_lesson, new_quiz

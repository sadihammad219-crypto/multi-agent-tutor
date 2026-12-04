
import json

from src.crew import run_learning_session, run_evaluation
from src.schemas import (
    QuizOutput,
    LessonOutput,
    EvaluationReport,
)
from src.memory import (
    initialize_database,
    save_learning_session,
    get_student_history,
)
from src.feedback_loop import run_reteaching_session


def collect_answers(quiz: QuizOutput) -> dict:
    """Collect student answers without revealing the answer key."""

    answers = {}

    print("\n========== STUDENT QUIZ ==========")
    print(quiz.title)
    print(quiz.instructions)

    for question in quiz.questions:
        print(f"\n{question.question_id}: {question.question}")

        if question.question_type == "mcq":
            letters = ["A", "B", "C", "D"]

            for index, choice in enumerate(question.choices):
                print(f"  {letters[index]}. {choice}")

            while True:
                selected = input(
                    "Your answer (A/B/C/D): "
                ).strip().upper()

                if selected in letters[:len(question.choices)]:
                    answers[question.question_id] = (
                        question.choices[letters.index(selected)]
                    )
                    break

                print("Invalid option. Please try again.")

        else:
            answer = input("Your answer: ").strip()

            while not answer:
                print("Please enter an answer.")
                answer = input("Your answer: ").strip()

            answers[question.question_id] = answer

    return answers


def display_evaluation(report: EvaluationReport):
    """Display the evaluator's feedback."""

    print("\n========== EVALUATION REPORT ==========")

    total_awarded = sum(
        item.marks_awarded
        for item in report.question_results
    )

    total_possible = sum(
        item.max_marks
        for item in report.question_results
    )

    print(f"\nFinal Score: {total_awarded}/{total_possible}")

    for item in report.question_results:
        print(f"\nQuestion: {item.question_id}")
        print(f"Correct: {'Yes' if item.is_correct else 'No'}")
        print(f"Marks: {item.marks_awarded}/{item.max_marks}")
        print(f"Feedback: {item.feedback}")

    print("\n========== STRENGTHS ==========")

    for strength in report.strengths:
        print(f"- {strength}")

    print("\n========== AREAS TO IMPROVE ==========")

    for area in report.areas_to_improve:
        print(f"- {area}")

    print("\n========== OVERALL FEEDBACK ==========")
    print(report.overall_feedback)

    print("\nNeeds Re-teaching:", report.needs_reteaching)


def evaluate_and_save(
    student_name: str,
    topic: str,
    learning_level: str,
    quiz: QuizOutput,
) -> EvaluationReport:
    """Collect answers, evaluate, display and save one session."""

    # Step 1: Collect student answers
    answers = collect_answers(quiz)

    # Step 2: Prepare data for Evaluator
    quiz_json = quiz.model_dump_json()

    answers_json = json.dumps(
        answers,
        ensure_ascii=False
    )

    # Step 3: Run Evaluator
    print("\n========== EVALUATOR WORKING ==========")

    evaluation_result = run_evaluation(
        student_name=student_name,
        topic=topic,
        quiz_json=quiz_json,
        answers_json=answers_json,
    )

    report = evaluation_result.tasks_output[0].pydantic

    if not isinstance(report, EvaluationReport):
        raise RuntimeError("Invalid evaluation report.")

    # Step 4: Display evaluation
    display_evaluation(report)

    # Step 5: Calculate marks
    total_awarded = sum(
        item.marks_awarded
        for item in report.question_results
    )

    total_possible = sum(
        item.max_marks
        for item in report.question_results
    )

    # Step 6: Save session in SQLite
    session_id = save_learning_session(
        student_name=student_name,
        topic=topic,
        learning_level=learning_level,
        quiz_score=total_awarded,
        total_marks=total_possible,
        needs_reteaching=report.needs_reteaching,
        strengths=report.strengths,
        weak_areas=report.areas_to_improve,
    )

    print("\nLearning history saved successfully.")
    print("Session ID:", session_id)

    return report


def main():

    print("\n========== LEO AI TUTOR ==========\n")

    student_name = input("Enter your name: ").strip()
    topic = input("Enter your learning topic: ").strip()

    learning_level = input(
        "Learning level (beginner/intermediate/advanced): "
    ).strip().lower() or "beginner"

    if not student_name or not topic:
        print("Student name and topic are required.")
        return

    try:
        # ==================================
        # STAGE 1: MEMORY RETRIEVAL
        # ==================================

        initialize_database()

        history = get_student_history(student_name)

        memory_context = json.dumps(
            history,
            ensure_ascii=False,
            indent=2
        )

        if history["sessions"]:
            print("\nWelcome back to Leo AI Tutor!")
            print("Previous learning sessions found:")
            print(len(history["sessions"]))
        else:
            print("\nWelcome to Leo AI Tutor!")
            print("Starting a new learning journey.")

        # ==================================
        # STAGE 2: INITIAL TEACHING SESSION
        # ==================================

        result = run_learning_session(
            student_name=student_name,
            topic=topic,
            learning_level=learning_level,
            memory_context=memory_context,
        )

        print("\n========== TEACHING SESSION COMPLETED ==========")

        lesson = None
        quiz = None

        for task_output in result.tasks_output:

            output = task_output.pydantic

            if isinstance(output, LessonOutput):

                lesson = output

                print("\n========== LESSON ==========")
                print(output.title)
                print("\n", output.overview)
                print("\n", output.detailed_explanation)

                print("\nExamples:")

                for example in output.examples:
                    print("-", example)

                print("\nRecap:", output.recap)

            elif isinstance(output, QuizOutput):
                quiz = output

        if quiz is None or lesson is None:
            raise RuntimeError(
                "Lesson or quiz generation failed."
            )

        # ==================================
        # STAGE 3: INITIAL EVALUATION
        # ==================================

        report = evaluate_and_save(
            student_name,
            topic,
            learning_level,
            quiz,
        )

        current_lesson = lesson

        # ==================================
        # STAGE 4: AUTOMATIC FEEDBACK LOOP
        # ==================================

        reteaching_attempts = 0
        max_attempts = 2

        while (
            report.needs_reteaching
            and report.areas_to_improve
            and reteaching_attempts < max_attempts
        ):

            reteaching_attempts += 1

            print("\n" + "=" * 45)
            print(
                f"RE-TEACHING ATTEMPT "
                f"{reteaching_attempts}/{max_attempts}"
            )
            print("=" * 45)

            # Explainer re-teaches weak areas
            remedial_lesson, new_quiz = run_reteaching_session(
                student_name=student_name,
                topic=topic,
                learning_level=learning_level,
                evaluation_report=report,
                previous_lesson=current_lesson,
            )

            current_lesson = remedial_lesson

            print("\n========== TARGETED RE-TEACHING ==========")
            print(remedial_lesson.title)
            print(remedial_lesson.detailed_explanation)
            print("\nRecap:", remedial_lesson.recap)

            # Student takes a fresh quiz
            print("\n========== NEW ASSESSMENT ==========")

            report = evaluate_and_save(
                student_name,
                topic,
                learning_level,
                new_quiz,
            )

        # ==================================
        # STAGE 5: FINAL LEARNING STATUS
        # ==================================

        if report.needs_reteaching:

            print(
                "\nMaximum re-teaching attempts reached."
                "\nFurther practice is recommended."
            )

        else:

            print(
                "\nCongratulations! Learning objectives "
                "have been successfully reassessed."
            )

    except KeyboardInterrupt:
        print("\nSession cancelled by student.")

    except Exception as error:
        print(f"\nLeo encountered an error: {error}")


if __name__ == "__main__":
    main()

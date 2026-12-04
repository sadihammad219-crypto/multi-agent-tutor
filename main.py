
import json

from src.crew import run_learning_session, run_evaluation
from src.schemas import QuizOutput, LessonOutput, EvaluationReport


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
                selected = input("Your answer (A/B/C/D): ").strip().upper()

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
        item.marks_awarded for item in report.question_results
    )

    total_possible = sum(
        item.max_marks for item in report.question_results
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


def main():

    print("\n========== LEO AI TUTOR ==========\n")

    student_name = input("Enter your name: ").strip()
    topic = input("Enter your learning topic: ").strip()

    learning_level = input(
        "Learning level (beginner/intermediate/advanced): "
    ).strip().lower() or "beginner"

    try:
        # Stage 1: Teaching and Quiz Generation
        result = run_learning_session(
            student_name=student_name,
            topic=topic,
            learning_level=learning_level,
        )

        print("\n========== TEACHING SESSION COMPLETED ==========")

        quiz = None

        for task_output in result.tasks_output:
            output = task_output.pydantic

            if isinstance(output, LessonOutput):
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

        if quiz is None:
            raise RuntimeError("Quiz generation failed.")

        # Stage 2: Student submits answers
        answers = collect_answers(quiz)

        quiz_json = quiz.model_dump_json()

        answers_json = json.dumps(
            answers,
            ensure_ascii=False
        )

        # Stage 3: Evaluator evaluates student answers
        print("\n========== EVALUATOR WORKING ==========")

        evaluation_result = run_evaluation(
            student_name=student_name,
            topic=topic,
            quiz_json=quiz_json,
            answers_json=answers_json,
        )

        report = evaluation_result.tasks_output[0].pydantic

        if not isinstance(report, EvaluationReport):
            raise RuntimeError("Evaluation report was not generated.")

        display_evaluation(report)

    except KeyboardInterrupt:
        print("\nSession cancelled by student.")

    except Exception as error:
        print(f"\nLeo encountered an error: {error}")


if __name__ == "__main__":
    main()

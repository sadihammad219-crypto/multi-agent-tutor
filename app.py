
import streamlit as st
import json

from concurrent.futures import ThreadPoolExecutor

from src.crew import run_learning_session, run_evaluation
from src.feedback_loop import run_reteaching_session

from src.schemas import (
    LessonOutput,
    QuizOutput,
    EvaluationReport,
)

from src.memory import (
    initialize_database,
    get_student_history,
    save_learning_session,
)

from src.activity_listener import (
    leo_activity_listener,
    clear_activity_events,
    get_activity_event,
)


# ==================================
# BACKGROUND EXECUTOR
# ==================================

_ACTIVITY_EXECUTOR = ThreadPoolExecutor(max_workers=1)


# ==================================
# LIVE AGENT ACTIVITY TRACKER
# ==================================

def run_with_live_activity(operation, title):

    clear_activity_events()

    activity_lines = []

    with st.status(title, expanded=True) as status:

        activity_placeholder = st.empty()

        future = _ACTIVITY_EXECUTOR.submit(operation)

        def display_event(event):

            event_type = event["event_type"]
            agent = event["agent"]
            task = event["task"]
            timestamp = event.get("timestamp", "")

            if event_type == "started":

                icon = "🟡"
                message = (
                    f"{icon} **{agent}** started — {task} "
                    f"`{timestamp}`"
                )

            elif event_type == "completed":

                icon = "🟢"
                message = (
                    f"{icon} **{agent}** completed — {task} "
                    f"`{timestamp}`"
                )

            else:

                icon = "🔴"
                message = (
                    f"{icon} **{agent}** failed — {task}\n\n"
                    f"Error: {event.get('error', 'Unknown error')}"
                )

            activity_lines.append(message)

            activity_placeholder.markdown(
                "\n\n".join(activity_lines[-15:])
            )

        # Receive events while the background task runs
        while not future.done():

            event = get_activity_event(timeout=0.2)

            if event:
                display_event(event)

        # Read remaining events after execution
        while True:

            event = get_activity_event(timeout=0.15)

            if event is None:
                break

            display_event(event)

        try:

            result = future.result()

        except Exception:

            status.update(
                label="Agent execution failed",
                state="error",
                expanded=True,
            )

            raise

        status.update(
            label="Agent workflow completed",
            state="complete",
            expanded=True,
        )

        return result


# ==================================
# PAGE CONFIGURATION
# ==================================

st.set_page_config(
    page_title="Leo AI Tutor",
    page_icon="📘",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==================================
# DATABASE INITIALIZATION
# ==================================

initialize_database()


# ==================================
# SESSION STATE INITIALIZATION
# ==================================

if "student_history" not in st.session_state:
    st.session_state.student_history = None

if "student_name" not in st.session_state:
    st.session_state.student_name = ""

if "lesson" not in st.session_state:
    st.session_state.lesson = None

if "quiz" not in st.session_state:
    st.session_state.quiz = None

if "current_topic" not in st.session_state:
    st.session_state.current_topic = ""

if "learning_level" not in st.session_state:
    st.session_state.learning_level = "beginner"

if "evaluation_report" not in st.session_state:
    st.session_state.evaluation_report = None

if "evaluation_saved" not in st.session_state:
    st.session_state.evaluation_saved = False

if "reteaching_attempts" not in st.session_state:
    st.session_state.reteaching_attempts = 0

if "quiz_version" not in st.session_state:
    st.session_state.quiz_version = 0


# ==================================
# SIDEBAR
# ==================================

with st.sidebar:

    st.title("📘 Leo AI Tutor")

    st.caption("Multi-Agent AI Learning System")

    st.divider()

    st.subheader("Student Profile")

    with st.form("student_profile_form"):

        profile_name = st.text_input(
            "Student Name",
            placeholder="Enter your name",
        )

        profile_submitted = st.form_submit_button(
            "Load Learning History",
            use_container_width=True,
        )

    if profile_submitted:

        if not profile_name.strip():

            st.error("Please enter your name.")

        else:

            st.session_state.student_name = profile_name.strip()

            st.session_state.student_history = get_student_history(
                profile_name.strip()
            )

            st.rerun()

    st.divider()

    st.caption("Powered by CrewAI + Gemini + SQLite")


# ==================================
# MAIN DASHBOARD
# ==================================

st.title("Welcome to Leo AI Tutor")

st.write(
    "Your personal multi-agent AI learning assistant. "
    "Learn concepts, practice questions and receive "
    "personalized feedback."
)

st.divider()


history = st.session_state.student_history


if history is None:

    st.info(
        "Enter your name in the sidebar to view "
        "your learning profile and previous sessions."
    )

elif history["student"] is None:

    st.warning(
        f"No previous learning history found for "
        f"{st.session_state.student_name}."
    )

    st.write(
        "You can start a new learning journey with Leo."
    )

else:

    student = history["student"]
    sessions = history["sessions"]

    st.subheader(
        f"Hello, {student['name']}! 👋"
    )

    st.caption(
        f"Learning level: {student['learning_level']}"
    )

    # ------------------------------
    # STUDENT STATISTICS
    # ------------------------------

    total_sessions = len(sessions)

    latest_session = sessions[0] if sessions else None

    latest_score = (
        f"{latest_session['quiz_score']:.0f}/"
        f"{latest_session['total_marks']:.0f}"
        if latest_session else "N/A"
    )

    needs_reteaching = (
        "Yes"
        if latest_session and latest_session["needs_reteaching"]
        else "No"
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Sessions",
        total_sessions,
    )

    col2.metric(
        "Latest Quiz Score",
        latest_score,
    )

    col3.metric(
        "Needs Re-teaching",
        needs_reteaching,
    )

    st.divider()

    # ------------------------------
    # LEARNING HISTORY
    # ------------------------------

    st.subheader("📚 Learning History")

    if sessions:

        history_rows = []

        for session in sessions:

            history_rows.append({

                "Topic": session["topic"],

                "Score": (
                    f"{session['quiz_score']:.0f}/"
                    f"{session['total_marks']:.0f}"
                ),

                "Re-teaching": (
                    "Required"
                    if session["needs_reteaching"]
                    else "Not Required"
                ),

                "Date": session["created_at"][:19],
            })

        st.dataframe(
            history_rows,
            use_container_width=True,
            hide_index=True,
        )

        # ------------------------------
        # LATEST WEAK AREAS
        # ------------------------------

        st.subheader("🎯 Areas to Improve")

        if latest_session["weak_areas"]:

            for area in latest_session["weak_areas"]:
                st.warning(area)

        else:

            st.success(
                "No weak areas identified in the latest evaluation."
            )

        # ------------------------------
        # LATEST STRENGTHS
        # ------------------------------

        st.subheader("💪 Your Strengths")

        for strength in latest_session["strengths"]:
            st.success(strength)

    else:

        st.info("No learning sessions found yet.")


# ==================================
# LEARNING WORKSPACE
# ==================================

st.divider()

st.header("🎓 Start Learning")


if not st.session_state.student_name:

    st.info(
        "Load your student profile from the sidebar first."
    )

else:

    with st.form("learning_session_form"):

        topic = st.text_input(
            "What do you want to learn?",
            placeholder="e.g. Logistic Regression, CNN, NLP",
        )

        learning_level = st.selectbox(
            "Choose your learning level",
            ["beginner", "intermediate", "advanced"],
        )

        learning_submitted = st.form_submit_button(
            "🚀 Start Learning",
            use_container_width=True,
        )

    if learning_submitted:

        if not topic.strip():

            st.error("Please enter a learning topic.")

        else:

            student_name = st.session_state.student_name

            # Reset previous learning session
            st.session_state.lesson = None
            st.session_state.quiz = None

            st.session_state.evaluation_report = None
            st.session_state.evaluation_saved = False

            st.session_state.reteaching_attempts = 0
            st.session_state.quiz_version = 0

            st.session_state.current_topic = topic.strip()
            st.session_state.learning_level = learning_level

            try:

                # Retrieve previous student memory
                history = get_student_history(student_name)

                memory_context = json.dumps(
                    history,
                    ensure_ascii=False,
                    indent=2,
                    default=str,
                )

                # Execute learning crew in background
                result = run_with_live_activity(

                    operation=lambda: run_learning_session(
                        student_name=student_name,
                        topic=st.session_state.current_topic,
                        learning_level=st.session_state.learning_level,
                        memory_context=memory_context,
                    ),

                    title=(
                        "Leo Agents are preparing "
                        "your lesson and quiz..."
                    ),
                )

                lesson = None
                quiz = None

                # Extract structured agent outputs
                for task_output in result.tasks_output:

                    output = task_output.pydantic

                    if isinstance(output, LessonOutput):

                        lesson = output

                    elif isinstance(output, QuizOutput):

                        quiz = output

                if lesson is None or quiz is None:

                    raise RuntimeError(
                        "Lesson or quiz generation failed."
                    )

                st.session_state.lesson = lesson
                st.session_state.quiz = quiz

                st.success(
                    "Your lesson and quiz are ready!"
                )

            except Exception as error:

                st.error(
                    f"Leo encountered an error: {error}"
                )


# ==================================
# DISPLAY GENERATED LESSON
# ==================================

if st.session_state.lesson is not None:

    lesson = st.session_state.lesson

    st.divider()

    st.header("📖 Your Learning Lesson")

    st.title(lesson.title)

    st.write(lesson.overview)

    with st.expander(
        "Detailed Explanation",
        expanded=True,
    ):

        st.markdown(lesson.detailed_explanation)

    st.subheader("Key Concepts")

    for concept in lesson.key_concepts:
        st.markdown(f"- {concept}")

    st.subheader("Practical Examples")

    for example in lesson.examples:
        st.markdown(f"- {example}")

    st.subheader("Common Misconceptions")

    for misconception in lesson.common_misconceptions:
        st.warning(misconception)

    st.info(f"📌 Recap: {lesson.recap}")


# ==================================
# INTERACTIVE STUDENT QUIZ
# ==================================

if st.session_state.quiz is not None:

    quiz = st.session_state.quiz

    st.divider()

    st.header("📝 Practice Quiz")

    st.write(quiz.title)

    st.write(quiz.instructions)

    answers = {}

    quiz_version = st.session_state.quiz_version

    with st.form(f"student_quiz_form_{quiz_version}"):

        for index, question in enumerate(
            quiz.questions,
            start=1,
        ):

            st.markdown(
                f"### Question {index}"
            )

            st.write(question.question)

            if question.question_type == "mcq":

                selected = st.radio(
                    "Select your answer",
                    options=question.choices,
                    key=(
                        f"answer_{quiz_version}_"
                        f"{question.question_id}"
                    ),
                    index=None,
                )

                answers[question.question_id] = selected

            else:

                answer = st.text_area(
                    "Write your answer",
                    key=(
                        f"answer_{quiz_version}_"
                        f"{question.question_id}"
                    ),
                    placeholder="Type your answer here...",
                )

                answers[question.question_id] = answer

            st.divider()

        quiz_submitted = st.form_submit_button(
            "Submit Answers & Evaluate",
            use_container_width=True,
        )

    if quiz_submitted:

        missing_answers = [

            question_id

            for question_id, answer in answers.items()

            if not answer or not answer.strip()
        ]

        if missing_answers:

            st.warning(
                "Please answer all questions before submission."
            )

        else:

            # Convert student answers into JSON
            answers_json = json.dumps(
                answers,
                ensure_ascii=False,
            )

            try:

                # Run Evaluator Agent with live activity
                evaluation_result = run_with_live_activity(

                    operation=lambda: run_evaluation(
                        student_name=st.session_state.student_name,
                        topic=st.session_state.current_topic,
                        quiz_json=quiz.model_dump_json(),
                        answers_json=answers_json,
                    ),

                    title="Evaluator is checking your answers...",
                )

                report = (
                    evaluation_result.tasks_output[0].pydantic
                )

                if not isinstance(report, EvaluationReport):

                    raise RuntimeError(
                        "Invalid evaluation report."
                    )

                # Calculate marks
                total_awarded = sum(
                    item.marks_awarded
                    for item in report.question_results
                )

                total_possible = sum(
                    item.max_marks
                    for item in report.question_results
                )

                # Save learning history to SQLite
                if not st.session_state.evaluation_saved:

                    save_learning_session(

                        student_name=st.session_state.student_name,

                        topic=st.session_state.current_topic,

                        learning_level=st.session_state.learning_level,

                        quiz_score=total_awarded,

                        total_marks=total_possible,

                        needs_reteaching=report.needs_reteaching,

                        strengths=report.strengths,

                        weak_areas=report.areas_to_improve,
                    )

                    st.session_state.evaluation_saved = True

                    # Refresh dashboard history
                    st.session_state.student_history = (
                        get_student_history(
                            st.session_state.student_name
                        )
                    )

                st.session_state.evaluation_report = report

                st.success("Evaluation completed!")

            except Exception as error:

                st.error(
                    f"Evaluation failed: {error}"
                )


# ==================================
# DISPLAY EVALUATION REPORT
# ==================================

if st.session_state.evaluation_report is not None:

    report = st.session_state.evaluation_report

    st.divider()

    st.header("📊 Your Evaluation Report")

    total_awarded = sum(
        item.marks_awarded
        for item in report.question_results
    )

    total_possible = sum(
        item.max_marks
        for item in report.question_results
    )

    percentage = (
        total_awarded / total_possible * 100
        if total_possible > 0
        else 0
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Final Score",
        f"{total_awarded}/{total_possible}",
    )

    col2.metric(
        "Percentage",
        f"{percentage:.1f}%",
    )

    col3.metric(
        "Re-teaching Required",
        "Yes" if report.needs_reteaching else "No",
    )

    st.progress(
        percentage / 100
    )

    # ------------------------------
    # QUESTION-WISE FEEDBACK
    # ------------------------------

    st.subheader("Question-wise Feedback")

    for item in report.question_results:

        with st.expander(
            f"{item.question_id} — "
            f"{item.marks_awarded}/{item.max_marks}"
        ):

            if item.is_correct:

                st.success("Correct Answer")

            else:

                st.error("Incorrect Answer")

            st.write(item.feedback)

    # ------------------------------
    # STRENGTHS
    # ------------------------------

    st.subheader("💪 Strengths")

    for strength in report.strengths:
        st.success(strength)

    # ------------------------------
    # WEAK AREAS
    # ------------------------------

    st.subheader("🎯 Areas to Improve")

    for area in report.areas_to_improve:
        st.warning(area)

    # ------------------------------
    # OVERALL FEEDBACK
    # ------------------------------

    st.subheader("📝 Overall Feedback")

    st.write(report.overall_feedback)

    # ==================================
    # PERSONALIZED RE-TEACHING
    # ==================================

    if report.needs_reteaching:

        if st.session_state.reteaching_attempts < 2:

            st.warning(
                "Leo identified some weak areas. "
                "Additional teaching is recommended."
            )

            if st.button(
                "📚 Re-teach My Weak Areas",
                key=f"reteach_{st.session_state.reteaching_attempts}",
                use_container_width=True,
            ):

                try:

                    # Re-teaching agents run in background
                    remedial_lesson, new_quiz = (
                        run_with_live_activity(

                            operation=lambda: run_reteaching_session(

                                student_name=st.session_state.student_name,

                                topic=st.session_state.current_topic,

                                learning_level=st.session_state.learning_level,

                                evaluation_report=report,

                                previous_lesson=st.session_state.lesson,
                            ),

                            title=(
                                "Explainer and Quiz Master "
                                "are reteaching..."
                            ),
                        )
                    )

                    # Update lesson and quiz
                    st.session_state.lesson = remedial_lesson

                    st.session_state.quiz = new_quiz

                    # Prepare a fresh assessment
                    st.session_state.quiz_version += 1

                    st.session_state.reteaching_attempts += 1

                    # Reset previous evaluation
                    st.session_state.evaluation_report = None

                    st.session_state.evaluation_saved = False

                    st.success(
                        "New lesson and assessment are ready!"
                    )

                    st.rerun()

                except Exception as error:

                    st.error(
                        f"Re-teaching failed: {error}"
                    )

        else:

            st.warning(
                "Maximum re-teaching attempts reached. "
                "Further practice is recommended."
            )

    else:

        st.success(
            "Congratulations! You have successfully "
            "completed this assessment."
        )

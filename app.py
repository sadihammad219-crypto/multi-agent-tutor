
import json
from concurrent.futures import ThreadPoolExecutor

import streamlit as st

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


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Leo AI Tutor",
    page_icon="📘",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==========================================
# SHARED BACKGROUND EXECUTOR
# ==========================================

@st.cache_resource
def get_activity_executor():
    """
    Create one shared executor.
    It remains available across Streamlit reruns.
    """
    return ThreadPoolExecutor(max_workers=1)


_ACTIVITY_EXECUTOR = get_activity_executor()


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

initialize_database()


# ==========================================
# LIVE AGENT ACTIVITY TRACKER
# ==========================================

def run_with_live_activity(operation, title):
    """
    Run a CrewAI operation in a background thread.

    Streamlit UI updates remain on the main thread.
    Background workers only execute the supplied
    Python operation and publish CrewAI events.
    """

    clear_activity_events()

    activity_lines = []

    with st.status(title, expanded=True) as status:

        activity_placeholder = st.empty()

        # Start the operation in the background
        future = _ACTIVITY_EXECUTOR.submit(operation)

        def display_event(event):

            event_type = event.get("event_type", "")
            agent = event.get("agent", "Unknown Agent")
            task = event.get("task", "Agent task")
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

        # Continuously receive events while agents work
        while not future.done():

            event = get_activity_event(timeout=0.2)

            if event is not None:
                display_event(event)

        # Drain events emitted near completion
        while True:

            event = get_activity_event(timeout=0.15)

            if event is None:
                break

            display_event(event)

        # Retrieve the background result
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


# ==========================================
# SESSION STATE INITIALIZATION
# ==========================================

DEFAULT_SESSION_STATE = {
    "student_history": None,
    "student_name": "",
    "lesson": None,
    "quiz": None,
    "current_topic": "",
    "learning_level": "beginner",
    "evaluation_report": None,
    "evaluation_saved": False,
    "reteaching_attempts": 0,
    "quiz_version": 0,
}

for key, default_value in DEFAULT_SESSION_STATE.items():

    if key not in st.session_state:
        st.session_state[key] = default_value


# ==========================================
# SIDEBAR — STUDENT PROFILE
# ==========================================

with st.sidebar:

    st.title("📘 Leo AI Tutor")

    st.caption("Multi-Agent AI Learning System")

    st.divider()

    st.subheader("Student Profile")

    with st.form("student_profile_form"):

        profile_name = st.text_input(
            "Student Name",
            placeholder="Enter your name",
            value=st.session_state.student_name,
        )

        profile_submitted = st.form_submit_button(
            "Load Learning History",
            use_container_width=True,
        )

    if profile_submitted:

        if not profile_name.strip():

            st.error("Please enter your name.")

        else:

            new_student_name = profile_name.strip()

            # Reset student-specific information
            # when the active student changes.
            if new_student_name != st.session_state.student_name:

                st.session_state.lesson = None
                st.session_state.quiz = None

                st.session_state.current_topic = ""
                st.session_state.learning_level = "beginner"

                st.session_state.evaluation_report = None
                st.session_state.evaluation_saved = False

                st.session_state.reteaching_attempts = 0

                # New widget key namespace
                st.session_state.quiz_version += 1

            st.session_state.student_name = new_student_name

            st.session_state.student_history = (
                get_student_history(new_student_name)
            )

            st.rerun()

    st.divider()

    st.caption("Powered by CrewAI + Gemini + SQLite")


# ==========================================
# MAIN DASHBOARD
# ==========================================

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

    # --------------------------------------
    # STUDENT STATISTICS
    # --------------------------------------

    total_sessions = len(sessions)

    latest_session = sessions[0] if sessions else None

    latest_score = (
        f"{latest_session['quiz_score']:.0f}/"
        f"{latest_session['total_marks']:.0f}"
        if latest_session
        else "N/A"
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

    # --------------------------------------
    # LEARNING HISTORY
    # --------------------------------------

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

        # ----------------------------------
        # WEAK AREAS
        # ----------------------------------

        st.subheader("🎯 Areas to Improve")

        if latest_session["weak_areas"]:

            for area in latest_session["weak_areas"]:

                st.warning(area)

        else:

            st.success(
                "No weak areas identified in the latest evaluation."
            )

        # ----------------------------------
        # STRENGTHS
        # ----------------------------------

        st.subheader("💪 Your Strengths")

        for strength in latest_session["strengths"]:

            st.success(strength)

    else:

        st.info("No learning sessions found yet.")


# ==========================================
# LEARNING WORKSPACE
# ==========================================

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

            try:

                # ----------------------------------
                # CAPTURE DATA ON MAIN THREAD
                # ----------------------------------

                learning_student_name = (
                    st.session_state.student_name
                )

                learning_topic = topic.strip()

                learning_level_value = learning_level

                # ----------------------------------
                # RESET PREVIOUS LEARNING SESSION
                # ----------------------------------

                st.session_state.lesson = None
                st.session_state.quiz = None

                st.session_state.evaluation_report = None
                st.session_state.evaluation_saved = False

                st.session_state.reteaching_attempts = 0

                # Use a fresh quiz widget namespace
                st.session_state.quiz_version += 1

                st.session_state.current_topic = learning_topic

                st.session_state.learning_level = learning_level_value

                # ----------------------------------
                # RETRIEVE STUDENT MEMORY
                # ----------------------------------

                student_memory = get_student_history(
                    learning_student_name
                )

                memory_context = json.dumps(
                    student_memory,
                    ensure_ascii=False,
                    indent=2,
                    default=str,
                )

                # ----------------------------------
                # RUN LEARNING CREW
                # ----------------------------------

                result = run_with_live_activity(

                    operation=lambda: run_learning_session(

                        student_name=learning_student_name,

                        topic=learning_topic,

                        learning_level=learning_level_value,

                        memory_context=memory_context,
                    ),

                    title=(
                        "Leo Agents are preparing "
                        "your lesson and quiz..."
                    ),
                )

                # ----------------------------------
                # EXTRACT STRUCTURED OUTPUTS
                # ----------------------------------

                if not result.tasks_output:

                    raise RuntimeError(
                        "Learning crew returned no task outputs."
                    )

                lesson = None

                quiz = None

                for task_output in result.tasks_output:

                    output = task_output.pydantic

                    if isinstance(output, LessonOutput):

                        lesson = output

                    elif isinstance(output, QuizOutput):

                        quiz = output

                if lesson is None:

                    raise RuntimeError(
                        "Lesson generation failed."
                    )

                if quiz is None:

                    raise RuntimeError(
                        "Quiz generation failed."
                    )

                # Store results on Streamlit main thread
                st.session_state.lesson = lesson

                st.session_state.quiz = quiz

                st.success(
                    "Your lesson and quiz are ready!"
                )

            except Exception as error:

                st.error(
                    f"Leo encountered an error: {error}"
                )


# ==========================================
# DISPLAY GENERATED LESSON
# ==========================================

if st.session_state.lesson is not None:

    lesson = st.session_state.lesson

    st.divider()

    st.header("📖 Your Learning Lesson")

    st.title(lesson.title)

    st.write(lesson.overview)

    # --------------------------------------
    # DETAILED EXPLANATION
    # --------------------------------------

    with st.expander(
        "Detailed Explanation",
        expanded=True,
    ):

        st.markdown(lesson.detailed_explanation)

    # --------------------------------------
    # KEY CONCEPTS
    # --------------------------------------

    st.subheader("Key Concepts")

    for concept in lesson.key_concepts:

        st.markdown(f"- {concept}")

    # --------------------------------------
    # EXAMPLES
    # --------------------------------------

    st.subheader("Practical Examples")

    for example in lesson.examples:

        st.markdown(f"- {example}")

    # --------------------------------------
    # MISCONCEPTIONS
    # --------------------------------------

    st.subheader("Common Misconceptions")

    for misconception in lesson.common_misconceptions:

        st.warning(misconception)

    st.info(f"📌 Recap: {lesson.recap}")


# ==========================================
# INTERACTIVE STUDENT QUIZ
# ==========================================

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

            answer_key = (
                f"answer_{quiz_version}_"
                f"{question.question_id}"
            )

            if question.question_type == "mcq":

                selected = st.radio(
                    "Select your answer",
                    options=question.choices,
                    key=answer_key,
                    index=None,
                )

                answers[question.question_id] = selected

            else:

                answer = st.text_area(
                    "Write your answer",
                    key=answer_key,
                    placeholder="Type your answer here...",
                )

                answers[question.question_id] = answer

            st.divider()

        quiz_submitted = st.form_submit_button(
            "Submit Answers & Evaluate",
            use_container_width=True,
        )

    if quiz_submitted:

        # ----------------------------------
        # VALIDATE ANSWERS
        # ----------------------------------

        missing_answers = [

            question_id

            for question_id, answer in answers.items()

            if (
                answer is None
                or (
                    isinstance(answer, str)
                    and not answer.strip()
                )
            )
        ]

        if missing_answers:

            st.warning(
                "Please answer all questions before submission."
            )

        else:

            try:

                # ----------------------------------
                # CAPTURE ALL DATA ON MAIN THREAD
                # ----------------------------------

                evaluation_student_name = (
                    st.session_state.student_name
                )

                evaluation_topic = (
                    st.session_state.current_topic
                )

                evaluation_level = (
                    st.session_state.learning_level
                )

                evaluation_quiz_json = (
                    quiz.model_dump_json()
                )

                answers_json = json.dumps(
                    answers,
                    ensure_ascii=False,
                )

                # ----------------------------------
                # RUN EVALUATOR AGENT
                # ----------------------------------

                evaluation_result = run_with_live_activity(

                    operation=lambda: run_evaluation(

                        student_name=evaluation_student_name,

                        topic=evaluation_topic,

                        quiz_json=evaluation_quiz_json,

                        answers_json=answers_json,
                    ),

                    title="Evaluator is checking your answers...",
                )

                if not evaluation_result.tasks_output:

                    raise RuntimeError(
                        "Evaluator returned no task output."
                    )

                report = (
                    evaluation_result.tasks_output[0].pydantic
                )

                if not isinstance(report, EvaluationReport):

                    raise RuntimeError(
                        "Invalid evaluation report."
                    )

                # ----------------------------------
                # CALCULATE MARKS
                # ----------------------------------

                total_awarded = sum(
                    item.marks_awarded
                    for item in report.question_results
                )

                total_possible = sum(
                    item.max_marks
                    for item in report.question_results
                )

                # ----------------------------------
                # SAVE EVALUATION TO SQLITE
                # ----------------------------------

                if not st.session_state.evaluation_saved:

                    save_learning_session(

                        student_name=evaluation_student_name,

                        topic=evaluation_topic,

                        learning_level=evaluation_level,

                        quiz_score=total_awarded,

                        total_marks=total_possible,

                        needs_reteaching=report.needs_reteaching,

                        strengths=report.strengths,

                        weak_areas=report.areas_to_improve,
                    )

                    st.session_state.evaluation_saved = True

                    # Refresh student history
                    st.session_state.student_history = (
                        get_student_history(
                            evaluation_student_name
                        )
                    )

                # Store report on main thread
                st.session_state.evaluation_report = report

                st.success("Evaluation completed!")

            except Exception as error:

                st.error(
                    f"Evaluation failed: {error}"
                )


# ==========================================
# DISPLAY EVALUATION REPORT
# ==========================================

if st.session_state.evaluation_report is not None:

    report = st.session_state.evaluation_report

    st.divider()

    st.header("📊 Your Evaluation Report")

    # --------------------------------------
    # SCORE CALCULATION
    # --------------------------------------

    total_awarded = sum(
        item.marks_awarded
        for item in report.question_results
    )

    total_possible = sum(
        item.max_marks
        for item in report.question_results
    )

    percentage = (
        (total_awarded / total_possible) * 100
        if total_possible > 0
        else 0
    )

    # --------------------------------------
    # SCORE CARDS
    # --------------------------------------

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

    st.progress(percentage / 100)

    # --------------------------------------
    # QUESTION-WISE FEEDBACK
    # --------------------------------------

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

    # --------------------------------------
    # STRENGTHS
    # --------------------------------------

    st.subheader("💪 Strengths")

    for strength in report.strengths:

        st.success(strength)

    # --------------------------------------
    # WEAK AREAS
    # --------------------------------------

    st.subheader("🎯 Areas to Improve")

    for area in report.areas_to_improve:

        st.warning(area)

    # --------------------------------------
    # OVERALL FEEDBACK
    # --------------------------------------

    st.subheader("📝 Overall Feedback")

    st.write(report.overall_feedback)

    # ======================================
    # PERSONALIZED RE-TEACHING
    # ======================================

    if report.needs_reteaching:

        if st.session_state.reteaching_attempts < 2:

            st.warning(
                "Leo identified some weak areas. "
                "Additional teaching is recommended."
            )

            reteaching_clicked = st.button(
                "📚 Re-teach My Weak Areas",
                key=f"reteach_{st.session_state.reteaching_attempts}",
                use_container_width=True,
            )

            if reteaching_clicked:

                reteaching_successful = False

                try:

                    # ----------------------------------
                    # CAPTURE VALUES ON MAIN THREAD
                    # ----------------------------------

                    reteach_student_name = (
                        st.session_state.student_name
                    )

                    reteach_topic = (
                        st.session_state.current_topic
                    )

                    reteach_level = (
                        st.session_state.learning_level
                    )

                    reteach_previous_lesson = (
                        st.session_state.lesson
                    )

                    # Capture the current report
                    reteach_report = report

                    # ----------------------------------
                    # RUN RE-TEACHING CREW
                    # ----------------------------------

                    remedial_lesson, new_quiz = (
                        run_with_live_activity(

                            operation=lambda: run_reteaching_session(

                                student_name=reteach_student_name,

                                topic=reteach_topic,

                                learning_level=reteach_level,

                                evaluation_report=reteach_report,

                                previous_lesson=reteach_previous_lesson,
                            ),

                            title=(
                                "Explainer and Quiz Master "
                                "are reteaching..."
                            ),
                        )
                    )

                    # ----------------------------------
                    # VALIDATE NEW OUTPUTS
                    # ----------------------------------

                    if not isinstance(remedial_lesson, LessonOutput):

                        raise RuntimeError(
                            "Invalid remedial lesson."
                        )

                    if not isinstance(new_quiz, QuizOutput):

                        raise RuntimeError(
                            "Invalid reassessment quiz."
                        )

                    # ----------------------------------
                    # UPDATE SESSION STATE
                    # ----------------------------------

                    st.session_state.lesson = remedial_lesson

                    st.session_state.quiz = new_quiz

                    # New quiz requires new widget keys
                    st.session_state.quiz_version += 1

                    st.session_state.reteaching_attempts += 1

                    st.session_state.evaluation_report = None

                    st.session_state.evaluation_saved = False

                    reteaching_successful = True

                except Exception as error:

                    st.error(
                        f"Re-teaching failed: {error}"
                    )

                if reteaching_successful:

                    st.rerun()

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

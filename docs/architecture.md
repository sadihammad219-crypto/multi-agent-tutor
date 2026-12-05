
# Leo AI Tutor — System Architecture

## 1. High-Level Architecture

```mermaid
flowchart TD
    Student["Student"] --> UI["Streamlit Interface<br/>app.py"]

    UI --> Memory["SQLite Student Memory<br/>students / learning_sessions"]

    Memory --> Coordinator["Coordinator Agent"]
    Coordinator --> Explainer["Explainer Agent"]
    Explainer --> QuizMaster["Quiz Master Agent"]

    Coordinator -.-> Gemini["Google Gemini LLM"]
    Explainer -.-> Gemini
    QuizMaster -.-> Gemini

    QuizMaster --> LessonQuiz["Generated Lesson and Quiz"]
    LessonQuiz --> UI

    UI --> Evaluator["Evaluator Agent"]
    Evaluator -.-> Gemini
    Evaluator --> Report["Evaluation Report"]

    Report --> Decision{"Needs Re-teaching?"}

    Decision -->|No| Complete["Learning Session Completed"]
    Decision -->|Yes| Reteach["Targeted Re-teaching"]

    Reteach --> Explainer
    Reteach --> QuizMaster

    Report --> Memory
    Complete --> Memory

    UI --> Activity["Live Activity Tracker"]
    Activity --> Listener["CrewAI Event Listener"]
    Listener --> Queue["Thread-safe Event Queue"]
    Queue --> Activity
```

## 2. Agent Responsibilities

| Agent | Responsibility |
|---|---|
| Coordinator | Understands the student's learning request and creates a learning plan |
| Explainer | Teaches concepts with explanations and examples |
| Quiz Master | Generates structured assessment questions |
| Evaluator | Evaluates student answers and provides personalized feedback |

## 3. Memory Architecture

Leo uses SQLite to maintain student learning history.

**Database:** `database/leo_memory.db`

Main tables:

- `students` — Student profiles and learning levels.
- `learning_sessions` — Topics, quiz scores, strengths, weak areas, and re-teaching status.

Previous learning history is retrieved and provided as context for subsequent learning sessions.

## 4. Feedback Loop

1. Student completes the quiz.
2. Evaluator checks the answers.
3. Evaluation report identifies strengths and weak areas.
4. Results are saved in SQLite.
5. When re-teaching is required, Explainer prepares targeted teaching.
6. Quiz Master generates a fresh assessment.
7. Student completes the reassessment.

The application allows up to two re-teaching attempts per learning session.

## 5. Real-time Activity Tracking

The activity tracker uses CrewAI events.

- `AgentExecutionStartedEvent`
- `AgentExecutionCompletedEvent`
- `AgentExecutionErrorEvent`

The event listener publishes events to a thread-safe queue. Streamlit reads the queue and displays agent activity in the interface while background execution runs.

## 6. Main Technology Stack

- Python
- CrewAI
- Google Gemini
- Streamlit
- SQLite
- Pydantic
- PyYAML
- uv
- Git and GitHub

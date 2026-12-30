# Leo — Multi-Agent AI Tutor

An AI-powered, personalized learning assistant built with **Python, CrewAI, Gemini, Streamlit, and SQLite**. Leo coordinates multiple specialized AI agents to plan lessons, explain concepts, generate quizzes, evaluate student answers, and provide targeted re-teaching when a learner needs more support.

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white) ![CrewAI](https://img.shields.io/badge/CrewAI-C2410C?style=flat-square) ![Gemini](https://img.shields.io/badge/Gemini-8E75B2?style=flat-square&logo=googlegemini&logoColor=white) ![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white) ![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)

## Project at a glance

- **4 specialized agents:** Coordinator, Explainer, Quiz Master and Evaluator.
- **Adaptive feedback:** persistent learner history, question-level evaluation and targeted revision.
- **Interactive system:** Streamlit UI plus agent activity events and structured Pydantic outputs.
- **Review:** [Architecture](docs/architecture.md) · [Agent workflow](docs/agents_workflow.md) · [Application](app.py) · [Agent logic](src/)

**Status:** Core learning workflow implemented; public demo media and comprehensive automated test coverage are not currently included.

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Multi-Agent Team](#multi-agent-team)
- [How It Works](#how-it-works)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Environment Variables](#environment-variables)
- [Running Leo](#running-leo)
- [Student Memory](#student-memory)
- [Feedback and Re-teaching](#feedback-and-re-teaching)
- [Live Agent Activity](#live-agent-activity)
- [Demo](#demo)
- [Future Improvements](#future-improvements)

---

## Overview

Traditional learning tools often provide the same explanation to every learner. Leo takes a multi-agent approach: specialized agents collaborate to prepare a lesson and quiz, while an evaluator uses the learner's answers to identify strengths and areas that need improvement.

Leo also keeps a learning history in a local SQLite database. Previous learning results can be supplied as context when planning a new session, helping the system adapt its teaching to the learner's progress.

## Key Features

- **Multi-agent collaboration:** Four specialized agents handle planning, teaching, quiz creation, and evaluation.
- **Structured learning sessions:** Generate a learning plan, an explanatory lesson, examples, key concepts, and a quiz.
- **Interactive quizzes:** Students answer multiple-choice and short-answer questions in the Streamlit interface.
- **Personalized evaluation:** Receive a score, question-level feedback, strengths, and areas to improve.
- **Persistent student memory:** Store student profiles and learning-session results in SQLite.
- **Feedback-based re-teaching:** Generate a focused revision lesson and a fresh quiz based on identified weak areas.
- **Live agent activity tracker:** Display agent started, completed, and failed events in the Streamlit interface.
- **Two re-teaching attempts:** The application allows up to two additional targeted re-teaching attempts in a learning session.

## Multi-Agent Team

| Agent | Responsibility |
|---|---|
| **Coordinator** | Understands the student's request, considers the learner's level and available learning history, and prepares the learning plan. |
| **Explainer** | Turns the plan into a structured lesson with explanations, key concepts, examples, misconceptions, and a recap. |
| **Quiz Master** | Creates a quiz aligned with the lesson and its learning objectives. The current quiz design contains five questions: three multiple-choice and two short-answer questions. |
| **Evaluator** | Reviews submitted answers, assigns marks, provides question-level feedback, and identifies strengths and weak areas. |

The learning workflow uses CrewAI task context to pass relevant outputs between agents. Evaluation is performed after the student submits the quiz. The re-teaching workflow uses the evaluation report to guide the Explainer and Quiz Master.

## How It Works

1. The student loads a profile and selects a topic and learning level.
2. Leo retrieves the student's previous learning history from SQLite.
3. The Coordinator prepares a learning plan using the request and available history.
4. The Explainer creates the lesson.
5. The Quiz Master generates a quiz based on the lesson.
6. The student studies the lesson and submits quiz answers.
7. The Evaluator grades the answers and returns feedback.
8. Leo saves the result and learning feedback to SQLite.
9. When re-teaching is recommended, the Explainer creates a targeted revision lesson and the Quiz Master creates a new quiz.
10. The student's new result is evaluated and saved as another learning session.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application logic and agent integration |
| CrewAI | Multi-agent orchestration and task handoffs |
| Google Gemini | Large language model used by the agents |
| Streamlit | Interactive learning interface and dashboard |
| SQLite | Persistent student profiles and learning history |
| Pydantic | Structured agent outputs and data validation |
| PyYAML | Agent configuration loaded from YAML |
| python-dotenv | Loading environment variables from `.env` |
| uv | Python dependency and environment management |

## Project Structure

```text
leo-multi-agent-tutor/
├── app.py                       # Streamlit application
├── main.py                      # CLI learning-session entry point
├── config/
│   └── agents.yaml              # Agent roles, goals, and backstories
├── src/
│   ├── __init__.py
│   ├── agent.py                  # Agent and Gemini LLM initialization
│   ├── crew.py                   # Learning and evaluation crews
│   ├── tasks.py                  # CrewAI task definitions
│   ├── schemas.py                # Pydantic output schemas
│   ├── memory.py                 # SQLite student memory functions
│   ├── feedback_loop.py          # Targeted re-teaching workflow
│   └── activity_listener.py      # CrewAI event listener and activity queue
├── database/
│   └── leo_memory.db             # Local SQLite database (created/used at runtime)
├── .env.example                 # Environment-variable template
├── .gitignore
├── pyproject.toml                # Project dependencies and metadata
├── uv.lock                       # Locked dependency versions
├── requirements.txt              # Requirements export
└── README.md
```

The SQLite database is local application data. It should not be committed to the repository. The `.env` file containing API credentials must also remain private.

## Getting Started

### Prerequisites

- Python 3.13 (the project development environment uses Python 3.13)
- [uv](https://docs.astral.sh/uv/) for dependency management
- A Google Gemini API key
- Git

### 1. Clone the repository

```bash
git clone https://github.com/sadihammad219-crypto/multi-agent-tutor.git
cd leo-multi-agent-tutor
```

### 2. Install dependencies

```bash
uv sync
```

### 3. Create your environment file

```bash
cp .env.example .env
```

Open `.env` and add your Gemini API key and model name. See [Environment Variables](#environment-variables).

### 4. Start the application

```bash
uv run streamlit run app.py
```

Streamlit will print a local URL in the terminal, usually `http://localhost:8501`. Open that address in your browser.

## Environment Variables

Create a `.env` file in the project root. Do not commit this file or share your API key.

```env
GEMINI_API_KEY=your_gemini_api_key
LEO_MODEL=gemini/gemini-3.6-flash
```

`GEMINI_API_KEY` authenticates requests to Gemini. `LEO_MODEL` selects the model used by CrewAI. The model value above reflects the model used during this project's development; change it only to a model supported by your Gemini account and the installed CrewAI integration.

## Running Leo

Start the Streamlit interface from the project root:

```bash
uv run streamlit run app.py
```

Typical usage:

1. Enter a student name in the sidebar and load the learning history.
2. Enter a topic, such as `Logistic Regression`, `CNN`, or `Natural Language Processing`.
3. Select a learning level: beginner, intermediate, or advanced.
4. Start the learning session and follow the agent activity displayed in the interface.
5. Read the lesson and submit all quiz answers.
6. Review the score and feedback. Complete a re-teaching session when Leo recommends additional practice.

A CLI entry point is also available through `main.py` for running the learning workflow outside the Streamlit interface:

```bash
uv run python main.py
```

## Student Memory

Leo uses SQLite to maintain student and learning-session records. The stored session information includes the topic, learning level, score, total marks, re-teaching requirement, strengths, and areas to improve.

When a student starts another learning session, Leo retrieves the available history and passes it to the Coordinator as learning context. This allows the learning plan to take previous performance into account.

## Feedback and Re-teaching

After quiz evaluation, Leo checks whether the learner needs additional teaching. When re-teaching is recommended:

- The Evaluator's report supplies the weak areas.
- The Explainer prepares a focused revision lesson.
- The Quiz Master generates a new assessment.
- The student completes the new quiz.
- The Evaluator assesses the new answers, and the result is saved as another session.

The current Streamlit workflow permits up to two re-teaching attempts per learning session.

## Live Agent Activity

Leo uses CrewAI event listeners to capture agent execution events. The activity listener places events in a thread-safe queue, while the Streamlit application displays them during background agent execution.

The interface reports:

- **Started:** an agent begins its task.
- **Completed:** an agent finishes its task.
- **Failed:** an agent raises an execution error.

The tracker reports execution activity; it does not display an agent's private reasoning or internal chain of thought.

## Demo

Run the application locally using the setup above, select a topic such as Logistic Regression, complete the quiz, then inspect the evaluation and targeted re-teaching flow. A public demo video and screenshots are not currently included.

## Future Improvements

- Add richer progress analytics and visualizations across multiple learning sessions.
- Support additional subjects, languages, and learning materials.
- Add configurable quiz difficulty and question counts.
- Improve error handling, retries, and user-facing API status messages.
- Add automated tests for agent outputs, memory operations, and the feedback loop.

---

## Author

**Hammad Sadi**  
AI/ML Engineer

- GitHub: https://github.com/sadihammad219-crypto
- Project repository: https://github.com/sadihammad219-crypto/multi-agent-tutor

---

*Built as a multi-agent AI tutoring project to explore agent orchestration, structured LLM outputs, persistent memory, and feedback-driven learning.*

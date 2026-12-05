
# Leo AI Tutor — Multi-Agent Workflow

## 1. Introduction

Leo AI Tutor is a multi-agent learning assistant built with CrewAI and Google Gemini. It provides personalized lessons, interactive quizzes, automated evaluation, persistent student memory, and targeted re-teaching.

## 2. The Four AI Agents

### 1. Coordinator Agent
- Understands the student's learning request.
- Analyzes the topic and learning level.
- Creates a structured learning plan.
- Provides context for the Explainer and Quiz Master.

### 2. Explainer Agent
- Explains the requested topic.
- Presents key concepts and practical examples.
- Identifies common misconceptions.
- Creates targeted remedial lessons when students struggle.

### 3. Quiz Master Agent
- Generates structured quiz questions.
- Produces three multiple-choice and two short-answer questions.
- Creates a fresh quiz after re-teaching.

### 4. Evaluator Agent
- Evaluates submitted student answers.
- Awards marks and generates question-wise feedback.
- Identifies strengths and weak areas.
- Determines whether additional teaching is needed.

## 3. Learning Workflow

```mermaid
flowchart TD
    A["Student enters a learning topic"] --> B["Streamlit Learning Workspace"]
    B --> C["Retrieve Student Memory"]
    C --> D["Coordinator Agent"]
    D --> E["Learning Plan"]
    E --> F["Explainer Agent"]
    F --> G["Personalized Lesson"]
    G --> H["Quiz Master Agent"]
    H --> I["Five-Question Quiz"]
    I --> J["Student Submits Answers"]
    J --> K["Evaluator Agent"]
    K --> L["Evaluation Report"]
    L --> M["Save Results to SQLite"]
    M --> N{"Re-teaching Required?"}
    N -->|No| O["Learning Session Completed"]
    N -->|Yes| P["Explainer: Targeted Re-teaching"]
    P --> Q["Quiz Master: New Quiz"]
    Q --> R["Student Reassessment"]
    R --> K
```

## 4. Agent Orchestration

Leo uses CrewAI sequential task orchestration for the initial learning workflow.

| Execution Order | Agent | Output |
|---|---|---|
| 1 | Coordinator | Learning Plan |
| 2 | Explainer | Structured Lesson |
| 3 | Quiz Master | Structured Quiz |

The Evaluator operates through a separate CrewAI evaluation workflow after the student submits answers.

The re-teaching workflow uses the Explainer and Quiz Master agents to generate targeted learning materials and a fresh assessment.

Pydantic models are used to validate structured agent outputs.

## 5. Student Memory System

Leo uses SQLite for persistent student learning history.

Stored information includes:
- Student profile and learning level.
- Previously studied topics.
- Quiz scores and total marks.
- Learning strengths.
- Areas requiring improvement.
- Re-teaching requirements.

Previous learning history is retrieved and supplied as context to personalize subsequent sessions.

## 6. Adaptive Feedback Loop

Leo implements an adaptive learning cycle:

1. Evaluate student performance.
2. Identify weak concepts.
3. Generate a targeted remedial lesson.
4. Generate a fresh quiz.
5. Evaluate the reassessment.
6. Store the new result in student history.

The application supports a maximum of two re-teaching attempts per learning session.

## 7. Real-time Agent Activity Tracker

Leo integrates CrewAI event listeners with Streamlit.

The tracker monitors:
- Agent execution started.
- Agent execution completed.
- Agent execution failed.

A thread-safe event queue transfers activity information from background execution to the Streamlit interface.

This allows students to observe agent execution progress without displaying the agents' private reasoning.

## 8. Application Features

| Feature | Description |
|---|---|
| Multi-Agent Learning | Four specialized AI agents |
| Personalized Teaching | Lessons based on topic and level |
| Interactive Quiz | Five-question assessment |
| Automated Evaluation | Marks and question-wise feedback |
| Student Memory | Persistent SQLite history |
| Adaptive Re-teaching | Targeted revision and reassessment |
| Live Activity Tracking | Real-time agent execution events |
| Structured Outputs | Pydantic validation |
| Web Interface | Streamlit dashboard |

## 9. Technology Stack

- Python
- CrewAI
- Google Gemini
- Streamlit
- SQLite
- Pydantic
- PyYAML
- uv
- Git and GitHub

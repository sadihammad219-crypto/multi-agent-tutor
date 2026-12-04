
from pydantic import BaseModel, Field
from typing import Literal


class LearningPlan(BaseModel):
    topic: str
    learning_objectives: list[str]
    prerequisites: list[str]
    teaching_outline: list[str]
    quiz_focus: list[str]
    estimated_study_minutes: int


class LessonOutput(BaseModel):
    title: str
    overview: str
    key_concepts: list[str]
    detailed_explanation: str
    examples: list[str]
    common_misconceptions: list[str]
    recap: str


class QuizQuestion(BaseModel):
    question_id: str
    question_type: Literal["mcq", "short_answer"]
    question: str
    choices: list[str] = Field(default_factory=list)
    correct_answer: str
    explanation: str
    marks: int


class QuizOutput(BaseModel):
    title: str
    instructions: str
    questions: list[QuizQuestion]
    total_marks: int


class QuestionFeedback(BaseModel):
    question_id: str
    is_correct: bool
    marks_awarded: int
    max_marks: int
    feedback: str


class EvaluationReport(BaseModel):
    question_results: list[QuestionFeedback]
    strengths: list[str]
    areas_to_improve: list[str]
    overall_feedback: str
    needs_reteaching: bool

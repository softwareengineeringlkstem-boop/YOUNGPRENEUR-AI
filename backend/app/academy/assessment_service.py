"""Backend-only Academy assessment scoring."""

from decimal import Decimal


def score_objective_answers(questions, submitted_answers):
    total = Decimal("0")
    awarded = Decimal("0")
    for question in questions:
        marks = Decimal(str(question.marks))
        total += marks
        correct = question.correct_answer_reference or {}
        answer = submitted_answers.get(str(question.id))
        if correct.get("answer") == answer:
            awarded += marks
    return awarded, total

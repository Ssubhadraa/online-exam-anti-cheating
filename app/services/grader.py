from datetime import datetime

from app import db
from app.models import AttemptAnswer, AttemptQuestion


def grade_attempt(attempt):
    """Auto-grade MCQ and true/false answers for an attempt."""
    total_points = 0
    earned_points = 0

    attempt_questions = (
        AttemptQuestion.query.filter_by(attempt_id=attempt.id)
        .order_by(AttemptQuestion.display_order)
        .all()
    )

    for aq in attempt_questions:
        question = aq.question
        total_points += question.points

        answer = AttemptAnswer.query.filter_by(
            attempt_id=attempt.id, question_id=question.id
        ).first()

        if not answer:
            answer = AttemptAnswer(
                attempt_id=attempt.id,
                question_id=question.id,
                selected_answer=None,
                is_correct=False,
            )
            db.session.add(answer)
        elif answer.selected_answer is None:
            answer.is_correct = False
        elif question.type in ("mcq", "true_false"):
            answer.is_correct = (
                answer.selected_answer.strip().upper()
                == question.correct_answer.strip().upper()
            )
        else:
            answer.is_correct = False

        if answer.is_correct:
            earned_points += question.points

    score = 0.0
    if total_points > 0:
        score = round((earned_points / total_points) * 100, 2)

    passing_score = float(attempt.exam.passing_score)
    attempt.score = score
    attempt.passed = score >= passing_score
    attempt.status = "graded"
    attempt.submitted_at = attempt.submitted_at or datetime.utcnow()

    db.session.commit()
    return attempt

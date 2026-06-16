from datetime import datetime

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user

from app import db, student_required
from app.models import (
    AttemptAnswer,
    AttemptQuestion,
    Exam,
    ExamAttempt,
    ExamViolation,
    Question,
)
from app.services.grader import grade_attempt
from app.services.randomizer import build_attempt_questions, select_questions_for_exam
from app.services.timer import compute_ends_at, is_past_deadline, seconds_remaining, timer_color_state

attempts_bp = Blueprint("attempts", __name__)


def _get_student_attempt(attempt_id):
    attempt = ExamAttempt.query.get_or_404(attempt_id)
    if attempt.student_id != current_user.id:
        abort(403)
    return attempt


@attempts_bp.route("/exams/<int:exam_id>/start", methods=["POST"])
@student_required
def start_exam(exam_id):
    exam = Exam.query.get_or_404(exam_id)

    if not exam.is_available_now():
        flash("This exam is not currently available.", "warning")
        return redirect(url_for("auth.student_dashboard"))

    existing = ExamAttempt.query.filter_by(
        exam_id=exam.id, student_id=current_user.id
    ).first()
    if existing:
        if existing.is_finished:
            return redirect(url_for("attempts.result", attempt_id=existing.id))
        return redirect(url_for("attempts.take_exam", attempt_id=existing.id))

    pool = Question.query.filter_by(subject_id=exam.subject_id).all()
    try:
        selected = select_questions_for_exam(exam, pool)
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("auth.student_dashboard"))

    started_at = datetime.utcnow()
    attempt = ExamAttempt(
        exam_id=exam.id,
        student_id=current_user.id,
        started_at=started_at,
        ends_at=compute_ends_at(started_at, exam.duration_minutes),
        status="in_progress",
    )
    db.session.add(attempt)
    db.session.flush()

    for row in build_attempt_questions(exam, selected):
        db.session.add(AttemptQuestion(attempt_id=attempt.id, **row))

    db.session.commit()
    return redirect(url_for("attempts.instructions", attempt_id=attempt.id))


@attempts_bp.route("/<int:attempt_id>/instructions", methods=["GET", "POST"])
@student_required
def instructions(attempt_id):
    attempt = _get_student_attempt(attempt_id)

    if attempt.is_finished:
        return redirect(url_for("attempts.result", attempt_id=attempt.id))

    if request.method == "POST":
        if request.form.get("accept") != "yes":
            flash("You must accept the exam rules to continue.", "warning")
        else:
            return redirect(url_for("attempts.take_exam", attempt_id=attempt.id))

    return render_template(
        "attempts/instructions.html",
        attempt=attempt,
        exam=attempt.exam,
    )


@attempts_bp.route("/<int:attempt_id>/take")
@student_required
def take_exam(attempt_id):
    attempt = _get_student_attempt(attempt_id)

    if attempt.is_finished:
        return redirect(url_for("attempts.result", attempt_id=attempt.id))

    if is_past_deadline(attempt.ends_at):
        _auto_submit(attempt, "auto_submitted")
        return redirect(url_for("attempts.result", attempt_id=attempt.id))

    answers = {
        a.question_id: a.selected_answer
        for a in attempt.answers.all()
    }

    total_seconds = attempt.exam.duration_minutes * 60
    remaining = seconds_remaining(attempt.ends_at)

    return render_template(
        "attempts/take.html",
        attempt=attempt,
        exam=attempt.exam,
        attempt_questions=attempt.attempt_questions,
        answers=answers,
        seconds_remaining=remaining,
        total_seconds=total_seconds,
        timer_color=timer_color_state(remaining, total_seconds),
    )


@attempts_bp.route("/<int:attempt_id>/time-remaining")
@student_required
def time_remaining(attempt_id):
    attempt = _get_student_attempt(attempt_id)

    if attempt.is_finished:
        return jsonify({"seconds_remaining": 0, "status": attempt.status})

    remaining = seconds_remaining(attempt.ends_at)

    if remaining == 0 and attempt.status == "in_progress":
        _auto_submit(attempt, "auto_submitted")
        return jsonify({"seconds_remaining": 0, "status": "auto_submitted"})

    total_seconds = attempt.exam.duration_minutes * 60
    return jsonify(
        {
            "seconds_remaining": remaining,
            "status": attempt.status,
            "timer_color": timer_color_state(remaining, total_seconds),
        }
    )


@attempts_bp.route("/<int:attempt_id>/answers", methods=["POST"])
@student_required
def save_answers(attempt_id):
    attempt = _get_student_attempt(attempt_id)

    if not attempt.is_active:
        return jsonify({"error": "Attempt is not active", "status": attempt.status}), 400

    data = request.get_json(silent=True) or {}
    answers = data.get("answers", {})

    for question_id_str, selected in answers.items():
        question_id = int(question_id_str)
        valid = any(aq.question_id == question_id for aq in attempt.attempt_questions)
        if not valid:
            continue

        answer = AttemptAnswer.query.filter_by(
            attempt_id=attempt.id, question_id=question_id
        ).first()

        if not answer:
            answer = AttemptAnswer(attempt_id=attempt.id, question_id=question_id)
            db.session.add(answer)

        answer.selected_answer = selected
        answer.answered_at = datetime.utcnow()

    db.session.commit()
    return jsonify({"saved": True, "timestamp": datetime.utcnow().isoformat()})


@attempts_bp.route("/<int:attempt_id>/violations", methods=["POST"])
@student_required
def log_violation(attempt_id):
    attempt = _get_student_attempt(attempt_id)

    if not attempt.is_active:
        return jsonify({"error": "Attempt is not active", "status": attempt.status}), 400

    data = request.get_json(silent=True) or {}
    violation_type = data.get("violation_type", "tab_switch")
    if violation_type not in ("tab_switch", "window_blur", "fullscreen_exit"):
        violation_type = "tab_switch"

    client_info = request.headers.get("User-Agent", "")[:255]

    violation = ExamViolation(
        attempt_id=attempt.id,
        violation_type=violation_type,
        client_info=client_info,
    )
    db.session.add(violation)

    attempt.violation_count += 1
    db.session.commit()

    max_violations = attempt.exam.max_tab_switches or current_app.config["MAX_TAB_SWITCHES"]
    should_auto_submit = attempt.violation_count >= max_violations

    if should_auto_submit:
        _auto_submit(attempt, "auto_submitted")

    return jsonify(
        {
            "count": attempt.violation_count,
            "max": max_violations,
            "auto_submitted": should_auto_submit,
            "status": attempt.status,
        }
    )


@attempts_bp.route("/<int:attempt_id>/submit", methods=["POST"])
@student_required
def submit_exam(attempt_id):
    attempt = _get_student_attempt(attempt_id)

    if attempt.is_finished:
        if request.is_json or request.headers.get("Accept") == "application/json":
            return jsonify({"redirect": url_for("attempts.result", attempt_id=attempt.id)})
        return redirect(url_for("attempts.result", attempt_id=attempt.id))

    data = request.get_json(silent=True) or {}
    reason = data.get("reason")
    status = "auto_submitted" if reason in ("timer", "violations", "auto") else "submitted"

    _finalize_attempt(attempt, status)

    if request.is_json or request.headers.get("Accept") == "application/json":
        return jsonify({"redirect": url_for("attempts.result", attempt_id=attempt.id)})

    return redirect(url_for("attempts.result", attempt_id=attempt.id))


@attempts_bp.route("/<int:attempt_id>/result")
@student_required
def result(attempt_id):
    attempt = _get_student_attempt(attempt_id)

    if attempt.status == "in_progress":
        if is_past_deadline(attempt.ends_at):
            _auto_submit(attempt, "auto_submitted")
        else:
            return redirect(url_for("attempts.take_exam", attempt_id=attempt.id))

    answer_details = (
        AttemptAnswer.query.filter_by(attempt_id=attempt.id)
        .join(Question)
        .all()
    )

    return render_template(
        "attempts/result.html",
        attempt=attempt,
        exam=attempt.exam,
        answer_details=answer_details,
    )


def _auto_submit(attempt, status):
    if attempt.is_finished:
        return attempt
    _finalize_attempt(attempt, status)
    return attempt


def _finalize_attempt(attempt, status):
    attempt.submitted_at = datetime.utcnow()
    attempt.status = status
    db.session.commit()
    grade_attempt(attempt)

import csv
import io
from datetime import datetime

from flask import Blueprint, flash, make_response, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import case, func

from app import db, instructor_required
from app.models import AttemptAnswer, Exam, ExamAttempt, ExamViolation, Question, Subject

exams_bp = Blueprint("exams", __name__)


@exams_bp.route("/")
@instructor_required
def list_exams():
    exams = (
        Exam.query.filter_by(instructor_id=current_user.id)
        .order_by(Exam.created_at.desc())
        .all()
    )
    return render_template("exams/list.html", exams=exams)


@exams_bp.route("/new", methods=["GET", "POST"])
@instructor_required
def create_exam():
    subjects = Subject.query.order_by(Subject.name).all()

    if request.method == "POST":
        exam = _build_exam_from_form()
        if exam:
            db.session.add(exam)
            db.session.commit()
            flash("Exam created.", "success")
            return redirect(url_for("exams.list_exams"))

    return render_template("exams/form.html", exam=None, subjects=subjects)


@exams_bp.route("/<int:exam_id>/edit", methods=["GET", "POST"])
@instructor_required
def edit_exam(exam_id):
    exam = Exam.query.get_or_404(exam_id)
    if exam.instructor_id != current_user.id and current_user.role != "admin":
        from flask import abort

        abort(403)

    subjects = Subject.query.order_by(Subject.name).all()

    if request.method == "POST":
        updated = _build_exam_from_form(existing=exam)
        if updated:
            db.session.commit()
            flash("Exam updated.", "success")
            return redirect(url_for("exams.list_exams"))

    return render_template("exams/form.html", exam=exam, subjects=subjects)


@exams_bp.route("/<int:exam_id>/publish", methods=["POST"])
@instructor_required
def publish_exam(exam_id):
    exam = _get_owned_exam(exam_id)
    if exam.pool_size() < exam.question_count:
        flash(
            f"Cannot publish: need {exam.question_count} questions, "
            f"subject has {exam.pool_size()}.",
            "danger",
        )
        return redirect(url_for("exams.list_exams"))

    exam.status = "published"
    db.session.commit()
    flash("Exam published.", "success")
    return redirect(url_for("exams.list_exams"))


@exams_bp.route("/<int:exam_id>/unpublish", methods=["POST"])
@instructor_required
def unpublish_exam(exam_id):
    exam = _get_owned_exam(exam_id)
    exam.status = "draft"
    db.session.commit()
    flash("Exam unpublished.", "info")
    return redirect(url_for("exams.list_exams"))


@exams_bp.route("/<int:exam_id>/archive", methods=["POST"])
@instructor_required
def archive_exam(exam_id):
    exam = _get_owned_exam(exam_id)
    exam.status = "archived"
    db.session.commit()
    flash("Exam archived.", "info")
    return redirect(url_for("exams.list_exams"))


@exams_bp.route("/<int:exam_id>/analytics")
@instructor_required
def analytics(exam_id):
    exam = _get_owned_exam(exam_id)

    graded_attempts = (
        ExamAttempt.query.filter_by(exam_id=exam.id, status="graded").all()
    )

    class_avg = None
    if graded_attempts:
        class_avg = round(
            sum(float(a.score or 0) for a in graded_attempts) / len(graded_attempts),
            2,
        )

    distribution = {"0-39": 0, "40-59": 0, "60-79": 0, "80-100": 0}
    for attempt in graded_attempts:
        score = float(attempt.score or 0)
        if score < 40:
            distribution["0-39"] += 1
        elif score < 60:
            distribution["40-59"] += 1
        elif score < 80:
            distribution["60-79"] += 1
        else:
            distribution["80-100"] += 1

    question_stats = (
        db.session.query(
            Question.id,
            Question.text,
            func.round(
                func.avg(
                    case((AttemptAnswer.is_correct.is_(True), 1.0), else_=0.0)
                )
                * 100,
                1,
            ).label("pct_correct"),
        )
        .join(AttemptAnswer, AttemptAnswer.question_id == Question.id)
        .join(ExamAttempt, ExamAttempt.id == AttemptAnswer.attempt_id)
        .filter(ExamAttempt.exam_id == exam.id, ExamAttempt.status == "graded")
        .group_by(Question.id, Question.text)
        .order_by("pct_correct")
        .all()
    )

    from app.models import User

    violation_summary = (
        db.session.query(ExamAttempt, User)
        .join(User, User.id == ExamAttempt.student_id)
        .filter(
            ExamAttempt.exam_id == exam.id,
            ExamAttempt.violation_count > 0,
        )
        .order_by(ExamAttempt.violation_count.desc())
        .all()
    )

    return render_template(
        "exams/analytics.html",
        exam=exam,
        class_avg=class_avg,
        attempt_count=len(graded_attempts),
        distribution=distribution,
        question_stats=question_stats,
        violation_summary=violation_summary,
    )


@exams_bp.route("/<int:exam_id>/export.csv")
@instructor_required
def export_csv(exam_id):
    exam = _get_owned_exam(exam_id)

    from app.models import User

    attempts = (
        db.session.query(ExamAttempt, User)
        .join(User, User.id == ExamAttempt.student_id)
        .filter(ExamAttempt.exam_id == exam.id)
        .order_by(User.full_name)
        .all()
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Student Name",
            "Email",
            "Status",
            "Score",
            "Passed",
            "Violations",
            "Started At",
            "Submitted At",
        ]
    )

    for attempt, user in attempts:
        writer.writerow(
            [
                user.full_name,
                user.email,
                attempt.status,
                attempt.score,
                attempt.passed,
                attempt.violation_count,
                attempt.started_at.isoformat() if attempt.started_at else "",
                attempt.submitted_at.isoformat() if attempt.submitted_at else "",
            ]
        )

    response = make_response(output.getvalue())
    response.headers["Content-Disposition"] = (
        f"attachment; filename=exam_{exam.id}_results.csv"
    )
    response.headers["Content-Type"] = "text/csv"
    return response


def _get_owned_exam(exam_id):
    exam = Exam.query.get_or_404(exam_id)
    if exam.instructor_id != current_user.id and current_user.role != "admin":
        from flask import abort

        abort(403)
    return exam


def _parse_datetime(value):
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M")
    except (TypeError, ValueError):
        return None


def _build_exam_from_form(existing=None):
    subject_id = request.form.get("subject_id", type=int)
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip() or None
    duration_minutes = request.form.get("duration_minutes", type=int)
    question_count = request.form.get("question_count", type=int)
    passing_score = request.form.get("passing_score", type=float) or 40.0
    max_tab_switches = request.form.get("max_tab_switches", type=int) or 3
    shuffle_options = request.form.get("shuffle_options") == "on"
    available_from = _parse_datetime(request.form.get("available_from"))
    available_until = _parse_datetime(request.form.get("available_until"))

    if not all([subject_id, title, duration_minutes, question_count]):
        flash("Please fill in all required fields.", "danger")
        return None

    if not available_from or not available_until:
        flash("Valid availability window is required.", "danger")
        return None

    if available_until <= available_from:
        flash("End time must be after start time.", "danger")
        return None

    if existing:
        exam = existing
    else:
        exam = Exam(instructor_id=current_user.id, status="draft")

    exam.subject_id = subject_id
    exam.title = title
    exam.description = description
    exam.duration_minutes = duration_minutes
    exam.question_count = question_count
    exam.passing_score = passing_score
    exam.max_tab_switches = max_tab_switches
    exam.shuffle_options = shuffle_options
    exam.available_from = available_from
    exam.available_until = available_until

    return exam

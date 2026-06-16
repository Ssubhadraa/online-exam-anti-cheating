from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app import db, instructor_required
from app.models import Question, QuestionOption, Subject

questions_bp = Blueprint("questions", __name__)


@questions_bp.route("/")
@instructor_required
def list_questions():
    query = Question.query.filter_by(instructor_id=current_user.id)

    subject_id = request.args.get("subject_id", type=int)
    difficulty = request.args.get("difficulty", "").strip()
    topic = request.args.get("topic", "").strip()

    if subject_id:
        query = query.filter_by(subject_id=subject_id)
    if difficulty:
        query = query.filter_by(difficulty=difficulty)
    if topic:
        query = query.filter(Question.topic.ilike(f"%{topic}%"))

    questions = query.order_by(Question.created_at.desc()).all()
    subjects = Subject.query.order_by(Subject.name).all()

    return render_template(
        "questions/list.html",
        questions=questions,
        subjects=subjects,
        filters={
            "subject_id": subject_id,
            "difficulty": difficulty,
            "topic": topic,
        },
    )


@questions_bp.route("/new", methods=["GET", "POST"])
@instructor_required
def create_question():
    subjects = Subject.query.order_by(Subject.name).all()

    if request.method == "POST":
        question = _build_question_from_form()
        if question:
            db.session.add(question)
            db.session.commit()
            flash("Question created.", "success")
            return redirect(url_for("questions.list_questions"))

    return render_template("questions/form.html", question=None, subjects=subjects)


@questions_bp.route("/<int:question_id>/edit", methods=["GET", "POST"])
@instructor_required
def edit_question(question_id):
    question = Question.query.get_or_404(question_id)
    if question.instructor_id != current_user.id and current_user.role != "admin":
        from flask import abort

        abort(403)

    subjects = Subject.query.order_by(Subject.name).all()

    if request.method == "POST":
        updated = _build_question_from_form(existing=question)
        if updated:
            db.session.commit()
            flash("Question updated.", "success")
            return redirect(url_for("questions.list_questions"))

    return render_template(
        "questions/form.html", question=question, subjects=subjects
    )


@questions_bp.route("/<int:question_id>/delete", methods=["POST"])
@instructor_required
def delete_question(question_id):
    question = Question.query.get_or_404(question_id)
    if question.instructor_id != current_user.id and current_user.role != "admin":
        from flask import abort

        abort(403)

    db.session.delete(question)
    db.session.commit()
    flash("Question deleted.", "info")
    return redirect(url_for("questions.list_questions"))


def _build_question_from_form(existing=None):
    subject_id = request.form.get("subject_id", type=int)
    q_type = request.form.get("type", "mcq")
    text = request.form.get("text", "").strip()
    difficulty = request.form.get("difficulty", "medium")
    topic = request.form.get("topic", "").strip() or None
    points = request.form.get("points", 1, type=int) or 1
    correct_answer = request.form.get("correct_answer", "").strip().upper()

    if not subject_id or not text:
        flash("Subject and question text are required.", "danger")
        return None

    if q_type == "true_false":
        if correct_answer not in ("TRUE", "FALSE"):
            flash("Correct answer must be TRUE or FALSE.", "danger")
            return None
    elif q_type == "mcq":
        if correct_answer not in ("A", "B", "C", "D"):
            flash("Correct answer must be A, B, C, or D.", "danger")
            return None

    if existing:
        question = existing
        question.subject_id = subject_id
        question.type = q_type
        question.text = text
        question.difficulty = difficulty
        question.topic = topic
        question.points = points
        question.correct_answer = correct_answer
        question.options.clear()
    else:
        question = Question(
            subject_id=subject_id,
            instructor_id=current_user.id,
            type=q_type,
            text=text,
            correct_answer=correct_answer,
            difficulty=difficulty,
            topic=topic,
            points=points,
        )

    if q_type == "mcq":
        for key in ("A", "B", "C", "D"):
            option_text = request.form.get(f"option_{key}", "").strip()
            if not option_text:
                flash(f"Option {key} is required for MCQ.", "danger")
                return None
            question.options.append(
                QuestionOption(option_key=key, option_text=option_text)
            )

    return question

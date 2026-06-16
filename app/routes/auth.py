from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app import db
from app.models import Exam, ExamAttempt, User

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def index():
    if current_user.is_authenticated:
        if current_user.role == "student":
            return redirect(url_for("auth.student_dashboard"))
        if current_user.role in ("instructor", "admin"):
            return redirect(url_for("auth.instructor_dashboard"))
    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("auth.index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()

        if user and user.is_active and user.check_password(password):
            login_user(user)
            next_page = request.args.get("next")
            return redirect(next_page or url_for("auth.index"))

        flash("Invalid email or password.", "danger")

    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/student/dashboard")
@login_required
def student_dashboard():
    if current_user.role != "student":
        from flask import abort

        abort(403)

    exams = Exam.query.filter_by(status="published").order_by(Exam.available_from.desc()).all()
    attempts = {
        a.exam_id: a
        for a in ExamAttempt.query.filter_by(student_id=current_user.id).all()
    }

    return render_template(
        "student/dashboard.html", exams=exams, attempts=attempts
    )


@auth_bp.route("/instructor/dashboard")
@login_required
def instructor_dashboard():
    if current_user.role not in ("instructor", "admin"):
        from flask import abort

        abort(403)

    exams = (
        Exam.query.filter_by(instructor_id=current_user.id)
        .order_by(Exam.created_at.desc())
        .all()
    )
    question_count = current_user.questions.count()

    return render_template(
        "instructor/dashboard.html", exams=exams, question_count=question_count
    )

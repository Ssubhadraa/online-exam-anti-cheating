from datetime import datetime

from app import db


class ExamAttempt(db.Model):
    __tablename__ = "exam_attempts"
    __table_args__ = (
        db.UniqueConstraint("exam_id", "student_id", name="uq_exam_student"),
    )

    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey("exams.id"), nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    started_at = db.Column(db.DateTime, nullable=False)
    ends_at = db.Column(db.DateTime, nullable=False)
    submitted_at = db.Column(db.DateTime)
    status = db.Column(db.String(20), default="in_progress", nullable=False)
    score = db.Column(db.Numeric(5, 2))
    passed = db.Column(db.Boolean)
    violation_count = db.Column(db.Integer, default=0, nullable=False)

    attempt_questions = db.relationship(
        "AttemptQuestion",
        backref="attempt",
        lazy="joined",
        cascade="all, delete-orphan",
        order_by="AttemptQuestion.display_order",
    )
    answers = db.relationship(
        "AttemptAnswer",
        backref="attempt",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )
    violations = db.relationship(
        "ExamViolation",
        backref="attempt",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    @property
    def is_active(self):
        return self.status == "in_progress" and datetime.utcnow() < self.ends_at

    @property
    def is_finished(self):
        return self.status in ("submitted", "auto_submitted", "graded")


class AttemptQuestion(db.Model):
    __tablename__ = "attempt_questions"

    id = db.Column(db.Integer, primary_key=True)
    attempt_id = db.Column(db.Integer, db.ForeignKey("exam_attempts.id"), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey("questions.id"), nullable=False)
    display_order = db.Column(db.Integer, nullable=False)
    shuffled_options = db.Column(db.JSON)

    question = db.relationship("Question", lazy="joined")


class AttemptAnswer(db.Model):
    __tablename__ = "attempt_answers"
    __table_args__ = (
        db.UniqueConstraint("attempt_id", "question_id", name="uq_attempt_question_answer"),
    )

    id = db.Column(db.Integer, primary_key=True)
    attempt_id = db.Column(db.Integer, db.ForeignKey("exam_attempts.id"), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey("questions.id"), nullable=False)
    selected_answer = db.Column(db.String(500))
    is_correct = db.Column(db.Boolean)
    answered_at = db.Column(db.DateTime)

    question = db.relationship("Question", lazy="joined")


class ExamViolation(db.Model):
    __tablename__ = "exam_violations"

    id = db.Column(db.Integer, primary_key=True)
    attempt_id = db.Column(db.Integer, db.ForeignKey("exam_attempts.id"), nullable=False, index=True)
    violation_type = db.Column(db.String(30), nullable=False)
    occurred_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    client_info = db.Column(db.String(255))

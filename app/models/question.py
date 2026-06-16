from datetime import datetime

from app import db


class Question(db.Model):
    __tablename__ = "questions"

    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False, index=True)
    instructor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    type = db.Column(db.String(20), nullable=False)
    text = db.Column(db.Text, nullable=False)
    correct_answer = db.Column(db.String(500), nullable=False)
    difficulty = db.Column(db.String(20), default="medium", nullable=False)
    topic = db.Column(db.String(100))
    points = db.Column(db.Integer, default=1, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    options = db.relationship(
        "QuestionOption",
        backref="question",
        lazy="joined",
        cascade="all, delete-orphan",
        order_by="QuestionOption.option_key",
    )


class QuestionOption(db.Model):
    __tablename__ = "question_options"

    id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(db.Integer, db.ForeignKey("questions.id"), nullable=False)
    option_key = db.Column(db.String(1), nullable=False)
    option_text = db.Column(db.Text, nullable=False)

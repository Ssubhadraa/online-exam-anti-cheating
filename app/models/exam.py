from datetime import datetime

from app import db


class Exam(db.Model):
    __tablename__ = "exams"

    id = db.Column(db.Integer, primary_key=True)
    instructor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    duration_minutes = db.Column(db.Integer, nullable=False)
    question_count = db.Column(db.Integer, nullable=False)
    passing_score = db.Column(db.Numeric(5, 2), default=40.00, nullable=False)
    max_tab_switches = db.Column(db.Integer, default=3, nullable=False)
    shuffle_options = db.Column(db.Boolean, default=True, nullable=False)
    available_from = db.Column(db.DateTime, nullable=False, index=True)
    available_until = db.Column(db.DateTime, nullable=False, index=True)
    status = db.Column(db.String(20), default="draft", nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    attempts = db.relationship("ExamAttempt", backref="exam", lazy="dynamic")

    def is_available_now(self):
        now = datetime.utcnow()
        return (
            self.status == "published"
            and self.available_from <= now <= self.available_until
        )

    def pool_size(self):
        return self.subject.questions.count()

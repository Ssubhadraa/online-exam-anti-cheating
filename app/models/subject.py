from app import db


class Subject(db.Model):
    __tablename__ = "subjects"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)

    questions = db.relationship("Question", backref="subject", lazy="dynamic")
    exams = db.relationship("Exam", backref="subject", lazy="dynamic")

"""Seed database with subjects, questions, users, and a sample exam."""

import random
from datetime import datetime, timedelta

from app import create_app, db
from app.models import Exam, Question, QuestionOption, Subject, User

SUBJECTS = [
    {"name": "Mathematics", "code": "MATH101"},
    {"name": "Computer Science", "code": "CS101"},
    {"name": "General Knowledge", "code": "GK101"},
]

TOPICS = {
    "Mathematics": ["Algebra", "Geometry", "Calculus", "Statistics"],
    "Computer Science": ["Programming", "Databases", "Networking", "Algorithms"],
    "General Knowledge": ["History", "Science", "Geography", "Current Affairs"],
}


def generate_mcq_text(subject_name, topic, index):
    templates = [
        f"What is the primary concept of {topic} in {subject_name}? (Q{index})",
        f"Which statement about {topic} is correct? (Q{index})",
        f"Solve the following {topic} problem: sample #{index}.",
        f"Identify the best answer related to {topic}. (Q{index})",
    ]
    return random.choice(templates)


def create_question(subject, instructor, index):
    topic = random.choice(TOPICS[subject.name])
    difficulty = random.choices(["easy", "medium", "hard"], weights=[3, 4, 3])[0]
    correct = random.choice(["A", "B", "C", "D"])

    question = Question(
        subject_id=subject.id,
        instructor_id=instructor.id,
        type="mcq",
        text=generate_mcq_text(subject.name, topic, index),
        correct_answer=correct,
        difficulty=difficulty,
        topic=topic,
        points=1,
    )

    options = {
        "A": f"Option A for question {index}",
        "B": f"Option B for question {index}",
        "C": f"Option C for question {index}",
        "D": f"Option D for question {index}",
    }
    options[correct] = f"Correct answer for question {index}"

    for key, text in options.items():
        question.options.append(QuestionOption(option_key=key, option_text=text))

    return question


def seed():
    app = create_app()
    with app.app_context():
        if Subject.query.first():
            print("Database already seeded. Skipping.")
            return

        subjects = []
        for data in SUBJECTS:
            subject = Subject(name=data["name"], code=data["code"])
            db.session.add(subject)
            subjects.append(subject)
        db.session.flush()

        admin = User(
            email="admin@exam.com",
            role="admin",
            full_name="System Admin",
        )
        admin.set_password("admin123")

        instructor = User(
            email="instructor@exam.com",
            role="instructor",
            full_name="Demo Instructor",
        )
        instructor.set_password("instructor123")

        student = User(
            email="student@exam.com",
            role="student",
            full_name="Demo Student",
        )
        student.set_password("student123")

        db.session.add_all([admin, instructor, student])
        db.session.flush()

        question_count = 0
        per_subject = 34
        for subject in subjects:
            count = per_subject if subject.code != "GK101" else 32
            for i in range(1, count + 1):
                q = create_question(subject, instructor, question_count + i)
                db.session.add(q)
                question_count += 1

        now = datetime.utcnow()
        sample_exam = Exam(
            instructor_id=instructor.id,
            subject_id=subjects[0].id,
            title="Mathematics Midterm Sample",
            description="Answer all questions. Stay on the exam tab. Good luck!",
            duration_minutes=30,
            question_count=10,
            passing_score=40.00,
            max_tab_switches=3,
            shuffle_options=True,
            available_from=now - timedelta(days=1),
            available_until=now + timedelta(days=30),
            status="published",
        )
        db.session.add(sample_exam)

        cs_exam = Exam(
            instructor_id=instructor.id,
            subject_id=subjects[1].id,
            title="CS Fundamentals Quiz",
            description="Basic computer science concepts.",
            duration_minutes=20,
            question_count=15,
            passing_score=50.00,
            max_tab_switches=3,
            shuffle_options=True,
            available_from=now - timedelta(days=1),
            available_until=now + timedelta(days=30),
            status="published",
        )
        db.session.add(cs_exam)

        db.session.commit()
        print(f"Seeded {question_count} questions across {len(subjects)} subjects.")
        print("Users: instructor@exam.com, student@exam.com, admin@exam.com")
        print("Passwords: instructor123, student123, admin123")
        print(f"Sample exams: '{sample_exam.title}', '{cs_exam.title}'")


if __name__ == "__main__":
    seed()

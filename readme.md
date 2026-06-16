# Online Exam + Anti-Cheating System

A Flask-based online examination platform with server-side timing, auto-save, anti-cheating monitoring, and instructor analytics.

## Tech Stack

- Python Flask, SQLAlchemy, Flask-Migrate, Flask-Login
- bcrypt, SQLite, Jinja2, HTML/CSS/JS

## Quick Start

```bash
cd online-exam-anti-cheating
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python seed_questions.py
flask db init
flask db migrate -m "Initial migration"
flask db upgrade
flask run
```

Open http://127.0.0.1:5000

## Default Credentials

| Role       | Email               | Password       |
|------------|---------------------|----------------|
| Student    | student@exam.com    | student123     |
| Instructor | instructor@exam.com | instructor123  |
| Admin      | admin@exam.com      | admin123       |

## Features

- Role-based auth (student, instructor, admin)
- Question bank CRUD (MCQ with A–D options, true/false)
- Exam CRUD with publish/unpublish and availability windows
- Randomized question sets per attempt (one attempt per student)
- Server-controlled timer with client sync every 60 seconds
- Auto-save answers every 30 seconds and on selection
- Anti-cheat: tab switch/blur detection, violation logging, auto-submit at max violations
- Auto-grading for MCQ and true/false
- Instructor analytics and CSV export
- Health check at `/health`

## Project Structure

```
online-exam-anti-cheating/
├── app/
│   ├── __init__.py
│   ├── models/
│   ├── routes/ (auth.py, exams.py, attempts.py, questions.py)
│   ├── services/ (grader.py, randomizer.py, timer.py)
│   ├── templates/
│   └── static/js/ (exam-timer.js, anti-cheat.js), css/
├── migrations/
├── seed_questions.py
├── app.py
├── requirements.txt
├── .env.example
└── readme.md
```

## Demo Flow

1. Log in as **student@exam.com** and start "Mathematics Midterm Sample"
2. Accept rules, take the exam (timer + auto-save active)
3. Submit or let timer/violations auto-submit
4. Log in as **instructor@exam.com** to view analytics and export CSV

## Environment Variables

| Variable           | Default                  | Description              |
|--------------------|--------------------------|--------------------------|
| SECRET_KEY         | change-me-in-production  | Flask secret key         |
| DATABASE_URL       | sqlite:///online_exam.db | Database connection      |
| MAX_TAB_SWITCHES   | 3                        | Default violation limit  |

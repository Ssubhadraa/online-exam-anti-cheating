import random


def select_questions_for_exam(exam, pool):
    """Randomly select questions from the pool for an exam attempt."""
    if len(pool) < exam.question_count:
        raise ValueError(
            f"Insufficient questions: need {exam.question_count}, have {len(pool)}"
        )
    return random.sample(pool, exam.question_count)


def shuffle_question_options(question, shuffle_enabled=True):
    """Return shuffled option keys for MCQ questions."""
    if question.type != "mcq" or not shuffle_enabled:
        return [opt.option_key for opt in question.options]

    keys = [opt.option_key for opt in question.options]
    random.shuffle(keys)
    return keys


def build_attempt_questions(exam, selected_questions):
    """Build AttemptQuestion data dicts with display order and shuffled options."""
    rows = []
    for order, question in enumerate(selected_questions, start=1):
        shuffled = None
        if question.type == "mcq":
            shuffled = shuffle_question_options(question, exam.shuffle_options)
        rows.append(
            {
                "question_id": question.id,
                "display_order": order,
                "shuffled_options": shuffled,
            }
        )
    return rows

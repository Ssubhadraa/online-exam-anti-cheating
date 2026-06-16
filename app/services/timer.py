from datetime import datetime, timedelta


def compute_ends_at(started_at, duration_minutes):
    """Calculate server-side exam deadline."""
    return started_at + timedelta(minutes=duration_minutes)


def seconds_remaining(ends_at, now=None):
    """Return remaining seconds until deadline (minimum 0)."""
    now = now or datetime.utcnow()
    delta = (ends_at - now).total_seconds()
    return max(0, int(delta))


def is_past_deadline(ends_at, now=None, grace_seconds=5):
    """Check if attempt is past deadline with optional grace period."""
    now = now or datetime.utcnow()
    return now > ends_at + timedelta(seconds=grace_seconds)


def timer_color_state(seconds_left, total_seconds):
    """Return CSS class for timer color states."""
    if total_seconds <= 0:
        return "timer-green"
    ratio = seconds_left / total_seconds
    if ratio <= 0.1:
        return "timer-red"
    if ratio <= 0.25:
        return "timer-amber"
    return "timer-green"

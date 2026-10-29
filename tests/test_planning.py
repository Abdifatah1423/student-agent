from datetime import date

from student.planning import build_plan_skeleton


def test_working_deadline_has_buffer_before_real_deadline():
    skeleton = build_plan_skeleton(date(2026, 10, 29), date(2026, 12, 5), 10)
    assert skeleton.working_deadline < skeleton.deadline_date
    buffer_days = (skeleton.deadline_date - skeleton.working_deadline).days
    total_days = (skeleton.deadline_date - skeleton.start_date).days
    assert abs(buffer_days / total_days - 0.15) < 0.05


def test_available_hours_matches_weeks_times_hours_per_week():
    skeleton = build_plan_skeleton(date(2026, 10, 29), date(2026, 12, 5), 10)
    assert skeleton.available_hours == skeleton.total_weeks * 10


def test_very_short_deadline_still_produces_a_valid_skeleton():
    skeleton = build_plan_skeleton(date(2026, 10, 29), date(2026, 11, 2), 10)
    assert skeleton.start_date < skeleton.working_deadline < skeleton.deadline_date
    assert skeleton.total_weeks >= 1
    assert skeleton.available_hours > 0

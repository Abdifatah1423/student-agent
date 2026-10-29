from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

# Date and hours-budget math is done here in plain Python, not left to the
# agent's reasoning - these numbers get checked against what the agent
# produces, so they need to be trustworthy on their own.

STAGES = [
    "Understand brief",
    "Research",
    "Outline",
    "Draft",
    "Review/edit",
    "Final checks",
    "Submit",
]

BUFFER_FRACTION = 0.15


@dataclass
class PlanSkeleton:
    start_date: date
    deadline_date: date
    hours_per_week: int
    working_deadline: date  # internal target date, ~15% buffer before the real deadline
    total_weeks: int
    available_hours: int
    stages: list[str]


def build_plan_skeleton(start_date: date, deadline_date: date, hours_per_week: int) -> PlanSkeleton:
    total_days = (deadline_date - start_date).days
    buffer_days = max(1, round(total_days * BUFFER_FRACTION))
    working_deadline = deadline_date - timedelta(days=buffer_days)
    if working_deadline <= start_date:
        working_deadline = start_date + timedelta(days=1)

    working_days = (working_deadline - start_date).days
    total_weeks = max(1, round(working_days / 7))
    available_hours = total_weeks * hours_per_week

    return PlanSkeleton(
        start_date=start_date,
        deadline_date=deadline_date,
        hours_per_week=hours_per_week,
        working_deadline=working_deadline,
        total_weeks=total_weeks,
        available_hours=available_hours,
        stages=STAGES,
    )


def describe_skeleton(skeleton: PlanSkeleton) -> str:
    return (
        f"- Start date: {skeleton.start_date.isoformat()}\n"
        f"- Real deadline: {skeleton.deadline_date.isoformat()}\n"
        f"- Internal working deadline (~15% safety buffer before the real deadline): "
        f"{skeleton.working_deadline.isoformat()}\n"
        f"- Number of weeks to plan: {skeleton.total_weeks}\n"
        f"- Hours available per week: {skeleton.hours_per_week}\n"
        f"- Total available hours before the working deadline: {skeleton.available_hours}\n"
        f"- Suggested stages, in order: {', '.join(skeleton.stages)}\n"
    )

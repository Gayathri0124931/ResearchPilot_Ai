"""Planner agent: breaks the question into independent research tasks."""

from backend.agents.context import RunContext
from backend.config import get_settings
from backend.schemas import Plan


def make_plan(ctx: RunContext, question: str) -> Plan:
    limit = get_settings().max_tasks
    plan = ctx.brain.plan(question, limit)
    plan.tasks = plan.tasks[:limit]
    for number, task in enumerate(plan.tasks, start=1):
        task.id = f"T{number}"
        ctx.report_progress("Planner", f"Task {number}: {task.question}")
    return plan

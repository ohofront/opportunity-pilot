import json
import math
import re

from datetime import datetime, timedelta
from pathlib import Path

from backend.services.application_history import get_application
from backend.services.calendar_service import calculate_availability


PROJECT_ROOT = Path(__file__).resolve().parents[2]

TASK_ESTIMATES_DIR = (
    PROJECT_ROOT / "fixtures" / "task_estimates"
)

PRIORITY_ORDER = {
    "P0": 0,
    "P1": 1,
    "P2": 2,
}


def read_task_estimates(opportunity_id: str) -> dict:

    if not re.fullmatch(r"[a-zA-Z0-9_-]+", opportunity_id):
        return {
            "available": False,
            "reason": "Invalid opportunity ID.",
        }

    path = TASK_ESTIMATES_DIR / f"{opportunity_id}.json"

    try:
        data = json.loads(
            path.read_text(encoding="utf-8")
        )

        if data["opportunity_id"] != opportunity_id:
            raise ValueError("Opportunity ID mismatch")

        tasks = data["tasks"]

        if not isinstance(tasks, list):
            raise ValueError("Invalid tasks")

        task_ids = set()
        titles = set()

        for task in tasks:

            task_id = task["task_id"]
            title = task["title"]
            hours = task["estimated_hours"]

            if not isinstance(task_id, str) or not task_id:
                raise ValueError("Invalid task ID")

            if not isinstance(title, str) or not title:
                raise ValueError("Invalid task title")

            if task_id in task_ids or title in titles:
                raise ValueError("Duplicate task")

            task_ids.add(task_id)
            titles.add(title)

            if (
                type(hours) not in (int, float)
                or not math.isfinite(hours)
                or hours <= 0
            ):
                raise ValueError("Invalid estimated hours")

            if task["priority"] not in PRIORITY_ORDER:
                raise ValueError("Invalid priority")

            if type(task["required"]) is not bool:
                raise ValueError("Invalid required flag")

            dependencies = task["dependencies"]

            if (
                not isinstance(dependencies, list)
                or not all(
                    isinstance(dep, str)
                    for dep in dependencies
                )
            ):
                raise ValueError("Invalid dependencies")

        for task in tasks:

            if not set(task["dependencies"]).issubset(task_ids):
                raise ValueError("Unknown dependency")

        return {
            "available": True,
            "source_id": "task_estimates",
            "data": data,
        }

    except (OSError, ValueError, KeyError, TypeError):

        return {
            "available": False,
            "source_id": "task_estimates",
            "reason": "Task estimates unavailable.",
        }


def sort_tasks(tasks: list) -> list:

    remaining = {
        task["task_id"]: task
        for task in tasks
    }

    resolved = set()
    ordered = []

    while remaining:

        ready = [
            task
            for task in remaining.values()
            if set(task["dependencies"]).issubset(resolved)
        ]

        if not ready:
            raise ValueError("Circular task dependencies")

        ready.sort(
            key=lambda task: (
                not task["required"],
                PRIORITY_ORDER[task["priority"]],
                task["task_id"],
            )
        )

        selected = ready[0]

        ordered.append(selected)
        resolved.add(selected["task_id"])

        del remaining[selected["task_id"]]

    return ordered


def generate_schedule(
    opportunity_id: str,
    deadline: str,
    now: str | None = None,
    user_id: str = "developer-001",
    max_weekly_hours: float | None = None,
) -> dict:

    estimates = read_task_estimates(opportunity_id)

    if estimates.get("available") is not True:
        return estimates

    history = get_application(
        opportunity_id=opportunity_id,
        user_id=user_id,
    )

    if history.get("available") is not True:
        return {
            "available": False,
            "source_id": "schedule",
            "reason": "Application history unavailable.",
        }

    calendar = calculate_availability(
        deadline=deadline,
        user_id=user_id,
        now=now,
        max_weekly_hours=max_weekly_hours,
    )

    if calendar.get("available") is not True:
        return calendar

    try:
        application = history["data"]

        completed_titles = set(
            application["completed_tasks"]
        )

        pending_titles = set(
            application["pending_tasks"]
        )

        all_tasks = estimates["data"]["tasks"]
        ordered_tasks = sort_tasks(all_tasks)

        tasks = [
            task
            for task in ordered_tasks
            if task["title"] in pending_titles
            and task["title"] not in completed_titles
        ]

        estimated_titles = {
            task["title"]
            for task in all_tasks
        }

        missing_estimates = sorted(
            pending_titles
            - completed_titles
            - estimated_titles
        )

        if missing_estimates:
            return {
                "available": False,
                "source_id": "schedule",
                "reason": "Missing task estimates.",
                "missing_estimates": missing_estimates,
            }

        completed_ids = {
            task["task_id"]
            for task in all_tasks
            if task["title"] in completed_titles
        }

        available_slots = [
            {
                "start": datetime.fromisoformat(
                    slot["start"]
                ),
                "end": datetime.fromisoformat(
                    slot["end"]
                ),
            }
            for slot in calendar["available_slots"]
        ]

        available_slots.sort(
            key=lambda slot: slot["start"]
        )

        if application["status"] in {
            "REJECTED",
            "WITHDRAWN",
            "SUBMITTED",
        }:
            tasks = []

        scheduled_tasks = []
        unscheduled_tasks = []

        finished_at = {}

        for task in tasks:

            task_id = task["task_id"]

            dependencies = set(
                task["dependencies"]
            )

            if not dependencies.issubset(
                completed_ids | set(finished_at)
            ):
                unscheduled_tasks.append({
                    "task_id": task_id,
                    "title": task["title"],
                    "required": task["required"],
                    "hours": task["estimated_hours"],
                    "reason": "Dependency not scheduled.",
                })
                continue

            dependency_end = max(
                (
                    finished_at[dep]
                    for dep in dependencies
                    if dep in finished_at
                ),
                default=None,
            )

            # Allocate tentatively so insufficient time
            # does not leave partially reserved slots.
            tentative_slots = [
                dict(slot)
                for slot in available_slots
            ]

            remaining = float(
                task["estimated_hours"]
            )

            segments = []

            for slot in tentative_slots:

                start = slot["start"]
                end = slot["end"]

                if dependency_end is not None:
                    start = max(start, dependency_end)

                if start >= end:
                    continue

                duration = (
                    end - start
                ).total_seconds() / 3600

                allocated = min(
                    duration,
                    remaining,
                )

                finish = start + timedelta(
                    hours=allocated
                )

                segments.append({
                    "start": start.isoformat(),
                    "end": finish.isoformat(),
                    "hours": round(allocated, 4),
                })

                # Preserve any unused interval before
                # the dependency constraint.
                slot["start"] = finish

                remaining -= allocated

                if remaining <= 1e-8:
                    break

            if remaining > 1e-8:

                unscheduled_tasks.append({
                    "task_id": task_id,
                    "title": task["title"],
                    "required": task["required"],
                    "hours": task["estimated_hours"],
                    "reason": "Insufficient available time.",
                })

                continue

            available_slots = tentative_slots

            finished_at[task_id] = datetime.fromisoformat(
                segments[-1]["end"]
            )

            scheduled_tasks.append({
                "task_id": task_id,
                "title": task["title"],
                "priority": task["priority"],
                "required": task["required"],
                "estimated_hours": task["estimated_hours"],
                "segments": segments,
            })

        required_hours = sum(
            task["estimated_hours"]
            for task in tasks
            if task["required"]
        )

        total_estimated_hours = sum(
            task["estimated_hours"]
            for task in tasks
        )

        scheduled_hours = sum(
            task["estimated_hours"]
            for task in scheduled_tasks
        )

        total_available_hours = (
            calendar["total_available_hours"]
        )

        return {
            "available": True,
            "source_id": "schedule",
            "opportunity_id": opportunity_id,
            "deadline": calendar["deadline"],
            "application_status": application["status"],
            "total_available_hours": total_available_hours,
            "total_estimated_hours": total_estimated_hours,
            "required_hours": required_hours,
            "scheduled_hours": scheduled_hours,
            "remaining_hours": round(
                total_available_hours - scheduled_hours,
                4,
            ),
            "time_shortage_hours": round(
                max(
                    0,
                    total_estimated_hours
                    - total_available_hours,
                ),
                4,
            ),
            "all_tasks_feasible": not unscheduled_tasks,
            "required_tasks_feasible": not any(
                task["required"]
                for task in unscheduled_tasks
            ),
            "scheduled_tasks": scheduled_tasks,
            "unscheduled_tasks": unscheduled_tasks,
            "is_demo_fixture": True,
        }

    except (ValueError, KeyError, TypeError, OverflowError):

        return {
            "available": False,
            "source_id": "schedule",
            "reason": "Schedule generation failed.",
        }

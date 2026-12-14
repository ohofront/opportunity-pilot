import json
import re

from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo


PROJECT_ROOT = Path(__file__).resolve().parents[2]

CALENDARS_DIR = PROJECT_ROOT / "fixtures" / "calendars"


def read_calendar(
    user_id: str = "developer-001",
) -> dict:

    if not re.fullmatch(r"[a-zA-Z0-9_-]+", user_id):
        return {
            "available": False,
            "reason": "Invalid user ID.",
        }

    path = CALENDARS_DIR / f"{user_id}.json"

    try:
        data = json.loads(
            path.read_text(encoding="utf-8")
        )

        if data["user_id"] != user_id:
            raise ValueError("User ID mismatch")

        ZoneInfo(data["timezone"])

        if not isinstance(data["availability"], list):
            raise ValueError("Invalid availability")

        if not isinstance(data["busy_events"], list):
            raise ValueError("Invalid busy events")

        weekly_limit = data["max_weekly_hours"]

        if (
            type(weekly_limit) not in (int, float)
            or not 0 <= weekly_limit <= 168
        ):
            raise ValueError("Invalid weekly limit")

        return {
            "available": True,
            "source_id": "calendar",
            "data": data,
        }

    except (OSError, ValueError, KeyError, TypeError):
        return {
            "available": False,
            "source_id": "calendar",
            "reason": "Calendar data unavailable.",
        }


def parse_interval(item: dict, tz):

    start = datetime.fromisoformat(
        f"{item['date']}T{item['start']}"
    ).replace(tzinfo=tz)

    end = datetime.fromisoformat(
        f"{item['date']}T{item['end']}"
    ).replace(tzinfo=tz)

    if end <= start:
        raise ValueError("Invalid time interval")

    return start, end


def merge_intervals(intervals: list) -> list:

    merged = []

    for start, end in sorted(intervals):

        if not merged or start > merged[-1][1]:
            merged.append((start, end))

        else:
            previous_start, previous_end = merged[-1]

            merged[-1] = (
                previous_start,
                max(previous_end, end),
            )

    return merged


def subtract_busy(
    start: datetime,
    end: datetime,
    busy_intervals: list,
) -> list:

    remaining = [(start, end)]

    for busy_start, busy_end in busy_intervals:

        next_remaining = []

        for free_start, free_end in remaining:

            if (
                busy_end <= free_start
                or busy_start >= free_end
            ):
                next_remaining.append(
                    (free_start, free_end)
                )
                continue

            if busy_start > free_start:
                next_remaining.append(
                    (free_start, busy_start)
                )

            if busy_end < free_end:
                next_remaining.append(
                    (busy_end, free_end)
                )

        remaining = next_remaining

    return remaining


def calculate_availability(
    deadline: str,
    user_id: str = "developer-001",
    now: str | None = None,
    max_weekly_hours: float | None = None,
) -> dict:

    calendar = read_calendar(user_id)

    if calendar["available"] is not True:
        return calendar

    try:
        data = calendar["data"]
        tz = ZoneInfo(data["timezone"])

        deadline_at = datetime.fromisoformat(deadline)

        if deadline_at.tzinfo is None:
            raise ValueError("Deadline timezone is required")

        deadline_at = deadline_at.astimezone(tz)

        if now is None:
            now_at = datetime.now(tz)

        else:
            now_at = datetime.fromisoformat(now)

            if now_at.tzinfo is None:
                raise ValueError("Current timezone is required")

            now_at = now_at.astimezone(tz)

        weekly_limit = float(
            data["max_weekly_hours"]
        )

        if max_weekly_hours is not None:

            if not 0 <= max_weekly_hours <= 168:
                raise ValueError("Invalid weekly limit")

            weekly_limit = min(
                weekly_limit,
                float(max_weekly_hours),
            )

        available_intervals = merge_intervals([
            parse_interval(item, tz)
            for item in data["availability"]
        ])

        busy_intervals = merge_intervals([
            parse_interval(item, tz)
            for item in data["busy_events"]
        ])

        raw_slots = []

        for start, end in available_intervals:

            start = max(start, now_at)
            end = min(end, deadline_at)

            if end <= start:
                continue

            raw_slots.extend(
                subtract_busy(
                    start,
                    end,
                    busy_intervals,
                )
            )

        weekly_usage = {}
        available_slots = []

        raw_hours = sum(
            (end - start).total_seconds() / 3600
            for start, end in raw_slots
        )

        for start, end in sorted(raw_slots):

            while start < end:

                monday = (
                    start.date()
                    - timedelta(days=start.weekday())
                )

                next_monday = datetime.combine(
                    monday + timedelta(days=7),
                    datetime.min.time(),
                    tzinfo=tz,
                )

                segment_end = min(end, next_monday)

                iso = start.isocalendar()

                week_key = f"{iso.year}-W{iso.week:02d}"

                used = weekly_usage.get(
                    week_key,
                    0.0,
                )

                remaining_limit = max(
                    0.0,
                    weekly_limit - used,
                )

                duration = (
                    segment_end - start
                ).total_seconds() / 3600

                allocated_hours = min(
                    duration,
                    remaining_limit,
                )

                if allocated_hours > 0:

                    actual_end = start + timedelta(
                        hours=allocated_hours
                    )

                    available_slots.append({
                        "date": start.date().isoformat(),
                        "start": start.isoformat(),
                        "end": actual_end.isoformat(),
                        "hours": round(
                            allocated_hours, 4
                        ),
                        "week": week_key,
                    })

                    weekly_usage[week_key] = (
                        used + allocated_hours
                    )

                start = segment_end

        total_hours = sum(
            weekly_usage.values()
        )

        return {
            "available": True,
            "source_id": "calendar",
            "timezone": data["timezone"],
            "now": now_at.isoformat(),
            "deadline": deadline_at.isoformat(),
            "deadline_passed": deadline_at <= now_at,
            "max_weekly_hours": weekly_limit,
            "raw_available_hours": round(raw_hours, 4),
            "total_available_hours": round(
                total_hours, 4
            ),
            "weekly_usage": {
                key: round(value, 4)
                for key, value in weekly_usage.items()
            },
            "available_slots": available_slots,
            "is_demo_fixture": data.get(
                "is_demo_fixture", False
            ),
        }

    except (ValueError, KeyError, TypeError, OverflowError):

        return {
            "available": False,
            "source_id": "calendar",
            "reason": "Invalid calendar or deadline.",
        }

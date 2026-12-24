"""Turn topic priorities into timed study blocks, including past-midnight ones."""
from datetime import date, datetime, time, timedelta

from pydantic import BaseModel, Field


class Busy(BaseModel):
    weekday: int = Field(ge=0, le=6)  # 0 = Monday
    start: time
    end: time  # same day, later than start


class Settings(BaseModel):
    start_date: date
    days: int = Field(14, ge=1, le=120)
    wake: time = time(9)
    sleep: time = time(3)  # earlier than wake means after midnight
    study_start: time = time(21)
    daily_hours: float = Field(3, gt=0, le=12)
    block_minutes: int = Field(50, ge=15, le=180)
    break_minutes: int = Field(10, ge=0, le=60)
    off_weekdays: list[int] = []
    off_dates: list[date] = []
    busy: list[Busy] = []


def _slots(day: date, s: Settings) -> list[tuple[datetime, datetime]]:
    wake = datetime.combine(day, s.wake)
    sleep = datetime.combine(day, s.sleep)
    if sleep <= wake:
        sleep += timedelta(days=1)
    cursor = datetime.combine(day, s.study_start)
    if cursor < wake:
        cursor += timedelta(days=1)
    busy = [(datetime.combine(d, b.start), datetime.combine(d, b.end))
            for d in (day, day + timedelta(days=1)) for b in s.busy if b.weekday == d.weekday()]
    length = timedelta(minutes=s.block_minutes)
    remaining, slots = s.daily_hours * 60, []
    # Why whole blocks only: a 10-minute leftover is not useful study time.
    while remaining >= s.block_minutes and cursor + length <= sleep:
        clash = [end for start, end in busy if cursor < end and cursor + length > start]
        if clash:
            cursor = max(clash)
            continue
        slots.append((cursor, cursor + length))
        remaining -= s.block_minutes
        cursor += length + timedelta(minutes=s.break_minutes)
    return slots


def schedule(ranked: list[dict], s: Settings) -> list[dict]:
    """Share blocks in proportion to priority, interleaving topics."""
    total = sum(t["priority"] for t in ranked)
    if total <= 0:
        return []
    credit = {t["topic"]: 0.0 for t in ranked}
    blocks = []
    for offset in range(s.days):
        day = s.start_date + timedelta(days=offset)
        if day.weekday() in s.off_weekdays or day in s.off_dates:
            continue
        for start, end in _slots(day, s):
            # Weighted round robin: spreads topics out instead of cramming one.
            for t in ranked:
                credit[t["topic"]] += t["priority"]
            topic = max(credit, key=credit.get)
            credit[topic] -= total
            blocks.append({"id": len(blocks) + 1, "study_day": day.isoformat(),
                           "start": start.isoformat(timespec="minutes"),
                           "end": end.isoformat(timespec="minutes"),
                           "topic": topic, "completed": False})
    return blocks

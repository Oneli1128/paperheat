from datetime import date, time

from app.scheduler import Busy, Settings, schedule
from app.scoring import priorities

ROWS = [{"topic": "A", "trend_weight": 0.5}, {"topic": "B", "trend_weight": 0.5}]
MONDAY = date(2026, 12, 28)


def test_weaker_topic_ranks_first():
    assert priorities(ROWS, {"A": 90, "B": 20})[0]["topic"] == "B"


def test_blocks_cross_midnight():
    blocks = schedule(priorities(ROWS, {}), Settings(start_date=MONDAY, days=1, daily_hours=5))
    assert len(blocks) == 6
    assert blocks[-1]["start"].startswith("2026-12-29T02:00")


def test_off_days_and_busy_times_are_respected():
    s = Settings(start_date=MONDAY, days=2, daily_hours=1, off_weekdays=[1],
                 busy=[Busy(weekday=0, start=time(21), end=time(22))])
    blocks = schedule(priorities(ROWS, {}), s)
    assert [b["start"] for b in blocks] == ["2026-12-28T22:00"]

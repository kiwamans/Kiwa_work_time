from datetime import date
from workday import WorkDay
from calculations import date_range
from calculations import sunday_rule

print(date_range(date(2026, 11, 25), date(2026, 11, 25)))

days = {}


def add_time(days, work_date, minutes):
    if work_date not in days:
        days[work_date] = WorkDay(work_date, minutes)
    else:
        days[work_date].minutes += minutes

add_time(days, date(2026, 11, 22), 300)

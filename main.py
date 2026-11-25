from datetime import date
from workday import WorkDay

days = {}


def add_time(days, work_date, minutes):
    if work_date not in days:
        days[work_date] = WorkDay(work_date, minutes)
    else:
        days[work_date].minutes += minutes


add_time(days, date.today(), 15)
add_time(days, date.today(), 45)
print(days[date.today()].format_time())

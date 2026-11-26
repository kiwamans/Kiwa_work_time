from datetime import date
from workday import WorkDay
from calculations import sum_and_avg_per_day_by_period



def add_time(days, work_date, minutes):
    if work_date not in days:
        days[work_date] = WorkDay(work_date, minutes)
    else:
        days[work_date].minutes += minutes

days = {}
add_time(days, date(2026, 11, 22), 300)
add_time(days, date(2026, 11, 23), 10)
add_time(days, date(2026, 11, 24), 15)

total, average = sum_and_avg_per_day_by_period(days, date(2026, 11, 22), date(2026, 11, 25))
print(total)
print(average)
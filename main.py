from datetime import date
from workday import WorkDay
from calculations import sum_and_avg_per_day_by_period
from calculations import get_monday
from calculations import weekly_stats
from calculations import minutes_to_text



def add_time(days, work_date, minutes):
    if work_date not in days:
        days[work_date] = WorkDay(work_date, minutes)
    else:
        days[work_date].minutes += minutes

days = {}
add_time(days, date(2026, 11, 22), 300)
add_time(days, date(2026, 11, 23), 10)
add_time(days, date(2026, 11, 24), 15)

# total, average = sum_and_avg_per_day_by_period(days, date(2026, 11, 22), date(2026, 11, 25))
# print(total)
# print(average)
#
# print(get_monday(date(2026, 11, 22)))

for date, summ, avg in weekly_stats(days):
    print(f'Неделя с {date.strftime("%d.%m.%y")}: всего: {minutes_to_text(summ)}, среднее: {minutes_to_text(avg)}')

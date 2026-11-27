from datetime import date
from workday import WorkDay
from calculations import weekly_stats, sunday_rule
from calculations import minutes_to_text
from calculations import date_range
from workday import TITLE_OF_DAY
from storage import save_data


def add_time(days, work_date, minutes):
    if work_date not in days:
        days[work_date] = WorkDay(work_date, minutes)
    else:
        days[work_date].minutes += minutes


days = {}
add_time(days, date(2026, 11, 22), 300)
add_time(days, date(2026, 11, 23), 10)
add_time(days, date(2026, 11, 24), 15)



for start_date, summ, avg, end_date in weekly_stats(days):
    for day in date_range(start_date, end_date):
        if sunday_rule(day, days):
            if day in days:
                minutes = days[day].minutes
            else:
                minutes = 0
            print(TITLE_OF_DAY[day.weekday()], day.strftime("%d.%m.%y"),minutes_to_text(minutes))
    print(f'Неделя с {start_date.strftime("%d.%m.%y")} по {end_date.strftime("%d.%m.%y")} : всего: {minutes_to_text(summ)}, среднее: {minutes_to_text(avg)}')

save_data(days, 'work_days.json')
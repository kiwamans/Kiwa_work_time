from datetime import date
from workday import WorkDay, TITLE_OF_DAY
from calculations import weekly_stats, sunday_rule, minutes_to_text, date_range, to_minutes
from storage import save_data, load_data


def add_time(days, work_date, minutes):
    if work_date not in days:
        days[work_date] = WorkDay(work_date, minutes)
    else:
        days[work_date].minutes += minutes


def set_time(days, work_date, minutes):
    days[work_date] = WorkDay(work_date, minutes)


days = load_data("work_days.json")

# for start_date, summ, avg, end_date in weekly_stats(days):
#     for day in date_range(start_date, end_date):
#         if sunday_rule(day, days):
#             if day in days:
#                 minutes = days[day].minutes
#             else:
#                 minutes = 0
#             print(TITLE_OF_DAY[day.weekday()], day.strftime("%d.%m.%y"), minutes_to_text(minutes))
#     print(
#         f'Неделя с {start_date.strftime("%d.%m.%y")} по {end_date.strftime("%d.%m.%y")} : всего: {minutes_to_text(summ)}, среднее: {minutes_to_text(avg)}')
#

try:
    to_minutes('0', '150')
except ValueError:
    print('Неверный ввод')

from collections import defaultdict
from datetime import timedelta


def date_range(start, end):
    result = []
    current_date = start
    while current_date <= end:
        result.append(current_date)
        current_date += timedelta(days=1)
    return result


# Правило для воскресенья - чтобы впоследствии при расчётах его не учитывать, если оно было не рабочим
# Для проверяемой даты возваращает FALSE, если в воскресенье не было работы (minutes = 0)
def sunday_rule(work_date, days):
    if work_date.weekday() != 6:
        return True
    else:
        if work_date in days and days[work_date].minutes != 0:
            return True
        else:
            return False


# Считает cумму и среднее время работы за указанный период, учитывая правило Воскресенья
def sum_and_avg_per_day_by_period(days, start_period, end_period):
    total_minutes = 0
    total_counted_days = 0
    date_range_list = date_range(start_period, end_period)
    for day in date_range_list:
        if sunday_rule(day, days):
            total_counted_days += 1
            if day in days:
                total_minutes += days[day].minutes
    if total_counted_days == 0:
        return total_minutes, None
    else:
        avg_per_day = total_minutes / total_counted_days
        return total_minutes, avg_per_day

from datetime import timedelta
from datetime import date
from workday import WorkDay


# Создаёт список со ВСЕМИ датама в указанном диапазоне, независимо от введённых данных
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


# Получаем понедельник
def get_monday(day):
    return day - timedelta(days=day.weekday())


# Создаём список со статистикой на каждую неделю
def weekly_stats(days):
    if not days:
        return []
    week_start = get_monday(min(days))
    today = date.today()
    result = []
    while week_start <= today:
        week_end = min(today, week_start + timedelta(days=6))
        total, average = sum_and_avg_per_day_by_period(days, week_start, week_end)
        result.append((week_start, total, average, week_end))
        week_start += timedelta(weeks=1)
    return result


# Функция переводит поданные ей минуты в формат "12 ч 12 мин"
def minutes_to_text(minutes):
    if minutes is None:
        return "-"
    else:
        minutes = round(minutes)
        hours, rest = divmod(minutes, 60)
        return f'{hours} ч {rest} мин'


def to_minutes(hours_text, minutes_text):
    hours = 0
    minutes = 0
    if hours_text.strip() != "":
        hours = int(hours_text)
    if minutes_text.strip() != "":
        minutes = int(minutes_text)
    if hours < 0 or minutes < 0:
        raise ValueError("Время не может быть отрицательным")
    return hours * 60 + minutes


def add_time(days, work_date, minutes):
    if work_date not in days:
        days[work_date] = WorkDay(work_date, minutes)
    else:
        days[work_date].minutes += minutes


def set_time(days, work_date, minutes):
    days[work_date] = WorkDay(work_date, minutes)

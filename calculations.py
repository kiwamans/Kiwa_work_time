from datetime import timedelta

def date_range(start, end):
    result = []
    current_date = start
    while current_date <= end:
        result.append(current_date)
        current_date += timedelta(days=1)
    return result

def sunday_rule(work_date, days):
    if work_date.weekday() != 6:
        return True
    else:
        if work_date in days and days[work_date].minutes != 0:
            return True
        else:
            return False

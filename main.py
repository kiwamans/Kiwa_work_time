from datetime import date
from workday import WorkDay

day = WorkDay(date.today(), -5)
print(day.format_time())


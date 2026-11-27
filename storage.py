import json
import os
from datetime import date
from workday import WorkDay

def save_data(days, filename):
    data = []
    for day in days.values():
        data.append({'date': day.work_date.isoformat(), 'minutes': day.minutes})
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f)


def load_data(filename):
    if not os.path.exists(filename):
        return {}
    with open(filename, "r", encoding="utf-8") as f:
        loaded = json.load(f)
    days = {}
    for card in loaded:
        work_date = date.fromisoformat(card["date"])
        days[work_date] = WorkDay(work_date, card["minutes"])
    return days



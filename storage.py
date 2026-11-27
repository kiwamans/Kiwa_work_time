import json

import workday


def save_data(days, filename):
    data = []
    for day in days.values():
        data.append({'date': day.work_date.isoformat(), 'minutes': day.minutes})
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f)
    # with open("filename.json", "r", encoding="utf-8") as f:

#
# data = [{"name": "Аня", "score": 5}, {"name": "Борис", "score": 7}]
#
# with open("example.json", "w", encoding="utf-8") as f:
#     json.dump(data, f)
#
# with open("example.json", "r", encoding="utf-8") as f:
#     loaded = json.load(f)
#
# print(loaded[1]["name"])   # Аня

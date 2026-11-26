class WorkDay:
    def __init__(self, work_date, minutes):
        if minutes < 0:
            raise ValueError("Время работы должно быть положительным или 0")
        self.work_date = work_date
        self.minutes = minutes

    def format_time(self):
        hours, rest = divmod(self.minutes, 60)
        return f'{hours} ч {rest} мин'


TITLE_OF_DAY = ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс")

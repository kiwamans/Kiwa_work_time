"""Окно программы учёта рабочего времени (wxPython).

Расчёты лежат в calculations.py, работа с файлами в storage.py.
Здесь только то, что видит и нажимает пользователь.
"""
import os
import sys
from datetime import date

import wx
import wx.adv
import wx.dataview

from calculations import (add_time, set_time, to_minutes, weekly_stats,
                          date_range, sunday_rule, minutes_to_text,
                          sum_and_avg_per_day_by_period)
from storage import (load_data, save_data,
                     load_period_start, save_period_start)
from workday import TITLE_OF_DAY

def app_folder():
    """Папка с данными: рядом с собранным .exe или рядом с gui.py."""
    if getattr(sys, "frozen", False):          # запущена собранная версия
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


FILENAME = os.path.join(app_folder(), "work_days.json")
SETTINGS_FILENAME = os.path.join(app_folder(), "settings.json")

# Цвета (R, G, B). Меняй здесь.
BG_COLOR = (244, 245, 247)
CARD_COLOR = (255, 255, 255)
ERROR_COLOR = (196, 40, 40)


def to_python_date(wx_date):
    """wx.DateTime -> обычная date. Месяцы в wx считаются с нуля."""
    return date(wx_date.GetYear(), wx_date.GetMonth() + 1, wx_date.GetDay())


def to_wx_date(py_date):
    """Обычная date -> wx.DateTime."""
    return wx.DateTime(py_date.day, py_date.month - 1, py_date.year)


class MainFrame(wx.Frame):
    def __init__(self, days):
        super().__init__(None, title="Учёт рабочего времени", size=(900, 700))
        self.days = days
        self.SetMinSize((820, 520))

        # Начало периода: из файла настроек, а если там пусто,
        # то самая ранняя запись (или сегодня, если записей нет).
        self.period_start = (load_period_start(SETTINGS_FILENAME)
                             or (min(days) if days else date.today()))

        self.panel = wx.Panel(self)
        self.panel.SetBackgroundColour(wx.Colour(*BG_COLOR))

        title = wx.StaticText(self.panel, label="Рабочие часы")
        font = title.GetFont()
        font.SetPointSize(font.GetPointSize() + 8)
        font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(font)

        self.card = self.build_input_card()
        self.period_card = self.build_period_card()
        self.tree = self.build_table()

        top = wx.BoxSizer(wx.HORIZONTAL)
        top.Add(self.card, 1, wx.EXPAND | wx.RIGHT, 20)
        top.Add(self.period_card, 0, wx.EXPAND)

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(title, 0, wx.LEFT | wx.TOP | wx.RIGHT, 20)
        sizer.Add(top, 0, wx.EXPAND | wx.ALL, 20)
        sizer.Add(self.tree, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 20)
        self.panel.SetSizer(sizer)

        self.refresh()
        self.Centre()

    # ---------- построение окна ----------

    def build_input_card(self):
        card = wx.Panel(self.panel)
        card.SetBackgroundColour(wx.Colour(*CARD_COLOR))

        self.picker = wx.adv.DatePickerCtrl(
            card, dt=wx.DateTime.Today(),
            style=wx.adv.DP_DROPDOWN | wx.adv.DP_SHOWCENTURY)

        self.hours = wx.TextCtrl(card, size=(56, -1),
                                 style=wx.TE_CENTRE | wx.TE_PROCESS_ENTER)
        self.hours.SetMaxLength(2)
        self.minutes = wx.TextCtrl(card, size=(64, -1),
                                   style=wx.TE_CENTRE | wx.TE_PROCESS_ENTER)
        self.minutes.SetMaxLength(3)

        add_button = wx.Button(card, label="Добавить")
        add_button.SetToolTip("Прибавить это время к записи за выбранный день")
        set_button = wx.Button(card, label="Заменить")
        set_button.SetToolTip("Заменить запись за выбранный день этим значением")

        self.error = wx.StaticText(card, label=" ")
        self.error.SetForegroundColour(wx.Colour(*ERROR_COLOR))

        add_button.Bind(wx.EVT_BUTTON, self.on_add)
        set_button.Bind(wx.EVT_BUTTON, self.on_replace)
        self.hours.Bind(wx.EVT_TEXT_ENTER, self.on_add)
        self.minutes.Bind(wx.EVT_TEXT_ENTER, self.on_add)

        centered = wx.ALIGN_CENTER_VERTICAL

        date_row = wx.BoxSizer(wx.HORIZONTAL)
        date_row.Add(wx.StaticText(card, label="Дата"), 0, centered | wx.RIGHT, 10)
        date_row.Add(self.picker, 0)

        time_row = wx.BoxSizer(wx.HORIZONTAL)
        time_row.Add(self.hours, 0, centered)
        time_row.Add(wx.StaticText(card, label="ч"), 0, centered | wx.LEFT | wx.RIGHT, 6)
        time_row.Add(self.minutes, 0, centered | wx.LEFT, 12)
        time_row.Add(wx.StaticText(card, label="мин"), 0, centered | wx.LEFT | wx.RIGHT, 6)
        time_row.AddSpacer(20)
        time_row.Add(add_button, 0, centered | wx.RIGHT, 8)
        time_row.Add(set_button, 0, centered)

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(date_row, 0, wx.ALL, 14)
        sizer.Add(time_row, 0, wx.LEFT | wx.RIGHT, 14)
        sizer.Add(self.error, 0, wx.ALL, 14)
        card.SetSizer(sizer)
        return card

    def build_period_card(self):
        card = wx.Panel(self.panel)
        card.SetBackgroundColour(wx.Colour(*CARD_COLOR))
        card.SetMinSize((270, -1))

        heading = wx.StaticText(card, label="За период")
        font = heading.GetFont()
        font.SetWeight(wx.FONTWEIGHT_BOLD)
        heading.SetFont(font)

        # Начало периода выбирается и запоминается, конец всегда сегодня.
        self.period_picker = wx.adv.DatePickerCtrl(
            card, dt=to_wx_date(self.period_start),
            style=wx.adv.DP_DROPDOWN | wx.adv.DP_SHOWCENTURY)
        self.period_picker.Bind(wx.adv.EVT_DATE_CHANGED, self.on_period_changed)

        # Конец периода: по умолчанию «по сегодня», можно выбрать другую дату.
        self.end_picker = wx.adv.DatePickerCtrl(
            card, dt=wx.DateTime.Today(),
            style=wx.adv.DP_DROPDOWN | wx.adv.DP_SHOWCENTURY)
        self.end_picker.Enable(False)
        self.end_picker.Bind(wx.adv.EVT_DATE_CHANGED, self.on_end_changed)
        self.today_check = wx.CheckBox(card, label="по сегодня")
        self.today_check.SetValue(True)
        self.today_check.Bind(wx.EVT_CHECKBOX, self.on_today_toggled)

        self.period_note = wx.StaticText(card, label=" ")
        self.period_note.SetForegroundColour(wx.Colour(*ERROR_COLOR))

        self.period_avg = wx.StaticText(card, label="-")
        big = self.period_avg.GetFont()
        big.SetPointSize(big.GetPointSize() + 6)
        big.SetWeight(wx.FONTWEIGHT_BOLD)
        self.period_avg.SetFont(big)
        self.period_total = wx.StaticText(card, label="-")

        centered = wx.ALIGN_CENTER_VERTICAL
        grid = wx.FlexGridSizer(3, 2, 8, 10)
        grid.Add(wx.StaticText(card, label="С"), 0, centered)
        grid.Add(self.period_picker, 0)
        grid.Add(wx.StaticText(card, label="По"), 0, centered)
        grid.Add(self.end_picker, 0)
        grid.Add(wx.StaticText(card, label=""), 0)
        grid.Add(self.today_check, 0)

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(heading, 0, wx.ALL, 14)
        sizer.Add(grid, 0, wx.LEFT | wx.RIGHT, 14)
        sizer.Add(self.period_note, 0, wx.LEFT | wx.TOP, 14)
        sizer.Add(wx.StaticText(card, label="Среднее в день"), 0, wx.LEFT | wx.TOP, 14)
        sizer.Add(self.period_avg, 0, wx.LEFT, 14)
        sizer.Add(wx.StaticText(card, label="Всего"), 0, wx.LEFT | wx.TOP, 10)
        sizer.Add(self.period_total, 0, wx.LEFT | wx.BOTTOM, 14)
        card.SetSizer(sizer)
        return card

    def build_table(self):
        tree = wx.dataview.TreeListCtrl(self.panel, style=wx.dataview.TL_SINGLE)
        tree.AppendColumn("Неделя / день", width=260)
        tree.AppendColumn("Всего", width=130, align=wx.ALIGN_RIGHT)
        tree.AppendColumn("Среднее в день", width=150, align=wx.ALIGN_RIGHT)
        tree.Bind(wx.dataview.EVT_TREELIST_SELECTION_CHANGED, self.on_select)
        return tree

    # ---------- таблица и период ----------

    def refresh(self):
        """Перестраивает таблицу: сверху новые недели, внутри недели дни."""
        self.tree.DeleteAllItems()
        root = self.tree.GetRootItem()

        for start, total, avg, end in reversed(weekly_stats(self.days)):
            week_item = self.tree.AppendItem(root, f"{start:%d.%m} – {end:%d.%m.%Y}")
            self.tree.SetItemText(week_item, 1, minutes_to_text(total))
            self.tree.SetItemText(week_item, 2, minutes_to_text(avg))

            for day in date_range(start, end):
                if not sunday_rule(day, self.days):
                    continue
                minutes = self.days[day].minutes if day in self.days else 0
                child = self.tree.AppendItem(
                    week_item, f"{TITLE_OF_DAY[day.weekday()]} {day:%d.%m}")
                self.tree.SetItemText(child, 1, minutes_to_text(minutes))
                self.tree.SetItemData(child, day)

        newest = self.tree.GetFirstChild(root)
        if newest.IsOk():
            self.tree.Expand(newest)

        self.refresh_period()

    def refresh_period(self):
        """Пересчитывает блок «За период»: от сохранённого начала до конца периода."""
        end = self.period_end_date()
        total, avg = sum_and_avg_per_day_by_period(
            self.days, self.period_start, end)
        self.period_note.SetLabel(
            "Начало позже конца" if self.period_start > end else " ")
        self.period_avg.SetLabel(minutes_to_text(avg))
        self.period_total.SetLabel(minutes_to_text(total) if avg is not None else "-")
        self.period_card.Layout()

    def on_period_changed(self, event):
        self.period_start = to_python_date(self.period_picker.GetValue())
        save_period_start(self.period_start, SETTINGS_FILENAME)
        self.refresh_period()

    def period_end_date(self):
        """Конец периода: сегодня, пока стоит галочка, иначе выбранная дата."""
        if self.today_check.GetValue():
            return date.today()
        return to_python_date(self.end_picker.GetValue())

    def on_today_toggled(self, event):
        self.end_picker.Enable(not self.today_check.GetValue())
        self.refresh_period()

    def on_end_changed(self, event):
        self.refresh_period()

    def on_select(self, event):
        """Клик по дню в таблице подставляет эту дату в поле даты."""
        item = event.GetItem()
        if not item.IsOk():
            return
        day = self.tree.GetItemData(item)
        if isinstance(day, date):
            self.picker.SetValue(to_wx_date(day))

    # ---------- ввод ----------

    def show_error(self, text):
        self.error.SetLabel(text or " ")
        self.card.Layout()

    def read_input(self):
        """Возвращает (дата, минуты) или (None, None), если ввод неверный."""
        try:
            minutes = to_minutes(self.hours.GetValue(), self.minutes.GetValue())
        except ValueError:
            self.show_error("Неверный ввод")
            return None, None
        work_date = to_python_date(self.picker.GetValue())
        if work_date > date.today():
            self.show_error("Эта дата ещё не наступила")
            return None, None
        return work_date, minutes

    def on_add(self, event):
        work_date, minutes = self.read_input()
        if work_date is None:
            return
        if minutes == 0:
            self.show_error("Введите время")
            return
        add_time(self.days, work_date, minutes)
        self.after_change()

    def on_replace(self, event):
        work_date, minutes = self.read_input()
        if work_date is None:
            return
        set_time(self.days, work_date, minutes)
        self.after_change()

    def after_change(self):
        save_data(self.days, FILENAME)
        self.hours.SetValue("")
        self.minutes.SetValue("")
        self.show_error("")
        self.refresh()


def run():
    app = wx.App()
    frame = MainFrame(load_data(FILENAME))
    frame.Show()
    app.MainLoop()


if __name__ == "__main__":
    run()
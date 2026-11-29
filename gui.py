"""Kiwa Work Time — redesigned wxPython interface.
Business logic remains in calculations.py; JSON format remains unchanged.
"""
from __future__ import annotations

import calendar
import json
import os
import sys
from datetime import date, timedelta

import wx
import wx.adv
import wx.dataview as dv

from calculations import (
    add_time, set_time, to_minutes, weekly_stats, date_range, sunday_rule,
    minutes_to_text, sum_and_avg_per_day_by_period,
)
from storage import load_data, save_data
from workday import TITLE_OF_DAY


def app_folder():
    return os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))


APP_DIR = app_folder()
DATA_FILE = os.path.join(APP_DIR, "work_days.json")
SETTINGS_FILE = os.path.join(APP_DIR, "settings.json")
ASSET_DIR = os.path.join(getattr(sys, "_MEIPASS", APP_DIR), "assets")

THEMES = {
    "light": {
        "bg": "#EAF0FF", "card": "#FFFFFF", "card_alt": "#F5F8FF",
        "text": "#142653", "muted": "#52658E", "accent": "#1769E8",
        "accent_hover": "#0E57C8", "accent_soft": "#E2ECFF",
        "border": "#D5E0F6", "grid": "#E4EAF6", "table_head": "#244B91",
        "table_head_text": "#FFFFFF", "row_alt": "#F4F7FD", "success": "#18845B",
        "danger": "#C23D48", "orange": "#F3A23A",
    },
    "dark": {
        "bg": "#111A2B", "card": "#1C2A40", "card_alt": "#243650",
        "text": "#EDF3FF", "muted": "#B3C2DC", "accent": "#68A4FF",
        "accent_hover": "#8AB8FF", "accent_soft": "#2C4262",
        "border": "#344A68", "grid": "#34465F", "table_head": "#15243A",
        "table_head_text": "#EDF3FF", "row_alt": "#22334C", "success": "#65C9A0",
        "danger": "#FF858D", "orange": "#FFC36B",
    },
}


def read_settings():
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            value = json.load(f)
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def update_settings(**changes):
    """Merge settings instead of overwriting other existing preferences."""
    settings = read_settings()
    settings.update(changes)
    temp = SETTINGS_FILE + ".tmp"
    with open(temp, "w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False, indent=2)
    os.replace(temp, SETTINGS_FILE)


def pydate(value):
    return date(value.GetYear(), value.GetMonth() + 1, value.GetDay())


def wxdate(value):
    return wx.DateTime(value.day, value.month - 1, value.year)


def colour(hex_value):
    return wx.Colour(hex_value)


class RoundedCard(wx.Panel):
    """A softly rounded custom-painted card; child widgets sit above it."""
    def __init__(self, parent, frame, min_size=(-1, -1)):
        super().__init__(parent, style=wx.BORDER_NONE)
        self.frame = frame
        self.SetMinSize(min_size)
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        self.Bind(wx.EVT_PAINT, self.on_paint)

    def on_paint(self, event):
        dc = wx.AutoBufferedPaintDC(self)
        dc.SetBackground(wx.Brush(colour(self.frame.c["bg"])))
        dc.Clear()
        gc = wx.GraphicsContext.Create(dc)
        if gc:
            w, h = self.GetClientSize()
            gc.SetBrush(wx.Brush(colour(self.frame.c["card"])))
            gc.SetPen(wx.Pen(colour(self.frame.c["border"]), 1))
            gc.DrawRoundedRectangle(1, 1, max(0, w - 2), max(0, h - 2), 15)


class Banner(wx.Panel):
    def __init__(self, parent, frame):
        super().__init__(parent, size=(-1, 172), style=wx.BORDER_NONE)
        self.frame = frame
        self.SetMinSize((-1, 145))
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        path = os.path.join(ASSET_DIR, "header_banner.png")
        self.bitmap = wx.Bitmap(path) if os.path.exists(path) else wx.NullBitmap
        self.Bind(wx.EVT_PAINT, self.on_paint)

    def on_paint(self, event):
        dc = wx.AutoBufferedPaintDC(self)
        w, h = self.GetClientSize()
        dc.SetBackground(wx.Brush(colour(self.frame.c["bg"])))
        dc.Clear()
        if self.bitmap.IsOk():
            iw, ih = self.bitmap.GetSize()
            scale = max(w / iw, h / ih)
            nw, nh = int(iw * scale), int(ih * scale)
            img = self.bitmap.ConvertToImage().Scale(nw, nh, wx.IMAGE_QUALITY_HIGH)
            dc.DrawBitmap(wx.Bitmap(img), (w - nw) // 2, (h - nh) // 2, True)
        else:
            dc.SetBrush(wx.Brush(colour(self.frame.c["card_alt"])))
            dc.SetPen(wx.TRANSPARENT_PEN)
            dc.DrawRoundedRectangle(0, 0, w, h, 14)


class ActionButton(wx.Panel):
    """Custom-painted button so both themes look consistent on GTK and Windows."""
    def __init__(self, parent, frame, label, callback, primary=False, width=150):
        super().__init__(parent, size=(width, 43), style=wx.BORDER_NONE)
        self.frame, self.label, self.callback, self.primary = frame, label, callback, primary
        self.hover = False
        self.SetMinSize((width, 43))
        self.SetCursor(wx.Cursor(wx.CURSOR_HAND))
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        self.Bind(wx.EVT_PAINT, self.on_paint)
        self.Bind(wx.EVT_LEFT_UP, self.on_click)
        self.Bind(wx.EVT_ENTER_WINDOW, lambda e: self.set_hover(True))
        self.Bind(wx.EVT_LEAVE_WINDOW, lambda e: self.set_hover(False))

    def set_hover(self, value):
        self.hover = value
        self.Refresh()

    def on_click(self, event):
        self.callback(event)

    def on_paint(self, event):
        dc = wx.AutoBufferedPaintDC(self)
        c = self.frame.c
        dc.SetBackground(wx.Brush(colour(c["card"])))
        dc.Clear()
        gc = wx.GraphicsContext.Create(dc)
        w, h = self.GetClientSize()
        if self.primary:
            fill = c["accent_hover"] if self.hover else c["accent"]
            fg = "#FFFFFF" if self.frame.theme == "light" else "#101D32"
        else:
            fill = c["accent_soft"] if self.hover else c["card_alt"]
            fg = c["text"]
        gc.SetBrush(wx.Brush(colour(fill)))
        gc.SetPen(wx.Pen(colour(c["accent"] if self.primary else c["border"]), 1))
        gc.DrawRoundedRectangle(1, 1, w - 2, h - 2, 11)
        font = wx.Font(10, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD if self.primary else wx.FONTWEIGHT_NORMAL)
        gc.SetFont(font, colour(fg))
        tw, th = gc.GetTextExtent(self.label)
        gc.DrawText(self.label, (w - tw) / 2, (h - th) / 2)


class Chart(wx.Panel):
    def __init__(self, parent, frame):
        super().__init__(parent, style=wx.BORDER_NONE)
        self.frame = frame
        self.SetMinSize((290, 270))
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        self.Bind(wx.EVT_PAINT, self.on_paint)

    def on_paint(self, event):
        dc = wx.AutoBufferedPaintDC(self)
        c = self.frame.c
        dc.SetBackground(wx.Brush(colour(c["card"])))
        dc.Clear()
        gc = wx.GraphicsContext.Create(dc)
        if not gc:
            return
        w, h = self.GetClientSize()
        values, labels, caption = self.frame.chart_data()
        left, right, top, bottom = 45, max(55, w - 14), 22, max(65, h - 42)
        plot_h = bottom - top
        max_value = max(values, default=0)
        scale_max = max(1, int((max_value + 3) // 4) * 4)
        if max_value > scale_max:
            scale_max += 4
        axis_font = wx.Font(8, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL)
        gc.SetFont(axis_font, colour(c["muted"]))
        for i in range(5):
            val = scale_max * i / 4
            y = bottom - plot_h * i / 4
            gc.SetPen(wx.Pen(colour(c["grid"]), 1))
            gc.StrokeLine(left, y, right, y)
            gc.DrawText(f"{val:g} ч", 2, y - 8)
        if values:
            slot = (right - left) / len(values)
            bar_w = min(28, max(4, slot * .62))
            for i, value in enumerate(values):
                bh = plot_h * value / scale_max
                x = left + i * slot + (slot - bar_w) / 2
                y = bottom - bh
                if value > 0:
                    gc.SetBrush(wx.Brush(colour(c["accent"])))
                    gc.SetPen(wx.Pen(colour(c["accent"]), 1))
                    gc.DrawRoundedRectangle(x, y, bar_w, max(3, bh), 4)
                if labels[i]:
                    gc.SetFont(axis_font, colour(c["muted"]))
                    tw, _ = gc.GetTextExtent(labels[i])
                    gc.DrawText(labels[i], x + (bar_w - tw) / 2, bottom + 8)
        else:
            gc.SetFont(wx.Font(10, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL), colour(c["muted"]))
            gc.DrawText("Нет данных для графика", left + 8, top + plot_h / 2)
        gc.SetFont(wx.Font(8, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL), colour(c["muted"]))
        gc.DrawText(caption, left, 2)


class MainFrame(wx.Frame):
    def __init__(self, days):
        self.settings = read_settings()
        saved_size = self.settings.get("window_size", [1220, 790])
        try:
            initial_size = (max(900, int(saved_size[0])), max(650, int(saved_size[1])))
        except (TypeError, ValueError, IndexError):
            initial_size = (1220, 790)
        super().__init__(None, title="Учёт рабочего времени", size=initial_size)
        self.days = days
        self.SetMinSize((900, 650))
        self.Bind(wx.EVT_CLOSE, self.on_close)
        icon_path = os.path.join(ASSET_DIR, "app.ico")
        if os.path.exists(icon_path):
            try:
                self.SetIcon(wx.Icon(icon_path, wx.BITMAP_TYPE_ICO))
            except Exception:
                pass

        self.theme = self.settings.get("theme", "light")
        if self.theme not in THEMES:
            self.theme = "light"
        self.c = THEMES[self.theme]
        try:
            self.period_start = date.fromisoformat(self.settings.get("start_date", ""))
        except (TypeError, ValueError):
            self.period_start = min(days) if days else date.today()
        if not self.settings.get("start_date"):
            self.period_start = min(days) if days else date.today()

        self.chart_mode = self.settings.get("chart_mode", "Неделя")
        if self.chart_mode not in ("Неделя", "Месяц", "Год"):
            self.chart_mode = "Неделя"
        try:
            self.chart_anchor = date.fromisoformat(self.settings.get("chart_anchor", date.today().isoformat()))
        except (TypeError, ValueError):
            self.chart_anchor = date.today()
        self.root = wx.Panel(self)
        self.root.SetBackgroundColour(colour(self.c["bg"]))
        self.banner = Banner(self.root, self)
        self.input_card = self.build_input_card()
        self.period_card = self.build_period_card()
        self.table_card, self.tree = self.build_table_card()
        self.chart_card, self.chart = self.build_chart_card()
        self.footer = self.build_footer()

        top = wx.BoxSizer(wx.HORIZONTAL)
        top.Add(self.input_card, 1, wx.EXPAND | wx.RIGHT, 14)
        top.Add(self.period_card, 0, wx.EXPAND)
        lower = wx.BoxSizer(wx.HORIZONTAL)
        lower.Add(self.table_card, 2, wx.EXPAND | wx.RIGHT, 12)
        lower.Add(self.chart_card, 1, wx.EXPAND)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(self.banner, 0, wx.EXPAND | wx.ALL, 12)
        layout.Add(top, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        layout.Add(lower, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        layout.Add(self.footer, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        self.root.SetSizer(layout)

        self.apply_theme()
        self.refresh_all()
        self.Centre()

    def text(self, parent, label, size=10, bold=False, muted=False):
        item = wx.StaticText(parent, label=label)
        font = item.GetFont()
        font.SetPointSize(size)
        font.SetWeight(wx.FONTWEIGHT_BOLD if bold else wx.FONTWEIGHT_NORMAL)
        item.SetFont(font)
        item.SetForegroundColour(colour(self.c["muted"] if muted else self.c["text"]))
        return item

    def heading(self, parent, label):
        return self.text(parent, label, 14, True)

    def build_input_card(self):
        p = RoundedCard(self.root, self, (500, 220))
        s = wx.BoxSizer(wx.VERTICAL)
        s.Add(self.heading(p, "Внести рабочее время"), 0, wx.ALL, 18)
        self.date_picker = wx.adv.DatePickerCtrl(p, dt=wx.DateTime.Today(), style=wx.adv.DP_DROPDOWN | wx.adv.DP_SHOWCENTURY)
        date_row = wx.BoxSizer(wx.HORIZONTAL)
        date_row.Add(self.text(p, "Дата", 10, True), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 14)
        date_row.Add(self.date_picker, 0, wx.ALIGN_CENTER_VERTICAL)
        s.Add(date_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 18)

        self.hours = wx.SpinCtrl(p, min=0, max=999, initial=0, size=(86, 38))
        self.minutes = wx.SpinCtrl(p, min=0, max=59, initial=0, size=(86, 38))
        time_row = wx.BoxSizer(wx.HORIZONTAL)
        time_row.Add(self.text(p, "Время", 10, True), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 12)
        time_row.Add(self.hours, 0, wx.ALIGN_CENTER_VERTICAL)
        time_row.Add(self.text(p, "ч", 11, True), 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT | wx.RIGHT, 8)
        time_row.Add(self.minutes, 0, wx.ALIGN_CENTER_VERTICAL)
        time_row.Add(self.text(p, "мин", 11, True), 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 8)
        time_row.AddSpacer(12)
        self.add_btn = ActionButton(p, self, "Добавить", self.on_add, True, 138)
        self.replace_btn = ActionButton(p, self, "Заменить", self.on_replace, False, 132)
        time_row.Add(self.add_btn, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        time_row.Add(self.replace_btn, 0, wx.ALIGN_CENTER_VERTICAL)
        s.Add(time_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 18)
        self.input_error = self.text(p, "", 9, False, True)
        s.Add(self.input_error, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 18)
        p.SetSizer(s)
        return p

    def build_period_card(self):
        p = RoundedCard(self.root, self, (350, 260))
        s = wx.BoxSizer(wx.VERTICAL)
        s.Add(self.heading(p, "За период"), 0, wx.ALL, 16)
        self.start_picker = wx.adv.DatePickerCtrl(p, dt=wxdate(self.period_start), style=wx.adv.DP_DROPDOWN | wx.adv.DP_SHOWCENTURY)
        self.end_picker = wx.adv.DatePickerCtrl(p, dt=wx.DateTime.Today(), style=wx.adv.DP_DROPDOWN | wx.adv.DP_SHOWCENTURY)
        self.end_picker.Enable(False)
        self.today_check = wx.CheckBox(p, label="по сегодня")
        self.today_check.SetValue(True)
        grid = wx.FlexGridSizer(3, 2, 8, 10)
        grid.Add(self.text(p, "С", 10, True), 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.start_picker)
        grid.Add(self.text(p, "По", 10, True), 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.end_picker)
        grid.Add((1, 1))
        grid.Add(self.today_check, 0, wx.ALIGN_CENTER_VERTICAL)
        s.Add(grid, 0, wx.LEFT | wx.RIGHT, 16)
        s.Add(wx.StaticLine(p), 0, wx.EXPAND | wx.TOP | wx.BOTTOM, 12)

        stats = wx.BoxSizer(wx.VERTICAL)
        stats.Add(self.text(p, "Среднее в день", 9, False, True), 0)
        self.avg_value = self.text(p, "—", 18, True)
        stats.Add(self.avg_value, 0, wx.TOP, 4)
        s.Add(stats, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 16)
        self.period_error = self.text(p, "", 9, False, True)
        s.Add(self.period_error, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        p.SetSizer(s)
        self.start_picker.Bind(wx.adv.EVT_DATE_CHANGED, self.on_period_changed)
        self.end_picker.Bind(wx.adv.EVT_DATE_CHANGED, self.on_period_changed)
        self.today_check.Bind(wx.EVT_CHECKBOX, self.on_today_toggled)
        return p

    def build_table_card(self):
        p = RoundedCard(self.root, self)
        s = wx.BoxSizer(wx.VERTICAL)
        s.Add(self.heading(p, "Неделя / день"), 0, wx.ALL, 14)
        tree = dv.TreeListCtrl(p, style=dv.TL_SINGLE)
        tree.AppendColumn("Неделя / день", width=205)
        tree.AppendColumn("Всего", width=95, align=wx.ALIGN_RIGHT)
        tree.AppendColumn("Среднее", width=105, align=wx.ALIGN_RIGHT)
        tree.Bind(dv.EVT_TREELIST_SELECTION_CHANGED, self.on_select)
        s.Add(tree, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        p.SetSizer(s)
        return p, tree

    def build_chart_card(self):
        p = RoundedCard(self.root, self, (285, 340))
        s = wx.BoxSizer(wx.VERTICAL)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(self.heading(p, "Активность"), 1, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 12)
        self.chart_prev = ActionButton(p, self, "‹", self.on_chart_previous, False, 32)
        self.chart_next = ActionButton(p, self, "›", self.on_chart_next, False, 32)
        row.Add(self.chart_prev, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
        self.chart_choice = wx.Choice(p, choices=["Неделя", "Месяц", "Год"])
        self.chart_choice.SetStringSelection(self.chart_mode)
        row.Add(self.chart_choice, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
        row.Add(self.chart_next, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 12)
        s.Add(row, 0, wx.EXPAND)
        self.chart_period_label = self.text(p, "", 9, False, True)
        s.Add(self.chart_period_label, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        chart = Chart(p, self)
        s.Add(chart, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        p.SetSizer(s)
        self.chart_choice.Bind(wx.EVT_CHOICE, self.on_chart_mode_changed)
        return p, chart

    def build_footer(self):
        p = wx.Panel(self.root, style=wx.BORDER_NONE)
        p.SetBackgroundColour(colour(self.c["bg"]))
        s = wx.BoxSizer(wx.HORIZONTAL)
        self.theme_button = wx.Button(p, label="Тёмная тема", size=(145, 36))
        self.theme_button.Bind(wx.EVT_BUTTON, self.toggle_theme)
        s.Add(self.theme_button, 0, wx.ALL, 4)
        s.AddStretchSpacer()
        self.footer_note = self.text(p, "", 9, False, True)
        s.Add(self.footer_note, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        p.SetSizer(s)
        return p

    def apply_theme(self):
        self.c = THEMES[self.theme]
        self.root.SetBackgroundColour(colour(self.c["bg"]))
        self.footer.SetBackgroundColour(colour(self.c["bg"]))

        def visit(widget):
            try:
                if isinstance(widget, RoundedCard):
                    widget.Refresh()
                elif isinstance(widget, wx.Panel):
                    widget.SetBackgroundColour(colour(self.c["card"]))
                if isinstance(widget, wx.StaticText):
                    # Preserve muted labels by remembering their role in the widget name.
                    old = widget.GetForegroundColour()
                    muted = old == colour(THEMES["light"]["muted"]) or old == colour(THEMES["dark"]["muted"])
                    widget.SetForegroundColour(colour(self.c["muted"] if muted else self.c["text"]))
                elif isinstance(widget, (wx.SpinCtrl, wx.TextCtrl, wx.Choice, wx.ComboBox)):
                    widget.SetBackgroundColour(colour(self.c["card_alt"]))
                    widget.SetForegroundColour(colour(self.c["text"]))
                elif isinstance(widget, wx.CheckBox):
                    widget.SetBackgroundColour(colour(self.c["card"]))
                    widget.SetForegroundColour(colour(self.c["text"]))
                elif isinstance(widget, wx.adv.DatePickerCtrl):
                    widget.SetBackgroundColour(colour(self.c["card_alt"]))
                    widget.SetForegroundColour(colour(self.c["text"]))
                elif isinstance(widget, dv.TreeListCtrl):
                    widget.SetBackgroundColour(colour(self.c["card"]))
                    widget.SetForegroundColour(colour(self.c["text"]))
                elif isinstance(widget, wx.Button):
                    widget.SetBackgroundColour(colour(self.c["accent_soft"]))
                    widget.SetForegroundColour(colour(self.c["text"]))
                for child in widget.GetChildren():
                    visit(child)
            except (RuntimeError, AttributeError):
                pass

        visit(self.root)
        self.theme_button.SetLabel("Светлая тема" if self.theme == "dark" else "Тёмная тема")
        self.root.Layout()
        self.root.Refresh()
        self.chart.Refresh()
        self.chart_prev.Refresh(); self.chart_next.Refresh()
        for card in (self.input_card, self.period_card, self.table_card, self.chart_card):
            card.Refresh()
        self.Refresh()

    def toggle_theme(self, event):
        self.theme = "dark" if self.theme == "light" else "light"
        update_settings(theme=self.theme)
        self.apply_theme()

    def period_end(self):
        return date.today() if self.today_check.GetValue() else pydate(self.end_picker.GetValue())

    def refresh_period(self):
        start, end = pydate(self.start_picker.GetValue()), self.period_end()
        if start > end:
            self.avg_value.SetLabel("—")
            self.period_error.SetLabel("Начало периода позже окончания")
        else:
            _total, average = sum_and_avg_per_day_by_period(self.days, start, end)
            self.avg_value.SetLabel(minutes_to_text(average) if average is not None else "—")
            self.period_error.SetLabel("")
        self.period_card.Layout()
        self.chart.Refresh()

    def refresh_table(self):
        self.tree.DeleteAllItems()
        root = self.tree.GetRootItem()
        for start, total, average, end in reversed(weekly_stats(self.days)):
            week = self.tree.AppendItem(root, f"{start:%d.%m} – {end:%d.%m.%Y}")
            self.tree.SetItemText(week, 1, minutes_to_text(total))
            self.tree.SetItemText(week, 2, minutes_to_text(average))
            for day in date_range(start, end):
                if sunday_rule(day, self.days):
                    minutes = self.days[day].minutes if day in self.days else 0
                    child = self.tree.AppendItem(week, f"{TITLE_OF_DAY[day.weekday()]} {day:%d.%m}")
                    self.tree.SetItemText(child, 1, minutes_to_text(minutes))
                    self.tree.SetItemData(child, day)
        first = self.tree.GetFirstChild(root)
        if first.IsOk():
            self.tree.Expand(first)

    def refresh_all(self):
        self.refresh_table()
        self.refresh_period()
        self.refresh_chart_controls()

    def chart_data(self):
        """Build chart data for the independently selected week/month/year."""
        anchor = self.chart_anchor
        mode = self.chart_choice.GetStringSelection() if hasattr(self, "chart_choice") else self.chart_mode
        if mode == "Неделя":
            start = anchor - timedelta(days=anchor.weekday())
            days = [start + timedelta(days=i) for i in range(7)]
            values = [self.days[d].minutes / 60 if d in self.days else 0 for d in days]
            labels = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
            caption = f"{start:%d.%m.%Y} – {(start + timedelta(days=6)):%d.%m.%Y}"
            return values, labels, caption
        if mode == "Месяц":
            start = anchor.replace(day=1)
            count = calendar.monthrange(anchor.year, anchor.month)[1]
            days = [start + timedelta(days=i) for i in range(count)]
            values = [self.days[d].minutes / 60 if d in self.days else 0 for d in days]
            labels = [str(d.day) if d.day == 1 or d.day % 5 == 0 or d == anchor else "" for d in days]
            month_names = ["", "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]
            return values, labels, f"{month_names[anchor.month]} {anchor.year}"
        values, labels = [], ["Янв", "Фев", "Мар", "Апр", "Май", "Июн", "Июл", "Авг", "Сен", "Окт", "Ноя", "Дек"]
        for month in range(1, 13):
            values.append(sum(item.minutes for day, item in self.days.items() if day.year == anchor.year and day.month == month) / 60)
        return values, labels, f"За {anchor.year} год"

    def on_chart_mode_changed(self, event):
        self.chart_mode = self.chart_choice.GetStringSelection()
        update_settings(chart_mode=self.chart_mode)
        self.refresh_chart_controls()

    def shift_chart_period(self, amount):
        mode = self.chart_mode
        if mode == "Неделя":
            self.chart_anchor += timedelta(weeks=amount)
        elif mode == "Месяц":
            month_index = self.chart_anchor.year * 12 + self.chart_anchor.month - 1 + amount
            year, month0 = divmod(month_index, 12)
            self.chart_anchor = date(year, month0 + 1, min(self.chart_anchor.day, calendar.monthrange(year, month0 + 1)[1]))
        else:
            try:
                self.chart_anchor = self.chart_anchor.replace(year=self.chart_anchor.year + amount)
            except ValueError:
                self.chart_anchor = self.chart_anchor.replace(year=self.chart_anchor.year + amount, day=28)
        update_settings(chart_anchor=self.chart_anchor.isoformat())
        self.refresh_chart_controls()

    def on_chart_previous(self, event):
        self.shift_chart_period(-1)

    def on_chart_next(self, event):
        self.shift_chart_period(1)

    def refresh_chart_controls(self):
        values, labels, caption = self.chart_data()
        self.chart_period_label.SetLabel(caption)
        if self.chart_mode == "Неделя":
            period_end = self.chart_anchor - timedelta(days=self.chart_anchor.weekday()) + timedelta(days=6)
        elif self.chart_mode == "Месяц":
            period_end = self.chart_anchor.replace(day=calendar.monthrange(self.chart_anchor.year, self.chart_anchor.month)[1])
        else:
            period_end = date(self.chart_anchor.year, 12, 31)
        self.chart_next.Enable(period_end < date.today())
        self.chart.Refresh()
        self.chart_card.Layout()


    def on_period_changed(self, event):
        start = pydate(self.start_picker.GetValue())
        update_settings(start_date=start.isoformat())
        self.refresh_period()

    def on_today_toggled(self, event):
        self.end_picker.Enable(not self.today_check.GetValue())
        self.refresh_period()

    def on_select(self, event):
        item = event.GetItem()
        if item.IsOk():
            selected = self.tree.GetItemData(item)
            if isinstance(selected, date):
                self.date_picker.SetValue(wxdate(selected))

    def read_input(self):
        try:
            minutes = to_minutes(str(self.hours.GetValue()), str(self.minutes.GetValue()))
        except ValueError:
            self.input_error.SetLabel("Проверьте введённое время")
            return None, None
        work_date = pydate(self.date_picker.GetValue())
        if work_date > date.today():
            self.input_error.SetLabel("Эта дата ещё не наступила")
            return None, None
        return work_date, minutes

    def on_add(self, event):
        work_date, minutes = self.read_input()
        if work_date is None:
            return
        if minutes <= 0:
            self.input_error.SetLabel("Введите время больше нуля")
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
        save_data(self.days, DATA_FILE)
        self.hours.SetValue(0)
        self.minutes.SetValue(0)
        self.input_error.SetLabel("")
        self.refresh_all()


    def on_close(self, event):
        try:
            w, h = self.GetSize()
            update_settings(window_size=[int(w), int(h)], chart_mode=self.chart_mode,
                            chart_anchor=self.chart_anchor.isoformat())
        finally:
            event.Skip()


def run():
    app = wx.App(False)
    frame = MainFrame(load_data(DATA_FILE))
    frame.Show()
    app.MainLoop()


if __name__ == "__main__":
    run()
"""Local monthly calendar with ISO week numbers."""

import calendar
from datetime import date

from popup import Gtk
from status_common import StatusPanel, button, label


class CalendarPanel(StatusPanel):
    def __init__(self, app, options):
        super().__init__(app, options, "Calendar", 342)
        self.today = date.today()
        self.month = self.today.replace(day=1)
        self.heading.append(button("Today", self.reset))
        navigation = Gtk.Box(spacing=4)
        previous = button("go-previous-symbolic", lambda: self.step(-1), icon=True)
        previous.set_tooltip_text("Previous month")
        following = button("go-next-symbolic", lambda: self.step(1), icon=True)
        following.set_tooltip_text("Next month")
        self.month_label = label("", "calendar-month", True)
        navigation.append(previous)
        navigation.append(self.month_label)
        navigation.append(following)
        self.body.append(navigation)
        self.grid = Gtk.Grid(column_homogeneous=True, column_spacing=2, row_spacing=3)
        self.body.append(self.grid)
        self.render()

    def reset(self):
        self.today = date.today()
        self.month = self.today.replace(day=1)
        self.render()

    def step(self, offset):
        index = self.month.year * 12 + self.month.month - 1 + offset
        year, month = divmod(index, 12)
        if 2 <= year <= 9998:
            self.month = date(year, month + 1, 1)
            self.render()

    def render(self):
        while child := self.grid.get_first_child():
            self.grid.remove(child)
        self.month_label.set_text(self.month.strftime("%B %Y"))
        for column, heading in enumerate(("Wk", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")):
            self.grid.attach(self.cell(heading, "calendar-header"), column, 0, 1, 1)
        weeks = calendar.Calendar(calendar.MONDAY).monthdatescalendar(self.month.year, self.month.month)
        for row, week in enumerate(weeks, 1):
            self.grid.attach(self.cell(str(week[0].isocalendar().week), "calendar-week"), 0, row, 1, 1)
            for column, day in enumerate(week, 1):
                style = "calendar-today" if day == self.today else (
                    "calendar-day" if day.month == self.month.month else "calendar-other")
                cell = self.cell(str(day.day), style)
                cell.set_tooltip_text(day.isoformat())
                self.grid.attach(cell, column, row, 1, 1)

    @staticmethod
    def cell(text, style):
        item = Gtk.Label(label=text, height_request=27)
        item.add_css_class(style)
        return item

"""Диалоги параметров для аналитических запросов и интервальных группировок."""

from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass
from typing import Callable, Sequence

import customtkinter as ctk

from app.config import GROUP_MODULE_TITLES
from app.services.analytics import AnalyticsService
from app.ui.widgets import center_window, show_error_dialog

COMPARISON_OPS: tuple[str, ...] = (">", ">=", "<", "<=", "=")


@dataclass(frozen=True)
class QueryDialogSpec:
    width: int
    height: int
    label1: str
    label2: str
    allow_mean: bool = False
    is_profitability_mode: bool = False
    parse_as_int: bool = False


QUERY_SPECS: dict[int, QueryDialogSpec] = {
    1: QueryDialogSpec(410, 170, "Среднегодовой удой", "Уровень среднегодового удоя", allow_mean=True),
    2: QueryDialogSpec(325, 170, "Поголовье молочного стада", "Количество голов", parse_as_int=True),
    3: QueryDialogSpec(395, 170, "Среднегодовой удой", "Уровень среднегодового удоя"),
    4: QueryDialogSpec(325, 170, "Поголовье молочного стада", "Количество голов", parse_as_int=True),
    5: QueryDialogSpec(312, 154, "Сельскохозяйственные организации", "Год", is_profitability_mode=True),
}


class QueryParamsDialog(ctk.CTkToplevel):
    """Единый диалог ввода параметров для любого из 5 готовых запросов вкладки «Отчеты»."""

    def __init__(
        self,
        parent,
        query_id: int,
        years: Sequence[str],
        on_submit: Callable[[int, str, float | str | None, int], None],
    ) -> None:
        super().__init__(parent)
        self.query_id = query_id
        self.spec = QUERY_SPECS[query_id]
        self.years = list(years)
        self.on_submit = on_submit

        self.title("Параметры запроса")
        self.resizable(False, False)
        center_window(self, self.spec.width, self.spec.height)
        self.transient(parent)
        self.grab_set()

        self._build_ui()

    def _build_ui(self) -> None:
        default_year = "2022" if "2022" in self.years else (self.years[0] if self.years else "2022")

        if self.spec.is_profitability_mode:
            ctk.CTkLabel(
                self, text=self.spec.label1, font=("Arial", 14), wraplength=155, anchor=tk.CENTER
            ).grid(row=0, column=0, columnspan=2, padx=(10, 0), pady=(15, 5))
            ctk.CTkLabel(
                self, text="Год", font=("Arial", 14), wraplength=110, anchor="s"
            ).grid(row=0, column=2, padx=(15, 10), pady=(15, 5))

            self.op_combo = ctk.CTkComboBox(
                self, width=150, values=["Рентабельные", "Нерентабельные"], state="readonly"
            )
            self.op_combo.grid(row=1, column=0, columnspan=2, padx=(20, 0), pady=(10, 0), sticky="s")
            self.op_combo.set("Рентабельные")

            self.year_combo = ctk.CTkComboBox(self, width=90, values=self.years, state="readonly")
            self.year_combo.grid(row=1, column=2, padx=(15, 15), pady=(10, 0), sticky="s")
            self.year_combo.set(default_year)

            ctk.CTkButton(self, width=85, text="Отмена", command=self.destroy).grid(
                row=2, column=1, padx=(10, 5), pady=(25, 10), sticky="e"
            )
            ctk.CTkButton(self, width=85, text="Применить", command=self._submit).grid(
                row=2, column=2, padx=(5, 15), pady=(25, 10), sticky="e"
            )
            return

        ctk.CTkLabel(
            self, text=self.spec.label1, font=("Arial", 14), wraplength=110, anchor="s"
        ).grid(row=0, column=0, padx=(20, 0), pady=(15, 5))
        ctk.CTkLabel(
            self, text=self.spec.label2, font=("Arial", 14), wraplength=110, anchor="s"
        ).grid(row=0, column=1, padx=(15, 0), pady=(15, 5))
        ctk.CTkLabel(
            self, text="Год", font=("Arial", 14), wraplength=110, anchor="s"
        ).grid(row=0, column=2, padx=(20, 15), pady=(15, 5))

        self.op_combo = ctk.CTkComboBox(self, width=65, values=list(COMPARISON_OPS), state="readonly")
        self.op_combo.grid(row=1, column=0, padx=(20, 0), pady=(10, 0), sticky="s")
        self.op_combo.set(">")

        if self.spec.allow_mean:
            self.value_widget: ctk.CTkComboBox | ctk.CTkEntry = ctk.CTkComboBox(
                self, values=["Среднее значение"]
            )
            self.value_widget.set("")
        else:
            self.value_widget = ctk.CTkEntry(self, width=70)
        self.value_widget.grid(row=1, column=1, padx=(15, 0), pady=(10, 0), sticky="s")

        self.year_combo = ctk.CTkComboBox(self, width=90, values=self.years, state="readonly")
        self.year_combo.grid(row=1, column=2, padx=(20, 15), pady=(10, 0), sticky="s")
        self.year_combo.set(default_year)

        ctk.CTkButton(self, width=85, text="Отмена", command=self.destroy).grid(
            row=2, column=1, padx=(15, 0), pady=(28, 10), sticky="e"
        )
        ctk.CTkButton(self, width=85, text="Применить", command=self._submit).grid(
            row=2, column=2, padx=(10, 15), pady=(28, 10), sticky="e"
        )

    def _submit(self) -> None:
        year = int(self.year_combo.get())
        if self.spec.is_profitability_mode:
            mode = "рентабельных" if self.op_combo.get() == "Рентабельные" else "нерентабельных"
            self.destroy()
            self.on_submit(self.query_id, mode, None, year)
            return

        raw_value = self.value_widget.get().strip()
        if not raw_value:
            show_error_dialog(self, "Заполнены не все поля")
            return

        threshold: float | str
        if self.spec.allow_mean and raw_value == "Среднее значение":
            threshold = "Среднее значение"
        else:
            try:
                num = float(raw_value.replace(",", "."))
                threshold = int(num) if self.spec.parse_as_int and num.is_integer() else num
            except ValueError:
                show_error_dialog(self, "Введено неверное значение")
                return

        op_symbol = self.op_combo.get()
        self.destroy()
        self.on_submit(self.query_id, op_symbol, threshold, year)


class GroupingParamsDialog(ctk.CTkToplevel):
    """Диалог выбора параметров интервальной группировки (год, число групп / Стерджес)."""

    def __init__(
        self,
        parent,
        analytics: AnalyticsService,
        years: Sequence[str],
        group_type: int,
        on_open_table: Callable[[str, list[str], int, tuple[list, ...]], None],
    ) -> None:
        super().__init__(parent)
        self.analytics = analytics
        self.years = list(years)
        self.group_type = group_type
        self.on_open_table = on_open_table

        self.title("Параметры группировки")
        self.resizable(False, False)
        self.transient(parent)
        center_window(self, 315, 160)
        self.grab_set()

        self._build_ui()

    def _build_ui(self) -> None:
        validate_cmd = self.register(lambda text: len(text) <= 2 and (text == "" or text.isdigit()))

        ctk.CTkLabel(self, text="Год", wraplength=100, font=("Arial", 14), anchor=tk.CENTER).grid(
            row=0, column=0, padx=(15, 0), pady=(15, 0), sticky="nsew"
        )
        self.year_combo = ctk.CTkComboBox(
            self, width=75, values=self.years, state="readonly", command=self._update_sturges
        )
        self.year_combo.grid(row=0, column=1, columnspan=2, padx=(15, 0), pady=(15, 0), sticky="w")
        if self.years:
            self.year_combo.set(self.years[0])

        ctk.CTkLabel(
            self, text="Количество групп", wraplength=100, font=("Arial", 14), anchor=tk.CENTER
        ).grid(row=1, column=0, padx=(15, 0), pady=(15, 0), sticky="w")

        self.groups_entry = ctk.CTkEntry(
            self, width=55, font=("Arial", 14), validate="key", validatecommand=(validate_cmd, "%P")
        )
        self.groups_entry.grid(row=1, column=1, padx=(15, 0), pady=(15, 0), sticky="w")

        self.sturges_cb = ctk.CTkCheckBox(
            self,
            text="По формуле\nСтерджеса",
            onvalue=1,
            offvalue=0,
            command=self._update_sturges,
            font=("Arial", 13),
        )
        self.sturges_cb.grid(row=1, column=2, padx=(15, 10), pady=(15, 0), sticky="w")

        ctk.CTkButton(self, width=85, text="Отмена", command=self.destroy).place(x=125, y=120)
        ctk.CTkButton(self, width=85, text="Применить", command=self._apply).place(x=218, y=120)

    def _update_sturges(self, _event=None) -> None:
        if self.sturges_cb.get():
            year = int(self.year_combo.get())
            groups = self.analytics.compute_sturges_groups(year)
            self.groups_entry.configure(state=tk.NORMAL)
            self.groups_entry.delete(0, tk.END)
            self.groups_entry.insert(0, str(groups))
            self.groups_entry.configure(state=tk.DISABLED)
        else:
            self.groups_entry.configure(state=tk.NORMAL)
            self.groups_entry.delete(0, tk.END)

    def _apply(self) -> None:
        raw = self.groups_entry.get().strip()
        if not raw or not raw.isdigit() or int(raw) <= 0:
            show_error_dialog(self, "Укажите корректное количество групп")
            return

        groups_count = int(raw)
        year = int(self.year_combo.get())
        try:
            interval = self.analytics.compute_grouping_interval(self.group_type, groups_count, year)
            column_names, values = self.analytics.build_grouping(interval, groups_count, self.group_type, year)
        except ValueError as exc:
            show_error_dialog(self, str(exc))
            return

        self.destroy()
        self.on_open_table(GROUP_MODULE_TITLES[self.group_type], column_names, year, values)

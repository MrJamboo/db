"""Окно просмотра таблицы в отдельном окне и диалог выбора типа диаграммы."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING, Any, Sequence

import customtkinter as ctk

from app.config import (
    COLORS,
    GROUP_MODULE_ROWS_1,
    GROUP_MODULE_ROWS_2,
    GROUP_MODULE_TITLES,
    VALUES_CB,
    VALUES_CB_CALCULATE,
)
from app.ui.graph_window import GraphWindow
from app.ui.widgets import (
    center_window,
    configure_treeview_columns,
    export_treeview_with_dialog,
    populate_treeview,
    show_side_card,
)

if TYPE_CHECKING:
    from app.ui.main_window import App


class ChooseDiagramDialog(ctk.CTkToplevel):
    """Диалог выбора типа диаграммы (столбчатая / круговая) для строки группировки."""

    def __init__(self, parent: TableWindow, column_names: Sequence[str], year: int) -> None:
        super().__init__(parent)
        self.title("Выберите тип диаграммы")
        self.resizable(False, False)
        self.transient(parent)
        center_window(self, 280, 140)

        self._table_window = parent
        self._column_names = list(column_names)
        self._year = year

        self.radio_var = tk.IntVar(value=1)
        ctk.CTkRadioButton(
            self, text="Столбчатая диаграмма", variable=self.radio_var, value=1
        ).grid(row=0, column=0, padx=(15, 0), pady=15, sticky="w")
        ctk.CTkRadioButton(
            self, text="Круговая диаграмма", variable=self.radio_var, value=2
        ).grid(row=1, column=0, padx=(15, 0), pady=(0, 15), sticky="w")

        ctk.CTkButton(
            self,
            text="Создать",
            anchor=tk.CENTER,
            font=("Arial", 14),
            width=80,
            command=self._create,
        ).place(x=190, y=100)

    def _create(self) -> None:
        diagram = self.radio_var.get()
        self._table_window.make_graph(self._column_names, diagram, self._year)
        self.after(100, self.destroy)


class TableWindow(ctk.CTkToplevel):
    """Отдельное окно просмотра таблицы БД, расчётного показателя или группировки."""

    def __init__(
        self,
        app: App,
        table_display: str,
        column_names: Sequence[str] | None = None,
        year: int | None = None,
        values: Sequence[Sequence[Any]] | None = None,
        registry_key: str | None = None,
    ) -> None:
        super().__init__(app)
        self.app = app
        self.db = app.db
        self.analytics = app.analytics
        self.table = table_display
        self.column_names: list[str] = list(column_names) if column_names else ["god", "id_organization"]
        self.year = year
        self.values = values
        self._registry_key = registry_key

        self.title(table_display)
        self.resizable(False, True)
        self.after(100, self.focus)
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        self._load_and_render()

    def on_closing(self) -> None:
        if self._registry_key:
            self.app.windows.unregister(self._registry_key)
        self.app.set_row_actions_state(enabled=False)
        self.destroy()

    def _resize_for_table(self, col_count: int, row_count: int, extra_width: int = 60, col_offset: int = 1) -> None:
        width = extra_width + max(1, col_count - col_offset) * 200
        height = row_count * 23 + 45 if row_count < 36 else 727
        self.geometry(f"{width}x{height}+400+100")

    def _load_and_render(self) -> None:
        if self.table in GROUP_MODULE_TITLES:
            row_count = len(GROUP_MODULE_ROWS_1 if self.table == GROUP_MODULE_TITLES[0] else GROUP_MODULE_ROWS_2)
            width = 265 + max(1, len(self.column_names) - 1) * 100
            self.geometry(f"{width}x{row_count * 40 + 48}+400+100")
            self.title(f"{self.table} ({self.year} г.)")
            self._build_tree(self.column_names, style="GTreeview.Treeview", grouping_mode=True)
            populate_treeview(self.tree, self.values or [])
            return

        if self.table in (VALUES_CB[4], VALUES_CB[5]):
            year_val = self.year if self.year is not None else self.app.get_selected_year()
            cols, rows = self.db.fetch_table_rows(
                self.table, columns=self.column_names, year=year_val, resolve_fk=True
            )
            self.column_names = cols
            self._build_tree(cols)
            self._resize_for_table(len(cols), len(rows))
            populate_treeview(self.tree, rows)
            self._check_anomalies(rows)
            return

        if self.table == VALUES_CB[3]:  # Организации
            year_val = self.year if self.year is not None else self.app.get_selected_year()
            cols, rows = self.db.fetch_table_rows(self.table, year=year_val, resolve_fk=True)
            self.column_names = cols
            self._build_tree(cols)
            self._resize_for_table(len(cols), len(rows), extra_width=99, col_offset=2)
            populate_treeview(self.tree, rows)
            return

        if self.table in VALUES_CB:
            cols, rows = self.db.fetch_table_rows(self.table, resolve_fk=True)
            self.column_names = cols
            self._build_tree(cols)
            self._resize_for_table(len(cols), len(rows))
            populate_treeview(self.tree, rows)
            return

        # Расчётный показатель
        year_val = self.year if self.year is not None else self.app.get_selected_year()
        cols, rows = self.analytics.calculate_metric(self.table, year_val, resolve_org_name=True)
        self.column_names = cols
        self._build_tree(cols)
        self._resize_for_table(len(cols), len(rows))
        populate_treeview(self.tree, rows)

    def _build_tree(
        self,
        column_names: Sequence[str],
        style: str = "Treeview",
        grouping_mode: bool = False,
    ) -> None:
        self.tree = ttk.Treeview(
            self, columns=list(column_names), height=60, show="headings", style=style
        )
        configure_treeview_columns(self.tree, column_names, grouping_mode=grouping_mode)

        ysb = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=ysb.set)
        self.tree.grid(row=1, column=0, columnspan=4, sticky=tk.W)
        ysb.grid(row=1, column=4, sticky=tk.N + tk.S)
        self.rowconfigure(1, weight=1)
        self.columnconfigure(3, weight=1)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        btn_style = dict(
            width=60,
            height=20,
            corner_radius=0,
            anchor=tk.W,
            fg_color="lightgrey",
            text_color="black",
            hover_color="#b0b0b0",
        )

        ctk.CTkButton(
            self,
            text="Экспорт",
            command=lambda: export_treeview_with_dialog(self, self.table.split("\n"), self.tree),
            **btn_style,
        ).grid(row=0, column=0, sticky="w")

        self.export_selection_btn = ctk.CTkButton(
            self,
            text="Экспорт выбранного",
            state=tk.DISABLED,
            text_color_disabled="#545454",
            command=lambda: export_treeview_with_dialog(
                self, self.table.split("\n"), self.tree, selection=self.tree.selection()
            ),
            **btn_style,
        )
        self.export_selection_btn.grid(row=0, column=1, sticky="w")

        self.graph_btn: ctk.CTkButton | None = None
        if self.table in GROUP_MODULE_TITLES:
            self.graph_btn = ctk.CTkButton(
                self,
                text="Создать график",
                state=tk.DISABLED,
                text_color_disabled="#545454",
                command=lambda: ChooseDiagramDialog(self, list(column_names), self.year or 2022),
                **btn_style,
            )
            self.graph_btn.grid(row=0, column=2, sticky="w")

    def _on_select(self, _event) -> None:
        self.export_selection_btn.configure(state=tk.NORMAL)
        if self.graph_btn is not None:
            self.graph_btn.configure(state=tk.NORMAL)

        item = self.tree.focus()
        row_values = self.tree.item(item, "values")
        editable = (
            self.app.segments_btn.get() == "Таблицы"
            and self.table not in VALUES_CB_CALCULATE
            and self.table not in GROUP_MODULE_TITLES
        )
        self.app.set_selected_row(self.table, row_values, editable=editable)

    def make_graph(self, column_names: Sequence[str], diagram_type: int, year: int) -> None:
        selection = self.tree.selection()
        if not selection:
            return
        x_categories = list(column_names)
        x_categories[0] = f"Показатели за {year} год"
        y_values = self.tree.item(selection[0])["values"]
        GraphWindow(self, x_categories, y_values, diagram_type, self.table)

    def _check_anomalies(self, rows: Sequence[Sequence[Any]]) -> None:
        report = self.analytics.detect_anomalies(rows, self.column_names, self.table)
        if report is None:
            return
        show_side_card(
            self,
            title="Внимание: аномалии в данных",
            icon="⚠️",
            accent_color=COLORS["warning"],
            message_lines=report.format_message().splitlines(),
            duration_ms=15000,
            width=450,
            top_offset=80,
            styled_lines=False,
        )

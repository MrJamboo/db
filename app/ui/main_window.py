"""Главное окно приложения (вкладки «Таблицы», «Отчеты», «О программе»)."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any, Sequence

import customtkinter as ctk
from PIL import Image

from app.config import (
    ABOUT_PROGRAM,
    BACKGROUND_IMAGE_PATH,
    COLORS,
    VALUES_CB,
    VALUES_CB_CALCULATE,
    get_column_display_name,
)
from app.database import Database
from app.services.analytics import AnalyticsService
from app.ui.correlation_window import CorrelationSetupDialog
from app.ui.crud_dialogs import AddDataDialog, EditDataDialog, confirm_and_delete_record
from app.ui.dashboard_window import DashboardWindow
from app.ui.import_dialogs import ImportDataDialog
from app.ui.report_dialogs import GroupingParamsDialog, QueryParamsDialog
from app.ui.simulation_window import SimulationWindow
from app.ui.table_window import TableWindow
from app.ui.widgets import (
    WindowRegistry,
    center_window,
    configure_treeview_columns,
    export_treeview_with_dialog,
    populate_treeview,
    show_error_dialog,
)

REPORT_QUERY_BUTTONS: tuple[tuple[int, str], ...] = (
    (
        1,
        "Количество сельскохозяйственных организаций региона,\n"
        "имеющих среднегодовой удой >/< n уровня",
    ),
    (
        2,
        "Количество сельскохозяйственных организаций региона,\n"
        "в которых поголовье молочного стада >/< n гол.\n"
        "на 100 га сельскохозяйственных угодий",
    ),
    (
        3,
        "Значение производственной себестоимости 1 ц молока\n"
        "при среднегодовых удоях >/< n кг/гол.",
    ),
    (
        4,
        "Значение среднегодового удоя в хозяйствах с поголовьем\n"
        ">/< n гол. на 100 га сельскохозяйственных угодий",
    ),
    (
        5,
        "Доля прибыльных/убыточных сельскохозяйственных\n"
        "организаций в регионе, производящих молоко",
    ),
)


class App(ctk.CTk):
    """Главное окно настольного приложения анализа данных молочного скотоводства."""

    def __init__(self, db: Database) -> None:
        super().__init__()
        self.db = db
        self.analytics = AnalyticsService(db)
        self.windows = WindowRegistry()
        self.available_years: list[str] = self.db.get_available_years()

        self.title("База данных")
        center_window(self, 1250, 573)
        self.resizable(False, False)

        self.bg_image = self._load_background_image()
        self.bg_label: ctk.CTkLabel | None = None
        self.page: ctk.CTkFrame | None = None

        # Состояние активной таблицы и выбранной строки
        self.tree: ttk.Treeview | None = None
        self.ysb: ttk.Scrollbar | None = None
        self.report_textbox: ctk.CTkTextbox | None = None
        self.table: str | None = None
        self.selected_table: str | None = None
        self.selected_row_values: tuple[Any, ...] | None = None

        # Виджеты динамической панели выбора года/столбцов
        self.combobox_years: ctk.CTkComboBox | None = None
        self.columns_panel: ctk.CTkFrame | None = None
        self.column_checkboxes: list[tuple[str, ctk.CTkCheckBox]] = []
        self._open_separate_pref: bool = False

        self._init_layout()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    @staticmethod
    def _load_background_image() -> ctk.CTkImage | None:
        if BACKGROUND_IMAGE_PATH.exists():
            try:
                return ctk.CTkImage(light_image=Image.open(BACKGROUND_IMAGE_PATH), size=(550, 400))
            except Exception:
                return None
        return None

    def _on_close(self) -> None:
        self.db.close()
        self.destroy()

    def _init_layout(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        toolbar = ctk.CTkFrame(self, width=50, height=50, corner_radius=0)
        toolbar.grid(row=0, column=0, columnspan=5, sticky="ew")
        toolbar.grid_columnconfigure(0, weight=1)

        self.segments_btn = ctk.CTkSegmentedButton(
            toolbar,
            corner_radius=7,
            width=0,
            height=50,
            values=["Таблицы", "Отчеты", "О программе"],
            font=("Arial", 17),
            text_color="black",
            unselected_color=COLORS["bg_page"],
            fg_color=COLORS["bg_toolbar"],
            command=self._switch_section,
        )
        self.segments_btn.grid(row=0, column=0, padx=20, pady=10, sticky="ew")
        self.segments_btn.set("Таблицы")

        self._build_table_interface()

    def _switch_section(self, value: str) -> None:
        if self.page is not None:
            self.page.destroy()
            self.page = None
        self.tree = None
        self.ysb = None
        self.bg_label = None
        self.report_textbox = None
        self.combobox_years = None
        self.columns_panel = None
        self.column_checkboxes.clear()

        if value == "Таблицы":
            self._build_table_interface()
        elif value == "Отчеты":
            self._build_report_interface()
        elif value == "О программе":
            self._build_about_interface()

    # -------------------- Общие методы состояния --------------------

    def get_selected_year(self) -> int:
        if self.combobox_years is not None and self.combobox_years.winfo_exists():
            return int(self.combobox_years.get())
        return int(self.available_years[0]) if self.available_years else 2022

    def refresh_years(self) -> None:
        self.available_years = self.db.get_available_years()
        if self.combobox_years is not None and self.combobox_years.winfo_exists():
            self.combobox_years.configure(values=self.available_years)

    def set_row_actions_state(self, enabled: bool) -> None:
        state = tk.NORMAL if enabled else tk.DISABLED
        if hasattr(self, "edit_btn") and self.edit_btn.winfo_exists():
            self.edit_btn.configure(state=state)
        if hasattr(self, "delete_btn") and self.delete_btn.winfo_exists():
            self.delete_btn.configure(state=state)

    def set_selected_row(self, table_display: str, row_values: Sequence[Any], editable: bool) -> None:
        self.selected_table = table_display
        self.selected_row_values = tuple(row_values)
        self.set_row_actions_state(editable)

    def _show_bg_logo(self) -> None:
        if self.page is None or self.bg_image is None:
            return
        self._hide_bg_logo()
        self.bg_label = ctk.CTkLabel(self.page, image=self.bg_image, text="")
        self.bg_label.place(x=525, y=20)

    def _hide_bg_logo(self) -> None:
        if self.bg_label is not None and self.bg_label.winfo_exists():
            self.bg_label.destroy()
        self.bg_label = None

    # -------------------- Вкладка «Таблицы» --------------------

    def _build_table_interface(self) -> None:
        self.table = None
        self.selected_table = None
        self.selected_row_values = None

        self.page = ctk.CTkFrame(self, fg_color=COLORS["bg_page"])
        self.page.grid(row=1, column=0, rowspan=11, columnspan=5, padx=30, pady=30, sticky="nsew")
        self.page.grid_rowconfigure(0, weight=1)
        self._show_bg_logo()

        self.window_1 = ctk.CTkFrame(self.page, width=300, height=300)
        self.window_1.grid(row=0, column=0, rowspan=8, columnspan=2, sticky="nsew")

        ctk.CTkLabel(
            self.window_1, text="Выберите таблицу", anchor=tk.CENTER, width=320, font=("Arial", 15)
        ).grid(row=0, column=0, columnspan=2, pady=(15, 8))

        self.optionmenu1 = ctk.CTkOptionMenu(
            self.window_1,
            width=210,
            dynamic_resizing=False,
            values=list(VALUES_CB + VALUES_CB_CALCULATE),
            command=self._on_table_option_changed,
        )
        self.optionmenu1.grid(row=1, column=0, columnspan=2, padx=(15, 0), sticky="w")

        self.checkbox = ctk.CTkCheckBox(
            self.window_1,
            text="Открыть в отдельном окне",
            command=self._on_separate_checkbox_toggle,
        )
        self.checkbox.grid(row=2, column=0, columnspan=2, padx=(15, 0), pady=(10, 0), sticky="w")
        self._open_separate_pref = bool(self.checkbox.get())

        self.show_btn = ctk.CTkButton(
            self.window_1, text="Показать таблицу", anchor=tk.W, command=self._open_table
        )
        self.show_btn.grid(row=3, column=0, padx=(15, 0), pady=(10, 0), sticky="w")

        self.close_btn = ctk.CTkButton(
            self.window_1,
            text="Закрыть таблицу",
            anchor=tk.W,
            command=self._close_embedded_table,
            state=tk.DISABLED,
        )
        self.close_btn.grid(row=3, column=1, padx=(0, 15), pady=(10, 0), sticky="e")

        self.add_btn = ctk.CTkButton(
            self.window_1, text="Добавить", anchor=tk.W, command=self._open_add_dialog
        )
        self.add_btn.grid(row=4, column=0, padx=(15, 0), pady=(30, 0), sticky="w")

        self.edit_btn = ctk.CTkButton(
            self.window_1,
            text="Редактировать",
            anchor=tk.W,
            command=self._open_edit_dialog,
            state=tk.DISABLED,
        )
        self.edit_btn.grid(row=4, column=1, padx=(0, 15), pady=(30, 0), sticky="e")

        self.delete_btn = ctk.CTkButton(
            self.window_1,
            text="Удалить",
            anchor=tk.W,
            command=self._open_delete_dialog,
            state=tk.DISABLED,
        )
        self.delete_btn.grid(row=5, column=0, padx=(15, 0), pady=(10, 0), sticky="w")

        self.export_btn = ctk.CTkButton(
            self.window_1,
            text="Экспорт",
            anchor=tk.W,
            state=tk.DISABLED,
            command=lambda: self.tree
            and self.table
            and export_treeview_with_dialog(self, self.table.split("\n"), self.tree),
        )
        self.export_btn.grid(row=7, column=0, padx=(15, 0), pady=(30, 0), sticky="w")

        self.export_selected_btn = ctk.CTkButton(
            self.window_1,
            text="Экспорт выбранного",
            anchor=tk.W,
            state=tk.DISABLED,
            command=lambda: self.tree
            and self.table
            and export_treeview_with_dialog(
                self, self.table.split("\n"), self.tree, selection=self.tree.selection()
            ),
        )
        self.export_selected_btn.grid(row=7, column=1, padx=(0, 15), pady=(30, 0), sticky="e")

        self.import_btn = ctk.CTkButton(
            self.window_1, text="Импорт данных", anchor=tk.W, command=self._open_import_dialog
        )
        self.import_btn.grid(row=8, column=0, padx=(15, 0), pady=(30, 0), sticky="w")

    def _on_separate_checkbox_toggle(self) -> None:
        self._open_separate_pref = bool(self.checkbox.get())

    def _clear_dynamic_selectors(self) -> None:
        if self.columns_panel is not None and self.columns_panel.winfo_exists():
            self.columns_panel.destroy()
        self.columns_panel = None
        self.column_checkboxes.clear()

        if self.combobox_years is not None and self.combobox_years.winfo_exists():
            self.combobox_years.destroy()
        self.combobox_years = None

    def _create_year_combobox(self) -> None:
        self.combobox_years = ctk.CTkComboBox(
            self.window_1, width=70, values=self.available_years, state="readonly"
        )
        self.combobox_years.grid(row=1, column=1, padx=(0, 15), sticky="e")
        if self.available_years:
            self.combobox_years.set(self.available_years[0])

    def _on_table_option_changed(self, table_display: str) -> None:
        self._clear_dynamic_selectors()

        if table_display == VALUES_CB[3] or table_display in VALUES_CB_CALCULATE:
            self._create_year_combobox()
            self.checkbox.configure(state=tk.NORMAL)
            if not self._open_separate_pref:
                self.checkbox.deselect()
            if self.bg_label is None and self.tree is None:
                self._show_bg_logo()

        elif table_display in (VALUES_CB[4], VALUES_CB[5]):
            self._hide_bg_logo()
            self._create_year_combobox()
            self.checkbox.configure(state=tk.DISABLED)
            self.checkbox.select()

            db_table = self.db.resolve_table_name(table_display)
            all_cols = self.db.get_table_columns(db_table)
            selectable_cols = all_cols[1:-1]  # Пропускаем god и id_organization

            self.columns_panel = ctk.CTkFrame(self.page, width=300, height=300)
            self.columns_panel.grid(
                row=0, column=2, rowspan=len(selectable_cols) + 2, padx=(10, 0), sticky="nsew"
            )
            for row_idx, col_name in enumerate(selectable_cols, start=1):
                cb = ctk.CTkCheckBox(
                    self.columns_panel,
                    width=285,
                    text=get_column_display_name(col_name),
                    onvalue=col_name,
                    offvalue="",
                )
                bottom_pad = 15 if row_idx == len(selectable_cols) else 0
                cb.grid(row=row_idx, column=0, padx=(15, 15), pady=(15, bottom_pad), sticky="w")
                cb.select()
                self.column_checkboxes.append((col_name, cb))
        else:
            self.checkbox.configure(state=tk.NORMAL)
            if not self._open_separate_pref:
                self.checkbox.deselect()
            if self.bg_label is None and self.tree is None:
                self._show_bg_logo()

    def _get_selected_columns_for_cow_milk(self, table_display: str) -> list[str] | None:
        if table_display not in (VALUES_CB[4], VALUES_CB[5]):
            return None
        chosen = [cb.get() for _, cb in self.column_checkboxes if cb.get()]
        return ["god", *chosen, "id_organization"]

    def _build_embedded_tree(self, column_names: Sequence[str]) -> None:
        if self.segments_btn.get() == "Таблицы":
            self.close_btn.configure(state=tk.NORMAL)
        if self.tree is not None:
            self.tree.destroy()
        if self.ysb is not None:
            self.ysb.destroy()

        self.tree = ttk.Treeview(self.page, columns=list(column_names), height=60, show="headings")
        configure_treeview_columns(self.tree, column_names)

        self.ysb = ttk.Scrollbar(self.page, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.ysb.set)
        self.tree.grid(row=0, column=3, padx=(10, 0), sticky="nsew")
        self.ysb.grid(row=0, column=4, sticky=tk.N + tk.S)
        self.tree.bind("<<TreeviewSelect>>", self._on_embedded_tree_select)

    def _on_embedded_tree_select(self, _event) -> None:
        if self.tree is None or self.table is None:
            return
        item = self.tree.focus()
        row_values = self.tree.item(item, "values")
        if hasattr(self, "export_selected_btn") and self.export_selected_btn.winfo_exists():
            self.export_selected_btn.configure(state=tk.NORMAL)
        editable = self.segments_btn.get() == "Таблицы" and self.table not in VALUES_CB_CALCULATE
        self.set_selected_row(self.table, row_values, editable=editable)

    def _close_embedded_table(self) -> None:
        self.close_btn.configure(state=tk.DISABLED)
        self.set_row_actions_state(False)
        self.export_btn.configure(state=tk.DISABLED)
        self.export_selected_btn.configure(state=tk.DISABLED)
        if self.tree is not None:
            self.tree.destroy()
            self.tree = None
        if self.ysb is not None:
            self.ysb.destroy()
            self.ysb = None
        if self.columns_panel is None:
            self._show_bg_logo()

    def _open_table(self) -> None:
        self.export_selected_btn.configure(state=tk.DISABLED)
        table_display = self.optionmenu1.get()
        cow_milk_cols = self._get_selected_columns_for_cow_milk(table_display)

        if cow_milk_cols is not None:
            year_val = self.get_selected_year()
            self.windows.open_or_focus(
                table_display,
                lambda: TableWindow(
                    self,
                    table_display,
                    column_names=cow_milk_cols,
                    year=year_val,
                    registry_key=table_display,
                ),
            )
            return

        if self.checkbox.get():
            year_val = self.get_selected_year() if (
                table_display == VALUES_CB[3] or table_display in VALUES_CB_CALCULATE
            ) else None
            self.windows.open_or_focus(
                table_display,
                lambda: TableWindow(self, table_display, year=year_val, registry_key=table_display),
            )
            return

        # Открытие внутри главного окна
        self._hide_bg_logo()
        self.export_btn.configure(state=tk.NORMAL)
        self.table = table_display
        self.selected_table = None
        self.selected_row_values = None
        self.set_row_actions_state(False)

        if table_display in VALUES_CB:
            year_val = self.get_selected_year() if table_display == VALUES_CB[3] else None
            cols, rows = self.db.fetch_table_rows(table_display, year=year_val, resolve_fk=True)
        else:
            cols, rows = self.analytics.calculate_metric(
                table_display, self.get_selected_year(), resolve_org_name=True
            )

        self._build_embedded_tree(cols)
        populate_treeview(self.tree, rows)

    def _open_add_dialog(self) -> None:
        self.windows.open_or_focus("Добавить", lambda: AddDataDialog(self))

    def _open_import_dialog(self) -> None:
        self.windows.open_or_focus("Импорт", lambda: ImportDataDialog(self))

    def _open_edit_dialog(self) -> None:
        if not self.selected_table or self.selected_row_values is None:
            return
        table = self.selected_table
        row_values = self.selected_row_values
        self.windows.open_or_focus("Редактировать", lambda: EditDataDialog(self, table, row_values))

    def _open_delete_dialog(self) -> None:
        if not self.selected_table or self.selected_row_values is None:
            return
        confirm_and_delete_record(self, self.selected_table, self.selected_row_values)

    # -------------------- Вкладка «Отчеты» --------------------

    def _build_report_interface(self) -> None:
        self.page = ctk.CTkFrame(self, fg_color=COLORS["bg_page"])
        self.page.grid(row=1, column=0, rowspan=6, columnspan=6, padx=30, pady=30, sticky="nsew")
        self.page.grid_rowconfigure(0, weight=1)
        self._show_bg_logo()

        self.tabview = ctk.CTkTabview(self.page, width=460)
        self.tabview.grid(row=0, column=0, rowspan=6, columnspan=2, sticky="nsew")
        tab_queries = self.tabview.add("Запросы")
        tab_groups = self.tabview.add("Группировки")
        tab_corr = self.tabview.add("Корр-рег анализ")
        tab_sim = self.tabview.add("Сценарии")

        # Вкладка «Запросы»
        ctk.CTkLabel(
            tab_queries, text="Выберите запрос", anchor=tk.CENTER, width=320, font=("Arial", 15)
        ).grid(row=0, column=0, pady=(5, 10))

        self._query_titles: dict[int, str] = {}
        for row_idx, (query_id, btn_text) in enumerate(REPORT_QUERY_BUTTONS, start=1):
            self._query_titles[query_id] = btn_text
            pad_top = 0 if row_idx == 1 else 10
            btn = ctk.CTkButton(
                tab_queries,
                text=btn_text,
                font=("Arial", 14),
                command=lambda qid=query_id: QueryParamsDialog(
                    self, qid, self.available_years, self._execute_report_query
                ),
            )
            btn.grid(row=row_idx, column=0, padx=15, pady=(pad_top, 0), ipadx=7, ipady=7, sticky="ew")

        # Вкладка «Группировки»
        ctk.CTkLabel(
            tab_groups, text="Выберите группировку", anchor=tk.CENTER, width=320, font=("Arial", 15)
        ).grid(row=0, column=0, pady=(5, 10), sticky="nsew")

        ctk.CTkButton(
            tab_groups,
            width=393,
            text="Группы хозяйств по поголовью молочного стада на \n100 га с.-х. угодий, гол.",
            font=("Arial", 14),
            command=lambda: GroupingParamsDialog(
                self, self.analytics, self.available_years, 0, self._open_grouping_table
            ),
        ).grid(row=1, column=0, padx=15, ipadx=7, ipady=7)

        ctk.CTkButton(
            tab_groups,
            width=393,
            text="Группы хозяйств по уровню продуктивности, кг/гол.",
            font=("Arial", 14),
            command=lambda: GroupingParamsDialog(
                self, self.analytics, self.available_years, 1, self._open_grouping_table
            ),
        ).grid(row=2, column=0, padx=15, pady=(10, 0), ipadx=7, ipady=7)

        ctk.CTkButton(
            tab_groups,
            width=393,
            text="Создать дашборд",
            font=("Arial", 14),
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=lambda: DashboardWindow(self, self.analytics, self.available_years),
        ).grid(row=3, column=0, padx=15, pady=(10, 0), ipadx=7, ipady=7)

        # Вкладка «Корр-рег анализ»
        ctk.CTkButton(
            tab_corr,
            width=393,
            text="Корреляционно-регрессионный анализ",
            font=("Arial", 14),
            command=lambda: CorrelationSetupDialog(self, self.analytics, self.available_years),
        ).grid(row=3, column=0, padx=15, pady=(10, 0), ipadx=7, ipady=7)

        # Вкладка «Сценарии»
        ctk.CTkLabel(
            tab_sim,
            text="Моделирование и господдержка",
            anchor=tk.CENTER,
            width=320,
            font=("Arial", 15),
        ).grid(row=0, column=0, pady=(5, 10), sticky="nsew")

        ctk.CTkButton(
            tab_sim,
            width=393,
            text="Окупаемость и зависимость от субсидий",
            font=("Arial", 14),
            command=lambda: self._open_simulation_window(0),
        ).grid(row=1, column=0, padx=15, ipadx=7, ipady=7)

        ctk.CTkButton(
            tab_sim,
            width=393,
            text="Сценарный симулятор «Что-если»",
            font=("Arial", 14),
            command=lambda: self._open_simulation_window(1),
        ).grid(row=2, column=0, padx=15, pady=(10, 0), ipadx=7, ipady=7)

        ctk.CTkButton(
            tab_sim,
            width=393,
            text="Оптимизация господдержки (LP)",
            font=("Arial", 14),
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=lambda: self._open_simulation_window(2),
        ).grid(row=3, column=0, padx=15, pady=(10, 0), ipadx=7, ipady=7)

    def _open_simulation_window(self, initial_tab: int = 0) -> None:
        win = self.windows.open_or_focus(
            "Моделирование",
            lambda: SimulationWindow(self, registry_key="Моделирование", initial_tab=initial_tab),
        )
        if isinstance(win, SimulationWindow):
            win.select_tab(initial_tab)

    def _execute_report_query(
        self,
        query_id: int,
        op_symbol: str,
        threshold: float | str | None,
        year: int,
    ) -> None:
        if self.segments_btn.get() != "Отчеты":
            return

        try:
            result = self.analytics.run_report_query(query_id, op_symbol, threshold, year)
        except ValueError as exc:
            show_error_dialog(self, str(exc))
            return

        self._hide_bg_logo()
        self.table = self._query_titles[query_id]
        self._build_embedded_tree(result.columns)
        populate_treeview(self.tree, result.rows)

        if self.report_textbox is not None and self.report_textbox.winfo_exists():
            self.report_textbox.destroy()

        textbox = ctk.CTkTextbox(self.page, width=270, wrap="word", font=("Arial", 13))
        textbox.grid(row=0, column=5, padx=(10, 0), sticky="nsew")
        textbox.insert("0.0", result.summary_text)
        textbox.configure(state=tk.DISABLED)
        self.report_textbox = textbox

        ctk.CTkButton(
            textbox,
            width=100,
            text="Экспорт",
            anchor=tk.W,
            command=lambda: self.tree
            and export_treeview_with_dialog(self, result.summary_text.splitlines(), self.tree),
        ).grid(row=0, column=0, padx=(0, 10), pady=(0, 10), sticky="es")

        self.export_selected_btn = ctk.CTkButton(
            textbox,
            text="Экспорт выбранного",
            anchor=tk.W,
            state=tk.DISABLED,
            command=lambda: self.tree
            and self.table
            and export_treeview_with_dialog(
                self, self.table.split("\n"), self.tree, selection=self.tree.selection()
            ),
        )
        self.export_selected_btn.grid(row=1, column=0, padx=(0, 10), pady=(0, 10), sticky="es")

    def _open_grouping_table(
        self,
        title: str,
        column_names: list[str],
        year: int,
        values: tuple[list, ...],
    ) -> None:
        TableWindow(self, title, column_names=column_names, year=year, values=values)

    # -------------------- Вкладка «О программе» --------------------

    def _build_about_interface(self) -> None:
        self.page = ctk.CTkFrame(self, fg_color=COLORS["bg_page"])
        self.page.grid(row=1, column=0, columnspan=4)
        self.page.rowconfigure(0, weight=1)
        self.page.columnconfigure(0, weight=1)

        textbox = ctk.CTkTextbox(self.page, width=700, height=490, font=("Arial", 15))
        textbox.grid(row=0, column=0, sticky="nsew", padx=275)
        textbox.insert("0.0", ABOUT_PROGRAM)
        textbox.configure(state=tk.DISABLED)

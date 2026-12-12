"""Диалоги добавления, редактирования и удаления записей базы данных."""

from __future__ import annotations

import tkinter as tk
from typing import TYPE_CHECKING, Any, Sequence

import customtkinter as ctk

from app.database import DatabaseError
from app.ui.widgets import ConfirmDialog, show_error_dialog

if TYPE_CHECKING:
    from app.ui.main_window import App

ADD_TABLE_OPTIONS: tuple[str, ...] = (
    "Субъекты",
    "Зоны",
    "Районы",
    "Организации",
    "Данные по молоку и коровам",
)

MILK_FIELD_LABELS: tuple[tuple[str, str], ...] = (
    ("proizvedeno_moloka", "Произведено молока"),
    ("proizvodstvennaya_sebestoimost_moloka", "Производственная себестоимость молока"),
    ("realizovano_moloka", "Реализовано молока"),
    ("polnaya_sebestoimost_realizovanogo_moloka", "Полная себестоимость реализованного молока"),
    ("virychka_ot_realizacii_moloka", "Выручка от реализации молока"),
    ("gosudarstvennaya_podderska_molochnoy_otrasli", "Государственная поддержка молочной отрасли"),
)

COW_FIELD_LABELS: tuple[tuple[str, str], ...] = (
    ("srednegodovoe_pogolovie", "Среднегодовое поголовье"),
    ("zatrati_na_molochnoe_stado", "Затраты на молочное стадо"),
    ("priplod", "Приплод"),
)


def _bind_paste(entry: ctk.CTkEntry) -> None:
    """Поддержка Ctrl+V для вставки из буфера обмена в конкретное поле ввода."""

    def _on_paste(event: tk.Event) -> str:
        try:
            text = entry.clipboard_get()
            entry.insert(tk.INSERT, text)
        except tk.TclError:
            pass
        return "break"

    entry.bind("<Control-v>", _on_paste)


class AddDataDialog(ctk.CTkToplevel):
    """Окно добавления новой записи в справочники или таблицы cow/milk."""

    def __init__(self, app: App) -> None:
        super().__init__(app)
        self.app = app
        self.db = app.db

        self.title("Добавить данные")
        self.geometry("300x300+700+350")
        self.resizable(False, False)
        self.transient(app)
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.entries: dict[str, ctk.CTkEntry] = {}
        self.combobox: ctk.CTkComboBox | None = None
        self.year_combo: ctk.CTkComboBox | None = None
        self.page: ctk.CTkFrame | None = None

        self._build_header()
        self._build_fields(self.optionmenu.get())

    def on_closing(self) -> None:
        self.app.windows.unregister("Добавить")
        self.destroy()

    def _build_header(self) -> None:
        ctk.CTkLabel(self, text="Выберите таблицу", anchor=tk.CENTER, font=("Arial", 15)).grid(
            row=0, column=0, columnspan=2, padx=(40, 0), pady=(15, 0), sticky="w"
        )
        self.optionmenu = ctk.CTkOptionMenu(
            self,
            width=210,
            values=list(ADD_TABLE_OPTIONS),
            command=self._build_fields,
            dynamic_resizing=False,
        )
        self.optionmenu.grid(row=1, column=0, columnspan=2, padx=(20, 0), pady=(5, 0), sticky="w")

    def _resize_for(self, table: str) -> None:
        sizes = {
            "Субъекты": "266x207",
            "Зоны": "446x207",
            "Районы": "446x207",
            "Организации": "671x226",
            "Данные по молоку и коровам": "1145x286",
        }
        self.geometry(sizes.get(table, "446x207"))

    def _build_fields(self, table: str) -> None:
        self._resize_for(table)
        if self.page is not None:
            self.page.destroy()
        self.entries.clear()
        self.combobox = None
        self.year_combo = None

        self.page = ctk.CTkFrame(self)
        self.page.grid(row=2, column=0, rowspan=5, columnspan=9, pady=(20, 0), sticky="nsew")

        if table == "Субъекты":
            ctk.CTkLabel(self.page, text="Наименование", font=("Arial", 14)).grid(
                row=0, column=0, padx=(20, 0), pady=(10, 0)
            )
            ent = ctk.CTkEntry(self.page)
            ent.grid(row=1, column=0, padx=(20, 0))
            _bind_paste(ent)
            self.entries["nazvanie"] = ent
            ctk.CTkButton(self.page, width=80, text="Добавить", command=self._confirm_save).grid(
                row=2, column=7, padx=(20, 7), pady=(10, 7)
            )

        elif table in ("Зоны", "Районы"):
            parent_table = "subject" if table == "Зоны" else "zona"
            parent_label = "Субъект" if table == "Зоны" else "Зона"

            ctk.CTkLabel(self.page, text="Наименование", font=("Arial", 14)).grid(
                row=0, column=0, padx=(20, 0), pady=(10, 0)
            )
            ctk.CTkLabel(self.page, text=parent_label, font=("Arial", 14)).grid(
                row=0, column=1, padx=(20, 0), pady=(10, 0)
            )
            ent = ctk.CTkEntry(self.page)
            ent.grid(row=1, column=0, padx=(20, 0))
            _bind_paste(ent)
            self.entries["nazvanie"] = ent

            values = self.db.get_names(parent_table)
            self.combobox = ctk.CTkComboBox(self.page, width=160, values=values, state="readonly")
            self.combobox.grid(row=1, column=1, padx=(20, 0))
            if values:
                self.combobox.set(values[0])

            ctk.CTkButton(self.page, width=80, text="Добавить", command=self._confirm_save).grid(
                row=2, column=7, padx=(20, 7), pady=(10, 7)
            )

        elif table == "Организации":
            labels = (
                ("Год", 0, None),
                ("Наименование", 1, None),
                ("Площадь сельскохозяйственных угодий (га)", 2, 130),
                ("Район", 3, None),
            )
            for text, col, wrap in labels:
                kwargs = {"wraplength": wrap} if wrap else {}
                ctk.CTkLabel(self.page, text=text, font=("Arial", 14), **kwargs).grid(
                    row=0, column=col, padx=(20, 0), pady=(10, 0)
                )

            for key, col, width in (("god", 0, 55), ("nazvanie", 1, 140), ("area", 2, 140)):
                ent = ctk.CTkEntry(self.page, width=width)
                ent.grid(row=1, column=col, padx=(20, 0))
                _bind_paste(ent)
                self.entries[key] = ent

            raions = self.db.get_names("raion", order_by_name=True)
            self.combobox = ctk.CTkComboBox(self.page, width=160, values=raions, state="readonly")
            self.combobox.grid(row=1, column=3, padx=(20, 0))
            if raions:
                self.combobox.set(raions[0])

            ctk.CTkButton(self.page, width=80, text="Добавить", command=self._confirm_save).grid(
                row=2, column=7, padx=(20, 7), pady=(10, 7)
            )

        elif table == "Данные по молоку и коровам":
            ctk.CTkLabel(self.page, text="Год", anchor=tk.S, font=("Arial", 14)).grid(
                row=0, column=0, padx=(20, 0), pady=(10, 0)
            )
            self.year_combo = ctk.CTkComboBox(
                self.page,
                width=70,
                values=self.app.available_years,
                state="readonly",
                command=self._load_orgs_for_year,
            )
            self.year_combo.grid(row=1, column=0, padx=(20, 0))

            for col_idx, (field_key, label_text) in enumerate(MILK_FIELD_LABELS, start=1):
                ctk.CTkLabel(
                    self.page, text=label_text, anchor=tk.S, font=("Arial", 14), wraplength=130
                ).grid(row=0, column=col_idx, padx=(20, 0), pady=(10, 0))
                ent = ctk.CTkEntry(self.page, width=100)
                ent.grid(row=1, column=col_idx, padx=(20, 0))
                _bind_paste(ent)
                self.entries[field_key] = ent

            ctk.CTkLabel(
                self.page, text="Организация", anchor=tk.S, font=("Arial", 14), wraplength=130
            ).grid(row=0, column=7, padx=(20, 0), pady=(10, 0))
            self.combobox = ctk.CTkComboBox(self.page, width=160, state=tk.DISABLED)
            self.combobox.grid(row=1, column=7, padx=(20, 0))

            for col_idx, (field_key, label_text) in enumerate(COW_FIELD_LABELS, start=1):
                ctk.CTkLabel(
                    self.page, text=label_text, anchor=tk.S, font=("Arial", 14), wraplength=140
                ).grid(row=2, column=col_idx, padx=(20, 0), pady=(10, 0))
                ent = ctk.CTkEntry(self.page, width=100)
                ent.grid(row=3, column=col_idx, padx=(20, 0), pady=(10, 10))
                _bind_paste(ent)
                self.entries[field_key] = ent

            ctk.CTkButton(self.page, width=80, text="Добавить", command=self._confirm_save).grid(
                row=3, column=8, padx=(10, 7), pady=(10, 7)
            )

    def _load_orgs_for_year(self, year_str: str) -> None:
        if self.combobox is None:
            return
        orgs = self.db.get_names("organization", year=int(year_str), order_by_name=True)
        self.combobox.configure(values=orgs, state="readonly")
        self.combobox.set("")

    def _confirm_save(self) -> None:
        ConfirmDialog(self, self._on_confirmed)

    def _on_confirmed(self, confirmed: bool) -> None:
        if not confirmed:
            return
        table = self.optionmenu.get()
        try:
            if table == "Субъекты":
                self.db.insert_subject(self.entries["nazvanie"].get())
            elif table == "Зоны":
                assert self.combobox is not None
                self.db.insert_zona(self.entries["nazvanie"].get(), self.combobox.get())
            elif table == "Районы":
                assert self.combobox is not None
                self.db.insert_raion(self.entries["nazvanie"].get(), self.combobox.get())
            elif table == "Организации":
                assert self.combobox is not None
                self.db.insert_organization(
                    self.entries["god"].get(),
                    self.entries["nazvanie"].get(),
                    self.entries["area"].get(),
                    self.combobox.get(),
                )
            elif table == "Данные по молоку и коровам":
                assert self.year_combo is not None and self.combobox is not None
                cow_data = {k: self.entries[k].get() for k, _ in COW_FIELD_LABELS}
                milk_data = {k: self.entries[k].get() for k, _ in MILK_FIELD_LABELS}
                self.db.insert_cow_and_milk(
                    self.year_combo.get(), self.combobox.get(), cow_data, milk_data
                )
            self.app.refresh_years()
        except DatabaseError as exc:
            show_error_dialog(self, str(exc))


class EditDataDialog(ctk.CTkToplevel):
    """Окно редактирования выбранной строки таблицы БД."""

    def __init__(self, app: App, table_display: str, row_values: Sequence[Any]) -> None:
        super().__init__(app)
        self.app = app
        self.db = app.db
        self.table = table_display
        self.row_values = list(row_values)

        self.title("Изменить данные")
        self.resizable(False, False)
        self.geometry("300x300+700+350")
        self.transient(app)
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.entries: dict[str, ctk.CTkEntry] = {}
        self.combobox: ctk.CTkComboBox | None = None
        self.year_combo: ctk.CTkComboBox | None = None

        if not self._validate_full_columns():
            self.on_closing()
            show_error_dialog(app, "Отображены не все столбцы")
            return

        self.page = ctk.CTkFrame(self)
        self.page.grid(row=0, column=0, rowspan=2, columnspan=9, sticky="nsew")
        self._build_fields()

    def _validate_full_columns(self) -> bool:
        expected = {"Данные по молоку": 8, "Данные по коровам": 5}.get(self.table)
        if expected is None:
            return True
        return len(self.row_values) == expected

    def on_closing(self) -> None:
        self.app.windows.unregister("Редактировать")
        if self.winfo_exists():
            self.destroy()

    def _resize(self) -> None:
        sizes = {
            "Субъекты": "266x110",
            "Зоны": "446x110",
            "Районы": "446x110",
            "Организации": "671x130",
            "Данные по коровам": "745x129+200+200",
            "Данные по молоку": "1148x146",
        }
        self.geometry(sizes.get(self.table, "446x110"))

    def _build_fields(self) -> None:
        self._resize()

        if self.table == "Субъекты":
            ctk.CTkLabel(self.page, text="Наименование", font=("Arial", 14)).grid(
                row=0, column=0, padx=(20, 0), pady=(10, 0)
            )
            ent = ctk.CTkEntry(self.page)
            ent.grid(row=1, column=0, padx=(20, 0))
            ent.insert(0, str(self.row_values[1]))
            self.entries["nazvanie"] = ent
            ctk.CTkButton(self.page, width=80, text="Изменить", command=self._confirm_save).grid(
                row=2, column=7, padx=(20, 7), pady=(10, 7)
            )

        elif self.table in ("Зоны", "Районы"):
            parent_table = "subject" if self.table == "Зоны" else "zona"
            parent_label = "Субъект" if self.table == "Зоны" else "Зона"

            ctk.CTkLabel(self.page, text="Наименование", font=("Arial", 14)).grid(
                row=0, column=0, padx=(20, 0), pady=(10, 0)
            )
            ctk.CTkLabel(self.page, text=parent_label, font=("Arial", 14)).grid(
                row=0, column=1, padx=(20, 0), pady=(10, 0)
            )
            ent = ctk.CTkEntry(self.page)
            ent.grid(row=1, column=0, padx=(20, 0))
            ent.insert(0, str(self.row_values[1]))
            self.entries["nazvanie"] = ent

            values = self.db.get_names(parent_table, order_by_name=True)
            self.combobox = ctk.CTkComboBox(self.page, width=160, values=values, state="readonly")
            self.combobox.grid(row=1, column=1, padx=(20, 0))
            self.combobox.set(str(self.row_values[-1]))

            ctk.CTkButton(self.page, width=80, text="Изменить", command=self._confirm_save).grid(
                row=2, column=7, padx=(20, 7), pady=(10, 7)
            )

        elif self.table == "Организации":
            headers = (
                ("Год", 0, None),
                ("Наименование", 1, None),
                ("Площадь сельскохозяйственных угодий (га)", 2, 130),
                ("Район", 3, None),
            )
            for text, col, wrap in headers:
                kwargs = {"wraplength": wrap} if wrap else {}
                ctk.CTkLabel(self.page, text=text, font=("Arial", 14), **kwargs).grid(
                    row=0, column=col, padx=(20, 0), pady=(10, 0)
                )

            specs = (("god", 0, 55, 1), ("nazvanie", 1, 140, 2), ("area", 2, 140, 3))
            for key, col, width, val_idx in specs:
                ent = ctk.CTkEntry(self.page, width=width)
                ent.grid(row=1, column=col, padx=(20, 0))
                ent.insert(0, str(self.row_values[val_idx]))
                self.entries[key] = ent

            values = self.db.get_names("raion", order_by_name=True)
            self.combobox = ctk.CTkComboBox(self.page, width=160, values=values, state="readonly")
            self.combobox.grid(row=1, column=3, padx=(20, 0))
            self.combobox.set(str(self.row_values[-1]))

            ctk.CTkButton(self.page, width=80, text="Изменить", command=self._confirm_save).grid(
                row=2, column=7, padx=(20, 7), pady=(10, 7)
            )

        elif self.table in ("Данные по коровам", "Данные по молоку"):
            field_specs = COW_FIELD_LABELS if self.table == "Данные по коровам" else MILK_FIELD_LABELS
            org_col = len(field_specs) + 1

            ctk.CTkLabel(self.page, text="Год", anchor=tk.S, font=("Arial", 14)).grid(
                row=0, column=0, padx=(20, 0), pady=(10, 0)
            )
            self.year_combo = ctk.CTkComboBox(
                self.page,
                width=70,
                values=self.app.available_years,
                state="readonly",
                command=lambda y: self._reload_orgs(y, clear=True),
            )
            self.year_combo.grid(row=1, column=0, padx=(20, 0), pady=(10, 0))
            self.year_combo.set(str(self.row_values[0]))

            for idx, (field_key, label_text) in enumerate(field_specs, start=1):
                ctk.CTkLabel(
                    self.page, text=label_text, anchor=tk.S, font=("Arial", 14), wraplength=135
                ).grid(row=0, column=idx, padx=(20, 0), pady=(10, 0))
                ent = ctk.CTkEntry(self.page, width=100)
                ent.grid(row=1, column=idx, padx=(20, 0), pady=(10, 0))
                ent.insert(0, str(self.row_values[idx]))
                self.entries[field_key] = ent

            ctk.CTkLabel(self.page, text="Организация", anchor=tk.S, font=("Arial", 14)).grid(
                row=0, column=org_col, padx=(20, 0), pady=(10, 0)
            )
            self.combobox = ctk.CTkComboBox(self.page, width=160, state="readonly")
            self.combobox.grid(row=1, column=org_col, padx=(20, 0), pady=(10, 0))
            self._reload_orgs(str(self.row_values[0]), clear=False)
            self.combobox.set(str(self.row_values[-1]))

            ctk.CTkButton(self.page, width=80, text="Изменить", command=self._confirm_save).grid(
                row=2, column=8, padx=(20, 7), pady=(10, 7)
            )

    def _reload_orgs(self, year_str: str, clear: bool) -> None:
        if self.combobox is None:
            return
        orgs = self.db.get_names("organization", year=int(year_str), order_by_name=True)
        self.combobox.configure(values=orgs)
        if clear:
            self.combobox.set("")

    def _confirm_save(self) -> None:
        ConfirmDialog(self, self._on_confirmed)

    def _on_confirmed(self, confirmed: bool) -> None:
        if not confirmed:
            return
        try:
            if self.table == "Субъекты":
                self.db.update_subject(self.row_values[0], self.entries["nazvanie"].get())
            elif self.table == "Зоны":
                assert self.combobox is not None
                self.db.update_zona(self.row_values[0], self.entries["nazvanie"].get(), self.combobox.get())
            elif self.table == "Районы":
                assert self.combobox is not None
                self.db.update_raion(self.row_values[0], self.entries["nazvanie"].get(), self.combobox.get())
            elif self.table == "Организации":
                assert self.combobox is not None
                self.db.update_organization(
                    self.row_values[0],
                    self.entries["god"].get(),
                    self.entries["nazvanie"].get(),
                    self.entries["area"].get(),
                    self.combobox.get(),
                )
            elif self.table == "Данные по коровам":
                assert self.year_combo is not None and self.combobox is not None
                cow_data = {k: self.entries[k].get() for k, _ in COW_FIELD_LABELS}
                self.db.update_cow(
                    self.row_values[0],
                    str(self.row_values[-1]),
                    self.year_combo.get(),
                    self.combobox.get(),
                    cow_data,
                )
            elif self.table == "Данные по молоку":
                assert self.year_combo is not None and self.combobox is not None
                milk_data = {k: self.entries[k].get() for k, _ in MILK_FIELD_LABELS}
                self.db.update_milk(
                    self.row_values[0],
                    str(self.row_values[-1]),
                    self.year_combo.get(),
                    self.combobox.get(),
                    milk_data,
                )
            self.app.refresh_years()
            self.on_closing()
        except DatabaseError as exc:
            show_error_dialog(self, str(exc))


def confirm_and_delete_record(app: App, table_display: str, row_values: Sequence[Any]) -> None:
    """Показывает подтверждение удаления и удаляет запись из БД."""
    if table_display == "Данные по коровам":
        message = (
            'Удаление этих данных повлечет за собой удаление данных из таблицы "Данные по молоку", '
            f"принадлежащих организации {row_values[-1]} за {row_values[0]} год."
        )
        width, height = 600, 140
    elif table_display == "Данные по молоку":
        message = (
            'Удаление этих данных повлечет за собой удаление данных из таблицы "Данные по коровам", '
            f"принадлежащих организации {row_values[-1]} за {row_values[0]} год."
        )
        width, height = 600, 140
    else:
        message = "Вы уверены?"
        width, height = 240, 120

    def _on_confirm(confirmed: bool) -> None:
        if not confirmed:
            return
        try:
            app.db.delete_record(table_display, row_values)
            app.refresh_years()
        except DatabaseError as exc:
            show_error_dialog(app, str(exc))

    ConfirmDialog(app, _on_confirm, message=message, width=width, height=height)

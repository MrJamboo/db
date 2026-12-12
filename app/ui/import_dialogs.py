"""Диалоги импорта данных по молоку и коровам из файлов Excel."""

from __future__ import annotations

import os
import tkinter as tk
from tkinter import filedialog, ttk
from typing import TYPE_CHECKING

import customtkinter as ctk

from app.config import IMPORT_EXAMPLE_ROWS
from app.services.excel_io import (
    ExcelIOError,
    ImportSummary,
    create_import_template,
    import_cow_milk_from_excel,
    infer_year_from_filename,
)
from app.ui.widgets import center_window, open_file_externally, show_error_dialog

if TYPE_CHECKING:
    from app.ui.main_window import App


def _export_template_with_dialog(parent: tk.Misc) -> None:
    file_path = filedialog.asksaveasfilename(
        defaultextension=".xlsx",
        filetypes=[("Книга Excel", "*.xlsx"), ("All files", "*.*")],
        initialfile="Шаблон импорта",
    )
    if not file_path:
        return
    try:
        saved = create_import_template(file_path)
        open_file_externally(saved)
    except ExcelIOError as exc:
        show_error_dialog(parent, str(exc))


class ImportDataDialog(ctk.CTkToplevel):
    """Окно выбора файла .xlsx и года для импорта данных по молоку и коровам."""

    def __init__(self, app: App) -> None:
        super().__init__(app)
        self.app = app
        self.db = app.db
        self.file_path: str | None = None

        self.title("Импорт данных")
        center_window(self, 420, 320)
        self.resizable(False, False)
        self.transient(app)
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        self._build_ui()

    def on_closing(self) -> None:
        self.app.windows.unregister("Импорт")
        self.destroy()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            self,
            text="Импорт данных по молоку и коровам из Excel",
            anchor=tk.CENTER,
            font=("Arial", 16),
            wraplength=380,
        ).grid(row=0, column=0, columnspan=2, padx=20, pady=(20, 5), sticky="ew")

        ctk.CTkLabel(
            self,
            text=(
                "Данные добавляются за указанный год. Организации, указанные в файле,\n"
                'должны быть заранее добавлены в таблицу "Организации" за этот же год.'
            ),
            anchor=tk.CENTER,
            font=("Arial", 12),
            wraplength=380,
            text_color="#555555",
        ).grid(row=1, column=0, columnspan=2, padx=20, pady=(0, 10), sticky="ew")

        ctk.CTkLabel(self, text="Год", anchor=tk.CENTER, font=("Arial", 14)).grid(
            row=2, column=0, padx=(20, 0), pady=(5, 0), sticky="e"
        )
        self.year_entry = ctk.CTkEntry(self, width=90, justify="center")
        self.year_entry.grid(row=2, column=1, padx=(10, 20), pady=(5, 0), sticky="w")

        ctk.CTkButton(self, text="Показать пример", command=self._open_example).grid(
            row=3, column=0, columnspan=2, padx=20, pady=(20, 5)
        )
        ctk.CTkButton(self, text="Выбрать файл Excel", command=self._choose_file).grid(
            row=4, column=0, columnspan=2, padx=20, pady=(5, 5)
        )

        self.file_label = ctk.CTkLabel(
            self,
            text="Файл не выбран",
            anchor=tk.CENTER,
            font=("Arial", 12),
            wraplength=380,
            text_color="#777777",
        )
        self.file_label.grid(row=5, column=0, columnspan=2, padx=20, pady=(0, 5), sticky="ew")

        self.import_btn = ctk.CTkButton(
            self, text="Импортировать", command=self._start_import, state=tk.DISABLED
        )
        self.import_btn.grid(row=6, column=0, columnspan=2, padx=20, pady=(5, 15))

    def _open_example(self) -> None:
        self.app.windows.open_or_focus("ПримерИмпорта", lambda: ImportExampleDialog(self.app))

    def _choose_file(self) -> None:
        file_path = filedialog.askopenfilename(
            filetypes=[("Книга Excel", "*.xlsx"), ("All files", "*.*")]
        )
        if not file_path:
            return
        self.file_path = file_path
        self.file_label.configure(text=os.path.basename(file_path))
        self.import_btn.configure(state=tk.NORMAL)

        if not self.year_entry.get().strip():
            inferred = infer_year_from_filename(file_path)
            if inferred:
                self.year_entry.insert(0, inferred)

    def _start_import(self) -> None:
        if not self.file_path:
            show_error_dialog(self, "Выберите файл Excel")
            return
        try:
            summary = import_cow_milk_from_excel(self.db, self.file_path, self.year_entry.get())
        except ExcelIOError as exc:
            show_error_dialog(self, str(exc))
            return

        self.app.refresh_years()
        ImportResultDialog(self, summary)


class ImportExampleDialog(ctk.CTkToplevel):
    """Справка и пример структуры файла Excel для импорта."""

    def __init__(self, app: App) -> None:
        super().__init__(app)
        self.app = app
        self.title("Пример данных для импорта")
        center_window(self, 760, 470)
        self.resizable(False, False)
        self.transient(app)
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        self._build_ui()

    def on_closing(self) -> None:
        self.app.windows.unregister("ПримерИмпорта")
        self.destroy()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self, text="Как должен выглядеть файл Excel для импорта", font=("Arial", 16), anchor=tk.CENTER
        ).grid(row=0, column=0, padx=20, pady=(15, 5), sticky="ew")

        info = ctk.CTkTextbox(self, width=720, height=150, wrap="word", font=("Arial", 13))
        info.grid(row=1, column=0, padx=20, pady=(0, 10), sticky="ew")
        info.insert(
            "0.0",
            "Правила оформления файла:\n\n"
            "1. Год, за который добавляются данные, указывается в окне импорта (по умолчанию "
            "определяется по имени файла, например 2024.xlsx → 2024).\n"
            "2. Первая строка — это понятные человеку заголовки (любой текст), вторая строка — "
            "технические названия столбцов на латинице (см. таблицу ниже). Импорт ориентируется "
            'именно на строку с названием "id_organization".\n'
            "3. Каждая последующая строка — данные одной организации за указанный год.\n"
            '4. Организация в столбце "id_organization" указывается по наименованию и должна быть '
            'заранее добавлена в таблицу "Организации" за этот же год.\n'
            "5. Числовые поля могут содержать дробную часть (разделитель — точка или запятая).\n"
            '6. Столбец "gosudarstvennaya_podderska_molochnoy_otrasli" необязателен — если его нет '
            "или он пуст, значение принимается равным 0.",
        )
        info.configure(state=tk.DISABLED)

        columns = ("col", "desc", "example")
        tree = ttk.Treeview(self, columns=columns, height=9, show="headings")
        tree.heading("col", text="Название столбца (2-я строка)")
        tree.heading("desc", text="Что содержит")
        tree.heading("example", text="Пример")
        tree.column("col", width=320, anchor=tk.W)
        tree.column("desc", width=300, anchor=tk.W)
        tree.column("example", width=100, anchor=tk.CENTER)
        tree.tag_configure("odd", background="#ededed")
        tree.tag_configure("even", background="white")

        for idx, row in enumerate(IMPORT_EXAMPLE_ROWS):
            tree.insert("", tk.END, values=row, tags=("even" if idx % 2 else "odd",))
        tree.grid(row=2, column=0, padx=20, pady=(0, 10), sticky="ew")

        ctk.CTkButton(
            self,
            text="Сохранить шаблон Excel",
            command=lambda: _export_template_with_dialog(self),
        ).grid(row=3, column=0, padx=20, pady=(0, 15))


class ImportResultDialog(ctk.CTkToplevel):
    """Окно отображения итогов импорта из Excel."""

    def __init__(self, parent, summary: ImportSummary) -> None:
        super().__init__(parent)
        self.title("Результат импорта")
        center_window(self, 460, 360)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.grid_columnconfigure(0, weight=1)
        head = "Импорт завершён с замечаниями" if summary.errors else "Импорт успешно завершён"
        ctk.CTkLabel(self, text=head, font=("Arial", 16), anchor=tk.CENTER).grid(
            row=0, column=0, padx=20, pady=(15, 5), sticky="ew"
        )

        ctk.CTkLabel(
            self,
            text=(
                f"Добавлено организаций: {summary.inserted}\n"
                f"Пропущено (уже существуют): {summary.skipped}\n"
                f"Ошибок: {len(summary.errors)}"
            ),
            font=("Arial", 14),
            anchor=tk.CENTER,
        ).grid(row=1, column=0, padx=20, pady=(0, 10), sticky="ew")

        box = ctk.CTkTextbox(self, width=420, height=200, wrap="word", font=("Arial", 12))
        box.grid(row=2, column=0, padx=20, pady=(0, 10), sticky="ew")
        if summary.errors:
            box.insert("0.0", "Подробности:\n\n" + "\n".join(summary.errors))
        else:
            box.insert("0.0", "Все строки успешно добавлены в базу данных.")
        box.configure(state=tk.DISABLED)

        ctk.CTkButton(self, text="Закрыть", command=self.destroy).grid(
            row=3, column=0, padx=20, pady=(0, 15)
        )

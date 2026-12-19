"""Общие UI-компоненты, утилиты окон, Treeview, уведомления и диалоги."""

from __future__ import annotations

import os
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk
from typing import Any, Callable, Sequence

import customtkinter as ctk

from app.config import COLORS, get_column_display_name
from app.services.excel_io import ExcelIOError, export_table_to_excel


def center_window(window: tk.Misc, width: int, height: int) -> None:
    """Центрирует окно на экране с заданными размерами."""
    screen_width = window.winfo_screenwidth()
    screen_height = window.winfo_screenheight()
    center_x = max(0, int(screen_width / 2 - width / 2))
    center_y = max(0, int(screen_height / 2 - height / 2))
    window.geometry(f"{width}x{height}+{center_x}+{center_y}")


def open_file_externally(file_path: str | Path) -> None:
    """Открывает файл стандартным приложением ОС (кроссплатформенно)."""
    path_str = str(file_path)
    try:
        if sys.platform.startswith("win"):
            os.startfile(path_str)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path_str])
        else:
            subprocess.Popen(["xdg-open", path_str])
    except Exception:
        pass


class WindowRegistry:
    """Реестр открытых дочерних окон для предотвращения дубликатов."""

    def __init__(self) -> None:
        self._windows: dict[str, ctk.CTkToplevel] = {}

    def get(self, key: str) -> ctk.CTkToplevel | None:
        win = self._windows.get(key)
        if win is not None and win.winfo_exists():
            return win
        self._windows.pop(key, None)
        return None

    def open_or_focus(self, key: str, factory: Callable[[], ctk.CTkToplevel]) -> ctk.CTkToplevel:
        existing = self.get(key)
        if existing is not None:
            existing.focus()
            return existing
        window = factory()
        self._windows[key] = window
        return window

    def unregister(self, key: str) -> None:
        self._windows.pop(key, None)


def _sort_key(raw_value: str) -> tuple[int, Any]:
    """Ключ сортировки для Treeview: числа сортируются численно, строки — лексикографически."""
    text = str(raw_value).strip()
    try:
        return (0, float(text.replace(",", ".")))
    except ValueError:
        return (1, text.lower())


def sort_treeview_column(tree: ttk.Treeview, column: str, reverse: bool) -> None:
    """Сортирует строки Treeview по указанному столбцу с сохранением зебры."""
    items = tree.get_children("")
    data = [(_sort_key(tree.set(child, column)), child) for child in items]
    data.sort(key=lambda pair: pair[0], reverse=reverse)

    for index, (_, child) in enumerate(data):
        tree.move(child, "", index)
        tag = "table" if index % 2 == 0 else "table1"
        tree.item(child, tags=(tag,))

    tree.heading(column, command=lambda c=column: sort_treeview_column(tree, c, not reverse))


def populate_treeview(tree: ttk.Treeview, rows: Sequence[Sequence[Any]]) -> None:
    """Заполняет Treeview строками с чередующейся подсветкой."""
    for index, row in enumerate(rows):
        tags = ("table",) if index % 2 == 0 else ("table1",)
        tree.insert("", tk.END, values=list(row), tags=tags)


def configure_treeview_columns(
    tree: ttk.Treeview,
    column_names: Sequence[str],
    compact_width: int = 40,
    default_width: int = 200,
    grouping_mode: bool = False,
) -> None:
    """Настраивает заголовки, ширину и сортировку столбцов Treeview."""
    tree.tag_configure("table", background=COLORS["stripe_odd"])
    tree.tag_configure("table1", background=COLORS["stripe_even"])

    for col in column_names:
        display = get_column_display_name(col)
        tree.heading(
            col,
            text=display,
            command=lambda c=col: sort_treeview_column(tree, c, False),
        )
        if col in ("id", "god"):
            tree.column(col, width=compact_width, anchor=tk.W, stretch=tk.NO)
        elif grouping_mode:
            width = 250 if col == "Показатель" else 100
            tree.column(col, width=width, anchor=tk.CENTER, stretch=tk.NO)
        else:
            tree.column(col, width=default_width, anchor=tk.CENTER, stretch=tk.NO)


def export_treeview_with_dialog(
    parent: tk.Misc,
    header_lines: Sequence[str],
    tree: ttk.Treeview,
    selection: Sequence[str] | None = None,
) -> None:
    """Открывает диалог сохранения и экспортирует содержимое Treeview в Excel."""
    file_path = filedialog.asksaveasfilename(
        defaultextension=".xlsx",
        filetypes=[("Книга Excel", "*.xlsx"), ("All files", "*.*")],
        initialfile="Отчет по базе данных",
    )
    if not file_path:
        return

    item_ids = list(selection) if selection is not None else list(tree.get_children())
    rows = [tree.item(item_id)["values"] for item_id in item_ids]
    columns = list(tree["columns"])

    try:
        saved = export_table_to_excel(file_path, header_lines, columns, rows)
        open_file_externally(saved)
    except ExcelIOError as exc:
        show_error_dialog(parent, str(exc))


class ErrorDialog(ctk.CTkToplevel):
    """Модальное диалоговое окно отображения ошибки."""

    def __init__(self, parent: tk.Misc | None, message: str) -> None:
        super().__init__(parent)
        self.title("Ошибка")
        self.resizable(False, False)
        width = 300
        height = max(120, 80 + len(message.splitlines()) * 22)
        center_window(self, width, height)
        if parent is not None:
            self.transient(parent)
        self.grab_set()

        label = ctk.CTkLabel(
            self,
            text=message,
            font=("Arial", 14),
            anchor=tk.CENTER,
            wraplength=width - 40,
        )
        label.pack(expand=True, padx=20, pady=(18, 10))

        close_btn = ctk.CTkButton(self, width=90, text="Закрыть", command=self.destroy)
        close_btn.pack(pady=(0, 15))


def show_error_dialog(parent: tk.Misc | None, message: str) -> ErrorDialog:
    """Показывает модальное окно с текстом ошибки."""
    return ErrorDialog(parent, message)


class ConfirmDialog(ctk.CTkToplevel):
    """Модальный диалог подтверждения действия (Да / Нет)."""

    def __init__(
        self,
        parent: tk.Misc | None,
        callback: Callable[[bool], None],
        message: str = "Вы уверены?",
        width: int = 240,
        height: int = 120,
    ) -> None:
        super().__init__(parent)
        self.title("Подтверждение")
        self.resizable(False, False)
        center_window(self, width, height)
        if parent is not None:
            self.transient(parent)
        self.grab_set()

        self._callback = callback
        self.protocol("WM_DELETE_WINDOW", lambda: self._finish(False))

        label = ctk.CTkLabel(
            self,
            text=message,
            font=("Arial", 15),
            anchor=tk.CENTER,
            wraplength=width - 40,
        )
        label.pack(expand=True, padx=20, pady=(15, 10))

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=(0, 15))

        ctk.CTkButton(btn_frame, width=75, text="Да", command=lambda: self._finish(True)).pack(
            side="left", padx=8
        )
        ctk.CTkButton(btn_frame, width=75, text="Нет", command=lambda: self._finish(False)).pack(
            side="left", padx=8
        )

    def _finish(self, confirmed: bool) -> None:
        self.destroy()
        self._callback(confirmed)


def show_toast(
    parent: tk.Misc,
    message: str,
    level: str = "info",
    duration_ms: int = 2000,
) -> ctk.CTkToplevel:
    """Показывает компактное всплывающее уведомление по центру родительского окна."""
    palette = {
        "success": COLORS["primary"],
        "error": COLORS["danger"],
        "warning": COLORS["warning"],
        "info": COLORS["info"],
    }
    notification = ctk.CTkToplevel(parent)
    notification.title("")
    notification.overrideredirect(True)

    width, height = 300, 80
    x = parent.winfo_x() + (parent.winfo_width() // 2) - width // 2
    y = parent.winfo_y() + (parent.winfo_height() // 2) - height // 2
    notification.geometry(f"{width}x{height}+{x}+{y}")

    frame = ctk.CTkFrame(notification, fg_color=palette.get(level, COLORS["info"]), corner_radius=10)
    frame.pack(fill="both", expand=True)

    ctk.CTkLabel(
        frame,
        text=message,
        text_color="white",
        font=ctk.CTkFont(size=12, weight="bold"),
        wraplength=280,
    ).pack(expand=True, padx=10, pady=10)

    notification.after(duration_ms, lambda: notification.winfo_exists() and notification.destroy())
    return notification


def show_side_card(
    parent: tk.Misc,
    title: str,
    icon: str,
    accent_color: str,
    message_lines: Sequence[str],
    duration_ms: int = 6000,
    width: int = 380,
    top_offset: int = 170,
    styled_lines: bool = True,
) -> ctk.CTkToplevel:
    """Показывает информационную карточку (рекомендации / аномалии) в правой части родительского окна."""
    notification = ctk.CTkToplevel(parent)
    notification.title("")
    notification.overrideredirect(True)
    notification.configure(fg_color="white")
    notification.attributes("-topmost", True)

    height = 110 + len(message_lines) * 26
    x = parent.winfo_x() + parent.winfo_width() - width - 15
    y = parent.winfo_y() + top_offset
    notification.geometry(f"{width}x{height}+{x}+{y}")

    main_frame = ctk.CTkFrame(
        notification,
        fg_color="white",
        corner_radius=12,
        border_width=1,
        border_color=accent_color,
    )
    main_frame.pack(fill="both", expand=True, padx=2, pady=2)

    ctk.CTkFrame(main_frame, fg_color=accent_color, height=8, corner_radius=0).pack(fill="x")

    content = ctk.CTkFrame(main_frame, fg_color="white")
    content.pack(fill="both", expand=True, padx=15, pady=12)

    header = ctk.CTkFrame(content, fg_color="white")
    header.pack(fill="x")

    ctk.CTkLabel(header, text=icon, font=ctk.CTkFont(size=20), text_color=accent_color).pack(side="left")
    ctk.CTkLabel(
        header,
        text=title,
        font=ctk.CTkFont(size=14, weight="bold"),
        text_color=COLORS["text_dark"],
    ).pack(side="left", padx=(8, 0))

    ctk.CTkButton(
        header,
        text="✕",
        width=24,
        height=24,
        fg_color="transparent",
        hover_color="#f0f0f0",
        text_color="#999999",
        font=ctk.CTkFont(size=14),
        command=notification.destroy,
    ).pack(side="right")

    ctk.CTkFrame(content, fg_color=COLORS["border_light"], height=1).pack(fill="x", pady=(8, 10))

    text_frame = ctk.CTkFrame(content, fg_color="white")
    text_frame.pack(fill="both", expand=True)

    wrap = width - 50
    for line in message_lines:
        if line == "":
            ctk.CTkFrame(text_frame, height=5, fg_color="transparent").pack()
            continue
        if styled_lines and line.startswith("   "):
            font = ctk.CTkFont(size=11)
            color = COLORS["text_muted"]
        elif styled_lines:
            font = ctk.CTkFont(size=12, weight="bold")
            color = COLORS["text_dark"]
        else:
            font = ctk.CTkFont(size=12)
            color = COLORS["text_dark"]

        ctk.CTkLabel(
            text_frame,
            text=line,
            font=font,
            text_color=color,
            wraplength=wrap,
            justify="left",
        ).pack(anchor="w", pady=2)

    notification.after(duration_ms, lambda: notification.winfo_exists() and notification.destroy())
    return notification

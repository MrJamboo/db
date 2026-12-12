"""Точка входа настольного приложения анализа данных молочного скотоводства."""

from __future__ import annotations

from tkinter import ttk

import customtkinter as ctk

from app.config import DB_PATH
from app.database import Database
from app.ui.main_window import App


def run_app() -> None:
    """Инициализирует тему, соединение с БД и запускает главное окно приложения."""
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")

    db = Database(DB_PATH)
    app = App(db)

    style = ttk.Style()
    style.configure("GTreeview.Treeview", rowheight=40)

    app.mainloop()


if __name__ == "__main__":
    run_app()
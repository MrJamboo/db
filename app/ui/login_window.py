"""Опциональное окно авторизации (сохранено для совместимости)."""

from __future__ import annotations

import tkinter as tk
from typing import Callable

import customtkinter as ctk

from app.ui.widgets import center_window, show_error_dialog


class LoginWindow(ctk.CTk):
    """Простое окно авторизации перед запуском главного окна приложения."""

    def __init__(self, on_success: Callable[[], None]) -> None:
        super().__init__()
        self._on_success = on_success
        center_window(self, 250, 250)
        self.resizable(False, False)
        self.title("Авторизация")

        ctk.CTkLabel(self, text="Логин", anchor=tk.CENTER, font=("Arial", 18)).pack(
            pady=(35, 0), fill="both"
        )
        self.entry_login = ctk.CTkEntry(self)
        self.entry_login.pack(pady=(4, 0))

        ctk.CTkLabel(self, text="Пароль", anchor=tk.CENTER, font=("Arial", 18)).pack(
            pady=(7, 0), fill="both"
        )
        self.entry_password = ctk.CTkEntry(self, show="*")
        self.entry_password.pack(pady=(4, 0))

        ctk.CTkButton(
            self,
            text="Войти",
            anchor=tk.CENTER,
            font=("Arial", 14),
            width=80,
            text_color="black",
            fg_color="#dbdbdb",
            hover_color="#bdbdbd",
            command=self._check_login,
        ).pack(pady=(20, 0))

    def _check_login(self) -> None:
        if self.entry_login.get() == "a" and self.entry_password.get() == "1":
            self.destroy()
            self._on_success()
        else:
            show_error_dialog(self, "Введены неверные данные!")

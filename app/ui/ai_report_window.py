"""Окна прогресса и просмотра отчёта ИИ-анализа данных."""

from __future__ import annotations

import datetime
import threading
from tkinter import filedialog
from typing import Any, Sequence

import customtkinter as ctk

from app.services.ai_service import AIService
from app.ui.widgets import center_window, show_error_dialog, show_toast


class AIReportDialog(ctk.CTkToplevel):
    """Окно прогресса выполнения запроса к ИИ в фоновом потоке."""

    def __init__(
        self,
        parent,
        data: Sequence[Sequence[Any]],
        ai_service: AIService | None = None,
    ) -> None:
        super().__init__(parent)
        self.title("Анализ данных с AI")
        center_window(self, 600, 90)
        self.after(100, self.focus)
        self.grab_set()

        self._ai_service = ai_service or AIService()
        self._build_ui()
        self._start_analysis(data)

    def _build_ui(self) -> None:
        progress_frame = ctk.CTkFrame(self)
        progress_frame.pack(fill="x", padx=20, pady=12)

        self.status_label = ctk.CTkLabel(
            progress_frame,
            text="Начинаю анализ данных...",
            font=ctk.CTkFont(size=12),
        )
        self.status_label.pack(pady=(0, 6))

        self.progressbar = ctk.CTkProgressBar(progress_frame)
        self.progressbar.pack(fill="x")
        self.progressbar.set(0)

    def _safe_after(self, func, *args) -> None:
        if self.winfo_exists():
            self.after(0, lambda: self.winfo_exists() and func(*args))

    def _start_analysis(self, data: Sequence[Sequence[Any]]) -> None:
        self.progressbar.start()
        self.status_label.configure(text="🔄 Анализирую данные... Это может занять некоторое время")
        thread = threading.Thread(target=self._worker, args=(data,), daemon=True)
        thread.start()

    def _worker(self, data: Sequence[Sequence[Any]]) -> None:
        try:
            report = self._ai_service.analyze(
                data,
                status_callback=lambda msg: self._safe_after(self._set_status, msg),
            )
            self._safe_after(self._show_report, report)
        except Exception as exc:
            self._safe_after(self._show_error, str(exc))
        finally:
            self._safe_after(self._stop_progress)

    def _set_status(self, message: str) -> None:
        self.status_label.configure(text=message)

    def _stop_progress(self) -> None:
        self.progressbar.stop()
        self.progressbar.set(1.0)
        self.status_label.configure(text="✅ Анализ завершен!")

    def _show_report(self, report: str) -> None:
        self._stop_progress()
        self.grab_release()
        parent = self.master
        self.destroy()
        AIReportWindow(parent, report)

    def _show_error(self, error_message: str) -> None:
        self._stop_progress()
        self.grab_release()
        show_error_dialog(self, f"❌ Произошла ошибка:\n{error_message}")


class AIReportWindow(ctk.CTkToplevel):
    """Окно просмотра, копирования и сохранения сгенерированного ИИ-отчёта."""

    def __init__(self, parent, report_text: str) -> None:
        super().__init__(parent)
        self.title("Отчет AI")
        center_window(self, 1000, 800)
        self.after(100, self.focus)
        self.protocol("WM_DELETE_WINDOW", self.close_window)
        self._report_text = report_text
        self._build_ui()

    def _build_ui(self) -> None:
        container = ctk.CTkFrame(self)
        container.pack(fill="both", expand=True, padx=20, pady=20)

        header = ctk.CTkFrame(container, fg_color="transparent")
        header.pack(fill="x", pady=(0, 20))

        ctk.CTkLabel(
            header,
            text="📊 Отчет по анализу данных",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(side="left")

        buttons = ctk.CTkFrame(header, fg_color="transparent")
        buttons.pack(side="right")

        ctk.CTkButton(
            buttons,
            text="📋 Копировать",
            width=110,
            command=self._copy_to_clipboard,
        ).pack(side="left", padx=5)

        ctk.CTkButton(
            buttons,
            text="💾 Сохранить",
            width=110,
            command=self._save_report,
        ).pack(side="left", padx=5)

        self.report_textbox = ctk.CTkTextbox(
            container,
            wrap="word",
            font=ctk.CTkFont(size=12),
            activate_scrollbars=True,
        )
        self.report_textbox.pack(fill="both", expand=True, pady=(0, 20))
        self.report_textbox.insert("1.0", self._report_text)
        self.report_textbox.configure(state="disabled")

        bottom = ctk.CTkFrame(container, fg_color="transparent")
        bottom.pack(fill="x")

        ctk.CTkButton(
            bottom,
            text="Закрыть",
            width=150,
            height=40,
            command=self.close_window,
        ).pack(side="right")

    def _copy_to_clipboard(self) -> None:
        self.clipboard_clear()
        self.clipboard_append(self._report_text)
        show_toast(self, "✅ Текст скопирован в буфер обмена!", level="success")

    def _save_report(self) -> None:
        filename = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            initialfile=f"ai_report_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
        )
        if not filename:
            return
        try:
            with open(filename, "w", encoding="utf-8") as fh:
                fh.write(self.report_textbox.get("1.0", "end-1c"))
            show_toast(self, f"✅ Отчет сохранен в {filename}", level="success")
        except OSError as exc:
            show_toast(self, f"❌ Ошибка при сохранении: {exc}", level="error")

    def close_window(self) -> None:
        try:
            self.grab_release()
        except Exception:
            pass
        self.destroy()

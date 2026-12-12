"""Окна настройки и результатов корреляционно-регрессионного анализа."""

from __future__ import annotations

import textwrap
import tkinter as tk
from tkinter import ttk
from typing import Any, Sequence

import customtkinter as ctk
import matplotlib.pyplot as plt
import numpy as np
from CTkMessagebox import CTkMessagebox
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from scipy import stats

from app.config import (
    COLORS,
    CORRELATION_REGRESS_COLUMNS,
    TYPE_CORRELATION_REGRESS,
)
from app.services.analytics import AnalyticsService
from app.services.regression import (
    fit_multiple_regression,
    fit_pair_regression,
    format_multiple_report,
    format_pair_report,
    predict_multiple,
    predict_pair,
)
from app.ui.widgets import center_window


class CorrelationSetupDialog(ctk.CTkToplevel):
    """Окно выбора года, типа модели, зависимой переменной (Y) и факторов (X)."""

    def __init__(self, parent, analytics: AnalyticsService, years: Sequence[str]) -> None:
        super().__init__(parent)
        self.analytics = analytics
        self.years = list(years)

        self.title("Корреляционно-регрессионный анализ")
        self.resizable(False, False)
        self.transient(parent)
        center_window(self, 650, 810)
        self.grab_set()

        self._selected_y_index = 0
        self._radiobuttons: dict[int, ctk.CTkRadioButton] = {}
        self._checkboxes: dict[int, ctk.CTkCheckBox] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        top_bar = ctk.CTkFrame(self, fg_color=COLORS["bg_toolbar"], height=50, corner_radius=0)
        top_bar.grid(row=0, column=0, columnspan=5, sticky="we")
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(self, text="Год", font=("Arial", 14), bg_color=COLORS["bg_toolbar"]).place(x=15, y=12)
        self.year_combo = ctk.CTkComboBox(
            self, width=75, values=self.years, state="readonly", bg_color=COLORS["bg_toolbar"]
        )
        self.year_combo.place(x=50, y=12)
        if self.years:
            self.year_combo.set(self.years[0])

        ctk.CTkLabel(self, text="Вид", font=("Arial", 14), bg_color=COLORS["bg_toolbar"]).place(x=150, y=12)
        self.model_combo = ctk.CTkComboBox(
            self,
            width=150,
            values=list(TYPE_CORRELATION_REGRESS),
            state="readonly",
            bg_color=COLORS["bg_toolbar"],
        )
        self.model_combo.place(x=190, y=12)
        self.model_combo.set(TYPE_CORRELATION_REGRESS[0])

        ctk.CTkButton(
            self, width=85, text="Отмена", command=self.destroy, bg_color=COLORS["bg_toolbar"]
        ).place(x=460, y=12)
        ctk.CTkButton(
            self, width=85, text="Применить", command=self._run_analysis, bg_color=COLORS["bg_toolbar"]
        ).place(x=550, y=12)

        ctk.CTkLabel(self, text="Y", font=("Times New Roman", 20)).grid(
            row=1, column=0, columnspan=2, sticky="nsew"
        )
        ctk.CTkLabel(self, text="X", font=("Times New Roman", 20)).grid(
            row=1, column=2, columnspan=2, sticky="nsew"
        )

        self.radio_var = tk.IntVar(value=0)
        for idx, col_name in enumerate(CORRELATION_REGRESS_COLUMNS):
            wrapped = textwrap.fill(col_name, width=38)
            rb = ctk.CTkRadioButton(
                self,
                text=wrapped,
                variable=self.radio_var,
                value=idx,
                command=self._on_y_changed,
            )
            rb.grid(row=idx + 2, column=0, columnspan=2, padx=(15, 0), pady=(5, 0), sticky="w")
            self._radiobuttons[idx] = rb

            cb = ctk.CTkCheckBox(self, text=wrapped, onvalue=col_name, offvalue="")
            cb.grid(row=idx + 2, column=2, columnspan=2, padx=(15, 15), pady=(5, 0), sticky="w")
            self._checkboxes[idx] = cb

        self._checkboxes[0].configure(state=tk.DISABLED)

    def _on_y_changed(self) -> None:
        self._checkboxes[self._selected_y_index].configure(state=tk.NORMAL)
        self._selected_y_index = self.radio_var.get()
        self._checkboxes[self._selected_y_index].deselect()
        self._checkboxes[self._selected_y_index].configure(state=tk.DISABLED)

    def _run_analysis(self) -> None:
        y_names = [CORRELATION_REGRESS_COLUMNS[self.radio_var.get()]]
        x_names = [
            cb.get()
            for idx in range(len(CORRELATION_REGRESS_COLUMNS))
            if (cb := self._checkboxes[idx]).get()
        ]
        if not x_names:
            CTkMessagebox(title="Ошибка", message="Выберите хотя бы один X-показатель", icon="warning")
            return

        year = int(self.year_combo.get())
        model_type = self.model_combo.get()

        try:
            dataset = self.analytics.collect_correlation_data(x_names, y_names, year)
        except ValueError as exc:
            CTkMessagebox(title="Ошибка", message=str(exc), icon="warning")
            return

        for skipped in dataset.skipped_x:
            CTkMessagebox(
                title="Предупреждение",
                message=f"Нет данных для показателя: {skipped} за {year} год.\nЭтот показатель будет пропущен.",
                icon="warning",
            )

        if len(dataset.organizations) < 3:
            CTkMessagebox(
                title="Ошибка",
                message=(
                    f"Недостаточно данных для анализа (найдено {len(dataset.organizations)} организаций).\n"
                    "Требуется минимум 3 организации с полными данными."
                ),
                icon="warning",
            )
            return

        parent = self.master
        self.destroy()
        CorrelationAnalysisWindow(
            parent=parent,
            x_names=dataset.x_names,
            y_names=dataset.y_names,
            year=year,
            model_type=model_type,
            organizations=dataset.organizations,
            x_values_dict=dataset.x_values_dict,
            y_values_dict=dataset.y_values_dict,
        )


class CorrelationAnalysisWindow(ctk.CTkToplevel):
    """Окно результатов корреляционно-регрессионного анализа (отчёт, графики, данные, прогноз)."""

    def __init__(
        self,
        parent,
        x_names: Sequence[str],
        y_names: Sequence[str],
        year: int,
        model_type: str,
        organizations: Sequence[str],
        x_values_dict: dict[str, list[float]],
        y_values_dict: dict[str, list[float]],
    ) -> None:
        super().__init__(parent)
        self.title("Результаты корреляционно-регрессионного анализа")
        self.x_names = list(x_names)
        self.y_names = list(y_names)
        self.year = year
        self.model_type = model_type
        self.organizations = list(organizations)
        self.x_values_dict = x_values_dict
        self.y_values_dict = y_values_dict

        self.is_multiple = len(self.x_names) > 1
        self.is_pair = len(self.x_names) == 1 and len(self.y_names) >= 1

        center_window(self, 1400 if self.is_multiple else 1200, 800)
        self.after(100, self.focus)

        self.results: dict[str, dict[str, Any]] = {}
        self.regression_models: dict[str, dict[str, Any]] = {}
        self._canvases: list[FigureCanvasTkAgg] = []
        self.protocol("WM_DELETE_WINDOW", self.close_window)

        self._create_widgets()
        self._perform_analysis()

    def close_window(self) -> None:
        for canvas in self._canvases:
            try:
                fig = canvas.figure
                canvas.get_tk_widget().destroy()
                plt.close(fig)
            except Exception:
                pass
        self._canvases.clear()
        try:
            self.grab_release()
        except Exception:
            pass
        self.destroy()

    # -------------------- Интерфейс --------------------

    def _create_widgets(self) -> None:
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        results_frame = ctk.CTkFrame(self.notebook, fg_color="white")
        self.notebook.add(results_frame, text="📊 Результаты анализа")

        plots_frame = ctk.CTkFrame(self.notebook, fg_color="white")
        self.notebook.add(plots_frame, text="📈 Графики")
        self.plots_container = ctk.CTkScrollableFrame(plots_frame, fg_color="white")
        self.plots_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        data_frame = ctk.CTkFrame(self.notebook, fg_color="white")
        self.notebook.add(data_frame, text="📋 Исходные данные")

        pred_frame = ctk.CTkFrame(self.notebook, fg_color="white")
        self.notebook.add(pred_frame, text="🔮 Прогноз")
        self._create_prediction_widgets(pred_frame)

        results_scroll = ctk.CTkScrollableFrame(results_frame, fg_color="white")
        results_scroll.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.results_label = ctk.CTkLabel(
            results_scroll,
            text="",
            font=ctk.CTkFont(size=12),
            justify=tk.LEFT,
            wraplength=1100,
        )
        self.results_label.pack(anchor=tk.NW, padx=10, pady=10)

        self._create_data_table(data_frame)

    def _create_data_table(self, parent: ctk.CTkFrame) -> None:
        table_frame = ctk.CTkFrame(parent, fg_color="white")
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        columns = ["Организация"] + self.x_names + self.y_names
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=20)
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=150, anchor=tk.CENTER)

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

    def _fill_data_table(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        for idx, org in enumerate(self.organizations):
            row = [org]
            row.extend(self.x_values_dict[x_name][idx] for x_name in self.x_names)
            row.extend(self.y_values_dict[y_name][idx] for y_name in self.y_names)
            self.tree.insert("", tk.END, values=row)

    def _create_prediction_widgets(self, parent: ctk.CTkFrame) -> None:
        top = ctk.CTkFrame(parent, fg_color="white")
        top.pack(fill=tk.X, padx=20, pady=10)
        ctk.CTkLabel(top, text="Зависимая переменная (Y):").pack(side=tk.LEFT, padx=5)
        self.pred_y_combo = ctk.CTkComboBox(top, values=self.y_names, state="readonly", width=250)
        self.pred_y_combo.pack(side=tk.LEFT, padx=5)
        if self.y_names:
            self.pred_y_combo.set(self.y_names[0])

        input_frame = ctk.CTkFrame(parent, fg_color="white")
        input_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        self.x_entries: dict[str, ctk.CTkEntry] = {}
        for x_name in self.x_names:
            row = ctk.CTkFrame(input_frame, fg_color="white")
            row.pack(fill=tk.X, pady=5)
            ctk.CTkLabel(row, text=f"{x_name}:", width=220, anchor="w").pack(side=tk.LEFT, padx=5)
            ent = ctk.CTkEntry(row, width=200)
            ent.pack(side=tk.LEFT, padx=5)
            self.x_entries[x_name] = ent

        ctk.CTkButton(parent, text="Рассчитать прогноз", command=self._calculate_prediction).pack(pady=10)
        self.pred_output = ctk.CTkTextbox(parent, height=200, width=600)
        self.pred_output.pack(padx=20, pady=10, fill=tk.BOTH, expand=True)

    def _set_prediction_text(self, text: str) -> None:
        self.pred_output.delete("1.0", tk.END)
        self.pred_output.insert(tk.END, text)

    def _calculate_prediction(self) -> None:
        y_name = self.pred_y_combo.get()
        if not y_name:
            self._set_prediction_text("Выберите Y")
            return

        x_vals: list[float] = []
        for x_name in self.x_names:
            val_str = self.x_entries[x_name].get().strip().replace(",", ".")
            if not val_str:
                self._set_prediction_text(f"Введите значение для {x_name}")
                return
            try:
                x_vals.append(float(val_str))
            except ValueError:
                self._set_prediction_text(f"Некорректное число для {x_name}")
                return

        model_info = self.regression_models.get(y_name)
        if not model_info:
            self._set_prediction_text(f"Модель для {y_name} не найдена. Сначала выполните анализ.")
            return

        if self.is_pair:
            out = predict_pair(model_info, x_vals[0])
        else:
            out = predict_multiple(model_info, x_vals)
        self._set_prediction_text(out)

    # -------------------- Графики --------------------

    def _embed_plot(self, fig: Figure, pady: int = 10) -> None:
        canvas = FigureCanvasTkAgg(fig, self.plots_container)
        canvas.draw()
        canvas.get_tk_widget().pack(pady=pady, padx=10, fill=tk.BOTH, expand=True)
        self._canvases.append(canvas)

    def _plot_pair_regression(self, y_name: str, reg: dict[str, Any]) -> None:
        fig = Figure(figsize=(8, 6), facecolor="white")
        ax = fig.add_subplot(111)
        ax.set_facecolor("white")

        x = np.asarray(reg["x"], dtype=float)
        y = np.asarray(reg["y"], dtype=float)
        pred = np.asarray(reg["predictions"], dtype=float)
        order = np.argsort(x)

        ax.scatter(x, y, color=COLORS["primary"], s=80, alpha=0.7, label="Фактические данные", zorder=5)
        ax.plot(
            x[order],
            pred[order],
            color="#FF6B6B",
            linewidth=2.5,
            label=f"Регрессия: {reg['equation']}",
            zorder=10,
        )
        ax.set_xlabel(reg["x_name"], fontsize=12, fontweight="bold")
        ax.set_ylabel(y_name, fontsize=12, fontweight="bold")
        ax.set_title(
            f"Зависимость {y_name} от {reg['x_name']}\n"
            f"R² = {reg['r_squared']:.4f}, r = {reg['correlation']:.4f}",
            fontsize=14,
            fontweight="bold",
            pad=15,
        )
        ax.grid(True, alpha=0.3, linestyle="--")
        ax.legend(loc="best", fontsize=10)
        fig.tight_layout()
        self._embed_plot(fig)

    def _plot_multiple_diagnostic(self, reg: dict[str, Any]) -> None:
        fig = Figure(figsize=(8, 6), facecolor="white")
        ax = fig.add_subplot(111)
        ax.set_facecolor("white")

        y_true = np.asarray(reg["y_clean"], dtype=float)
        y_pred = np.asarray(reg["predictions"], dtype=float)
        ax.scatter(y_true, y_pred, color=COLORS["primary"], s=80, alpha=0.7)
        min_v = float(min(y_true.min(), y_pred.min()))
        max_v = float(max(y_true.max(), y_pred.max()))
        ax.plot([min_v, max_v], [min_v, max_v], "r--", linewidth=2)
        ax.set_xlabel("Фактические значения Y", fontsize=12, fontweight="bold")
        ax.set_ylabel("Предсказанные значения Y", fontsize=12, fontweight="bold")
        ax.set_title(f"Фактические vs Предсказанные\nR² = {reg['r_squared']:.4f}", fontsize=12, fontweight="bold")
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        self._embed_plot(fig, pady=15)

    def _plot_multiple_scatters(self, y_name: str) -> None:
        y = np.asarray(self.y_values_dict[y_name], dtype=float)
        for x_name in self.x_names:
            x = np.asarray(self.x_values_dict[x_name], dtype=float)
            mask = ~(np.isnan(x) | np.isnan(y))
            x_clean, y_clean = x[mask], y[mask]
            if len(x_clean) < 3:
                continue
            slope, intercept, r_val, _, _ = stats.linregress(x_clean, y_clean)
            fig = Figure(figsize=(7, 5), facecolor="white")
            ax = fig.add_subplot(111)
            ax.set_facecolor("white")
            ax.scatter(x_clean, y_clean, color=COLORS["primary"], s=60, alpha=0.7, label="Данные")
            x_sorted = np.sort(x_clean)
            ax.plot(
                x_sorted,
                slope * x_sorted + intercept,
                color="#FF6B6B",
                linewidth=2,
                label=f"Линейный тренд: Y = {slope:.2f}·X + {intercept:.2f}\nR² = {r_val ** 2:.3f}",
            )
            ax.set_xlabel(x_name, fontsize=11, fontweight="bold")
            ax.set_ylabel(y_name, fontsize=11, fontweight="bold")
            ax.set_title(f"Зависимость {y_name} от {x_name}", fontsize=12, fontweight="bold")
            ax.grid(True, alpha=0.3)
            ax.legend(fontsize=9)
            fig.tight_layout()
            self._embed_plot(fig)

    # -------------------- Выполнение анализа --------------------

    def _perform_analysis(self) -> None:
        if len(self.organizations) < 3:
            self.results_label.configure(
                text="⚠️ Недостаточно данных для проведения анализа.\n"
                "Требуется минимум 3 организации с полными данными."
            )
            return

        blocks = [
            f"{'=' * 80}\nКОРРЕЛЯЦИОННО-РЕГРЕССИОННЫЙ АНАЛИЗ\nГод: {self.year}"
        ]

        if self.is_pair:
            x_name = self.x_names[0]
            blocks.append(
                f"Тип анализа: ПАРНАЯ РЕГРЕССИЯ\nТип модели: {self.model_type}\n"
                f"Зависимая переменная (Y): {self.y_names[0]}\n"
                f"Независимая переменная (X): {x_name}\n{'=' * 80}\n"
            )
            for y_name in self.y_names:
                try:
                    reg = fit_pair_regression(
                        x_name, y_name, self.x_values_dict[x_name], self.y_values_dict[y_name], self.model_type
                    )
                except ValueError as exc:
                    blocks.append(f"⚠️ Ошибка расчёта для Y = {y_name}: {exc}\n")
                    continue
                self.results[y_name] = reg
                self.regression_models[y_name] = reg
                blocks.append(format_pair_report(reg))
                self._plot_pair_regression(y_name, reg)

        elif self.is_multiple:
            blocks.append(
                f"Тип анализа: МНОЖЕСТВЕННАЯ РЕГРЕССИЯ\nТип модели: {self.model_type}\n"
                f"Зависимая переменная (Y): {self.y_names[0]}\n"
                f"Независимые переменные (X): {', '.join(self.x_names)}\n{'=' * 80}\n"
            )
            for y_name in self.y_names:
                reg = fit_multiple_regression(
                    self.x_names, y_name, self.x_values_dict, self.y_values_dict[y_name], self.model_type
                )
                if reg is None:
                    blocks.append(
                        f"⚠️ Для Y = {y_name} недостаточно данных для множественной регрессии\n"
                    )
                    continue
                self.results[y_name] = reg
                self.regression_models[y_name] = reg
                blocks.append(format_multiple_report(reg))
                self._plot_multiple_diagnostic(reg)
                self._plot_multiple_scatters(y_name)

        self.results_label.configure(text="\n".join(blocks))
        self._fill_data_table()

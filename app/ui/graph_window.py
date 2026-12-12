"""Окно отображения столбчатой и круговой диаграмм с ИИ-анализом."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any, Sequence

import customtkinter as ctk
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from app.config import COLORS
from app.ui.ai_report_window import AIReportDialog
from app.ui.widgets import center_window


class GraphWindow(ctk.CTkToplevel):
    """Окно визуализации одного показателя группировки (столбчатая или круговая диаграмма)."""

    def __init__(
        self,
        parent,
        x_categories: Sequence[Any],
        y_values: Sequence[Any],
        diagram_type: int,
        table_title: str,
    ) -> None:
        super().__init__(parent)
        self.title("График")
        center_window(self, 1000, 700)
        self.after(100, self.focus)

        self._table_header = [f'Данные по таблице "{table_title}"']
        self._canvas: FigureCanvasTkAgg | None = None
        self.protocol("WM_DELETE_WINDOW", self.close_window)

        container = ttk.Frame(self)
        container.pack(fill=tk.BOTH, expand=True)

        ai_button = ctk.CTkButton(
            container,
            text="🤖 Анализ ИИ",
            font=("Arial", 14, "bold"),
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            width=150,
            height=35,
            corner_radius=8,
            command=lambda: AIReportDialog(self, [self._table_header, list(x_categories), list(y_values)]),
        )
        ai_button.pack(side=tk.TOP, padx=10, pady=6, anchor="e")

        self.chart_frame = ttk.Frame(container)
        self.chart_frame.pack(fill=tk.BOTH, expand=True)

        if diagram_type == 1:
            self._render_bar_chart(x_categories, y_values)
        elif diagram_type == 2:
            self._render_pie_chart(x_categories, y_values)

    def _embed_figure(self, fig: Figure) -> None:
        self._clear_canvas()
        canvas = FigureCanvasTkAgg(fig, self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self._canvas = canvas

    def _clear_canvas(self) -> None:
        if self._canvas is not None:
            try:
                fig = self._canvas.figure
                self._canvas.get_tk_widget().destroy()
                plt.close(fig)
            except Exception:
                pass
            self._canvas = None

    def _render_bar_chart(self, x_categories: Sequence[Any], y_values: Sequence[Any]) -> None:
        numeric_values = [float(val) for val in y_values[1:]]
        labels = list(x_categories[1:])

        fig = Figure(figsize=(10, 6), dpi=100)
        ax = fig.add_subplot(111)

        colors = plt.cm.viridis(np.linspace(0, 1, max(1, len(labels))))
        bars = ax.bar(labels, numeric_values, color=colors)

        ax.set_title(str(y_values[0]), fontsize=14, fontweight="bold")
        ax.set_ylabel("Значение", fontsize=12)
        ax.set_xlabel(str(x_categories[0]), fontsize=12)
        ax.tick_params(axis="x", rotation=45)
        ax.grid(axis="y", alpha=0.3)

        for bar, value in zip(bars, numeric_values):
            height = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                height + 0.1,
                f"{value:.1f}",
                ha="center",
                va="bottom",
                fontweight="bold",
            )

        max_value = max(numeric_values) if numeric_values else 1.0
        ax.set_ylim(0, max(1.0, max_value * 1.2))
        fig.tight_layout()
        self._embed_figure(fig)

    def _render_pie_chart(self, x_categories: Sequence[Any], y_values: Sequence[Any]) -> None:
        numeric_values = [float(val) for val in y_values[1:]]
        labels = list(x_categories[1:])
        total = sum(numeric_values)

        fig = Figure(figsize=(12, 8), dpi=100)
        ax = fig.add_subplot(111)

        if total <= 0:
            ax.text(0.5, 0.5, "Нет положительных данных для отображения", ha="center", va="center", fontsize=14)
            ax.axis("off")
            self._embed_figure(fig)
            return

        colors = plt.cm.Set3(np.linspace(0, 1, max(1, len(labels))))
        wedges, _ = ax.pie(numeric_values, labels=None, colors=colors, startangle=90)

        bbox_props = dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8, edgecolor="gray")
        for wedge, value in zip(wedges, numeric_values):
            percent = (value / total) * 100.0
            if percent > 0:
                ang_rad = np.deg2rad((wedge.theta2 + wedge.theta1) / 2.0)
                x = float(np.cos(ang_rad))
                y = float(np.sin(ang_rad))
                ax.annotate(
                    f"{percent:.1f}%",
                    xy=(x, y),
                    xycoords="data",
                    xytext=(1.4 * x, 1.4 * y),
                    textcoords="data",
                    bbox=bbox_props,
                    horizontalalignment="left" if x > 0 else "right",
                    verticalalignment="center",
                    fontsize=9,
                    fontweight="bold",
                    arrowprops=dict(
                        arrowstyle="-",
                        connectionstyle="arc3,rad=0.1",
                        color="gray",
                        alpha=0.6,
                        linewidth=1,
                    ),
                )

        legend_labels = [
            f"{zone}: {value:,.0f} ({(value / total) * 100:.1f}%)"
            for zone, value in zip(labels, numeric_values)
        ]
        ax.legend(
            wedges,
            legend_labels,
            title=str(x_categories[0]),
            loc="center left",
            bbox_to_anchor=(1, 0, 0.5, 1),
            fontsize=9,
        )
        ax.set_title(str(y_values[0]), fontsize=14, fontweight="bold", pad=40)
        fig.tight_layout()
        self._embed_figure(fig)

    def close_window(self) -> None:
        self._clear_canvas()
        self.destroy()

"""Интерактивный дашборд аналитики с рекомендациями и ИИ-отчётом."""

from __future__ import annotations

from typing import Any, Sequence

import customtkinter as ctk
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from app.config import (
    COLORS,
    GROUP_MODULE_ROWS_1,
    GROUP_MODULE_ROWS_2,
    GROUP_MODULE_TITLES,
)
from app.services.analytics import AnalyticsService
from app.ui.ai_report_window import AIReportDialog
from app.ui.widgets import center_window, show_side_card, show_toast

CHART_TYPES: tuple[str, ...] = ("Столбчатая", "Линейная", "Точечная", "Круговая")

RELATED_METRICS: dict[str, str] = {
    "Производственная себестоимость 1 ц молока (руб.)": "Средняя цена реализации 1 ц молока (руб.)",
    "Средняя цена реализации 1 ц молока (руб.)": "Производственная себестоимость 1 ц молока (руб.)",
    "Удельный вес группы по поголовью молочного стада (%)": "Удельный вес группы по производству молока (%)",
    "Удельный вес группы по производству молока (%)": "Удельный вес группы по поголовью молочного стада (%)",
    "Среднегодовой удой на 1 корову (кг/гол.)": "Средние затраты на одну корову в год (тыс. руб.)",
    "Средние затраты на одну корову в год (тыс. руб.)": "Среднегодовой удой на 1 корову (кг/гол.)",
    "Валовая рентабельность реализованного молока (%)": "Производственная себестоимость 1 ц молока (руб.)",
    "Получено прибыли от реализации 1 ц молока (руб.)": "Производственная себестоимость 1 ц молока (руб.)",
    "Уровень товарности (%)": "Производство молока в среднем на 1 хозяйство (ц)",
    "Поголовье коров в среднем на 1 хозяйство (гол.)": "Производство молока в среднем на 1 хозяйство (ц)",
    "Удельный вес группы по сумме полученной государственной поддержки (%)": (
        "Удельный вес группы по производству молока (%)"
    ),
}


def get_chart_recommendation(metric: str) -> tuple[str | None, str | None]:
    """Подбирает рекомендуемый тип диаграммы для выбранного показателя."""
    lower = metric.lower()
    if "удельный" in lower or "доля" in lower:
        return "Круговая", "Для отображения удельных весов и процентных долей рекомендуется круговая диаграмма."
    if any(k in lower for k in ("среднее", "в среднем", "на 1 хозяйство", "средняя")):
        return "Столбчатая", "Для сравнения средних значений между группами удобнее всего столбчатая диаграмма."
    if any(k in lower for k in ("рентабельность", "прибыль", "себестоимость", "затраты")):
        return "Точечная", "Для выявления взаимосвязи между показателями рекомендуется точечная диаграмма."
    if "количество хозяйств" in lower:
        return "Столбчатая", "Для сравнения количества хозяйств по группам удобна столбчатая диаграмма."
    if any(k in lower for k in ("поголовье", "производство молока", "удой", "приплод")):
        return "Столбчатая", "Для наглядного сравнения объёмных показателей между группами рекомендуется столбчатая диаграмма."
    if "товарность" in lower:
        return "Линейная", "Для анализа динамики уровня товарности рекомендуется линейная диаграмма (при наличии данных по годам)."
    if "государственной поддержки" in lower:
        return "Столбчатая", "Для сравнения объёмов государственной поддержки по группам удобна столбчатая диаграмма."
    if "группировочного признака" in lower:
        return "Столбчатая", "Для отображения распределения группировочного признака рекомендуется столбчатая диаграмма."
    return None, None


class DashboardWindow(ctk.CTkToplevel):
    """Окно конструктора интерактивного дашборда по таблицам группировок."""

    def __init__(self, parent, analytics: AnalyticsService, years: Sequence[str]) -> None:
        super().__init__(parent)
        self.analytics = analytics
        self.available_tables = GROUP_MODULE_TITLES
        self.current_table = GROUP_MODULE_TITLES[0]
        self.available_years = list(years)
        self.current_year = self.available_years[0] if self.available_years else "2022"

        self.headers: tuple[str, ...] = GROUP_MODULE_ROWS_1
        self.table_data: list[list[Any]] = []
        self.graphs: list[dict[str, Any]] = []
        self._next_graph_id = 0
        self._canvases: list[FigureCanvasTkAgg] = []
        self._active_notifications: list[ctk.CTkToplevel] = []
        self._last_recommendation_metric: str | None = None

        self.title("📊 Дашборд аналитики")
        self.configure(fg_color="white")
        self.after(100, self.focus)
        self.update_idletasks()
        center_window(self, 1300, 850)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._create_header()
        self._create_control_panel()
        self._create_dashboard_area()
        self.protocol("WM_DELETE_WINDOW", self.close_window)

    # -------------------- Построение интерфейса --------------------

    def _create_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="white", height=60)
        header.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 0))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="📊 Дашборд аналитики",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=COLORS["text_dark"],
        ).grid(row=0, column=0, padx=10, pady=10, sticky="w")

        selector = ctk.CTkFrame(header, fg_color="white")
        selector.grid(row=0, column=1, padx=10, pady=10, sticky="e")

        ctk.CTkButton(
            selector,
            text="🤖 Анализ ИИ",
            font=("Arial", 14, "bold"),
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            width=150,
            height=35,
            corner_radius=8,
            command=self._open_ai_report,
        ).pack(side="left", padx=(0, 30))

        combo_style = dict(
            state="readonly",
            fg_color="white",
            border_color=COLORS["border"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
        )

        ctk.CTkLabel(
            selector, text="Таблица:", font=ctk.CTkFont(size=12, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(side="left", padx=(0, 5))

        self.table_var = ctk.StringVar(value=self.current_table)
        self.table_combo = ctk.CTkComboBox(
            selector,
            values=list(self.available_tables),
            variable=self.table_var,
            width=200,
            command=self._on_table_change,
            **combo_style,
        )
        self.table_combo.pack(side="left", padx=(0, 15))

        ctk.CTkLabel(
            selector, text="Год:", font=ctk.CTkFont(size=12, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(side="left", padx=(0, 5))

        self.year_var = ctk.StringVar(value=self.current_year)
        self.year_combo = ctk.CTkComboBox(
            selector,
            values=self.available_years,
            variable=self.year_var,
            width=100,
            command=self._on_year_change,
            **combo_style,
        )
        self.year_combo.pack(side="left", padx=(0, 15))

        ctk.CTkLabel(
            selector,
            text="Количество групп:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLORS["text_dark"],
        ).pack(side="left", padx=(0, 5))

        self.interval_entry = ctk.CTkEntry(
            selector, width=120, fg_color="white", border_color=COLORS["border"]
        )
        self.interval_entry.pack(side="left")

    def _create_control_panel(self) -> None:
        control = ctk.CTkFrame(self, fg_color="white", border_width=1, border_color=COLORS["border_light"])
        control.grid(row=1, column=0, sticky="ew", padx=10, pady=10)
        control.grid_columnconfigure(1, weight=1)

        combo_style = dict(
            state="readonly",
            fg_color="white",
            border_color=COLORS["border"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
        )

        ctk.CTkLabel(
            control, text="Показатель:", font=ctk.CTkFont(size=12), text_color=COLORS["text_dark"]
        ).grid(row=0, column=0, padx=5, pady=10, sticky="w")

        self.metric_var = ctk.StringVar(value=self.headers[0] if self.headers else "")
        self.metric_combo = ctk.CTkComboBox(
            control,
            values=list(self.headers),
            variable=self.metric_var,
            command=self._on_metric_change,
            width=400,
            **combo_style,
        )
        self.metric_combo.grid(row=0, column=1, padx=5, pady=10, sticky="ew")

        ctk.CTkLabel(
            control, text="Тип графика:", font=ctk.CTkFont(size=12), text_color=COLORS["text_dark"]
        ).grid(row=0, column=2, padx=5, pady=10, sticky="w")

        self.chart_type = ctk.StringVar(value=CHART_TYPES[0])
        ctk.CTkComboBox(
            control, values=list(CHART_TYPES), variable=self.chart_type, width=150, **combo_style
        ).grid(row=0, column=3, padx=5, pady=10)

        ctk.CTkButton(
            control,
            text="➕ Добавить график",
            command=self._add_graph,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            width=150,
            height=35,
            corner_radius=5,
            text_color="white",
            font=ctk.CTkFont(size=12, weight="bold"),
        ).grid(row=0, column=4, padx=10, pady=10)

        ctk.CTkButton(
            control,
            text="🗑️ Очистить все",
            command=self._clear_all_graphs,
            fg_color=COLORS["danger"],
            hover_color=COLORS["danger_hover"],
            width=150,
            height=35,
            corner_radius=5,
            text_color="white",
            font=ctk.CTkFont(size=12, weight="bold"),
        ).grid(row=0, column=5, padx=5, pady=10)

        ctk.CTkLabel(
            control, text="Колонок:", font=ctk.CTkFont(size=12), text_color=COLORS["text_dark"]
        ).grid(row=0, column=6, padx=5, pady=10, sticky="w")

        self.columns_var = ctk.StringVar(value="2")
        ctk.CTkComboBox(
            control,
            values=["1", "2", "3", "4"],
            variable=self.columns_var,
            width=80,
            command=self._update_grid_config,
            fg_color="white",
            border_color=COLORS["border"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
        ).grid(row=0, column=7, padx=5, pady=10)

        ctk.CTkButton(
            control,
            text="✖ Закрыть",
            command=self.close_window,
            fg_color=COLORS["neutral"],
            hover_color=COLORS["neutral_hover"],
            width=100,
            height=35,
            corner_radius=5,
            text_color="white",
            font=ctk.CTkFont(size=12, weight="bold"),
        ).grid(row=0, column=8, padx=10, pady=10)

    def _create_dashboard_area(self) -> None:
        container = ctk.CTkFrame(self, fg_color="white")
        container.grid(row=2, column=0, sticky="nsew", padx=10, pady=(0, 10))
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        self.dashboard_area = ctk.CTkScrollableFrame(
            container,
            fg_color="white",
            scrollbar_button_color=COLORS["primary"],
            scrollbar_button_hover_color=COLORS["primary_hover"],
        )
        self.dashboard_area.grid(row=0, column=0, sticky="nsew")

        self.graphs_container = ctk.CTkFrame(self.dashboard_area, fg_color="white")
        self.graphs_container.pack(fill="both", expand=True)
        self._show_empty_dashboard()

    # -------------------- Обработчики событий --------------------

    def _clear_active_notifications(self) -> None:
        for notif in self._active_notifications:
            try:
                if notif.winfo_exists():
                    notif.destroy()
            except Exception:
                pass
        self._active_notifications.clear()

    def _clear_canvases(self) -> None:
        for canvas in self._canvases:
            try:
                fig = canvas.figure
                canvas.get_tk_widget().destroy()
                plt.close(fig)
            except Exception:
                pass
        self._canvases.clear()

    def _on_table_change(self, choice: str) -> None:
        self.current_table = choice
        self._last_recommendation_metric = None
        self._clear_active_notifications()
        show_toast(self, f"Выбрана таблица: {choice}", level="info")

        self.headers = GROUP_MODULE_ROWS_1 if choice == GROUP_MODULE_TITLES[0] else GROUP_MODULE_ROWS_2
        self.metric_combo.configure(values=list(self.headers))
        if self.headers:
            self.metric_var.set(self.headers[0])
            self.metric_combo.set(self.headers[0])

    def _on_year_change(self, choice: str) -> None:
        self.current_year = choice
        self._last_recommendation_metric = None
        show_toast(self, f"Выбран {choice} год", level="info")

    def _on_metric_change(self, choice: str) -> None:
        if not choice or self._last_recommendation_metric == choice:
            return
        lines = self._build_recommendation_lines(choice)
        if lines:
            notif = show_side_card(
                self,
                title="Рекомендация",
                icon="💡",
                accent_color=COLORS["primary"],
                message_lines=lines,
                duration_ms=6000,
            )
            self._active_notifications.append(notif)
            self._last_recommendation_metric = choice

    def _build_recommendation_lines(self, metric: str) -> list[str] | None:
        chart_type, chart_msg = get_chart_recommendation(metric)
        related = RELATED_METRICS.get(metric)
        if not chart_type and not related:
            return None

        lines: list[str] = []
        if chart_type and chart_msg:
            lines.append(f"📊 Рекомендуемый тип диаграммы: {chart_type}")
            lines.append(f"   {chart_msg}")

        if related and related not in {g["metric"] for g in self.graphs}:
            lines.append("")
            lines.append("🔗 Связанный показатель:")
            lines.append(f"   {related}")
            lines.append("   (для более глубокого анализа)")

        return lines or None

    def _open_ai_report(self) -> None:
        if not self.graphs:
            show_toast(self, "Нет доступных графиков", level="error")
            return
        payload: list[list[Any]] = []
        for item in self.graphs:
            payload.append([f'Данные по таблице "{item["table"]}":'])
            payload.append([f'Показатели за {item["year"]} год'] + item["categories"])
            payload.append([item["metric"]] + [str(v) for v in item["values"]])
        AIReportDialog(self, payload)

    def _show_empty_dashboard(self) -> None:
        empty = ctk.CTkFrame(self.graphs_container, fg_color="white")
        empty.pack(expand=True, fill="both")
        ctk.CTkLabel(
            empty, text="📊", font=ctk.CTkFont(size=72), text_color=COLORS["text_dark"]
        ).pack(expand=True, pady=(100, 10))
        ctk.CTkLabel(
            empty,
            text=(
                "Дашборд пуст\n\n"
                "Выберите показатели и нажмите 'Добавить график'\n\n"
                f"Таблица: {self.current_table}, Год: {self.current_year}"
            ),
            font=ctk.CTkFont(size=16),
            justify="center",
            text_color=COLORS["text_muted"],
        ).pack(expand=True, pady=10)

    def _update_grid_config(self, *_args) -> None:
        self._clear_canvases()
        self.graphs_container.destroy()
        self.graphs_container = ctk.CTkFrame(self.dashboard_area, fg_color="white")
        self.graphs_container.pack(fill="both", expand=True)
        if not self.graphs:
            self._show_empty_dashboard()
        else:
            self._refresh_graphs_display()

    def _add_graph(self) -> None:
        try:
            groups_count = int(self.interval_entry.get().strip())
            if groups_count <= 0:
                raise ValueError
        except ValueError:
            show_toast(self, "Укажите корректное количество групп", level="error")
            return

        try:
            self.headers, self.table_data = self.analytics.build_dashboard_table(
                self.table_combo.get(), groups_count, int(self.year_var.get())
            )
        except ValueError as exc:
            show_toast(self, str(exc), level="error")
            return

        metric = self.metric_var.get()
        if not metric:
            show_toast(self, "Выберите показатель", level="warning")
            return

        try:
            metric_index = self.headers.index(metric) + 1
        except ValueError:
            show_toast(self, "Показатель не найден", level="error")
            return

        categories = [row[0] for row in self.table_data]
        values = [row[metric_index] for row in self.table_data]

        self.graphs.append(
            {
                "id": self._next_graph_id,
                "metric": metric,
                "chart_type": self.chart_type.get(),
                "categories": categories,
                "values": values,
                "table": self.current_table,
                "year": self.current_year,
            }
        )
        self._next_graph_id += 1
        self._refresh_graphs_display()
        show_toast(self, f"График '{metric}' добавлен", level="success")

    def _refresh_graphs_display(self) -> None:
        if not hasattr(self, "graphs_container") or not self.graphs_container.winfo_exists():
            return
        self._clear_canvases()
        for widget in self.graphs_container.winfo_children():
            widget.destroy()

        if not self.graphs:
            self._show_empty_dashboard()
            return

        try:
            columns = max(1, int(self.columns_var.get()))
        except ValueError:
            columns = 2

        rows = (len(self.graphs) + columns - 1) // columns
        for col in range(columns):
            self.graphs_container.grid_columnconfigure(col, weight=1, uniform="graph")
        for row in range(rows):
            self.graphs_container.grid_rowconfigure(row, weight=1)

        for idx, graph in enumerate(self.graphs):
            row, col = divmod(idx, columns)
            card = ctk.CTkFrame(
                self.graphs_container,
                fg_color="white",
                border_width=1,
                border_color=COLORS["border_light"],
                corner_radius=8,
            )
            card.grid(row=row, column=col, padx=5, pady=5, sticky="nsew")

            bar = ctk.CTkFrame(card, fg_color="#f8f9fa", height=35, corner_radius=0)
            bar.pack(fill="x")
            bar.pack_propagate(False)

            ctk.CTkLabel(
                bar,
                text=f"[{graph['table']}, {graph['year']} г.]",
                font=ctk.CTkFont(size=10, weight="bold"),
                text_color=COLORS["primary"],
            ).pack(side="left", padx=(10, 5))

            ctk.CTkButton(
                bar,
                text="✖",
                width=25,
                height=25,
                fg_color="transparent",
                hover_color="#ffeeee",
                text_color=COLORS["danger"],
                font=ctk.CTkFont(size=14, weight="bold"),
                command=lambda gid=graph["id"]: self._remove_graph(gid),
            ).pack(side="right", padx=5)

            self._render_graph_widget(card, graph)

    def _render_graph_widget(self, parent_frame: ctk.CTkFrame, graph: dict[str, Any]) -> None:
        plt.style.use("default")
        fig = Figure(figsize=(5, 4), dpi=80, facecolor="white")
        ax = fig.add_subplot(111, facecolor="white")

        dark = COLORS["text_dark"]
        for spine in ax.spines.values():
            spine.set_color(dark)
        ax.xaxis.label.set_color(dark)
        ax.yaxis.label.set_color(dark)
        ax.title.set_color(dark)
        ax.tick_params(axis="x", colors=dark)
        ax.tick_params(axis="y", colors=dark)

        categories = graph["categories"]
        values = graph["values"]
        chart_type = graph["chart_type"]
        title_text = f"{graph['metric']}\n({graph['table']}, {graph['year']} г.)"

        if chart_type == "Столбчатая":
            x = range(len(categories))
            colors = plt.cm.viridis(np.linspace(0.2, 0.8, max(1, len(categories))))
            bars = ax.bar(x, values, color=colors)
            ax.set_xticks(list(x))
            ax.set_xticklabels(categories, rotation=45, ha="right", fontsize=10)
            for bar, val in zip(bars, values):
                if val > 0:
                    ax.text(
                        bar.get_x() + bar.get_width() / 2.0,
                        bar.get_height(),
                        f"{val:.1f}",
                        ha="center",
                        va="bottom",
                        fontsize=9,
                        color=dark,
                    )
            ax.set_title(title_text, fontsize=10, fontweight="bold", pad=8, color=dark)

        elif chart_type == "Линейная":
            x = range(len(categories))
            ax.plot(x, values, "o-", linewidth=2, markersize=6, color=COLORS["primary"])
            ax.set_xticks(list(x))
            ax.set_xticklabels(categories, rotation=45, ha="right", fontsize=10)
            ax.grid(True, alpha=0.3, color=COLORS["border"])
            for i, val in enumerate(values):
                if val > 0:
                    ax.text(i, val, f"{val:.1f}", ha="center", va="bottom", fontsize=7, color=dark)
            ax.set_title(title_text, fontsize=10, fontweight="bold", pad=8, color=dark)

        elif chart_type == "Точечная":
            x = range(len(values))
            scatter = ax.scatter(x, values, s=80, c=values, cmap="plasma", alpha=0.7)
            ax.set_xticks(list(x))
            ax.set_xticklabels(categories, rotation=45, ha="right", fontsize=10)
            ax.grid(True, alpha=0.3, color=COLORS["border"])
            cbar = fig.colorbar(scatter, ax=ax, shrink=0.8)
            cbar.ax.yaxis.set_tick_params(color=dark)
            cbar.outline.set_edgecolor(dark)
            ax.set_title(title_text, fontsize=10, fontweight="bold", pad=8, color=dark)

        elif chart_type == "Круговая":
            pie_pairs = [(cat, val) for cat, val in zip(categories, values) if val > 0]
            if pie_pairs:
                pie_labels, pie_values = zip(*pie_pairs)
                fig.set_size_inches(6.5, 4.5)
                wedges, _, autotexts = ax.pie(
                    pie_values,
                    labels=None,
                    autopct="%1.1f%%",
                    startangle=90,
                    pctdistance=0.8,
                    textprops={"fontsize": 8, "color": "white", "weight": "bold"},
                )
                for autotext in autotexts:
                    autotext.set_color("white")
                    autotext.set_fontweight("bold")

                total = sum(pie_values)
                legend_labels = [
                    f"{label}: {val:.1f} ({val / total * 100:.1f}%)"
                    for label, val in zip(pie_labels, pie_values)
                ]
                ax.legend(
                    wedges,
                    legend_labels,
                    loc="center left",
                    bbox_to_anchor=(1, 0.5),
                    fontsize=7,
                    frameon=True,
                    fancybox=True,
                    shadow=True,
                )
                fig.suptitle(title_text, fontsize=10, fontweight="bold", x=0.5, y=0.98)
                ax.axis("equal")
                fig.subplots_adjust(left=0.05, right=0.78, top=0.90, bottom=0.08)

        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, parent_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=5, pady=5)
        self._canvases.append(canvas)

    def _remove_graph(self, graph_id: int) -> None:
        self.graphs = [g for g in self.graphs if g["id"] != graph_id]
        self._refresh_graphs_display()
        show_toast(self, "График удален", level="info")

    def _clear_all_graphs(self) -> None:
        if self.graphs:
            self.graphs.clear()
            self._refresh_graphs_display()
            show_toast(self, "Все графики удалены", level="info")

    def close_window(self) -> None:
        self._clear_active_notifications()
        self._clear_canvases()
        try:
            self.grab_release()
        except Exception:
            pass
        self.destroy()

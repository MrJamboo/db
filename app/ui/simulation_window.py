"""Окно сценарного моделирования «Что-если» и оптимизации господдержки."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING, Any, Sequence

import customtkinter as ctk
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from app.config import COLORS
from app.services.simulation import (
    PRESETS,
    SCOPE_ALL,
    SCOPE_LEVELS,
    STATUS_DEPENDENT,
    STATUS_LOSS,
    STATUS_NO_DATA,
    STATUS_SUSTAINABLE,
    STRAT_MAX_BREAKEVEN,
    STRAT_MAX_MIN_PROF,
    STRAT_PROPORTIONAL,
    STRATEGY_LABELS,
    AnalysisResult,
    FarmFinancialRecord,
    OptimizationResult,
    ScenarioParams,
    ScenarioResult,
    analyze,
    filter_records,
    get_scope_values,
    load_records,
    optimize_subsidies,
    simulate,
)
from app.ui.widgets import (
    center_window,
    configure_treeview_columns,
    export_treeview_with_dialog,
    populate_treeview,
    show_error_dialog,
)

if TYPE_CHECKING:
    from app.ui.main_window import App

TAB_PAYBACK = "Окупаемость и субсидии"
TAB_WHATIF = "Что-если"
TAB_OPTIMIZE = "Оптимизация господдержки"
TAB_NAMES: tuple[str, ...] = (TAB_PAYBACK, TAB_WHATIF, TAB_OPTIMIZE)

STATUS_COLORS: dict[str, str] = {
    STATUS_SUSTAINABLE: "#4CAF50",
    STATUS_DEPENDENT: "#FF9800",
    STATUS_LOSS: "#F44336",
    STATUS_NO_DATA: "#9E9E9E",
}


def _fmt_num(value: float | None, decimals: int = 1) -> str:
    """Форматирует число для таблицы без пробелов и знака % (для сортировки и экспорта)."""
    if value is None:
        return "—"
    return f"{value:.{decimals}f}"


def _fmt_card_num(value: float | None, decimals: int = 1, suffix: str = "") -> str:
    """Форматирует число для KPI-карточек (с разделителем тысяч)."""
    if value is None:
        return "—"
    formatted = f"{value:,.{decimals}f}".replace(",", " ")
    return f"{formatted}{suffix}" if suffix else formatted


def _fmt_delta(value: float | None, decimals: int = 1, suffix: str = "") -> tuple[str, str]:
    """Возвращает (строка_прироста, цвет) для отображения изменения показателя."""
    if value is None:
        return "Δ —", COLORS["text_muted"]
    sign = "+" if value > 0 else ""
    formatted = f"{sign}{value:,.{decimals}f}".replace(",", " ")
    text = f"Δ {formatted}{suffix}"
    if value > 1e-6:
        color = COLORS["primary"]
    elif value < -1e-6:
        color = COLORS["danger"]
    else:
        color = COLORS["text_muted"]
    return text, color


class SimulationWindow(ctk.CTkToplevel):
    """Многовкладочное окно анализа окупаемости, симулятора «Что-если» и оптимизации субсидий."""

    def __init__(
        self,
        app: App,
        registry_key: str = "Моделирование",
        initial_tab: int = 0,
    ) -> None:
        super().__init__(app)
        self.app = app
        self.db = app.db
        self._registry_key = registry_key

        self.title("Сценарное моделирование и господдержка")
        self.configure(fg_color=COLORS["bg_page"])
        self.minsize(1120, 700)
        center_window(self, 1340, 820)
        self.protocol("WM_DELETE_WINDOW", self.close_window)

        self.available_years: list[str] = self.db.get_available_years()
        default_year = "2022" if "2022" in self.available_years else (
            self.available_years[0] if self.available_years else "2022"
        )

        self._all_year_records: list[FarmFinancialRecord] = []
        self._filtered_records: list[FarmFinancialRecord] = []
        self._analysis_result: AnalysisResult | None = None
        self._scenario_result: ScenarioResult | None = None
        self._opt_result: OptimizationResult | None = None

        self._tab_warnings: dict[str, list[str]] = {name: [] for name in TAB_NAMES}
        self._tab_canvases: dict[str, FigureCanvasTkAgg] = {}
        self._scenario_after_id: str | None = None
        self._focus_after_id: str | None = self.after(100, self.focus)

        self.year_var = ctk.StringVar(value=default_year)
        self.scope_level_var = ctk.StringVar(value=SCOPE_ALL)
        self.scope_value_var = ctk.StringVar(value="")

        self._build_layout()
        self._load_year_data(reset_budget=True)
        self.select_tab(initial_tab)

    # -------------------- Жизненный цикл и утилиты --------------------

    def close_window(self) -> None:
        """Освобождает таймеры, графики Matplotlib и закрывает окно."""
        if self._scenario_after_id is not None:
            try:
                self.after_cancel(self._scenario_after_id)
            except Exception:
                pass
            self._scenario_after_id = None

        if self._focus_after_id is not None:
            try:
                self.after_cancel(self._focus_after_id)
            except Exception:
                pass
            self._focus_after_id = None

        for canvas in list(self._tab_canvases.values()):
            try:
                fig = canvas.figure
                canvas.get_tk_widget().destroy()
                plt.close(fig)
            except Exception:
                pass
        self._tab_canvases.clear()

        if self._registry_key:
            self.app.windows.unregister(self._registry_key)
        self.destroy()

    def select_tab(self, index: int) -> None:
        """Переключает активную вкладку по индексу (0, 1, 2)."""
        idx = max(0, min(index, len(TAB_NAMES) - 1))
        self.tabview.set(TAB_NAMES[idx])
        self._update_banner()

    def _replace_canvas(self, tab_key: str, parent: ctk.CTkFrame, fig: Figure) -> None:
        """Заменяет Matplotlib-холст во вкладке, закрывая предыдущую фигуру."""
        old = self._tab_canvases.pop(tab_key, None)
        if old is not None:
            try:
                old_fig = old.figure
                old.get_tk_widget().destroy()
                plt.close(old_fig)
            except Exception:
                pass

        canvas = FigureCanvasTkAgg(fig, parent)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=4, pady=4)
        self._tab_canvases[tab_key] = canvas

    @staticmethod
    def _style_axis(ax: plt.Axes) -> None:
        dark = COLORS["text_dark"]
        ax.set_facecolor("white")
        for spine in ax.spines.values():
            spine.set_color(COLORS["border"])
        ax.tick_params(axis="both", colors=dark, labelsize=8)
        ax.xaxis.label.set_color(dark)
        ax.yaxis.label.set_color(dark)
        ax.title.set_color(dark)

    @staticmethod
    def _setup_treeview(
        parent: ctk.CTkFrame,
        columns: Sequence[str],
        widths: dict[str, int] | None = None,
    ) -> ttk.Treeview:
        table_wrap = ctk.CTkFrame(parent, fg_color="white")
        table_wrap.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        table_wrap.grid_rowconfigure(0, weight=1)
        table_wrap.grid_columnconfigure(0, weight=1)

        tree = ttk.Treeview(table_wrap, columns=list(columns), show="headings", height=16)
        configure_treeview_columns(tree, columns, default_width=135)

        if widths:
            for col_name, col_width in widths.items():
                if col_name in columns:
                    anchor = tk.W if col_name == "Хозяйство" else tk.CENTER
                    tree.column(col_name, width=col_width, anchor=anchor, stretch=tk.NO)

        vsb = ttk.Scrollbar(table_wrap, orient="vertical", command=tree.yview)
        hsb = ttk.Scrollbar(table_wrap, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        return tree

    # -------------------- Общая компоновка окна --------------------

    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Верхняя панель фильтров
        top_bar = ctk.CTkFrame(self, fg_color=COLORS["bg_toolbar"], corner_radius=0, height=56)
        top_bar.grid(row=0, column=0, sticky="ew")
        top_bar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            top_bar,
            text="Сценарное моделирование и господдержка",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=COLORS["text_dark"],
        ).grid(row=0, column=0, padx=(16, 20), pady=12, sticky="w")

        controls = ctk.CTkFrame(top_bar, fg_color="transparent")
        controls.grid(row=0, column=1, padx=12, pady=10, sticky="e")

        combo_style = dict(
            state="readonly",
            fg_color="white",
            border_color=COLORS["border"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
        )

        ctk.CTkLabel(
            controls, text="Год:", font=ctk.CTkFont(size=12, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(side="left", padx=(0, 5))

        self.year_combo = ctk.CTkComboBox(
            controls,
            values=self.available_years or ["2022"],
            variable=self.year_var,
            width=85,
            command=self._on_year_change,
            **combo_style,
        )
        self.year_combo.pack(side="left", padx=(0, 14))

        ctk.CTkLabel(
            controls, text="Охват:", font=ctk.CTkFont(size=12, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(side="left", padx=(0, 5))

        self.scope_level_combo = ctk.CTkComboBox(
            controls,
            values=list(SCOPE_LEVELS),
            variable=self.scope_level_var,
            width=125,
            command=self._on_scope_level_change,
            **combo_style,
        )
        self.scope_level_combo.pack(side="left", padx=(0, 8))

        self.scope_value_combo = ctk.CTkComboBox(
            controls,
            values=[""],
            variable=self.scope_value_var,
            width=230,
            command=self._on_scope_value_change,
            state="disabled",
            fg_color="white",
            border_color=COLORS["border"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
        )
        self.scope_value_combo.pack(side="left", padx=(0, 14))

        ctk.CTkButton(
            controls,
            text="Закрыть",
            width=95,
            height=30,
            fg_color=COLORS["neutral"],
            hover_color=COLORS["neutral_hover"],
            text_color="white",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self.close_window,
        ).pack(side="left")

        # Сворачиваемая полоса предупреждений
        self.banner_frame = ctk.CTkFrame(
            self,
            fg_color="#FFF8E1",
            border_width=1,
            border_color=COLORS["warning"],
            corner_radius=6,
        )
        self.banner_label = ctk.CTkLabel(
            self.banner_frame,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="#7A4F01",
            justify="left",
            anchor="w",
        )
        self.banner_label.pack(fill="x", padx=12, pady=6)

        # Вкладки
        self.tabview = ctk.CTkTabview(
            self,
            fg_color=COLORS["bg_page"],
            segmented_button_selected_color=COLORS["primary"],
            segmented_button_selected_hover_color=COLORS["primary_hover"],
            command=self._update_banner,
        )
        self.tabview.grid(row=2, column=0, padx=12, pady=(4, 10), sticky="nsew")

        tab_payback = self.tabview.add(TAB_PAYBACK)
        tab_whatif = self.tabview.add(TAB_WHATIF)
        tab_opt = self.tabview.add(TAB_OPTIMIZE)

        self._build_payback_tab(tab_payback)
        self._build_whatif_tab(tab_whatif)
        self._build_optimize_tab(tab_opt)

    def _update_banner(self) -> None:
        current_tab = self.tabview.get()
        warnings = self._tab_warnings.get(current_tab, [])
        if warnings:
            self.banner_label.configure(text="⚠ " + " | ".join(warnings))
            self.banner_frame.grid(row=1, column=0, padx=12, pady=(6, 0), sticky="ew")
        else:
            self.banner_frame.grid_forget()

    # -------------------- Карточки KPI --------------------

    @staticmethod
    def _create_kpi_card(
        parent: ctk.CTkFrame,
        col: int,
        title: str,
        padx: tuple[int, int] = (0, 6),
    ) -> dict[str, ctk.CTkLabel]:
        card = ctk.CTkFrame(
            parent,
            fg_color="white",
            border_width=1,
            border_color=COLORS["border_light"],
            corner_radius=8,
        )
        card.grid(row=0, column=col, padx=padx, pady=2, sticky="nsew")

        title_lbl = ctk.CTkLabel(
            card,
            text=title,
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        title_lbl.pack(fill="x", padx=12, pady=(8, 2))

        value_lbl = ctk.CTkLabel(
            card,
            text="—",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COLORS["text_dark"],
            anchor="w",
        )
        value_lbl.pack(fill="x", padx=12, pady=(0, 2))

        sub_lbl = ctk.CTkLabel(
            card,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        sub_lbl.pack(fill="x", padx=12, pady=(0, 8))

        return {"value": value_lbl, "sub": sub_lbl}

    # -------------------- Вкладка 1: Окупаемость и субсидии --------------------

    def _build_payback_tab(self, parent: ctk.CTkFrame) -> None:
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(1, weight=1)

        kpi_row = ctk.CTkFrame(parent, fg_color="transparent")
        kpi_row.grid(row=0, column=0, sticky="ew", padx=4, pady=(4, 8))
        for col in range(5):
            kpi_row.grid_columnconfigure(col, weight=1, uniform="kpi1")

        self._p_kpis = {
            "profit_no_sub": self._create_kpi_card(kpi_row, 0, "Прибыль без субсидий"),
            "profit_with_sub": self._create_kpi_card(kpi_row, 1, "Прибыль с субсидиями"),
            "subsidy": self._create_kpi_card(kpi_row, 2, "Господдержка (субсидии)"),
            "price_breakeven": self._create_kpi_card(kpi_row, 3, "Цена / Порог безубыточности"),
            "status_counts": self._create_kpi_card(kpi_row, 4, "Статус хозяйств", padx=(0, 0)),
        }

        split = ctk.CTkFrame(parent, fg_color="transparent")
        split.grid(row=1, column=0, sticky="nsew", padx=4, pady=(0, 4))
        split.grid_rowconfigure(0, weight=1)
        split.grid_columnconfigure(0, weight=11, uniform="split1")
        split.grid_columnconfigure(1, weight=13, uniform="split1")

        left_card = ctk.CTkFrame(
            split, fg_color="white", border_width=1, border_color=COLORS["border_light"], corner_radius=8
        )
        left_card.grid(row=0, column=0, padx=(0, 6), sticky="nsew")
        self._payback_plot_frame = ctk.CTkFrame(left_card, fg_color="white")
        self._payback_plot_frame.pack(fill="both", expand=True, padx=4, pady=4)

        right_card = ctk.CTkFrame(
            split, fg_color="white", border_width=1, border_color=COLORS["border_light"], corner_radius=8
        )
        right_card.grid(row=0, column=1, sticky="nsew")

        header = ctk.CTkFrame(right_card, fg_color="white")
        header.pack(fill="x", padx=10, pady=8)
        ctk.CTkLabel(
            header,
            text="Показатели окупаемости по хозяйствам",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=COLORS["text_dark"],
        ).pack(side="left")
        ctk.CTkButton(
            header,
            text="Экспорт в Excel",
            width=130,
            height=28,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._export_payback_table,
        ).pack(side="right")

        cols = (
            "Хозяйство",
            "Район",
            "Статус",
            "Реализ. (ц)",
            "Себест. (тыс. руб.)",
            "Выручка (тыс. руб.)",
            "Субсидия (тыс. руб.)",
            "Прибыль без субс. (тыс. руб.)",
            "Прибыль с субс. (тыс. руб.)",
            "Рентаб. без субс. (%)",
            "Рентаб. с субс. (%)",
            "Цена ср. (руб./ц)",
            "Порог без субс. (руб./ц)",
            "Порог с субс. (руб./ц)",
            "Запас прочн. с субс. (%)",
            "Доля субс. (%)",
        )
        widths = {"Хозяйство": 210, "Район": 140, "Статус": 165}
        self._payback_tree = self._setup_treeview(right_card, cols, widths)

    def _refresh_payback_tab(self) -> None:
        result = analyze(self._filtered_records)
        self._analysis_result = result
        self._tab_warnings[TAB_PAYBACK] = list(result.warnings)
        s = result.summary

        self._p_kpis["profit_no_sub"]["value"].configure(
            text=_fmt_card_num(s.profit_no_sub_k, 1, " тыс. руб."),
            text_color=COLORS["primary"] if s.profit_no_sub_k >= 0 else COLORS["danger"],
        )
        self._p_kpis["profit_no_sub"]["sub"].configure(
            text=f"Рентабельность: {_fmt_card_num(s.profitability_no_sub_pct, 1, '%')} | Покр.: {_fmt_card_num(s.cost_recovery_no_sub, 2)}"
        )

        self._p_kpis["profit_with_sub"]["value"].configure(
            text=_fmt_card_num(s.profit_with_sub_k, 1, " тыс. руб."),
            text_color=COLORS["primary"] if s.profit_with_sub_k >= 0 else COLORS["danger"],
        )
        self._p_kpis["profit_with_sub"]["sub"].configure(
            text=f"Рентабельность: {_fmt_card_num(s.profitability_with_sub_pct, 1, '%')} | Покр.: {_fmt_card_num(s.cost_recovery_with_sub, 2)}"
        )

        self._p_kpis["subsidy"]["value"].configure(
            text=_fmt_card_num(s.total_subsidy_k, 1, " тыс. руб."),
            text_color=COLORS["text_dark"],
        )
        self._p_kpis["subsidy"]["sub"].configure(
            text=f"Дефицит до безуб.: {_fmt_card_num(s.total_deficit_k, 1, ' тыс. руб.')}"
        )

        self._p_kpis["price_breakeven"]["value"].configure(
            text=f"{_fmt_card_num(s.avg_price_per_cwt, 0)} / {_fmt_card_num(s.breakeven_price_no_sub, 0)} руб./ц",
            text_color=COLORS["text_dark"],
        )
        self._p_kpis["price_breakeven"]["sub"].configure(
            text=f"Порог с субс.: {_fmt_card_num(s.breakeven_price_with_sub, 0, ' руб./ц')} | Запас: {_fmt_card_num(s.safety_margin_with_sub_pct, 1, '%')}"
        )

        self._p_kpis["status_counts"]["value"].configure(
            text=f"{s.sustainable_count} / {s.dependent_count} / {s.loss_count}",
            text_color=COLORS["text_dark"],
        )
        self._p_kpis["status_counts"]["sub"].configure(
            text=f"Устойч. / Завис. / Убыт. (нет реализ.: {s.inactive_count})"
        )

        # Таблица
        for item in self._payback_tree.get_children():
            self._payback_tree.delete(item)
        rows = [
            [
                fm.record.org_name,
                fm.record.raion_name,
                fm.status,
                _fmt_num(fm.record.sold_cwt, 1),
                _fmt_num(fm.record.full_cost_k, 1),
                _fmt_num(fm.record.revenue_k, 1),
                _fmt_num(fm.record.subsidy_k, 1),
                _fmt_num(fm.profit_no_sub_k, 1),
                _fmt_num(fm.profit_with_sub_k, 1),
                _fmt_num(fm.profitability_no_sub_pct, 2),
                _fmt_num(fm.profitability_with_sub_pct, 2),
                _fmt_num(fm.avg_price_per_cwt, 1),
                _fmt_num(fm.breakeven_price_no_sub, 1),
                _fmt_num(fm.breakeven_price_with_sub, 1),
                _fmt_num(fm.safety_margin_with_sub_pct, 2),
                _fmt_num(fm.subsidy_share_pct, 2),
            ]
            for fm in result.farms
        ]
        populate_treeview(self._payback_tree, rows)

        # Графики
        fig = Figure(figsize=(5.6, 5.4), dpi=90, facecolor="white")
        ax1 = fig.add_subplot(211)
        ax2 = fig.add_subplot(212)
        self._style_axis(ax1)
        self._style_axis(ax2)

        statuses = [STATUS_SUSTAINABLE, STATUS_DEPENDENT, STATUS_LOSS, STATUS_NO_DATA]
        counts = [s.sustainable_count, s.dependent_count, s.loss_count, s.inactive_count]
        bar_colors = [STATUS_COLORS[st] for st in statuses]
        x_pos = np.arange(len(statuses))
        bars = ax1.bar(x_pos, counts, color=bar_colors, width=0.55)
        ax1.set_xticks(x_pos)
        ax1.set_xticklabels(["Устойчивые", "Зависимые", "Убыточные", "Нет реализ."], fontsize=8)
        ax1.set_ylabel("Хозяйств", fontsize=8)
        ax1.set_title("Распределение хозяйств по статусу окупаемости", fontsize=10, fontweight="bold")
        ax1.set_ylim(0, max(counts, default=1) * 1.18 + 1)
        ax1.grid(axis="y", alpha=0.25)
        for bar, cnt in zip(bars, counts):
            ax1.text(
                bar.get_x() + bar.get_width() / 2.0,
                bar.get_height() + 0.2,
                str(cnt),
                ha="center",
                va="bottom",
                fontsize=8,
                color=COLORS["text_dark"],
            )

        active_fms = [
            fm for fm in result.farms if fm.profitability_no_sub_pct is not None and fm.profitability_with_sub_pct is not None
        ]
        worst = sorted(active_fms, key=lambda fm: fm.profitability_no_sub_pct or 0.0)[:10]
        if worst:
            labels = [fm.record.org_name[:22] for fm in worst][::-1]
            prof_no = [fm.profitability_no_sub_pct or 0.0 for fm in worst][::-1]
            prof_with = [fm.profitability_with_sub_pct or 0.0 for fm in worst][::-1]
            y_pos = np.arange(len(labels))
            h = 0.36
            ax2.barh(y_pos - h / 2, prof_no, height=h, color="#EF5350", label="Без субсидий")
            ax2.barh(y_pos + h / 2, prof_with, height=h, color="#4CAF50", label="С субсидиями")
            ax2.axvline(0.0, color=COLORS["text_dark"], linestyle="--", linewidth=1)
            ax2.set_yticks(y_pos)
            ax2.set_yticklabels(labels, fontsize=7)
            ax2.set_xlabel("Рентабельность (%)", fontsize=8)
            ax2.set_title("Топ-10 наименее рентабельных без субсидий хозяйств", fontsize=10, fontweight="bold")
            ax2.grid(axis="x", alpha=0.25)
            ax2.legend(loc="best", fontsize=7)
        else:
            ax2.text(0.5, 0.5, "Нет активных хозяйств для отображения", ha="center", va="center", transform=ax2.transAxes)
            ax2.set_xticks([])
            ax2.set_yticks([])

        fig.tight_layout(pad=1.4)
        self._replace_canvas(TAB_PAYBACK, self._payback_plot_frame, fig)

    def _export_payback_table(self) -> None:
        header = [
            f"Анализ окупаемости и зависимости от субсидий ({self.year_var.get()} г.)",
            f"Охват: {self._current_scope_label()}",
        ]
        export_treeview_with_dialog(self, header, self._payback_tree)

    # -------------------- Вкладка 2: Что-если --------------------

    def _build_whatif_tab(self, parent: ctk.CTkFrame) -> None:
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(2, weight=1)

        # Панель управления сценарием
        ctrl_card = ctk.CTkFrame(
            parent, fg_color="white", border_width=1, border_color=COLORS["border_light"], corner_radius=8
        )
        ctrl_card.grid(row=0, column=0, sticky="ew", padx=4, pady=(4, 6))
        ctrl_card.grid_columnconfigure(0, weight=1)
        ctrl_card.grid_columnconfigure(1, weight=1)

        self._slider_vars: dict[str, ctk.DoubleVar] = {}
        self._slider_val_labels: dict[str, ctk.CTkLabel] = {}
        slider_specs = [
            ("price", "Цена реализации молока", -50.0, 50.0, 100, 0, 0),
            ("cost", "Полная себестоимость", -50.0, 50.0, 100, 0, 1),
            ("volume", "Объём реализации", -50.0, 50.0, 100, 1, 0),
            ("subsidy", "Объём господдержки (субсидии)", -100.0, 100.0, 200, 1, 1),
        ]

        for key, label_text, vmin, vmax, steps, r_idx, c_idx in slider_specs:
            cell = ctk.CTkFrame(ctrl_card, fg_color="white")
            cell.grid(row=r_idx, column=c_idx, padx=12, pady=(6, 2), sticky="ew")
            cell.grid_columnconfigure(0, weight=1)

            hdr = ctk.CTkFrame(cell, fg_color="white")
            hdr.pack(fill="x")
            ctk.CTkLabel(
                hdr, text=label_text, font=ctk.CTkFont(size=12, weight="bold"), text_color=COLORS["text_dark"]
            ).pack(side="left")
            val_lbl = ctk.CTkLabel(
                hdr, text="0%", font=ctk.CTkFont(size=12, weight="bold"), text_color=COLORS["info"]
            )
            val_lbl.pack(side="right")
            self._slider_val_labels[key] = val_lbl

            var = ctk.DoubleVar(value=0.0)
            self._slider_vars[key] = var
            slider = ctk.CTkSlider(
                cell,
                from_=vmin,
                to=vmax,
                number_of_steps=steps,
                variable=var,
                progress_color=COLORS["primary"],
                button_color=COLORS["primary"],
                button_hover_color=COLORS["primary_hover"],
                command=lambda _v, k=key: self._on_slider_move(k),
            )
            slider.pack(fill="x", pady=(2, 2))

        preset_row = ctk.CTkFrame(ctrl_card, fg_color="white")
        preset_row.grid(row=2, column=0, columnspan=2, padx=12, pady=(4, 2), sticky="ew")

        ctk.CTkLabel(
            preset_row, text="Пресеты:", font=ctk.CTkFont(size=12, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(side="left", padx=(0, 8))

        preset_styles = {
            "Без субсидий": (COLORS["warning"], "#e68900", 130),
            "Рост затрат +15%": (COLORS["danger"], COLORS["danger_hover"], 145),
            "Падение цены −10%": (COLORS["info"], "#1976D2", 150),
            "Сброс": (COLORS["neutral"], COLORS["neutral_hover"], 85),
        }
        for preset_name, (fg_col, hov_col, btn_w) in preset_styles.items():
            ctk.CTkButton(
                preset_row,
                text=preset_name,
                height=26,
                width=btn_w,
                fg_color=fg_col,
                hover_color=hov_col,
                font=ctk.CTkFont(size=11, weight="bold"),
                command=lambda name=preset_name: self._apply_preset(name),
            ).pack(side="left", padx=4)

        ctk.CTkLabel(
            ctrl_card,
            text="Примечание: при изменении объёма реализации выручка и полная себестоимость масштабируются пропорционально; субсидии меняются независимо.",
            font=ctk.CTkFont(size=10),
            text_color=COLORS["text_muted"],
            anchor="w",
        ).grid(row=3, column=0, columnspan=2, padx=12, pady=(0, 6), sticky="w")

        # 4 KPI карточки сравнения
        kpi_row = ctk.CTkFrame(parent, fg_color="transparent")
        kpi_row.grid(row=1, column=0, sticky="ew", padx=4, pady=(0, 6))
        for col in range(4):
            kpi_row.grid_columnconfigure(col, weight=1, uniform="kpi2")

        self._w_kpis = {
            "profit": self._create_kpi_card(kpi_row, 0, "Прибыль с субсидиями (База → Сцен.)"),
            "prof_pct": self._create_kpi_card(kpi_row, 1, "Рентабельность с субсидиями"),
            "rev_cost": self._create_kpi_card(kpi_row, 2, "Выручка и субсидии (тыс. руб.)"),
            "breakeven": self._create_kpi_card(kpi_row, 3, "Безубыточных хозяйств", padx=(0, 0)),
        }

        split = ctk.CTkFrame(parent, fg_color="transparent")
        split.grid(row=2, column=0, sticky="nsew", padx=4, pady=(0, 4))
        split.grid_rowconfigure(0, weight=1)
        split.grid_columnconfigure(0, weight=11, uniform="split2")
        split.grid_columnconfigure(1, weight=13, uniform="split2")

        left_card = ctk.CTkFrame(
            split, fg_color="white", border_width=1, border_color=COLORS["border_light"], corner_radius=8
        )
        left_card.grid(row=0, column=0, padx=(0, 6), sticky="nsew")
        self._whatif_plot_frame = ctk.CTkFrame(left_card, fg_color="white")
        self._whatif_plot_frame.pack(fill="both", expand=True, padx=4, pady=4)

        right_card = ctk.CTkFrame(
            split, fg_color="white", border_width=1, border_color=COLORS["border_light"], corner_radius=8
        )
        right_card.grid(row=0, column=1, sticky="nsew")

        header = ctk.CTkFrame(right_card, fg_color="white")
        header.pack(fill="x", padx=10, pady=8)
        ctk.CTkLabel(
            header,
            text="Сравнение по хозяйствам: База vs Сценарий",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=COLORS["text_dark"],
        ).pack(side="left")
        ctk.CTkButton(
            header,
            text="Экспорт в Excel",
            width=130,
            height=28,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._export_whatif_table,
        ).pack(side="right")

        cols = (
            "Хозяйство",
            "Статус (база)",
            "Статус (сцен.)",
            "Прибыль база (тыс. руб.)",
            "Прибыль сцен. (тыс. руб.)",
            "Δ Прибыль (тыс. руб.)",
            "Рентаб. база (%)",
            "Рентаб. сцен. (%)",
            "Δ Рентаб. (п.п.)",
        )
        widths = {"Хозяйство": 210, "Статус (база)": 155, "Статус (сцен.)": 155}
        self._whatif_tree = self._setup_treeview(right_card, cols, widths)

    def _update_slider_labels(self) -> None:
        for key, var in self._slider_vars.items():
            val = round(var.get())
            sign = "+" if val > 0 else ""
            self._slider_val_labels[key].configure(text=f"{sign}{val}%")

    def _on_slider_move(self, _key: str) -> None:
        self._update_slider_labels()
        if self._scenario_after_id is not None:
            try:
                self.after_cancel(self._scenario_after_id)
            except Exception:
                pass
        self._scenario_after_id = self.after(60, self._run_scenario_from_sliders)

    def _apply_preset(self, preset_name: str) -> None:
        params = PRESETS[preset_name]
        self._slider_vars["price"].set(params.price_delta_pct)
        self._slider_vars["cost"].set(params.cost_delta_pct)
        self._slider_vars["volume"].set(params.volume_delta_pct)
        self._slider_vars["subsidy"].set(params.subsidy_delta_pct)
        self._update_slider_labels()
        self._run_scenario_from_sliders()

    def _run_scenario_from_sliders(self) -> None:
        self._scenario_after_id = None
        params = ScenarioParams(
            price_delta_pct=round(self._slider_vars["price"].get(), 1),
            cost_delta_pct=round(self._slider_vars["cost"].get(), 1),
            volume_delta_pct=round(self._slider_vars["volume"].get(), 1),
            subsidy_delta_pct=round(self._slider_vars["subsidy"].get(), 1),
        )
        res = simulate(self._filtered_records, params)
        self._scenario_result = res
        self._tab_warnings[TAB_WHATIF] = list(res.warnings)
        if self.tabview.get() == TAB_WHATIF:
            self._update_banner()

        b = res.base.summary
        sc = res.scenario.summary

        # KPI 1
        d_prof = sc.profit_with_sub_k - b.profit_with_sub_k
        d_prof_txt, d_prof_clr = _fmt_delta(d_prof, 1, " тыс. руб.")
        self._w_kpis["profit"]["value"].configure(
            text=f"{_fmt_card_num(b.profit_with_sub_k, 0)} → {_fmt_card_num(sc.profit_with_sub_k, 0)}",
            text_color=COLORS["primary"] if sc.profit_with_sub_k >= 0 else COLORS["danger"],
        )
        self._w_kpis["profit"]["sub"].configure(text=d_prof_txt, text_color=d_prof_clr)

        # KPI 2
        d_pct = (
            sc.profitability_with_sub_pct - b.profitability_with_sub_pct
            if (sc.profitability_with_sub_pct is not None and b.profitability_with_sub_pct is not None)
            else None
        )
        d_pct_txt, d_pct_clr = _fmt_delta(d_pct, 1, " п.п.")
        self._w_kpis["prof_pct"]["value"].configure(
            text=f"{_fmt_card_num(b.profitability_with_sub_pct, 1, '%')} → {_fmt_card_num(sc.profitability_with_sub_pct, 1, '%')}",
            text_color=COLORS["text_dark"],
        )
        self._w_kpis["prof_pct"]["sub"].configure(text=d_pct_txt, text_color=d_pct_clr)

        # KPI 3
        b_inflow = b.total_revenue_k + b.total_subsidy_k
        sc_inflow = sc.total_revenue_k + sc.total_subsidy_k
        d_inf_txt, d_inf_clr = _fmt_delta(sc_inflow - b_inflow, 1, " тыс. руб.")
        self._w_kpis["rev_cost"]["value"].configure(
            text=f"{_fmt_card_num(b_inflow, 0)} → {_fmt_card_num(sc_inflow, 0)}",
            text_color=COLORS["text_dark"],
        )
        self._w_kpis["rev_cost"]["sub"].configure(
            text=f"{d_inf_txt} | Затраты: {_fmt_card_num(sc.total_cost_k, 0)}",
            text_color=d_inf_clr,
        )

        # KPI 4
        b_be = b.sustainable_count + b.dependent_count
        sc_be = sc.sustainable_count + sc.dependent_count
        d_be_txt, d_be_clr = _fmt_delta(float(sc_be - b_be), 0, " хоз.")
        self._w_kpis["breakeven"]["value"].configure(
            text=f"{b_be} → {sc_be} (из {sc.active_count})",
            text_color=COLORS["text_dark"],
        )
        self._w_kpis["breakeven"]["sub"].configure(text=d_be_txt, text_color=d_be_clr)

        # Таблица
        for item in self._whatif_tree.get_children():
            self._whatif_tree.delete(item)
        rows = [
            [
                cmp.base.record.org_name,
                cmp.base.status,
                cmp.scenario.status,
                _fmt_num(cmp.base.profit_with_sub_k, 1),
                _fmt_num(cmp.scenario.profit_with_sub_k, 1),
                _fmt_num(cmp.delta_profit_with_sub_k, 1),
                _fmt_num(cmp.base.profitability_with_sub_pct, 2),
                _fmt_num(cmp.scenario.profitability_with_sub_pct, 2),
                _fmt_num(cmp.delta_prof_with_sub_pct, 2),
            ]
            for cmp in res.comparisons
        ]
        populate_treeview(self._whatif_tree, rows)

        # Графики
        fig = Figure(figsize=(5.6, 4.9), dpi=90, facecolor="white")
        ax1 = fig.add_subplot(211)
        ax2 = fig.add_subplot(212)
        self._style_axis(ax1)
        self._style_axis(ax2)

        fin_labels = ["Выручка", "Себестоим.", "Субсидии", "Прибыль"]
        base_vals = [b.total_revenue_k, b.total_cost_k, b.total_subsidy_k, b.profit_with_sub_k]
        scen_vals = [sc.total_revenue_k, sc.total_cost_k, sc.total_subsidy_k, sc.profit_with_sub_k]
        x1 = np.arange(len(fin_labels))
        w = 0.36
        ax1.bar(x1 - w / 2, base_vals, width=w, color="#607D8B", label="База")
        ax1.bar(x1 + w / 2, scen_vals, width=w, color=COLORS["primary"], label="Сценарий")
        ax1.axhline(0.0, color=COLORS["text_dark"], linewidth=0.8)
        ax1.set_xticks(x1)
        ax1.set_xticklabels(fin_labels, fontsize=8)
        ax1.set_ylabel("тыс. руб.", fontsize=8)
        ax1.set_title("Финансовые итоги: База vs Сценарий", fontsize=10, fontweight="bold")
        ax1.grid(axis="y", alpha=0.25)
        ax1.legend(loc="best", fontsize=8)

        st_labels = ["Устойчивые", "Зависимые", "Убыточные"]
        b_cnts = [b.sustainable_count, b.dependent_count, b.loss_count]
        sc_cnts = [sc.sustainable_count, sc.dependent_count, sc.loss_count]
        x2 = np.arange(len(st_labels))
        b1 = ax2.bar(x2 - w / 2, b_cnts, width=w, color="#90A4AE", label="База")
        b2 = ax2.bar(x2 + w / 2, sc_cnts, width=w, color=COLORS["info"], label="Сценарий")
        ax2.set_xticks(x2)
        ax2.set_xticklabels(st_labels, fontsize=8)
        ax2.set_ylabel("Хозяйств", fontsize=8)
        ax2.set_title("Изменение структуры хозяйств по статусу", fontsize=10, fontweight="bold")
        ax2.set_ylim(0, max(b_cnts + sc_cnts, default=1) * 1.18 + 1)
        ax2.grid(axis="y", alpha=0.25)
        ax2.legend(loc="best", fontsize=8)
        for bar in list(b1) + list(b2):
            val = int(round(bar.get_height()))
            ax2.text(
                bar.get_x() + bar.get_width() / 2.0,
                bar.get_height() + 0.15,
                str(val),
                ha="center",
                va="bottom",
                fontsize=7,
                color=COLORS["text_dark"],
            )

        fig.tight_layout(pad=1.4)
        self._replace_canvas(TAB_WHATIF, self._whatif_plot_frame, fig)

    def _export_whatif_table(self) -> None:
        p = ScenarioParams(
            price_delta_pct=round(self._slider_vars["price"].get(), 1),
            cost_delta_pct=round(self._slider_vars["cost"].get(), 1),
            volume_delta_pct=round(self._slider_vars["volume"].get(), 1),
            subsidy_delta_pct=round(self._slider_vars["subsidy"].get(), 1),
        )
        header = [
            f"Сценарное моделирование «Что-если» ({self.year_var.get()} г.)",
            f"Охват: {self._current_scope_label()}",
            f"Параметры: Цена {p.price_delta_pct:+.1f}%, Себестоимость {p.cost_delta_pct:+.1f}%, "
            f"Объём {p.volume_delta_pct:+.1f}%, Субсидии {p.subsidy_delta_pct:+.1f}%",
        ]
        export_treeview_with_dialog(self, header, self._whatif_tree)

    # -------------------- Вкладка 3: Оптимизация господдержки --------------------

    def _build_optimize_tab(self, parent: ctk.CTkFrame) -> None:
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(2, weight=1)

        ctrl_card = ctk.CTkFrame(
            parent, fg_color="white", border_width=1, border_color=COLORS["border_light"], corner_radius=8
        )
        ctrl_card.grid(row=0, column=0, sticky="ew", padx=4, pady=(4, 6))

        row1 = ctk.CTkFrame(ctrl_card, fg_color="white")
        row1.pack(fill="x", padx=12, pady=(8, 4))

        ctk.CTkLabel(
            row1, text="Стратегия:", font=ctk.CTkFont(size=12, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(side="left", padx=(0, 6))

        self._label_to_strategy = {v: k for k, v in STRATEGY_LABELS.items()}
        self.strategy_var = ctk.StringVar(value=STRATEGY_LABELS[STRAT_MAX_BREAKEVEN])
        self.strategy_combo = ctk.CTkComboBox(
            row1,
            values=list(STRATEGY_LABELS.values()),
            variable=self.strategy_var,
            width=335,
            state="readonly",
            fg_color="white",
            border_color=COLORS["border"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            command=self._on_strategy_change,
        )
        self.strategy_combo.pack(side="left", padx=(0, 14))

        ctk.CTkLabel(
            row1,
            text="Бюджет (тыс. руб.):",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLORS["text_dark"],
        ).pack(side="left", padx=(0, 6))

        self.budget_entry = ctk.CTkEntry(row1, width=130, fg_color="white", border_color=COLORS["border"])
        self.budget_entry.pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            row1,
            text="Факт",
            width=60,
            height=28,
            fg_color=COLORS["neutral"],
            hover_color=COLORS["neutral_hover"],
            font=ctk.CTkFont(size=11, weight="bold"),
            command=self._reset_budget_to_fact,
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            row1,
            text="Рассчитать",
            width=125,
            height=30,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._run_optimization,
        ).pack(side="right")

        row2 = ctk.CTkFrame(ctrl_card, fg_color="white")
        row2.pack(fill="x", padx=12, pady=(2, 6))

        self.cap_enabled_var = ctk.BooleanVar(value=False)
        self.cap_checkbox = ctk.CTkCheckBox(
            row2,
            text="Лимит на хоз-во (тыс. руб.):",
            variable=self.cap_enabled_var,
            font=ctk.CTkFont(size=12),
            command=self._on_cap_toggle,
        )
        self.cap_checkbox.pack(side="left", padx=(0, 6))

        self.cap_entry = ctk.CTkEntry(
            row2, width=110, fg_color="white", border_color=COLORS["border"], state="disabled"
        )
        self.cap_entry.pack(side="left", padx=(0, 16))

        self.remainder_var = ctk.BooleanVar(value=False)
        self.remainder_checkbox = ctk.CTkCheckBox(
            row2,
            text="Распределить остаток",
            variable=self.remainder_var,
            font=ctk.CTkFont(size=12),
        )
        self.remainder_checkbox.pack(side="left", padx=(0, 16))

        self.opt_hint_label = ctk.CTkLabel(
            row2,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_muted"],
            anchor="e",
        )
        self.opt_hint_label.pack(side="right", fill="x")

        # 5 KPI карточек Факт vs Оптимум
        kpi_row = ctk.CTkFrame(parent, fg_color="transparent")
        kpi_row.grid(row=1, column=0, sticky="ew", padx=4, pady=(0, 6))
        for col in range(5):
            kpi_row.grid_columnconfigure(col, weight=1, uniform="kpi3")

        self._o_kpis = {
            "allocated": self._create_kpi_card(kpi_row, 0, "Распределено бюджета"),
            "breakeven": self._create_kpi_card(kpi_row, 1, "Безубыточных хозяйств"),
            "loss": self._create_kpi_card(kpi_row, 2, "Убыточных хозяйств"),
            "min_prof": self._create_kpi_card(kpi_row, 3, "Мин. рентабельность"),
            "profit": self._create_kpi_card(kpi_row, 4, "Прибыль с субсидиями", padx=(0, 0)),
        }

        split = ctk.CTkFrame(parent, fg_color="transparent")
        split.grid(row=2, column=0, sticky="nsew", padx=4, pady=(0, 4))
        split.grid_rowconfigure(0, weight=1)
        split.grid_columnconfigure(0, weight=11, uniform="split3")
        split.grid_columnconfigure(1, weight=13, uniform="split3")

        left_card = ctk.CTkFrame(
            split, fg_color="white", border_width=1, border_color=COLORS["border_light"], corner_radius=8
        )
        left_card.grid(row=0, column=0, padx=(0, 6), sticky="nsew")
        self._opt_plot_frame = ctk.CTkFrame(left_card, fg_color="white")
        self._opt_plot_frame.pack(fill="both", expand=True, padx=4, pady=4)

        right_card = ctk.CTkFrame(
            split, fg_color="white", border_width=1, border_color=COLORS["border_light"], corner_radius=8
        )
        right_card.grid(row=0, column=1, sticky="nsew")

        header = ctk.CTkFrame(right_card, fg_color="white")
        header.pack(fill="x", padx=10, pady=8)
        ctk.CTkLabel(
            header,
            text="План распределения господдержки по хозяйствам",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=COLORS["text_dark"],
        ).pack(side="left")
        ctk.CTkButton(
            header,
            text="Экспорт в Excel",
            width=130,
            height=28,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._export_opt_table,
        ).pack(side="right")

        cols = (
            "Хозяйство",
            "Статус факт",
            "Статус опт.",
            "Факт субс. (тыс. руб.)",
            "Опт. субс. (тыс. руб.)",
            "Δ Субс. (тыс. руб.)",
            "Прибыль факт (тыс. руб.)",
            "Прибыль опт. (тыс. руб.)",
            "Рентаб. факт (%)",
            "Рентаб. опт. (%)",
        )
        widths = {"Хозяйство": 210, "Статус факт": 150, "Статус опт.": 150}
        self._opt_tree = self._setup_treeview(right_card, cols, widths)

    def _on_strategy_change(self, _choice: str) -> None:
        strategy = self._label_to_strategy.get(self.strategy_var.get(), STRAT_MAX_BREAKEVEN)
        if strategy == STRAT_MAX_BREAKEVEN:
            self.remainder_checkbox.configure(state="normal")
        else:
            self.remainder_checkbox.deselect()
            self.remainder_checkbox.configure(state="disabled")

    def _on_cap_toggle(self) -> None:
        if self.cap_enabled_var.get():
            self.cap_entry.configure(state="normal")
        else:
            self.cap_entry.configure(state="disabled")

    def _reset_budget_to_fact(self) -> None:
        total_sub = sum(r.subsidy_k for r in self._filtered_records)
        self.budget_entry.delete(0, tk.END)
        self.budget_entry.insert(0, f"{total_sub:.1f}")

    def _update_opt_hint(self) -> None:
        summary = analyze(self._filtered_records).summary
        self.opt_hint_label.configure(
            text=(
                f"Справка по выборке ({summary.active_count} активн. хоз.): "
                f"факт. субсидии = {_fmt_card_num(summary.total_subsidy_k, 1, ' тыс. руб.')} | "
                f"суммарный дефицит до безубыточности = {_fmt_card_num(summary.total_deficit_k, 1, ' тыс. руб.')}"
            )
        )

    def _run_optimization(self) -> None:
        if not self._filtered_records:
            self._tab_warnings[TAB_OPTIMIZE] = ["Нет хозяйств для оптимизации по выбранному фильтру."]
            if self.tabview.get() == TAB_OPTIMIZE:
                self._update_banner()
            return

        try:
            budget_raw = self.budget_entry.get().strip().replace(" ", "").replace(",", ".")
            budget_k = float(budget_raw)
        except ValueError:
            show_error_dialog(self, "Введите корректный бюджет (число в тыс. руб.).")
            return

        per_farm_cap: float | None = None
        if self.cap_enabled_var.get():
            try:
                cap_raw = self.cap_entry.get().strip().replace(" ", "").replace(",", ".")
                per_farm_cap = float(cap_raw)
            except ValueError:
                show_error_dialog(self, "Введите корректный лимит на хозяйство (тыс. руб.).")
                return

        strategy = self._label_to_strategy.get(self.strategy_var.get(), STRAT_MAX_BREAKEVEN)
        distribute_remainder = bool(self.remainder_var.get()) and strategy == STRAT_MAX_BREAKEVEN

        try:
            res = optimize_subsidies(
                self._filtered_records,
                strategy=strategy,
                budget_k=budget_k,
                per_farm_cap_k=per_farm_cap,
                distribute_remainder=distribute_remainder,
            )
        except ValueError as exc:
            show_error_dialog(self, str(exc))
            return

        self._opt_result = res
        self._tab_warnings[TAB_OPTIMIZE] = list(res.warnings)
        if self.tabview.get() == TAB_OPTIMIZE:
            self._update_banner()

        fs = res.fact_summary
        os_ = res.opt_summary

        self._o_kpis["allocated"]["value"].configure(
            text=f"{_fmt_card_num(res.allocated_budget_k, 1)} тыс. руб.",
            text_color=COLORS["text_dark"],
        )
        self._o_kpis["allocated"]["sub"].configure(
            text=f"Из {_fmt_card_num(res.requested_budget_k, 1)} | Остаток: {_fmt_card_num(res.unspent_budget_k, 1)}"
        )

        f_be = fs.sustainable_count + fs.dependent_count
        o_be = os_.sustainable_count + os_.dependent_count
        d_be_txt, d_be_clr = _fmt_delta(float(o_be - f_be), 0, " хоз.")
        self._o_kpis["breakeven"]["value"].configure(
            text=f"{f_be} → {o_be} (из {os_.active_count})",
            text_color=COLORS["text_dark"],
        )
        self._o_kpis["breakeven"]["sub"].configure(text=d_be_txt, text_color=d_be_clr)

        d_loss = os_.loss_count - fs.loss_count
        d_loss_clr = COLORS["primary"] if d_loss < 0 else (COLORS["danger"] if d_loss > 0 else COLORS["text_muted"])
        sign_loss = "+" if d_loss > 0 else ""
        self._o_kpis["loss"]["value"].configure(
            text=f"{fs.loss_count} → {os_.loss_count}",
            text_color=COLORS["text_dark"],
        )
        self._o_kpis["loss"]["sub"].configure(text=f"Δ {sign_loss}{d_loss} хоз.", text_color=d_loss_clr)

        d_min = (
            res.opt_min_prof_pct - res.fact_min_prof_pct
            if (res.opt_min_prof_pct is not None and res.fact_min_prof_pct is not None)
            else None
        )
        d_min_txt, d_min_clr = _fmt_delta(d_min, 1, " п.п.")
        self._o_kpis["min_prof"]["value"].configure(
            text=f"{_fmt_card_num(res.fact_min_prof_pct, 1, '%')} → {_fmt_card_num(res.opt_min_prof_pct, 1, '%')}",
            text_color=COLORS["text_dark"],
        )
        self._o_kpis["min_prof"]["sub"].configure(text=d_min_txt, text_color=d_min_clr)

        d_prof_txt, d_prof_clr = _fmt_delta(os_.profit_with_sub_k - fs.profit_with_sub_k, 1, " тыс. руб.")
        self._o_kpis["profit"]["value"].configure(
            text=f"{_fmt_card_num(fs.profit_with_sub_k, 0)} → {_fmt_card_num(os_.profit_with_sub_k, 0)}",
            text_color=COLORS["primary"] if os_.profit_with_sub_k >= 0 else COLORS["danger"],
        )
        self._o_kpis["profit"]["sub"].configure(text=d_prof_txt, text_color=d_prof_clr)

        # Таблица
        for item in self._opt_tree.get_children():
            self._opt_tree.delete(item)
        rows = [
            [
                r.record.org_name,
                r.fact_status,
                r.opt_status,
                _fmt_num(r.fact_subsidy_k, 1),
                _fmt_num(r.opt_subsidy_k, 1),
                _fmt_num(r.delta_subsidy_k, 1),
                _fmt_num(r.fact_profit_k, 1),
                _fmt_num(r.opt_profit_k, 1),
                _fmt_num(r.fact_prof_pct, 2),
                _fmt_num(r.opt_prof_pct, 2),
            ]
            for r in res.rows
        ]
        populate_treeview(self._opt_tree, rows)

        # Графики
        fig = Figure(figsize=(5.6, 4.9), dpi=90, facecolor="white")
        ax1 = fig.add_subplot(211)
        ax2 = fig.add_subplot(212)
        self._style_axis(ax1)
        self._style_axis(ax2)

        top_delta = sorted(res.rows, key=lambda r: abs(r.delta_subsidy_k), reverse=True)[:12]
        top_delta = [r for r in top_delta if abs(r.delta_subsidy_k) > 1e-6 or r.opt_subsidy_k > 0 or r.fact_subsidy_k > 0]
        if top_delta:
            top_delta_rev = top_delta[::-1]
            labels = [r.record.org_name[:22] for r in top_delta_rev]
            deltas = [r.delta_subsidy_k for r in top_delta_rev]
            bar_cols = [COLORS["primary"] if d >= 0 else "#EF5350" for d in deltas]
            y_pos = np.arange(len(labels))
            ax1.barh(y_pos, deltas, color=bar_cols, height=0.65)
            ax1.axvline(0.0, color=COLORS["text_dark"], linewidth=0.9)
            ax1.set_yticks(y_pos)
            ax1.set_yticklabels(labels, fontsize=7)
            ax1.set_xlabel("Δ Субсидия (тыс. руб.)", fontsize=8)
            ax1.set_title("Топ-12 хозяйств по изменению субсидии (Опт. − Факт)", fontsize=10, fontweight="bold")
            ax1.grid(axis="x", alpha=0.25)
        else:
            ax1.text(0.5, 0.5, "Изменения субсидий отсутствуют", ha="center", va="center", transform=ax1.transAxes)
            ax1.set_xticks([])
            ax1.set_yticks([])

        active_rows = [
            r for r in res.rows if r.fact_prof_pct is not None and r.opt_prof_pct is not None
        ]
        if active_rows:
            fact_sorted = sorted(r.fact_prof_pct or 0.0 for r in active_rows)
            opt_sorted = sorted(r.opt_prof_pct or 0.0 for r in active_rows)
            idx_arr = np.arange(1, len(active_rows) + 1)
            ax2.plot(idx_arr, fact_sorted, "--o", markersize=3, linewidth=1.6, color="#78909C", label="Факт")
            ax2.plot(idx_arr, opt_sorted, "-o", markersize=3, linewidth=1.8, color=COLORS["primary"], label="Оптимум")
            ax2.axhline(0.0, color=COLORS["danger"], linestyle=":", linewidth=1.2, label="Порог 0%")
            ax2.set_xlabel("Хозяйства (отсортированы по рентабельности)", fontsize=8)
            ax2.set_ylabel("Рентабельность (%)", fontsize=8)
            ax2.set_title("Кривая рентабельности активных хозяйств: Факт vs Оптимум", fontsize=10, fontweight="bold")
            ax2.grid(True, alpha=0.25)
            ax2.legend(loc="best", fontsize=8)
        else:
            ax2.text(0.5, 0.5, "Нет активных хозяйств", ha="center", va="center", transform=ax2.transAxes)
            ax2.set_xticks([])
            ax2.set_yticks([])

        fig.tight_layout(pad=1.4)
        self._replace_canvas(TAB_OPTIMIZE, self._opt_plot_frame, fig)

    def _export_opt_table(self) -> None:
        strategy = self.strategy_var.get()
        header = [
            f"Оптимизация господдержки ({self.year_var.get()} г.)",
            f"Охват: {self._current_scope_label()}",
            f"Стратегия: {strategy}, Бюджет: {self.budget_entry.get()} тыс. руб.",
        ]
        export_treeview_with_dialog(self, header, self._opt_tree)

    # -------------------- Обновление данных при смене фильтров --------------------

    def _current_scope_label(self) -> str:
        level = self.scope_level_var.get()
        if level == SCOPE_ALL:
            return SCOPE_ALL
        return f"{level}: {self.scope_value_var.get()}"

    def _on_year_change(self, _choice: str) -> None:
        self._load_year_data(reset_budget=True)

    def _on_scope_level_change(self, choice: str) -> None:
        values = get_scope_values(self._all_year_records, choice)
        if choice == SCOPE_ALL or not values:
            self.scope_value_combo.configure(values=[""], state="disabled")
            self.scope_value_var.set("")
        else:
            self.scope_value_combo.configure(values=values, state="readonly")
            self.scope_value_var.set(values[0])
        self._apply_scope_filter(reset_budget=True)

    def _on_scope_value_change(self, _choice: str) -> None:
        self._apply_scope_filter(reset_budget=True)

    def _load_year_data(self, reset_budget: bool = True) -> None:
        try:
            year = int(self.year_var.get())
        except ValueError:
            year = 2022
        self._all_year_records = load_records(self.db, year)

        level = self.scope_level_var.get()
        values = get_scope_values(self._all_year_records, level)
        if level == SCOPE_ALL or not values:
            self.scope_value_combo.configure(values=[""], state="disabled")
            self.scope_value_var.set("")
        else:
            self.scope_value_combo.configure(values=values, state="readonly")
            if self.scope_value_var.get() not in values:
                self.scope_value_var.set(values[0])

        self._apply_scope_filter(reset_budget=reset_budget)

    def _apply_scope_filter(self, reset_budget: bool = True) -> None:
        level = self.scope_level_var.get()
        val = self.scope_value_var.get()
        self._filtered_records = filter_records(self._all_year_records, level, val)

        self._refresh_payback_tab()
        self._run_scenario_from_sliders()
        self._update_opt_hint()
        if reset_budget:
            self._reset_budget_to_fact()
        self._run_optimization()
        self._update_banner()

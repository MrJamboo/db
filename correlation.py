import tkinter as tk
from tkinter import ttk
import customtkinter as ctk
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from scipy import stats
from sklearn.metrics import r2_score


class CorrelationAnalysisWindow(ctk.CTkToplevel):
    def __init__(self, x_name, y_names, year, model_type, organizations, x_values, y_values_dict):
        super().__init__()
        self.title("Результаты корреляционно-регрессионного анализа")
        self.x_name = x_name
        self.y_names = y_names
        self.year = year
        self.model_type = model_type
        self.organizations = organizations
        self.x_values = x_values
        self.y_values_dict = y_values_dict

        # Настройка окна
        window_width = 1200
        window_height = 800
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        center_x = int(screen_width / 2 - window_width / 2)
        center_y = int(screen_height / 2 - window_height / 2)
        self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
        self.after(100, self.focus)

        # Результаты анализа
        self.results = {}

        # Создание интерфейса
        self.create_widgets()

        # Выполнение анализа
        self.perform_analysis()

    def create_widgets(self):
        """Создание вкладок для отображения результатов"""
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Вкладка с результатами анализа
        self.results_frame = ctk.CTkFrame(self.notebook, fg_color="white")
        self.notebook.add(self.results_frame, text="📊 Результаты анализа")

        # Вкладка с графиками
        self.plots_frame = ctk.CTkFrame(self.notebook, fg_color="white")
        self.notebook.add(self.plots_frame, text="📈 Графики")

        # Вкладка с данными
        self.data_frame = ctk.CTkFrame(self.notebook, fg_color="white")
        self.notebook.add(self.data_frame, text="📋 Исходные данные")

        # Область для текстовых результатов (с прокруткой)
        self.results_text_frame = ctk.CTkScrollableFrame(self.results_frame, fg_color="white")
        self.results_text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.results_label = ctk.CTkLabel(
            self.results_text_frame,
            text="",
            font=ctk.CTkFont(size=12),
            justify=tk.LEFT,
            wraplength=1100
        )
        self.results_label.pack(anchor=tk.NW, padx=10, pady=10)

        # Контейнер для графиков
        self.plots_container = ctk.CTkScrollableFrame(self.plots_frame, fg_color="white")
        self.plots_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Таблица для данных
        self.create_data_table()

    def create_data_table(self):
        """Создание таблицы для отображения исходных данных"""
        # Фрейм для таблицы с прокруткой
        table_frame = ctk.CTkFrame(self.data_frame, fg_color="white")
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Столбцы: Организация, X, все Y
        columns = ["Организация"] + [self.x_name] + self.y_names
        self.tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=20)

        # Настройка столбцов
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=150, anchor=tk.CENTER)

        # Скроллеры
        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        # Размещение
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

    def perform_regression(self, x, y, model_type):
        """Выполнение регрессионного анализа (код из предыдущего ответа)"""
        x = np.array(x)
        y = np.array(y)

        results = {
            'x': x.tolist(),
            'y': y.tolist(),
            'model_type': model_type,
            'equation': '',
            'r_squared': 0,
            'correlation': 0,
            'p_value': 0,
            'predictions': []
        }

        if model_type == "Линейная":
            slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
            results['slope'] = slope
            results['intercept'] = intercept
            results['equation'] = f"y = {slope:.4f} * x + {intercept:.4f}"
            results['r_squared'] = r_value ** 2
            results['correlation'] = r_value
            results['p_value'] = p_value
            results['predictions'] = slope * x + intercept

        elif model_type == "Степенная":
            mask = (x > 0) & (y > 0)
            if not np.all(mask):
                return self.perform_regression(x, y, "Линейная")
            log_x = np.log(x[mask])
            log_y = np.log(y[mask])
            slope, intercept, r_value, p_value, std_err = stats.linregress(log_x, log_y)
            a = np.exp(intercept)
            b = slope
            results['a'] = a
            results['b'] = b
            results['equation'] = f"y = {a:.4f} * x^{b:.4f}"
            results['r_squared'] = r_value ** 2
            results['correlation'] = r_value
            results['p_value'] = p_value
            results['predictions'] = a * (x ** b)

        elif model_type == "Полиномиальная":
            coeffs = np.polyfit(x, y, 2)
            a, b, c = coeffs[2], coeffs[1], coeffs[0]
            results['a'] = a
            results['b'] = b
            results['c'] = c
            results['equation'] = f"y = {c:.4f} * x² + {b:.4f} * x + {a:.4f}"
            results['predictions'] = c * (x ** 2) + b * x + a
            results['r_squared'] = r2_score(y, results['predictions'])
            results['correlation'] = np.corrcoef(y, results['predictions'])[0, 1]
            results['p_value'] = None

        elif model_type == "Экспоненциальная":
            mask = y > 0
            if not np.all(mask):
                return self.perform_regression(x, y, "Линейная")
            log_y = np.log(y[mask])
            slope, intercept, r_value, p_value, std_err = stats.linregress(x[mask], log_y)
            a = np.exp(intercept)
            b = slope
            results['a'] = a
            results['b'] = b
            results['equation'] = f"y = {a:.4f} * e^({b:.4f} * x)"
            results['r_squared'] = r_value ** 2
            results['correlation'] = r_value
            results['p_value'] = p_value
            results['predictions'] = a * np.exp(b * x)

        return results

    def create_plot(self, y_name, results):
        """Создание графика для одной пары X-Y"""
        fig, ax = plt.subplots(figsize=(8, 6), facecolor='white')
        ax.set_facecolor('white')

        x = np.array(results['x'])
        y = np.array(results['y'])
        predictions = np.array(results['predictions'])

        # Сортировка для плавной линии
        sorted_indices = np.argsort(x)
        x_sorted = x[sorted_indices]
        pred_sorted = predictions[sorted_indices]

        # Исходные точки
        ax.scatter(x, y, color='#4CAF50', s=80, alpha=0.7, label='Фактические данные', zorder=5)

        # Линия регрессии
        ax.plot(x_sorted, pred_sorted, color='#FF6B6B', linewidth=2.5,
                label=f'Регрессия: {results["equation"]}', zorder=10)

        # Настройка графика
        ax.set_xlabel(self.x_name, fontsize=12, fontweight='bold')
        ax.set_ylabel(y_name, fontsize=12, fontweight='bold')
        ax.set_title(f'Зависимость {y_name} от {self.x_name}\n'
                     f'R² = {results["r_squared"]:.4f}, r = {results["correlation"]:.4f}',
                     fontsize=14, fontweight='bold', pad=15)

        ax.grid(True, alpha=0.3, linestyle='--')
        ax.legend(loc='best', fontsize=10)

        # Подписи точек (опционально)
        for i, (xi, yi) in enumerate(zip(x, y)):
            ax.annotate(f'({xi:.1f}, {yi:.1f})', (xi, yi),
                        xytext=(5, 5), textcoords='offset points',
                        fontsize=8, alpha=0.7)

        plt.tight_layout()

        # Встраивание в интерфейс
        canvas = FigureCanvasTkAgg(fig, self.plots_container)
        canvas.draw()
        canvas.get_tk_widget().pack(pady=10, padx=10, fill=tk.BOTH, expand=True)

    def fill_data_table(self):
        """Заполнение таблицы исходными данными"""
        # Очистка таблицы
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Добавление строк
        for i, org in enumerate(self.organizations):
            row = [org, self.x_values[i]]
            for y_name in self.y_names:
                row.append(self.y_values_dict[y_name][i])
            self.tree.insert('', tk.END, values=row)

    def perform_analysis(self):
        """Основной метод анализа"""
        if len(self.organizations) < 3:
            self.results_label.configure(
                text="⚠️ Недостаточно данных для проведения анализа.\n"
                     "Требуется минимум 3 организации с полными данными."
            )
            return

        results_text = ""
        results_text += f"{'=' * 80}\n"
        results_text += f"КОРРЕЛЯЦИОННО-РЕГРЕССИОННЫЙ АНАЛИЗ\n"
        results_text += f"Год: {self.year}\n"
        results_text += f"Тип модели: {self.model_type}\n"
        results_text += f"Независимая переменная (X): {self.x_name}\n"
        results_text += f"{'=' * 80}\n\n"

        for y_name in self.y_names:
            y_data = self.y_values_dict[y_name]
            regression_results = self.perform_regression(self.x_values, y_data, self.model_type)
            regression_results['x_label'] = self.x_name
            self.results[y_name] = regression_results

            results_text += f"📈 Зависимая переменная (Y): {y_name}\n"
            results_text += f"{'-' * 60}\n"
            results_text += f"Уравнение регрессии: {regression_results['equation']}\n"
            results_text += f"Коэффициент детерминации R²: {regression_results['r_squared']:.4f}\n"
            results_text += f"Коэффициент корреляции: {regression_results['correlation']:.4f}\n"
            if regression_results.get('p_value') is not None:
                results_text += f"p-value: {regression_results['p_value']:.6f}\n"
                if regression_results['p_value'] < 0.05:
                    results_text += "  → Статистически значимо (p < 0.05)\n"
                else:
                    results_text += "  → Статистически не значимо (p >= 0.05)\n"

            corr = abs(regression_results['correlation'])
            if corr >= 0.7:
                strength = "Сильная"
            elif corr >= 0.5:
                strength = "Средняя"
            elif corr >= 0.3:
                strength = "Слабая"
            else:
                strength = "Очень слабая"
            direction = "положительная" if regression_results['correlation'] > 0 else "отрицательная"
            results_text += f"Характер связи: {strength} {direction} корреляция\n"
            results_text += f"Доля объяснённой дисперсии: {regression_results['r_squared'] * 100:.1f}%\n\n"

            # Создание графика
            self.create_plot(y_name, regression_results)

        self.results_label.configure(text=results_text)
        self.fill_data_table()
import tkinter as tk
from tkinter import ttk
import customtkinter as ctk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np
from aireport import AIReport


class Graph(ctk.CTkToplevel):
    def __init__(self, x_categories, y_values, diagram, table):
        super().__init__()
        self.title("График")
        self.table = [f'Данные по таблице "{table}"']
        self.geometry("1000x700")
        self.after(100, self.focus)
        if diagram == 1:
            self.init_bar_chart(x_categories, y_values)
        elif diagram == 2:
            self.init_pie_chart(x_categories, y_values)


    def init_bar_chart(self, x_categories, y_values):
        """Столбчатая диаграмма - Удой по организациям"""
        frame = ttk.Frame(self)
        frame.pack(fill=tk.BOTH, expand=True)

        ai_button = ctk.CTkButton(
            frame,
            text="🤖 Анализ ИИ",
            font=("Arial", 14, "bold"),
            fg_color="#4CAF50",
            hover_color="#45a049",
            width=150,
            height=35,
            corner_radius=8,
            command= lambda: AIReport([self.table, x_categories, y_values])
        )
        ai_button.pack(side=tk.TOP, padx=10, anchor='e')

        # Область для графика
        self.frame = ttk.Frame(frame)
        self.frame.pack(fill=tk.BOTH, expand=True)

        # Первоначальное построение графика
        self.update_bar_chart(x_categories, y_values)

    def update_bar_chart(self, x_categories, y_values):
        """Обновление столбчатой диаграммы"""
        # Очищаем предыдущий график
        for widget in self.frame.winfo_children():
            widget.destroy()

        # Преобразуем строковые значения в числа
        # Заменяем запятые на точки и конвертируем в float
        numeric_values = []
        for val in y_values[1:]:  # Пропускаем первый элемент (заголовок)
            numeric_values.append(float(val))

        # Создаем график
        fig = Figure(figsize=(10, 6), dpi=100)
        ax = fig.add_subplot(111)

        # Создаем столбчатую диаграмму с числовыми значениями
        bars = ax.bar(x_categories[1:], numeric_values, color=plt.cm.viridis(np.linspace(0, 1, len(x_categories) - 1)))

        # Настраиваем внешний вид
        ax.set_title(y_values[0], fontsize=14, fontweight='bold')
        ax.set_ylabel('Значение', fontsize=12)
        ax.set_xlabel(x_categories[0], fontsize=12)
        ax.tick_params(axis='x', rotation=45)
        ax.grid(axis='y', alpha=0.3)

        # Добавляем значения на столбцы
        for bar, value in zip(bars, numeric_values):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2., height + 0.1,
                    f'{value:.1f}',  # Форматируем с одним знаком после запятой
                    ha='center', va='bottom', fontweight='bold')

        # Настраиваем пределы оси Y для лучшего отображения
        max_value = max(numeric_values) if numeric_values else 1
        ax.set_ylim(0, max_value * 1.2)  # Добавляем 20% запаса сверху

        fig.tight_layout()

        # Встраиваем в Tkinter
        canvas = FigureCanvasTkAgg(fig, self.frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def init_pie_chart(self, x_categories, y_values):
        """Круговая диаграмма"""
        frame = ttk.Frame(self)
        frame.pack(fill=tk.BOTH, expand=True)

        ai_button = ctk.CTkButton(
            frame,
            text="🤖 Анализ ИИ",
            font=("Arial", 14, "bold"),
            fg_color="#4CAF50",
            hover_color="#45a049",
            width=150,
            height=35,
            corner_radius=8,
            command= lambda: AIReport([self.table, x_categories, y_values])
        )
        ai_button.pack(side=tk.TOP, padx=10, anchor='e')

        self.frame = ttk.Frame(frame)
        self.frame.pack(fill=tk.BOTH, expand=True)

        self.update_pie_chart(x_categories, y_values)

    def update_pie_chart(self, zones, production):
        """Проценты снаружи диаграммы"""
        for widget in self.frame.winfo_children():
            widget.destroy()

        numeric_values = [float(val) for val in production[1:]]

        fig = Figure(figsize=(12, 8), dpi=100)
        ax = fig.add_subplot(111)

        colors = plt.cm.Set3(np.linspace(0, 1, len(zones[1:])))

        # ИСПРАВЛЕНО: распаковываем только 2 значения, так как autopct=None
        wedges, texts = ax.pie(
            numeric_values,
            labels=None,
            colors=colors,
            startangle=90,
        )

        # Добавляем проценты снаружи вручную
        total = sum(numeric_values)
        bbox_props = dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8, edgecolor='gray')

        for i, (wedge, value) in enumerate(zip(wedges, numeric_values)):
            percent = (value / total) * 100
            if percent > 0:  # Показываем только если больше 3%
                ang = (wedge.theta2 + wedge.theta1) / 2
                # Конвертируем угол в радианы для тригонометрических функций
                ang_rad = np.deg2rad(ang)
                y = np.sin(ang_rad)
                x = np.cos(ang_rad)

                # Определяем выравнивание в зависимости от положения
                if x > 0:
                    horizontalalignment = 'left'
                else:
                    horizontalalignment = 'right'

                # Корректируем позицию текста в зависимости от квадранта
                text_x = 1.4 * x
                text_y = 1.4 * y

                # Добавляем линию-указатель и текст
                ax.annotate(f'{percent:.1f}%',
                            xy=(x, y), xycoords='data',
                            xytext=(text_x, text_y), textcoords='data',
                            bbox=bbox_props,
                            horizontalalignment=horizontalalignment,
                            verticalalignment='center',
                            fontsize=9,
                            fontweight='bold',
                            arrowprops=dict(arrowstyle="-",
                                            connectionstyle=f"arc3,rad=0.1",
                                            color='gray', alpha=0.6, linewidth=1))

        # Легенда с процентами
        legend_labels = []
        for zone, value in zip(zones[1:], numeric_values):
            percent = (value / total) * 100
            legend_labels.append(f'{zone}: {value:,.0f} ({percent:.1f}%)')

        ax.legend(wedges, legend_labels, title=zones[0],
                  loc="center left", bbox_to_anchor=(1, 0, 0.5, 1),
                  fontsize=9)

        ax.set_title(production[0],
                     fontsize=14, fontweight='bold', pad=40)

        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, self.frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    # def init_line_chart(self):
    #     """Линейный график - Динамика производства молока"""
    #     frame = ttk.Frame(self.tab2)
    #     frame.pack(fill=tk.BOTH, expand=True)
    #
    #     self.line_frame = ttk.Frame(frame)
    #     self.line_frame.pack(fill=tk.BOTH, expand=True)
    #
    #     self.update_line_chart()
    #
    # def update_line_chart(self):
    #     """Обновление линейного графика"""
    #     for widget in self.line_frame.winfo_children():
    #         widget.destroy()
    #
    #     # Генерируем данные за 5 лет
    #     years = [2019, 2020, 2021, 2022, 2023]
    #
    #     fig = Figure(figsize=(10, 6), dpi=100)
    #     ax = fig.add_subplot(111)
    #
    #     # Генерируем данные для 3 организаций
    #     organizations = ['МолокоАгро-Москва', 'DairyФерма-СПб', 'Бурёнка-Казань']
    #     colors = ['#2E86AB', '#A23B72', '#F18F01']
    #
    #     for i, org in enumerate(organizations):
    #         # Создаем тренд с случайными колебаниями
    #         base = random.randint(5000, 6000)
    #         trend = np.linspace(0, 800, len(years))  # положительный тренд
    #         noise = np.random.normal(0, 100, len(years))
    #         production = base + trend + noise
    #
    #         ax.plot(years, production, 'o-', linewidth=2.5,
    #                 label=org, color=colors[i], markersize=8)
    #
    #     ax.set_title('Динамика валового производства молока', fontsize=14, fontweight='bold')
    #     ax.set_ylabel('Производство, ц', fontsize=12)
    #     ax.set_xlabel('Год', fontsize=12)
    #     ax.legend()
    #     ax.grid(True, alpha=0.3)
    #     ax.set_xticks(years)
    #
    #     fig.tight_layout()
    #
    #     canvas = FigureCanvasTkAgg(fig, self.line_frame)
    #     canvas.draw()
    #     canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    #
    #
    # def init_scatter_plot(self):
    #     """Диаграмма рассеяния - Корреляционный анализ"""
    #     frame = ttk.Frame(self.tab4)
    #     frame.pack(fill=tk.BOTH, expand=True)
    #
    #     # Кнопки для выбора типа анализа
    #     btn_frame = ttk.Frame(frame)
    #     btn_frame.pack(pady=10)
    #
    #     ttk.Button(btn_frame, text="Затраты vs Удой",
    #                command=lambda: self.update_scatter_plot('cost_vs_yield')).pack(side=tk.LEFT, padx=5)
    #     ttk.Button(btn_frame, text="Цена vs Рентабельность",
    #                command=lambda: self.update_scatter_plot('price_vs_profit')).pack(side=tk.LEFT, padx=5)
    #
    #     self.scatter_frame = ttk.Frame(frame)
    #     self.scatter_frame.pack(fill=tk.BOTH, expand=True)
    #
    #     self.update_scatter_plot('cost_vs_yield')
    #
    # def update_scatter_plot(self, analysis_type):
    #     """Обновление диаграммы рассеяния"""
    #     for widget in self.scatter_frame.winfo_children():
    #         widget.destroy()
    #
    #     fig = Figure(figsize=(10, 6), dpi=100)
    #     ax = fig.add_subplot(111)
    #
    #     # Генерируем случайные данные для 20 организаций
    #     n_organizations = 20
    #
    #     if analysis_type == 'cost_vs_yield':
    #         # Затраты на корову vs Удой
    #         costs = [random.randint(40, 100) for _ in range(n_organizations)]
    #         yield_per_cow = [cost * 70 + random.randint(-500, 500) for cost in costs]
    #
    #         ax.scatter(costs, yield_per_cow, alpha=0.7, s=100, c=costs, cmap='viridis')
    #         ax.set_xlabel('Затраты на 1 корову, тыс. руб.')
    #         ax.set_ylabel('Среднегодовой удой, кг/гол.')
    #         ax.set_title('Зависимость удоя от затрат на содержание', fontsize=14, fontweight='bold')
    #
    #         # Добавляем линию тренда
    #         z = np.polyfit(costs, yield_per_cow, 1)
    #         p = np.poly1d(z)
    #         ax.plot(costs, p(costs), "r--", alpha=0.8, linewidth=2)
    #
    #     else:
    #         # Цена реализации vs Рентабельность
    #         price = [random.randint(250, 450) for _ in range(n_organizations)]
    #         profitability = [(p - 300) * 0.5 + random.randint(-10, 10) for p in price]
    #
    #         ax.scatter(price, profitability, alpha=0.7, s=100, c=profitability, cmap='plasma')
    #         ax.set_xlabel('Цена реализации 1 ц молока, руб.')
    #         ax.set_ylabel('Рентабельность, %')
    #         ax.set_title('Зависимость рентабельности от цены реализации', fontsize=14, fontweight='bold')
    #
    #         # Линия тренда
    #         z = np.polyfit(price, profitability, 1)
    #         p = np.poly1d(z)
    #         ax.plot(price, p(price), "r--", alpha=0.8, linewidth=2)
    #
    #     ax.grid(True, alpha=0.3)
    #     fig.tight_layout()
    #
    #     canvas = FigureCanvasTkAgg(fig, self.scatter_frame)
    #     canvas.draw()
    #     canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
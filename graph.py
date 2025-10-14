import tkinter as tk
from tkinter import ttk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np


class Graph(tk.Tk):
    def __init__(self, x_categories, y_values):
        super().__init__()
        self.title("График")
        self.geometry("1000x700")
        self.init_bar_chart(x_categories, y_values)

    def init_bar_chart(self, x_categories, y_values):
        """Столбчатая диаграмма - Удой по организациям"""
        frame = ttk.Frame(self)
        frame.pack(fill=tk.BOTH, expand=True)

        # Область для графика
        self.bar_frame = ttk.Frame(frame)
        self.bar_frame.pack(fill=tk.BOTH, expand=True)

        # Первоначальное построение графика
        self.update_bar_chart(x_categories, y_values)

    def update_bar_chart(self, x_categories, y_values):
        """Обновление столбчатой диаграммы"""
        # Очищаем предыдущий график
        for widget in self.bar_frame.winfo_children():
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
        canvas = FigureCanvasTkAgg(fig, self.bar_frame)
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
    # def init_pie_chart(self):
    #     """Круговая диаграмма - Структура производства"""
    #     frame = ttk.Frame(self.tab3)
    #     frame.pack(fill=tk.BOTH, expand=True)
    #
    #     self.pie_frame = ttk.Frame(frame)
    #     self.pie_frame.pack(fill=tk.BOTH, expand=True)
    #
    #     self.update_pie_chart()
    #
    # def update_pie_chart(self):
    #     """Обновление круговой диаграммы"""
    #     for widget in self.pie_frame.winfo_children():
    #         widget.destroy()
    #
    #     # Данные для круговой диаграммы
    #     zones = ['Северная зона', 'Южная зона', 'Центральная зона', 'Восточная зона']
    #     production = [random.randint(10000, 50000) for _ in range(len(zones))]
    #
    #     fig = Figure(figsize=(10, 6), dpi=100)
    #     ax = fig.add_subplot(111)
    #
    #     # Создаем круговую диаграмму
    #     colors = plt.cm.Set3(np.linspace(0, 1, len(zones)))
    #     wedges, texts, autotexts = ax.pie(production, labels=zones, autopct='%1.1f%%',
    #                                       colors=colors, startangle=90)
    #
    #     # Улучшаем внешний вид
    #     for autotext in autotexts:
    #         autotext.set_color('white')
    #         autotext.set_fontweight('bold')
    #
    #     ax.set_title('Структура производства молока по зонам субъекта',
    #                  fontsize=14, fontweight='bold')
    #
    #     fig.tight_layout()
    #
    #     canvas = FigureCanvasTkAgg(fig, self.pie_frame)
    #     canvas.draw()
    #     canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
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


if __name__ == "__main__":
    app = GraphExample()
    app.mainloop()
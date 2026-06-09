import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
import numpy as np
from config import *
import analytic
from aireport import AIReport



class DashboardWindow(ctk.CTkToplevel):
    def __init__(self, years):
        super().__init__()

        self.active_notifications = []
        self.last_recommendation_metric = None

        # Настройки окна
        self.title("📊 Дашборд аналитики")
        #self.geometry("1300x850")

        # Устанавливаем белый фон для окна
        self.configure(fg_color="white")

        # Делаем окно модальным
        self.after(100, self.focus)

        # Центрируем окно
        self.update_idletasks()
        width = 1300
        height = 850
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')

        # Данные таблицы (если переданы)
        self.table_data = self.get_sample_data()

        # Доступные таблицы
        self.available_tables = GROUP_MODULE_TITLES
        self.current_table = GROUP_MODULE_TITLES[0]

        # Доступные годы
        self.available_years = years
        self.current_year = years[0]

        # Список добавленных графиков
        self.graphs = []
        self.current_graph_index = 0

        # Встроенные холсты matplotlib (для очистки при закрытии)
        self._canvases = []

        # Настройка сетки
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Создаем интерфейс
        self.create_header()
        self.create_control_panel()
        self.create_dashboard_area()

        # Обработчик закрытия
        self.protocol("WM_DELETE_WINDOW", self.close_window)

    def create_header(self):
        """Создает верхнюю панель с заголовком, выбором таблицы, года и интервала"""
        header_frame = ctk.CTkFrame(self, fg_color="white", height=60)
        header_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 0))
        header_frame.grid_columnconfigure(0, weight=1)

        # Заголовок слева
        title_label = ctk.CTkLabel(
            header_frame,
            text="📊 Дашборд аналитики",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color="#333333"
        )
        title_label.grid(row=0, column=0, padx=10, pady=10, sticky="w")

        # Выбор таблицы, года и интервала справа
        selector_frame = ctk.CTkFrame(header_frame, fg_color="white")
        selector_frame.grid(row=0, column=1, padx=10, pady=10, sticky="e")

        # КНОПКА ИИИИИИИИИИИИИИИИИИИИИИИИИИИИИИИИИИИИИ
        ctk.CTkButton(
            selector_frame,
            text="🤖 Анализ ИИ",
            font=("Arial", 14, "bold"),
            fg_color="#4CAF50",
            hover_color="#45a049",
            width=150,
            height=35,
            corner_radius=8,
            command= self.ai_report
        ).pack(side="left", padx=(0, 30))

        # Комбобокс выбора таблицы
        ctk.CTkLabel(
            selector_frame,
            text="Таблица:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#333333"
        ).pack(side="left", padx=(0, 5))

        self.table_var = ctk.StringVar(value=self.current_table)
        self.table_combo = ctk.CTkComboBox(
            selector_frame,
            values=self.available_tables,
            variable=self.table_var,
            width=200,
            state="readonly",
            command=self.on_table_change,
            fg_color="white",
            border_color="#cccccc",
            button_color="#4CAF50",
            button_hover_color="#45a049"
        )
        self.table_combo.pack(side="left", padx=(0, 15))

        # Выбор года
        ctk.CTkLabel(
            selector_frame,
            text="Год:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#333333"
        ).pack(side="left", padx=(0, 5))

        self.year_var = ctk.StringVar(value=self.current_year)
        self.year_combo = ctk.CTkComboBox(
            selector_frame,
            values=self.available_years,
            variable=self.year_var,
            width=100,
            state="readonly",
            command=self.on_year_change,
            fg_color="white",
            border_color="#cccccc",
            button_color="#4CAF50",
            button_hover_color="#45a049"
        )
        self.year_combo.pack(side="left", padx=(0, 15))

        # Выбор интервала (количество групп)
        ctk.CTkLabel(
            selector_frame,
            text="Количество групп:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#333333"
        ).pack(side="left", padx=(0, 5))


        self.interval_entry = ctk.CTkEntry(
            selector_frame,
            width=120,
            fg_color="white",
            border_color="#cccccc",
        )
        self.interval_entry.pack(side="left")

    def ai_report(self):
        if len(self.graphs) == 0:
            self.show_notification('Нет доступных графиков', 'error')
            return
        # [['Показатель', 'от 0 до 4', 'от 4.1 до 8', 'от 8.1 до 12', 'от 12.1 до 16', 'от 16.1 до 20', 'свыше 20'],
        # ['Поголовье коров в среднем на 1 хозяйство (гол.)', '422.0', '1109.0', '1154.0', '1882.0', 0, '1015.0']]
        result = []

        for item in self.graphs:
            result.append([f'Данные по таблице "{item['table']}":'])
            # Добавляем строку с показателями (категориями)
            result.append([f'Показатели за {item['year']} год'] + item['categories'])

            str_values = [str(val) for val in item['values']]
            result.append([item['metric']] + str_values)

        AIReport(result)

    def on_table_change(self, choice):
        """Обработчик изменения таблицы"""
        self.current_table = choice
        self.last_recommendation_metric = None  # Сброс
        # Закрываем все активные уведомления
        for notif in self.active_notifications:
            try:
                notif.destroy()
            except:
                pass
        self.active_notifications.clear()
        self.show_notification(f"Выбрана таблица: {choice}", "info")
        if choice in GROUP_MODULE_TITLES[0]:

            self.metrics = GROUP_MODULE_ROWS_1  # Все показатели
            self.metric_var = ctk.StringVar(value=self.metrics[0] if self.metrics else "")
            self.metric_combo.configure(values=self.metrics)
            self.metric_combo.set(self.metrics[0])
        elif choice in GROUP_MODULE_TITLES[1]:
            self.metrics = GROUP_MODULE_ROWS_2  # Все показатели
            self.metric_var = ctk.StringVar(value=self.metrics[0] if self.metrics else "")
            self.metric_combo.configure(values=self.metrics)
            self.metric_combo.set(self.metrics[0])

    def on_year_change(self, choice):
        """Обработчик изменения года"""
        self.current_year = choice
        self.last_recommendation_metric = None  # Сброс, чтобы рекомендации снова показывались
        self.show_notification(f"Выбран {choice} год", "info")


    def get_sample_data(self, table_name=GROUP_MODULE_TITLES[0], groups_count=6, year=2022):
        """Возвращает пример данных для демонстрации"""
        if table_name in GROUP_MODULE_TITLES[0]:
            number = 0
            self.headers = GROUP_MODULE_ROWS_1
            _interval = analytic.make_calculations(VALUES_CB_CALCULATE[5], year)
        elif table_name in GROUP_MODULE_TITLES[1]:
            number = 1
            self.headers = GROUP_MODULE_ROWS_2
            _interval = analytic.make_calculations(VALUES_CB_CALCULATE[0], year)
        m = _interval[1][0][1]
        for i in _interval[1]:
            m = int(max(i[1], m))
        interval = m // groups_count
        column_names, values = analytic.grouping(interval, groups_count, number, year)

        data = []
        for i in range(1, len(column_names)):
            data.append([column_names[i]])
            for j in range(len(values)):
                data[i-1].append(values[j][i])
        return data

    def create_control_panel(self):
        """Создает панель управления дашбордом"""
        control_frame = ctk.CTkFrame(self, fg_color="white", border_width=1, border_color="#e0e0e0")
        control_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=10)
        control_frame.grid_columnconfigure(1, weight=1)

        # Выбор показателя
        ctk.CTkLabel(
            control_frame,
            text="Показатель:",
            font=ctk.CTkFont(size=12),
            text_color="#333333"
        ).grid(row=0, column=0, padx=5, pady=10, sticky="w")

        # Получаем все показатели из заголовков (пропускаем первый столбец с группами)
        self.metrics = self.headers
        self.metric_var = ctk.StringVar(value=self.metrics[0] if self.metrics else "")

        self.metric_combo = ctk.CTkComboBox(
            control_frame,
            values=self.metrics,
            variable=self.metric_var,
            command=self.on_metric_change,
            width=400,
            state='readonly',
            fg_color="white",
            border_color="#cccccc",
            button_color="#4CAF50",
            button_hover_color="#45a049"
        )
        self.metric_combo.grid(row=0, column=1, padx=5, pady=10, sticky="ew")

        # Тип графика
        ctk.CTkLabel(
            control_frame,
            text="Тип графика:",
            font=ctk.CTkFont(size=12),
            text_color="#333333"
        ).grid(row=0, column=2, padx=5, pady=10, sticky="w")

        self.chart_type = ctk.StringVar(value="Столбчатая")
        chart_types = ["Столбчатая", "Линейная", "Точечная", "Круговая"]
        chart_combo = ctk.CTkComboBox(
            control_frame,
            values=chart_types,
            variable=self.chart_type,
            width=150,
            state="readonly",
            fg_color="white",
            border_color="#cccccc",
            button_color="#4CAF50",
            button_hover_color="#45a049"
        )
        chart_combo.grid(row=0, column=3, padx=5, pady=10)

        # Кнопка добавления графика
        add_btn = ctk.CTkButton(
            control_frame,
            text="➕ Добавить график",
            command=self.add_graph,
            fg_color="#4CAF50",
            hover_color="#45a049",
            width=150,
            height=35,
            corner_radius=5,
            text_color="white",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        add_btn.grid(row=0, column=4, padx=10, pady=10)

        # Кнопка очистки всех графиков
        clear_btn = ctk.CTkButton(
            control_frame,
            text="🗑️ Очистить все",
            command=self.clear_all_graphs,
            fg_color="#f44336",
            hover_color="#d32f2f",
            width=150,
            height=35,
            corner_radius=5,
            text_color="white",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        clear_btn.grid(row=0, column=5, padx=5, pady=10)

        # Настройка количества колонок
        ctk.CTkLabel(
            control_frame,
            text="Колонок:",
            font=ctk.CTkFont(size=12),
            text_color="#333333"
        ).grid(row=0, column=6, padx=5, pady=10, sticky="w")

        self.columns_var = ctk.StringVar(value="2")
        columns_combo = ctk.CTkComboBox(
            control_frame,
            values=["1", "2", "3", "4"],
            variable=self.columns_var,
            width=80,
            command=self.update_grid_config,
            fg_color="white",
            border_color="#cccccc",
            button_color="#4CAF50",
            button_hover_color="#45a049"
        )
        columns_combo.grid(row=0, column=7, padx=5, pady=10)

        # Кнопка закрытия
        close_btn = ctk.CTkButton(
            control_frame,
            text="✖ Закрыть",
            command=self.close_window,
            fg_color="#6c757d",
            hover_color="#5a6268",
            width=100,
            height=35,
            corner_radius=5,
            text_color="white",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        close_btn.grid(row=0, column=8, padx=10, pady=10)

    def create_dashboard_area(self):
        """Создает область для графиков"""
        # Основной контейнер дашборда
        dashboard_container = ctk.CTkFrame(self, fg_color="white")
        dashboard_container.grid(row=2, column=0, sticky="nsew", padx=10, pady=(0, 10))
        dashboard_container.grid_rowconfigure(0, weight=1)
        dashboard_container.grid_columnconfigure(0, weight=1)

        # Область с прокруткой для графиков
        self.dashboard_area = ctk.CTkScrollableFrame(
            dashboard_container,
            fg_color="white",
            scrollbar_button_color="#4CAF50",
            scrollbar_button_hover_color="#45a049"
        )
        self.dashboard_area.grid(row=0, column=0, sticky="nsew")

        # Контейнер для графиков с динамической сеткой
        self.graphs_container = ctk.CTkFrame(self.dashboard_area, fg_color="white")
        self.graphs_container.pack(fill="both", expand=True)

        # Показываем пустой дашборд
        self.show_empty_dashboard()

    def show_empty_dashboard(self):
        """Показывает сообщение о пустом дашборде"""
        empty_frame = ctk.CTkFrame(self.graphs_container, fg_color="white")
        empty_frame.pack(expand=True, fill="both")

        icon_label = ctk.CTkLabel(
            empty_frame,
            text="📊",
            font=ctk.CTkFont(size=72),
            text_color="#333333"
        )
        icon_label.pack(expand=True, pady=(100, 10))

        text_label = ctk.CTkLabel(
            empty_frame,
            text=f"Дашборд пуст\n\nВыберите показатели и нажмите 'Добавить график'\n\nТаблица: {self.current_table}, Год: {self.current_year}",
            font=ctk.CTkFont(size=16),
            justify="center",
            text_color="#666666"
        )
        text_label.pack(expand=True, pady=10)

    def update_grid_config(self, *args):
        """Обновляет конфигурацию сетки для графиков"""
        try:
            self.columns = int(self.columns_var.get())
        except:
            self.columns = 2

        # Полностью очищаем и перестраиваем дашборд
        self.graphs_container.destroy()

        # Создаем новый контейнер
        self.graphs_container = ctk.CTkFrame(self.dashboard_area, fg_color="white")
        self.graphs_container.pack(fill="both", expand=True)

        # Перестраиваем графики
        if not self.graphs:
            self.show_empty_dashboard()
        else:
            self.refresh_graphs_display()

    def add_graph(self):
        """Добавляет новый график в дашборд"""
        try:
            self.table_data = self.get_sample_data(self.table_combo.get(), int(self.interval_entry.get()), self.year_var.get())
        except ValueError:
            self.show_notification("Не заполнено поле интервала", "error")
            return

        metric = self.metric_var.get()
        chart_type = self.chart_type.get()

        if not metric:
            self.show_notification("Выберите показатель", "warning")
            return

        # Находим индекс выбранного показателя
        try:
            metric_index = self.headers.index(metric) + 1
        except ValueError:
            self.show_notification("Показатель не найден", "error")
            return

        # Получаем данные для графика
        categories = [row[0] for row in self.table_data]  # Названия групп
        values = []
        for row in self.table_data:
            # if row[metric_index] == 0:
            #     continue
            values.append(row[metric_index])
        # Создаем объект графика
        graph = {
            'id': self.current_graph_index,
            'metric': metric,
            'chart_type': chart_type,
            'categories': categories,
            'values': values,
            'table': self.current_table,
            'year': self.current_year,
            'frame': None
        }

        self.graphs.append(graph)

        self.current_graph_index += 1

        # Обновляем отображение
        self.refresh_graphs_display()
        self.show_notification(f"График '{metric}' добавлен", "success")

    def refresh_graphs_display(self):
        """Обновляет отображение всех графиков в сетке"""
        # Очищаем контейнер
        if not hasattr(self, 'graphs_container') or not self.graphs_container.winfo_exists():
            return
        for widget in self.graphs_container.winfo_children():
            widget.destroy()

        if not self.graphs:
            self.show_empty_dashboard()
            return

        # Получаем количество колонок
        try:
            columns = int(self.columns_var.get())
        except:
            columns = 2

        # Создаем сетку для графиков
        rows = (len(self.graphs) + columns - 1) // columns

        # Настраиваем веса колонок
        for col in range(columns):
            self.graphs_container.grid_columnconfigure(col, weight=1, uniform="graph")
        for row in range(rows):
            self.graphs_container.grid_rowconfigure(row, weight=1)

        for i, graph in enumerate(self.graphs):
            row = i // columns
            col = i % columns

            # Создаем фрейм для графика
            graph_frame = ctk.CTkFrame(
                self.graphs_container,
                fg_color="white",
                border_width=1,
                border_color="#e0e0e0",
                corner_radius=8
            )
            graph_frame.grid(row=row, column=col, padx=5, pady=5, sticky="nsew")

            # Заголовок графика
            header_frame = ctk.CTkFrame(graph_frame, fg_color="#f8f9fa", height=35, corner_radius=0)
            header_frame.pack(fill="x")
            header_frame.pack_propagate(False)

            # Информация о таблице, годе и интервале
            table_label = ctk.CTkLabel(
                header_frame,
                text=f"[{graph['table']}, {graph['year']} г.]",
                font=ctk.CTkFont(size=10, weight="bold"),
                text_color="#4CAF50"
            )
            table_label.pack(side="left", padx=(10, 5))

            # ctk.CTkLabel(
            #     header_frame,
            #     text=f"{graph['metric']}",
            #     font=ctk.CTkFont(size=12, weight="bold"),
            #     text_color="#333333"
            # ).pack(side="left", padx=5)

            # Кнопка удаления графика
            delete_btn = ctk.CTkButton(
                header_frame,
                text="✖",
                width=25,
                height=25,
                fg_color="transparent",
                hover_color="#ffeeee",
                text_color="#f44336",
                font=ctk.CTkFont(size=14, weight="bold"),
                command=lambda g=graph: self.remove_graph(g['id'])
            )
            delete_btn.pack(side="right", padx=5)

            # Создаем график
            self.create_matplotlib_graph(graph_frame, graph)

    def create_matplotlib_graph(self, parent_frame, graph):
        """Создает график matplotlib внутри фрейма"""
        # Настройка стиля matplotlib для белого фона
        plt.style.use('default')

        # Создаем фигуру с белым фоном
        fig = Figure(figsize=(5, 4), dpi=80, facecolor='white')
        ax = fig.add_subplot(111, facecolor='white')

        # Настройка цвета осей и текста
        ax.spines['bottom'].set_color('#333333')
        ax.spines['top'].set_color('#333333')
        ax.spines['left'].set_color('#333333')
        ax.spines['right'].set_color('#333333')
        ax.xaxis.label.set_color('#333333')
        ax.yaxis.label.set_color('#333333')
        ax.title.set_color('#333333')
        ax.tick_params(axis='x', colors='#333333')
        ax.tick_params(axis='y', colors='#333333')

        categories = graph['categories']
        values = graph['values']

        # Фильтруем нулевые значения для некоторых типов графиков
        non_zero_indices = [i for i, v in enumerate(values)] # if v > 0
        non_zero_categories = [categories[i] for i in non_zero_indices]
        non_zero_values = [values[i] for i in non_zero_indices]

        # Создаем график выбранного типа
        if graph['chart_type'] == "Столбчатая":
            x = range(len(non_zero_categories))
            bars = ax.bar(x, non_zero_values, color=plt.cm.viridis(np.linspace(0.2, 0.8, len(non_zero_categories))))

            # Настраиваем оси
            ax.set_xticks(x)
            ax.set_xticklabels(non_zero_categories, rotation=45, ha='right', fontsize=10)

            # Добавляем значения на столбцы
            for bar, val in zip(bars, non_zero_values):
                if val > 0:
                    height = bar.get_height()
                    ax.text(bar.get_x() + bar.get_width() / 2., height,
                            f'{val:.1f}', ha='center', va='bottom', fontsize=9, color='#333333')

            ax.set_title(f"{graph['metric']}\n({graph['table']}, {graph['year']} г.)", fontsize=10, fontweight='bold',
                         pad=8,
                         color='#333333')

        elif graph['chart_type'] == "Линейная":
            x = range(len(non_zero_categories))
            ax.plot(x, non_zero_values, 'o-', linewidth=2, markersize=6, color='#4CAF50')
            ax.set_xticks(x)
            ax.set_xticklabels(non_zero_categories, rotation=45, ha='right', fontsize=10)
            ax.grid(True, alpha=0.3, color='#cccccc')

            # Добавляем значения
            for i, val in enumerate(non_zero_values):
                if val > 0:
                    ax.text(i, val, f'{val:.1f}', ha='center', va='bottom', fontsize=7, color='#333333')

            ax.set_title(f"{graph['metric']}\n({graph['table']}, {graph['year']} г.)", fontsize=10, fontweight='bold',
                         pad=8,
                         color='#333333')

        elif graph['chart_type'] == "Точечная":
            # Для точечной диаграммы используем индексы как x
            x = range(len(non_zero_values))
            scatter = ax.scatter(x, non_zero_values, s=80, c=non_zero_values, cmap='plasma', alpha=0.7)
            ax.set_xticks(x)
            ax.set_xticklabels(non_zero_categories, rotation=45, ha='right', fontsize=10)
            ax.grid(True, alpha=0.3, color='#cccccc')

            # Добавляем цветовую шкалу
            cbar = fig.colorbar(scatter, ax=ax, shrink=0.8)
            cbar.ax.yaxis.set_tick_params(color='#333333')
            cbar.outline.set_edgecolor('#333333')

            ax.set_title(f"{graph['metric']}\n({graph['table']}, {graph['year']} г.)", fontsize=10, fontweight='bold',
                         pad=8,
                         color='#333333')

        elif graph['chart_type'] == "Круговая":
            if sum(values) > 0:
                pie_values = [v for v in values if v > 0]
                pie_labels = [categories[i] for i, v in enumerate(values) if v > 0]
                if pie_values:
                    # Увеличиваем ширину фигуры, чтобы было место для заголовка и легенды
                    fig.set_size_inches(6.5, 4.5)  # было (5,4) – увеличили ширину

                    wedges, texts, autotexts = ax.pie(
                        pie_values,
                        labels=None,
                        autopct='%1.1f%%',
                        startangle=90,
                        pctdistance=0.8,
                        textprops={'fontsize': 8, 'color': 'white', 'weight': 'bold'}
                    )
                    for autotext in autotexts:
                        autotext.set_color('white')
                        autotext.set_fontweight('bold')

                    total = sum(pie_values)
                    legend_labels = [f'{label}: {val:.1f} ({val / total * 100:.1f}%)'
                                     for label, val in zip(pie_labels, pie_values)]

                    # Легенда справа
                    ax.legend(wedges, legend_labels,
                              loc='center left',
                              bbox_to_anchor=(1, 0.5),
                              fontsize=7,
                              frameon=True,
                              fancybox=True,
                              shadow=True)

                    # Заголовок – принудительно центрируем по всей фигуре, а не по осям
                    fig.suptitle(f"{graph['metric']}\n({graph['table']}, {graph['year']} г.)",
                                 fontsize=10, fontweight='bold', x=0.5, y=0.98)

                    ax.axis('equal')

                    # Настраиваем отступы: оставляем больше места слева для длинных названий в легенде?
                    # Но заголовок теперь привязан к фигуре, поэтому его не обрежет.
                    fig.subplots_adjust(left=0.05, right=0.78, top=0.90, bottom=0.08)

        fig.tight_layout()

        # Встраиваем в Tkinter
        canvas = FigureCanvasTkAgg(fig, parent_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=5, pady=5)
        self._canvases.append(canvas)

    def remove_graph(self, graph_id):
        """Удаляет график по ID"""
        self.graphs = [g for g in self.graphs if g['id'] != graph_id]
        self.refresh_graphs_display()
        self.show_notification("График удален", "info")

    def clear_all_graphs(self):
        """Удаляет все графики"""
        if self.graphs:
            self.graphs = []
            self.refresh_graphs_display()
            self.show_notification("Все графики удалены", "info")

    def show_notification(self, message, type="info"):
        """Показывает временное уведомление"""
        # Цвета для разных типов уведомлений
        colors = {
            "success": "#4CAF50",
            "error": "#f44336",
            "warning": "#ff9800",
            "info": "#2196F3"
        }

        # Создаем всплывающее окно уведомления
        notification = ctk.CTkToplevel(self)
        notification.title("")
        notification.geometry("300x80")
        notification.overrideredirect(True)
        notification.configure(fg_color="white")

        # Центрируем относительно родительского окна
        x = self.winfo_x() + (self.winfo_width() // 2) - 150
        y = self.winfo_y() + (self.winfo_height() // 2) - 40
        notification.geometry(f"+{x}+{y}")

        # Фрейм с сообщением
        frame = ctk.CTkFrame(
            notification,
            fg_color=colors.get(type, "#2196F3"),
            corner_radius=10
        )
        frame.pack(fill="both", expand=True)

        label = ctk.CTkLabel(
            frame,
            text=message,
            text_color="white",
            font=ctk.CTkFont(size=12, weight="bold"),
            wraplength=280
        )
        label.pack(expand=True, padx=10, pady=10)

        # Автоматическое закрытие через 2 секунды
        notification.after(2000, notification.destroy)


    def close_window(self):
        """Закрывает окно"""
        # Закрываем все активные уведомления (чтобы их отложенные
        # after-колбэки не срабатывали после уничтожения окна)
        for notif in self.active_notifications:
            try:
                notif.destroy()
            except Exception:
                pass
        self.active_notifications.clear()

        # Освобождаем встроенные холсты matplotlib и закрываем их фигуры
        for canvas in self._canvases:
            try:
                fig = canvas.figure
                canvas.get_tk_widget().destroy()
                plt.close(fig)
            except Exception:
                pass
        self._canvases.clear()

        self.grab_release()
        self.destroy()

    def get_chart_recommendation(self, metric):
        # Правило 1: удельные веса и доли → круговая диаграмма
        if "удельный" in metric.lower() or "доля" in metric.lower():
            return "Круговая", "Для отображения удельных весов и процентных долей рекомендуется круговая диаграмма."

        # Правило 2: средние значения и показатели на 1 хозяйство → столбчатая
        if "среднее" in metric.lower() or "в среднем" in metric.lower() or "на 1 хозяйство" in metric or "средняя" in metric.lower():
            return "Столбчатая", "Для сравнения средних значений между группами удобнее всего столбчатая диаграмма."

        # Правило 3: рентабельность, прибыль, себестоимость, цена, затраты → точечная
        if any(keyword in metric.lower() for keyword in
               ["рентабельность", "прибыль", "себестоимость", "затраты"]):
            return "Точечная", "Для выявления взаимосвязи между показателями рекомендуется точечная диаграмма."

        # Правило 4: количество хозяйств → столбчатая
        if "количество хозяйств" in metric.lower():
            return "Столбчатая", "Для сравнения количества хозяйств по группам удобна столбчатая диаграмма."

        # Правило 5: поголовье, производство, надой, приплод → столбчатая
        if any(keyword in metric.lower() for keyword in ["поголовье", "производство молока", "удой", "приплод"]):
            return "Столбчатая", "Для наглядного сравнения объёмных показателей между группами рекомендуется столбчатая диаграмма."

        # Правило 6: уровень товарности → линейная
        if "товарность" in metric.lower():
            return "Линейная", "Для анализа динамики уровня товарности рекомендуется линейная диаграмма (при наличии данных по годам)."

        # Правило 7: государственная поддержка → столбчатая
        if "государственной поддержки" in metric.lower():
            return "Столбчатая", "Для сравнения объёмов государственной поддержки по группам удобна столбчатая диаграмма."

        # Правило 8: группировочный признак → столбчатая
        if "группировочного признака" in metric.lower():
            return "Столбчатая", "Для отображения распределения группировочного признака рекомендуется столбчатая диаграмма."

        return None, None

    def get_additional_metric_recommendation(self, metric):
        """
        Возвращает рекомендуемый дополнительный показатель для совместного анализа
        """
        recommendations = {
            "Производственная себестоимость 1 ц молока (руб.)":
                "Средняя цена реализации 1 ц молока (руб.)",
            "Средняя цена реализации 1 ц молока (руб.)":
                "Производственная себестоимость 1 ц молока (руб.)",
            "Удельный вес группы по поголовью молочного стада (%)":
                "Удельный вес группы по производству молока (%)",
            "Удельный вес группы по производству молока (%)":
                "Удельный вес группы по поголовью молочного стада (%)",
            "Среднегодовой удой на 1 корову (кг/гол.)":
                "Средние затраты на одну корову в год (тыс. руб.)",
            "Средние затраты на одну корову в год (тыс. руб.)":
                "Среднегодовой удой на 1 корову (кг/гол.)",
            "Валовая рентабельность реализованного молока (%)":
                "Производственная себестоимость 1 ц молока (руб.)",
            "Получено прибыли от реализации 1 ц молока (руб.)":
                "Производственная себестоимость 1 ц молока (руб.)",
            "Уровень товарности (%)":
                "Производство молока в среднем на 1 хозяйство (ц)",
            "Поголовье коров в среднем на 1 хозяйство (гол.)":
                "Производство молока в среднем на 1 хозяйство (ц)",
            "Удельный вес группы по сумме полученной государственной поддержки (%)":
                "Удельный вес группы по производству молока (%)",
        }
        return recommendations.get(metric, None)

    def get_combined_recommendation_message(self, metric):
        """
        Формирует список строк с рекомендациями для вывода в колонку
        """
        chart_type, chart_message = self.get_chart_recommendation(metric)
        additional_metric = self.get_additional_metric_recommendation(metric)

        if not chart_type and not additional_metric:
            return None

        message_lines = []

        if chart_type:
            message_lines.append(f"📊 Рекомендуемый тип диаграммы: {chart_type}")
            message_lines.append(f"   {chart_message}")

        if additional_metric:
            # Проверяем, не добавлен ли уже этот показатель
            if additional_metric not in [g['metric'] for g in self.graphs]:
                message_lines.append("")
                message_lines.append(f"🔗 Связанный показатель:")
                message_lines.append(f"   {additional_metric}")
                message_lines.append(f"   (для более глубокого анализа)")

        return message_lines if message_lines else None

    def show_slide_notification(self, message_lines):
        """
        Показывает уведомление справа, с текстом в колонку (без анимаций)
        """
        # Создаём окно уведомления
        notification = ctk.CTkToplevel(self)
        notification.title("")
        notification.overrideredirect(True)
        notification.configure(fg_color="white")
        notification.attributes('-topmost', True)

        # Получаем размеры основного окна
        main_x = self.winfo_x()
        main_y = self.winfo_y()
        main_width = self.winfo_width()

        # Настройки уведомления
        notif_width = 380
        notif_height = 100 + (len(message_lines) * 28)  # Динамическая высота

        # Позиция (справа, фиксированная)
        x = main_x + main_width - notif_width - 15
        y = main_y + 170  # Отступ сверху

        notification.geometry(f"{notif_width}x{notif_height}+{x}+{y}")

        # Основной фрейм
        main_frame = ctk.CTkFrame(
            notification,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#cccccc"
        )
        main_frame.pack(fill="both", expand=True, padx=2, pady=2)

        # Верхняя цветная полоса
        color_bar = ctk.CTkFrame(
            main_frame,
            fg_color="#4CAF50",
            height=8,
            corner_radius=0
        )
        color_bar.pack(fill="x")

        # Контейнер для содержимого
        content_frame = ctk.CTkFrame(main_frame, fg_color="white")
        content_frame.pack(fill="both", expand=True, padx=15, pady=12)

        # Иконка и заголовок в одной строке
        header_frame = ctk.CTkFrame(content_frame, fg_color="white")
        header_frame.pack(fill="x")

        icon_label = ctk.CTkLabel(
            header_frame,
            text="💡",
            font=ctk.CTkFont(size=20),
            text_color="#4CAF50"
        )
        icon_label.pack(side="left")

        title_label = ctk.CTkLabel(
            header_frame,
            text="Рекомендация",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#333333"
        )
        title_label.pack(side="left", padx=(8, 0))

        # Кнопка закрытия
        close_btn = ctk.CTkButton(
            header_frame,
            text="✕",
            width=24,
            height=24,
            fg_color="transparent",
            hover_color="#f0f0f0",
            text_color="#999999",
            font=ctk.CTkFont(size=14),
            command=notification.destroy
        )
        close_btn.pack(side="right")

        # Разделитель
        separator = ctk.CTkFrame(content_frame, fg_color="#e0e0e0", height=1)
        separator.pack(fill="x", pady=(8, 10))

        # Текст рекомендации в колонку
        text_frame = ctk.CTkFrame(content_frame, fg_color="white")
        text_frame.pack(fill="both", expand=True)

        for line in message_lines:
            if line.startswith("   "):
                label = ctk.CTkLabel(
                    text_frame,
                    text=line,
                    font=ctk.CTkFont(size=11),
                    text_color="#666666",
                    wraplength=320,
                    justify="left"
                )
            elif line == "":
                ctk.CTkFrame(text_frame, height=5, fg_color="transparent").pack()
                continue
            else:
                label = ctk.CTkLabel(
                    text_frame,
                    text=line,
                    font=ctk.CTkFont(size=12, weight="bold"),
                    text_color="#333333",
                    wraplength=320,
                    justify="left"
                )
            label.pack(anchor="w", pady=2)

        # Автоматическое закрытие через 6 секунд
        notification.after(6000, notification.destroy)

        # Сохраняем в список активных уведомлений
        self.active_notifications.append(notification)

    def on_metric_change(self, choice):
        """
        Обработчик изменения выбранного показателя — выводит рекомендацию
        """
        if not choice:
            return

        # Проверяем, не показывали ли уже рекомендацию для этого показателя
        if self.last_recommendation_metric == choice:
            return

        # Формируем сообщение с рекомендацией (список строк для колонки)
        message_lines = self.get_combined_recommendation_message(choice)

        if message_lines:
            self.show_slide_notification(message_lines)
            self.last_recommendation_metric = choice
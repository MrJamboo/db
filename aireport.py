from mistralai import Mistral
import customtkinter as ctk
import threading


class AIReport(ctk.CTkToplevel):
    def __init__(self, data):
        super().__init__()
        self.title("Анализ данных с AI")
        window_width = 600
        window_height = 70
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        center_x = int(screen_width / 2 - window_width / 2)
        center_y = int(screen_height / 2 - window_height / 2)
        self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
        self.after(100, self.focus)
        self.grab_set()

        # API ключ (в реальном приложении лучше хранить в переменных окружения)
        self.api_key = 'Eq2Spf5ZmPGtyxR3duIXqWuwGyTxuUb8' # 'H0AKlHQMWKkEnC5h0aabchSHtms3LTH6'
        self.model = "mistral-small-latest"

        self.create_widgets(data)

    def create_widgets(self, data):
        text = f"Данные для анализа:\n\n"
        for row in data:
            text += " | ".join(str(cell) for cell in row) + "\n"

        # Создаем фрейм для прогресс-бара и статуса
        self.progress_frame = ctk.CTkFrame(self)
        self.progress_frame.pack(fill="x", padx=20, pady=(0, 20))

        # Метка статуса
        self.status_label = ctk.CTkLabel(
            self.progress_frame,
            text="Начинаю анализ данных...",
            font=ctk.CTkFont(size=12)
        )
        self.status_label.pack(pady=(0, 5))

        # Прогресс-бар
        self.progressbar = ctk.CTkProgressBar(self.progress_frame)
        self.progressbar.pack(fill="x")
        self.progressbar.set(0)

        # Запускаем анализ
        self.analyze_data(text)

    def analyze_data(self, text):
        """Запускает анализ данных через AI"""

        # Запускаем прогресс-бар
        self.progressbar.start()
        self.status_label.configure(text="🔄 Анализирую данные... Это может занять некоторое время")

        # Запускаем анализ в отдельном потоке
        thread = threading.Thread(target=self._analyze_thread, args=(text,))
        thread.daemon = True
        thread.start()

    def _analyze_thread(self, text):
        """Выполняет анализ в отдельном потоке"""
        try:
            # Обновляем статус
            self.after(0, lambda: self.status_label.configure(text="📊 Подключаюсь к AI сервису..."))

            # Создаем клиент Mistral
            client = Mistral(api_key=self.api_key)

            # Обновляем статус
            self.after(0, lambda: self.status_label.configure(text="🧠 Отправляю запрос на анализ..."))

            # Отправляем запрос к AI
            chat_response = client.chat.complete(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": """Ты — опытный аналитик сельскохозяйственных данных. Изучи предоставленные статистические данные, оформленные в виде интервального ряда распределения показателей.
                        Задача:
Составить подробный аналитический отчет, который обязательно должен включать следующие разделы:
1. Общая характеристика распределения. Опиши тип распределения (симметричное, асимметричное, равномерное), его форму и основные свойства на основе предоставленных частот. Укажи, в каких границах сконцентрирована основная масса хозяйств.
2. Выявление аномалий и особенностей данных. Особое внимание удели наличию пустых или нулевых значений частот, а также резким разрывам в данных. Если в данных присутствуют группировочные признаки с разными единицами измерения (например, проценты и абсолютные значения), опиши особенности анализа для каждого случая. Сделай предположение о возможных причинах возникновения аномалий.
3. Тенденции и закономерности. Проанализируй динамику изменения частот или средних значений при переходе от одной группы к другой. Сформулируй основные тенденции, свойственные данной совокупности хозяйств в 2022 году.
4. Рекомендации по дальнейшему анализу. Предложи конкретные шаги для углубленного исследования (например, расчет статистических показателей вариации, сравнение с другими годами, анализ причин попадания хозяйств в крайние группы).
Отчет должен быть структурированным, информативным, написанным на основе сухих фактов и логических умозаключений.
При оформлении ответа не используй жирный шрифт, курсив и подчеркивания.
""",
                    },
                    {
                        "role": "user",
                        "content": text,
                    }
                ]
            )

            report = chat_response.choices[0].message.content

            # Обновляем UI в главном потоке
            self.after(0, self.show_report, report)

        except Exception as e:
            # Показываем ошибку
            self.after(0, self.show_error, str(e))
        finally:
            # Останавливаем прогресс-бар
            self.after(0, self.stop_progress)

    def show_report(self, report):
        """Показывает окно с отчетом"""
        # Останавливаем прогресс-бар если он еще работает
        self.stop_progress()

        # Скрываем текущее окно
        self.withdraw()

        self.grab_release()
        # Показываем окно с отчетом
        AIReportWindow(report)

    def show_error(self, error_message):
        """Показывает ошибку"""
        self.stop_progress()

        error_window = ctk.CTkToplevel(self)
        error_window.title("Ошибка")
        error_window.geometry("400x200")

        label = ctk.CTkLabel(
            error_window,
            text=f"❌ Произошла ошибка:\n{error_message}",
            font=ctk.CTkFont(size=12),
            wraplength=350
        )
        label.pack(expand=True, padx=20, pady=20)

        btn = ctk.CTkButton(
            error_window,
            text="OK",
            command=error_window.destroy
        )
        btn.pack(pady=10)

    def stop_progress(self):
        """Останавливает прогресс-бар и обновляет статус"""
        self.progressbar.stop()
        self.progressbar.set(1.0)  # Показываем, что завершено
        self.status_label.configure(text="✅ Анализ завершен!")


class AIReportWindow(ctk.CTkToplevel):
    def __init__(self, report_text):
        super().__init__()

        # Настройки окна
        self.title("Отчет AI")

        # Центрируем окно
        window_width = 1000
        window_height = 800
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        center_x = int(screen_width / 2 - window_width / 2)
        center_y = int(screen_height / 2 - window_height / 2)
        self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')

        # Делаем окно модальным
        self.after(100, self.focus)
        #self.grab_set()

        # Создаем интерфейс
        self.create_widgets(report_text)

        # Обработчик закрытия
        self.protocol("WM_DELETE_WINDOW", self.close_window)

    def create_widgets(self, report_text):
        """Создает элементы интерфейса"""

        # Основной контейнер с отступами
        main_container = ctk.CTkFrame(self)
        main_container.pack(fill="both", expand=True, padx=20, pady=20)

        # Заголовок
        header_frame = ctk.CTkFrame(main_container, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 20))

        title_label = ctk.CTkLabel(
            header_frame,
            text="📊 Отчет по анализу данных",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title_label.pack(side="left")

        # Кнопки управления
        buttons_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        buttons_frame.pack(side="right")

        # Кнопка копирования
        copy_btn = ctk.CTkButton(
            buttons_frame,
            text="📋 Копировать",
            width=100,
            command=lambda: self.copy_to_clipboard(report_text),
        )
        copy_btn.pack(side="left", padx=5)

        # Кнопка сохранения
        save_btn = ctk.CTkButton(
            buttons_frame,
            text="💾 Сохранить",
            width=100,
            command=self.save_report,
        )
        save_btn.pack(side="left", padx=5)

        # Область отчета
        self.report_textbox = ctk.CTkTextbox(
            main_container,
            wrap="word",
            font=ctk.CTkFont(size=12),
            activate_scrollbars=True
        )
        self.report_textbox.pack(fill="both", expand=True, pady=(0, 20))

        # Вставляем текст отчета
        self.report_textbox.insert("1.0", report_text)
        self.report_textbox.configure(state="disabled")  # Делаем текст только для чтения

        # Нижняя панель с кнопкой закрытия
        bottom_frame = ctk.CTkFrame(main_container, fg_color="transparent")
        bottom_frame.pack(fill="x")

        close_btn = ctk.CTkButton(
            bottom_frame,
            text="Закрыть",
            width=150,
            height=40,
            command=self.close_window,
        )
        close_btn.pack(side="right")

    def copy_to_clipboard(self, text):
        """Копирует текст в буфер обмена"""
        self.clipboard_clear()
        self.clipboard_append(text)
        self.show_notification("✅ Текст скопирован в буфер обмена!")

    def save_report(self):
        """Сохраняет отчет в файл"""
        from tkinter import filedialog
        import datetime

        # Генерируем имя файла с датой
        filename = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            initialfile=f"ai_report_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        )

        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(self.report_textbox.get("1.0", "end-1c"))
                self.show_notification(f"✅ Отчет сохранен в {filename}")
            except Exception as e:
                self.show_notification(f"❌ Ошибка при сохранении: {e}")

    def show_notification(self, message):
        """Показывает временное уведомление"""
        # Создаем всплывающее окно уведомления
        notification = ctk.CTkToplevel(self)
        notification.title("")
        notification.geometry("300x80")
        notification.overrideredirect(True)  # Убираем рамку окна

        # Центрируем относительно родительского окна
        x = self.winfo_x() + (self.winfo_width() // 2) - 150
        y = self.winfo_y() + (self.winfo_height() // 2) - 40
        notification.geometry(f"+{x}+{y}")

        # Фрейм с сообщением
        frame = ctk.CTkFrame(
            notification,
            fg_color="#28a745",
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
        self.grab_release()
        self.destroy()
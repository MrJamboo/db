from tkinter import filedialog

from openpyxl import Workbook, load_workbook
import os
import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
import sqlite3


from config import *
from statistics import mean
from PIL import Image
import analytic
import math
from graph import *
import dashboard
import correlation

ctk.set_appearance_mode("light")  # Modes: "System" (standard), "Dark", "Light"
ctk.set_default_color_theme("blue")  # Themes: "blue" (standard), "green", "dark-blue"


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("База данных")
        window_width = 1250
        window_height = 573
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        center_x = int(screen_width / 2 - window_width / 2)
        center_y = int(screen_height / 2 - window_height / 2)
        self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
        self.resizable(False, False)
        self.bg_image = ctk.CTkImage(light_image=Image.open('background_image.png'), size=(550, 400))
        self.db = db
        self.row = None
        self.init_main()

    def init_main(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.toolbar = ctk.CTkFrame(self, width=50, height=50, corner_radius=0)
        self.toolbar.grid(row=0, column=0, columnspan=5, sticky='ew')
        self.toolbar.grid_columnconfigure(0, weight=1)

        self.segments_btn = ctk.CTkSegmentedButton(self.toolbar, corner_radius=5, width=0, height=50)
        self.segments_btn.grid(row=0, column=0, padx=(20, 20), pady=(10, 10), sticky="ew")
        self.segments_btn.configure(values=['Таблицы', 'Отчеты', 'О программе'],
                                    font=('Arial', 17),
                                    text_color='black', unselected_color='#ebebeb', fg_color='#dbdbdb', corner_radius=7,
                                    command=self.show_interface)

        self.segments_btn.set('Таблицы')

        self.make_table_interface()

    def show_interface(self, value):
        if value == 'Таблицы':
            self.page.grid_remove()
            self.make_table_interface()
        elif value == 'Отчеты':
            self.page.grid_remove()
            self.make_report_interface()
        elif value == 'О программе':
            self.page.grid_remove()
            self.make_about_interface()

    def sort_tree_column(self, column, reverse):
        items = self.tree.get_children('')
        data = []

        for child in items:
            if self.tree.set(child, column).isdigit():
                data.append((int(self.tree.set(child, column)), child))
                continue
            else:
                if '.' in self.tree.set(child, column):
                    ind = self.tree.set(child, column).index('.')
                    if self.tree.set(child, column)[ind + 1].isdigit() \
                            and self.tree.set(child, column)[ind - 1].isdigit():
                        data.append((float(self.tree.set(child, column)), child))
                        continue
                    else:
                        data.append((self.tree.set(child, column), child))
                        continue
                else:
                    data.append((self.tree.set(child, column), child))
                    continue

        data.sort(reverse=reverse)

        flag = True
        for index, (_, child) in enumerate(data):
            if flag:
                self.tree.move(child, '', index)
                self.tree.item(child, tags='table')
                flag = False
            else:
                self.tree.move(child, '', index)
                self.tree.item(child, tags=('table1',))
                flag = True

        self.tree.heading(column, command=lambda c=column: self.sort_tree_column(c, not reverse))

    def make_table_interface(self):
        self.flag = True
        self.tree = None
        self.table = None
        self.item = None
        self.last_choice = None
        self.table_row_values = None

        self.page = ctk.CTkFrame(self, fg_color='#ebebeb')  # ebebeb
        self.page.grid(row=1, column=0, rowspan=11, columnspan=5, padx=30, pady=30, sticky='nsew')
        self.open_bg_logo()

        self.window_1 = ctk.CTkFrame(self.page, width=300, height=300)
        self.window_1.grid(row=0, column=0, rowspan=8, columnspan=2, sticky='nsew')
        self.page.grid_rowconfigure(0, weight=1)

        self.logo1 = ctk.CTkLabel(self.window_1, text='Выберите таблицу', anchor=tk.CENTER,
                                  width=320, font=('Arial', 15))
        self.logo1.grid(row=0, column=0, columnspan=2, padx=(0, 0), pady=(15, 8))

        self.optionmenu1 = ctk.CTkOptionMenu(self.window_1, width=210, dynamic_resizing=False,
                                             values=VALUES_CB + VALUES_CB_CALCULATE, command=self.make_widgets)
        self.optionmenu1.grid(row=1, column=0, columnspan=2, padx=(15, 0), pady=0, sticky='w')

        self.checkbox = ctk.CTkCheckBox(self.window_1, text='Открыть в отдельном окне',
                                        command=self.is_checkbox_selected)
        self.checkbox.grid(row=2, column=0, columnspan=2, padx=(15, 0), pady=(10, 0), sticky='w')
        self.is_checkbox_selected()

        self.show_btn = ctk.CTkButton(self.window_1, text='Показать таблицу', anchor=tk.W, command=self.open_table)
        self.show_btn.grid(row=3, column=0, padx=(15, 0), pady=(10, 0), sticky='w')

        self.close_btn = ctk.CTkButton(self.window_1, text='Закрыть таблицу', anchor=tk.W, command=self.close_table,
                                       state=tk.DISABLED)
        self.close_btn.grid(row=3, column=1, padx=(0, 15), pady=(10, 0), sticky='e')

        self.add_btn = ctk.CTkButton(self.window_1, text='Добавить', anchor=tk.W, command=self.open_add_data)
        self.add_btn.grid(row=4, column=0, padx=(15, 0), pady=(30, 0), sticky='w')

        self.edit_btn = ctk.CTkButton(self.window_1, text='Редактировать', anchor=tk.W, command=self.open_edit_data,
                                      state=tk.DISABLED)
        self.edit_btn.grid(row=4, column=1, padx=(0, 15), pady=(30, 0), sticky='e')

        self.delete_btn = ctk.CTkButton(self.window_1, text='Удалить', anchor=tk.W, command=self.open_delete_data,
                                        state=tk.DISABLED)
        self.delete_btn.grid(row=5, column=0, padx=(15, 0), pady=(10, 0), sticky='w')

        # self.find_btn = ctk.CTkButton(self.window_1, text='Поиск данных', anchor=tk.W)
        # self.find_btn.grid(row=6, column=0, padx=(15, 0), pady=(30, 0), sticky='w')
        #
        # self.import_btn = ctk.CTkButton(self.window_1, text='Импорт', anchor=tk.W)
        # self.import_btn.grid(row=7, column=0, padx=(15, 0), pady=(30, 0), sticky='w')
        self.export_btn = ctk.CTkButton(self.window_1, text='Экспорт', anchor=tk.W, state=tk.DISABLED,
                                        command=lambda: self.export_to_excel(self.table.split('\n'), self.tree))
        self.export_btn.grid(row=7, column=0, padx=(15, 0), pady=(30, 0), sticky='w')
        self.export_selected_btn = ctk.CTkButton(self.window_1, text='Экспорт выбранного', anchor=tk.W,
                                                 state=tk.DISABLED,
                                                 command=lambda: self.export_to_excel(self.table.split('\n'), self.tree,
                                                                                      selection=self.tree.selection()))
        self.export_selected_btn.grid(row=7, column=1, padx=(0, 15), pady=(30, 0), sticky='e')

        self.import_btn = ctk.CTkButton(self.window_1, text='Импорт данных', anchor=tk.W, command=self.open_import_data)
        self.import_btn.grid(row=8, column=0, padx=(15, 0), pady=(30, 0), sticky='w')

    def delete_data(self):
        pass

    def is_checkbox_selected(self):
        self.selected = self.checkbox.get()

    def make_widgets(self, table):
        if not self.flag:
            try:
                self.window_2.grid_remove()
            except AttributeError:
                pass
            self.combobox_years.grid_remove()
            self.flag = True
        if table in VALUES_CB[3] or table in VALUES_CB_CALCULATE:
            self.combobox_years = ctk.CTkComboBox(self.window_1, width=70, values=AVAILABLE_YEARS, state='readonly')
            self.combobox_years.grid(row=1, column=1, padx=(0, 15), pady=(0, 0), sticky='e')
            self.combobox_years.set(AVAILABLE_YEARS[0])
            self.checkbox.configure(state=tk.NORMAL)
            if self.bg is None and self.tree is None:
                self.open_bg_logo()
            if not self.selected:
                self.checkbox.deselect()
            self.flag = False
        elif table in VALUES_CB[4]:
            try:
                self.bg.destroy()
                self.bg = None
            except AttributeError:
                pass
            self.combobox_years = ctk.CTkComboBox(self.window_1, width=70, values=AVAILABLE_YEARS, state='readonly')
            self.combobox_years.grid(row=1, column=1, padx=(0, 15), pady=(0, 0), sticky='e')
            self.combobox_years.set(AVAILABLE_YEARS[0])

            self.checkbox.configure(state=tk.DISABLED)
            self.checkbox.select()
            self.window_2 = ctk.CTkFrame(self.page, width=300, height=300)
            self.window_2.grid(row=0, column=2, rowspan=7, padx=(10, 0), pady=0, sticky='nsew')
            self.db.c.execute(f'''PRAGMA table_info({CONSTANTS[table]})''')
            column_names = [i[1] for i in self.db.c.fetchall()]
            self.checkbox1 = ctk.CTkCheckBox(self.window_2, width=285, text=CONSTANTS[column_names[1]],
                                             onvalue=CONSTANTS[column_names[1]], offvalue=0)
            self.checkbox1.grid(row=1, column=0, padx=(15, 0), pady=(15, 0), sticky='w')
            self.checkbox2 = ctk.CTkCheckBox(self.window_2, width=285, text=CONSTANTS[column_names[2]],
                                             onvalue=CONSTANTS[column_names[2]], offvalue=0)
            self.checkbox2.grid(row=2, column=0, padx=(15, 15), pady=(15, 0), sticky='w')
            self.checkbox3 = ctk.CTkCheckBox(self.window_2, width=285, text=CONSTANTS[column_names[3]],
                                             onvalue=CONSTANTS[column_names[3]], offvalue=0)
            self.checkbox3.grid(row=3, column=0, padx=(15, 0), pady=(15, 0), sticky='w')
            self.checkbox4 = ctk.CTkCheckBox(self.window_2, width=285, text=CONSTANTS[column_names[4]],
                                             onvalue=CONSTANTS[column_names[4]], offvalue=0)
            self.checkbox4.grid(row=4, column=0, padx=(15, 0), pady=(15, 0), sticky='w')
            self.checkbox5 = ctk.CTkCheckBox(self.window_2, width=285, text=CONSTANTS[column_names[5]],
                                             onvalue=CONSTANTS[column_names[5]], offvalue=0)
            self.checkbox5.grid(row=5, column=0, padx=(15, 0), pady=(15, 0), sticky='w')
            self.checkbox6 = ctk.CTkCheckBox(self.window_2, width=285, text=CONSTANTS[column_names[6]],
                                             onvalue=CONSTANTS[column_names[6]], offvalue=0)
            self.checkbox6.grid(row=6, column=0, padx=(15, 0), pady=(15, 15), sticky='w')
            self.checkbox1.select()
            self.checkbox2.select()
            self.checkbox3.select()
            self.checkbox4.select()
            self.checkbox5.select()
            self.checkbox6.select()

            self.flag = False
        elif table in VALUES_CB[5]:
            try:
                self.bg.destroy()
                self.bg = None
            except AttributeError:
                pass
            self.combobox_years = ctk.CTkComboBox(self.window_1, width=70, values=AVAILABLE_YEARS, state='readonly')
            self.combobox_years.grid(row=1, column=1, padx=(0, 15), pady=(0, 0), sticky='e')
            self.combobox_years.set(AVAILABLE_YEARS[0])

            self.checkbox.configure(state=tk.DISABLED)
            self.checkbox.select()
            self.window_2 = ctk.CTkFrame(self.page, width=300, height=300)
            self.window_2.grid(row=0, column=2, rowspan=6, padx=(10, 0), pady=0, sticky='nsew')
            self.db.c.execute(f'''PRAGMA table_info({CONSTANTS[table]})''')
            column_names = [i[1] for i in self.db.c.fetchall()]
            self.checkbox1 = ctk.CTkCheckBox(self.window_2, width=285, text=CONSTANTS[column_names[1]],
                                             onvalue=CONSTANTS[column_names[1]], offvalue=0)
            self.checkbox1.grid(row=1, column=0, padx=(15, 0), pady=(15, 0), sticky='w')
            self.checkbox2 = ctk.CTkCheckBox(self.window_2, width=285, text=CONSTANTS[column_names[2]],
                                             onvalue=CONSTANTS[column_names[2]], offvalue=0)
            self.checkbox2.grid(row=2, column=0, padx=(15, 15), pady=(15, 0), sticky='w')
            self.checkbox3 = ctk.CTkCheckBox(self.window_2, width=285, text=CONSTANTS[column_names[3]],
                                             onvalue=CONSTANTS[column_names[3]], offvalue=0)
            self.checkbox3.grid(row=3, column=0, padx=(15, 0), pady=(15, 0), sticky='w')
            self.checkbox1.select()
            self.checkbox2.select()
            self.checkbox3.select()

            self.flag = False
        else:
            try:
                self.combobox_years.destroy()
            except AttributeError:
                pass
            self.checkbox.configure(state=tk.NORMAL)
            if not self.selected:
                self.checkbox.deselect()
            if self.bg is None and self.tree is None:
                self.open_bg_logo()

    def get_checkbox_values(self, table):
        if table in VALUES_CB[4]:
            column_names = ['god', CONSTANTS[self.checkbox1.get()], CONSTANTS[self.checkbox2.get()],
                            CONSTANTS[self.checkbox3.get()], CONSTANTS[self.checkbox4.get()],
                            CONSTANTS[self.checkbox5.get()], CONSTANTS[self.checkbox6.get()], 'id_organization']
            counter = column_names.count(0)
            for i in range(counter):
                idx = column_names.index(0)
                del column_names[idx]
            return column_names
        elif table in VALUES_CB[5]:
            column_names = ['god', CONSTANTS[self.checkbox1.get()], CONSTANTS[self.checkbox2.get()],
                            CONSTANTS[self.checkbox3.get()], 'id_organization']
            counter = column_names.count(0)
            for i in range(counter):
                idx = column_names.index(0)
                del column_names[idx]
            return column_names
        else:
            return None

    def make_tree(self, column_names):  # создание таблицы с заголовками
        if self.segments_btn.get() == 'Таблицы':
            self.close_btn.configure(state=tk.NORMAL)
            if self.tree is not None:
                self.tree.grid_remove()
        self.tree = ttk.Treeview(self.page, columns=column_names,
                                 height=60, show='headings')
        self.tree.tag_configure('table', background="#ededed")
        self.tree.tag_configure('table1', background="white")

        for i in range(len(column_names)):
            if column_names[i] in 'idgod':
                self.tree.heading(column_names[i], text=CONSTANTS[column_names[i]],
                                  command=lambda c=column_names[i]: self.sort_tree_column(c, False))
                self.tree.column(column_names[i], width=40, anchor=tk.W, stretch=tk.NO)
                continue
            self.tree.heading(column_names[i], text=CONSTANTS[column_names[i]],
                              command=lambda c=column_names[i]: self.sort_tree_column(c, False))
            self.tree.column(column_names[i], width=200, anchor=tk.CENTER, stretch=tk.NO)

        self.ysb = ttk.Scrollbar(self.page, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.ysb.set)
        self.tree.grid(row=0, column=3, padx=(10, 0), sticky='nsew')
        self.ysb.grid(row=0, column=4, sticky=tk.N + tk.S)

        self.tree.bind('<<TreeviewSelect>>', self.on_treeview_select)

    def on_treeview_select(self, event):
        self.item = self.tree.focus()
        self.last_choice = self.table
        self.table_row_values = self.tree.item(self.item, 'values')
        self.export_selected_btn.configure(state=tk.NORMAL)
        if self.segments_btn.get() == 'Таблицы':
            if self.last_choice not in VALUES_CB_CALCULATE:
                self.delete_btn.configure(state=tk.NORMAL)
                self.edit_btn.configure(state=tk.NORMAL)
            else:
                self.delete_btn.configure(state=tk.DISABLED)
                self.edit_btn.configure(state=tk.DISABLED)

    def change_foreign_key(self, lst, table):  # замена внешних ключей
        if table != 'Субъекты':
            if CONSTANTS[table] in 'cowmilk':
                name = TABLES[-1]
            else:
                id_name = TABLES.index(CONSTANTS[table]) - 1
                name = TABLES[id_name]
            for i in range(len(lst)):
                lst[i] = list(lst[i])
                self.db.c.execute(
                    f'''SELECT DISTINCT {name}.nazvanie FROM {name} 
                    JOIN {CONSTANTS[table]} ON {name}.id = {lst[i][-1]}''')
                lst[i][-1] = self.db.c.fetchall()[0][0]
        return lst

    def make_calculations(self, column_name, god=2022):
        if self.segments_btn.get() == 'Таблицы':
            self.edit_btn.configure(state=tk.DISABLED)
            self.delete_btn.configure(state=tk.DISABLED)
            self.table = column_name
        if column_name in VALUES_CB_CALCULATE[0]:
            table = 'milk'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godproizvedeno_molokaid_organization':
                    column_names.append(_column_names[i])

            data_milk = self.get_values(column_names, table, god)

            table = 'cow'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godsrednegodovoe_pogolovieid_organization':
                    column_names.append(_column_names[i])

            data_cow = self.get_values(column_names, table, god)

            result = []
            for i in range(len(data_milk)):
                try:
                    calc = round(data_milk[i][1] * 100 / data_cow[i][1], 2)
                    result.append((data_milk[i][0], calc, data_milk[i][2]))
                except ZeroDivisionError:
                    result.append((data_milk[i][0], 0, data_milk[i][2]))
                else:
                    pass

            column_names[1] = column_name

            row = self.change_foreign_key(result, table)
            return column_names, row

        elif column_name in VALUES_CB_CALCULATE[1]:
            table = 'cow'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godpriplodid_organization':
                    column_names.append(_column_names[i])

            data_cow = self.get_values(column_names, table, god)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godsrednegodovoe_pogolovieid_organization':
                    column_names.append(_column_names[i])

            data_cow2 = self.get_values(column_names, table, god)

            result = []
            for i in range(len(data_cow)):
                try:
                    calc = round(data_cow[i][1] / data_cow2[i][1] * 100, 2)
                    result.append((data_cow[i][0], calc, data_cow[i][2]))
                except ZeroDivisionError:
                    result.append((data_cow[i][0], 0, data_cow[i][2]))
                else:
                    pass

            column_names[1] = column_name

            row = self.change_foreign_key(result, table)
            return column_names, row

        elif column_name in VALUES_CB_CALCULATE[2]:
            table = 'cow'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godzatrati_na_molochnoe_stadoid_organization':
                    column_names.append(_column_names[i])

            data_milk = self.get_values(column_names, table, god)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godsrednegodovoe_pogolovieid_organization':
                    column_names.append(_column_names[i])

            data_cow2 = self.get_values(column_names, table, god)

            result = []
            for i in range(len(data_milk)):
                try:
                    calc = round(data_milk[i][1] / data_cow2[i][1], 2)
                    result.append((data_milk[i][0], calc, data_milk[i][2]))
                except ZeroDivisionError:
                    result.append((data_milk[i][0], 0, data_milk[i][2]))
                else:
                    pass

            column_names[1] = column_name

            row = self.change_foreign_key(result, table)
            return column_names, row

        elif column_name in VALUES_CB_CALCULATE[3]:
            table = 'milk'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godpolnaya_sebestoimost_realizovanogo_molokaid_organization':
                    column_names.append(_column_names[i])

            data_milk = self.get_values(column_names, table, god)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godvirychka_ot_realizacii_molokaid_organization':
                    column_names.append(_column_names[i])

            data_milk2 = self.get_values(column_names, table, god)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godrealizovano_molokaid_organization':
                    column_names.append(_column_names[i])

            data_milk3 = self.get_values(column_names, table, god)

            result = []
            for i in range(len(data_milk)):
                try:
                    calc = round(
                        (data_milk2[i][1] / data_milk3[i][1] * 1000) - (data_milk[i][1] / data_milk3[i][1] * 1000), 2)
                    result.append((data_milk[i][0], calc, data_milk[i][2]))
                except ZeroDivisionError:
                    result.append((data_milk[i][0], 0, data_milk[i][2]))
                else:
                    pass

            column_names[1] = column_name

            row = self.change_foreign_key(result, table)
            return column_names, row

        elif column_name in VALUES_CB_CALCULATE[4]:
            table = 'milk'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godrealizovano_molokaid_organization':
                    column_names.append(_column_names[i])

            data_milk = self.get_values(column_names, table, god)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godproizvedeno_molokaid_organization':
                    column_names.append(_column_names[i])

            data_milk2 = self.get_values(column_names, table, god)

            result = []
            for i in range(len(data_milk)):
                try:
                    calc = round(data_milk[i][1] / data_milk2[i][1] * 100, 2)
                    result.append((data_milk[i][0], calc, data_milk[i][2]))
                except ZeroDivisionError:
                    result.append((data_milk[i][0], 0, data_milk[i][2]))
                else:
                    pass

            column_names[1] = column_name

            row = self.change_foreign_key(result, table)
            return column_names, row

        elif column_name in VALUES_CB_CALCULATE[5]:
            table = 'cow'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godsrednegodovoe_pogolovieid_organization':
                    column_names.append(_column_names[i])

            data_cow = self.get_values(column_names, table, god)

            indexes_of_organization = tuple([i[-1] for i in data_cow])
            if len(indexes_of_organization) == 1:
                indexes_of_organization = f'({indexes_of_organization[0]})'

            table = 'organization'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'idploshad_selskoxozyastvennih_ugodiynazvanie':
                    column_names.append(_column_names[i])

            data_org = self.get_values(column_names, table, god, indexes=indexes_of_organization)

            result = []
            for i in range(len(data_cow)):
                try:
                    calc = round(data_cow[i][1] / data_org[i][2] * 100, 1)
                    result.append((data_cow[i][0], calc, data_org[i][1]))
                except ZeroDivisionError:
                    result.append((data_cow[i][0], 0, data_org[i][1]))
                else:
                    pass

            del column_names[0]
            column_names[1] = column_name
            column_names[2] = 'nazvanie'

            return column_names, result

        elif column_name in VALUES_CB_CALCULATE[6]:
            table = 'milk'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godproizvodstvennaya_sebestoimost_molokaid_organization':
                    column_names.append(_column_names[i])

            data_milk = self.get_values(column_names, table, god)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godproizvedeno_molokaid_organization':
                    column_names.append(_column_names[i])

            data_milk2 = self.get_values(column_names, table, god)

            result = []
            for i in range(len(data_milk)):
                try:
                    calc = round(data_milk[i][1] / data_milk2[i][1] * 1000, 2)
                    result.append((data_milk[i][0], calc, data_milk[i][2]))
                except ZeroDivisionError:
                    result.append((data_milk[i][0], 0, data_milk[i][2]))
                else:
                    pass

            column_names[1] = column_name

            row = self.change_foreign_key(result, table)
            return column_names, row

        elif column_name in VALUES_CB_CALCULATE[7]:
            table = 'milk'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godvirychka_ot_realizacii_molokaid_organization':
                    column_names.append(_column_names[i])

            data_milk = self.get_values(column_names, table, god)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godpolnaya_sebestoimost_realizovanogo_molokaid_organization':
                    column_names.append(_column_names[i])

            data_milk2 = self.get_values(column_names, table, god)

            result = []
            for i in range(len(data_milk)):
                try:
                    calc = round((data_milk[i][1] - data_milk2[i][1]) / data_milk2[i][1] * 100, 2)
                    result.append((data_milk[i][0], calc, data_milk[i][2]))
                except ZeroDivisionError:
                    result.append((data_milk[i][0], 0, data_milk[i][2]))
                else:
                    pass

            column_names[1] = column_name

            row = self.change_foreign_key(result, table)
            return column_names, row

        elif column_name in VALUES_CB_CALCULATE[8]:
            table = 'milk'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godvirychka_ot_realizacii_molokaid_organization':
                    column_names.append(_column_names[i])

            data_milk = self.get_values(column_names, table, god)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godrealizovano_molokaid_organization':
                    column_names.append(_column_names[i])

            data_milk2 = self.get_values(column_names, table, god)

            result = []
            for i in range(len(data_milk)):
                try:
                    calc = round(data_milk[i][1] / data_milk2[i][1] * 1000, 1)
                    result.append((data_milk[i][0], calc, data_milk[i][2]))
                except ZeroDivisionError:
                    result.append((data_milk[i][0], 0, data_milk[i][2]))
                else:
                    pass

            column_names[1] = column_name

            row = self.change_foreign_key(result, table)
            return column_names, row

    def get_values(self, column_names, table, god=2022, indexes=None):
        if indexes is not None:
            self.db.c.execute(f'''SELECT {table}.{column_names[0]}, {table}.{column_names[2]},
                                                  {table}.{column_names[3]} FROM {table} 
                                                  WHERE id IN {indexes} AND god = {god}
                                                  ORDER BY {column_names[0]}''')
            return self.db.c.fetchall()
        if 'god' in column_names:
            self.db.c.execute(f'''SELECT {table}.{column_names[0]}, {table}.{column_names[1]},
                                      {table}.{column_names[2]} FROM {table} WHERE god = {god} 
                                      ORDER BY {column_names[-1]}''')
            return self.db.c.fetchall()
        self.db.c.execute(f'''SELECT {table}.{column_names[0]}, {table}.{column_names[1]},
                          {table}.{column_names[2]} FROM {table} ORDER BY {column_names[-1]}''')
        return self.db.c.fetchall()

    def show_table(self, values):  # заполнение и вывод значений столбцов на экран
        flag = True
        for r in values:
            if flag:
                self.tree.insert('', tk.END, values=r, tags='table')
                flag = False
            else:
                self.tree.insert('', tk.END, values=r)
                flag = True

    def close_table(self):  # для таблицы внутри главного окна
        self.close_btn.configure(state=tk.DISABLED)
        self.edit_btn.configure(state=tk.DISABLED)
        self.delete_btn.configure(state=tk.DISABLED)
        self.export_btn.configure(state=tk.DISABLED)
        self.export_selected_btn.configure(state=tk.DISABLED)
        self.tree.grid_remove()
        self.tree = None
        self.ysb.grid_remove()
        if self.flag:
            self.open_bg_logo()

    def open_table(self):
        self.export_selected_btn.configure(state=tk.DISABLED)
        table = self.optionmenu1.get()
        values = self.get_checkbox_values(table)
        if values is None:
            if not self.checkbox.get():
                try:
                    self.bg.destroy()
                except AttributeError:
                    pass
                self.flag = True
                self.export_btn.configure(state=tk.NORMAL)
                if table in VALUES_CB:
                    if self.tree is not None:
                        self.tree.grid_remove()
                        self.ysb.grid_remove()
                    self.table = table
                    self.last_choice = None
                    self.table_row_values = None
                    self.edit_btn.configure(state=tk.DISABLED)
                    self.delete_btn.configure(state=tk.DISABLED)
                    self.db.c.execute(f'''PRAGMA table_info({CONSTANTS[table]})''')
                    column_names = tuple([i[1] for i in self.db.c.fetchall()])
                    self.make_tree(column_names)
                    if table in VALUES_CB[0] or table in VALUES_CB[1] or table in VALUES_CB[2]:
                        self.db.c.execute(f'''SELECT * FROM {CONSTANTS[table]}''')
                    else:
                        self.db.c.execute(f'''SELECT * FROM {CONSTANTS[table]} WHERE god={self.combobox_years.get()}''')
                    row = self.change_foreign_key(self.db.c.fetchall(), table)
                    self.show_table(row)
                else:
                    if self.tree is not None:
                        self.tree.grid_remove()
                        self.ysb.grid_remove()
                    if self.segments_btn.get() == 'Таблицы':
                        self.edit_btn.configure(state=tk.DISABLED)
                        self.delete_btn.configure(state=tk.DISABLED)
                    calc_data = self.make_calculations(table, god=int(self.combobox_years.get()))
                    self.make_tree(calc_data[0])
                    self.show_table(calc_data[1])
            else:
                if table not in OPENED_TOPLEVEL_WINDOW:  # проверка, открыто ли окно, если нет, то открываем
                    self.toplevel_window = Table(table)
                    OPENED_TOPLEVEL_WINDOW[table] = self.toplevel_window  # заносим новое окно в словарь
                else:
                    self.toplevel_window = OPENED_TOPLEVEL_WINDOW[table]  # если окно существует, фокусируемся на него
                    self.toplevel_window.focus()
        else:
            if table not in OPENED_TOPLEVEL_WINDOW:  # проверка, открыто ли окно, если нет, то открываем
                self.toplevel_window = Table(table, values)
                OPENED_TOPLEVEL_WINDOW[table] = self.toplevel_window  # заносим новое окно в словарь
            else:
                self.toplevel_window = OPENED_TOPLEVEL_WINDOW[table]  # если окно существует, фокусируемся на него
                self.toplevel_window.focus()

    def open_add_data(self):
        if 'Добавить' not in OPENED_TOPLEVEL_WINDOW:  # проверка, открыто ли окно, если нет, то открываем
            self.toplevel_window = AddData()
            OPENED_TOPLEVEL_WINDOW['Добавить'] = self.toplevel_window  # заносим новое окно в словарь
        else:
            self.toplevel_window = OPENED_TOPLEVEL_WINDOW['Добавить']  # если окно существует, фокусируемся на него
            self.toplevel_window.focus()

    def open_import_data(self):
        if 'Импорт' not in OPENED_TOPLEVEL_WINDOW:  # проверка, открыто ли окно, если нет, то открываем
            self.toplevel_window = ImportData()
            OPENED_TOPLEVEL_WINDOW['Импорт'] = self.toplevel_window  # заносим новое окно в словарь
        else:
            self.toplevel_window = OPENED_TOPLEVEL_WINDOW['Импорт']  # если окно существует, фокусируемся на него
            self.toplevel_window.focus()

    def open_edit_data(self):
        if 'Редактировать' not in OPENED_TOPLEVEL_WINDOW:  # проверка, открыто ли окно, если нет, то открываем
            self.toplevel_window = EditData(self.last_choice, self.table_row_values)
            OPENED_TOPLEVEL_WINDOW['Редактировать'] = self.toplevel_window  # заносим новое окно в словарь
        else:
            self.toplevel_window = OPENED_TOPLEVEL_WINDOW['Редактировать']  # если окно существует, фокусируемся на него
            self.toplevel_window.focus()

    def open_delete_data(self):
        DeleteData(self.last_choice, self.table_row_values)

    def make_report_interface(self):
        self.page = ctk.CTkFrame(self, fg_color='#ebebeb')
        self.page.grid(row=1, column=0, rowspan=6, columnspan=6, padx=30, pady=30, sticky='nsew')
        self.open_bg_logo()

        self.tabview = ctk.CTkTabview(self.page, width=450)
        self.tabview.grid(row=0, column=0, rowspan=6, columnspan=2, sticky='nsew')
        self.tabview.add('Запросы')
        self.tabview.add('Группировки')
        self.tabview.add('Корр-рег анализ')
        self.page.grid_rowconfigure(0, weight=1)

        self.logo1 = ctk.CTkLabel(self.tabview.tab("Запросы"), text='Выберите запрос', anchor=tk.CENTER,
                                  width=320, font=('Arial', 15))
        self.logo1.grid(row=0, column=0, columnspan=1, padx=(0, 0), pady=(5, 10))

        self.btn1 = ctk.CTkButton(self.tabview.tab("Запросы"),
                                  text='Количество сельскохозяйственных организаций региона,\n'
                                       'имеющих среднегодовой удой >/< n уровня', font=('Arial', 14),
                                  command=lambda: InputValue().init_entry1())
        self.btn1.grid(row=1, column=0, padx=15, ipadx=7, ipady=7)

        self.btn2 = ctk.CTkButton(self.tabview.tab("Запросы"),
                                  text='Количество сельскохозяйственных организаций региона,\n'
                                       'в которых поголовье молочного стада >/< n гол. \n'
                                       'на 100 га сельскохозяйственных угодий', font=('Arial', 14),
                                  command=lambda: InputValue().init_entry2())
        self.btn2.grid(row=2, column=0, padx=15, pady=(10, 0), ipadx=7, ipady=7)

        self.btn3 = ctk.CTkButton(self.tabview.tab("Запросы"),
                                  text='Значение производственной себестоимости 1 ц молока  \n'
                                       'при среднегодовых удоях >/< n кг/ гол.', font=('Arial', 14),
                                  command=lambda: InputValue().init_entry3())
        self.btn3.grid(row=3, column=0, padx=15, pady=(10, 0), ipadx=7, ipady=7)

        self.btn4 = ctk.CTkButton(self.tabview.tab("Запросы"),
                                  text='Значение среднегодового удоя в хозяйствах с поголовьем\n'
                                       '>/< n гол. на 100 га сельскохозяйственных угодий', font=('Arial', 14),
                                  command=lambda: InputValue().init_entry4())
        self.btn4.grid(row=4, column=0, padx=15, pady=(10, 0), ipadx=4, ipady=7)

        self.btn5 = ctk.CTkButton(self.tabview.tab("Запросы"), text='Доля прибыльных/убыточных сельскохозяйственных\n'
                                                                    'организаций в регионе, производящих молоко',
                                  font=('Arial', 14),
                                  command=lambda: InputValue().init_entry5())
        self.btn5.grid(row=5, column=0, padx=15, pady=(10, 0), ipadx=7, ipady=7, sticky='ew')

        self.logo2 = ctk.CTkLabel(self.tabview.tab("Группировки"), text='Выберите группировку', anchor=tk.CENTER,
                                  width=320, font=('Arial', 15))
        self.logo2.grid(row=0, column=0, columnspan=1, padx=(0, 0), pady=(5, 10), sticky='nsew')

        self.btn6 = ctk.CTkButton(self.tabview.tab("Группировки"), width=393,
                                  text='Группы хозяйств по поголовью молочного стада '
                                       'на \n100 га с.-х. угодий, гол.', font=('Arial', 14),
                                  command=lambda: Grouping().init_main(0))
        self.btn6.grid(row=1, column=0, padx=15, ipadx=7, ipady=7)

        self.btn7 = ctk.CTkButton(self.tabview.tab("Группировки"), width=393,
                                  text='Группы хозяйств по уровню продуктивности, кг/гол.', font=('Arial', 14),
                                  command=lambda: Grouping().init_main(1))
        self.btn7.grid(row=2, column=0, padx=15, pady=(10, 0), ipadx=7, ipady=7)

        self.btn8 = ctk.CTkButton(self.tabview.tab("Группировки"), width=393,
                                  text='Создать дашборд', font=('Arial', 14),
                                  fg_color='#4CAF50', hover_color='#45a049',
                                  command=lambda: dashboard.DashboardWindow(AVAILABLE_YEARS))
        self.btn8.grid(row=3, column=0, padx=15, pady=(10, 0), ipadx=7, ipady=7)

        self.btn8 = ctk.CTkButton(self.tabview.tab("Корр-рег анализ"), width=393,
                                  text='Корреляционно-регрессионый анализ', font=('Arial', 14),
                                  command=lambda: CorrelationInterface().init_main())
        self.btn8.grid(row=3, column=0, padx=15, pady=(10, 0), ipadx=7, ipady=7)

    def execute_btn1(self, condition, symbol, avg, year):
        self.bg.destroy()
        self.table = self.btn1.cget('text')
        column_names, data = self.make_calculations(VALUES_CB_CALCULATE[0], year)
        numbers_from_data = [data[i][1] for i in range(len(data))]
        if avg == 'Среднее значение':
            avg = round(mean(numbers_from_data), 2)
        else:
            avg = float(avg)
        for i in range(len(numbers_from_data) - 1, -1, -1):
            if not (condition(numbers_from_data[i], avg)):
                del data[i]
        self.make_tree(column_names)
        self.show_table(data)

        textbox = ctk.CTkTextbox(self.page, width=270, wrap='word', font=('Arial', 13))
        textbox.grid(row=0, column=5, padx=(10, 0), pady=(0, 0), sticky='nsew')
        textbox.insert('0.0', f'Результаты:\n\nОбщее количество организаций: {len(numbers_from_data)}\n'
                              f'Условие: {symbol}{avg}\n'
                              f'Итоговое количество организаций: {len(data)}')
        export_btn = ctk.CTkButton(textbox, width=100, text='Экспорт', anchor=tk.W,
                                   command=lambda: self.export_to_excel(textbox.get(0.0, tk.END).split('\n'),
                                                                        self.tree))
        export_btn.grid(row=0, column=0, padx=(0, 10), pady=(0, 10), sticky='es')
        self.export_selected_btn = ctk.CTkButton(textbox, text='Экспорт выбранного', anchor=tk.W,
                                                 state=tk.DISABLED,
                                                 command=lambda: self.export_to_excel(self.table.split('\n'), self.tree,
                                                                                      selection=self.tree.selection()))
        self.export_selected_btn.grid(row=1, column=0, padx=(0, 10), pady=(0, 10), sticky='es')
        textbox.configure(state=tk.DISABLED)

    def execute_btn2(self, condition, symbol, condition_number, year):
        self.bg.destroy()
        self.table = self.btn2.cget('text')
        column_names, data = self.make_calculations(VALUES_CB_CALCULATE[5], year)  # поголовье на 100 га
        numbers_from_data = [data[i][1] for i in range(len(data))]
        for i in range(len(numbers_from_data) - 1, -1, -1):
            if not (condition(numbers_from_data[i], condition_number)):
                del data[i]
        self.make_tree(column_names)
        self.show_table(data)

        textbox = ctk.CTkTextbox(self.page, width=270, wrap='word', font=('Arial', 13))
        textbox.grid(row=0, column=5, padx=(10, 0), pady=(0, 0), sticky='nsew')
        textbox.insert('0.0',
                       f'Результаты:\n\nОбщее количество организаций: {len(numbers_from_data)}\n'
                       f'Поголовье молочного стада на 100 га: {symbol} {condition_number}\n'
                       f'Итоговое количество организаций: {len(data)}')
        export_btn = ctk.CTkButton(textbox, width=100, text='Экспорт', anchor=tk.W,
                                   command=lambda: self.export_to_excel(textbox.get(0.0, tk.END).split('\n'),
                                                                        self.tree))
        export_btn.grid(row=0, column=0, padx=(0, 10), pady=(0, 10), sticky='es')
        self.export_selected_btn = ctk.CTkButton(textbox, text='Экспорт выбранного', anchor=tk.W,
                                                 state=tk.DISABLED,
                                                 command=lambda: self.export_to_excel(self.table.split('\n'), self.tree,
                                                                                      selection=self.tree.selection()))
        self.export_selected_btn.grid(row=1, column=0, padx=(0, 10), pady=(0, 10), sticky='es')
        textbox.configure(state=tk.DISABLED)

    def execute_btn3(self, condition, symbol, condition_number, year):
        self.bg.destroy()
        self.table = self.btn3.cget('text')
        column_names, data2 = self.make_calculations(VALUES_CB_CALCULATE[0], year)  # удой
        column_names, data1 = self.make_calculations(VALUES_CB_CALCULATE[6], year)  # произведено молока
        for i in range(len(data2) - 1, -1, -1):
            if not (condition(data2[i][1], condition_number)):
                del data1[i]
        self.make_tree(column_names)
        self.show_table(data1)

        numbers_from_data = [data1[i][1] for i in range(len(data1))]

        avg = round(mean(numbers_from_data), 2)

        textbox = ctk.CTkTextbox(self.page, width=270, wrap='word', font=('Arial', 13))
        textbox.grid(row=0, column=5, padx=(10, 0), pady=(0, 0), sticky='nsew')
        textbox.insert('0.0',
                       f'Результаты:\n\nОбщее количество организаций: {len(data2)}\n'
                       f'Среднегодовой удой: {symbol} {condition_number}\n'
                       f'Среднее значение производственной себестоимости: {avg}\n'
                       f'Итоговое количество организаций: {len(data1)}')
        export_btn = ctk.CTkButton(textbox, width=100, text='Экспорт', anchor=tk.W,
                                   command=lambda: self.export_to_excel(textbox.get(0.0, tk.END).split('\n'),
                                                                        self.tree))
        export_btn.grid(row=0, column=0, padx=(0, 10), pady=(0, 10), sticky='es')
        self.export_selected_btn = ctk.CTkButton(textbox, text='Экспорт выбранного', anchor=tk.W,
                                                 state=tk.DISABLED,
                                                 command=lambda: self.export_to_excel(self.table.split('\n'), self.tree,
                                                                                      selection=self.tree.selection()))
        self.export_selected_btn.grid(row=1, column=0, padx=(0, 10), pady=(0, 10), sticky='es')
        textbox.configure(state=tk.DISABLED)

    def execute_btn4(self, condition, symbol, condition_number, year):
        self.bg.destroy()
        self.table = self.btn4.cget('text')
        column_names, data2 = self.make_calculations(VALUES_CB_CALCULATE[5], year)
        column_names, data1 = self.make_calculations(VALUES_CB_CALCULATE[0], year)
        for i in range(len(data1) - 1, -1, -1):
            if not (condition(data2[i][1], condition_number)):
                del data1[i]
        self.make_tree(column_names)
        self.show_table(data1)

        textbox = ctk.CTkTextbox(self.page, width=270, wrap='word', font=('Arial', 13))
        textbox.grid(row=0, column=5, padx=(10, 0), pady=(0, 0), sticky='nsew')
        textbox.insert('0.0',
                       f'Результаты:\n\nОбщее количество организаций: {len(data2)}\n'
                       f'Поголовье молочного стада на 100 га: {symbol} {condition_number}\n'
                       f'Итоговое количество организаций: {len(data1)}')
        export_btn = ctk.CTkButton(textbox, width=100, text='Экспорт', anchor=tk.W,
                                   command=lambda: self.export_to_excel(textbox.get(0.0, tk.END).split('\n'),
                                                                        self.tree))
        export_btn.grid(row=0, column=0, padx=(0, 10), pady=(0, 10), sticky='es')
        self.export_selected_btn = ctk.CTkButton(textbox, text='Экспорт выбранного', anchor=tk.W,
                                                 state=tk.DISABLED,
                                                 command=lambda: self.export_to_excel(self.table.split('\n'), self.tree,
                                                                                      selection=self.tree.selection()))
        self.export_selected_btn.grid(row=1, column=0, padx=(0, 10), pady=(0, 10), sticky='es')
        textbox.configure(state=tk.DISABLED)

    def execute_btn5(self, condition, symbol, year):
        self.bg.destroy()
        self.table = self.btn5.cget('text')
        column_names, data2 = self.make_calculations(VALUES_CB_CALCULATE[3], year)
        column_names, data1 = self.make_calculations(VALUES_CB_CALCULATE[7], year)
        for i in range(len(data2) - 1, -1, -1):
            if not (condition(data2[i][1], 0.0)):
                del data1[i]
        self.make_tree(column_names)
        self.show_table(data1)

        textbox = ctk.CTkTextbox(self.page, width=270, wrap='word', font=('Arial', 13))
        textbox.grid(row=0, column=5, padx=(10, 0), pady=(0, 0), sticky='nsew')
        textbox.insert('0.0',
                       f'Результаты:\n\nОбщее количество организаций: {len(data2)}\n'
                       f'Количество рентабельных организаций: {len(data2) - len(data1)}\n'
                       f'Количество нерентабельных организаций: {len(data2) - (len(data2) - len(data1))}\n'
                       f'Доля {symbol} организаций: {round(len(data1) / len(data2), 3) * 100}%\n'
                       f'Итоговое количество организаций: {len(data1)}')
        export_btn = ctk.CTkButton(textbox, width=100, text='Экспорт', anchor=tk.W,
                                   command=lambda: self.export_to_excel(textbox.get(0.0, tk.END).split('\n'),
                                                                        self.tree))
        export_btn.grid(row=0, column=0, padx=(0, 10), pady=(0, 10), sticky='es')
        self.export_selected_btn = ctk.CTkButton(textbox, text='Экспорт выбранного', anchor=tk.W,
                                                 state=tk.DISABLED,
                                                 command=lambda: self.export_to_excel(self.table.split('\n'), self.tree,
                                                                                      selection=self.tree.selection()))
        self.export_selected_btn.grid(row=1, column=0, padx=(0, 10), pady=(0, 10), sticky='es')
        textbox.configure(state=tk.DISABLED)

    @staticmethod
    def export_to_excel(text, tree, selection=None):
        try:
            file_path = filedialog.asksaveasfilename(defaultextension=".xlsx",
                                                     filetypes=[("Книга Excel", "*.xlsx"), ("All files", "*.*")],
                                                     initialfile='Отчет по базе данных')
            if file_path:
                if os.path.exists(file_path):
                    wb = load_workbook(filename=file_path, read_only=False)
                    new_sheet = wb.create_sheet(f'Отчет{len(wb.sheetnames) + 1}'
                                                if 'Отчет' in wb.sheetnames else 'Отчет')
                    ws = new_sheet
                else:
                    wb = Workbook()
                    ws = wb.active
                    ws.title = 'Отчет'

                for items in text:
                    ws.append(items.split('///'))
                try:
                    columns = [CONSTANTS[i] for i in tree['columns']]
                except KeyError:
                    columns = [i for i in tree['columns']]
                ws.append(columns)
                if selection is None:
                    for item in tree.get_children():
                        values = tree.item(item)['values']
                        for j in range(len(values)):
                            if not str(values[j]).isdigit():
                                if '.' in values[j]:
                                    ind = values[j].index('.')
                                    number = values[j][:ind] + ',' + values[j][ind + 1:]
                                    values[j] = number
                        ws.append(values)
                else:
                    for item in selection:
                        values = tree.item(item)['values']
                        for j in range(len(values)):
                            if not str(values[j]).isdigit():
                                if '.' in values[j]:
                                    ind = values[j].index('.')
                                    number = values[j][:ind] + ',' + values[j][ind + 1:]
                                    values[j] = number
                        ws.append(values)

                for i in range(1, len(columns)):
                    ws.column_dimensions[ALPHABET_FOR_EXCEL[i]].width = 40

                wb.save(file_path)
                os.startfile(file_path)
        except PermissionError:
            raise Error('Необходимо закрыть табличный редактор')

    def open_bg_logo(self):
        self.bg = ctk.CTkLabel(self.page, image=self.bg_image, text='')
        self.bg.place(x=525, y=20)

    def make_about_interface(self):
        self.page = ctk.CTkFrame(self, fg_color='#ebebeb')
        self.page.grid(row=1, column=0, columnspan=4)
        self.page.rowconfigure(0, weight=1)
        self.page.columnconfigure(0, weight=1)
        textbox = ctk.CTkTextbox(self.page, width=700, height=490, font=('Arial', 15))
        textbox.grid(row=0, column=0, sticky='nsew', padx=275)
        textbox.insert(0.0, ABOUT_PROGRAMM)
        textbox.configure(state=tk.DISABLED)

    def refresh_years(self):
        self.db.c.execute('''SELECT DISTINCT organization.god FROM organization''')
        AVAILABLE_YEARS = []
        for i in self.db.c.fetchall():
            AVAILABLE_YEARS.append(str(*i))
        AVAILABLE_YEARS.sort()
        try:
            self.combobox_years.configure(values=AVAILABLE_YEARS)
        except AttributeError:
            pass


class Table(ctk.CTkToplevel):
    def __init__(self, table, column_names=None, year=None, values=None):
        super().__init__()
        if column_names is None:
            column_names = ['god', 'id_organization']
        self.title(table)
        self.resizable(False, True)
        self.after(100, self.focus)
        self.column_names = column_names
        self.db = db
        self.app = app
        self.table = table
        self.year = year
        self.values = values
        self.protocol("WM_DELETE_WINDOW", self.on_closing)  # при закрытии окна вызываем функцию
        self.create_table(column_names, self.table)

    def on_closing(self):  # удаляем окно из словаря с открытыми окнами
        try:
            del OPENED_TOPLEVEL_WINDOW[self.table]
        except KeyError:
            pass
        try:
            self.app.edit_btn.configure(state=tk.DISABLED)
            self.app.delete_btn.configure(state=tk.DISABLED)
        except AttributeError:
            pass
        self.destroy()

    def create_table(self, column_names, table):
        if table in GROUP_MODULE_TITLES:
            if table in GROUP_MODULE_TITLES[0]:
                self.geometry(f'{265 + (len(column_names) - 1) * 100}x{len(GROUP_MODULE_ROWS_1) * 40 + 48}+400+100')
            elif table in GROUP_MODULE_TITLES[1]:
                self.geometry(f'{265 + (len(column_names) - 1) * 100}x{len(GROUP_MODULE_ROWS_2) * 40 + 48}+400+100')
            self.title(table + f' ({self.year} г.)')

            self.make_tree(column_names, style='GTreeview.Treeview')

            self.show_table(self.values)
        elif table in VALUES_CB[4] or table in VALUES_CB[5]:
            self.make_tree(column_names)
            self.db.c.execute(f'''SELECT {CONSTANTS[table]}.{f', {CONSTANTS[table]}.'.join(column_names)} 
                              FROM {CONSTANTS[table]} WHERE god = {self.app.combobox_years.get()}''')
            row = self.app.change_foreign_key(self.db.c.fetchall(), table)

            self.size(len(column_names), len(row))

            self.check_anomalies(row, table)

            self.show_table(row)
        elif table in VALUES_CB[3]:
            self.db.c.execute(f'''PRAGMA table_info({CONSTANTS[table]})''')
            column_names = tuple([i[1] for i in self.db.c.fetchall()])
            self.make_tree(column_names)

            self.db.c.execute(f'''SELECT * FROM {CONSTANTS[table]} WHERE god = {self.app.combobox_years.get()}''')
            row = self.app.change_foreign_key(self.db.c.fetchall(), table)

            if len(row) < 36:
                self.geometry(f'{99 + (len(column_names) - 2) * 200}x{len(row) * 23 + 45}+400+100')
            else:
                self.geometry(f'{99 + (len(column_names) - 2) * 200}x{727}+400+100')

            self.show_table(row)
        elif table in VALUES_CB:
            self.db.c.execute(f'''PRAGMA table_info({CONSTANTS[table]})''')
            column_names = tuple([i[1] for i in self.db.c.fetchall()])
            self.make_tree(column_names)

            self.db.c.execute(f'''SELECT * FROM {CONSTANTS[table]}''')
            row = self.app.change_foreign_key(self.db.c.fetchall(), table)

            self.size(len(column_names), len(row))

            self.show_table(row)
        else:
            self.make_calculations(table)

    def size(self, columns, rows):  # в зависимости от размера таблицы задаем размер окна
        if rows < 36:
            self.geometry(f'{60 + (columns - 1) * 200}x{(rows) * 23 + 45}+400+100')
        else:
            self.geometry(f'{60 + (columns - 1) * 200}x{727}+400+100')

    def make_tree(self, column_names, style='Treeview'):  # создание таблицы с заголовками
        self.tree = ttk.Treeview(self, columns=column_names,
                                 height=60, show='headings', style=style)

        self.tree.tag_configure('table', background="#ededed")
        self.tree.tag_configure('table1', background="white")

        for i in range(len(column_names)):
            if column_names[i] in 'idgod':
                self.tree.heading(column_names[i], text=CONSTANTS[column_names[i]],
                                  command=lambda c=column_names[i]: self.sort_tree_column(c, False))
                self.tree.column(column_names[i], width=40, anchor=tk.W, stretch=tk.NO)
                continue
            try:
                self.tree.heading(column_names[i], text=CONSTANTS[column_names[i]],
                                  command=lambda c=column_names[i]: self.sort_tree_column(c, False))
            except KeyError:
                self.tree.heading(column_names[i], text=column_names[i],
                                  command=lambda c=column_names[i]: self.sort_tree_column(c, False))
                if 'Показатель' in column_names[i]:
                    self.tree.column(column_names[i], width=250, anchor=tk.CENTER, stretch=tk.NO)
                else:
                    self.tree.column(column_names[i], width=100, anchor=tk.CENTER, stretch=tk.NO)
                continue
            self.tree.column(column_names[i], width=200, anchor=tk.CENTER, stretch=tk.NO)

        ysb = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=ysb.set)
        self.tree.grid(row=1, column=0, columnspan=4, sticky=tk.W)
        ysb.grid(row=1, column=4, sticky=tk.N + tk.S)
        self.rowconfigure(1, weight=1)
        self.columnconfigure(3, weight=1)

        self.tree.bind('<<TreeviewSelect>>', self.on_treeview_select)

        self.export_btn = ctk.CTkButton(self, width=60, height=20, text='Экспорт', corner_radius=0, anchor=tk.W,
                                        fg_color='lightgrey', text_color='black', hover_color='#b0b0b0',
                                        command=lambda: self.app.export_to_excel(self.table.split('\n'), self.tree))
        self.export_btn.grid(row=0, column=0, sticky='w')
        self.export_selection_btn = ctk.CTkButton(self, width=60, height=20, text='Экспорт выбранного', corner_radius=0,
                                                  anchor=tk.W, fg_color='lightgrey', text_color='black',
                                                  hover_color='#b0b0b0', state=tk.DISABLED,
                                                  text_color_disabled='#545454',
                                                  command=lambda: self.app.export_to_excel(self.table.split('\n'),
                                                                                           self.tree,
                                                                                           selection=self.tree.selection()))
        self.export_selection_btn.grid(row=0, column=1, sticky='w')
        if self.table in GROUP_MODULE_TITLES:
            self.graph_btn =  ctk.CTkButton(self, width=60, height=20, text='Создать график', corner_radius=0,
                                            anchor=tk.W, fg_color='lightgrey', text_color='black',
                                            hover_color='#b0b0b0', state=tk.DISABLED,
                                            text_color_disabled='#545454',
                                            command=lambda: ChooseDiagram(self, column_names, self.year))
            self.graph_btn.grid(row=0, column=2, sticky='w')

    def on_treeview_select(self, event):
        self.export_selection_btn.configure(state=tk.NORMAL)
        try:
            self.graph_btn.configure(state=tk.NORMAL)
        except AttributeError:
            pass
        self.app.item = self.tree.focus()
        self.app.last_choice = self.table
        self.app.table_row_values = self.tree.item(self.app.item, 'values')
        if self.app.last_choice not in 'Субъекты':
            self.app.fk = self.app.table_row_values[-1]
        else:
            self.app.fk = None
        if self.app.segments_btn.get() in 'Таблицы':
            if self.app.last_choice not in VALUES_CB_CALCULATE and self.app.last_choice not in GROUP_MODULE_TITLES:
                self.app.edit_btn.configure(state=tk.NORMAL)
                self.app.delete_btn.configure(state=tk.NORMAL)
            else:
                self.app.edit_btn.configure(state=tk.DISABLED)
                self.app.delete_btn.configure(state=tk.DISABLED)

    def show_table(self, values):  # заполнение и вывод значений столбцов на экран
        flag = True
        for r in values:
            if flag:
                self.tree.insert('', tk.END, values=r, tags='table')
                flag = False
            else:
                self.tree.insert('', tk.END, values=r)
                flag = True

    def sort_tree_column(self, column, reverse):
        items = self.tree.get_children('')
        data = []

        for child in items:
            if self.tree.set(child, column).isdigit():
                data.append((int(self.tree.set(child, column)), child))
                continue
            else:
                if '.' in self.tree.set(child, column):
                    ind = self.tree.set(child, column).index('.')
                    if self.tree.set(child, column)[ind + 1].isdigit() \
                            and self.tree.set(child, column)[ind - 1].isdigit():
                        data.append((float(self.tree.set(child, column)), child))
                        continue
                    else:
                        data.append((self.tree.set(child, column), child))
                        continue
                else:
                    data.append((self.tree.set(child, column), child))
                    continue

        data.sort(reverse=reverse)

        flag = True
        for index, (_, child) in enumerate(data):
            if flag:
                self.tree.move(child, '', index)
                self.tree.item(child, tags='table')
                flag = False
            else:
                self.tree.move(child, '', index)
                self.tree.item(child, tags=('table1',))
                flag = True

        self.tree.heading(column, command=lambda c=column: self.sort_tree_column(c, not reverse))

    def make_calculations(self, column_name):
        calc_data = self.app.make_calculations(column_name, int(self.app.combobox_years.get()))
        self.make_tree(calc_data[0])
        self.show_table(calc_data[1])
        if column_name in VALUES_CB_CALCULATE[0]:
            self.size(len(calc_data[0]), len(calc_data[1]))
        elif column_name in VALUES_CB_CALCULATE[1]:
            self.size(len(calc_data[0]), len(calc_data[1]))
        elif column_name in VALUES_CB_CALCULATE[2]:
            self.size(len(calc_data[0]), len(calc_data[1]))
        elif column_name in VALUES_CB_CALCULATE[3]:
            self.size(len(calc_data[0]), len(calc_data[1]))
        elif column_name in VALUES_CB_CALCULATE[4]:
            self.size(len(calc_data[0]), len(calc_data[1]))
        elif column_name in VALUES_CB_CALCULATE[5]:
            self.size(len(calc_data[0]), len(calc_data[1]))
        elif column_name in VALUES_CB_CALCULATE[6]:
            self.size(len(calc_data[0]), len(calc_data[1]))
        elif column_name in VALUES_CB_CALCULATE[7]:
            self.size(len(calc_data[0]), len(calc_data[1]))
        elif column_name in VALUES_CB_CALCULATE[8]:
            self.size(len(calc_data[0]), len(calc_data[1]))

    def make_graph(self, column_names, diagram, year):
        column_names[0] = f'Показатели за {year} год'
        Graph(column_names, self.tree.item(self.tree.selection())['values'], diagram, self.table)

    def check_anomalies(self, rows, table_name):
        # Определяем, какая таблица и какой столбец анализировать
        if table_name == VALUES_CB[4]:
            # Ищем индекс столбца с поголовьем по отображаемому заголовку
            col_index = None
            for i, col in enumerate(self.column_names):
                display_name = CONSTANTS.get(col, col)
                if "производственная себестоимость молока" in display_name.lower():
                    col_index = i
                    break
            if col_index is None:
                return  # столбец не найден
            metric_name = "производственная себестоимость молока - всего (тыс. руб.)"
        elif table_name == VALUES_CB[5]:
            col_index = None
            for i, col in enumerate(self.column_names):
                display_name = CONSTANTS.get(col, col)
                if "средне-годовое поголовье" in display_name.lower():
                    col_index = i
                    break
            if col_index is None:
                return
            metric_name = "Средне-годовое поголовье (гол.)"
        else:
            return  # для других таблиц не проверяем

        # Извлекаем значения показателя и названия организаций
        # Предполагаем, что последний столбец - название организации
        org_index = len(self.column_names) - 1
        values = []
        organizations = []
        for row in rows:
            try:
                val = float(row[col_index]) if row[col_index] is not None else None
            except (ValueError, TypeError):
                val = None
            if val is not None and val > 0:
                values.append(val)
                organizations.append(row[org_index])
        if not values:
            return

        # Среднее значение
        avg_value = sum(values) / len(values)
        if avg_value == 0:
            return

        # Список аномалий: (организация, отклонение_%, значение, среднее)
        anomalies = []
        threshold = 30.0  # порог 30%

        for org, val in zip(organizations, values):
            deviation = abs(val / avg_value - 1) * 100
            if deviation > threshold:
                anomalies.append((org, deviation, val, avg_value))

        if not anomalies:
            return

        # Сортируем по убыванию отклонения и берём топ-3
        anomalies.sort(key=lambda x: x[1], reverse=True)
        top_anomalies = anomalies[:3]

        # Формируем сообщение
        message_lines = [
            f"⚠️ Обнаружены аномалии по показателю: {metric_name}",
            f"Порог отклонения: {threshold}% от среднего",
            ""
        ]
        for i, (org, dev, val, avg) in enumerate(top_anomalies, 1):
            message_lines.append(
                f"{i}. {org}: отклонение {dev:.1f}% (значение {val:.1f} при среднем {avg:.1f})"
            )

        # Показываем уведомление
        self.show_anomaly_notification("\n".join(message_lines))

    def show_anomaly_notification(self, message):
        """
        Показывает всплывающее окно с предупреждением об аномалиях.
        """
        notification = ctk.CTkToplevel(self)
        notification.title("Аномалии данных")
        notification.overrideredirect(True)
        notification.configure(fg_color="white")
        notification.attributes('-topmost', True)

        # Позиционируем в правом верхнем углу родительского окна
        main_x = self.winfo_x()
        main_y = self.winfo_y()
        main_width = self.winfo_width()
        notif_width = 450
        notif_height = 150 + (len(message.splitlines()) * 20)
        x = main_x + main_width - notif_width - 20
        y = main_y + 80
        notification.geometry(f"{notif_width}x{notif_height}+{x}+{y}")

        # Фрейм с рамкой
        frame = ctk.CTkFrame(
            notification,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#ff9800"
        )
        frame.pack(fill="both", expand=True, padx=2, pady=2)

        # Верхняя полоса (оранжевая для предупреждения)
        color_bar = ctk.CTkFrame(frame, fg_color="#ff9800", height=8, corner_radius=0)
        color_bar.pack(fill="x")

        content = ctk.CTkFrame(frame, fg_color="white")
        content.pack(fill="both", expand=True, padx=15, pady=12)

        # Заголовок
        header = ctk.CTkFrame(content, fg_color="white")
        header.pack(fill="x")
        icon = ctk.CTkLabel(header, text="⚠️", font=ctk.CTkFont(size=24), text_color="#ff9800")
        icon.pack(side="left")
        title = ctk.CTkLabel(header, text="Внимание: аномалии в данных",
                             font=ctk.CTkFont(size=14, weight="bold"), text_color="#333")
        title.pack(side="left", padx=(8, 0))

        # Кнопка закрытия
        close_btn = ctk.CTkButton(
            header, text="✕", width=24, height=24,
            fg_color="transparent", hover_color="#f0f0f0",
            text_color="#999", font=ctk.CTkFont(size=14),
            command=notification.destroy
        )
        close_btn.pack(side="right")

        # Разделитель
        ctk.CTkFrame(content, fg_color="#e0e0e0", height=1).pack(fill="x", pady=(8, 10))

        # Текст сообщения
        msg_label = ctk.CTkLabel(
            content, text=message,
            font=ctk.CTkFont(size=12),
            text_color="#333", justify="left",
            wraplength=notif_width - 40
        )
        msg_label.pack(anchor="w", pady=5)

        # Автоматическое закрытие через 8 секунд
        notification.after(15000, notification.destroy)


class AddData(ctk.CTkToplevel):
    def __init__(self):
        super().__init__()
        self.title('Добавить данные')
        self.geometry('300x300+700+350')
        self.resizable(False, False)
        self.transient(app)
        self.app = app
        self.db = db
        self.flag = True
        self.protocol("WM_DELETE_WINDOW", self.on_closing)  # при закрытии окна вызываем функцию
        self.init_main()

    def on_closing(self):  # удаляем окно из словаря с открытыми окнами
        del OPENED_TOPLEVEL_WINDOW['Добавить']
        self.destroy()

    def init_main(self):
        self.label = ctk.CTkLabel(self, text='Выберите таблицу', anchor=tk.CENTER, font=('Arial', 15))
        self.label.grid(row=0, column=0, columnspan=2, padx=(40, 0), pady=(15, 0), sticky='w')

        self.optionmenu = ctk.CTkOptionMenu(self, width=170, values=['Субъекты', 'Зоны', 'Районы', 'Организации',
                                                                     'Данные по молоку и коровам'],
                                            command=self.make_entry_fields, dynamic_resizing=False)
        self.optionmenu.grid(row=1, column=0, columnspan=2, padx=(20, 0), pady=(5, 0), sticky='w')

        self.page = ctk.CTkFrame(self)
        self.page.grid(row=2, column=0, rowspan=5, columnspan=9, padx=(0, 0), pady=(20, 0), sticky='nsew')

        self.make_entry_fields(self.optionmenu.get())

    def size(self):
        if self.optionmenu.get() in 'Субъекты':
            self.geometry('266x207')
        elif self.optionmenu.get() in 'Данные по молоку и коровам':
            self.geometry('1145x286')
        elif self.optionmenu.get() in 'Организации':
            self.geometry('671x226')
        else:
            self.geometry('446x207')

    def make_entry_fields(self, table):
        self.size()
        if not self.flag:
            self.page.grid_remove()
            self.page = ctk.CTkFrame(self)
            self.page.grid(row=2, column=0, rowspan=4, columnspan=9, padx=(0, 0), pady=(20, 0), sticky='nsew')
            self.flag = True

        if table in 'Субъекты':
            self.label1 = ctk.CTkLabel(self.page, text='Наименование', anchor=tk.CENTER, font=('Arial', 14))
            self.label1.grid(row=0, column=0, padx=(20, 0), pady=(10, 0))

            self.entry1 = ctk.CTkEntry(self.page)
            self.entry1.grid(row=1, column=0, padx=(20, 0), pady=(0, 0))

            self.add_btn = ctk.CTkButton(self.page, width=80, text='Добавить', command=self.open_agree)
            self.add_btn.grid(row=2, column=7, padx=(20, 7), pady=(10, 7))

            self.flag = False

        elif table in 'Зоны':
            self.label1 = ctk.CTkLabel(self.page, text='Наименование', anchor=tk.CENTER, font=('Arial', 14))
            self.label1.grid(row=0, column=0, padx=(20, 0), pady=(10, 0))

            self.label2 = ctk.CTkLabel(self.page, text='Субъект', anchor=tk.CENTER, font=('Arial', 14))
            self.label2.grid(row=0, column=1, padx=(20, 0), pady=(10, 0))

            self.entry1 = ctk.CTkEntry(self.page)
            self.entry1.grid(row=1, column=0, padx=(20, 0), pady=(0, 0))

            self.db.c.execute(f'''SELECT nazvanie FROM subject''')
            values = self.db.c.fetchall()
            for i in range(len(values)):
                values[i] = str(*values[i])

            self.combobox = ctk.CTkComboBox(self.page, width=160, values=values, state='readonly')
            self.combobox.grid(row=1, column=1, padx=(20, 0), pady=(0, 0))

            self.add_btn = ctk.CTkButton(self.page, width=80, text='Добавить', command=self.open_agree)
            self.add_btn.grid(row=2, column=7, padx=(20, 7), pady=(10, 7))

            self.flag = False

        elif table in 'Районы':
            self.label1 = ctk.CTkLabel(self.page, text='Наименование', anchor=tk.CENTER, font=('Arial', 14))
            self.label1.grid(row=0, column=0, padx=(20, 0), pady=(10, 0))

            self.label2 = ctk.CTkLabel(self.page, text='Зона', anchor=tk.CENTER, font=('Arial', 14))
            self.label2.grid(row=0, column=1, padx=(20, 0), pady=(10, 0))

            self.entry1 = ctk.CTkEntry(self.page)
            self.entry1.grid(row=1, column=0, padx=(20, 0), pady=(0, 0))

            self.db.c.execute(f'''SELECT nazvanie FROM zona''')
            values = self.db.c.fetchall()
            for i in range(len(values)):
                values[i] = str(*values[i])

            self.combobox = ctk.CTkComboBox(self.page, width=160, values=values, state='readonly')
            self.combobox.grid(row=1, column=1, padx=(20, 0), pady=(0, 0))

            self.add_btn = ctk.CTkButton(self.page, width=80, text='Добавить', command=self.open_agree)
            self.add_btn.grid(row=2, column=7, padx=(20, 7), pady=(10, 7))

            self.flag = False

        elif table in 'Организации':
            self.label1 = ctk.CTkLabel(self.page, text='Год', anchor=tk.CENTER, font=('Arial', 14))
            self.label1.grid(row=0, column=0, padx=(20, 0), pady=(10, 0))

            self.label2 = ctk.CTkLabel(self.page, text='Наименование', anchor=tk.CENTER, font=('Arial', 14))
            self.label2.grid(row=0, column=1, padx=(20, 0), pady=(10, 0))

            self.label3 = ctk.CTkLabel(self.page, text='Площадь сельскохозяйственных угодий (га)', anchor=tk.CENTER,
                                       font=('Arial', 14), wraplength=130)
            self.label3.grid(row=0, column=2, padx=(20, 0), pady=(10, 0))

            self.label4 = ctk.CTkLabel(self.page, text='Район', anchor=tk.CENTER, font=('Arial', 14))
            self.label4.grid(row=0, column=3, padx=(20, 0), pady=(10, 0))

            self.entry1 = ctk.CTkEntry(self.page, width=45)
            self.entry1.grid(row=1, column=0, padx=(20, 0), pady=(0, 0))
            self.entry1.bind("<Control-v>", self.paste_from_clipboard)


            self.entry2 = ctk.CTkEntry(self.page)
            self.entry2.grid(row=1, column=1, padx=(20, 0), pady=(0, 0))
            self.entry2.bind("<Control-v>", self.paste_from_clipboard)


            self.entry3 = ctk.CTkEntry(self.page)
            self.entry3.grid(row=1, column=2, padx=(20, 0), pady=(0, 0))
            self.entry3.bind("<Control-v>", self.paste_from_clipboard)


            self.db.c.execute(f'''SELECT nazvanie FROM raion''')
            values = self.db.c.fetchall()
            for i in range(len(values)):
                values[i] = str(*values[i])

            self.combobox = ctk.CTkComboBox(self.page, width=160, values=sorted(values), state='readonly')
            self.combobox.grid(row=1, column=3, padx=(20, 0), pady=(0, 0))

            self.add_btn = ctk.CTkButton(self.page, width=80, text='Добавить', command=self.open_agree)
            self.add_btn.grid(row=2, column=7, padx=(20, 7), pady=(10, 7))

            self.flag = False

        elif table in 'Данные по молоку и коровам':
            self.label1 = ctk.CTkLabel(self.page, text='Год', anchor=tk.S, font=('Arial', 14))
            self.label1.grid(row=0, column=0, padx=(20, 0), pady=(10, 0))

            self.label2 = ctk.CTkLabel(self.page, text='Среднегодовое поголовье', anchor=tk.CENTER,
                                       font=('Arial', 14), wraplength=140)
            self.label2.grid(row=2, column=1, padx=(20, 0), pady=(10, 0))

            self.label3 = ctk.CTkLabel(self.page, text='Затраты на молочное стадо', anchor=tk.S,
                                       font=('Arial', 14), wraplength=140)
            self.label3.grid(row=2, column=2, padx=(20, 0), pady=(10, 0))

            self.label4 = ctk.CTkLabel(self.page, text='Приплод', anchor=tk.S,
                                       font=('Arial', 14), wraplength=140)
            self.label4.grid(row=2, column=3, padx=(20, 0), pady=(10, 0))

            self.label7 = ctk.CTkLabel(self.page, text='Произведено молока', anchor=tk.S,
                                       font=('Arial', 14), wraplength=130)
            self.label7.grid(row=0, column=1, padx=(20, 0), pady=(10, 0))

            self.label8 = ctk.CTkLabel(self.page, text='Производственная себестоимость молока', anchor=tk.S,
                                       font=('Arial', 14), wraplength=130)
            self.label8.grid(row=0, column=2, padx=(20, 0), pady=(10, 0))

            self.label9 = ctk.CTkLabel(self.page, text='Реализовано молока', anchor=tk.S,
                                       font=('Arial', 14), wraplength=130)
            self.label9.grid(row=0, column=3, padx=(20, 0), pady=(10, 0))

            self.label10 = ctk.CTkLabel(self.page, text='Полная себестоимость реализованного молока', anchor=tk.S,
                                        font=('Arial', 14), wraplength=130)
            self.label10.grid(row=0, column=4, padx=(20, 0), pady=(10, 0))

            self.label11 = ctk.CTkLabel(self.page, text='Выручка от реализации молока', anchor=tk.S,
                                        font=('Arial', 14), wraplength=130)
            self.label11.grid(row=0, column=5, padx=(20, 0), pady=(10, 0))

            self.label12 = ctk.CTkLabel(self.page, text='Государственная поддержка молочной отрасли', anchor=tk.S,
                                        font=('Arial', 14), wraplength=130)
            self.label12.grid(row=0, column=6, padx=(20, 0), pady=(10, 0))

            self.label13 = ctk.CTkLabel(self.page, text='Организация', anchor=tk.S,
                                        font=('Arial', 14), wraplength=130)
            self.label13.grid(row=0, column=7, padx=(20, 0), pady=(10, 0))

            self.combobox_years = ctk.CTkComboBox(self.page, width=70, values=AVAILABLE_YEARS, state='readonly',
                                                  command=self.combobox_activate)
            self.combobox_years.grid(row=1, column=0, padx=(20, 0), pady=(0, 0))

            self.entry6 = ctk.CTkEntry(self.page, width=100)
            self.entry6.grid(row=1, column=1, padx=(20, 0), pady=(0, 0))

            self.entry7 = ctk.CTkEntry(self.page, width=100)
            self.entry7.grid(row=1, column=2, padx=(20, 0), pady=(0, 0))

            self.entry8 = ctk.CTkEntry(self.page, width=100)
            self.entry8.grid(row=1, column=3, padx=(20, 0), pady=(0, 0))

            self.entry9 = ctk.CTkEntry(self.page, width=100)
            self.entry9.grid(row=1, column=4, padx=(20, 0), pady=(0, 0))

            self.entry10 = ctk.CTkEntry(self.page, width=100)
            self.entry10.grid(row=1, column=5, padx=(20, 0), pady=(0, 0))

            self.entry11 = ctk.CTkEntry(self.page, width=100)
            self.entry11.grid(row=1, column=6, padx=(20, 0), pady=(0, 0))

            self.entry2 = ctk.CTkEntry(self.page, width=100)
            self.entry2.grid(row=3, column=1, padx=(20, 0), pady=(10, 10))

            self.entry3 = ctk.CTkEntry(self.page, width=100)
            self.entry3.grid(row=3, column=2, padx=(20, 0), pady=(10, 10))

            self.entry4 = ctk.CTkEntry(self.page, width=100)
            self.entry4.grid(row=3, column=3, padx=(20, 0), pady=(10, 10))

            self.combobox = ctk.CTkComboBox(self.page, width=160, state=tk.DISABLED)
            self.combobox.grid(row=1, column=7, padx=(20, 0), pady=(0, 0))
            self.add_btn = ctk.CTkButton(self.page, width=80, text='Добавить', command=self.open_agree)
            self.add_btn.grid(row=3, column=8, padx=(10, 7), pady=(10, 7))

            self.flag = False

    def paste_from_clipboard(self, event):
        try:
            # Получаем текст из буфера обмена
            clipboard_text = self.clipboard_get()
            # Вставляем в позицию курсора
            self.entry.insert(ctk.INSERT, clipboard_text)
        except:
            pass  # Буфер обмена пуст или недоступен

    def combobox_activate(self, temp):
        self.db.c.execute(f'''SELECT nazvanie FROM organization WHERE god = {self.combobox_years.get()}''')
        values = self.db.c.fetchall()
        for i in range(len(values)):
            values[i] = str(*values[i])
        self.combobox.configure(values=values, state='readonly')
        self.combobox.set('')

    def insert_data(self):
        try:
            if self.optionmenu.get() in 'Субъекты':
                string = self.entry1.get()
                string = string.strip()

                if len(string) == 0:
                    raise Error('Поля не должны быть пустыми')
                self.db.c.execute(
                    f'''INSERT INTO {CONSTANTS[self.optionmenu.get()]}(nazvanie) VALUES ('{string}')''')
                self.db.conn.commit()
            elif self.optionmenu.get() in 'Зоны':
                string = self.entry1.get()
                string = string.strip()
                if len(string) == 0:
                    raise Error('Поля не должны быть пустыми')
                self.db.c.execute(f'''SELECT id FROM subject WHERE nazvanie = '{self.combobox.get()}' ''')
                pk = self.db.c.fetchall()[0][0]
                self.db.c.execute(
                    f'''INSERT INTO zona(nazvanie, id_subject) VALUES ('{string}', {pk})''')
                self.db.conn.commit()
            elif self.optionmenu.get() in 'Районы':
                string = self.entry1.get()
                string = string.strip()
                if len(string) == 0:
                    raise Error('Поля не должны быть пустыми')
                self.db.c.execute(f'''SELECT id FROM zona WHERE nazvanie = '{self.combobox.get()}' ''')
                pk = self.db.c.fetchall()[0][0]
                self.db.c.execute(
                    f'''INSERT INTO raion(nazvanie, id_zona) VALUES ('{string}', {pk})''')
                self.db.conn.commit()
            elif self.optionmenu.get() in 'Организации':
                string = self.entry2.get()
                string = string.strip()
                if len(string) == 0:
                    raise Error('Поля не должны быть пустыми')
                self.db.c.execute(f'''SELECT id FROM raion WHERE nazvanie = '{self.combobox.get()}' ''')
                pk = self.db.c.fetchall()[0][0]
                self.db.c.execute(
                    f'''INSERT INTO organization(god, nazvanie, ploshad_selskoxozyastvennih_ugodiy, id_raion) VALUES 
                    ({self.entry1.get()}, '{string}', {self.entry3.get()}, {pk})''')
                self.db.conn.commit()
            elif self.optionmenu.get() in 'Данные по молоку и коровам':
                self.db.c.execute(f'''SELECT id FROM organization WHERE nazvanie = '{self.combobox.get()}' AND 
                                      god = {self.combobox_years.get()}''')
                pk = self.db.c.fetchall()[0][0]
                self.db.c.execute(
                    f'''INSERT INTO cow VALUES ({self.combobox_years.get()}, {self.entry2.get()}, {self.entry3.get()}, 
                                                {self.entry4.get()}, {pk})''')
                self.db.conn.commit()

                self.db.c.execute(
                    f'''INSERT INTO milk VALUES ({self.combobox_years.get()}, {self.entry6.get()}, {self.entry7.get()}, 
                                                {self.entry8.get()}, {self.entry9.get()}, {self.entry10.get()}, 
                                                {self.entry11.get()}, {pk})''')
                self.db.conn.commit()
        except (sqlite3.OperationalError, sqlite3.IntegrityError, IndexError):
            raise Error('Значения введены неверно')
        else:
            pass

    def open_agree(self):
        Agree(self.handle_agree_result)

    def handle_agree_result(self, flag):
        if flag:
            self.insert_data()
            self.app.refresh_years()
            #self.on_closing()


class EditData(ctk.CTkToplevel):
    def __init__(self, table, table_row_values):
        super().__init__()
        self.title('Изменить данные')
        self.resizable(False, False)
        self.geometry('300x300+700+350')
        self.transient(app)
        self.app = app
        self.db = db
        self.table = table
        self.table_row_values = table_row_values
        self.protocol("WM_DELETE_WINDOW", self.on_closing)  # при закрытии окна вызываем функцию
        self.init_main()

    def on_closing(self):  # удаляем окно из словаря с открытыми окнами
        del OPENED_TOPLEVEL_WINDOW['Редактировать']
        self.destroy()

    def init_main(self):
        if self.table in 'Данные по молоку':
            self.app.toplevel_window = OPENED_TOPLEVEL_WINDOW[self.table]
            if len(self.app.toplevel_window.column_names) != 8:
                self.destroy()
                raise Error('Отображены не все столбцы')
        elif self.table in 'Данные по коровам':
            self.app.toplevel_window = OPENED_TOPLEVEL_WINDOW[self.table]
            if len(self.app.toplevel_window.column_names) != 5:
                self.destroy()
                raise Error('Отображены не все столбцы')
        self.page = ctk.CTkFrame(self)
        self.page.grid(row=0, column=0, rowspan=2, columnspan=9, padx=(0, 0), pady=(0, 0), sticky='nsew')
        self.make_entry_fields()

    def size(self):
        if self.table in 'Субъекты':
            self.geometry('266x110')
        elif self.table in 'Данные по молоку':
            self.geometry('1148x146')
        elif self.table in 'Данные по коровам':
            self.geometry('745x129+200+200')
        elif self.table in 'Организации':
            self.geometry('671x130')
        else:
            self.geometry('446x110')

    def make_entry_fields(self):
        self.size()
        if self.table in 'Субъекты':
            self.label1 = ctk.CTkLabel(self.page, text='Наименование', anchor=tk.CENTER, font=('Arial', 14))
            self.label1.grid(row=0, column=0, padx=(20, 0), pady=(10, 0))

            self.entry1 = ctk.CTkEntry(self.page)
            self.entry1.grid(row=1, column=0, padx=(20, 0), pady=(0, 0))
            self.entry1.insert(0, self.table_row_values[1])

            self.edit_btn = ctk.CTkButton(self.page, width=80, text='Изменить', command=self.open_agree)
            self.edit_btn.grid(row=2, column=7, padx=(20, 7), pady=(10, 7))

        elif self.table in 'Зоны':
            self.label1 = ctk.CTkLabel(self.page, text='Наименование', anchor=tk.CENTER, font=('Arial', 14))
            self.label1.grid(row=0, column=0, padx=(20, 0), pady=(10, 0))

            self.label2 = ctk.CTkLabel(self.page, text='Субъект', anchor=tk.CENTER, font=('Arial', 14))
            self.label2.grid(row=0, column=1, padx=(20, 0), pady=(10, 0))

            self.entry1 = ctk.CTkEntry(self.page)
            self.entry1.grid(row=1, column=0, padx=(20, 0), pady=(0, 0))
            self.entry1.insert(0, self.table_row_values[1])

            self.db.c.execute(f'''SELECT nazvanie FROM subject ORDER BY nazvanie''')
            values = self.db.c.fetchall()
            for i in range(len(values)):
                values[i] = str(*values[i])

            self.combobox = ctk.CTkComboBox(self.page, width=160, values=values, state='readonly')
            self.combobox.grid(row=1, column=1, padx=(20, 0), pady=(0, 0))
            self.combobox.set(self.table_row_values[-1])

            self.edit_btn = ctk.CTkButton(self.page, width=80, text='Изменить', command=self.open_agree)
            self.edit_btn.grid(row=2, column=7, padx=(20, 7), pady=(10, 7))

        elif self.table in 'Районы':
            self.label1 = ctk.CTkLabel(self.page, text='Наименование', anchor=tk.CENTER, font=('Arial', 14))
            self.label1.grid(row=0, column=0, padx=(20, 0), pady=(10, 0))

            self.label2 = ctk.CTkLabel(self.page, text='Зона', anchor=tk.CENTER, font=('Arial', 14))
            self.label2.grid(row=0, column=1, padx=(20, 0), pady=(10, 0))

            self.entry1 = ctk.CTkEntry(self.page)
            self.entry1.grid(row=1, column=0, padx=(20, 0), pady=(0, 0))
            self.entry1.insert(0, self.table_row_values[1])

            self.db.c.execute(f'''SELECT nazvanie FROM zona ORDER BY nazvanie''')
            values = self.db.c.fetchall()
            for i in range(len(values)):
                values[i] = str(*values[i])

            self.combobox = ctk.CTkComboBox(self.page, width=160, values=values, state='readonly')
            self.combobox.grid(row=1, column=1, padx=(20, 0), pady=(0, 0))
            self.combobox.set(self.table_row_values[-1])

            self.edit_btn = ctk.CTkButton(self.page, width=80, text='Изменить', command=self.open_agree)
            self.edit_btn.grid(row=2, column=7, padx=(20, 7), pady=(10, 7))

        elif self.table in 'Организации':
            self.label1 = ctk.CTkLabel(self.page, text='Год', anchor=tk.CENTER, font=('Arial', 14))
            self.label1.grid(row=0, column=0, padx=(20, 0), pady=(10, 0))

            self.label2 = ctk.CTkLabel(self.page, text='Наименование', anchor=tk.CENTER, font=('Arial', 14))
            self.label2.grid(row=0, column=1, padx=(20, 0), pady=(10, 0))

            self.label3 = ctk.CTkLabel(self.page, text='Площадь сельскохозяйственных угодий (га)', anchor=tk.CENTER,
                                       font=('Arial', 14), wraplength=130)
            self.label3.grid(row=0, column=2, padx=(20, 0), pady=(10, 0))

            self.label4 = ctk.CTkLabel(self.page, text='Район', anchor=tk.CENTER, font=('Arial', 14))
            self.label4.grid(row=0, column=3, padx=(20, 0), pady=(10, 0))

            self.entry1 = ctk.CTkEntry(self.page, width=45)
            self.entry1.grid(row=1, column=0, padx=(20, 0), pady=(0, 0))
            self.entry1.insert(0, self.table_row_values[1])

            self.entry2 = ctk.CTkEntry(self.page)
            self.entry2.grid(row=1, column=1, padx=(20, 0), pady=(0, 0))
            self.entry2.insert(0, self.table_row_values[2])

            self.entry3 = ctk.CTkEntry(self.page)
            self.entry3.grid(row=1, column=2, padx=(20, 0), pady=(0, 0))
            self.entry3.insert(0, self.table_row_values[3])

            self.db.c.execute(f'''SELECT nazvanie FROM raion ORDER BY nazvanie''')
            values = self.db.c.fetchall()
            for i in range(len(values)):
                values[i] = str(*values[i])

            self.combobox = ctk.CTkComboBox(self.page, width=160, values=values, state='readonly')
            self.combobox.grid(row=1, column=3, padx=(20, 0), pady=(0, 0))
            self.combobox.set(self.table_row_values[-1])

            self.edit_btn = ctk.CTkButton(self.page, width=80, text='Изменить', command=self.open_agree)
            self.edit_btn.grid(row=2, column=7, padx=(20, 7), pady=(10, 7))

        elif self.table in 'Данные по коровам':
            self.label1 = ctk.CTkLabel(self.page, text='Год', anchor=tk.S, font=('Arial', 14))
            self.label1.grid(row=0, column=0, padx=(20, 0), pady=(10, 0))

            self.label2 = ctk.CTkLabel(self.page, text='Среднегодовое поголовье', anchor=tk.CENTER,
                                       font=('Arial', 14), wraplength=140)
            self.label2.grid(row=0, column=1, padx=(20, 0), pady=(10, 0))

            self.label3 = ctk.CTkLabel(self.page, text='Затраты на молочное стадо', anchor=tk.S,
                                       font=('Arial', 14), wraplength=140)
            self.label3.grid(row=0, column=2, padx=(20, 0), pady=(10, 0))

            self.label4 = ctk.CTkLabel(self.page, text='Приплод', anchor=tk.S,
                                       font=('Arial', 14), wraplength=140)
            self.label4.grid(row=0, column=3, padx=(20, 0), pady=(10, 0))

            self.label5 = ctk.CTkLabel(self.page, text='Организация', anchor=tk.S,
                                       font=('Arial', 14), wraplength=140)
            self.label5.grid(row=0, column=4, padx=(20, 0), pady=(10, 0))

            self.combobox_years = ctk.CTkComboBox(self.page, width=70, values=AVAILABLE_YEARS, state='readonly',
                                                  command=self.combobox_activate)
            self.combobox_years.grid(row=1, column=0, padx=(20, 0), pady=(15, 0))
            self.combobox_years.set(self.table_row_values[0])

            self.entry2 = ctk.CTkEntry(self.page, width=100)
            self.entry2.grid(row=1, column=1, padx=(20, 0), pady=(15, 0))
            self.entry2.insert(0, self.table_row_values[1])

            self.entry3 = ctk.CTkEntry(self.page, width=100)
            self.entry3.grid(row=1, column=2, padx=(20, 0), pady=(15, 0))
            self.entry3.insert(0, self.table_row_values[2])

            self.entry4 = ctk.CTkEntry(self.page, width=100)
            self.entry4.grid(row=1, column=3, padx=(20, 0), pady=(15, 0))
            self.entry4.insert(0, self.table_row_values[3])

            self.combobox = ctk.CTkComboBox(self.page, width=160, state='readonly')
            self.combobox.grid(row=1, column=4, padx=(20, 0), pady=(15, 0))
            self.combobox.set(self.table_row_values[-1])
            self.combobox_activate(0)

            self.edit_btn = ctk.CTkButton(self.page, width=80, text='Изменить', command=self.open_agree)
            self.edit_btn.grid(row=2, column=8, padx=(20, 7), pady=(10, 7))

        elif self.table in 'Данные по молоку':
            self.label1 = ctk.CTkLabel(self.page, text='Год', anchor=tk.S,
                                       font=('Arial', 14), wraplength=130)
            self.label1.grid(row=0, column=0, padx=(20, 0), pady=(10, 0))

            self.label2 = ctk.CTkLabel(self.page, text='Произведено молока', anchor=tk.S,
                                       font=('Arial', 14), wraplength=130)
            self.label2.grid(row=0, column=1, padx=(20, 0), pady=(10, 0))

            self.label3 = ctk.CTkLabel(self.page, text='Производственная себестоимость молока', anchor=tk.S,
                                       font=('Arial', 14), wraplength=130)
            self.label3.grid(row=0, column=2, padx=(20, 0), pady=(10, 0))

            self.label4 = ctk.CTkLabel(self.page, text='Реализовано молока', anchor=tk.S,
                                       font=('Arial', 14), wraplength=130)
            self.label4.grid(row=0, column=3, padx=(20, 0), pady=(10, 0))

            self.label5 = ctk.CTkLabel(self.page, text='Полная себестоимость реализованного молока', anchor=tk.S,
                                       font=('Arial', 14), wraplength=130)
            self.label5.grid(row=0, column=4, padx=(20, 0), pady=(10, 0))

            self.label6 = ctk.CTkLabel(self.page, text='Выручка от реализации молока', anchor=tk.S,
                                       font=('Arial', 14), wraplength=130)
            self.label6.grid(row=0, column=5, padx=(20, 0), pady=(10, 0))

            self.label7 = ctk.CTkLabel(self.page, text='Государственная поддержка молочной отрасли', anchor=tk.S,
                                       font=('Arial', 14), wraplength=130)
            self.label7.grid(row=0, column=6, padx=(20, 0), pady=(10, 0))

            self.label8 = ctk.CTkLabel(self.page, text='Организация', anchor=tk.S,
                                       font=('Arial', 14), wraplength=130)
            self.label8.grid(row=0, column=7, padx=(20, 0), pady=(10, 0))

            self.combobox_years = ctk.CTkComboBox(self.page, width=70, values=AVAILABLE_YEARS, state='readonly',
                                                  command=self.combobox_activate)
            self.combobox_years.grid(row=1, column=0, padx=(20, 0), pady=(0, 0))
            self.combobox_years.set(self.table_row_values[0])

            self.entry2 = ctk.CTkEntry(self.page, width=100)
            self.entry2.grid(row=1, column=1, padx=(20, 0), pady=(0, 0))
            self.entry2.insert(0, self.table_row_values[1])

            self.entry3 = ctk.CTkEntry(self.page, width=100)
            self.entry3.grid(row=1, column=2, padx=(20, 0), pady=(0, 0))
            self.entry3.insert(0, self.table_row_values[2])

            self.entry4 = ctk.CTkEntry(self.page, width=100)
            self.entry4.grid(row=1, column=3, padx=(20, 0), pady=(0, 0))
            self.entry4.insert(0, self.table_row_values[3])

            self.entry5 = ctk.CTkEntry(self.page, width=100)
            self.entry5.grid(row=1, column=4, padx=(20, 0), pady=(0, 0))
            self.entry5.insert(0, self.table_row_values[4])

            self.entry6 = ctk.CTkEntry(self.page, width=100)
            self.entry6.grid(row=1, column=5, padx=(20, 0), pady=(0, 0))
            self.entry6.insert(0, self.table_row_values[5])

            self.entry7 = ctk.CTkEntry(self.page, width=100)
            self.entry7.grid(row=1, column=6, padx=(20, 0), pady=(0, 0))
            self.entry7.insert(0, self.table_row_values[6])

            self.combobox = ctk.CTkComboBox(self.page, width=160, state='readonly')
            self.combobox.grid(row=1, column=7, padx=(20, 0), pady=(0, 0))
            self.combobox.set(self.table_row_values[-1])
            self.combobox_activate(0)

            self.edit_btn = ctk.CTkButton(self.page, width=80, text='Изменить', command=self.open_agree)
            self.edit_btn.grid(row=2, column=8, padx=(20, 7), pady=(10, 7))

    def combobox_activate(self, temp):
        self.db.c.execute(f'''SELECT nazvanie FROM organization WHERE god = {self.combobox_years.get()} 
                              ORDER BY nazvanie''')
        values = self.db.c.fetchall()
        for i in range(len(values)):
            values[i] = str(*values[i])
        self.combobox.configure(values=values)
        if temp:
            self.combobox.set('')

    def update_data(self):
        try:
            if self.table in 'Субъекты':
                string = self.entry1.get()
                string = string.strip()
                if len(string) == 0:
                    raise Error('Поля не должны быть пустыми')
                self.db.c.execute(
                    f'''UPDATE subject SET nazvanie='{string}' WHERE id={self.table_row_values[0]}''')
                self.db.conn.commit()
            elif self.table in 'Зоны':
                string = self.entry1.get()
                string = string.strip()
                if len(string) == 0:
                    raise Error('Поля не должны быть пустыми')
                self.db.c.execute(f'''SELECT id FROM subject WHERE nazvanie='{self.combobox.get()}' ''')
                fk = self.db.c.fetchall()[0][0]
                self.db.c.execute(
                    f'''UPDATE zona SET nazvanie='{string}', id_subject={fk}
                    WHERE id={self.table_row_values[0]}''')
                self.db.conn.commit()
            elif self.table in 'Районы':
                string = self.entry1.get()
                string = string.strip()
                if len(string) == 0:
                    raise Error('Поля не должны быть пустыми')
                self.db.c.execute(f'''SELECT id FROM zona WHERE nazvanie='{self.combobox.get()}' ''')
                fk = self.db.c.fetchall()[0][0]
                self.db.c.execute(
                    f'''UPDATE raion SET nazvanie='{string}', id_zona={fk}
                    WHERE id={self.table_row_values[0]}''')
                self.db.conn.commit()
            elif self.table in 'Организации':
                string = self.entry2.get()
                string = string.strip()
                if len(string) == 0:
                    raise Error('Поля не должны быть пустыми')
                self.db.c.execute(f'''SELECT id FROM raion WHERE nazvanie='{self.combobox.get()}' ''')
                fk = self.db.c.fetchall()[0][0]
                self.db.c.execute(
                    f'''UPDATE organization SET god={self.entry1.get()}, nazvanie='{string}', 
                    ploshad_selskoxozyastvennih_ugodiy={self.entry3.get()}, id_raion={fk}
                    WHERE id={self.table_row_values[0]}''')
                self.db.conn.commit()
            elif self.table in 'Данные по коровам':
                self.db.c.execute(f'''SELECT id FROM organization WHERE nazvanie='{self.table_row_values[-1]}' AND
                                      god = {self.table_row_values[0]}''')
                fk_old = self.db.c.fetchall()[0][0]
                self.db.c.execute(f'''SELECT id FROM organization WHERE nazvanie='{self.combobox.get()}' AND
                                      god = {self.combobox_years.get()}''')
                fk_new = self.db.c.fetchall()[0][0]
                self.db.c.execute(
                    f'''UPDATE cow SET god={self.combobox_years.get()}, srednegodovoe_pogolovie={self.entry2.get()},
                    zatrati_na_molochnoe_stado={self.entry3.get()}, priplod={self.entry4.get()},
                    id_organization={fk_new} WHERE god={self.table_row_values[0]} 
                    AND id_organization={fk_old}''')
                self.db.conn.commit()
            elif self.table in 'Данные по молоку':
                self.db.c.execute(f'''SELECT id FROM organization WHERE nazvanie='{self.table_row_values[-1]}' AND
                                      god = {self.table_row_values[0]} ''')
                fk_old = self.db.c.fetchall()[0][0]
                self.db.c.execute(f'''SELECT id FROM organization WHERE nazvanie='{self.combobox.get()}' AND
                                      god = {self.combobox_years.get()}''')
                fk_new = self.db.c.fetchall()[0][0]
                self.db.c.execute(
                    f'''UPDATE milk SET god={self.combobox_years.get()}, proizvedeno_moloka={self.entry2.get()},
                                proizvodstvennaya_sebestoimost_moloka={self.entry3.get()}, 
                                realizovano_moloka={self.entry4.get()}, 
                                polnaya_sebestoimost_realizovanogo_moloka={self.entry5.get()},
                                virychka_ot_realizacii_moloka={self.entry6.get()},
                                gosudarstvennaya_podderska_molochnoy_otrasli={self.entry7.get()},
                                id_organization={fk_new} WHERE god={self.table_row_values[0]} 
                                AND id_organization={fk_old}''')
                self.db.conn.commit()
        except (sqlite3.OperationalError, sqlite3.IntegrityError, IndexError):
            raise Error('Введены неверные значения')
        else:
            pass

    def open_agree(self):
        Agree(self.handle_agree_result)

    def handle_agree_result(self, flag):
        if flag:
            self.update_data()
            self.app.refresh_years()
            self.on_closing()


class DeleteData(ctk.CTk):
    def __init__(self, table, table_row_values):
        super().__init__()
        self.db = db
        self.table = table
        self.table_row_values = table_row_values
        self.app = app
        self.init_main()

    def init_main(self):
        Agree(self.handle_agree_result, table=self.table, table_row_values=self.table_row_values)

    def handle_agree_result(self, flag):
        if flag:
            self.app.refresh_years()
            if self.table in 'Данные по молоку':
                self.db.c.execute(f'''SELECT id from organization WHERE nazvanie='{self.table_row_values[-1]}' AND
                                      god = {self.table_row_values[0]}''')
                pk = self.db.c.fetchall()[0][0]
                self.db.c.execute(f'''DELETE FROM {CONSTANTS[self.table]} WHERE god = {self.table_row_values[0]} AND
                                      id_organization = {pk}''')
                self.db.c.execute(f'''DELETE FROM cow WHERE god = {self.table_row_values[0]} AND
                                                      id_organization = {pk}''')
                self.db.conn.commit()
            elif self.table in 'Данные по коровам':
                self.db.c.execute(f'''SELECT id from organization WHERE nazvanie='{self.table_row_values[-1]}' AND
                                      god = {self.table_row_values[0]}''')
                pk = self.db.c.fetchall()[0][0]
                self.db.c.execute(f'''DELETE FROM {CONSTANTS[self.table]} WHERE god = {self.table_row_values[0]} AND
                                                      id_organization = {pk}''')
                self.db.c.execute(f'''DELETE FROM milk WHERE god = {self.table_row_values[0]} AND
                                                                      id_organization = {pk}''')
                self.db.conn.commit()
            else:
                if self.table in 'Субъекты':
                    self.db.c.execute(f'''SELECT * FROM zona WHERE id_subject = {self.table_row_values[0]}''')
                    if len(self.db.c.fetchall()) != 0:
                        raise Error('Необходимо удалить связанные данные')
                    self.db.c.execute(f'''DELETE FROM {CONSTANTS[self.table]} WHERE id = {self.table_row_values[0]}''')
                    self.db.conn.commit()
                elif self.table in 'Зоны':
                    self.db.c.execute(f'''SELECT * FROM raion WHERE id_zona = {self.table_row_values[0]}''')
                    if len(self.db.c.fetchall()) != 0:
                        raise Error('Необходимо удалить связанные данные')
                    self.db.c.execute(f'''DELETE FROM {CONSTANTS[self.table]} WHERE id = {self.table_row_values[0]}''')
                    self.db.conn.commit()
                elif self.table in 'Районы':
                    self.db.c.execute(f'''SELECT * FROM organization WHERE id_raion = {self.table_row_values[0]}''')
                    if len(self.db.c.fetchall()) != 0:
                        raise Error('Необходимо удалить связанные данные')
                    self.db.c.execute(f'''DELETE FROM {CONSTANTS[self.table]} WHERE id = {self.table_row_values[0]}''')
                    self.db.conn.commit()
                elif self.table in 'Организации':
                    self.db.c.execute(f'''SELECT * FROM cow WHERE id_organization = {self.table_row_values[0]}''')
                    if len(self.db.c.fetchall()) != 0:
                        raise Error('Необходимо удалить связанные данные')
                    self.db.c.execute(f'''DELETE FROM {CONSTANTS[self.table]} WHERE id = {self.table_row_values[0]}''')
                    self.db.conn.commit()


class InputValue(ctk.CTkToplevel):
    def __init__(self):
        super().__init__()
        self.title('Параметры запроса')
        self.resizable(False, False)
        window_width = 300
        window_height = 200
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        center_x = int(screen_width / 2 - window_width / 2)
        center_y = int(screen_height / 2 - window_height / 2)
        self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
        self.grab_set()
        self.app = app
        self.db = db
        self.years = AVAILABLE_YEARS

    def init_entry1(self):
        self.geometry('410x170')
        self.logo1 = ctk.CTkLabel(self, text='Среднегодовой удой', font=('Arial', 14), wraplength=110, anchor='s')
        self.logo1.grid(row=0, column=0, padx=(20, 0), pady=(15, 5))
        self.logo2 = ctk.CTkLabel(self, text='Уровень среднегодового удоя', font=('Arial', 14), wraplength=110,
                                  anchor='s')
        self.logo2.grid(row=0, column=1, padx=(10, 0), pady=(15, 5))
        self.logo3 = ctk.CTkLabel(self, text='Год', font=('Arial', 14), wraplength=110, anchor='s')
        self.logo3.grid(row=0, column=2, columnspan=2, padx=(25, 0), pady=(15, 5))
        self.combobox = ctk.CTkComboBox(self, width=60, values=['>', '>=', '<', '<=', '='], state='readonly')
        self.combobox.grid(row=1, column=0, padx=(20, 0), pady=(10, 0), sticky='s')
        self.combobox.set('>')
        self.combobox1 = ctk.CTkComboBox(self, values=['Среднее значение'])
        self.combobox1.grid(row=1, column=1, padx=(10, 0), pady=(10, 0), sticky='s')
        self.combobox1.set('')
        self.combobox2 = ctk.CTkComboBox(self, width=90, values=self.years, state='readonly')
        self.combobox2.grid(row=1, column=2, columnspan=2, padx=(25, 0), pady=(10, 0), sticky='s')
        self.combobox2.set('2022')
        self.btn_ok = ctk.CTkButton(self, width=85, text='Применить', command=self.send_value1)
        self.btn_ok.grid(row=2, column=3, columnspan=2, padx=(7, 7), pady=(30, 7), sticky='e')
        self.btn_cancel = ctk.CTkButton(self, width=85, text='Отмена', command=self.destroy)
        self.btn_cancel.grid(row=2, column=1, columnspan=2, padx=(105, 0), pady=(30, 7), sticky='e')

    def send_value1(self):
        if self.app.segments_btn.get() not in 'Отчеты':
            return
        if not self.combobox1.get().isdigit():
            if self.combobox1.get() not in 'Среднее значение':
                try:
                    check = float(self.combobox1.get())
                except ValueError:
                    raise Error('Введено неверное значение')
                else:
                    pass
        if self.combobox1.get() == '':
            raise Error('Заполнены не все поля')
        elif '>=' in self.combobox.get():
            self.app.execute_btn1(lambda x, y: x >= y, '>=', self.combobox1.get(), int(self.combobox2.get()))
        elif '<=' in self.combobox.get():
            self.app.execute_btn1(lambda x, y: x <= y, '<=', self.combobox1.get(), int(self.combobox2.get()))
        elif '<' in self.combobox.get():
            self.app.execute_btn1(lambda x, y: x < y, '<', self.combobox1.get(), int(self.combobox2.get()))
        elif '>' in self.combobox.get():
            self.app.execute_btn1(lambda x, y: x > y, '>', self.combobox1.get(), int(self.combobox2.get()))
        elif '=' in self.combobox.get():
            self.app.execute_btn1(lambda x, y: x == y, '=', self.combobox1.get(), int(self.combobox2.get()))
        self.destroy()

    def init_entry2(self):
        self.geometry('325x170')
        self.logo1 = ctk.CTkLabel(self, text='Поголовье молочного стада', font=('Arial', 14), wraplength=110,
                                  anchor='s')
        self.logo1.grid(row=0, column=0, padx=(20, 0), pady=(15, 5))
        self.logo2 = ctk.CTkLabel(self, text='Количество голов', font=('Arial', 14), wraplength=110,
                                  anchor='s')
        self.logo2.grid(row=0, column=1, padx=(20, 0), pady=(15, 5))
        self.logo3 = ctk.CTkLabel(self, text='Год', font=('Arial', 14), wraplength=110, anchor='s')
        self.logo3.grid(row=0, column=2, columnspan=2, padx=(20, 0), pady=(15, 5))
        self.combobox = ctk.CTkComboBox(self, width=60, values=['>', '>=', '<', '<=', '='], state='readonly')
        self.combobox.grid(row=1, column=0, padx=(20, 0), pady=(10, 0), sticky='s')
        self.combobox.set('>')
        self.entry = ctk.CTkEntry(self, width=60)
        self.entry.grid(row=1, column=1, padx=(20, 0), pady=(10, 0), sticky='s')
        self.combobox2 = ctk.CTkComboBox(self, width=90, values=self.years, state='readonly')
        self.combobox2.grid(row=1, column=2, columnspan=2, padx=(20, 0), pady=(10, 0), sticky='s')
        self.combobox2.set('2022')
        self.btn_ok = ctk.CTkButton(self, width=85, text='Применить', command=self.send_value2)
        self.btn_ok.grid(row=2, column=3, columnspan=2, padx=(7, 7), pady=(30, 7), sticky='e')
        self.btn_cancel = ctk.CTkButton(self, width=85, text='Отмена', command=self.destroy)
        self.btn_cancel.grid(row=2, column=1, columnspan=2, padx=(53, 0), pady=(30, 7), sticky='e')

    def send_value2(self):
        if self.app.segments_btn.get() not in 'Отчеты':
            return
        elif self.entry.get() == '':
            raise Error('Заполнены не все поля')
        elif '>=' in self.combobox.get():
            self.app.execute_btn2(lambda x, y: x >= y, '>=', int(self.entry.get()), int(self.combobox2.get()))
        elif '<=' in self.combobox.get():
            self.app.execute_btn2(lambda x, y: x <= y, '<=', int(self.entry.get()), int(self.combobox2.get()))
        elif '<' in self.combobox.get():
            self.app.execute_btn2(lambda x, y: x < y, '<', int(self.entry.get()), int(self.combobox2.get()))
        elif '>' in self.combobox.get():
            self.app.execute_btn2(lambda x, y: x > y, '>', int(self.entry.get()), int(self.combobox2.get()))
        elif '=' in self.combobox.get():
            self.app.execute_btn2(lambda x, y: x == y, '=', int(self.entry.get()), int(self.combobox2.get()))
        self.destroy()

    def init_entry3(self):
        self.geometry('395x170')
        self.logo1 = ctk.CTkLabel(self, text='Среднегодовой удой', font=('Arial', 14), wraplength=110,
                                  anchor='s')
        self.logo1.grid(row=0, column=0, padx=(20, 0), pady=(15, 5))
        self.logo2 = ctk.CTkLabel(self, text='Уровень среднегодового удоя', font=('Arial', 14), wraplength=110,
                                  anchor='s')
        self.logo2.grid(row=0, column=1, padx=(10, 0), pady=(15, 5))
        self.logo3 = ctk.CTkLabel(self, text='Год', font=('Arial', 14), wraplength=110, anchor='s')
        self.logo3.grid(row=0, column=2, columnspan=2, padx=(25, 0), pady=(15, 5))
        self.combobox = ctk.CTkComboBox(self, width=60, values=['>', '>=', '<', '<=', '='], state='readonly')
        self.combobox.grid(row=1, column=0, padx=(25, 0), pady=(10, 0), sticky='s')
        self.combobox.set('>')
        self.entry = ctk.CTkEntry(self, width=60)
        self.entry.grid(row=1, column=1, padx=(10, 0), pady=(10, 0), sticky='s')
        self.combobox2 = ctk.CTkComboBox(self, width=97, values=self.years, state='readonly')
        self.combobox2.grid(row=1, column=2, columnspan=2, padx=(25, 0), pady=(10, 0), sticky='s')
        self.combobox2.set('2022')
        self.btn_ok = ctk.CTkButton(self, width=85, text='Применить', command=self.send_value3)
        self.btn_ok.grid(row=2, column=3, columnspan=2, padx=(7, 7), pady=(30, 7), sticky='e')
        self.btn_cancel = ctk.CTkButton(self, width=85, text='Отмена', command=self.destroy)
        self.btn_cancel.grid(row=2, column=1, columnspan=2, padx=(90, 0), pady=(30, 7), sticky='e')

    def send_value3(self):
        if self.app.segments_btn.get() not in 'Отчеты':
            return
        elif self.entry.get() == '':
            raise Error('Заполнены не все поля')
        elif '<=' in self.combobox.get():
            self.app.execute_btn3(lambda x, y: x <= y, '<=', float(self.entry.get()), int(self.combobox2.get()))
        elif '>=' in self.combobox.get():
            self.app.execute_btn3(lambda x, y: x >= y, '>=', float(self.entry.get()), int(self.combobox2.get()))
        elif '<' in self.combobox.get():
            self.app.execute_btn3(lambda x, y: x < y, '<', float(self.entry.get()), int(self.combobox2.get()))
        elif '>' in self.combobox.get():
            self.app.execute_btn3(lambda x, y: x > y, '>', float(self.entry.get()), int(self.combobox2.get()))
        elif '=' in self.combobox.get():
            self.app.execute_btn3(lambda x, y: x == y, '=', float(self.entry.get()), int(self.combobox2.get()))
        self.destroy()

    def init_entry4(self):
        self.geometry('325x170')
        self.logo1 = ctk.CTkLabel(self, text='Поголовье молочного стада', font=('Arial', 14), wraplength=110,
                                  anchor='s')
        self.logo1.grid(row=0, column=0, padx=(20, 0), pady=(15, 5))
        self.logo2 = ctk.CTkLabel(self, text='Количество голов', font=('Arial', 14), wraplength=110,
                                  anchor='s')
        self.logo2.grid(row=0, column=1, padx=(20, 0), pady=(15, 5))
        self.logo3 = ctk.CTkLabel(self, text='Год', font=('Arial', 14), wraplength=110, anchor='s')
        self.logo3.grid(row=0, column=2, columnspan=2, padx=(20, 0), pady=(15, 5))
        self.combobox = ctk.CTkComboBox(self, width=60, values=['>', '>=', '<', '<=', '='], state='readonly')
        self.combobox.grid(row=1, column=0, padx=(20, 0), pady=(10, 0), sticky='s')
        self.combobox.set('>')
        self.entry = ctk.CTkEntry(self, width=60)
        self.entry.grid(row=1, column=1, padx=(20, 0), pady=(10, 0), sticky='s')
        self.combobox2 = ctk.CTkComboBox(self, width=90, values=self.years, state='readonly')
        self.combobox2.grid(row=1, column=2, columnspan=2, padx=(20, 0), pady=(10, 0), sticky='s')
        self.combobox2.set('2022')
        self.btn_ok = ctk.CTkButton(self, width=85, text='Применить', command=self.send_value4)
        self.btn_ok.grid(row=2, column=3, columnspan=2, padx=(7, 7), pady=(30, 7), sticky='e')
        self.btn_cancel = ctk.CTkButton(self, width=85, text='Отмена', command=self.destroy)
        self.btn_cancel.grid(row=2, column=1, columnspan=2, padx=(53, 0), pady=(30, 7), sticky='e')

    def send_value4(self):
        if self.app.segments_btn.get() not in 'Отчеты':
            return
        elif self.entry.get() == '':
            raise Error('Заполнены не все поля')
        elif '>=' in self.combobox.get():
            self.app.execute_btn4(lambda x, y: x >= y, '>=', int(self.entry.get()), int(self.combobox2.get()))
        elif '<=' in self.combobox.get():
            self.app.execute_btn4(lambda x, y: x <= y, '<=', int(self.entry.get()), int(self.combobox2.get()))
        elif '<' in self.combobox.get():
            self.app.execute_btn4(lambda x, y: x < y, '<', int(self.entry.get()), int(self.combobox2.get()))
        elif '>' in self.combobox.get():
            self.app.execute_btn4(lambda x, y: x > y, '>', int(self.entry.get()), int(self.combobox2.get()))
        elif '=' in self.combobox.get():
            self.app.execute_btn4(lambda x, y: x == y, '=', int(self.entry.get()), int(self.combobox2.get()))
        self.destroy()

    def init_entry5(self):
        self.geometry('312x154')
        self.logo1 = ctk.CTkLabel(self, text='Сельскохозяйственные организации', font=('Arial', 14), wraplength=155,
                                  anchor=tk.CENTER)
        self.logo1.grid(row=0, column=0, columnspan=2, padx=(0, 0), pady=(15, 5))
        self.combobox = ctk.CTkComboBox(self, width=150, values=['Рентабельные', 'Нерентабельные'], state='readonly')
        self.combobox.grid(row=1, column=0, padx=(20, 0), pady=(10, 0), sticky='s')
        self.combobox.set('Рентабельные')
        self.logo2 = ctk.CTkLabel(self, text='Год', font=('Arial', 14), wraplength=110, anchor='s')
        self.logo2.grid(row=0, column=1, columnspan=2, padx=(20, 0), pady=(15, 5))
        self.combobox2 = ctk.CTkComboBox(self, width=90, values=self.years, state='readonly')
        self.combobox2.grid(row=1, column=1, columnspan=2, padx=(20, 0), pady=(10, 0), sticky='s')
        self.combobox2.set('2022')
        self.btn_ok = ctk.CTkButton(self, width=85, text='Применить', command=self.send_value5)
        self.btn_ok.grid(row=2, column=2, columnspan=2, padx=(7, 7), pady=(30, 7), sticky='e')
        self.btn_cancel = ctk.CTkButton(self, width=85, text='Отмена', command=self.destroy)
        self.btn_cancel.grid(row=2, column=0, columnspan=2, padx=(130, 0), pady=(30, 7), sticky='e')

    def send_value5(self):
        if self.app.segments_btn.get() not in 'Отчеты':
            return
        elif self.combobox.get() in 'Рентабельные':
            self.app.execute_btn5(lambda x, y: x >= y, 'рентабельных', int(self.combobox2.get()))
        elif self.combobox.get() in 'Нерентабельные':
            self.app.execute_btn5(lambda x, y: x < y, 'нерентабельных', int(self.combobox2.get()))
        self.destroy()


class Grouping(ctk.CTkToplevel):
    def __init__(self):
        super().__init__()
        self.title('Параметры группировки')
        self.resizable(False, False)
        self.transient(app)
        self.app = app
        self.db = db
        window_width = 300
        window_height = 150
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        center_x = int(screen_width / 2 - window_width / 2)
        center_y = int(screen_height / 2 - window_height / 2)
        self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
        self.grab_set()

    def init_main(self, number):
        validate_cmd = self.register(self.validate_input)

        self.logo2 = ctk.CTkLabel(self, text='Количество групп', wraplength=100, font=('arial', 14),
                                  anchor=tk.CENTER)
        self.logo2.grid(row=2, column=0, padx=(15, 0), pady=(15, 0), sticky='w')
        self.entry2 = ctk.CTkEntry(self, width=50, font=('arial', 14), validate='key',
                                   validatecommand=(validate_cmd, '%P'))
        self.entry2.grid(row=2, column=1, padx=(15, 0), pady=(15, 0), sticky='w')
        self.checkbox = ctk.CTkCheckBox(self, text='По формуле\n Стерджеса', onvalue=1, offvalue=0,
                                        command=self.insert_sturges, font=('arial', 13))
        self.checkbox.grid(row=2, column=2, padx=(15, 0), pady=(15, 0), sticky='w')
        self.logo3 = ctk.CTkLabel(self, text='Год', wraplength=100, font=('arial', 14),
                                  anchor=tk.CENTER)
        self.logo3.grid(row=0, column=0, padx=(15, 0), pady=(15, 0), sticky='nsew')
        self.combobox = ctk.CTkComboBox(self, width=70, values=AVAILABLE_YEARS, state='readonly',
                                        command=self.insert_sturges)
        self.combobox.grid(row=0, column=1, columnspan=2, padx=(15, 0), pady=(15, 0), sticky='w')
        self.combobox.set(AVAILABLE_YEARS[0])
        self.btn_ok = ctk.CTkButton(self, width=85, text='Применить', command=lambda: self.group_data(number))
        self.btn_ok.place(x=210, y=117)
        self.btn_cancel = ctk.CTkButton(self, width=85, text='Отмена', command=self.destroy)
        self.btn_cancel.place(x=120, y=117)

    def insert_sturges(self, event=None):
        if self.checkbox.get():
            self.entry2.configure(state=tk.NORMAL)
            self.db.c.execute(f'''SELECT id FROM organization WHERE god = {int(self.combobox.get())}''')
            count_org = len(self.db.c.fetchall())
            self.entry2.delete(0, tk.END)
            self.entry2.insert(0, 1 + int(math.log(count_org, 2)))
            self.entry2.configure(state=tk.DISABLED)
        else:
            self.entry2.configure(state=tk.NORMAL)
            self.entry2.delete(0, tk.END)

    def validate_input(self, new_text):
        return len(new_text) <= 2

    def group_data(self, number):
        groups_count = int(self.entry2.get())
        god = int(self.combobox.get())
        if number == 0:
            _interval = analytic.make_calculations(VALUES_CB_CALCULATE[5], god)
        elif number == 1:
            _interval = analytic.make_calculations(VALUES_CB_CALCULATE[0], god)
        m = _interval[1][0][1]
        for i in _interval[1]:
            m = int(max(i[1], m))
        interval = m // groups_count
        self.destroy()
        column_names, values = analytic.grouping(interval, groups_count, number, god)
        table = GROUP_MODULE_TITLES[number]
        Table(table, column_names, god, values)


class FindData(ctk.CTkToplevel):
    def __init__(self):
        super().__init__()
        self.title('Поиск')
        self.resizable(False, False)
        window_width = 300
        window_height = 200
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        center_x = int(screen_width / 2 - window_width / 2)
        center_y = int(screen_height / 2 - window_height / 2)
        self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
        self.transient(app)


class ImportData(ctk.CTkToplevel):
    # Соответствие английских названий столбцов полям таблиц cow / milk.
    # Ключ — имя столбца в Excel, значение — (таблица, поле в БД)
    COW_FIELDS = {
        'srednegodovoe_pogolovie': 'srednegodovoe_pogolovie',
        'zatrati_na_molochnoe_stado': 'zatrati_na_molochnoe_stado',
        'priplod': 'priplod',
    }
    MILK_FIELDS = {
        'proizvedeno_moloka': 'proizvedeno_moloka',
        'proizvodstvennaya_sebestoimost_moloka': 'proizvodstvennaya_sebestoimost_moloka',
        'realizovano_moloka': 'realizovano_moloka',
        'polnaya_sebestoimost_realizovanogo_moloka': 'polnaya_sebestoimost_realizovanogo_moloka',
        'virychka_ot_realizacii_moloka': 'virychka_ot_realizacii_moloka',
        'gosudarstvennaya_podderska_molochnoy_otrasli': 'gosudarstvennaya_podderska_molochnoy_otrasli',
    }
    # Обязательные столбцы, которые должны присутствовать в файле
    REQUIRED_COLUMNS = ('id_organization', 'srednegodovoe_pogolovie', 'zatrati_na_molochnoe_stado',
                        'priplod', 'proizvedeno_moloka', 'proizvodstvennaya_sebestoimost_moloka',
                        'realizovano_moloka', 'polnaya_sebestoimost_realizovanogo_moloka',
                        'virychka_ot_realizacii_moloka')

    def __init__(self):
        super().__init__()
        self.title('Импорт данных')
        window_width = 420
        window_height = 320
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        center_x = int(screen_width / 2 - window_width / 2)
        center_y = int(screen_height / 2 - window_height / 2)
        self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
        self.resizable(False, False)
        self.transient(app)
        self.app = app
        self.db = db
        self.file_path = None
        self.protocol("WM_DELETE_WINDOW", self.on_closing)  # при закрытии окна вызываем функцию
        self.init_main()

    def on_closing(self):  # удаляем окно из словаря с открытыми окнами
        try:
            del OPENED_TOPLEVEL_WINDOW['Импорт']
        except KeyError:
            pass
        self.destroy()

    def init_main(self):
        self.label = ctk.CTkLabel(self, text='Импорт данных по молоку и коровам из Excel',
                                  anchor=tk.CENTER, font=('Arial', 16), wraplength=380)
        self.label.grid(row=0, column=0, columnspan=2, padx=20, pady=(20, 5), sticky='ew')
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self.info_label = ctk.CTkLabel(
            self,
            text='Данные добавляются за указанный год. Организации, указанные в файле,\n'
                 'должны быть заранее добавлены в таблицу "Организации" за этот же год.',
            anchor=tk.CENTER, font=('Arial', 12), wraplength=380, text_color='#555555')
        self.info_label.grid(row=1, column=0, columnspan=2, padx=20, pady=(0, 10), sticky='ew')

        self.year_label = ctk.CTkLabel(self, text='Год', anchor=tk.CENTER, font=('Arial', 14))
        self.year_label.grid(row=2, column=0, padx=(20, 0), pady=(5, 0), sticky='e')

        self.year_entry = ctk.CTkEntry(self, width=90, justify='center')
        self.year_entry.grid(row=2, column=1, padx=(10, 20), pady=(5, 0), sticky='w')

        self.example_btn = ctk.CTkButton(self, text='Показать пример', anchor=tk.CENTER,
                                         command=self.open_example)
        self.example_btn.grid(row=3, column=0, columnspan=2, padx=20, pady=(20, 5))

        self.choose_btn = ctk.CTkButton(self, text='Выбрать файл Excel', anchor=tk.CENTER,
                                        command=self.choose_file)
        self.choose_btn.grid(row=4, column=0, columnspan=2, padx=20, pady=(5, 5))

        self.file_label = ctk.CTkLabel(self, text='Файл не выбран', anchor=tk.CENTER,
                                       font=('Arial', 12), wraplength=380, text_color='#777777')
        self.file_label.grid(row=5, column=0, columnspan=2, padx=20, pady=(0, 5), sticky='ew')

        self.import_btn = ctk.CTkButton(self, text='Импортировать', anchor=tk.CENTER,
                                        command=self.start_import, state=tk.DISABLED)
        self.import_btn.grid(row=6, column=0, columnspan=2, padx=20, pady=(5, 15))

    def open_example(self):
        if 'ПримерИмпорта' not in OPENED_TOPLEVEL_WINDOW:
            OPENED_TOPLEVEL_WINDOW['ПримерИмпорта'] = ImportExample()
        else:
            OPENED_TOPLEVEL_WINDOW['ПримерИмпорта'].focus()

    def choose_file(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("Книга Excel", "*.xlsx"), ("All files", "*.*")])
        if not file_path:
            return
        self.file_path = file_path
        self.file_label.configure(text=os.path.basename(file_path))
        self.import_btn.configure(state=tk.NORMAL)
        # Пытаемся определить год по имени файла (например, 2024.xlsx)
        if not self.year_entry.get().strip():
            name = os.path.splitext(os.path.basename(file_path))[0]
            digits = ''.join(ch for ch in name if ch.isdigit())
            if len(digits) == 4:
                self.year_entry.insert(0, digits)

    @staticmethod
    def _to_number(value):
        # Преобразует значение ячейки в число. Поддерживает запятую как разделитель.
        if value is None or (isinstance(value, str) and value.strip() == ''):
            raise ValueError('пустое значение')
        if isinstance(value, (int, float)):
            return float(value)
        text = str(value).strip().replace(' ', '').replace('\xa0', '').replace(',', '.')
        return float(text)

    def start_import(self):
        # 1. Проверяем год
        year_text = self.year_entry.get().strip()
        if not year_text.isdigit() or len(year_text) != 4:
            raise Error('Укажите корректный год (4 цифры)')
        year = int(year_text)

        # 2. Открываем файл
        try:
            wb = load_workbook(filename=self.file_path, read_only=True, data_only=True)
        except FileNotFoundError:
            raise Error('Файл не найден')
        except PermissionError:
            raise Error('Закройте файл в Excel и повторите')
        except Exception:
            raise Error('Не удалось открыть файл. Убедитесь, что это файл .xlsx')

        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
        wb.close()
        if not rows:
            raise Error('Файл пустой')

        # 3. Ищем строку с английскими названиями столбцов (заголовок)
        header_idx = None
        for i, row in enumerate(rows):
            cells = [str(c).strip() if c is not None else '' for c in row]
            if 'id_organization' in cells:
                header_idx = i
                header = cells
                break
        if header_idx is None:
            raise Error('Не найдена строка заголовков.\nПервый столбец должен называться '
                        '"id_organization". Нажмите "Показать пример"')

        # 4. Проверяем наличие обязательных столбцов
        col_index = {name: idx for idx, name in enumerate(header) if name}
        missing = [c for c in self.REQUIRED_COLUMNS if c not in col_index]
        if missing:
            raise Error('В файле отсутствуют обязательные столбцы:\n' + ', '.join(missing))

        data_rows = rows[header_idx + 1:]
        if not any(any(c is not None for c in r) for r in data_rows):
            raise Error('В файле нет данных для импорта')

        # 5. Обрабатываем строки
        inserted = 0
        errors = []
        skipped = 0
        for n, row in enumerate(data_rows, start=header_idx + 2):
            # пропускаем полностью пустые строки
            if not any(c is not None and str(c).strip() != '' for c in row):
                continue

            org_name = row[col_index['id_organization']]
            if org_name is None or str(org_name).strip() == '':
                errors.append(f'Строка {n}: не указана организация')
                continue
            org_name = str(org_name).strip()

            # Находим id организации за выбранный год
            self.db.c.execute(
                '''SELECT id FROM organization WHERE nazvanie = ? AND god = ?''',
                (org_name, year))
            found = self.db.c.fetchall()
            if not found:
                errors.append(f'Строка {n}: организация "{org_name}" не найдена за {year} год')
                continue
            org_id = found[0][0]

            # Проверяем, что данных за этот год для организации ещё нет
            self.db.c.execute('''SELECT 1 FROM cow WHERE id_organization = ? AND god = ?''',
                              (org_id, year))
            if self.db.c.fetchone() is not None:
                errors.append(f'Строка {n}: данные для "{org_name}" за {year} год уже существуют')
                skipped += 1
                continue

            # Преобразуем числовые поля
            try:
                cow_values = {}
                for col, field in self.COW_FIELDS.items():
                    cow_values[field] = self._to_number(row[col_index[col]])
                milk_values = {}
                for col, field in self.MILK_FIELDS.items():
                    if col in col_index:
                        raw = row[col_index[col]]
                        # государственная поддержка — необязательный столбец
                        if col == 'gosudarstvennaya_podderska_molochnoy_otrasli' and \
                                (raw is None or str(raw).strip() == ''):
                            milk_values[field] = 0.0
                        else:
                            milk_values[field] = self._to_number(raw)
                    else:
                        milk_values[field] = 0.0
            except ValueError:
                errors.append(f'Строка {n} ("{org_name}"): некорректное числовое значение')
                continue

            # Вставляем данные
            try:
                self.db.c.execute(
                    '''INSERT INTO cow(god, srednegodovoe_pogolovie, zatrati_na_molochnoe_stado,
                                       priplod, id_organization) VALUES (?, ?, ?, ?, ?)''',
                    (year, cow_values['srednegodovoe_pogolovie'],
                     cow_values['zatrati_na_molochnoe_stado'], cow_values['priplod'], org_id))
                self.db.c.execute(
                    '''INSERT INTO milk(god, proizvedeno_moloka, proizvodstvennaya_sebestoimost_moloka,
                                        realizovano_moloka, polnaya_sebestoimost_realizovanogo_moloka,
                                        virychka_ot_realizacii_moloka,
                                        gosudarstvennaya_podderska_molochnoy_otrasli, id_organization)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                    (year, milk_values['proizvedeno_moloka'],
                     milk_values['proizvodstvennaya_sebestoimost_moloka'],
                     milk_values['realizovano_moloka'],
                     milk_values['polnaya_sebestoimost_realizovanogo_moloka'],
                     milk_values['virychka_ot_realizacii_moloka'],
                     milk_values['gosudarstvennaya_podderska_molochnoy_otrasli'], org_id))
                inserted += 1
            except (sqlite3.OperationalError, sqlite3.IntegrityError):
                self.db.conn.rollback()
                errors.append(f'Строка {n} ("{org_name}"): ошибка записи в базу данных')
                continue

        self.db.conn.commit()
        self.app.refresh_years()

        ImportResult(inserted, skipped, errors)

    @staticmethod
    def export_template():
        # Создаёт и сохраняет шаблон Excel для импорта
        try:
            file_path = filedialog.asksaveasfilename(
                defaultextension=".xlsx",
                filetypes=[("Книга Excel", "*.xlsx"), ("All files", "*.*")],
                initialfile='Шаблон импорта')
            if not file_path:
                return
            wb = Workbook()
            ws = wb.active
            ws.title = 'Импорт'
            human = ['Организация', 'Средне-годовое поголовье (гол.)',
                     'Затраты на молочное стадо (тыс. руб.)', 'Приплод (гол.)',
                     'Произведено молока (ц)', 'Производственная себестоимость молока (тыс. руб.)',
                     'Реализовано молока (ц)', 'Полная себестоимость реализованного молока (тыс. руб.)',
                     'Выручка от реализации молока (тыс. руб.)',
                     'Государственная поддержка (тыс. руб.)']
            keys = ['id_organization', 'srednegodovoe_pogolovie', 'zatrati_na_molochnoe_stado',
                    'priplod', 'proizvedeno_moloka', 'proizvodstvennaya_sebestoimost_moloka',
                    'realizovano_moloka', 'polnaya_sebestoimost_realizovanogo_moloka',
                    'virychka_ot_realizacii_moloka', 'gosudarstvennaya_podderska_molochnoy_otrasli']
            ws.append(human)
            ws.append(keys)
            ws.append(['ООО "Пример"', 1000, 250000, 1200, 100000, 220000, 95000, 210000, 320000, 40000])
            for i in range(1, len(keys) + 1):
                ws.column_dimensions[chr(64 + i)].width = 30
            wb.save(file_path)
            os.startfile(file_path)
        except PermissionError:
            raise Error('Необходимо закрыть табличный редактор')


class ImportExample(ctk.CTkToplevel):
    def __init__(self):
        super().__init__()
        self.title('Пример данных для импорта')
        window_width = 760
        window_height = 470
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        center_x = int(screen_width / 2 - window_width / 2)
        center_y = int(screen_height / 2 - window_height / 2)
        self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
        self.resizable(False, False)
        self.transient(app)
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.init_main()

    def on_closing(self):
        try:
            del OPENED_TOPLEVEL_WINDOW['ПримерИмпорта']
        except KeyError:
            pass
        self.destroy()

    def init_main(self):
        title = ctk.CTkLabel(self, text='Как должен выглядеть файл Excel для импорта',
                             font=('Arial', 16), anchor=tk.CENTER)
        title.grid(row=0, column=0, padx=20, pady=(15, 5), sticky='ew')
        self.grid_columnconfigure(0, weight=1)

        info = ctk.CTkTextbox(self, width=720, height=150, wrap='word', font=('Arial', 13))
        info.grid(row=1, column=0, padx=20, pady=(0, 10), sticky='ew')
        info.insert('0.0',
            'Правила оформления файла:\n\n'
            '1. Год, за который добавляются данные, указывается в окне импорта (по умолчанию '
            'определяется по имени файла, например 2024.xlsx → 2024).\n'
            '2. Первая строка — это понятные человеку заголовки (любой текст), вторая строка — '
            'технические названия столбцов на латинице (см. таблицу ниже). Импорт ориентируется '
            'именно на строку с названием "id_organization".\n'
            '3. Каждая последующая строка — данные одной организации за указанный год.\n'
            '4. Организация в столбце "id_organization" указывается по наименованию и должна быть '
            'заранее добавлена в таблицу "Организации" за этот же год.\n'
            '5. Числовые поля могут содержать дробную часть (разделитель — точка или запятая).\n'
            '6. Столбец "gosudarstvennaya_podderska_molochnoy_otrasli" необязателен — если его нет '
            'или он пуст, значение принимается равным 0.')
        info.configure(state=tk.DISABLED)

        # Таблица-пример
        columns = ('col', 'desc', 'example')
        tree = ttk.Treeview(self, columns=columns, height=9, show='headings')
        tree.heading('col', text='Название столбца (2-я строка)')
        tree.heading('desc', text='Что содержит')
        tree.heading('example', text='Пример')
        tree.column('col', width=320, anchor=tk.W)
        tree.column('desc', width=300, anchor=tk.W)
        tree.column('example', width=100, anchor=tk.CENTER)
        tree.tag_configure('odd', background='#ededed')
        tree.tag_configure('even', background='white')

        example_rows = [
            ('id_organization', 'Наименование организации', 'ООО "Мана"'),
            ('srednegodovoe_pogolovie', 'Средне-годовое поголовье (гол.)', '1181'),
            ('zatrati_na_molochnoe_stado', 'Затраты на молочное стадо (тыс. руб.)', '454314'),
            ('priplod', 'Приплод (гол.)', '1585'),
            ('proizvedeno_moloka', 'Произведено молока (ц)', '128364.2'),
            ('proizvodstvennaya_sebestoimost_moloka', 'Производств. себестоимость молока (тыс. руб.)', '408883'),
            ('realizovano_moloka', 'Реализовано молока (ц)', '123714.2'),
            ('polnaya_sebestoimost_realizovanogo_moloka', 'Полная себестоимость реализ. молока (тыс. руб.)', '394085'),
            ('virychka_ot_realizacii_moloka', 'Выручка от реализации молока (тыс. руб.)', '459457'),
            ('gosudarstvennaya_podderska_molochnoy_otrasli', 'Гос. поддержка отрасли (тыс. руб.), необязательно', '40000'),
        ]
        for i, r in enumerate(example_rows):
            tree.insert('', tk.END, values=r, tags=('even' if i % 2 else 'odd',))
        tree.grid(row=2, column=0, padx=20, pady=(0, 10), sticky='ew')

        template_btn = ctk.CTkButton(self, text='Сохранить шаблон Excel', anchor=tk.CENTER,
                                     command=ImportData.export_template)
        template_btn.grid(row=3, column=0, padx=20, pady=(0, 15))


class ImportResult(ctk.CTkToplevel):
    def __init__(self, inserted, skipped, errors):
        super().__init__()
        self.title('Результат импорта')
        window_width = 460
        window_height = 360
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        center_x = int(screen_width / 2 - window_width / 2)
        center_y = int(screen_height / 2 - window_height / 2)
        self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
        self.resizable(False, False)
        self.transient(app)
        self.grab_set()
        self.init_main(inserted, skipped, errors)

    def init_main(self, inserted, skipped, errors):
        if errors:
            head = f'Импорт завершён с замечаниями'
        else:
            head = 'Импорт успешно завершён'
        title = ctk.CTkLabel(self, text=head, font=('Arial', 16), anchor=tk.CENTER)
        title.grid(row=0, column=0, padx=20, pady=(15, 5), sticky='ew')
        self.grid_columnconfigure(0, weight=1)

        summary = ctk.CTkLabel(
            self,
            text=f'Добавлено организаций: {inserted}\n'
                 f'Пропущено (уже существуют): {skipped}\n'
                 f'Ошибок: {len(errors)}',
            font=('Arial', 14), anchor=tk.CENTER)
        summary.grid(row=1, column=0, padx=20, pady=(0, 10), sticky='ew')

        box = ctk.CTkTextbox(self, width=420, height=200, wrap='word', font=('Arial', 12))
        box.grid(row=2, column=0, padx=20, pady=(0, 10), sticky='ew')
        if errors:
            box.insert('0.0', 'Подробности:\n\n' + '\n'.join(errors))
        else:
            box.insert('0.0', 'Все строки успешно добавлены в базу данных.')
        box.configure(state=tk.DISABLED)

        close_btn = ctk.CTkButton(self, text='Закрыть', anchor=tk.CENTER, command=self.destroy)
        close_btn.grid(row=3, column=0, padx=20, pady=(0, 15))


class Agree(ctk.CTkToplevel):
    def __init__(self, callback, table=None, table_row_values=None):
        super().__init__()
        window_width = 200
        window_height = 100
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        center_x = int(screen_width / 2 - window_width / 2)
        center_y = int(screen_height / 2 - window_height / 2)
        self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
        self.resizable(False, False)
        self.title('Подтверждение')
        self.flag = False
        self.transient(app)
        self.table = table
        self.table_row_values = table_row_values
        self.grab_set()
        if self.table is None:
            self.init_main()
        else:
            self.delete_data()
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.callback = callback

    def on_closing(self):
        self.flag = False
        self.destroy()
        self.callback(self.flag)

    def init_main(self):
        self.label = ctk.CTkLabel(self, text='Вы уверены?', font=('Arial', 17), anchor=tk.CENTER)
        self.label.grid(row=0, column=0, columnspan=2, padx=(0, 0), pady=(15, 0), sticky='nsew')

        self.ok_btn = ctk.CTkButton(self, width=67, text='Да', command=self.handle_yes)
        self.ok_btn.grid(row=1, column=0, padx=(25, 0), pady=(20, 0))

        self.cancel_btn = ctk.CTkButton(self, width=67, text='Нет', command=self.handle_no)
        self.cancel_btn.grid(row=1, column=1, padx=(0, 25), pady=(20, 0), sticky='e')

        self.columnconfigure(1, weight=1)

    def delete_data(self):
        if self.table in 'Данные по коровам':
            window_width = 600
            window_height = 110
            screen_width = self.winfo_screenwidth()
            screen_height = self.winfo_screenheight()
            center_x = int(screen_width / 2 - window_width / 2)
            center_y = int(screen_height / 2 - window_height / 2)
            self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
            self.logo = ctk.CTkLabel(self,
                                     text=f'Удаление этих данных повлечет за собой удаление данных из таблицы '
                                          f'"Данные по молоку", принадлежащих организации '
                                          f'{"".join(self.table_row_values[-1])} за {self.table_row_values[0]} год.',
                                     font=('Arial', 15), anchor=tk.CENTER, wraplength=500)
            self.logo.place(x=50, y=15)
            self.ok_btn = ctk.CTkButton(self, width=67, text='Да', command=self.handle_yes)
            self.ok_btn.place(x=223, y=80)

            self.cancel_btn = ctk.CTkButton(self, width=67, text='Нет', command=self.handle_no)
            self.cancel_btn.place(x=310, y=80)
        elif self.table in 'Данные по молоку':
            window_width = 600
            window_height = 110
            screen_width = self.winfo_screenwidth()
            screen_height = self.winfo_screenheight()
            center_x = int(screen_width / 2 - window_width / 2)
            center_y = int(screen_height / 2 - window_height / 2)
            self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
            self.logo = ctk.CTkLabel(self,
                                     text=f'Удаление этих данных повлечет за собой удаление данных из таблицы '
                                          f'"Данные по коровам", принадлежащих организации '
                                          f'{"".join(self.table_row_values[-1])} за {self.table_row_values[0]} год.',
                                     font=('Arial', 15), anchor=tk.CENTER, wraplength=500)
            self.logo.place(x=50, y=15)
            self.ok_btn = ctk.CTkButton(self, width=67, text='Да', command=self.handle_yes)
            self.ok_btn.place(x=223, y=80)

            self.cancel_btn = ctk.CTkButton(self, width=67, text='Нет', command=self.handle_no)
            self.cancel_btn.place(x=310, y=80)
        else:
            self.init_main()

    def handle_yes(self):
        self.flag = True
        self.destroy()
        self.callback(self.flag)

    def handle_no(self):
        self.flag = False
        self.destroy()
        self.callback(self.flag)


class Error(ctk.CTkToplevel, Exception):
    def __init__(self, text):
        super().__init__()
        window_width = 220
        window_height = 100
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        center_x = int(screen_width / 2 - window_width / 2)
        center_y = int(screen_height / 2 - window_height / 2)
        self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
        self.resizable(False, False)
        self.transient(app)
        self.grab_set()
        self.title('Ошибка')
        self.text = text
        self.init_main()

    def init_main(self):
        self.logo = ctk.CTkLabel(self, text=self.text, font=('Arial', 15), anchor=tk.CENTER, wraplength=150)
        self.logo.place(x=43, y=15)
        self.btn_close = ctk.CTkButton(self, width=80, text='Закрыть', command=self.destroy)
        self.btn_close.place(x=70, y=65)


class CorrelationInterface(ctk.CTkToplevel):
    def __init__(self):
        super().__init__()
        self.title('Корреляционно-регрессионый анализ')
        self.resizable(False, False)
        self.transient(app)
        self.app = app
        self.db = db
        window_width = 650
        window_height = 810
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        center_x = int(screen_width / 2 - window_width / 2)
        center_y = int(screen_height / 2 - window_height / 2)
        self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
        self.grab_set()

    def init_main(self):
        self.frame = ctk.CTkFrame(self, fg_color='#dbdbdb', width=50, height=50, corner_radius=0)  # dbdbdb
        self.frame.grid(row=0, column=0, columnspan=5, sticky='we')
        self.grid_columnconfigure(0, weight=1)

        self.logo1 = ctk.CTkLabel(self, text='Год', wraplength=100, font=('arial', 14),
                                  anchor=tk.CENTER, bg_color='#dbdbdb')
        self.logo1.place(x=15, y=12.5)
        self.combobox1 = ctk.CTkComboBox(self, width=70, values=AVAILABLE_YEARS, state='readonly', bg_color='#dbdbdb')
        self.combobox1.place(x=50, y=12.5)
        self.combobox1.set(AVAILABLE_YEARS[0])

        self.logo2 = ctk.CTkLabel(self, text='Вид', wraplength=100, font=('arial', 14),
                                  anchor=tk.CENTER, bg_color='#dbdbdb')
        self.logo2.place(x=150, y=12.5)
        self.combobox2 = ctk.CTkComboBox(self, width=140, values=TYPE_CORRELATION_REGRESS, state='readonly',
                                         bg_color='#dbdbdb')
        self.combobox2.place(x=190, y=12.5)
        self.combobox2.set(TYPE_CORRELATION_REGRESS[0])

        self.logo3 = ctk.CTkLabel(self, text='Y', wraplength=100, font=('Times New Roman', 20),
                                  anchor=tk.CENTER)
        self.logo3.grid(row=1, column=0, sticky='nsew', columnspan=2)

        self.logo4 = ctk.CTkLabel(self, text='X', wraplength=100, font=('Times New Roman', 20),
                                  anchor=tk.CENTER)
        self.logo4.grid(row=1, column=2, sticky='nsew', columnspan=2)

        self.radio_var = tk.IntVar(value=0)  # Значение по умолчанию
        self.radiobutton = {}

        self.selected_radiobutton = 0

        for i in range(len(CORRELATION_REGRESS_COLUMNS)):
            text = CORRELATION_REGRESS_COLUMNS[i]
            if len(text) > 38:
                for j in range(len(text)):
                    try:
                        if text[37 - j].isspace():
                            text = text[:37 - j] + '\n' + text[38 - j:]
                            break
                        elif text[37 + j].isspace():
                            text = text[:37 + j] + '\n' + text[38 + j:]
                            break
                    except IndexError:
                        pass
            self.radiobutton[i] = ctk.CTkRadioButton(self, text=text, variable=self.radio_var,
                                                     value=i, command=self.checkbox_check)
            self.radiobutton[i].grid(row=i + 2, column=0, padx=(15, 0), pady=(5, 0), sticky='w', columnspan=2)

        self.checkbox = {}

        for i in range(len(CORRELATION_REGRESS_COLUMNS)):
            text = CORRELATION_REGRESS_COLUMNS[i]
            if len(text) > 39:
                for j in range(len(text)):
                    try:
                        if text[37 - j].isspace():
                            text = text[:37 - j] + '\n' + text[38 - j:]
                            break
                        elif text[37 + j].isspace():
                            text = text[:37 + j] + '\n' + text[38 + j:]
                            break
                    except IndexError:
                        pass
            self.checkbox[i] = ctk.CTkCheckBox(self, text=text, onvalue=CORRELATION_REGRESS_COLUMNS[i], offvalue=0)
            self.checkbox[i].grid(row=i + 2, column=2, padx=(15, 15), pady=(5, 0), sticky='w', columnspan=2)

        self.checkbox[0].configure(state=tk.DISABLED)

        self.btn_ok = ctk.CTkButton(self, width=85, text='Применить', command=self.make_correlation, bg_color='#dbdbdb')
        self.btn_ok.place(x=550, y=12.5)
        self.btn_cancel = ctk.CTkButton(self, width=85, text='Отмена', command=self.destroy, bg_color='#dbdbdb')
        self.btn_cancel.place(x=460, y=12.5)

    def checkbox_check(self):
        self.checkbox[self.selected_radiobutton].configure(state=tk.NORMAL)
        self.selected_radiobutton = self.radio_var.get()
        self.checkbox[self.radio_var.get()].deselect()
        self.checkbox[self.radio_var.get()].configure(state=tk.DISABLED)

    def make_correlation(self):
        # Независимая переменная (Y) – радиокнопка
        y_names = [CORRELATION_REGRESS_COLUMNS[self.radio_var.get()]]

        # Зависимые переменные (X) – чекбоксы
        x_names = []
        for i in range(len(CORRELATION_REGRESS_COLUMNS)):
            if self.checkbox[i].get():
                x_names.append(self.checkbox[i].get())

        if not x_names:
            CTkMessagebox(title="Ошибка", message="Выберите хотя бы один X-показатель", icon="warning")
            return

        year = int(self.combobox1.get())
        model_type = self.combobox2.get()

        # Сбор данных для Y (независимой переменной)
        y_values_dict = {}
        for y_name in y_names:
            y_data = self._get_indicator_data(y_name, year)
            if not y_data:
                CTkMessagebox(title="Ошибка",
                                  message=f"Нет данных для показателя: {y_name} за {year} год",
                                  icon="warning")
                return
            y_values_dict[y_name] = y_data

        # Сбор данных для X (зависимых переменных)
        x_values_dict = {}
        x_names_filtered = []
        for x_name in x_names:
            x_data = self._get_indicator_data(x_name, year)
            if not x_data:
                CTkMessagebox(title="Предупреждение",
                                  message=f"Нет данных для показателя: {x_name} за {year} год.\n"
                                          f"Этот показатель будет пропущен.",
                                  icon="warning")
                continue
            x_values_dict[x_name] = x_data
            x_names_filtered.append(x_name)

        if not x_names_filtered:
            CTkMessagebox(title="Ошибка",
                              message="Нет данных ни для одного из выбранных X-показателей",
                              icon="warning")
            return

        # Пересечение организаций, имеющих все данные
        common_ids = set(y_values_dict[y_names[0]].keys())
        for x_data in x_values_dict.values():
            common_ids &= set(x_data.keys())

        if not common_ids:
            CTkMessagebox(title="Ошибка",
                              message="Нет организаций, для которых есть данные по всем выбранным показателям",
                              icon="warning")
            return

        # Получаем названия организаций
        self.db.c.execute("SELECT id, nazvanie FROM organization")
        id_to_name = dict(self.db.c.fetchall())

        organizations = []
        final_y_values_dict = {y_name: [] for y_name in y_names}
        final_x_values_dict = {x_name: [] for x_name in x_names_filtered}

        for oid in sorted(common_ids):
            organizations.append(id_to_name.get(oid, str(oid)))
            for y_name in y_names:
                final_y_values_dict[y_name].append(y_values_dict[y_name][oid])
            for x_name in x_names_filtered:
                final_x_values_dict[x_name].append(x_values_dict[x_name][oid])

        if len(organizations) < 3:
            CTkMessagebox(title="Ошибка",
                              message=f"Недостаточно данных для анализа (найдено {len(organizations)} организаций).\n"
                                      f"Требуется минимум 3 организации с полными данными.",
                              icon="warning")
            return

        # Закрываем окно выбора и открываем окно результатов
        self.destroy()

        analysis_window = correlation.CorrelationAnalysisWindow(
            x_names=x_names_filtered,  # зависимые переменные (X)
            y_names=y_names,  # независимая переменная (Y)
            year=year,
            model_type=model_type,
            organizations=organizations,
            x_values_dict=final_x_values_dict,
            y_values_dict=final_y_values_dict
        )

    def _get_raw_data(self, table, column, year):
        """Получить значения прямого столбца из таблицы cow или milk"""
        self.db.c.execute(f'''
            SELECT id_organization, {column}
            FROM {table}
            WHERE god = {year}
        ''')
        rows = self.db.c.fetchall()
        return {row[0]: row[1] for row in rows if row[1] is not None}

    def _get_indicator_data(self, indicator_name, year):
        """
        Возвращает dict {id_организации: значение} для любого показателя.
        indicator_name — отображаемое имя (из CORRELATION_REGRESS_COLUMNS)
        """
        # 1. Если показатель расчётный (есть в VALUES_CB_CALCULATE)
        if indicator_name in VALUES_CB_CALCULATE:
            col_names, calc_rows = self.app.make_calculations(indicator_name, year)
            # Определяем тип возвращаемых данных
            if calc_rows and len(calc_rows[0]) == 3:
                third = calc_rows[0][2]
                if isinstance(third, int):
                    return {row[2]: row[1] for row in calc_rows}
                else:
                    # Нужно отобразить название организации в id
                    name_to_id = {}
                    self.db.c.execute("SELECT id, nazvanie FROM organization")
                    for oid, name in self.db.c.fetchall():
                        name_to_id[name] = oid
                    return {name_to_id[row[2]]: row[1] for row in calc_rows if row[2] in name_to_id}
            return {}

        # 2. Прямые показатели из таблиц
        direct_mapping = {
            "Средне-годовое поголовье (гол.)": ("cow", "srednegodovoe_pogolovie"),
            "Затраты на молочное стадо - всего (тыс. руб.)": ("cow", "zatrati_na_molochnoe_stado"),
            "Приплод (гол.)": ("cow", "priplod"),
            "Произведено молока (ц)": ("milk", "proizvedeno_moloka"),
            "Производственная себестоимость молока - всего (тыс. руб.)": (
            "milk", "proizvodstvennaya_sebestoimost_moloka"),
            "Реализовано молока (ц)": ("milk", "realizovano_moloka"),
            "Полная себестоимость реализованного молока (тыс. руб.)": (
            "milk", "polnaya_sebestoimost_realizovanogo_moloka"),
            "Выручка от реализации молока - всего (тыс. руб.)": ("milk", "virychka_ot_realizacii_moloka"),
            "Государственная поддержка молочной отрасли (тыс. руб.)": (
            "milk", "gosudarstvennaya_podderska_molochnoy_otrasli"),
            "Площадь сельскохозяйственных угодий, га": ("organization", "ploshad_selskoxozyastvennih_ugodiy"),
        }

        if indicator_name in direct_mapping:
            table, col = direct_mapping[indicator_name]
            if table == "organization":
                self.db.c.execute(f"SELECT id, {col} FROM organization")
                rows = self.db.c.fetchall()
                return {row[0]: row[1] for row in rows if row[1] is not None}
            else:
                self.db.c.execute(f'''
                    SELECT id_organization, {col}
                    FROM {table}
                    WHERE god = {year}
                ''')
                rows = self.db.c.fetchall()
                return {row[0]: row[1] for row in rows if row[1] is not None}

        return {}

    def collect_data_for_analysis(self, x_name, y_names, year):
        """
        Собирает данные для X и всех Y в виде DataFrame-подобной структуры.
        Возвращает:
            organizations: list названий организаций
            x_values: list значений X
            y_values_dict: dict {y_name: list значений}
        """
        # Получаем данные для X
        x_data = self._get_indicator_data(x_name, year)
        # Получаем данные для каждого Y
        y_data_dict = {}
        for y_name in y_names:
            y_data_dict[y_name] = self._get_indicator_data(y_name, year)

        # Находим пересечение организаций, для которых есть все значения
        common_ids = set(x_data.keys())
        for y_data in y_data_dict.values():
            common_ids &= set(y_data.keys())

        if not common_ids:
            return [], [], {}

        # Получаем названия организаций
        self.db.c.execute("SELECT id, nazvanie FROM organization")
        id_to_name = dict(self.db.c.fetchall())

        organizations = []
        x_values = []
        y_values_dict = {y_name: [] for y_name in y_names}

        for oid in sorted(common_ids):
            organizations.append(id_to_name.get(oid, str(oid)))
            x_values.append(x_data[oid])
            for y_name in y_names:
                y_values_dict[y_name].append(y_data_dict[y_name][oid])

        return organizations, x_values, y_values_dict


class ChooseDiagram(ctk.CTkToplevel):
    def __init__(self, parent, column_names, year):
        super().__init__()
        self.title('Выберите тип диаграммы')
        self.resizable(False, False)
        self.transient(parent)
        self.table = parent
        window_width = 280
        window_height = 130
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        center_x = int(screen_width / 2 - window_width / 2)
        center_y = int(screen_height / 2 - window_height / 2)
        self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
        #self.grab_set()
        self.init_main(column_names, year)

    def init_main(self, column_names, year):
        radio_var = tk.IntVar(value=0)
        radiobutton_1 = ctk.CTkRadioButton(self, text="Столбчатая диаграмма",
                                                     variable=radio_var, value=1)
        radiobutton_2 = ctk.CTkRadioButton(self, text="Круговая диаграмма",
                                                     variable=radio_var, value=2)
        radiobutton_1.grid(row=0, column=0, padx=(15,0), pady=15)
        radiobutton_2.grid(row=1, column=0, padx=0, pady=(0, 15))
        btn = ctk.CTkButton(self, text='Создать', anchor=tk.CENTER, font=('Arial', 14), width=80,
                                       command=lambda: (self.table.make_graph(column_names, radio_var.get(), year),
                                                        self.after(100, self.destroy)))
        btn.place(x=195, y=98)


class DB:
    def __init__(self):
        self.conn = sqlite3.connect('db.db')
        self.c = self.conn.cursor()
        self.conn.commit()

class LoginWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        window_width = 250
        window_height = 250
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        center_x = int(screen_width / 2 - window_width / 2)
        center_y = int(screen_height / 2 - window_height / 2)
        self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
        self.resizable(False, False)
        self.title("Авторизации")

        self.logo1 = ctk.CTkLabel(self, text='Логин', anchor=tk.CENTER, font=('Arial', 18))
        self.logo1.pack(pady=(35, 0), fill='both')
        self.entry_login = ctk.CTkEntry(self)
        self.entry_login.pack(pady=(4, 0))
        self.logo2 = ctk.CTkLabel(self, text='Пароль', anchor=tk.CENTER, font=('Arial', 18))
        self.logo2.pack(pady=(7, 0), fill='both')
        self.entry_password = ctk.CTkEntry(self, show='*')
        self.entry_password.pack(pady=(4, 0))
        self.btn_login = ctk.CTkButton(self, text='Войти', anchor=tk.CENTER, font=('Arial', 14), width=80,
                                       text_color='black', fg_color='#dbdbdb', hover_color='#bdbdbd',
                                       command=self.check_login)
        self.btn_login.pack(pady=(20, 0))

    def check_login(self):
        login = self.entry_login.get()
        password = self.entry_password.get()

        if login == "a" and password == "1":
            self.destroy()
            app.mainloop()
        else:
            raise Error('Введены неверные данные!')


if __name__ == "__main__":
    db = DB()
    db.c.execute('''SELECT DISTINCT cow.god FROM cow''')
    years1 = []
    years2 = []
    for i in db.c.fetchall():
        years1.append(str(*i))
    db.c.execute('''SELECT DISTINCT organization.god FROM organization''')
    for i in db.c.fetchall():
        years2.append(str(*i))
    YEARS = set(years1 + years2)
    AVAILABLE_YEARS = list(YEARS)
    AVAILABLE_YEARS.sort()
    del years1, years2
    app = App()
    #root = LoginWindow()
    style = ttk.Style()
    style.configure("GTreeview.Treeview", rowheight=40)
    #root.mainloop()
    app.mainloop()
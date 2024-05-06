import tkinter as tk
from tkinter import ttk
from tkinter import filedialog
from openpyxl import Workbook, load_workbook
import os
import customtkinter as ctk
import sqlite3
from config import *
from statistics import mean
from PIL import Image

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
        self.grid_columnconfigure(4, weight=1)
        self.toolbar = ctk.CTkFrame(self, width=50, height=50, corner_radius=0)
        self.toolbar.grid(row=0, column=0, columnspan=5, sticky='ew')
        self.toolbar.grid_columnconfigure(0, weight=1)

        self.segments_btn = ctk.CTkSegmentedButton(self.toolbar, corner_radius=5, width=0, height=50)
        self.segments_btn.grid(row=0, column=0, padx=(20, 20), pady=(10, 10), sticky="ew")
        self.segments_btn.configure(values=['Главная', 'Таблицы', 'Отчеты', 'О программе'],
                                    font=('Arial', 17),
                                    text_color='black', unselected_color='#ebebeb', fg_color='#dbdbdb', corner_radius=7,
                                    command=self.show_interface)

        self.segments_btn.set('Главная')
        self.make_main_interface()

    def show_interface(self, value):
        if value == 'Главная':
            self.page.grid_remove()
            self.make_main_interface()
        elif value == 'Таблицы':
            self.page.grid_remove()
            self.make_table_interface()
        elif value == 'Отчеты':
            self.page.grid_remove()
            self.make_report_interface()
        elif value == 'О программе':
            self.page.grid_remove()
            self.make_about_interface()

    def make_main_interface(self):
        column_names = []
        _column_names = []
        for table in VALUES_CB:
            self.db.c.execute(f'''PRAGMA table_info({CONSTANTS[table]})''')
            column_names.extend([i[1] for i in self.db.c.fetchall()])

        _column_names = column_names.copy()
        column_idx = 1
        for column in _column_names:
            if column in 'id' or column in 'god' or 'id_' in column:
                column_names.remove(column)
            if column in 'nazvanie':
                idx = column_names.index(column)
                column_names[idx] = column + str(column_idx)
                column_idx += 1
        column_names.insert(0, 'god')
        column_names.extend(VALUES_CB_CALCULATE[:5])

        self.page = ctk.CTkFrame(self)
        self.page.grid(row=1, rowspan=2, columnspan=5, sticky='nsew')

        self.tree = ttk.Treeview(self.page, columns=column_names,
                                 height=45, show='headings')

        self.tree.tag_configure('table', background="#ededed")
        self.tree.tag_configure('table1', background="white")

        for i in range(len(column_names)):
            if column_names[i] in 'god':
                self.tree.heading(column_names[i], text=CONSTANTS[column_names[i]],
                                  command=lambda c=column_names[i]: self.sort_tree_column(c, False))
                self.tree.column(column_names[i], width=40, anchor=tk.W)
                continue
            self.tree.heading(column_names[i], text=CONSTANTS[column_names[i]],
                              command=lambda c=column_names[i]: self.sort_tree_column(c, False))
            self.tree.column(column_names[i], width=200, anchor=tk.CENTER)

        ysb = ttk.Scrollbar(self.page, orient=tk.VERTICAL, command=self.tree.yview)
        xsb = ttk.Scrollbar(self.page, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=ysb.set, xscrollcommand=xsb.set)
        self.tree.grid(row=0, column=0, sticky='nsew')
        ysb.grid(row=0, column=1, sticky=tk.N + tk.S)
        xsb.grid(row=1, column=0, sticky=tk.W + tk.E)
        self.grid_rowconfigure(1, weight=1)
        self.page.grid_rowconfigure(0, weight=1)
        self.page.grid_columnconfigure(0, weight=1)
        self.tree.grid_rowconfigure(0, weight=1)
        self.tree.grid_columnconfigure(0, weight=1)

        if self.row is None:
            self.db.c.execute(f'''
    SELECT cow.god, subject.nazvanie, zona.nazvanie, raion.nazvanie, organization.nazvanie, 
    organization.ploshad_selskoxozyastvennih_ugodiy,
    milk.proizvedeno_moloka, milk.proizvodstvennaya_sebestoimost_moloka, milk.realizovano_moloka,
    milk.polnaya_sebestoimost_realizovanogo_moloka, milk.virychka_ot_realizacii_moloka, 
    milk.gosudarstvennaya_podderska_molochnoy_otrasli, cow.srednegodovoe_pogolovie, cow.zatrati_na_molochnoe_stado, 
    cow.priplod 
    FROM subject 
    join zona on subject.id = zona.id_subject 
    join raion on zona.id = raion.id_zona
    join organization on raion.id = organization.id_raion
    join milk on milk.id_organization = organization.id
    join cow on cow.id_organization = organization.id
    WHERE cow.god = milk.god AND cow.god = 2022''')
            row1 = tuple([i for i in self.db.c.fetchall()])
            row2 = []
            table = 'milk'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'proizvedeno_moloka':
                    column_names.append(_column_names[i])

            data_milk = self.get_values_for_main(column_names, table)

            table = 'cow'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'srednegodovoe_pogolovie':
                    column_names.append(_column_names[i])

            data_cow = self.get_values_for_main(column_names, table)

            result = []
            for i in range(len(data_milk)):
                try:
                    calc = round(data_milk[i][0] * 100 / data_cow[i][0], 2)
                    result.append(calc)
                except ZeroDivisionError:
                    result.append(0)
                else:
                    pass

            row2.append(tuple(result.copy()))

            table = 'cow'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'priplod':
                    column_names.append(_column_names[i])

            data_cow = self.get_values_for_main(column_names, table)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'srednegodovoe_pogolovie':
                    column_names.append(_column_names[i])

            data_cow2 = self.get_values_for_main(column_names, table)

            result = []
            for i in range(len(data_cow)):
                try:
                    calc = round(data_cow[i][0] / data_cow2[i][0] * 100, 2)
                    result.append(calc)
                except ZeroDivisionError:
                    result.append(0)
                else:
                    pass

            row2.append(tuple(result.copy()))

            table = 'cow'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'zatrati_na_molochnoe_stado':
                    column_names.append(_column_names[i])

            data_milk = self.get_values_for_main(column_names, table)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'srednegodovoe_pogolovie':
                    column_names.append(_column_names[i])

            data_cow2 = self.get_values_for_main(column_names, table)

            result = []
            for i in range(len(data_milk)):
                try:
                    calc = round(data_milk[i][0] / data_cow2[i][0], 2)
                    result.append(calc)
                except ZeroDivisionError:
                    result.append(0)
                else:
                    pass

            row2.append(tuple(result.copy()))

            table = 'milk'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'polnaya_sebestoimost_realizovanogo_moloka':
                    column_names.append(_column_names[i])

            data_milk = self.get_values_for_main(column_names, table)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'virychka_ot_realizacii_moloka':
                    column_names.append(_column_names[i])

            data_milk2 = self.get_values_for_main(column_names, table)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'realizovano_moloka':
                    column_names.append(_column_names[i])

            data_milk3 = self.get_values_for_main(column_names, table)

            result = []
            for i in range(len(data_milk)):
                try:
                    calc = round(
                        (data_milk2[i][0] / data_milk3[i][0] * 1000) - (data_milk[i][0] / data_milk3[i][0] * 1000), 2)
                    result.append(calc)
                except ZeroDivisionError:
                    result.append(0)
                else:
                    pass

            row2.append(tuple(result.copy()))

            table = 'milk'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'realizovano_moloka':
                    column_names.append(_column_names[i])

            data_milk = self.get_values_for_main(column_names, table)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'proizvedeno_moloka':
                    column_names.append(_column_names[i])

            data_milk2 = self.get_values_for_main(column_names, table)
            result = []
            for i in range(len(data_milk)):
                try:
                    calc = int(data_milk[i][0] / data_milk2[i][0] * 100)
                    result.append(calc)
                except ZeroDivisionError:
                    result.append(0)
                else:
                    pass

            row2.append(tuple(result.copy()))
            row1 = list(row1)
            for i in range(len(row1)):
                row1[i] = list(row1[i])
                for j in range(len(row2)):
                    row1[i].append(row2[j][i])
                row1[i] = tuple(row1[i])

            self.row = row1.copy()
            flag = True
            for r in self.row:
                if flag:
                    self.tree.insert('', tk.END, values=r, tags='table')
                    flag = False
                else:
                    self.tree.insert('', tk.END, values=r)
                    flag = True
        else:
            flag = True
            for r in self.row:
                if flag:
                    self.tree.insert('', tk.END, values=r, tags='table')
                    flag = False
                else:
                    self.tree.insert('', tk.END, values=r)
                    flag = True

    def get_values_for_main(self, column_names, table):
        self.db.c.execute(f'''SELECT {table}.{column_names[0]} FROM {table} ORDER BY id_organization''')
        return self.db.c.fetchall()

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
        self.fk = None

        self.page = ctk.CTkFrame(self, fg_color='#ebebeb') #ebebeb
        self.page.grid(row=1, column=0, rowspan=11, columnspan=5, padx=30, pady=30, sticky='nsew')
        self.open_bg_logo()

        self.window_1 = ctk.CTkFrame(self.page, width=300, height=300)
        self.window_1.grid(row=0, column=0, rowspan=8, columnspan=2, sticky='nsew')
        self.page.grid_rowconfigure(0, weight=1)

        self.logo1 = ctk.CTkLabel(self.window_1, text='Выберите таблицу', anchor=tk.CENTER,
                                 width=320, font=('Arial', 15))
        self.logo1.grid(row=0, column=0, columnspan=2, padx=(0, 0), pady=(15, 8))

        self.optionmenu1 = ctk.CTkOptionMenu(self.window_1, width=250, dynamic_resizing=False,
                                            values=VALUES_CB + VALUES_CB_CALCULATE, command=self.make_checkboxes)
        self.optionmenu1.grid(row=1, column=0, columnspan=2, padx=(15, 0), pady=0, sticky='w')

        self.checkbox = ctk.CTkCheckBox(self.window_1, text='Открыть в отдельном окне', command=self.is_checkbox_selected)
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

        # self.delete_btn = ctk.CTkButton(self.window_1, text='Удалить', anchor=tk.W)
        # self.delete_btn.grid(row=5, column=0, padx=(15, 0), pady=(10, 0), sticky='w')
        #
        # self.find_btn = ctk.CTkButton(self.window_1, text='Поиск данных', anchor=tk.W)
        # self.find_btn.grid(row=6, column=0, padx=(15, 0), pady=(30, 0), sticky='w')
        #
        # self.import_btn = ctk.CTkButton(self.window_1, text='Импорт', anchor=tk.W)
        # self.import_btn.grid(row=7, column=0, padx=(15, 0), pady=(30, 0), sticky='w')
        #
        self.export_btn = ctk.CTkButton(self.window_1, text='Экспорт', anchor=tk.W, state=tk.DISABLED,
                                        command=lambda: self.export_to_excel(self.table.split('\n'), self.tree))
        self.export_btn.grid(row=7, column=0, padx=(15, 0), pady=(30, 0), sticky='w')

    def delete_data(self):
        pass

    def is_checkbox_selected(self):
        self.selected = self.checkbox.get()

    def make_checkboxes(self, table):
        if not self.flag:
            self.window_2.grid_remove()
            self.flag = True
        if table == 'Данные по молоку':
            try:
                self.bg.destroy()
                self.bg = None
            except AttributeError:
                pass
            self.checkbox.configure(state=tk.DISABLED)
            self.checkbox.select()
            self.window_2 = ctk.CTkFrame(self.page, width=300, height=300)
            self.window_2.grid(row=0, column=2, rowspan=7, padx=(10, 0), pady=0, sticky='nsew')
            self.db.c.execute(f'''PRAGMA table_info({CONSTANTS[table]})''')
            column_names = [i[1] for i in self.db.c.fetchall()]
            self.combobox_years = ctk.CTkComboBox(self.window_2, width=70, values=AVAILABLE_YEARS, state='readonly')
            self.combobox_years.grid(row=0, column=0, padx=(15, 0), pady=(15, 0), sticky='w')
            self.combobox_years.set(AVAILABLE_YEARS[0])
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
        elif table == 'Данные по коровам':
            try:
                self.bg.destroy()
                self.bg = None
            except AttributeError:
                pass
            self.checkbox.configure(state=tk.DISABLED)
            self.checkbox.select()
            self.window_2 = ctk.CTkFrame(self.page, width=300, height=300)
            self.window_2.grid(row=0, column=2, rowspan=6, padx=(10, 0), pady=0, sticky='nsew')
            self.db.c.execute(f'''PRAGMA table_info({CONSTANTS[table]})''')
            column_names = [i[1] for i in self.db.c.fetchall()]
            self.combobox_years = ctk.CTkComboBox(self.window_2, width=70, values=AVAILABLE_YEARS, state='readonly')
            self.combobox_years.grid(row=0, column=0, padx=(15, 0), pady=(15, 0), sticky='w')
            self.combobox_years.set(AVAILABLE_YEARS[0])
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
            self.checkbox.configure(state=tk.NORMAL)
            if not self.selected:
                self.checkbox.deselect()
            if self.bg is None and self.tree is None:
                self.open_bg_logo()

    def get_checkbox_values(self, table):
        if table == 'Данные по молоку':
            column_names = ['god', CONSTANTS[self.checkbox1.get()], CONSTANTS[self.checkbox2.get()],
                            CONSTANTS[self.checkbox3.get()], CONSTANTS[self.checkbox4.get()],
                            CONSTANTS[self.checkbox5.get()], CONSTANTS[self.checkbox6.get()], 'id_organization']
            counter = column_names.count(0)
            for i in range(counter):
                idx = column_names.index(0)
                del column_names[idx]
            return column_names
        elif table == 'Данные по коровам':
            column_names = ['god', CONSTANTS[self.checkbox1.get()], CONSTANTS[self.checkbox2.get()],
                            CONSTANTS[self.checkbox3.get()], 'id_organization']
            counter = column_names.count(0)
            for i in range(counter):
                idx = column_names.index(0)
                del column_names[idx]
            return column_names
        else:
            return None

    def make_tree(self, column_names): # создание таблицы с заголовками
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
                self.tree.column(column_names[i], width=40, anchor=tk.W)
                continue
            self.tree.heading(column_names[i], text=CONSTANTS[column_names[i]],
                              command=lambda c=column_names[i]: self.sort_tree_column(c, False))
            self.tree.column(column_names[i], width=200, anchor=tk.CENTER)


        self.ysb = ttk.Scrollbar(self.page, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.ysb.set)
        self.tree.grid(row=0, column=3, padx=(10, 0), sticky='nsew')
        self.ysb.grid(row=0, column=4, sticky=tk.N + tk.S)

        if self.segments_btn.get() == 'Таблицы':
            self.tree.bind('<<TreeviewSelect>>', self.on_treeview_select)

    def on_treeview_select(self, event):
        self.item = self.tree.focus()
        self.last_choice = self.table
        self.table_row_values = self.tree.item(self.item, 'values')
        if self.last_choice not in 'Субъекты':
            self.fk = self.table_row_values[-1]
        else:
            self.fk = None
        if self.last_choice not in VALUES_CB_CALCULATE:
            self.edit_btn.configure(state=tk.NORMAL)
        else:
            self.edit_btn.configure(state=tk.DISABLED)

    def change_foreign_key(self, lst, table): # замена внешних ключей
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

            self.make_tree(column_names)
            row = self.change_foreign_key(result, table)
            if self.segments_btn.get() == 'Таблицы':
                self.show_table(row)
            else:
                return row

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

            self.make_tree(column_names)
            row = self.change_foreign_key(result, table)
            if self.segments_btn.get() == 'Таблицы':
                self.show_table(row)
            else:
                return row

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

            self.make_tree(column_names)
            row = self.change_foreign_key(result, table)
            if self.segments_btn.get() == 'Таблицы':
                self.show_table(row)
            else:
                return row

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
                    calc = round((data_milk2[i][1] / data_milk3[i][1] * 1000) - (data_milk[i][1] / data_milk3[i][1] * 1000), 2)
                    result.append((data_milk[i][0], calc, data_milk[i][2]))
                except ZeroDivisionError:
                    result.append((data_milk[i][0], 0, data_milk[i][2]))
                else:
                    pass

            column_names[1] = column_name

            self.make_tree(column_names)
            row = self.change_foreign_key(result, table)
            if self.segments_btn.get() == 'Таблицы':
                self.show_table(row)
            else:
                return row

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
                    calc = int(data_milk[i][1] / data_milk2[i][1] * 100)
                    result.append((data_milk[i][0], calc, data_milk[i][2]))
                except ZeroDivisionError:
                    result.append((data_milk[i][0], 0, data_milk[i][2]))
                else:
                    pass

            column_names[1] = column_name

            self.make_tree(column_names)
            row = self.change_foreign_key(result, table)
            if self.segments_btn.get() == 'Таблицы':
                self.show_table(row)
            else:
                return row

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
            column_names.append('id')

            data_org = self.get_values(column_names, table, indexes=indexes_of_organization)

            del column_names[-1]

            result = []
            for i in range(len(data_cow)):
                try:
                    calc = round(data_cow[i][1] / data_org[i][2] * 100, 1)
                    result.append((data_cow[i][0], calc, data_org[i][1]))
                except ZeroDivisionError:
                    result.append((data_cow[i][0], 0, data_org[i][1]))
                else:
                    pass

            column_names[0] = 'god'
            column_names[1] = column_name

            self.make_tree(column_names)
            if self.segments_btn.get() == 'Таблицы':
                self.show_table(result)
            else:
                return result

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

            self.make_tree(column_names)
            row = self.change_foreign_key(result, table)
            if self.segments_btn.get() == 'Таблицы':
                self.show_table(row)
            else:
                return row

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
                    calc = round((data_milk[i][1] - data_milk2[i][1]) / data_milk2[i][1] * 100, 1)
                    result.append((data_milk[i][0], calc, data_milk[i][2]))
                except ZeroDivisionError:
                    result.append((data_milk[i][0], 0, data_milk[i][2]))
                else:
                    pass

            column_names[1] = column_name

            self.make_tree(column_names)
            row = self.change_foreign_key(result, table)
            if self.segments_btn.get() == 'Таблицы':
                self.show_table(row)
            else:
                return row

    def get_values(self, column_names, table, god=2022, indexes=None):
        if 'god' in column_names:
            self.db.c.execute(f'''SELECT {table}.{column_names[0]}, {table}.{column_names[1]},
                                      {table}.{column_names[2]} FROM {table} WHERE god = {god} 
                                      ORDER BY {column_names[-1]}''')
            return self.db.c.fetchall()
        if indexes is not None:
            self.db.c.execute(f'''SELECT {table}.{column_names[0]}, {table}.{column_names[1]},
                                                  {table}.{column_names[2]} FROM {table} 
                                                  WHERE id IN {indexes}
                                                  ORDER BY {column_names[-1]}''')
            return self.db.c.fetchall()
        self.db.c.execute(f'''SELECT {table}.{column_names[0]}, {table}.{column_names[1]},
                          {table}.{column_names[2]} FROM {table} ORDER BY {column_names[-1]}''')
        return self.db.c.fetchall()

    def show_table(self, values): # заполнение и вывод значений столбцов на экран
        flag = True
        for r in values:
            if flag:
                self.tree.insert('', tk.END, values=r, tags='table')
                flag = False
            else:
                self.tree.insert('', tk.END, values=r)
                flag = True

    def close_table(self): # для таблицы внутри главного окна
        self.close_btn.configure(state=tk.DISABLED)
        self.edit_btn.configure(state=tk.DISABLED)
        self.export_btn.configure(state=tk.DISABLED)
        self.tree.grid_remove()
        self.tree = None
        self.ysb.grid_remove()
        if self.flag:
            self.open_bg_logo()

    def open_table(self):
        table = self.optionmenu1.get()
        values = self.get_checkbox_values(table)
        if values is None:
            if not self.checkbox.get():
                try:
                    self.bg.destroy()
                except AttributeError:
                    pass
                self.export_btn.configure(state=tk.NORMAL)
                if table in VALUES_CB:
                    if self.tree is not None:
                        self.tree.grid_remove()
                        self.ysb.grid_remove()
                    self.table = table
                    self.last_choice = None
                    self.table_row_values = None
                    self.fk = None
                    self.edit_btn.configure(state=tk.DISABLED)
                    self.db.c.execute(f'''PRAGMA table_info({CONSTANTS[table]})''')
                    column_names = tuple([i[1] for i in self.db.c.fetchall()])
                    self.make_tree(column_names)
                    self.db.c.execute(f'''SELECT * FROM {CONSTANTS[table]}''')
                    row = self.change_foreign_key(self.db.c.fetchall(), table)
                    self.show_table(row)
                else:
                    if self.tree is not None:
                        self.tree.grid_remove()
                        self.ysb.grid_remove()
                    self.make_calculations(table)
            else:
                if table not in OPENED_TOPLEVEL_WINDOW: # проверка, открыто ли окно, если нет, то открываем
                    self.toplevel_window = Table(table, values)
                    OPENED_TOPLEVEL_WINDOW[table] = self.toplevel_window # заносим новое окно в словарь
                else:
                    self.toplevel_window = OPENED_TOPLEVEL_WINDOW[table] # если окно существует, фокусируемся на него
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

    def open_edit_data(self):
        if 'Редактировать' not in OPENED_TOPLEVEL_WINDOW:  # проверка, открыто ли окно, если нет, то открываем
            self.toplevel_window = EditData(self.last_choice, self.table_row_values, self.fk)
            OPENED_TOPLEVEL_WINDOW['Редактировать'] = self.toplevel_window  # заносим новое окно в словарь
        else:
            self.toplevel_window = OPENED_TOPLEVEL_WINDOW['Редактировать']  # если окно существует, фокусируемся на него
            self.toplevel_window.focus()

    def make_report_interface(self):
        self.page = ctk.CTkFrame(self, fg_color='#ebebeb')
        self.page.grid(row=1, column=0, rowspan=6, columnspan=6, padx=30, pady=30, sticky='nsew')
        self.open_bg_logo()

        self.tabview = ctk.CTkTabview(self.page, width=450)
        self.tabview.grid(row=0, column=0, rowspan=6, columnspan=2, sticky='nsew')
        self.tabview.add('Запросы')
        self.tabview.add('Группировки')
        self.page.grid_rowconfigure(0, weight=1)

        self.logo1 = ctk.CTkLabel(self.tabview.tab("Запросы"), text='Выберите запрос', anchor=tk.CENTER,
                                 width=320, font=('Arial', 15))
        self.logo1.grid(row=0, column=0, columnspan=2, padx=(0, 0), pady=(5, 10))

        self.btn1 = ctk.CTkButton(self.tabview.tab("Запросы"), text='Количество сельскохозяйственных организаций региона,\n'
                                                  'имеющих среднегодовой удой >/< n уровня', font=('Arial', 14),
                                 command=lambda: InputValue().init_entry1())
        self.btn1.grid(row=1, column=0, padx=15, ipadx=7, ipady=7)

        self.btn2 = ctk.CTkButton(self.tabview.tab("Запросы"), text='Количество сельскохозяйственных организаций региона,\n'
                                                  'в которых поголовье молочного стада >/< n гол. \n'
                                                  'на 100 га сельскохозяйственных угодий', font=('Arial', 14),
                                  command=lambda: InputValue().init_entry2())
        self.btn2.grid(row=2, column=0, padx=15, pady=(10, 0), ipadx=7, ipady=7)

        self.btn3 = ctk.CTkButton(self.tabview.tab("Запросы"), text='Значение производственной себестоимости 1 ц молока  \n'
                                                  'при среднегодовых удоях >/< n кг/ гол.', font=('Arial', 14),
                                  command=lambda: InputValue().init_entry3())
        self.btn3.grid(row=3, column=0, padx=15, pady=(10, 0), ipadx=7, ipady=7)

        self.btn4 = ctk.CTkButton(self.tabview.tab("Запросы"), text='Значение среднегодового удоя в хозяйствах с поголовьем\n'
                                                  '>/< n гол. на 100 га сельскохозяйственных угодий', font=('Arial', 14),
                                  command=lambda: InputValue().init_entry4())
        self.btn4.grid(row=4, column=0, padx=15, pady=(10, 0), ipadx=4, ipady=7)

        self.btn5 = ctk.CTkButton(self.tabview.tab("Запросы"), text='Доля прибыльных/убыточных сельскохозяйственных\n'
                                                  'организаций в регионе, производящих молоко', font=('Arial', 14),
                                  command=lambda: InputValue().init_entry5())
        self.btn5.grid(row=5, column=0, padx=15, pady=(10, 0), ipadx=7, ipady=7, sticky='ew')

    def execute_btn1(self, condition, symbol, avg, year):
        self.bg.destroy()
        data = self.make_calculations(VALUES_CB_CALCULATE[0], year)
        numbers_from_data = [data[i][1] for i in range(len(data))]
        if avg == 'Среднее значение':
            avg = round(mean(numbers_from_data), 2)
        else:
            avg = float(avg)
        for i in range(len(numbers_from_data) - 1, -1, -1):
            if not(condition(numbers_from_data[i], avg)):
                del data[i]
        self.show_table(data)

        textbox = ctk.CTkTextbox(self.page, width=270, wrap='word', font=('Arial', 13))
        textbox.grid(row=0, column=5, padx=(10, 0), pady=(0, 0), sticky='nsew')
        textbox.insert('0.0', f'Результаты:\n\nОбщее количество организаций: {len(numbers_from_data)}\n'
                              f'Условие: {symbol}{avg}\n'
                              f'Итоговое количество организаций: {len(data)}')
        export_btn = ctk.CTkButton(textbox, width=100, text='Экспорт',
                                  command=lambda: self.export_to_excel(textbox.get(0.0, tk.END).split('\n'), self.tree))
        export_btn.grid(row=0, column=0, sticky='es')
        textbox.configure(state=tk.DISABLED)

    def execute_btn2(self, condition, symbol, condition_number, year):
        self.bg.destroy()
        data = self.make_calculations(VALUES_CB_CALCULATE[5], year) # поголовье на 100 га
        numbers_from_data = [data[i][1] for i in range(len(data))]
        for i in range(len(numbers_from_data) - 1, -1, -1):
            if not(condition(numbers_from_data[i], condition_number)):
                del data[i]
        self.show_table(data)

        textbox = ctk.CTkTextbox(self.page, width=270, wrap='word', font=('Arial', 13))
        textbox.grid(row=0, column=5, padx=(10, 0), pady=(0, 0), sticky='nsew')
        textbox.insert('0.0',
                       f'Результаты:\n\nОбщее количество организаций: {len(numbers_from_data)}\n'
                       f'Поголовье молочного стада на 100 га: {symbol} {condition_number}\n'
                       f'Итоговое количество организаций: {len(data)}')
        export_btn = ctk.CTkButton(textbox, width=100, text='Экспорт',
                                  command=lambda: self.export_to_excel(textbox.get(0.0, tk.END).split('\n'), self.tree))
        export_btn.grid(row=0, column=0, sticky='es')
        textbox.configure(state=tk.DISABLED)

    def execute_btn3(self, condition, symbol, condition_number, year):
        self.bg.destroy()
        data2 = self.make_calculations(VALUES_CB_CALCULATE[0], year) # удой
        data1 = self.make_calculations(VALUES_CB_CALCULATE[6], year) # произведено молока
        for i in range(len(data2) - 1, -1, -1):
            if not(condition(data2[i][1], condition_number)):
                del data1[i]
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
        export_btn = ctk.CTkButton(textbox, width=100, text='Экспорт',
                                  command=lambda: self.export_to_excel(textbox.get(0.0, tk.END).split('\n'), self.tree))
        export_btn.grid(row=0, column=0, sticky='es')
        textbox.configure(state=tk.DISABLED)

    def execute_btn4(self, condition, symbol, condition_number, year):
        self.bg.destroy()
        data2 = self.make_calculations(VALUES_CB_CALCULATE[5], year)
        data1 = self.make_calculations(VALUES_CB_CALCULATE[0], year)
        for i in range(len(data1) - 1, -1, -1):
            if not(condition(data2[i][1], condition_number)):
                del data1[i]
        self.show_table(data1)

        textbox = ctk.CTkTextbox(self.page, width=270, wrap='word', font=('Arial', 13))
        textbox.grid(row=0, column=5, padx=(10, 0), pady=(0, 0), sticky='nsew')
        textbox.insert('0.0',
                       f'Результаты:\n\nОбщее количество организаций: {len(data2)}\n'
                       f'Поголовье молочного стада на 100 га: {symbol} {condition_number}\n'
                       f'Итоговое количество организаций: {len(data1)}')
        export_btn = ctk.CTkButton(textbox, width=100, text='Экспорт',
                                  command=lambda: self.export_to_excel(textbox.get(0.0, tk.END).split('\n'), self.tree))
        export_btn.grid(row=0, column=0, sticky='es')
        textbox.configure(state=tk.DISABLED)

    def execute_btn5(self, condition, symbol, year):
        self.bg.destroy()
        data2 = self.make_calculations(VALUES_CB_CALCULATE[3], year)
        data1 = self.make_calculations(VALUES_CB_CALCULATE[7], year)
        for i in range(len(data2) - 1, -1, -1):
            if not(condition(data2[i][1], 0.0)):
                del data1[i]
        self.show_table(data1)

        textbox = ctk.CTkTextbox(self.page, width=270, wrap='word', font=('Arial', 13))
        textbox.grid(row=0, column=5, padx=(10, 0), pady=(0, 0), sticky='nsew')
        textbox.insert('0.0',
                       f'Результаты:\n\nОбщее количество организаций: {len(data2)}\n'
                       f'Количество рентабельных организаций: {len(data2) - len(data1)}\n'
                       f'Количество нерентабельных организаций: {len(data2) - (len(data2) - len(data1))}\n'
                       f'Доля {symbol} организаций: {round(len(data1) / len(data2), 3) * 100}%\n'
                       f'Итоговое количество организаций: {len(data1)}')
        export_btn = ctk.CTkButton(textbox, width=100, text='Экспорт',
                                  command=lambda: self.export_to_excel(textbox.get(0.0, tk.END).split('\n'), self.tree))
        export_btn.grid(row=0, column=0, sticky='es')
        textbox.configure(state=tk.DISABLED)
    
    def export_to_excel(self, text, tree):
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

                columns = [CONSTANTS[i] for i in tree['columns']]
                ws.append(columns)

                for item in tree.get_children():
                    values = tree.item(item)['values']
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


class Table(ctk.CTkToplevel):
    def __init__(self, table, column_names=None):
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
        self.protocol("WM_DELETE_WINDOW", self.on_closing) # при закрытии окна вызываем функцию
        self.create_table(column_names, self.table)

    def on_closing(self): # удаляем окно из словаря с открытыми окнами
        del OPENED_TOPLEVEL_WINDOW[self.table]
        self.app.edit_btn.configure(state=tk.DISABLED)
        self.destroy()

    def create_table(self, column_names, table):
        if table == 'Данные по молоку' or table == 'Данные по коровам':
            self.make_tree(column_names)
            self.db.c.execute(f'''SELECT {CONSTANTS[table]}.{f', {CONSTANTS[table]}.'.join(column_names)} 
                              FROM {CONSTANTS[table]} WHERE god = {self.app.combobox_years.get()}''')
            row = self.change_foreign_key(self.db.c.fetchall(), table)

            self.size(len(column_names), len(row))

            self.show_table(row)
        elif table in VALUES_CB:
            self.db.c.execute(f'''PRAGMA table_info({CONSTANTS[table]})''')
            column_names = tuple([i[1] for i in self.db.c.fetchall()])
            self.make_tree(column_names)

            self.db.c.execute(f'''SELECT * FROM {CONSTANTS[table]}''')
            row = self.change_foreign_key(self.db.c.fetchall(), table)

            self.size(len(column_names), len(row))

            self.show_table(row)
        else:
            self.make_calculations(table)

    def size(self, columns, rows): # в зависимости от размера таблицы задаем размер окна
        if rows < 36:
            self.geometry(f'{60 + (columns - 1) * 200}x{(rows) * 23 + 45}+400+100')
        else:
            self.geometry(f'{60 + (columns - 1) * 200}x{727}+400+100')

    def make_tree(self, column_names): # создание таблицы с заголовками
        self.tree = ttk.Treeview(self, columns=column_names,
                                 height=60, show='headings')

        self.tree.tag_configure('table', background="#ededed")
        self.tree.tag_configure('table1', background="white")

        for i in range(len(column_names)):
            if column_names[i] in 'idgod':
                self.tree.heading(column_names[i], text=CONSTANTS[column_names[i]],
                                  command=lambda c=column_names[i]: self.sort_tree_column(c, False))
                self.tree.column(column_names[i], width=40, anchor=tk.W)
                continue
            self.tree.heading(column_names[i], text=CONSTANTS[column_names[i]],
                              command=lambda c=column_names[i]: self.sort_tree_column(c, False))
            self.tree.column(column_names[i], width=200, anchor=tk.CENTER)

        ysb = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=ysb.set)
        self.tree.grid(row=1, column=0, sticky=tk.W)
        ysb.grid(row=1, column=1, sticky=tk.N + tk.S)
        self.rowconfigure(1, weight=1)
        self.columnconfigure(1, weight=1)

        self.tree.bind('<<TreeviewSelect>>', self.on_treeview_select)

        self.export_btn = ctk.CTkButton(self, width=60, height=20, text='Экспорт', corner_radius=0, anchor=tk.W,
                                        fg_color='lightgrey', text_color='black', hover_color='#b0b0b0',
                                        command=lambda: self.app.export_to_excel(self.table.split('\n'), self.tree))
        self.export_btn.grid(row=0, column=0, sticky='w')

    def on_treeview_select(self, event):
        self.app.item = self.tree.focus()
        self.app.last_choice = self.table
        self.app.table_row_values = self.tree.item(self.app.item, 'values')
        if self.app.last_choice not in 'Субъекты':
            self.app.fk = self.app.table_row_values[-1]
        else:
            self.app.fk = None
        if self.app.last_choice not in VALUES_CB_CALCULATE:
            self.app.edit_btn.configure(state=tk.NORMAL)
        else:
            self.app.edit_btn.configure(state=tk.DISABLED)

    def change_foreign_key(self, lst, table): # замена внешних ключей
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

    def show_table(self, values): # заполнение и вывод значений столбцов на экран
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

    def make_calculations(self, column_name, god=2022):
        self.app.edit_btn.configure(state=tk.DISABLED)
        self.app.last_choice = column_name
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

            self.make_tree(column_names)
            row = self.change_foreign_key(result, table)

            self.size(len(column_names), len(row))

            self.show_table(row)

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

            self.make_tree(column_names)
            row = self.change_foreign_key(result, table)

            self.size(len(column_names), len(row))

            self.show_table(row)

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

            self.make_tree(column_names)
            row = self.change_foreign_key(result, table)

            self.size(len(column_names), len(row))

            self.show_table(row)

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

            self.make_tree(column_names)
            row = self.change_foreign_key(result, table)

            self.size(len(column_names), len(row))

            self.show_table(row)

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
                    calc = int(data_milk[i][1] / data_milk2[i][1] * 100)
                    result.append((data_milk[i][0], calc, data_milk[i][2]))
                except ZeroDivisionError:
                    result.append((data_milk[i][0], 0, data_milk[i][2]))
                else:
                    pass

            column_names[1] = column_name

            self.make_tree(column_names)
            row = self.change_foreign_key(result, table)

            self.size(len(column_names), len(row))

            self.show_table(row)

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
            column_names.append('id')

            data_org = self.get_values(column_names, table, god, indexes=indexes_of_organization)

            del column_names[-1]

            result = []
            for i in range(len(data_cow)):
                try:
                    calc = round(data_cow[i][1] / data_org[i][2] * 100, 1)
                    result.append((data_cow[i][0], calc, data_org[i][1]))
                except ZeroDivisionError:
                    result.append((data_cow[i][0], 0, data_org[i][1]))
                else:
                    pass

            column_names[0] = 'god'
            column_names[1] = column_name

            self.make_tree(column_names)

            self.size(len(column_names), len(result))

            self.show_table(result)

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

            self.make_tree(column_names)
            row = self.change_foreign_key(result, table)

            self.size(len(column_names), len(row))

            self.show_table(row)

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
                    calc = round((data_milk[i][1] - data_milk2[i][1]) / data_milk2[i][1] * 100, 1)
                    result.append((data_milk[i][0], calc, data_milk[i][2]))
                except ZeroDivisionError:
                    result.append((data_milk[i][0], 0, data_milk[i][2]))
                else:
                    pass

            column_names[1] = column_name

            self.make_tree(column_names)
            row = self.change_foreign_key(result, table)

            self.size(len(column_names), len(row))

            self.show_table(row)

    def get_values(self, column_names, table, god, indexes=None):
        if 'god' in column_names:
            self.db.c.execute(f'''SELECT {table}.{column_names[0]}, {table}.{column_names[1]},
                                      {table}.{column_names[2]} FROM {table} WHERE god = {god} 
                                      ORDER BY {column_names[-1]}''')
            return self.db.c.fetchall()
        if indexes is not None:
            self.db.c.execute(f'''SELECT {table}.{column_names[0]}, {table}.{column_names[1]},
                                                  {table}.{column_names[2]} FROM {table} 
                                                  WHERE id IN {indexes}
                                                  ORDER BY {column_names[-1]}''')
            return self.db.c.fetchall()
        self.db.c.execute(f'''SELECT {table}.{column_names[0]}, {table}.{column_names[1]},
                          {table}.{column_names[2]} FROM {table} ORDER BY {column_names[-1]}''')
        return self.db.c.fetchall()


class AddData(ctk.CTkToplevel):
    def __init__(self):
        super().__init__()
        self.title('Добавить данные')
        self.geometry('300x300+700+350')
        self.resizable(False, False)
        self.transient(app)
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
             'Данные по молоку и коровам'], command=self.make_entry_fields, dynamic_resizing=False)
        self.optionmenu.grid(row=1, column=0, columnspan=2, padx=(20, 0), pady=(5, 0), sticky='w')

        self.page = ctk.CTkFrame(self)
        self.page.grid(row=2, column=0, rowspan=5, columnspan=9, padx=(0, 0), pady=(20, 0), sticky='nsew')

        self.make_entry_fields(self.optionmenu.get())

    def size(self):
        if self.optionmenu.get() in 'Субъекты':
            self.geometry('266x207')
        elif self.optionmenu.get() in 'Данные по молоку и коровам':
            self.geometry('1115x286')
        elif self.optionmenu.get() in 'Организации':
            self.geometry('606x226')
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
            self.label1 = ctk.CTkLabel(self.page, text='Наименование', anchor=tk.CENTER, font=('Arial', 14))
            self.label1.grid(row=0, column=0, padx=(20, 0), pady=(10, 0))

            self.label2 = ctk.CTkLabel(self.page, text='Площадь сельскохозяйственных угодий (га)', anchor=tk.CENTER,
                                       font=('Arial', 14), wraplength=130)
            self.label2.grid(row=0, column=1, padx=(20, 0), pady=(10, 0))

            self.label3 = ctk.CTkLabel(self.page, text='Район', anchor=tk.CENTER, font=('Arial', 14))
            self.label3.grid(row=0, column=2, padx=(20, 0), pady=(10, 0))

            self.entry1 = ctk.CTkEntry(self.page)
            self.entry1.grid(row=1, column=0, padx=(20, 0), pady=(0, 0))

            self.entry2 = ctk.CTkEntry(self.page)
            self.entry2.grid(row=1, column=1, padx=(20, 0), pady=(0, 0))

            self.db.c.execute(f'''SELECT nazvanie FROM raion''')
            values = self.db.c.fetchall()
            for i in range(len(values)):
                values[i] = str(*values[i])

            self.combobox = ctk.CTkComboBox(self.page, width=160, values=values, state='readonly')
            self.combobox.grid(row=1, column=2, padx=(20, 0), pady=(0, 0))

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

            self.entry1 = ctk.CTkEntry(self.page, width=45)
            self.entry1.grid(row=1, column=0, padx=(20, 0), pady=(0, 0))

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

            self.db.c.execute(f'''SELECT nazvanie FROM organization''')
            values = self.db.c.fetchall()
            for i in range(len(values)):
                values[i] = str(*values[i])

            self.combobox = ctk.CTkComboBox(self.page, width=160, values=values, state='readonly')
            self.combobox.grid(row=1, column=7, padx=(20, 0), pady=(0, 0))
            self.add_btn = ctk.CTkButton(self.page, width=80, text='Добавить', command=self.open_agree)
            self.add_btn.grid(row=3, column=8, padx=(10, 7), pady=(10, 7))

            self.flag = False

    def insert_data(self):
        try:
            if self.optionmenu.get() in 'Субъекты':
                self.db.c.execute(
                    f'''INSERT INTO {CONSTANTS[self.optionmenu.get()]}(nazvanie) VALUES ("{self.entry1.get()}")''')
                self.db.conn.commit()
            elif self.optionmenu.get() in 'Зоны':
                self.db.c.execute(f'''SELECT id FROM subject WHERE nazvanie = '{self.combobox.get()}' ''')
                pk = self.db.c.fetchall()[0][0]
                self.db.c.execute(
                    f'''INSERT INTO zona(nazvanie, id_subject) VALUES ("{self.entry1.get()}", {pk})''')
                self.db.conn.commit()
            elif self.optionmenu.get() in 'Районы':
                self.db.c.execute(f'''SELECT id FROM zona WHERE nazvanie = '{self.combobox.get()}' ''')
                pk = self.db.c.fetchall()[0][0]
                self.db.c.execute(
                    f'''INSERT INTO raion(nazvanie, id_zona) VALUES ("{self.entry1.get()}", {pk})''')
                self.db.conn.commit()
            elif self.optionmenu.get() in 'Организации':
                self.db.c.execute(f'''SELECT id FROM raion WHERE nazvanie = '{self.combobox.get()}' ''')
                pk = self.db.c.fetchall()[0][0]
                self.db.c.execute(
                    f'''INSERT INTO organization(nazvanie, ploshad_selskoxozyastvennih_ugodiy, id_raion) VALUES 
                    ("{self.entry1.get()}", {self.entry2.get()}, {pk})''')
                self.db.conn.commit()
            elif self.optionmenu.get() in 'Данные по молоку и коровам':
                self.db.c.execute(f'''SELECT id FROM organization WHERE nazvanie = '{self.combobox.get()}' ''')
                pk = self.db.c.fetchall()[0][0]
                self.db.c.execute(
                    f'''INSERT INTO cow VALUES ({self.entry1.get()}, {self.entry2.get()}, {self.entry3.get()}, 
                                                {self.entry4.get()}, {pk})''')
                self.db.conn.commit()

                self.db.c.execute(
                    f'''INSERT INTO milk VALUES ({self.entry1.get()}, {self.entry6.get()}, {self.entry7.get()}, 
                                                {self.entry8.get()}, {self.entry9.get()}, {self.entry10.get()}, 
                                                {self.entry11.get()}, {pk})''')
                self.db.conn.commit()
        except (sqlite3.OperationalError, IndexError):
            raise Error('Значения введены неверно')
        else:
            pass

    def open_agree(self):
        Agree(self.handle_agree_result)

    def handle_agree_result(self, flag):
        if flag:
            self.insert_data()
            self.on_closing()


class EditData(ctk.CTkToplevel):
    def __init__(self, table, table_row_values, fk):
        super().__init__()
        self.title('Изменить данные')
        self.resizable(False, False)
        self.geometry('300x300+700+350')
        self.transient(app)
        self.db = db
        self.table = table
        self.table_row_values = table_row_values
        self.fk = fk
        self.app = app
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
            self.geometry('1123x146')
        elif self.table in 'Данные по коровам':
            self.geometry('720x129+200+200')
        elif self.table in 'Организации':
            self.geometry('606x130')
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
            self.label1 = ctk.CTkLabel(self.page, text='Наименование', anchor=tk.CENTER, font=('Arial', 14))
            self.label1.grid(row=0, column=0, padx=(20, 0), pady=(10, 0))

            self.label2 = ctk.CTkLabel(self.page, text='Площадь сельскохозяйственных угодий (га)', anchor=tk.CENTER,
                                       font=('Arial', 14), wraplength=130)
            self.label2.grid(row=0, column=1, padx=(20, 0), pady=(10, 0))

            self.label3 = ctk.CTkLabel(self.page, text='Район', anchor=tk.CENTER, font=('Arial', 14))
            self.label3.grid(row=0, column=2, padx=(20, 0), pady=(10, 0))

            self.entry1 = ctk.CTkEntry(self.page)
            self.entry1.grid(row=1, column=0, padx=(20, 0), pady=(0, 0))
            self.entry1.insert(0, self.table_row_values[1])

            self.entry2 = ctk.CTkEntry(self.page)
            self.entry2.grid(row=1, column=1, padx=(20, 0), pady=(0, 0))
            self.entry2.insert(0, self.table_row_values[2])

            self.db.c.execute(f'''SELECT nazvanie FROM raion ORDER BY nazvanie''')
            values = self.db.c.fetchall()
            for i in range(len(values)):
                values[i] = str(*values[i])

            self.combobox = ctk.CTkComboBox(self.page, width=160, values=values, state='readonly')
            self.combobox.grid(row=1, column=2, padx=(20, 0), pady=(0, 0))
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

            self.entry1 = ctk.CTkEntry(self.page, width=45)
            self.entry1.grid(row=1, column=0, padx=(20, 0), pady=(15, 0))
            self.entry1.insert(0, self.table_row_values[0])

            self.entry2 = ctk.CTkEntry(self.page, width=100)
            self.entry2.grid(row=1, column=1, padx=(20, 0), pady=(15, 0))
            self.entry2.insert(0, self.table_row_values[1])

            self.entry3 = ctk.CTkEntry(self.page, width=100)
            self.entry3.grid(row=1, column=2, padx=(20, 0), pady=(15, 0))
            self.entry3.insert(0, self.table_row_values[2])

            self.entry4 = ctk.CTkEntry(self.page, width=100)
            self.entry4.grid(row=1, column=3, padx=(20, 0), pady=(15, 0))
            self.entry4.insert(0, self.table_row_values[3])

            self.db.c.execute(f'''SELECT nazvanie FROM organization ORDER BY nazvanie''')
            values = self.db.c.fetchall()
            for i in range(len(values)):
                values[i] = str(*values[i])

            self.combobox = ctk.CTkComboBox(self.page, width=160, values=values, state='readonly')
            self.combobox.grid(row=1, column=4, padx=(20, 0), pady=(15, 0))
            self.combobox.set(self.table_row_values[-1])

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

            self.entry1 = ctk.CTkEntry(self.page, width=45)
            self.entry1.grid(row=1, column=0, padx=(20, 0), pady=(0, 0))
            self.entry1.insert(0, self.table_row_values[0])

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

            self.db.c.execute(f'''SELECT nazvanie FROM organization ORDER BY nazvanie''')
            values = self.db.c.fetchall()
            for i in range(len(values)):
                values[i] = str(*values[i])

            self.combobox = ctk.CTkComboBox(self.page, width=160, values=values, state='readonly')
            self.combobox.grid(row=1, column=7, padx=(20, 0), pady=(0, 0))
            self.combobox.set(self.table_row_values[-1])

            self.edit_btn = ctk.CTkButton(self.page, width=80, text='Изменить', command=self.open_agree)
            self.edit_btn.grid(row=2, column=8, padx=(20, 7), pady=(10, 7))

    def update_data(self):
        try:
            if self.table in 'Субъекты':
                self.db.c.execute(
                    f'''UPDATE subject SET nazvanie='{self.entry1.get()}' WHERE id={self.table_row_values[0]}''')
                self.db.conn.commit()
            elif self.table in 'Зоны':
                self.db.c.execute(f'''SELECT id FROM subject WHERE nazvanie='{self.combobox.get()}' ''')
                fk = self.db.c.fetchall()[0][0]
                self.db.c.execute(
                    f'''UPDATE zona SET nazvanie='{self.entry1.get()}', id_subject={fk}
                    WHERE id={self.table_row_values[0]}''')
                self.db.conn.commit()
            elif self.table in 'Районы':
                self.db.c.execute(f'''SELECT id FROM zona WHERE nazvanie='{self.combobox.get()}' ''')
                fk = self.db.c.fetchall()[0][0]
                self.db.c.execute(
                    f'''UPDATE raion SET nazvanie='{self.entry1.get()}', id_zona={fk}
                    WHERE id={self.table_row_values[0]}''')
                self.db.conn.commit()
            elif self.table in 'Организации':
                self.db.c.execute(f'''SELECT id FROM raion WHERE nazvanie='{self.combobox.get()}' ''')
                fk = self.db.c.fetchall()[0][0]
                self.db.c.execute(
                    f'''UPDATE organization SET nazvanie='{self.entry1.get()}', 
                    ploshad_selskoxozyastvennih_ugodiy={self.entry2.get()}, id_raion={fk}
                    WHERE id={self.table_row_values[0]}''')
                self.db.conn.commit()
            elif self.table in 'Данные по коровам':
                self.db.c.execute(f'''SELECT id FROM organization WHERE nazvanie='{self.table_row_values[-1]}' ''')
                fk_old = self.db.c.fetchall()[0][0]
                self.db.c.execute(f'''SELECT id FROM organization WHERE nazvanie='{self.combobox.get()}' ''')
                fk_new = self.db.c.fetchall()[0][0]
                self.db.c.execute(
                    f'''UPDATE cow SET god={self.entry1.get()}, srednegodovoe_pogolovie={self.entry2.get()},
                    zatrati_na_molochnoe_stado={self.entry3.get()}, priplod={self.entry4.get()},
                    id_organization={fk_new} WHERE god={self.table_row_values[0]} 
                    AND id_organization={fk_old}''')
                self.db.conn.commit()
            elif self.table in 'Данные по молоку':
                self.db.c.execute(f'''SELECT id FROM organization WHERE nazvanie='{self.table_row_values[-1]}' ''')
                fk_old = self.db.c.fetchall()[0][0]
                self.db.c.execute(f'''SELECT id FROM organization WHERE nazvanie='{self.combobox.get()}' ''')
                fk_new = self.db.c.fetchall()[0][0]
                self.db.c.execute(
                    f'''UPDATE milk SET god={self.entry1.get()}, proizvedeno_moloka={self.entry2.get()},
                                proizvodstvennaya_sebestoimost_moloka={self.entry3.get()}, 
                                realizovano_moloka={self.entry4.get()}, 
                                polnaya_sebestoimost_realizovanogo_moloka={self.entry5.get()},
                                virychka_ot_realizacii_moloka={self.entry6.get()},
                                gosudarstvennaya_podderska_molochnoy_otrasli={self.entry7.get()},
                                id_organization={fk_new} WHERE god={self.table_row_values[0]} 
                                AND id_organization={fk_old}''')
                self.db.conn.commit()
        except (sqlite3.OperationalError, IndexError):
            raise Error('Введены неверные значения')
        else:
            pass

    def open_agree(self):
        Agree(self.handle_agree_result)

    def handle_agree_result(self, flag):
        if flag:
            self.update_data()
            self.on_closing()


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
        self.transient(app)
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
        elif self.combobox.get() in '>':
            self.app.execute_btn1(lambda x, y: x > y, '>', self.combobox1.get(), int(self.combobox2.get()))
        elif self.combobox.get() in '>=':
            self.app.execute_btn1(lambda x, y: x >= y, '>=', self.combobox1.get(), int(self.combobox2.get()))
        elif self.combobox.get() in '<':
            self.app.execute_btn1(lambda x, y: x < y, '<', self.combobox1.get(), int(self.combobox2.get()))
        elif self.combobox.get() in '<=':
            self.app.execute_btn1(lambda x, y: x <= y, '<=', self.combobox1.get(), int(self.combobox2.get()))
        elif self.combobox.get() in '=':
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
        elif self.combobox.get() in '>':
            self.app.execute_btn2(lambda x, y: x > y, '>', int(self.entry.get()), int(self.combobox2.get()))
        elif self.combobox.get() in '>=':
            self.app.execute_btn2(lambda x, y: x >= y, '>=', int(self.entry.get()), int(self.combobox2.get()))
        elif self.combobox.get() in '<':
            self.app.execute_btn2(lambda x, y: x < y, '<', int(self.entry.get()), int(self.combobox2.get()))
        elif self.combobox.get() in '<=':
            self.app.execute_btn2(lambda x, y: x <= y, '<=', int(self.entry.get()), int(self.combobox2.get()))
        elif self.combobox.get() in '=':
            self.app.execute_btn2(lambda x, y: x == y, '=', int(self.entry.get()), int(self.combobox2.get()))
        self.destroy()

    def init_entry3(self):
        self.geometry('395x170')
        self.logo1 = ctk.CTkLabel(self, text='Среднегодовой удой', font=('Arial', 14), wraplength=110,
                                  anchor='s')
        self.logo1.grid(row=0, column=0, padx=(20, 0), pady=(15, 5))
        self.logo2 = ctk.CTkLabel(self, text='Значение среднегодового удоя', font=('Arial', 14), wraplength=110,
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
        elif self.combobox.get() in '>':
            self.app.execute_btn3(lambda x, y: x > y, '>', float(self.entry.get()), int(self.combobox2.get()))
        elif self.combobox.get() in '>=':
            self.app.execute_btn3(lambda x, y: x >= y, '>=', float(self.entry.get()), int(self.combobox2.get()))
        elif self.combobox.get() in '<':
            self.app.execute_btn3(lambda x, y: x < y, '<', float(self.entry.get()), int(self.combobox2.get()))
        elif self.combobox.get() in '<=':
            self.app.execute_btn3(lambda x, y: x <= y, '<=', float(self.entry.get()), int(self.combobox2.get()))
        elif self.combobox.get() in '=':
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
        elif self.combobox.get() in '>':
            self.app.execute_btn4(lambda x, y: x > y, '>', int(self.entry.get()), int(self.combobox2.get()))
        elif self.combobox.get() in '>=':
            self.app.execute_btn4(lambda x, y: x >= y, '>=', int(self.entry.get()), int(self.combobox2.get()))
        elif self.combobox.get() in '<':
            self.app.execute_btn4(lambda x, y: x < y, '<', int(self.entry.get()), int(self.combobox2.get()))
        elif self.combobox.get() in '<=':
            self.app.execute_btn4(lambda x, y: x <= y, '<=', int(self.entry.get()), int(self.combobox2.get()))
        elif self.combobox.get() in '=':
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


class Agree(ctk.CTkToplevel):
    def __init__(self, callback):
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
        self.grab_set()
        self.init_main()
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


class DB:
    def __init__(self):
        self.conn = sqlite3.connect('db.db')
        self.c = self.conn.cursor()
        self.conn.commit()


if __name__ == "__main__":
    db = DB()
    db.c.execute('''SELECT DISTINCT cow.god FROM cow''')
    YEARS = db.c.fetchall()
    AVAILABLE_YEARS = []
    for i in range(len(YEARS)):
        AVAILABLE_YEARS.append(str(YEARS[i][0]))
    app = App()
    app.mainloop()

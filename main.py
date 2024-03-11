import tkinter as tk
from tkinter import ttk
import customtkinter as ctk
import sqlite3
from config import *

ctk.set_appearance_mode("light")  # Modes: "System" (standard), "Dark", "Light"
ctk.set_default_color_theme("blue")  # Themes: "blue" (standard), "green", "dark-blue"

OPENED_TOPLEVEL_WINDOW = {}

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("База данных")
        self.geometry(f"{1100}x{580}")
        self.db = db
        self.row = None
        self.toplevel_window = None
        self.init_main()

    def init_main(self):
        self.grid_columnconfigure(4, weight=1)
        self.toolbar = ctk.CTkFrame(self, width=50, height=50, corner_radius=0)
        self.toolbar.grid(row=0, column=0, columnspan=5, sticky='ew')
        self.toolbar.grid_columnconfigure(0, weight=1)

        self.segments_btn = ctk.CTkSegmentedButton(self.toolbar, corner_radius=5, width=0, height=50)
        self.segments_btn.grid(row=0, column=0, padx=(20, 20), pady=(10, 10), sticky="ew")
        self.segments_btn.configure(values=['Главная', 'Таблицы', 'Данные', 'Отчеты', 'О программе'],
                                    font=('Arial', 17),
                                    text_color='black', unselected_color='#ebebeb', fg_color='#dbdbdb', corner_radius=7,
                                    command=self.show_interface)

        self.segments_btn.set('Главная')
        self.make_main_interface()


    def show_interface(self, value):
        if value == 'Главная':
            self.page.grid_remove()
            self.xsb.grid_remove()
            self.ysb.grid_remove()
            self.make_main_interface()
        elif value == 'Таблицы':
            self.page.grid_remove()
            self.xsb.grid_remove()
            self.ysb.grid_remove()
            self.make_table_interface()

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
        column_names.extend(VALUES_CB_CALCULATE)

        self.page = ttk.Treeview(self, columns=column_names,
                                 height=45, show='headings')

        self.page.tag_configure('table', background="#ededed")
        self.page.tag_configure('table1', background="white")

        for i in range(len(column_names)):
            if column_names[i] in 'god':
                self.page.heading(column_names[i], text=CONSTANTS[column_names[i]])
                self.page.column(column_names[i], width=40, anchor=tk.W)
                continue
            self.page.heading(column_names[i], text=CONSTANTS[column_names[i]],
                              command=lambda c=column_names[i]: self.sort_tree_column(c, False))
            self.page.column(column_names[i], width=200, anchor=tk.CENTER)

        self.ysb = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.page.yview)
        self.xsb = ttk.Scrollbar(self, orient=tk.HORIZONTAL, command=self.page.xview)
        self.page.configure(yscrollcommand=self.ysb.set, xscrollcommand=self.xsb.set)
        self.page.grid(row=1, column=0, rowspan=2, columnspan=5, sticky='new')
        self.ysb.grid(row=1, column=5, sticky=tk.N + tk.S)
        self.xsb.grid(row=2, column=0, columnspan=5, sticky=tk.W + tk.E)
        self.grid_rowconfigure(1, weight=1)
        self.page.grid_rowconfigure(0, weight=1)
        self.page.grid_columnconfigure(0, weight=1)

        if self.row is None:
            self.db.c.execute(f'''
    SELECT cow.god, subject.nazvanie, zona.nazvanie, raion.nazvanie, organization.nazvanie,
    milk.proizvedeno_moloka, milk.proizvodstvennaya_sebestoimost_moloka, milk.realizovano_moloka,
    milk.polnaya_sebestoimost_realizovanogo_moloka, milk.virychka_ot_realizacii_moloka, 
    milk.gosudarstvennaya_podderska_molochnoy_otrasli, cow.srednegodovoe_pogolovie, cow.zatrati_na_molochnoe_stado, cow.priplod 
    FROM subject 
    join zona on subject.id = zona.id_subject 
    join raion on zona.id = raion.id_zona
    join organization on raion.id = organization.id_raion
    join milk on milk.id_organization = organization.id
    join cow on cow.id_organization = organization.id''')
            row1 = tuple([i for i in self.db.c.fetchall()])
            row2 = []
            table = 'milk'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'proizvedeno_moloka':
                    column_names.append(_column_names[i])

            data_milk = self.get_values(column_names, table)

            table = 'cow'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'srednegodovoe_pogolovie':
                    column_names.append(_column_names[i])

            data_cow = self.get_values(column_names, table)

            result = []
            for i in range(len(data_milk)):
                calc = round(data_milk[i][0] * 100 / data_cow[i][0], 2)
                result.append(calc)

            row2.append(tuple(result.copy()))


            table = 'cow'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'priplod':
                    column_names.append(_column_names[i])

            data_cow = self.get_values(column_names, table)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'srednegodovoe_pogolovie':
                    column_names.append(_column_names[i])

            data_cow2 = self.get_values(column_names, table)

            result = []
            for i in range(len(data_cow)):
                calc = round(data_cow[i][0] / data_cow2[i][0] * 100, 2)
                result.append(calc)

            row2.append(tuple(result.copy()))


            table = 'cow'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'zatrati_na_molochnoe_stado':
                    column_names.append(_column_names[i])

            data_milk = self.get_values(column_names, table)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'srednegodovoe_pogolovie':
                    column_names.append(_column_names[i])

            data_cow2 = self.get_values(column_names, table)

            result = []
            for i in range(len(data_milk)):
                calc = round(data_milk[i][0] / data_cow2[i][0], 2)
                result.append(calc)

            row2.append(tuple(result.copy()))


            table = 'milk'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'polnaya_sebestoimost_realizovanogo_moloka':
                    column_names.append(_column_names[i])

            data_milk = self.get_values(column_names, table)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'virychka_ot_realizacii_moloka':
                    column_names.append(_column_names[i])

            data_milk2 = self.get_values(column_names, table)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'realizovano_moloka':
                    column_names.append(_column_names[i])

            data_milk3 = self.get_values(column_names, table)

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

            data_milk = self.get_values(column_names, table)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'proizvedeno_moloka':
                    column_names.append(_column_names[i])

            data_milk2 = self.get_values(column_names, table)
            result = []
            for i in range(len(data_milk)):
                calc = int(data_milk[i][0] / data_milk2[i][0] * 100)
                result.append(calc)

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
                    self.page.insert('', tk.END, values=r, tags='table')
                    flag = False
                else:
                    self.page.insert('', tk.END, values=r)
                    flag = True
        else:
            flag = True
            for r in self.row:
                if flag:
                    self.page.insert('', tk.END, values=r, tags='table')
                    flag = False
                else:
                    self.page.insert('', tk.END, values=r)
                    flag = True

    def get_values(self, column_names, table):
        self.db.c.execute(f'''SELECT {table}.{column_names[0]} FROM {table} ORDER BY god''')
        return self.db.c.fetchall()

    def sort_tree_column(self, column, reverse):
        items = self.page.get_children('')
        data = []

        for child in items:
            if self.page.set(child, column).isdigit():
                data.append((int(self.page.set(child, column)), child))
                continue
            else:
                if '.' in self.page.set(child, column):
                    ind = self.page.set(child, column).index('.')
                    if self.page.set(child, column)[ind + 1].isdigit() and self.page.set(child, column)[ind - 1].isdigit():
                        data.append((float(self.page.set(child, column)), child))
                        continue
                    else:
                        data.append((self.page.set(child, column), child))
                        continue
                else:
                    data.append((self.page.set(child, column), child))
                    continue

        data.sort(reverse=reverse)

        flag = True
        for index, (_, child) in enumerate(data):
            if flag:
                self.page.move(child, '', index)
                self.page.item(child, tags='table')
                flag = False
            else:
                self.page.move(child, '', index)
                self.page.item(child, tags=('table1',))
                flag = True

        self.page.heading(column, command=lambda c=column: self.sort_tree_column(c, not reverse))

    def make_table_interface(self):
        self.page = ctk.CTkFrame(self, fg_color='#ebebeb') #ebebeb
        self.page.grid(row=1, column=0, rowspan=11, columnspan=5, pady=30, sticky='nsew')

        self.window_1 = ctk.CTkFrame(self.page, width=300, height=300)
        self.window_1.grid(row=0, column=0, rowspan=6, padx=(30, 0), pady=0, sticky='nsew')

        self.logo1 = ctk.CTkLabel(self.window_1, text='Выберите таблицу', anchor=tk.CENTER,
                                 width=300, font=('Arial', 15))
        self.logo1.grid(row=0, column=0, padx=(0, 0), pady=(15, 8))

        self.optionmenu1 = ctk.CTkOptionMenu(self.window_1, dynamic_resizing=False,
                                            values=VALUES_CB + VALUES_CB_CALCULATE, width=180)
        self.optionmenu1.grid(row=1, column=0, padx=(15, 0), pady=0, sticky='w')

        self.show_btn1 = ctk.CTkButton(self.window_1, text='Показать таблицу', anchor=tk.W, command=self.open_table)
        self.show_btn1.grid(row=2, column=0, padx=(15, 0), pady=(10, 0), sticky='w')

        # self.radio_var = tk.IntVar(value=0)
        # self.radio_btn1 = ctk.CTkRadioButton(self.window_1, text=VALUES_CB[0], variable=self.radio_var, value=0)
        # self.radio_btn1.grid(row=1, column=0, padx=(10, 0), pady=(0, 0), sticky='w')
        # self.radio_btn2 = ctk.CTkRadioButton(self.window_1, text=VALUES_CB[1], variable=self.radio_var, value=1)
        # self.radio_btn2.grid(row=2, column=0, padx=(10, 0), pady=(10, 0), sticky='w')
        # self.radio_btn3 = ctk.CTkRadioButton(self.window_1, text=VALUES_CB[2], variable=self.radio_var, value=2)
        # self.radio_btn3.grid(row=3, column=0, padx=(10, 0), pady=(10, 0), sticky='w')
        # self.radio_btn4 = ctk.CTkRadioButton(self.window_1, text=VALUES_CB[3], variable=self.radio_var, value=3)
        # self.radio_btn4.grid(row=4, column=0, padx=(10, 0), pady=(10, 0), sticky='w')
        # self.radio_btn5 = ctk.CTkRadioButton(self.window_1, text=VALUES_CB[4], variable=self.radio_var, value=4)
        # self.radio_btn5.grid(row=5, column=0, padx=(10, 0), pady=(10, 0), sticky='w')
        # self.radio_btn6 = ctk.CTkRadioButton(self.window_1, text=VALUES_CB[5], variable=self.radio_var, value=5)
        # self.radio_btn6.grid(row=6, column=0, padx=(10, 0), pady=(10, 0), sticky='w')
        # self.radio_btn7 = ctk.CTkRadioButton(self.window_1, text=VALUES_CB_CALCULATE[0], variable=self.radio_var, value=6)
        # self.radio_btn7.grid(row=7, column=0, padx=(10, 0), pady=(10, 0), sticky='w')
        # self.radio_btn8 = ctk.CTkRadioButton(self.window_1, text=VALUES_CB_CALCULATE[1], variable=self.radio_var, value=7)
        # self.radio_btn8.grid(row=8, column=0, padx=(10, 0), pady=(10, 0), sticky='w')
        # self.radio_btn9 = ctk.CTkRadioButton(self.window_1, text=VALUES_CB_CALCULATE[2], variable=self.radio_var, value=8)
        # self.radio_btn9.grid(row=9, column=0, padx=(10, 0), pady=(10, 0), sticky='w')
        # self.radio_btn10 = ctk.CTkRadioButton(self.window_1, text=VALUES_CB_CALCULATE[3], variable=self.radio_var, value=9)
        # self.radio_btn10.grid(row=10, column=0, padx=(10, 0), pady=(10, 0), sticky='w')
        # self.radio_btn11 = ctk.CTkRadioButton(self.window_1, text=VALUES_CB_CALCULATE[4], variable=self.radio_var, value=10)
        # self.radio_btn11.grid(row=11, column=0, padx=(10, 0), pady=(10, 15), sticky='w')

        self.window_2 = ctk.CTkFrame(self.page, width=300, height=300)
        self.window_2.grid(row=0, column=1, rowspan=6, padx=10, pady=0, sticky='nsew')

        # self.check_box1 = ctk.CTkCheckBox(self.window_2, width=300, command=self.checkbox, onvalue='on', offvalue='off')
        # self.check_box1.grid(row=0, column=1, padx=(15, 0), pady=15, sticky='w')

    def open_table(self):
        value = self.optionmenu1.get()
        if value not in OPENED_TOPLEVEL_WINDOW: # проверка, открыто ли окно
            self.toplevel_window = Table(value)
            OPENED_TOPLEVEL_WINDOW[value] = self.toplevel_window # заносим новое окно в словарь
        else:
            self.toplevel_window = OPENED_TOPLEVEL_WINDOW[value] # если окно существует, фокусируемся на него
            self.toplevel_window.focus()


class Table(ctk.CTkToplevel):
    def __init__(self, table):
        super().__init__()
        self.title(table)
        self.resizable(False, True)
        self.after(100, self.focus)
        self.db = db
        self.table = table
        self.protocol("WM_DELETE_WINDOW", self.on_closing) # при закрытии окна вызываем функцию
        self.create_table(self.table)

    def on_closing(self): # удаляем окно из словаря с открытыми окнами
        del OPENED_TOPLEVEL_WINDOW[self.table]
        self.destroy()

    def create_table(self, table='Субъекты'):
        if table in VALUES_CB:
            self.db.c.execute(f'''PRAGMA table_info({CONSTANTS[table]})''')
            column_names = tuple([i[1] for i in self.db.c.fetchall()])
            self.make_tree(column_names)

            self.db.c.execute(f'''SELECT * FROM {CONSTANTS[table]}''')
            row = self.change_foreign_key(self.db.c.fetchall(), table, len(column_names))

            self.size(len(column_names), len(row))

            self.show_table(row)
        else:
            self.make_calculations(table)

    def size(self, columns, rows): # в зависимости от размера таблицы задаем размер окна
        if rows < 36:
            self.geometry(f'{60 + (columns - 1) * 200}x{(rows) * 23 + 25}+400+100')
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
        self.tree.grid(row=0, column=0, sticky=tk.W)
        ysb.grid(row=0, column=1, sticky=tk.N + tk.S)
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

    def change_foreign_key(self, lst, table, count_columns): # замена внешних ключей
        if count_columns > 2:
            if CONSTANTS[table] in 'cowmilk':
                name = TABLES[-1]
            else:
                id_name = TABLES.index(CONSTANTS[table]) - 1
                name = TABLES[id_name]
            for i in range(len(lst)):
                lst[i] = list(lst[i])
                self.db.c.execute(
                    f'''SELECT DISTINCT {name}.nazvanie FROM {name} JOIN {CONSTANTS[table]} ON {name}.id = {lst[i][-1]}''')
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
                    if self.tree.set(child, column)[ind + 1].isdigit() and self.tree.set(child, column)[ind - 1].isdigit():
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
        if column_name in VALUES_CB_CALCULATE[0]:
            table = 'milk'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godproizvedeno_molokaid_organization':
                    column_names.append(_column_names[i])

            data_milk = self.get_values(column_names, table)

            table = 'cow'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godsrednegodovoe_pogolovieid_organization':
                    column_names.append(_column_names[i])

            data_cow = self.get_values(column_names, table)

            result = []
            for i in range(len(data_milk)):
                calc = round(data_milk[i][1] * 100 / data_cow[i][1], 2)
                result.append((data_milk[i][0], calc, data_milk[i][2]))

            column_names[1] = column_name

            self.make_tree(column_names)
            row = self.change_foreign_key(result, table, len(column_names))

            self.size(len(column_names), len(row))

            self.show_table(row)

        if column_name in VALUES_CB_CALCULATE[1]:
            table = 'cow'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godpriplodid_organization':
                    column_names.append(_column_names[i])

            data_cow = self.get_values(column_names, table)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godsrednegodovoe_pogolovieid_organization':
                    column_names.append(_column_names[i])

            data_cow2 = self.get_values(column_names, table)

            result = []
            for i in range(len(data_cow)):
                calc = round(data_cow[i][1] / data_cow2[i][1] * 100, 2)
                result.append((data_cow[i][0], calc, data_cow[i][2]))

            column_names[1] = column_name

            self.make_tree(column_names)
            row = self.change_foreign_key(result, table, len(column_names))

            self.size(len(column_names), len(row))

            self.show_table(row)

        if column_name in VALUES_CB_CALCULATE[2]:
            table = 'cow'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godzatrati_na_molochnoe_stadoid_organization':
                    column_names.append(_column_names[i])

            data_milk = self.get_values(column_names, table)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godsrednegodovoe_pogolovieid_organization':
                    column_names.append(_column_names[i])

            data_cow2 = self.get_values(column_names, table)

            result = []
            for i in range(len(data_milk)):
                calc = round(data_milk[i][1] / data_cow2[i][1], 2)
                result.append((data_milk[i][0], calc, data_milk[i][2]))

            column_names[1] = column_name

            self.make_tree(column_names)
            row = self.change_foreign_key(result, table, len(column_names))

            self.size(len(column_names), len(row))

            self.show_table(row)

        if column_name in VALUES_CB_CALCULATE[3]:
            table = 'milk'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godpolnaya_sebestoimost_realizovanogo_molokaid_organization':
                    column_names.append(_column_names[i])

            data_milk = self.get_values(column_names, table)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godvirychka_ot_realizacii_molokaid_organization':
                    column_names.append(_column_names[i])

            data_milk2 = self.get_values(column_names, table)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godrealizovano_molokaid_organization':
                    column_names.append(_column_names[i])

            data_milk3 = self.get_values(column_names, table)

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
            row = self.change_foreign_key(result, table, len(column_names))

            self.size(len(column_names), len(row))

            self.show_table(row)

        if column_name in VALUES_CB_CALCULATE[4]:
            table = 'milk'
            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godrealizovano_molokaid_organization':
                    column_names.append(_column_names[i])

            data_milk = self.get_values(column_names, table)

            self.db.c.execute(f'''PRAGMA table_info({table})''')
            column_names = []
            _column_names = [i[1] for i in self.db.c.fetchall()]
            for i in range(len(_column_names)):
                if _column_names[i] in 'godproizvedeno_molokaid_organization':
                    column_names.append(_column_names[i])

            data_milk2 = self.get_values(column_names, table)

            result = []
            for i in range(len(data_milk)):
                calc = int(data_milk[i][1] / data_milk2[i][1] * 100)
                result.append((data_milk[i][0], calc, data_milk[i][2]))

            column_names[1] = column_name

            self.make_tree(column_names)
            row = self.change_foreign_key(result, table, len(column_names))

            self.size(len(column_names), len(row))

            self.show_table(row)

    def get_values(self, column_names, table):
        self.db.c.execute(f'''SELECT {table}.{column_names[0]}, {table}.{column_names[1]},
                          {table}.{column_names[2]} FROM {table} ORDER BY god''')
        return self.db.c.fetchall()

class DB:
    def __init__(self):
        self.conn = sqlite3.connect('db.db')
        self.c = self.conn.cursor()
        self.conn.commit()




if __name__ == "__main__":
    db = DB()
    app = App()
    app.mainloop()

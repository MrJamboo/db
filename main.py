import tkinter as tk
from tkinter import ttk
import sqlite3
from config import *

class Main(tk.Frame):
    def __init__(self, root):
        super().__init__(root)
        self.init_main()
        self.db = db
        self.flag = False

    def init_main(self):
        toolbar = tk.Frame(bg='#d7d8e0', bd=2)
        toolbar.pack(side=tk.LEFT, fill=tk.Y)

        self.table_img = tk.PhotoImage(file="table.png")
        btn_open_dialog = tk.Button(toolbar, text='Выбрать таблицу', command=self.open_dialog, bg='#d7d8e0', bd=0,
                                    compound=tk.TOP, image=self.table_img)
        btn_open_dialog.pack(side=tk.TOP, ipady=10, fill=tk.BOTH)

        self.calculate_img = tk.PhotoImage(file='calculate.png')
        btn_open_calculate_dialog = tk.Button(toolbar, text='Расчеты', command=self.open_calculate_dialog, bg='#d7d8e0',
                                              bd=0, compound=tk.TOP, image=self.calculate_img)
        btn_open_calculate_dialog.pack(side=tk.TOP, ipady=10, fill=tk.BOTH)

        self.find_img = tk.PhotoImage(file='find.png')
        btn_open_find_dialog = tk.Button(toolbar, text='Поиск', bg='#d7d8e0',
                                              bd=0, compound=tk.TOP, image=self.find_img)
        btn_open_find_dialog.pack(side=tk.TOP, ipady=10, fill=tk.BOTH)

    def make_tree(self, column_names):
        if self.flag:
            self.tree.grid_remove()
        self.flag = True
        self.tree = ttk.Treeview(self, columns=column_names,
                                 height=39, show='headings')
        self.tree.configure('Custom.Treeview', background='black')

        self.tree.tag_configure('table', background="#ededed")
        self.tree.tag_configure('table1', background="white")

        for i in range(len(column_names)):
            if i == 0:
                self.tree.heading(column_names[i], text=CONSTANTS[column_names[i]], command=lambda c=column_names[i]: self.sort_tree_column(c, False))
                self.tree.column(column_names[i], width=40, anchor=tk.W)
                continue
            self.tree.heading(column_names[i], text=CONSTANTS[column_names[i]], command=lambda c=column_names[i]: self.sort_tree_column(c, False))
            self.tree.column(column_names[i], width=200, anchor=tk.CENTER)

        ysb = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=ysb.set)
        self.tree.grid(row=0, column=0, sticky=tk.W)
        ysb.grid(row=0, column=1, sticky=tk.N + tk.S)
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

    def show_table(self, values):
        flag = True
        for r in values:
            if flag:
                self.tree.insert('', tk.END, values=r, tag='table')
                flag = False
            else:
                self.tree.insert('', tk.END, values=r)
                flag = True
    
    def get_data(self, table='Субъекты'):
        self.db.c.execute(f'''PRAGMA table_info({CONSTANTS[table]})''')
        column_names = tuple([i[1] for i in self.db.c.fetchall()])

        self.make_tree(column_names)

        self.db.c.execute(f'''SELECT * FROM {CONSTANTS[table]}''')
        row = self.change_foreign_key(self.db.c.fetchall(), table, len(column_names))
        self.show_table(row)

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
            self.show_table(row)

    def get_values(self, column_names, table):
        self.db.c.execute(f'''SELECT {table}.{column_names[0]}, {table}.{column_names[1]},
                          {table}.{column_names[2]} FROM {table} ORDER BY god''')
        return self.db.c.fetchall()

    def change_foreign_key(self, lst, table, count_columns):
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
                    if self.tree.set(child, column)[ind+1].isdigit() and self.tree.set(child, column)[ind-1].isdigit():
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
                self.tree.item(child, tags=('table',))
                flag = False
            else:
                self.tree.move(child, '', index)
                self.tree.item(child, tags=('table1',))
                flag = True

        self.tree.heading(column, command=lambda c=column: self.sort_tree_column(c, not reverse))

    def open_dialog(self):
        Child()

    def open_calculate_dialog(self):
        Calculate()

class Child(tk.Toplevel):
    def __init__(self):
        super().__init__(root)
        self.init_child()
        self.view = app

    def init_child(self):
        self.title('Выбрать таблицу')
        self.geometry('400x220+400+300')
        self.resizable(False, False)

        label_select = tk.Label(self, text='Выберите таблицу:')
        label_select.place(x=50, y=80)

        self.combobox = ttk.Combobox(self, values=VALUES_CB, state='readonly')
        self.combobox.current(0)
        self.combobox.place(x=200, y=80)

        btn_cancel = ttk.Button(self, text='Закрыть', command=self.destroy)
        btn_cancel.place(x=300, y=170)

        btn_ok = ttk.Button(self, text='Показать таблицу', command=self.destroy)
        btn_ok.place(x=180, y=170)
        btn_ok.bind('<Button-1>', lambda event: self.view.get_data(self.combobox.get()))

        self.grab_set()
        self.focus_set()

class Calculate(tk.Toplevel):
    def __init__(self):
        super().__init__()
        self.init_calculate()
        self.view = app

    def init_calculate(self):
        self.title('Расчеты')
        self.geometry('400x220+400+300')
        self.resizable(False, False)

        label_select = tk.Label(self, text='Расчитать:')
        label_select.place(x=20, y=80)

        self.combobox = ttk.Combobox(self, values=VALUES_CB_CALCULATE, state='readonly', width=46)
        self.combobox.current(0)
        self.combobox.place(x=90, y=80)

        btn_cancel = ttk.Button(self, text='Закрыть', command=self.destroy)
        btn_cancel.place(x=300, y=170)

        btn_ok = ttk.Button(self, text='Показать таблицу', command=self.destroy)
        btn_ok.place(x=180, y=170)
        btn_ok.bind('<Button-1>', lambda event: self.view.make_calculations(self.combobox.get()))
class DB:
    def __init__(self):
        self.conn = sqlite3.connect('db.db')
        self.c = self.conn.cursor()
        self.conn.commit()


if __name__ == "__main__":
    root = tk.Tk()
    db = DB()
    app = Main(root)
    app.pack()
    root.title("База данных")
    root.geometry("1565x810+200+100")
    root.resizable(False, False)
    root.mainloop()
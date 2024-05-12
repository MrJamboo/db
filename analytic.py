import sqlite3
from config import *
from statistics import mean

def grouping(interval, groups_count):
    count = 0 - interval
    intervals = []
    for i in range(groups_count):
        count += interval
        intervals.append(count)
    intervals[0] = -1
    result = Calculate().make_calculations(VALUES_CB_CALCULATE[5])
    result.sort()
    count = len(intervals) - 1
    count_organizations = {}
    avg_group = {}
    for i in range(len(intervals)):
        count_organizations[intervals[count - i]] = 0
        avg_group[intervals[count - i]] = []
    for i in range(len(result) - 1, -1, -1):
        if result[i][1] > intervals[count]:
            count_organizations[intervals[count]] += 1
            avg_group[intervals[count]].append(result[i][1])
            continue
        count -= 1
        if result[i][1] > intervals[count]:
            count_organizations[intervals[count]] += 1
            avg_group[intervals[count]].append(result[i][1])

    for key, item in avg_group.items():
        avg_group[key] = round(mean(item), 1)
    print(result)
    print(count_organizations)
    print(avg_group)

class Calculate:
    def __init__(self):
        self.db = DB()
        
    def make_calculations(self, column_name, god=2022):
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

            return result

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

            return result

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

            return result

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

            return result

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

            return result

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

            return result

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

            return result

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

            return result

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


    
class DB:
    def __init__(self):
        self.conn = sqlite3.connect('db.db')
        self.c = self.conn.cursor()
        self.conn.commit()


import sqlite3
import statistics
import copy
from config import *
from statistics import mean


class DB:
    def __init__(self):
        conn = sqlite3.connect('db.db')
        self.c = conn.cursor()
        conn.commit()


db = DB()


def grouping(interval, groups_count, number, god=2022):
    count = 0 - interval
    intervals = []
    for i in range(groups_count):
        count += interval
        intervals.append(count)
    intervals[0] = -1
    if number == 0:
        _, result = make_calculations(VALUES_CB_CALCULATE[5], god)
        general_list = [[] for i in range(18)]
    elif number == 1:
        _, result = make_calculations(VALUES_CB_CALCULATE[0], god)
        general_list = [[] for i in range(15)]

    result.sort()
    count = len(intervals) - 1
    count_organizations = {}
    avg_group = {}
    nazvanie_org = {}
    for i in range(len(intervals)):
        count_organizations[intervals[count - i]] = 0
        avg_group[intervals[count - i]] = []
        nazvanie_org[intervals[count - i]] = []
    for i in range(len(result) - 1, -1, -1):
        if result[i][1] > intervals[count]:
            count_organizations[intervals[count]] += 1
            avg_group[intervals[count]].append(result[i][1])
            nazvanie_org[intervals[count]].append(result[i][2])
            continue
        count -= 1
        if result[i][1] > intervals[count]:
            count_organizations[intervals[count]] += 1
            avg_group[intervals[count]].append(result[i][1])
            nazvanie_org[intervals[count]].append(result[i][2])

    #print('Количество хозяйств в группе', count_organizations)
    avg_group = calculate_avg(copy.deepcopy(avg_group), 1)
    #print('Среднее значение группировочного признака', avg_group)
    ploshad_org = get_ploshad_organization(copy.deepcopy(nazvanie_org))
    avg_ploshad = calculate_avg(copy.deepcopy(ploshad_org), 1)
    #print('Площадь сельскохозяйственных угодий, приходящаяся в среднем на 1 хозяйство, га', avg_ploshad)
    udelniy_ves_ploshad = calculate_udelniy_ves(copy.deepcopy(ploshad_org))
    #print('Удельный вес группы по площади сельскохозяйственных угодий, га', udelniy_ves_ploshad)
    pogolovie_korov = get_pogolovie_korov(copy.deepcopy(nazvanie_org))
    avg_pogolovie = calculate_avg(copy.deepcopy(pogolovie_korov), 0)
    #print('Поголовье коров в среднем на 1 хозяйство, гол.', avg_pogolovie)
    udelniy_ves_pogolovie = calculate_udelniy_ves(copy.deepcopy(pogolovie_korov))
    #print('Удельный вес группы по поголовью молочного стада, %', udelniy_ves_pogolovie)
    proizvedeno_moloka = get_proizvedeno_moloka(copy.deepcopy(nazvanie_org))
    avg_proizvedeno_moloka = calculate_avg(copy.deepcopy(proizvedeno_moloka), 1)
    #print('Производство молока в среднем на 1 хозяйство, ц', avg_proizvedeno_moloka)
    udelniy_ves_proizvedeno_moloka = calculate_udelniy_ves(copy.deepcopy(proizvedeno_moloka))
    #print('Удельный вес группы по производству молока, %', udelniy_ves_proizvedeno_moloka)
    _, _srednegodovoy_udoy = make_calculations(VALUES_CB_CALCULATE[0], god)
    srednegodovoy_udoy = calculate_avg(get_sorted_values(nazvanie_org, _srednegodovoy_udoy), 0)
    #print('Среднегодовой удой на корову, кг/гол', srednegodovoy_udoy)
    _, _polucheno_priploda = make_calculations(VALUES_CB_CALCULATE[1], god)
    polucheno_priploda = calculate_avg(get_sorted_values(nazvanie_org, _polucheno_priploda), 0)
    #print('Получено приплода на 100 коров, гол.', polucheno_priploda)
    _, _srednie_zatrati_na_korovu = make_calculations(VALUES_CB_CALCULATE[2], god)
    srednie_zatrati_na_korovu = calculate_avg(get_sorted_values(nazvanie_org, _srednie_zatrati_na_korovu), 1)
    #print('Средние затраты на одну корову в год, тыс. руб.', srednie_zatrati_na_korovu)
    _, _proizvodstvennaya_sebestoimost_moloka = make_calculations(VALUES_CB_CALCULATE[6], god)
    proizvodstvennaya_sebestoimost_moloka = calculate_avg(get_sorted_values(nazvanie_org,
                                                                            _proizvodstvennaya_sebestoimost_moloka), 1)
    #print('Производственная себестоимость 1 ц молока (руб.)', proizvodstvennaya_sebestoimost_moloka)
    _, _srednya_cena_realizacii_moloka = make_calculations(VALUES_CB_CALCULATE[8], god)
    srednya_cena_realizacii_moloka = calculate_avg(get_sorted_values(nazvanie_org, _srednya_cena_realizacii_moloka), 1)
    #print('Средняя цена реализации 1 ц молока, руб.', srednya_cena_realizacii_moloka)
    _, _polucheno_pribili = make_calculations(VALUES_CB_CALCULATE[3], god)
    polucheno_pribili = calculate_avg(get_sorted_values(nazvanie_org, _polucheno_pribili), 1)
    #print('Получено прибыли от реализации 1 ц молока, руб.', polucheno_pribili)
    _, _uroven_tovarnosti = make_calculations(VALUES_CB_CALCULATE[4], god)
    uroven_tovarnosti = calculate_avg(get_sorted_values(nazvanie_org, _uroven_tovarnosti), 1)
    #print('Уровень товарности, %', uroven_tovarnosti)
    gos_podderzhka = get_gos_podderzhka(copy.deepcopy(nazvanie_org))
    gos_podderzhka_avg = calculate_avg(copy.deepcopy(gos_podderzhka), 1)
    #print('Сумма государственной поддержки отрасли, приходящаяся в среднем на 1 хозяйство, тыс. руб.', gos_podderzhka_avg)
    udelniy_ves_gos_podderzhka = calculate_udelniy_ves(copy.deepcopy(gos_podderzhka))
    #print('Удельный вес группы по сумме полученной государственной поддержки, %', udelniy_ves_gos_podderzhka)
    _, _valovaya_rentabelnost = make_calculations(VALUES_CB_CALCULATE[7], god)
    valovaya_rentabelnost = calculate_avg(get_sorted_values(nazvanie_org, _valovaya_rentabelnost), 1)
    #print('Валовая рентабельность реализованного молока (%)', valovaya_rentabelnost)

    if number == 0:
        for key in avg_group.keys():
            general_list[0].append(count_organizations[key])
            general_list[1].append(avg_group[key])
            general_list[2].append(avg_ploshad[key])
            general_list[3].append(udelniy_ves_ploshad[key])
            general_list[4].append(avg_pogolovie[key])
            general_list[5].append(udelniy_ves_pogolovie[key])
            general_list[6].append(avg_proizvedeno_moloka[key])
            general_list[7].append(udelniy_ves_proizvedeno_moloka[key])
            general_list[8].append(srednegodovoy_udoy[key])
            general_list[9].append(polucheno_priploda[key])
            general_list[10].append(srednie_zatrati_na_korovu[key])
            general_list[11].append(proizvodstvennaya_sebestoimost_moloka[key])
            general_list[12].append(srednya_cena_realizacii_moloka[key])
            general_list[13].append(polucheno_pribili[key])
            general_list[14].append(uroven_tovarnosti[key])
            general_list[15].append(gos_podderzhka_avg[key])
            general_list[16].append(udelniy_ves_gos_podderzhka[key])
            general_list[17].append(valovaya_rentabelnost[key])
    elif number == 1:
        for key in avg_group.keys():
            general_list[0].append(count_organizations[key])
            general_list[1].append(avg_group[key])
            general_list[2].append(avg_pogolovie[key])
            general_list[3].append(udelniy_ves_pogolovie[key])
            general_list[4].append(avg_proizvedeno_moloka[key])
            general_list[5].append(udelniy_ves_proizvedeno_moloka[key])
            general_list[6].append(polucheno_priploda[key])
            general_list[7].append(srednie_zatrati_na_korovu[key])
            general_list[8].append(proizvodstvennaya_sebestoimost_moloka[key])
            general_list[9].append(srednya_cena_realizacii_moloka[key])
            general_list[10].append(polucheno_pribili[key])
            general_list[11].append(uroven_tovarnosti[key])
            general_list[12].append(gos_podderzhka_avg[key])
            general_list[13].append(udelniy_ves_gos_podderzhka[key])
            general_list[14].append(valovaya_rentabelnost[key])
    general_list = tuple(general_list)

    for i in range(len(general_list)):
        general_list[i].reverse()

    limitations = []

    for key in avg_group.keys():
        limitations.append(key)
    limitations.reverse()
    limitations_copy = limitations.copy()
    for i in range(len(limitations) - 1, -1, -1):
        if i == len(limitations) - 1:
            limitations[i] = f'свыше {limitations_copy[i]}'
            continue
        if i == 0:
            limitations[i] = f'от 0 до {limitations_copy[i + 1]}'
            del limitations_copy
            break
        if number == 0:
            limitations[i] = f'от {limitations_copy[i] + 0.1} до {limitations_copy[i + 1]}'
        elif number == 1:
            limitations[i] = f'от {limitations_copy[i] + 1} до {limitations_copy[i + 1]}'

    limitations.insert(0, 'Показатель')
    if number == 0:
        for i in range(len(general_list)):
            general_list[i].insert(0, GROUP_MODULE_ROWS_1[i])
    elif number == 1:
        for i in range(len(general_list)):
            general_list[i].insert(0, GROUP_MODULE_ROWS_2[i])

    return limitations, general_list


def get_sorted_values(dct: dict, massive):
    result = {}
    for key in dct.keys():
        result[key] = []
        for i in range(len(massive) - 1, -1, -1):
            if massive[i][2] in dct[key]:
                result[key].append(massive[i][1])
                del massive[i]
    return result


def get_gos_podderzhka(dct: dict):
    for key, item in dct.items():
        if len(item) == 1:
            db.c.execute(f'''SELECT gosudarstvennaya_podderska_molochnoy_otrasli FROM milk 
                                         WHERE id_organization = {item[0]}''')
        elif len(item) == 0:
            dct[key].clear()
            dct[key].append(0)
            continue
        else:
            db.c.execute(f'''SELECT gosudarstvennaya_podderska_molochnoy_otrasli FROM milk 
                             WHERE id_organization IN {tuple(item)}''')
        dct[key].clear()
        for i in db.c.fetchall():
            dct[key].append(*i)
    return dct


def get_ploshad_organization(dct: dict):
    for key, item in dct.items():
        if len(item) == 1:
            db.c.execute(f'''SELECT ploshad_selskoxozyastvennih_ugodiy FROM organization WHERE id = {item[0]}''')
        elif len(item) == 0:
            dct[key].clear()
            dct[key].append(0)
            continue
        else:
            db.c.execute(f'''SELECT ploshad_selskoxozyastvennih_ugodiy FROM organization WHERE id IN {tuple(item)}''')
        dct[key].clear()
        for i in db.c.fetchall():
            dct[key].append(*i)
    return dct


def calculate_avg(dct: dict, rounding: int):
    for key, item in dct.items():
        try:
            dct[key] = round(mean(item), rounding)
        except statistics.StatisticsError:
            dct[key] = 0
    return dct


def calculate_udelniy_ves(dct: dict):
    general_mass = []
    keys = []
    for key, item in dct.items():
        general_mass.append(dct[key])
        keys.append(key)
    keys_idx = 0
    summ_all = 0
    for i in range(len(general_mass)):
        summ_all += sum(general_mass[i])
    for j in range(len(general_mass)):
        summ_one = sum(general_mass[j])
        result = round(summ_one / summ_all * 100, 1)
        dct[keys[keys_idx]] = result
        keys_idx += 1
    return dct


def get_pogolovie_korov(dct: dict):
    for key, item in dct.items():
        if len(item) == 1:
            db.c.execute(f'''SELECT srednegodovoe_pogolovie FROM cow WHERE id_organization = {item[0]}''')
        elif len(item) == 0:
            dct[key].clear()
            dct[key].append(0)
            continue
        else:
            db.c.execute(f'''SELECT srednegodovoe_pogolovie FROM cow WHERE id_organization in {tuple(item)}''')
        dct[key].clear()
        for i in db.c.fetchall():
            dct[key].append(*i)
    return dct


def get_proizvedeno_moloka(dct: dict):
    for key, item in dct.items():
        if len(item) == 1:
            db.c.execute(f'''SELECT proizvedeno_moloka FROM milk WHERE id_organization = {item[0]}''')
        elif len(item) == 0:
            dct[key].clear()
            dct[key].append(0)
            continue
        else:
            db.c.execute(f'''SELECT proizvedeno_moloka FROM milk WHERE id_organization in {tuple(item)}''')
        dct[key].clear()
        for i in db.c.fetchall():
            dct[key].append(*i)
    return dct


def make_calculations(column_name, god=2022):
    if column_name in VALUES_CB_CALCULATE[0]:
        table = 'milk'
        db.c.execute(f'''PRAGMA table_info({table})''')
        column_names = []
        _column_names = [i[1] for i in db.c.fetchall()]
        for i in range(len(_column_names)):
            if _column_names[i] in 'godproizvedeno_molokaid_organization':
                column_names.append(_column_names[i])

        data_milk = get_values(column_names, table, god)

        table = 'cow'
        db.c.execute(f'''PRAGMA table_info({table})''')
        column_names = []
        _column_names = [i[1] for i in db.c.fetchall()]
        for i in range(len(_column_names)):
            if _column_names[i] in 'godsrednegodovoe_pogolovieid_organization':
                column_names.append(_column_names[i])

        data_cow = get_values(column_names, table, god)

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

        return column_names, result

    elif column_name in VALUES_CB_CALCULATE[1]:
        table = 'cow'
        db.c.execute(f'''PRAGMA table_info({table})''')
        column_names = []
        _column_names = [i[1] for i in db.c.fetchall()]
        for i in range(len(_column_names)):
            if _column_names[i] in 'godpriplodid_organization':
                column_names.append(_column_names[i])

        data_cow = get_values(column_names, table, god)

        db.c.execute(f'''PRAGMA table_info({table})''')
        column_names = []
        _column_names = [i[1] for i in db.c.fetchall()]
        for i in range(len(_column_names)):
            if _column_names[i] in 'godsrednegodovoe_pogolovieid_organization':
                column_names.append(_column_names[i])

        data_cow2 = get_values(column_names, table, god)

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

        return column_names, result

    elif column_name in VALUES_CB_CALCULATE[2]:
        table = 'cow'
        db.c.execute(f'''PRAGMA table_info({table})''')
        column_names = []
        _column_names = [i[1] for i in db.c.fetchall()]
        for i in range(len(_column_names)):
            if _column_names[i] in 'godzatrati_na_molochnoe_stadoid_organization':
                column_names.append(_column_names[i])

        data_milk = get_values(column_names, table, god)

        db.c.execute(f'''PRAGMA table_info({table})''')
        column_names = []
        _column_names = [i[1] for i in db.c.fetchall()]
        for i in range(len(_column_names)):
            if _column_names[i] in 'godsrednegodovoe_pogolovieid_organization':
                column_names.append(_column_names[i])

        data_cow2 = get_values(column_names, table, god)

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

        return column_names, result

    elif column_name in VALUES_CB_CALCULATE[3]:
        table = 'milk'
        db.c.execute(f'''PRAGMA table_info({table})''')
        column_names = []
        _column_names = [i[1] for i in db.c.fetchall()]
        for i in range(len(_column_names)):
            if _column_names[i] in 'godpolnaya_sebestoimost_realizovanogo_molokaid_organization':
                column_names.append(_column_names[i])

        data_milk = get_values(column_names, table, god)

        db.c.execute(f'''PRAGMA table_info({table})''')
        column_names = []
        _column_names = [i[1] for i in db.c.fetchall()]
        for i in range(len(_column_names)):
            if _column_names[i] in 'godvirychka_ot_realizacii_molokaid_organization':
                column_names.append(_column_names[i])

        data_milk2 = get_values(column_names, table, god)

        db.c.execute(f'''PRAGMA table_info({table})''')
        column_names = []
        _column_names = [i[1] for i in db.c.fetchall()]
        for i in range(len(_column_names)):
            if _column_names[i] in 'godrealizovano_molokaid_organization':
                column_names.append(_column_names[i])

        data_milk3 = get_values(column_names, table, god)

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

        return column_names, result

    elif column_name in VALUES_CB_CALCULATE[4]:
        table = 'milk'
        db.c.execute(f'''PRAGMA table_info({table})''')
        column_names = []
        _column_names = [i[1] for i in db.c.fetchall()]
        for i in range(len(_column_names)):
            if _column_names[i] in 'godrealizovano_molokaid_organization':
                column_names.append(_column_names[i])

        data_milk = get_values(column_names, table, god)

        db.c.execute(f'''PRAGMA table_info({table})''')
        column_names = []
        _column_names = [i[1] for i in db.c.fetchall()]
        for i in range(len(_column_names)):
            if _column_names[i] in 'godproizvedeno_molokaid_organization':
                column_names.append(_column_names[i])

        data_milk2 = get_values(column_names, table, god)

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

        return column_names, result

    elif column_name in VALUES_CB_CALCULATE[5]:
        table = 'cow'
        db.c.execute(f'''PRAGMA table_info({table})''')
        column_names = []
        _column_names = [i[1] for i in db.c.fetchall()]
        for i in range(len(_column_names)):
            if _column_names[i] in 'godsrednegodovoe_pogolovieid_organization':
                column_names.append(_column_names[i])

        data_cow = get_values(column_names, table, god)

        indexes_of_organization = tuple([i[-1] for i in data_cow])
        if len(indexes_of_organization) == 1:
            indexes_of_organization = f'({indexes_of_organization[0]})'

        table = 'organization'
        db.c.execute(f'''PRAGMA table_info({table})''')
        column_names = []
        _column_names = [i[1] for i in db.c.fetchall()]
        for i in range(len(_column_names)):
            if _column_names[i] in 'idploshad_selskoxozyastvennih_ugodiynazvanie':
                column_names.append(_column_names[i])

        data_org = get_values(column_names, table, god, indexes=indexes_of_organization)
        result = []
        for i in range(len(data_cow)):
            try:
                calc = round(data_cow[i][1] / data_org[i][2] * 100, 1)
                result.append((data_cow[i][0], calc, data_org[i][0]))
            except ZeroDivisionError:
                result.append((data_cow[i][0], 0, data_org[i][0]))
            else:
                pass

        del column_names[0]
        column_names[1] = column_name
        column_names[2] = 'nazvanie'

        return column_names, result

    elif column_name in VALUES_CB_CALCULATE[6]:
        table = 'milk'
        db.c.execute(f'''PRAGMA table_info({table})''')
        column_names = []
        _column_names = [i[1] for i in db.c.fetchall()]
        for i in range(len(_column_names)):
            if _column_names[i] in 'godproizvodstvennaya_sebestoimost_molokaid_organization':
                column_names.append(_column_names[i])

        data_milk = get_values(column_names, table, god)

        db.c.execute(f'''PRAGMA table_info({table})''')
        column_names = []
        _column_names = [i[1] for i in db.c.fetchall()]
        for i in range(len(_column_names)):
            if _column_names[i] in 'godproizvedeno_molokaid_organization':
                column_names.append(_column_names[i])

        data_milk2 = get_values(column_names, table, god)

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

        return column_names, result

    elif column_name in VALUES_CB_CALCULATE[7]:
        table = 'milk'
        db.c.execute(f'''PRAGMA table_info({table})''')
        column_names = []
        _column_names = [i[1] for i in db.c.fetchall()]
        for i in range(len(_column_names)):
            if _column_names[i] in 'godvirychka_ot_realizacii_molokaid_organization':
                column_names.append(_column_names[i])

        data_milk = get_values(column_names, table, god)

        db.c.execute(f'''PRAGMA table_info({table})''')
        column_names = []
        _column_names = [i[1] for i in db.c.fetchall()]
        for i in range(len(_column_names)):
            if _column_names[i] in 'godpolnaya_sebestoimost_realizovanogo_molokaid_organization':
                column_names.append(_column_names[i])

        data_milk2 = get_values(column_names, table, god)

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

        return column_names, result

    elif column_name in VALUES_CB_CALCULATE[8]:
        table = 'milk'
        db.c.execute(f'''PRAGMA table_info({table})''')
        column_names = []
        _column_names = [i[1] for i in db.c.fetchall()]
        for i in range(len(_column_names)):
            if _column_names[i] in 'godvirychka_ot_realizacii_molokaid_organization':
                column_names.append(_column_names[i])

        data_milk = get_values(column_names, table, god)

        db.c.execute(f'''PRAGMA table_info({table})''')
        column_names = []
        _column_names = [i[1] for i in db.c.fetchall()]
        for i in range(len(_column_names)):
            if _column_names[i] in 'godrealizovano_molokaid_organization':
                column_names.append(_column_names[i])

        data_milk2 = get_values(column_names, table, god)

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

        return column_names, result


def get_values(column_names, table, god=2022, indexes=None):
    if indexes is not None:
        db.c.execute(f'''SELECT {table}.{column_names[0]}, {table}.{column_names[2]},
                                              {table}.{column_names[3]} FROM {table} 
                                              WHERE id IN {indexes} AND god = {god}
                                              ORDER BY {column_names[0]}''')
        return db.c.fetchall()
    if 'god' in column_names:
        db.c.execute(f'''SELECT {table}.{column_names[0]}, {table}.{column_names[1]},
                                  {table}.{column_names[2]} FROM {table} WHERE god = {god} 
                                  ORDER BY {column_names[-1]}''')
        return db.c.fetchall()
    db.c.execute(f'''SELECT {table}.{column_names[0]}, {table}.{column_names[1]},
                      {table}.{column_names[2]} FROM {table} ORDER BY {column_names[-1]}''')
    return db.c.fetchall()




"""Сервис расчётных показателей, интервальных группировок, запросов и поиска аномалий."""

from __future__ import annotations

import math
import operator
import statistics
from dataclasses import dataclass
from typing import Any, Callable, Sequence

from app.config import (
    DIRECT_INDICATOR_MAPPING,
    GROUP_MODULE_ROWS_1,
    GROUP_MODULE_ROWS_2,
    METRIC_AVG_SALE_PRICE,
    METRIC_CALVES_PER_100,
    METRIC_COST_PER_COW,
    METRIC_GROSS_PROFITABILITY,
    METRIC_HERD_PER_100HA,
    METRIC_MARKETABILITY,
    METRIC_PROD_COST_PER_CWT,
    METRIC_PROFIT_PER_CWT,
    METRIC_YIELD,
    VALUES_CB_CALCULATE,
)
from app.database import Database

OPERATORS: dict[str, Callable[[float, float], bool]] = {
    ">": operator.gt,
    ">=": operator.ge,
    "<": operator.lt,
    "<=": operator.le,
    "=": operator.eq,
}


@dataclass(frozen=True)
class AnomalyItem:
    kind: str  # "logic" | "iqr"
    severity: str  # "error" | "warning"
    organization: str
    metric_name: str
    message: str
    value: float | None = None
    median: float | None = None
    lower_bound: float | None = None
    upper_bound: float | None = None


@dataclass(frozen=True)
class AnomalyReport:
    method: str
    items: list[AnomalyItem]

    def format_message(self) -> str:
        lines = [
            f"Контроль качества данных ({self.method}): найдено {len(self.items)}",
            "",
        ]
        for idx, item in enumerate(self.items, start=1):
            tag = "Логика" if item.kind == "logic" else "IQR-выброс"
            lines.append(f"{idx}. [{tag}] {item.organization} — {item.metric_name}: {item.message}")
        return "\n".join(lines)


@dataclass(frozen=True)
class QueryReportResult:
    columns: list[str]
    rows: list[list[Any]]
    summary_text: str


@dataclass(frozen=True)
class CorrelationDataset:
    organizations: list[str]
    x_names: list[str]
    y_names: list[str]
    x_values_dict: dict[str, list[float]]
    y_values_dict: dict[str, list[float]]
    skipped_x: list[str]


def _safe_div(numerator: float, denominator: float, scale: float = 1.0, digits: int = 2) -> float:
    if denominator == 0:
        return 0.0
    return round((numerator / denominator) * scale, digits)


def _mean_rounded(values: Sequence[float], digits: int) -> float:
    if not values:
        return 0
    return round(statistics.mean(values), digits)


def _shares_by_group(grouped_values: list[list[float]]) -> list[float]:
    total = sum(sum(group) for group in grouped_values)
    if total == 0:
        return [0 for _ in grouped_values]
    return [round(sum(group) / total * 100, 1) for group in grouped_values]


class AnalyticsService:
    """Единый сервис аналитических вычислений поверх Database."""

    def __init__(self, db: Database) -> None:
        self.db = db

    # -------------------- Расчётные показатели --------------------

    def calculate_metric(
        self,
        metric_name: str,
        year: int = 2022,
        resolve_org_name: bool = False,
    ) -> tuple[list[str], list[tuple[Any, ...]]]:
        """Рассчитывает один из 9 производных показателей по организациям за указанный год.

        Возвращает (список_столбцов, список_строк):
            - при resolve_org_name=False: (god, value, id_organization)
            - при resolve_org_name=True:  (god, value, org_nazvanie)
        """
        year_int = int(year)
        cur = self.db.cursor

        if metric_name == METRIC_YIELD:
            cur.execute(
                """
                SELECT m.god, m.proizvedeno_moloka, c.srednegodovoe_pogolovie, m.id_organization, o.nazvanie
                FROM milk m
                JOIN cow c ON c.id_organization = m.id_organization AND c.god = m.god
                JOIN organization o ON o.id = m.id_organization
                WHERE m.god = ?
                ORDER BY m.id_organization
                """,
                (year_int,),
            )
            rows = [
                (r[0], _safe_div(r[1], r[2], scale=100.0, digits=2), r[4] if resolve_org_name else r[3])
                for r in cur.fetchall()
            ]

        elif metric_name == METRIC_CALVES_PER_100:
            cur.execute(
                """
                SELECT c.god, c.priplod, c.srednegodovoe_pogolovie, c.id_organization, o.nazvanie
                FROM cow c
                JOIN organization o ON o.id = c.id_organization
                WHERE c.god = ?
                ORDER BY c.id_organization
                """,
                (year_int,),
            )
            rows = [
                (r[0], _safe_div(r[1], r[2], scale=100.0, digits=2), r[4] if resolve_org_name else r[3])
                for r in cur.fetchall()
            ]

        elif metric_name == METRIC_COST_PER_COW:
            cur.execute(
                """
                SELECT c.god, c.zatrati_na_molochnoe_stado, c.srednegodovoe_pogolovie, c.id_organization, o.nazvanie
                FROM cow c
                JOIN organization o ON o.id = c.id_organization
                WHERE c.god = ?
                ORDER BY c.id_organization
                """,
                (year_int,),
            )
            rows = [
                (r[0], _safe_div(r[1], r[2], scale=1.0, digits=2), r[4] if resolve_org_name else r[3])
                for r in cur.fetchall()
            ]

        elif metric_name == METRIC_PROFIT_PER_CWT:
            cur.execute(
                """
                SELECT m.god, m.virychka_ot_realizacii_moloka,
                       m.polnaya_sebestoimost_realizovanogo_moloka,
                       m.realizovano_moloka, m.id_organization, o.nazvanie
                FROM milk m
                JOIN organization o ON o.id = m.id_organization
                WHERE m.god = ?
                ORDER BY m.id_organization
                """,
                (year_int,),
            )
            rows = []
            for r in cur.fetchall():
                if r[3] == 0:
                    val = 0.0
                else:
                    val = round((r[1] / r[3] * 1000.0) - (r[2] / r[3] * 1000.0), 2)
                rows.append((r[0], val, r[5] if resolve_org_name else r[4]))

        elif metric_name == METRIC_MARKETABILITY:
            cur.execute(
                """
                SELECT m.god, m.realizovano_moloka, m.proizvedeno_moloka, m.id_organization, o.nazvanie
                FROM milk m
                JOIN organization o ON o.id = m.id_organization
                WHERE m.god = ?
                ORDER BY m.id_organization
                """,
                (year_int,),
            )
            rows = [
                (r[0], _safe_div(r[1], r[2], scale=100.0, digits=2), r[4] if resolve_org_name else r[3])
                for r in cur.fetchall()
            ]

        elif metric_name == METRIC_HERD_PER_100HA:
            cur.execute(
                """
                SELECT c.god, c.srednegodovoe_pogolovie, o.ploshad_selskoxozyastvennih_ugodiy,
                       o.id, o.nazvanie
                FROM cow c
                JOIN organization o ON o.id = c.id_organization AND o.god = c.god
                WHERE c.god = ?
                ORDER BY o.id
                """,
                (year_int,),
            )
            rows = [
                (r[0], _safe_div(r[1], r[2], scale=100.0, digits=1), r[4] if resolve_org_name else r[3])
                for r in cur.fetchall()
            ]

        elif metric_name == METRIC_PROD_COST_PER_CWT:
            cur.execute(
                """
                SELECT m.god, m.proizvodstvennaya_sebestoimost_moloka, m.proizvedeno_moloka,
                       m.id_organization, o.nazvanie
                FROM milk m
                JOIN organization o ON o.id = m.id_organization
                WHERE m.god = ?
                ORDER BY m.id_organization
                """,
                (year_int,),
            )
            rows = [
                (r[0], _safe_div(r[1], r[2], scale=1000.0, digits=2), r[4] if resolve_org_name else r[3])
                for r in cur.fetchall()
            ]

        elif metric_name == METRIC_GROSS_PROFITABILITY:
            cur.execute(
                """
                SELECT m.god, m.virychka_ot_realizacii_moloka,
                       m.polnaya_sebestoimost_realizovanogo_moloka,
                       m.id_organization, o.nazvanie
                FROM milk m
                JOIN organization o ON o.id = m.id_organization
                WHERE m.god = ?
                ORDER BY m.id_organization
                """,
                (year_int,),
            )
            rows = [
                (r[0], _safe_div(r[1] - r[2], r[2], scale=100.0, digits=2), r[4] if resolve_org_name else r[3])
                for r in cur.fetchall()
            ]

        elif metric_name == METRIC_AVG_SALE_PRICE:
            cur.execute(
                """
                SELECT m.god, m.virychka_ot_realizacii_moloka, m.realizovano_moloka,
                       m.id_organization, o.nazvanie
                FROM milk m
                JOIN organization o ON o.id = m.id_organization
                WHERE m.god = ?
                ORDER BY m.id_organization
                """,
                (year_int,),
            )
            rows = [
                (r[0], _safe_div(r[1], r[2], scale=1000.0, digits=1), r[4] if resolve_org_name else r[3])
                for r in cur.fetchall()
            ]
        else:
            raise ValueError(f"Неизвестный расчётный показатель: {metric_name}")

        columns = ["god", metric_name, "id_organization"]
        return columns, rows

    def get_indicator_by_org(self, indicator_name: str, year: int) -> dict[int, float]:
        """Возвращает словарь {id_organization: значение} для расчётного или прямого показателя."""
        if indicator_name in VALUES_CB_CALCULATE:
            _, rows = self.calculate_metric(indicator_name, year, resolve_org_name=False)
            return {int(row[2]): float(row[1]) for row in rows}

        mapping = DIRECT_INDICATOR_MAPPING.get(indicator_name)
        if mapping is not None:
            table, col = mapping
            return self.db.get_direct_indicator(table, col, year)

        return {}

    def collect_correlation_data(
        self,
        x_names: Sequence[str],
        y_names: Sequence[str],
        year: int,
    ) -> CorrelationDataset:
        """Собирает согласованные данные по пересечению организаций для корреляционно-регрессионного анализа."""
        y_raw: dict[str, dict[int, float]] = {}
        for y_name in y_names:
            data = self.get_indicator_by_org(y_name, year)
            if not data:
                raise ValueError(f"Нет данных для показателя: {y_name} за {year} год")
            y_raw[y_name] = data

        x_raw: dict[str, dict[int, float]] = {}
        valid_x: list[str] = []
        skipped_x: list[str] = []
        for x_name in x_names:
            data = self.get_indicator_by_org(x_name, year)
            if not data:
                skipped_x.append(x_name)
                continue
            x_raw[x_name] = data
            valid_x.append(x_name)

        if not valid_x:
            raise ValueError("Нет данных ни для одного из выбранных X-показателей")

        common_ids: set[int] = set(y_raw[y_names[0]].keys())
        for y_data in y_raw.values():
            common_ids &= set(y_data.keys())
        for x_data in x_raw.values():
            common_ids &= set(x_data.keys())

        if not common_ids:
            raise ValueError("Нет организаций, для которых есть данные по всем выбранным показателям")

        id_to_name = self.db.get_id_to_name_map("organization")
        sorted_ids = sorted(common_ids)

        organizations = [id_to_name.get(oid, str(oid)) for oid in sorted_ids]
        final_y = {y_name: [y_raw[y_name][oid] for oid in sorted_ids] for y_name in y_names}
        final_x = {x_name: [x_raw[x_name][oid] for oid in sorted_ids] for x_name in valid_x}

        return CorrelationDataset(
            organizations=organizations,
            x_names=valid_x,
            y_names=list(y_names),
            x_values_dict=final_x,
            y_values_dict=final_y,
            skipped_x=skipped_x,
        )

    # -------------------- Интервальные группировки --------------------

    def compute_sturges_groups(self, year: int) -> int:
        """Вычисляет оптимальное число групп по формуле Стерджеса."""
        count = self.db.get_organization_count(year)
        if count <= 1:
            return 1
        return 1 + int(math.log(count, 2))

    def compute_grouping_interval(self, group_type: int, groups_count: int, year: int) -> int | float:
        """Вычисляет шаг интервала для выбранного типа группировки и числа групп."""
        if groups_count <= 0:
            raise ValueError("Количество групп должно быть положительным числом")
        metric = METRIC_HERD_PER_100HA if group_type == 0 else METRIC_YIELD
        _, rows = self.calculate_metric(metric, year, resolve_org_name=False)
        if not rows:
            raise ValueError(f"Нет данных для группировки за {year} год")
        max_val = int(max(row[1] for row in rows))
        interval = max_val // groups_count
        if interval <= 0:
            return max(1, round(max(row[1] for row in rows) / groups_count, 2))
        return interval

    def build_grouping(
        self,
        interval: int | float,
        groups_count: int,
        group_type: int,
        year: int,
    ) -> tuple[list[str], tuple[list[Any], ...]]:
        """Формирует интервальную группировку хозяйств.

        group_type == 0: по поголовью молочного стада на 100 га с.-х. угодий
        group_type == 1: по уровню продуктивности (среднегодовой удой)
        """
        if groups_count <= 0:
            raise ValueError("Количество групп должно быть больше 0")
        if interval <= 0:
            raise ValueError("Интервал группировки должен быть больше 0")

        # Нижние границы групп в порядке возрастания: [-1, interval, 2*interval, ..., (k-1)*interval]
        lower_bounds: list[int | float] = [i * interval for i in range(groups_count)]
        lower_bounds[0] = -1

        grouping_metric = METRIC_HERD_PER_100HA if group_type == 0 else METRIC_YIELD
        _, base_rows = self.calculate_metric(grouping_metric, year, resolve_org_name=False)

        # Распределяем организации по группам (корректно обрабатываем пустые интервалы)
        group_values: list[list[float]] = [[] for _ in range(groups_count)]
        group_org_ids: list[list[int]] = [[] for _ in range(groups_count)]

        for _, val, org_id in base_rows:
            bin_idx = 0
            for idx in range(groups_count - 1, -1, -1):
                if val > lower_bounds[idx]:
                    bin_idx = idx
                    break
            group_values[bin_idx].append(float(val))
            group_org_ids[bin_idx].append(int(org_id))

        # Загружаем все нужные показатели за год один раз
        def metric_map(m_name: str) -> dict[int, float]:
            _, m_rows = self.calculate_metric(m_name, year, resolve_org_name=False)
            return {int(r[2]): float(r[1]) for r in m_rows}

        def grouped_from_map(
            m_map: dict[int, float],
            allowed_ids: set[int] | None = None,
        ) -> list[list[float]]:
            if allowed_ids is None:
                return [[m_map[oid] for oid in ids if oid in m_map] for ids in group_org_ids]
            return [
                [m_map[oid] for oid in ids if oid in m_map and oid in allowed_ids]
                for ids in group_org_ids
            ]

        def grouped_from_db(table: str, col: str) -> list[list[float]]:
            result = []
            for ids in group_org_ids:
                vals = self.db.fetch_values_by_org_ids(table, col, ids, year=year)
                result.append(vals if vals else [0.0])
            return result

        sold_by_org = self.db.get_direct_indicator("milk", "realizovano_moloka", year)
        full_cost_by_org = self.db.get_direct_indicator(
            "milk", "polnaya_sebestoimost_realizovanogo_moloka", year
        )
        sales_active_ids = {oid for oid, val in sold_by_org.items() if val > 0.0}
        prof_active_ids = {
            oid for oid in sales_active_ids if full_cost_by_org.get(oid, 0.0) > 0.0
        }

        counts = [len(ids) for ids in group_org_ids]
        avg_group = [_mean_rounded(vals, 1) for vals in group_values]

        ploshad_groups = grouped_from_db("organization", "ploshad_selskoxozyastvennih_ugodiy")
        avg_ploshad = [_mean_rounded(vals, 1) for vals in ploshad_groups]
        share_ploshad = _shares_by_group(ploshad_groups)

        pogolovie_groups = grouped_from_db("cow", "srednegodovoe_pogolovie")
        avg_pogolovie = [_mean_rounded(vals, 0) for vals in pogolovie_groups]
        share_pogolovie = _shares_by_group(pogolovie_groups)

        milk_groups = grouped_from_db("milk", "proizvedeno_moloka")
        avg_milk = [_mean_rounded(vals, 1) for vals in milk_groups]
        share_milk = _shares_by_group(milk_groups)

        gos_groups = grouped_from_db("milk", "gosudarstvennaya_podderska_molochnoy_otrasli")
        avg_gos = [_mean_rounded(vals, 1) for vals in gos_groups]
        share_gos = _shares_by_group(gos_groups)

        avg_yield = [_mean_rounded(v, 0) for v in grouped_from_map(metric_map(METRIC_YIELD))]
        avg_calves = [_mean_rounded(v, 0) for v in grouped_from_map(metric_map(METRIC_CALVES_PER_100))]
        avg_cost_cow = [_mean_rounded(v, 1) for v in grouped_from_map(metric_map(METRIC_COST_PER_COW))]
        avg_prod_cost = [_mean_rounded(v, 1) for v in grouped_from_map(metric_map(METRIC_PROD_COST_PER_CWT))]
        avg_price = [
            _mean_rounded(v, 1)
            for v in grouped_from_map(metric_map(METRIC_AVG_SALE_PRICE), sales_active_ids)
        ]
        avg_profit = [
            _mean_rounded(v, 1)
            for v in grouped_from_map(metric_map(METRIC_PROFIT_PER_CWT), sales_active_ids)
        ]
        avg_market = [_mean_rounded(v, 1) for v in grouped_from_map(metric_map(METRIC_MARKETABILITY))]
        avg_rent = [
            _mean_rounded(v, 1)
            for v in grouped_from_map(metric_map(METRIC_GROSS_PROFITABILITY), prof_active_ids)
        ]

        if group_type == 0:
            row_labels = GROUP_MODULE_ROWS_1
            raw_rows = [
                counts,
                avg_group,
                avg_ploshad,
                share_ploshad,
                avg_pogolovie,
                share_pogolovie,
                avg_milk,
                share_milk,
                avg_yield,
                avg_calves,
                avg_cost_cow,
                avg_prod_cost,
                avg_price,
                avg_profit,
                avg_market,
                avg_gos,
                share_gos,
                avg_rent,
            ]
        elif group_type == 1:
            row_labels = GROUP_MODULE_ROWS_2
            raw_rows = [
                counts,
                avg_group,
                avg_pogolovie,
                share_pogolovie,
                avg_milk,
                share_milk,
                avg_calves,
                avg_cost_cow,
                avg_prod_cost,
                avg_price,
                avg_profit,
                avg_market,
                avg_gos,
                share_gos,
                avg_rent,
            ]
        else:
            raise ValueError(f"Неизвестный тип группировки: {group_type}")

        # Формируем заголовки интервалов
        step_offset = 0.1 if group_type == 0 else 1
        headers = ["Показатель"]
        for i in range(groups_count):
            if groups_count == 1:
                headers.append("свыше 0")
            elif i == 0:
                headers.append(f"от 0 до {lower_bounds[1]}")
            elif i == groups_count - 1:
                headers.append(f"свыше {lower_bounds[i]}")
            else:
                headers.append(f"от {lower_bounds[i] + step_offset} до {lower_bounds[i + 1]}")

        result_rows = tuple([label, *values] for label, values in zip(row_labels, raw_rows))
        return headers, result_rows

    def build_dashboard_table(
        self,
        table_title: str,
        groups_count: int,
        year: int,
    ) -> tuple[tuple[str, ...], list[list[Any]]]:
        """Подготавливает транспонированные данные группировки для дашборда."""
        from app.config import GROUP_MODULE_TITLES

        if table_title == GROUP_MODULE_TITLES[0]:
            group_type = 0
            metric_headers = GROUP_MODULE_ROWS_1
        elif table_title == GROUP_MODULE_TITLES[1]:
            group_type = 1
            metric_headers = GROUP_MODULE_ROWS_2
        else:
            raise ValueError(f"Неизвестная таблица группировки: {table_title}")

        interval = self.compute_grouping_interval(group_type, groups_count, year)
        column_names, values = self.build_grouping(interval, groups_count, group_type, year)

        # Транспонируем: каждая строка = [название_группы, val_metric_0, val_metric_1, ...]
        data: list[list[Any]] = []
        for col_idx in range(1, len(column_names)):
            row = [column_names[col_idx]]
            for metric_row in values:
                row.append(metric_row[col_idx])
            data.append(row)
        return metric_headers, data

    # -------------------- Готовые аналитические запросы (вкладка Отчеты) --------------------

    def run_report_query(
        self,
        query_id: int,
        op_symbol: str,
        threshold: float | str | None,
        year: int,
    ) -> QueryReportResult:
        """Выполняет один из 5 готовых аналитических запросов вкладки «Отчеты»."""
        op_func = OPERATORS.get(op_symbol)
        if query_id in (1, 2, 3, 4) and op_func is None:
            raise ValueError(f"Неизвестный оператор сравнения: {op_symbol}")

        if query_id == 1:
            cols, data = self.calculate_metric(METRIC_YIELD, year, resolve_org_name=True)
            all_vals = [row[1] for row in data]
            if threshold == "Среднее значение":
                target = round(statistics.mean(all_vals), 2) if all_vals else 0.0
            else:
                target = float(threshold)
            filtered = [list(row) for row in data if op_func(row[1], target)]
            summary = (
                f"Результаты:\n\n"
                f"Общее количество организаций: {len(data)}\n"
                f"Условие: {op_symbol}{target}\n"
                f"Итоговое количество организаций: {len(filtered)}"
            )
            return QueryReportResult(cols, filtered, summary)

        if query_id == 2:
            cols, data = self.calculate_metric(METRIC_HERD_PER_100HA, year, resolve_org_name=True)
            target = float(threshold)
            filtered = [list(row) for row in data if op_func(row[1], target)]
            summary = (
                f"Результаты:\n\n"
                f"Общее количество организаций: {len(data)}\n"
                f"Поголовье молочного стада на 100 га: {op_symbol} {target:g}\n"
                f"Итоговое количество организаций: {len(filtered)}"
            )
            return QueryReportResult(cols, filtered, summary)

        if query_id == 3:
            _, yield_rows = self.calculate_metric(METRIC_YIELD, year, resolve_org_name=False)
            cols, cost_rows = self.calculate_metric(METRIC_PROD_COST_PER_CWT, year, resolve_org_name=False)
            id_to_name = self.db.get_id_to_name_map("organization")
            yield_by_org = {int(r[2]): float(r[1]) for r in yield_rows}
            target = float(threshold)
            filtered = [
                [r[0], r[1], id_to_name.get(int(r[2]), str(r[2]))]
                for r in cost_rows
                if int(r[2]) in yield_by_org and op_func(yield_by_org[int(r[2])], target)
            ]
            avg_cost = round(statistics.mean([r[1] for r in filtered]), 2) if filtered else 0.0
            summary = (
                f"Результаты:\n\n"
                f"Общее количество организаций: {len(yield_rows)}\n"
                f"Среднегодовой удой: {op_symbol} {target:g}\n"
                f"Среднее значение производственной себестоимости: {avg_cost}\n"
                f"Итоговое количество организаций: {len(filtered)}"
            )
            return QueryReportResult(cols, filtered, summary)

        if query_id == 4:
            _, herd_rows = self.calculate_metric(METRIC_HERD_PER_100HA, year, resolve_org_name=False)
            cols, yield_rows = self.calculate_metric(METRIC_YIELD, year, resolve_org_name=False)
            id_to_name = self.db.get_id_to_name_map("organization")
            herd_by_org = {int(r[2]): float(r[1]) for r in herd_rows}
            target = float(threshold)
            filtered = [
                [r[0], r[1], id_to_name.get(int(r[2]), str(r[2]))]
                for r in yield_rows
                if int(r[2]) in herd_by_org and op_func(herd_by_org[int(r[2])], target)
            ]
            summary = (
                f"Результаты:\n\n"
                f"Общее количество организаций: {len(herd_rows)}\n"
                f"Поголовье молочного стада на 100 га: {op_symbol} {target:g}\n"
                f"Итоговое количество организаций: {len(filtered)}"
            )
            return QueryReportResult(cols, filtered, summary)

        if query_id == 5:
            # op_symbol: 'рентабельных' (>= 0) или 'нерентабельных' (< 0)
            _, profit_rows = self.calculate_metric(METRIC_PROFIT_PER_CWT, year, resolve_org_name=False)
            cols, rent_rows = self.calculate_metric(METRIC_GROSS_PROFITABILITY, year, resolve_org_name=False)
            id_to_name = self.db.get_id_to_name_map("organization")
            sold_by_org = self.db.get_direct_indicator("milk", "realizovano_moloka", year)
            full_cost_by_org = self.db.get_direct_indicator(
                "milk", "polnaya_sebestoimost_realizovanogo_moloka", year
            )

            all_profit_by_org = {int(r[2]): float(r[1]) for r in profit_rows}
            active_profit_by_org = {
                oid: val
                for oid, val in all_profit_by_org.items()
                if sold_by_org.get(oid, 0.0) > 0.0 and full_cost_by_org.get(oid, 0.0) > 0.0
            }
            no_sales_count = len(all_profit_by_org) - len(active_profit_by_org)

            is_profitable = op_symbol == "рентабельных"
            profitable_count = sum(1 for val in active_profit_by_org.values() if val >= 0.0)
            unprofitable_count = len(active_profit_by_org) - profitable_count

            filtered = [
                [r[0], r[1], id_to_name.get(int(r[2]), str(r[2]))]
                for r in rent_rows
                if int(r[2]) in active_profit_by_org
                and (
                    (active_profit_by_org[int(r[2])] >= 0.0)
                    if is_profitable
                    else (active_profit_by_org[int(r[2])] < 0.0)
                )
            ]
            total = len(profit_rows)
            active_total = len(active_profit_by_org)
            share_pct = round((len(filtered) / active_total) * 100, 1) if active_total else 0.0
            summary = (
                f"Результаты:\n\n"
                f"Общее количество организаций: {total}\n"
                f"Организаций без реализации (исключены из расчёта): {no_sales_count}\n"
                f"Количество рентабельных организаций: {profitable_count}\n"
                f"Количество нерентабельных организаций: {unprofitable_count}\n"
                f"Доля {op_symbol} организаций: {share_pct}%\n"
                f"Итоговое количество организаций: {len(filtered)}"
            )
            return QueryReportResult(cols, filtered, summary)

        raise ValueError(f"Неизвестный номер запроса: {query_id}")

    # -------------------- Контроль качества данных и IQR-выбросы --------------------

    @staticmethod
    def _iqr_unit_outliers(
        entries: Sequence[tuple[str, float]],
        metric_name: str,
        unit: str,
        decimals: int = 1,
    ) -> list[tuple[float, AnomalyItem]]:
        """Находит статистические выбросы по удельным показателям методом IQR Тьюки [Q1-1.5*IQR; Q3+1.5*IQR]."""
        if len(entries) < 5:
            return []

        import numpy as np

        vals = np.array([v for _, v in entries], dtype=float)
        q1, median, q3 = (float(x) for x in np.percentile(vals, [25, 50, 75]))
        iqr = q3 - q1
        if iqr <= 0.0:
            return []

        lo = max(0.0, q1 - 1.5 * iqr)
        hi = q3 + 1.5 * iqr

        def _fmt(v: float) -> str:
            return f"{v:,.{decimals}f}".replace(",", " ").replace(".", ",")

        found: list[tuple[float, AnomalyItem]] = []
        for org, val in entries:
            if val < lo or val > hi:
                direction = "выше" if val > hi else "ниже"
                score = abs(val - median) / iqr
                msg = (
                    f"{_fmt(val)} {unit} ({direction} коридора IQR {_fmt(lo)}–{_fmt(hi)}; "
                    f"медиана {_fmt(median)})"
                )
                found.append(
                    (
                        score,
                        AnomalyItem(
                            kind="iqr",
                            severity="warning",
                            organization=org,
                            metric_name=metric_name,
                            message=msg,
                            value=round(val, 2),
                            median=round(median, 2),
                            lower_bound=round(lo, 2),
                            upper_bound=round(hi, 2),
                        ),
                    )
                )
        return found

    def detect_table_anomalies(
        self,
        table_or_display: str,
        year: int,
    ) -> AnomalyReport | None:
        """Проверяет таблицы cow/milk/organization на логические ошибки и выбросы по удельным показателям (метод IQR)."""
        table = self.db.resolve_table_name(table_or_display)
        if table not in ("cow", "milk", "organization"):
            return None

        cols, rows = self.db.fetch_table_rows(table, year=int(year), resolve_fk=True)
        if not rows:
            return None

        col_idx = {c: i for i, c in enumerate(cols)}
        logic_items: list[AnomalyItem] = []
        iqr_scored: list[tuple[float, AnomalyItem]] = []

        if table == "milk":
            cost_per_cwt: list[tuple[str, float]] = []
            price_per_cwt: list[tuple[str, float]] = []

            for row in rows:
                org = str(row[col_idx["id_organization"]])
                prod = float(row[col_idx["proizvedeno_moloka"]] or 0.0)
                sold = float(row[col_idx["realizovano_moloka"]] or 0.0)
                full_cost = float(row[col_idx["polnaya_sebestoimost_realizovanogo_moloka"]] or 0.0)
                prod_cost = float(row[col_idx["proizvodstvennaya_sebestoimost_moloka"]] or 0.0)
                rev = float(row[col_idx["virychka_ot_realizacii_moloka"]] or 0.0)
                sub = float(row[col_idx["gosudarstvennaya_podderska_molochnoy_otrasli"]] or 0.0)

                if min(prod, sold, full_cost, prod_cost, rev, sub) < 0.0:
                    logic_items.append(
                        AnomalyItem(
                            kind="logic",
                            severity="error",
                            organization=org,
                            metric_name="Отрицательные значения",
                            message="Обнаружено отрицательное значение в показателях по молоку",
                        )
                    )
                if sold > prod + 1e-6:
                    logic_items.append(
                        AnomalyItem(
                            kind="logic",
                            severity="error",
                            organization=org,
                            metric_name="Товарность > 100%",
                            message=f"Реализовано {sold:,.1f} ц больше, чем произведено ({prod:,.1f} ц)".replace(",", " "),
                            value=round(sold, 1),
                        )
                    )
                elif prod > 0.0 and sold <= 0.0:
                    logic_items.append(
                        AnomalyItem(
                            kind="logic",
                            severity="warning",
                            organization=org,
                            metric_name="Нулевая реализация",
                            message=f"Произведено {prod:,.1f} ц молока, но реализация равна 0 ц".replace(",", " "),
                            value=0.0,
                        )
                    )

                if sold > 0.0 and full_cost > 0.0:
                    cost_per_cwt.append((org, full_cost * 1000.0 / sold))
                if sold > 0.0 and rev > 0.0:
                    price_per_cwt.append((org, rev * 1000.0 / sold))

            iqr_scored.extend(
                self._iqr_unit_outliers(cost_per_cwt, "Полная себестоимость 1 ц", "руб./ц", decimals=0)
            )
            iqr_scored.extend(
                self._iqr_unit_outliers(price_per_cwt, "Средняя цена реализации 1 ц", "руб./ц", decimals=0)
            )

        elif table == "cow":
            cost_per_cow: list[tuple[str, float]] = []
            calves_per_100: list[tuple[str, float]] = []

            for row in rows:
                org = str(row[col_idx["id_organization"]])
                herd = float(row[col_idx["srednegodovoe_pogolovie"]] or 0.0)
                cost = float(row[col_idx["zatrati_na_molochnoe_stado"]] or 0.0)
                calves = float(row[col_idx["priplod"]] or 0.0)

                if min(herd, cost, calves) < 0.0:
                    logic_items.append(
                        AnomalyItem(
                            kind="logic",
                            severity="error",
                            organization=org,
                            metric_name="Отрицательные значения",
                            message="Обнаружено отрицательное значение в показателях по стаду",
                        )
                    )
                if herd <= 0.0 and (cost > 0.0 or calves > 0.0):
                    logic_items.append(
                        AnomalyItem(
                            kind="logic",
                            severity="error",
                            organization=org,
                            metric_name="Нулевое поголовье",
                            message="Указано нулевое поголовье при ненулевых затратах или приплоде",
                            value=0.0,
                        )
                    )
                elif herd > 0.0 and calves <= 0.0:
                    logic_items.append(
                        AnomalyItem(
                            kind="logic",
                            severity="warning",
                            organization=org,
                            metric_name="Нулевой приплод",
                            message=f"Поголовье {herd:,.0f} гол., но приплод равен 0 гол.".replace(",", " "),
                            value=0.0,
                        )
                    )

                if herd > 0.0 and cost > 0.0:
                    cost_per_cow.append((org, cost / herd))
                if herd > 0.0 and calves > 0.0:
                    calves_per_100.append((org, calves / herd * 100.0))

            iqr_scored.extend(
                self._iqr_unit_outliers(cost_per_cow, "Затраты на 1 корову", "тыс. руб./гол.", decimals=1)
            )
            iqr_scored.extend(
                self._iqr_unit_outliers(calves_per_100, "Выход приплода на 100 коров", "гол.", decimals=1)
            )

        elif table == "organization":
            for row in rows:
                org = str(row[col_idx["nazvanie"]])
                raw_area = row[col_idx["ploshad_selskoxozyastvennih_ugodiy"]]
                area = None if raw_area is None else float(raw_area)

                if area is not None and area < 0.0:
                    logic_items.append(
                        AnomalyItem(
                            kind="logic",
                            severity="error",
                            organization=org,
                            metric_name="Отрицательная площадь с.-х. угодий",
                            message="Обнаружено отрицательное значение площади с.-х. угодий",
                            value=round(area, 2),
                        )
                    )
                elif area is None or area <= 0.0:
                    logic_items.append(
                        AnomalyItem(
                            kind="logic",
                            severity="warning",
                            organization=org,
                            metric_name="Нулевая площадь с.-х. угодий",
                            message="Площадь с.-х. угодий равна 0 га — показатель поголовья на 100 га будет некорректным",
                            value=0.0,
                        )
                    )

        logic_items.sort(key=lambda item: (0 if item.severity == "error" else 1, item.organization))
        iqr_scored.sort(key=lambda pair: pair[0], reverse=True)
        all_items = logic_items + [item for _, item in iqr_scored]
        if not all_items:
            return None

        return AnomalyReport(
            method="Логические проверки и метод IQR (Тьюки) по удельным показателям",
            items=all_items,
        )

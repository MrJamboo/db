"""Сервис сценарного моделирования и оптимизации господдержки молочной отрасли."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Sequence

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp

from app.database import Database

SCOPE_ALL = "Весь край"
SCOPE_ZONE = "Зона"
SCOPE_RAION = "Район"
SCOPE_FARM = "Хозяйство"
SCOPE_LEVELS: tuple[str, ...] = (SCOPE_ALL, SCOPE_ZONE, SCOPE_RAION, SCOPE_FARM)

STATUS_SUSTAINABLE = "Устойчиво прибыльное"
STATUS_DEPENDENT = "Зависимо от субсидий"
STATUS_LOSS = "Убыточное"
STATUS_NO_DATA = "Нет реализации"

STRAT_MAX_BREAKEVEN = "max_breakeven"
STRAT_MAX_MIN_PROF = "max_min_prof"
STRAT_PROPORTIONAL = "proportional"

STRATEGY_LABELS: dict[str, str] = {
    STRAT_MAX_BREAKEVEN: "Максимум хозяйств в безубыточность",
    STRAT_MAX_MIN_PROF: "Выравнивание минимальной рентабельности (LP)",
    STRAT_PROPORTIONAL: "Пропорционально объёму реализации",
}


@dataclass(frozen=True)
class FarmFinancialRecord:
    """Исходные производственно-финансовые показатели хозяйства за год."""

    org_id: int
    year: int
    org_name: str
    raion_name: str
    zona_name: str
    area_ha: float
    herd_count: float
    produced_cwt: float
    sold_cwt: float
    full_cost_k: float
    revenue_k: float
    subsidy_k: float


@dataclass(frozen=True)
class FarmMetrics:
    """Расчётные показатели окупаемости, рентабельности и зависимости от субсидий."""

    record: FarmFinancialRecord
    profit_no_sub_k: float
    profit_with_sub_k: float
    profitability_no_sub_pct: float | None
    profitability_with_sub_pct: float | None
    cost_recovery_no_sub: float | None
    cost_recovery_with_sub: float | None
    avg_price_per_cwt: float | None
    full_cost_per_cwt: float | None
    breakeven_price_no_sub: float | None
    breakeven_price_with_sub: float | None
    safety_margin_no_sub_pct: float | None
    safety_margin_with_sub_pct: float | None
    subsidy_per_cwt: float | None
    subsidy_share_pct: float | None
    status: str


@dataclass(frozen=True)
class AggregatedMetrics:
    """Агрегированные показатели по выбранной совокупности хозяйств."""

    farm_count: int
    active_count: int
    inactive_count: int
    total_sold_cwt: float
    total_cost_k: float
    total_revenue_k: float
    total_subsidy_k: float
    total_deficit_k: float
    profit_no_sub_k: float
    profit_with_sub_k: float
    profitability_no_sub_pct: float | None
    profitability_with_sub_pct: float | None
    cost_recovery_no_sub: float | None
    cost_recovery_with_sub: float | None
    avg_price_per_cwt: float | None
    breakeven_price_no_sub: float | None
    breakeven_price_with_sub: float | None
    safety_margin_no_sub_pct: float | None
    safety_margin_with_sub_pct: float | None
    sustainable_count: int
    dependent_count: int
    loss_count: int


@dataclass(frozen=True)
class AnalysisResult:
    """Результат оценки окупаемости и зависимости от субсидий."""

    farms: list[FarmMetrics]
    summary: AggregatedMetrics
    warnings: list[str]


@dataclass(frozen=True)
class ScenarioParams:
    """Параметры сценарного моделирования (изменения в процентах)."""

    price_delta_pct: float = 0.0
    cost_delta_pct: float = 0.0
    volume_delta_pct: float = 0.0
    subsidy_delta_pct: float = 0.0


PRESETS: dict[str, ScenarioParams] = {
    "Сброс": ScenarioParams(0.0, 0.0, 0.0, 0.0),
    "Без субсидий": ScenarioParams(0.0, 0.0, 0.0, -100.0),
    "Рост затрат +15%": ScenarioParams(0.0, 15.0, 0.0, 0.0),
    "Падение цены −10%": ScenarioParams(-10.0, 0.0, 0.0, 0.0),
}


@dataclass(frozen=True)
class ScenarioFarmComparison:
    """Сравнение показателей хозяйства между базой и сценарием."""

    base: FarmMetrics
    scenario: FarmMetrics
    delta_profit_with_sub_k: float
    delta_prof_with_sub_pct: float | None


@dataclass(frozen=True)
class ScenarioResult:
    """Полный результат расчёта сценарного моделирования."""

    params: ScenarioParams
    base: AnalysisResult
    scenario: AnalysisResult
    comparisons: list[ScenarioFarmComparison]
    warnings: list[str]


@dataclass(frozen=True)
class OptimizationFarmRow:
    """Строка результата оптимизации распределения господдержки по хозяйству."""

    record: FarmFinancialRecord
    fact_subsidy_k: float
    opt_subsidy_k: float
    delta_subsidy_k: float
    fact_profit_k: float
    opt_profit_k: float
    fact_prof_pct: float | None
    opt_prof_pct: float | None
    fact_status: str
    opt_status: str


@dataclass(frozen=True)
class OptimizationResult:
    """Результат математической оптимизации распределения субсидий."""

    strategy: str
    requested_budget_k: float
    allocated_budget_k: float
    unspent_budget_k: float
    per_farm_cap_k: float | None
    rows: list[OptimizationFarmRow]
    fact_summary: AggregatedMetrics
    opt_summary: AggregatedMetrics
    fact_min_prof_pct: float | None
    opt_min_prof_pct: float | None
    status_message: str
    warnings: list[str]
    solver_success: bool


def _safe_ratio(num: float, den: float, scale: float = 1.0) -> float | None:
    """Безопасное деление: возвращает None при неположительном или неконечном знаменателе."""
    if not (math.isfinite(num) and math.isfinite(den) and math.isfinite(scale)):
        return None
    if den <= 0.0:
        return None
    return (num / den) * scale


def load_records(db: Database, year: int) -> list[FarmFinancialRecord]:
    """Загружает производственно-финансовые записи хозяйств из БД за указанный год."""
    raw_rows = db.fetch_simulation_records(int(year))
    return [
        FarmFinancialRecord(
            org_id=int(row["org_id"]),
            year=int(row["year"]),
            org_name=str(row["org_name"]),
            raion_name=str(row["raion_name"]),
            zona_name=str(row["zona_name"]),
            area_ha=float(row["area_ha"] or 0.0),
            herd_count=float(row["herd_count"] or 0.0),
            produced_cwt=float(row["produced_cwt"] or 0.0),
            sold_cwt=float(row["sold_cwt"] or 0.0),
            full_cost_k=float(row["full_cost_k"] or 0.0),
            revenue_k=float(row["revenue_k"] or 0.0),
            subsidy_k=float(row["subsidy_k"] or 0.0),
        )
        for row in raw_rows
    ]


def get_scope_values(records: Sequence[FarmFinancialRecord], scope_level: str) -> list[str]:
    """Возвращает отсортированный список доступных значений фильтра для уровня иерархии."""
    if scope_level == SCOPE_ZONE:
        return sorted({r.zona_name for r in records})
    if scope_level == SCOPE_RAION:
        return sorted({r.raion_name for r in records})
    if scope_level == SCOPE_FARM:
        return sorted({r.org_name for r in records})
    return []


def filter_records(
    records: Sequence[FarmFinancialRecord],
    scope_level: str,
    scope_value: str | None = None,
) -> list[FarmFinancialRecord]:
    """Фильтрует записи хозяйств по уровню и значению охвата."""
    if scope_level == SCOPE_ALL or not scope_value:
        return list(records)
    if scope_level == SCOPE_ZONE:
        return [r for r in records if r.zona_name == scope_value]
    if scope_level == SCOPE_RAION:
        return [r for r in records if r.raion_name == scope_value]
    if scope_level == SCOPE_FARM:
        return [r for r in records if r.org_name == scope_value]
    return list(records)


def compute_farm_metrics(record: FarmFinancialRecord) -> FarmMetrics:
    """Рассчитывает финансовые показатели и статус окупаемости для одного хозяйства."""
    rev = float(record.revenue_k)
    cost = float(record.full_cost_k)
    sub = float(record.subsidy_k)
    vol = float(record.sold_cwt)

    profit_no_sub_k = rev - cost
    profit_with_sub_k = rev + sub - cost

    eps = 1e-6
    if cost <= 0.0:
        status = STATUS_NO_DATA
    elif profit_no_sub_k >= -eps:
        status = STATUS_SUSTAINABLE
    elif profit_with_sub_k >= -eps:
        status = STATUS_DEPENDENT
    else:
        status = STATUS_LOSS

    return FarmMetrics(
        record=record,
        profit_no_sub_k=profit_no_sub_k,
        profit_with_sub_k=profit_with_sub_k,
        profitability_no_sub_pct=_safe_ratio(rev - cost, cost, 100.0),
        profitability_with_sub_pct=_safe_ratio(rev + sub - cost, cost, 100.0),
        cost_recovery_no_sub=_safe_ratio(rev, cost, 1.0),
        cost_recovery_with_sub=_safe_ratio(rev + sub, cost, 1.0),
        avg_price_per_cwt=_safe_ratio(rev, vol, 1000.0),
        full_cost_per_cwt=_safe_ratio(cost, vol, 1000.0),
        breakeven_price_no_sub=_safe_ratio(cost, vol, 1000.0),
        breakeven_price_with_sub=_safe_ratio(max(0.0, cost - sub), vol, 1000.0),
        safety_margin_no_sub_pct=_safe_ratio(rev - cost, rev, 100.0),
        safety_margin_with_sub_pct=_safe_ratio(rev + sub - cost, rev, 100.0),
        subsidy_per_cwt=_safe_ratio(sub, vol, 1000.0),
        subsidy_share_pct=_safe_ratio(sub, rev + sub, 100.0),
        status=status,
    )


def aggregate_metrics(farm_metrics: Sequence[FarmMetrics]) -> AggregatedMetrics:
    """Агрегирует показатели из сумм по выборке хозяйств."""
    farm_count = len(farm_metrics)
    active = [fm for fm in farm_metrics if fm.record.full_cost_k > 0.0]
    active_count = len(active)
    inactive_count = farm_count - active_count

    total_sold_cwt = sum(fm.record.sold_cwt for fm in farm_metrics)
    total_cost_k = sum(fm.record.full_cost_k for fm in farm_metrics)
    total_revenue_k = sum(fm.record.revenue_k for fm in farm_metrics)
    total_subsidy_k = sum(fm.record.subsidy_k for fm in farm_metrics)
    total_deficit_k = sum(max(0.0, fm.record.full_cost_k - fm.record.revenue_k) for fm in active)

    profit_no_sub_k = total_revenue_k - total_cost_k
    profit_with_sub_k = total_revenue_k + total_subsidy_k - total_cost_k

    sustainable_count = sum(1 for fm in farm_metrics if fm.status == STATUS_SUSTAINABLE)
    dependent_count = sum(1 for fm in farm_metrics if fm.status == STATUS_DEPENDENT)
    loss_count = sum(1 for fm in farm_metrics if fm.status == STATUS_LOSS)

    return AggregatedMetrics(
        farm_count=farm_count,
        active_count=active_count,
        inactive_count=inactive_count,
        total_sold_cwt=total_sold_cwt,
        total_cost_k=total_cost_k,
        total_revenue_k=total_revenue_k,
        total_subsidy_k=total_subsidy_k,
        total_deficit_k=total_deficit_k,
        profit_no_sub_k=profit_no_sub_k,
        profit_with_sub_k=profit_with_sub_k,
        profitability_no_sub_pct=_safe_ratio(total_revenue_k - total_cost_k, total_cost_k, 100.0),
        profitability_with_sub_pct=_safe_ratio(
            total_revenue_k + total_subsidy_k - total_cost_k, total_cost_k, 100.0
        ),
        cost_recovery_no_sub=_safe_ratio(total_revenue_k, total_cost_k, 1.0),
        cost_recovery_with_sub=_safe_ratio(total_revenue_k + total_subsidy_k, total_cost_k, 1.0),
        avg_price_per_cwt=_safe_ratio(total_revenue_k, total_sold_cwt, 1000.0),
        breakeven_price_no_sub=_safe_ratio(total_cost_k, total_sold_cwt, 1000.0),
        breakeven_price_with_sub=_safe_ratio(
            max(0.0, total_cost_k - total_subsidy_k), total_sold_cwt, 1000.0
        ),
        safety_margin_no_sub_pct=_safe_ratio(total_revenue_k - total_cost_k, total_revenue_k, 100.0),
        safety_margin_with_sub_pct=_safe_ratio(
            total_revenue_k + total_subsidy_k - total_cost_k, total_revenue_k, 100.0
        ),
        sustainable_count=sustainable_count,
        dependent_count=dependent_count,
        loss_count=loss_count,
    )


def analyze(records: Sequence[FarmFinancialRecord]) -> AnalysisResult:
    """Проводит анализ окупаемости, порога безубыточности и зависимости от субсидий."""
    farms = [compute_farm_metrics(r) for r in records]
    summary = aggregate_metrics(farms)
    warnings: list[str] = []
    if not farms:
        warnings.append("Нет данных по выбранному году и фильтру.")
    elif summary.total_subsidy_k <= 0.0:
        warnings.append("За выбранный год и фильтр данные о господдержке отсутствуют (субсидии = 0).")
    return AnalysisResult(farms=farms, summary=summary, warnings=warnings)


def simulate(records: Sequence[FarmFinancialRecord], params: ScenarioParams) -> ScenarioResult:
    """Выполняет расчёт сценарного моделирования и сравнивает его с базовым состоянием."""
    vol_mult = max(0.0, 1.0 + params.volume_delta_pct / 100.0)
    price_mult = max(0.0, 1.0 + params.price_delta_pct / 100.0)
    cost_mult = max(0.0, 1.0 + params.cost_delta_pct / 100.0)
    sub_mult = max(0.0, 1.0 + params.subsidy_delta_pct / 100.0)

    base = analyze(records)
    transformed_records = [
        replace(
            r,
            sold_cwt=r.sold_cwt * vol_mult,
            revenue_k=r.revenue_k * price_mult * vol_mult,
            full_cost_k=r.full_cost_k * cost_mult * vol_mult,
            subsidy_k=r.subsidy_k * sub_mult,
        )
        for r in records
    ]
    scenario = analyze(transformed_records)

    comparisons: list[ScenarioFarmComparison] = []
    for base_fm, scen_fm in zip(base.farms, scenario.farms):
        delta_profit = scen_fm.profit_with_sub_k - base_fm.profit_with_sub_k
        if (
            scen_fm.profitability_with_sub_pct is not None
            and base_fm.profitability_with_sub_pct is not None
        ):
            delta_prof: float | None = (
                scen_fm.profitability_with_sub_pct - base_fm.profitability_with_sub_pct
            )
        else:
            delta_prof = None
        comparisons.append(
            ScenarioFarmComparison(
                base=base_fm,
                scenario=scen_fm,
                delta_profit_with_sub_k=delta_profit,
                delta_prof_with_sub_pct=delta_prof,
            )
        )

    warnings = list(base.warnings)
    if base.summary.total_subsidy_k <= 0.0 and params.subsidy_delta_pct != 0.0:
        warnings.append("Фактические субсидии равны 0 — изменение % субсидий не влияет на результат.")

    return ScenarioResult(
        params=params,
        base=base,
        scenario=scenario,
        comparisons=comparisons,
        warnings=warnings,
    )


def _waterfill_proportional(weights: np.ndarray, budget: float, caps: np.ndarray) -> np.ndarray:
    """Пропорциональное распределение бюджета с итеративным насыщением верхних лимитов."""
    w = np.asarray(weights, dtype=float)
    c = np.asarray(caps, dtype=float)
    n = len(w)
    alloc = np.zeros(n, dtype=float)
    if n == 0 or budget <= 0.0:
        return alloc

    remaining = float(budget)
    active_mask = (w > 0.0) & (c > 1e-12)

    for _ in range(n):
        if remaining <= 1e-9 or not np.any(active_mask):
            break
        w_sum = float(np.sum(w[active_mask]))
        if w_sum <= 0.0:
            break

        proposal = remaining * (w[active_mask] / w_sum)
        headroom = c[active_mask] - alloc[active_mask]
        saturated = proposal >= headroom - 1e-12

        if not np.any(saturated):
            alloc[active_mask] += proposal
            remaining = 0.0
            break

        active_indices = np.flatnonzero(active_mask)
        sat_indices = active_indices[saturated]
        added = float(np.sum(headroom[saturated]))
        alloc[sat_indices] = c[sat_indices]
        remaining = max(0.0, remaining - added)
        active_mask[sat_indices] = False

    alloc = np.clip(alloc, 0.0, c)
    return alloc


def _greedy_max_breakeven(deficits: np.ndarray, budget: float, caps: np.ndarray) -> np.ndarray:
    """Точный жадный алгоритм (сортировка по возрастанию дефицита) как резерв для MILP."""
    n = len(deficits)
    alloc = np.zeros(n, dtype=float)
    remaining = float(budget)
    candidates = [
        (float(deficits[i]), i)
        for i in range(n)
        if deficits[i] > 0.0 and deficits[i] <= caps[i] + 1e-9
    ]
    candidates.sort(key=lambda pair: pair[0])
    for deficit, idx in candidates:
        if remaining + 1e-9 >= deficit:
            give = min(deficit, float(caps[idx]), remaining)
            alloc[idx] = give
            remaining = max(0.0, remaining - give)
    return alloc


def _solve_max_breakeven(
    cost: np.ndarray,
    rev: np.ndarray,
    sold: np.ndarray,
    budget_k: float,
    caps: np.ndarray,
    distribute_remainder: bool,
) -> tuple[np.ndarray, bool, list[str]]:
    """Решает задачу максимизации числа безубыточных хозяйств (MILP + опц. дораспределение)."""
    n = len(cost)
    deficits = np.maximum(0.0, cost - rev)
    warnings: list[str] = []

    eps_tie = 1.0 / (max(budget_k, 1.0) * 100.0)
    c_obj = np.concatenate([np.full(n, eps_tie, dtype=float), np.full(n, -1.0, dtype=float)])
    integrality = np.concatenate([np.zeros(n, dtype=int), np.ones(n, dtype=int)])

    lb_vars = np.zeros(2 * n, dtype=float)
    ub_vars = np.concatenate([np.minimum(caps, budget_k), np.ones(n, dtype=float)])

    A = np.zeros((n + 1, 2 * n), dtype=float)
    A[0, :n] = 1.0
    for i in range(n):
        A[1 + i, i] = -1.0
        A[1 + i, n + i] = deficits[i]
    ub_con = np.concatenate([np.array([budget_k], dtype=float), np.zeros(n, dtype=float)])
    lb_con = np.full(n + 1, -np.inf, dtype=float)

    res = milp(
        c=c_obj,
        integrality=integrality,
        bounds=Bounds(lb_vars, ub_vars),
        constraints=LinearConstraint(A, lb_con, ub_con),
    )

    if res.success and res.x is not None:
        x = np.clip(res.x[:n], 0.0, caps)
        x = np.minimum(x, deficits)
        solver_success = True
    else:
        x = _greedy_max_breakeven(deficits, budget_k, caps)
        solver_success = False
        warnings.append("MILP-решатель не сошёлся; применён жадный резервный алгоритм.")

    if distribute_remainder:
        rem = float(budget_k - np.sum(x))
        if rem > 1e-6:
            headroom = np.maximum(0.0, caps - x)
            sold_pos = np.maximum(0.0, sold)
            if float(np.sum(sold_pos[headroom > 1e-12])) <= 0.0:
                warnings.append(
                    "Остаток бюджета не удалось распределить пропорционально: у доступных хозяйств нулевая реализация."
                )
            else:
                x = x + _waterfill_proportional(sold_pos, rem, headroom)

    return np.clip(x, 0.0, caps), solver_success, warnings


def _solve_max_min_prof(
    cost: np.ndarray,
    rev: np.ndarray,
    budget_k: float,
    caps: np.ndarray,
) -> tuple[np.ndarray, bool, list[str]]:
    """Решает задачу максимизации минимальной рентабельности (LP с лексикографическим насыщением)."""
    n = len(cost)
    warnings: list[str] = []

    def _run_lp(
        free_indices: np.ndarray,
        rem_budget: float,
        lb_free: np.ndarray,
        ub_free: np.ndarray,
    ) -> tuple[np.ndarray | None, float | None, bool]:
        m = len(free_indices)
        if m == 0:
            return np.zeros(0, dtype=float), None, True

        c_obj = np.concatenate([np.zeros(m, dtype=float), np.array([-1.0], dtype=float)])
        A_ub = np.zeros((m + 1, m + 1), dtype=float)
        A_ub[0, :m] = 1.0
        b_ub = np.zeros(m + 1, dtype=float)
        b_ub[0] = max(0.0, rem_budget)

        for k, idx in enumerate(free_indices):
            A_ub[1 + k, k] = -1.0
            A_ub[1 + k, m] = cost[idx]
            b_ub[1 + k] = rev[idx] - cost[idx]

        bounds = [(float(lb_free[k]), float(ub_free[k])) for k in range(m)] + [(None, None)]
        res = linprog(c=c_obj, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
        if not res.success or res.x is None:
            return None, None, False
        x_free = np.clip(res.x[:m], lb_free, ub_free)
        return x_free, float(res.x[m]), True

    all_idx = np.arange(n, dtype=int)
    ub_all = np.minimum(caps, budget_k)
    lb_all = np.zeros(n, dtype=float)

    x_init, t_star, ok = _run_lp(all_idx, budget_k, lb_all, ub_all)
    if not ok or x_init is None or t_star is None:
        warnings.append("LP-решатель не смог найти оптимальное решение.")
        return np.zeros(n, dtype=float), False, warnings

    x = x_init.copy()
    frozen = np.zeros(n, dtype=bool)

    for _ in range(n):
        rem = float(budget_k - np.sum(x))
        if rem <= 1e-3:
            break

        newly_sat = (~frozen) & (x >= ub_all - 1e-6)
        if not np.any(newly_sat):
            break

        frozen[newly_sat] = True
        x[newly_sat] = ub_all[newly_sat]
        lb_all[newly_sat] = ub_all[newly_sat]

        free_idx = np.flatnonzero(~frozen)
        if len(free_idx) == 0:
            break

        # Фиксируем достигнутый минимум рентабельности для несрезанных хозяйств
        req_lb = np.maximum(0.0, (1.0 + t_star) * cost[free_idx] - rev[free_idx])
        req_lb = np.minimum(req_lb, x[free_idx])
        lb_free = np.clip(np.maximum(lb_all[free_idx], req_lb), 0.0, ub_all[free_idx])
        lb_all[free_idx] = lb_free

        rem_budget = max(0.0, float(budget_k - np.sum(x[frozen])))
        if float(np.sum(lb_free)) > rem_budget + 1e-6:
            break

        x_free, new_t, ok2 = _run_lp(free_idx, rem_budget, lb_free, ub_all[free_idx])
        if not ok2 or x_free is None or new_t is None:
            break
        x[free_idx] = x_free
        t_star = new_t

    return np.clip(x, 0.0, caps), True, warnings


def optimize_subsidies(
    records: Sequence[FarmFinancialRecord],
    strategy: str,
    budget_k: float,
    per_farm_cap_k: float | None = None,
    distribute_remainder: bool = False,
) -> OptimizationResult:
    """Оптимизирует распределение бюджета господдержки между хозяйствами."""
    if len(records) == 0:
        raise ValueError("Список хозяйств для оптимизации не может быть пустым.")
    if not math.isfinite(budget_k) or budget_k < 0.0:
        raise ValueError("Бюджет господдержки должен быть конечным неотрицательным числом.")
    if per_farm_cap_k is not None and (not math.isfinite(per_farm_cap_k) or per_farm_cap_k < 0.0):
        raise ValueError("Лимит на одно хозяйство должен быть конечным неотрицательным числом.")
    if strategy not in STRATEGY_LABELS:
        raise ValueError(f"Неизвестная стратегия оптимизации: {strategy}")

    active_indices = [idx for idx, r in enumerate(records) if r.full_cost_k > 0.0]
    n = len(active_indices)
    warnings: list[str] = []

    if per_farm_cap_k is not None and n > 0 and per_farm_cap_k * n < budget_k - 1e-6:
        warnings.append(
            f"Суммарный лимит на {n} активных хозяйств ({per_farm_cap_k * n:.1f} тыс. руб.) "
            f"меньше бюджета ({budget_k:.1f} тыс. руб.) — часть бюджета останется неиспользованной."
        )

    opt_subs_all = np.zeros(len(records), dtype=float)
    solver_success = True

    if n == 0:
        warnings.append("Нет активных хозяйств с положительной себестоимостью — субсидии не распределены.")
    elif budget_k > 0.0:
        cost = np.array([records[idx].full_cost_k for idx in active_indices], dtype=float)
        rev = np.array([records[idx].revenue_k for idx in active_indices], dtype=float)
        sold = np.array([records[idx].sold_cwt for idx in active_indices], dtype=float)
        cap_val = float(per_farm_cap_k) if per_farm_cap_k is not None else float(budget_k)
        caps = np.full(n, cap_val, dtype=float)

        if strategy == STRAT_MAX_BREAKEVEN:
            x_active, solver_success, strat_warnings = _solve_max_breakeven(
                cost, rev, sold, float(budget_k), caps, distribute_remainder
            )
            warnings.extend(strat_warnings)
        elif strategy == STRAT_MAX_MIN_PROF:
            x_active, solver_success, strat_warnings = _solve_max_min_prof(
                cost, rev, float(budget_k), caps
            )
            warnings.extend(strat_warnings)
        else:  # STRAT_PROPORTIONAL
            sold_pos = np.maximum(0.0, sold)
            if float(np.sum(sold_pos)) <= 0.0:
                x_active = np.zeros(n, dtype=float)
                warnings.append(
                    "Суммарный объём реализации молока равен 0 — пропорциональное распределение невозможно."
                )
            else:
                x_active = _waterfill_proportional(sold_pos, float(budget_k), caps)

        for local_i, orig_i in enumerate(active_indices):
            opt_subs_all[orig_i] = float(x_active[local_i])

    fact_fms: list[FarmMetrics] = []
    opt_fms: list[FarmMetrics] = []
    rows: list[OptimizationFarmRow] = []

    for idx, rec in enumerate(records):
        opt_sub = float(opt_subs_all[idx])
        fact_fm = compute_farm_metrics(rec)
        opt_fm = compute_farm_metrics(replace(rec, subsidy_k=opt_sub))
        fact_fms.append(fact_fm)
        opt_fms.append(opt_fm)
        rows.append(
            OptimizationFarmRow(
                record=rec,
                fact_subsidy_k=rec.subsidy_k,
                opt_subsidy_k=opt_sub,
                delta_subsidy_k=opt_sub - rec.subsidy_k,
                fact_profit_k=fact_fm.profit_with_sub_k,
                opt_profit_k=opt_fm.profit_with_sub_k,
                fact_prof_pct=fact_fm.profitability_with_sub_pct,
                opt_prof_pct=opt_fm.profitability_with_sub_pct,
                fact_status=fact_fm.status,
                opt_status=opt_fm.status,
            )
        )

    fact_summary = aggregate_metrics(fact_fms)
    opt_summary = aggregate_metrics(opt_fms)

    fact_min_prof_pct = min(
        (fm.profitability_with_sub_pct for fm in fact_fms if fm.profitability_with_sub_pct is not None),
        default=None,
    )
    opt_min_prof_pct = min(
        (fm.profitability_with_sub_pct for fm in opt_fms if fm.profitability_with_sub_pct is not None),
        default=None,
    )

    allocated_budget_k = float(sum(row.opt_subsidy_k for row in rows))
    unspent_budget_k = max(0.0, float(budget_k) - allocated_budget_k)

    fact_breakeven = fact_summary.sustainable_count + fact_summary.dependent_count
    opt_breakeven = opt_summary.sustainable_count + opt_summary.dependent_count
    status_message = (
        f"Стратегия «{STRATEGY_LABELS[strategy]}»: распределено {allocated_budget_k:,.1f} "
        f"из {budget_k:,.1f} тыс. руб.; безубыточных хозяйств: {fact_breakeven} → {opt_breakeven}."
    ).replace(",", " ")

    return OptimizationResult(
        strategy=strategy,
        requested_budget_k=float(budget_k),
        allocated_budget_k=allocated_budget_k,
        unspent_budget_k=unspent_budget_k,
        per_farm_cap_k=per_farm_cap_k,
        rows=rows,
        fact_summary=fact_summary,
        opt_summary=opt_summary,
        fact_min_prof_pct=fact_min_prof_pct,
        opt_min_prof_pct=opt_min_prof_pct,
        status_message=status_message,
        warnings=warnings,
        solver_success=solver_success,
    )

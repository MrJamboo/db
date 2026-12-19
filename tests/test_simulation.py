"""Компактные тесты модуля сценарного моделирования и оптимизации господдержки."""

from __future__ import annotations

import pytest

from app.config import DB_PATH
from app.database import Database
from app.services.simulation import (
    SCOPE_ALL,
    SCOPE_ZONE,
    STATUS_DEPENDENT,
    STATUS_LOSS,
    STATUS_NO_DATA,
    STATUS_SUSTAINABLE,
    STRAT_MAX_BREAKEVEN,
    STRAT_MAX_MIN_PROF,
    STRAT_PROPORTIONAL,
    FarmFinancialRecord,
    ScenarioParams,
    analyze,
    compute_farm_metrics,
    filter_records,
    get_scope_values,
    load_records,
    optimize_subsidies,
    simulate,
)


@pytest.fixture(scope="module")
def records_2022() -> list[FarmFinancialRecord]:
    with Database(DB_PATH) as db:
        return load_records(db, 2022)


def test_load_records_and_scope_filtering() -> None:
    with Database(DB_PATH) as db:
        r22 = load_records(db, 2022)
        r23 = load_records(db, 2023)
        r24 = load_records(db, 2024)
        assert (len(r22), len(r23), len(r24)) == (57, 55, 51)
        assert load_records(db, 1999) == []

    zones = get_scope_values(r22, SCOPE_ZONE)
    assert len(zones) >= 3
    subset = filter_records(r22, SCOPE_ZONE, zones[0])
    assert subset and all(r.zona_name == zones[0] for r in subset)
    assert len(filter_records(r22, SCOPE_ALL)) == 57


def test_payback_metrics_real_2022_and_zero_cost_guard(records_2022: list[FarmFinancialRecord]) -> None:
    res = analyze(records_2022)
    s = res.summary
    assert s.sustainable_count == 45
    assert s.dependent_count == 3
    assert s.loss_count == 6
    assert s.inactive_count == 3
    assert s.total_subsidy_k == pytest.approx(1_114_116.63, rel=1e-4)
    assert s.total_deficit_k == pytest.approx(98_322.0, rel=1e-3)

    # Нулевая себестоимость и реализация не должны вызывать деление на ноль
    zero_rec = FarmFinancialRecord(999, 2022, "Пустое", "Район", "Зона", 100, 0, 0, 0, 0.0, 0.0, 500.0)
    fm = compute_farm_metrics(zero_rec)
    assert fm.status == STATUS_NO_DATA
    assert fm.profitability_no_sub_pct is None
    assert fm.breakeven_price_no_sub is None
    assert fm.safety_margin_with_sub_pct is None


def test_whatif_simulation_identity_and_no_subsidies(records_2022: list[FarmFinancialRecord]) -> None:
    zero = simulate(records_2022, ScenarioParams())
    assert zero.scenario.summary.profit_with_sub_k == pytest.approx(zero.base.summary.profit_with_sub_k)

    no_sub = simulate(records_2022, ScenarioParams(subsidy_delta_pct=-100.0))
    assert no_sub.scenario.summary.total_subsidy_k == 0.0
    # 3 зависимых хозяйства становятся убыточными (6 -> 9)
    assert no_sub.scenario.summary.dependent_count == 0
    assert no_sub.scenario.summary.loss_count == 9

    # Масштабирование объёма сохраняет удельную рентабельность без субсидий
    vol_up = simulate(records_2022, ScenarioParams(volume_delta_pct=20.0))
    assert vol_up.scenario.summary.profitability_no_sub_pct == pytest.approx(
        vol_up.base.summary.profitability_no_sub_pct, rel=1e-6
    )


def test_optimization_all_three_strategies_on_2022(records_2022: list[FarmFinancialRecord]) -> None:
    budget = sum(r.subsidy_k for r in records_2022)

    # Стратегия A: максимум хозяйств в безубыточность (без и с распределением остатка)
    opt_be = optimize_subsidies(records_2022, STRAT_MAX_BREAKEVEN, budget, distribute_remainder=False)
    assert opt_be.solver_success
    assert opt_be.opt_summary.loss_count == 0
    assert opt_be.allocated_budget_k == pytest.approx(opt_be.fact_summary.total_deficit_k, rel=1e-3)

    opt_be_rem = optimize_subsidies(records_2022, STRAT_MAX_BREAKEVEN, budget, distribute_remainder=True)
    assert opt_be_rem.opt_summary.loss_count == 0
    assert opt_be_rem.allocated_budget_k == pytest.approx(budget, rel=1e-4)

    # Стратегия B: выравнивание минимальной рентабельности (LP + лимит с полировкой)
    opt_lp = optimize_subsidies(records_2022, STRAT_MAX_MIN_PROF, budget)
    assert opt_lp.solver_success
    assert opt_lp.opt_min_prof_pct is not None and opt_lp.fact_min_prof_pct is not None
    assert opt_lp.opt_min_prof_pct > opt_lp.fact_min_prof_pct
    assert opt_lp.allocated_budget_k <= budget + 1e-3

    cap = budget * 0.05
    opt_lp_cap = optimize_subsidies(records_2022, STRAT_MAX_MIN_PROF, budget, per_farm_cap_k=cap)
    assert opt_lp_cap.solver_success
    assert all(r.opt_subsidy_k <= cap + 1e-4 for r in opt_lp_cap.rows)

    # Стратегия C: пропорционально объёму реализации
    opt_prop = optimize_subsidies(records_2022, STRAT_PROPORTIONAL, budget, per_farm_cap_k=cap)
    assert opt_prop.allocated_budget_k == pytest.approx(budget, rel=1e-4)
    assert all(r.opt_subsidy_k <= cap + 1e-4 for r in opt_prop.rows)


def test_optimization_edge_cases(records_2022: list[FarmFinancialRecord]) -> None:
    # Нулевой бюджет
    zero_opt = optimize_subsidies(records_2022, STRAT_MAX_BREAKEVEN, 0.0)
    assert zero_opt.solver_success and zero_opt.allocated_budget_k == 0.0

    # Ограниченный бюджет (10 000 тыс. руб.) покрывает подмножество наименьших дефицитов
    tight = optimize_subsidies(records_2022, STRAT_MAX_BREAKEVEN, 10_000.0)
    assert tight.solver_success
    assert tight.allocated_budget_k <= 10_000.0 + 1e-4
    assert tight.opt_summary.loss_count < 9

    # Невалидные входы
    with pytest.raises(ValueError):
        optimize_subsidies([], STRAT_MAX_BREAKEVEN, 1000.0)
    with pytest.raises(ValueError):
        optimize_subsidies(records_2022, STRAT_MAX_BREAKEVEN, -10.0)

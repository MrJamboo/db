"""REST API маршруты FastAPI для веб-приложения молочного скотоводства."""

from __future__ import annotations

import dataclasses
import math
import tempfile
import urllib.parse
from pathlib import Path
from typing import Any

import numpy as np
from fastapi import APIRouter, File, Form, HTTPException, Response, UploadFile
from pydantic import ValidationError
from scipy import stats
from scipy.stats import t as student_t

from app.config import (
    COLUMN_DISPLAY_NAMES,
    CORRELATION_REGRESS_COLUMNS,
    DB_PATH,
    GROUP_MODULE_ROWS_1,
    GROUP_MODULE_ROWS_2,
    GROUP_MODULE_TITLES,
    IMPORT_EXAMPLE_ROWS,
    PARENT_TABLE_MAP,
    TABLE_NAME_TO_DISPLAY,
    TYPE_CORRELATION_REGRESS,
    VALUES_CB,
    VALUES_CB_CALCULATE,
    YEARLY_TABLES,
    get_column_display_name,
    get_mistral_api_key,
    is_read_only_mode,
)
from app.database import Database, DatabaseError
from app.services.ai_service import AIService
from app.services.analytics import AnalyticsService
from app.services.excel_io import (
    ExcelIOError,
    create_import_template,
    export_table_to_excel,
    import_cow_milk_from_excel,
)
from app.services.regression import (
    fit_multiple_regression,
    fit_pair_regression,
    format_multiple_report,
    format_pair_report,
    predict_multiple,
    predict_pair,
)
from app.services.simulation import (
    PRESETS,
    SCOPE_ALL,
    SCOPE_FARM,
    SCOPE_LEVELS,
    SCOPE_RAION,
    SCOPE_ZONE,
    STATUS_NO_DATA,
    STRATEGY_LABELS,
    AnalysisResult,
    FarmMetrics,
    OptimizationResult,
    ScenarioParams,
    ScenarioResult,
    _safe_ratio,
    aggregate_metrics,
    analyze,
    filter_records,
    get_scope_values,
    load_records,
    optimize_subsidies,
    simulate,
)
from app.web.schemas import (
    AIReportRequest,
    CorrelationAnalyzeRequest,
    CorrelationPredictRequest,
    CowMilkCreate,
    CowUpdate,
    DashboardDataRequest,
    DeleteRecordRequest,
    ExcelExportRequest,
    GroupingRequest,
    MilkUpdate,
    OrganizationCreate,
    OrganizationUpdate,
    RaionCreate,
    RaionUpdate,
    ReportQueryRequest,
    SimulationAnalyzeRequest,
    SimulationOptimizeRequest,
    SimulationWhatIfRequest,
    SubjectCreate,
    SubjectUpdate,
    ZonaCreate,
    ZonaUpdate,
)

router = APIRouter(prefix="/api")

DASHBOARD_CHART_TYPES: tuple[str, ...] = ("Столбчатая", "Линейная", "Точечная", "Круговая")

RELATED_METRICS: dict[str, str] = {
    "Производственная себестоимость 1 ц молока (руб.)": "Средняя цена реализации 1 ц молока (руб.)",
    "Средняя цена реализации 1 ц молока (руб.)": "Производственная себестоимость 1 ц молока (руб.)",
    "Удельный вес группы по поголовью молочного стада (%)": "Удельный вес группы по производству молока (%)",
    "Удельный вес группы по производству молока (%)": "Удельный вес группы по поголовью молочного стада (%)",
    "Среднегодовой удой на 1 корову (кг/гол.)": "Средние затраты на одну корову в год (тыс. руб.)",
    "Средние затраты на одну корову в год (тыс. руб.)": "Среднегодовой удой на 1 корову (кг/гол.)",
    "Валовая рентабельность реализованного молока (%)": "Производственная себестоимость 1 ц молока (руб.)",
    "Получено прибыли от реализации 1 ц молока (руб.)": "Производственная себестоимость 1 ц молока (руб.)",
    "Уровень товарности (%)": "Производство молока в среднем на 1 хозяйство (ц)",
    "Поголовье коров в среднем на 1 хозяйство (гол.)": "Производство молока в среднем на 1 хозяйство (ц)",
    "Удельный вес группы по сумме полученной государственной поддержки (%)": (
        "Удельный вес группы по производству молока (%)"
    ),
}

REPORT_QUERIES_META: tuple[dict[str, Any], ...] = (
    {
        "id": 1,
        "title": "Количество сельскохозяйственных организаций региона, имеющих среднегодовой удой >/< n уровня",
        "label1": "Среднегодовой удой",
        "label2": "Уровень среднегодового удоя",
        "allow_mean": True,
        "is_profitability_mode": False,
        "parse_as_int": False,
    },
    {
        "id": 2,
        "title": (
            "Количество сельскохозяйственных организаций региона, в которых поголовье молочного стада >/< n гол. "
            "на 100 га сельскохозяйственных угодий"
        ),
        "label1": "Поголовье молочного стада",
        "label2": "Количество голов",
        "allow_mean": False,
        "is_profitability_mode": False,
        "parse_as_int": True,
    },
    {
        "id": 3,
        "title": "Значение производственной себестоимости 1 ц молока при среднегодовых удоях >/< n кг/гол.",
        "label1": "Среднегодовой удой",
        "label2": "Уровень среднегодового удоя",
        "allow_mean": False,
        "is_profitability_mode": False,
        "parse_as_int": False,
    },
    {
        "id": 4,
        "title": "Значение среднегодового удоя в хозяйствах с поголовьем >/< n гол. на 100 га сельскохозяйственных угодий",
        "label1": "Поголовье молочного стада",
        "label2": "Количество голов",
        "allow_mean": False,
        "is_profitability_mode": False,
        "parse_as_int": True,
    },
    {
        "id": 5,
        "title": "Доля прибыльных/убыточных сельскохозяйственных организаций в регионе, производящих молоко",
        "label1": "Сельскохозяйственные организации",
        "label2": "Год",
        "allow_mean": False,
        "is_profitability_mode": True,
        "parse_as_int": False,
    },
)

REPORT_QUERY_TITLES: dict[int, str] = {item["id"]: item["title"] for item in REPORT_QUERIES_META}


def _get_chart_recommendation(metric: str) -> tuple[str | None, str | None]:
    """Подбирает рекомендуемый тип диаграммы для выбранного показателя дашборда."""
    lower = metric.lower()
    if "удельный" in lower or "доля" in lower:
        return "Круговая", "Для отображения удельных весов и процентных долей рекомендуется круговая диаграмма."
    if any(k in lower for k in ("среднее", "в среднем", "на 1 хозяйство", "средняя")):
        return "Столбчатая", "Для сравнения средних значений между группами удобнее всего столбчатая диаграмма."
    if any(k in lower for k in ("рентабельность", "прибыль", "себестоимость", "затраты")):
        return "Точечная", "Для выявления взаимосвязи между показателями рекомендуется точечная диаграмма."
    if "количество хозяйств" in lower:
        return "Столбчатая", "Для сравнения количества хозяйств по группам удобна столбчатая диаграмма."
    if any(k in lower for k in ("поголовье", "производство молока", "удой", "приплод")):
        return "Столбчатая", "Для наглядного сравнения объёмных показателей между группами рекомендуется столбчатая диаграмма."
    if "товарность" in lower:
        return "Линейная", "Для анализа динамики уровня товарности рекомендуется линейная диаграмма (при наличии данных по годам)."
    if "государственной поддержки" in lower:
        return "Столбчатая", "Для сравнения объёмов государственной поддержки по группам удобна столбчатая диаграмма."
    if "группировочного признака" in lower:
        return "Столбчатая", "Для отображения распределения группировочного признака рекомендуется столбчатая диаграмма."
    return None, None


def _sanitize_json(obj: Any) -> Any:
    """Рекурсивно преобразует NaN/Inf, типы numpy и dataclass-объекты в JSON-совместимые структуры."""
    if obj is None:
        return None
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return {
            f.name: _sanitize_json(getattr(obj, f.name))
            for f in dataclasses.fields(obj)
        }
    if isinstance(obj, np.ndarray):
        return _sanitize_json(obj.tolist())
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        val = float(obj)
        return None if not math.isfinite(val) else val
    if isinstance(obj, np.generic):
        return _sanitize_json(obj.item())
    if isinstance(obj, float):
        return None if (math.isnan(obj) or math.isinf(obj)) else obj
    if isinstance(obj, dict):
        return {str(k): _sanitize_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [_sanitize_json(v) for v in obj]
    if isinstance(obj, Path):
        return str(obj)
    return obj


def _resolve_year_param(db: Database, raw_year: str | int | None, default_to_latest: bool = True) -> int:
    """Разрешает год запроса: по умолчанию последний доступный, либо 2022 при некорректном значении."""
    avail = sorted(int(y) for y in db.get_available_years())
    fallback = (2022 if 2022 in avail else (avail[-1] if avail else 2022))

    if raw_year is None or str(raw_year).strip() == "":
        return avail[-1] if (default_to_latest and avail) else fallback

    try:
        parsed = int(str(raw_year).strip())
    except ValueError:
        return fallback

    if avail and parsed not in avail:
        return fallback
    return parsed


def _pct_delta(curr: float | None, prev: float | None) -> float | None:
    """Вычисляет относительное изменение в % от предыдущего периода."""
    if curr is None or prev is None or prev == 0.0:
        return None
    if not (math.isfinite(curr) and math.isfinite(prev)):
        return None
    return ((curr - prev) / abs(prev)) * 100.0


def _compute_year_kpis(db: Database, year: int) -> tuple[dict[str, Any], AnalysisResult]:
    """Вычисляет агрегированные KPI и полный AnalysisResult для указанного года."""
    records = load_records(db, year)
    analysis = analyze(records)
    summary = analysis.summary

    total_herd = sum(fm.record.herd_count for fm in analysis.farms)
    total_produced_cwt = sum(fm.record.produced_cwt for fm in analysis.farms)
    avg_yield_kg = _safe_ratio(total_produced_cwt, total_herd, 100.0)
    marketability_pct = _safe_ratio(summary.total_sold_cwt, total_produced_cwt, 100.0)

    kpis: dict[str, Any] = {
        "year": year,
        "org_count": db.get_organization_count(year),
        "farm_count": summary.farm_count,
        "active_count": summary.active_count,
        "inactive_count": summary.inactive_count,
        "total_herd": total_herd,
        "total_produced_cwt": total_produced_cwt,
        "total_sold_cwt": summary.total_sold_cwt,
        "total_revenue_k": summary.total_revenue_k,
        "total_cost_k": summary.total_cost_k,
        "total_subsidy_k": summary.total_subsidy_k,
        "profit_no_sub_k": summary.profit_no_sub_k,
        "profit_with_sub_k": summary.profit_with_sub_k,
        "avg_yield_kg": avg_yield_kg,
        "profitability_no_sub_pct": summary.profitability_no_sub_pct,
        "profitability_with_sub_pct": summary.profitability_with_sub_pct,
        "avg_price_per_cwt": summary.avg_price_per_cwt,
        "marketability_pct": marketability_pct,
    }
    return kpis, analysis


def _serialize_farm_metrics(fm: FarmMetrics) -> dict[str, Any]:
    """Разворачивает FarmMetrics и вложенный FarmFinancialRecord в плоский словарь."""
    rec = fm.record
    return {
        "org_id": rec.org_id,
        "year": rec.year,
        "org_name": rec.org_name,
        "raion_name": rec.raion_name,
        "zona_name": rec.zona_name,
        "area_ha": rec.area_ha,
        "herd_count": rec.herd_count,
        "produced_cwt": rec.produced_cwt,
        "sold_cwt": rec.sold_cwt,
        "full_cost_k": rec.full_cost_k,
        "revenue_k": rec.revenue_k,
        "subsidy_k": rec.subsidy_k,
        "profit_no_sub_k": fm.profit_no_sub_k,
        "profit_with_sub_k": fm.profit_with_sub_k,
        "profitability_no_sub_pct": fm.profitability_no_sub_pct,
        "profitability_with_sub_pct": fm.profitability_with_sub_pct,
        "cost_recovery_no_sub": fm.cost_recovery_no_sub,
        "cost_recovery_with_sub": fm.cost_recovery_with_sub,
        "avg_price_per_cwt": fm.avg_price_per_cwt,
        "full_cost_per_cwt": fm.full_cost_per_cwt,
        "breakeven_price_no_sub": fm.breakeven_price_no_sub,
        "breakeven_price_with_sub": fm.breakeven_price_with_sub,
        "safety_margin_no_sub_pct": fm.safety_margin_no_sub_pct,
        "safety_margin_with_sub_pct": fm.safety_margin_with_sub_pct,
        "subsidy_per_cwt": fm.subsidy_per_cwt,
        "subsidy_share_pct": fm.subsidy_share_pct,
        "status": fm.status,
    }


def _serialize_analysis_result(res: AnalysisResult) -> dict[str, Any]:
    return {
        "farms": [_serialize_farm_metrics(fm) for fm in res.farms],
        "summary": res.summary,
        "warnings": res.warnings,
    }


def _serialize_scenario_result(res: ScenarioResult) -> dict[str, Any]:
    return {
        "params": res.params,
        "base": _serialize_analysis_result(res.base),
        "scenario": _serialize_analysis_result(res.scenario),
        "comparisons": [
            {
                "base": _serialize_farm_metrics(cmp.base),
                "scenario": _serialize_farm_metrics(cmp.scenario),
                "delta_profit_with_sub_k": cmp.delta_profit_with_sub_k,
                "delta_prof_with_sub_pct": cmp.delta_prof_with_sub_pct,
            }
            for cmp in res.comparisons
        ],
        "warnings": res.warnings,
    }


def _serialize_optimization_result(res: OptimizationResult) -> dict[str, Any]:
    return {
        "strategy": res.strategy,
        "requested_budget_k": res.requested_budget_k,
        "allocated_budget_k": res.allocated_budget_k,
        "unspent_budget_k": res.unspent_budget_k,
        "per_farm_cap_k": res.per_farm_cap_k,
        "rows": [
            {
                "org_id": row.record.org_id,
                "year": row.record.year,
                "org_name": row.record.org_name,
                "raion_name": row.record.raion_name,
                "zona_name": row.record.zona_name,
                "area_ha": row.record.area_ha,
                "herd_count": row.record.herd_count,
                "produced_cwt": row.record.produced_cwt,
                "sold_cwt": row.record.sold_cwt,
                "full_cost_k": row.record.full_cost_k,
                "revenue_k": row.record.revenue_k,
                "subsidy_k": row.record.subsidy_k,
                "fact_subsidy_k": row.fact_subsidy_k,
                "opt_subsidy_k": row.opt_subsidy_k,
                "delta_subsidy_k": row.delta_subsidy_k,
                "fact_profit_k": row.fact_profit_k,
                "opt_profit_k": row.opt_profit_k,
                "fact_prof_pct": row.fact_prof_pct,
                "opt_prof_pct": row.opt_prof_pct,
                "fact_status": row.fact_status,
                "opt_status": row.opt_status,
            }
            for row in res.rows
        ],
        "fact_summary": res.fact_summary,
        "opt_summary": res.opt_summary,
        "fact_min_prof_pct": res.fact_min_prof_pct,
        "opt_min_prof_pct": res.opt_min_prof_pct,
        "status_message": res.status_message,
        "warnings": res.warnings,
        "solver_success": res.solver_success,
    }


def _build_content_disposition(filename: str) -> str:
    """Формирует заголовок Content-Disposition по RFC 5987 с ASCII fallback."""
    clean_name = filename.strip() or "export.xlsx"
    if not clean_name.lower().endswith(".xlsx"):
        clean_name = f"{clean_name}.xlsx"
    ascii_chars = [ch if (ch.isascii() and ch not in '"\\/;') else "_" for ch in clean_name]
    ascii_fallback = "".join(ascii_chars).strip("_") or "export.xlsx"
    if not ascii_fallback.lower().endswith(".xlsx"):
        ascii_fallback = f"{ascii_fallback}.xlsx"
    quoted = urllib.parse.quote(clean_name, safe="")
    return f"attachment; filename=\"{ascii_fallback}\"; filename*=UTF-8''{quoted}"


def _require_writable() -> None:
    """Блокирует операции изменения БД при активном режиме DEMO_READ_ONLY."""
    if is_read_only_mode():
        raise HTTPException(
            status_code=403,
            detail="Демо-режим: редактирование базы данных отключено.",
        )


# -------------------- 1. Метаданные --------------------


@router.get("/meta")
def get_meta() -> dict[str, Any]:
    """Возвращает справочники, структуру таблиц, список лет и конфигурацию модулей."""
    try:
        with Database(DB_PATH) as db:
            years = db.get_available_years()
            tables: list[dict[str, Any]] = []
            for display in VALUES_CB:
                name = db.resolve_table_name(display)
                columns = db.get_table_columns(name)
                tables.append(
                    {
                        "name": name,
                        "display": display,
                        "yearly": name in YEARLY_TABLES,
                        "editable": True,
                        "parent": PARENT_TABLE_MAP.get(name),
                        "columns": columns,
                        "column_labels": {col: get_column_display_name(col) for col in columns},
                    }
                )

        return _sanitize_json(
            {
                "years": years,
                "tables": tables,
                "calculated_metrics": list(VALUES_CB_CALCULATE),
                "column_display_names": dict(COLUMN_DISPLAY_NAMES),
                "group_titles": list(GROUP_MODULE_TITLES),
                "group_rows": {
                    "0": list(GROUP_MODULE_ROWS_1),
                    "1": list(GROUP_MODULE_ROWS_2),
                },
                "dashboard_chart_types": list(DASHBOARD_CHART_TYPES),
                "report_queries": list(REPORT_QUERIES_META),
                "correlation_indicators": list(CORRELATION_REGRESS_COLUMNS),
                "regression_models": list(TYPE_CORRELATION_REGRESS),
                "simulation_scope_levels": list(SCOPE_LEVELS),
                "simulation_presets": {
                    name: dataclasses.asdict(params) for name, params in PRESETS.items()
                },
                "simulation_strategies": [
                    {"key": key, "label": label} for key, label in STRATEGY_LABELS.items()
                ],
                "import_example_rows": [
                    {"key": key, "description": desc, "example": example}
                    for key, desc, example in IMPORT_EXAMPLE_ROWS
                ],
                "ai_configured": bool(get_mistral_api_key()),
                "read_only": is_read_only_mode(),
            }
        )
    except (DatabaseError, ValueError, ExcelIOError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# -------------------- 2. Обзор (Executive Overview) --------------------


@router.get("/overview")
def get_overview(year: str | None = None) -> dict[str, Any]:
    """Возвращает сводные KPI, тренды по годам, разбивку по зонам и рейтинг хозяйств."""
    try:
        with Database(DB_PATH) as db:
            avail_years = sorted(int(y) for y in db.get_available_years())
            target_year = _resolve_year_param(db, year, default_to_latest=True)

            all_year_kpis: dict[int, dict[str, Any]] = {}
            target_analysis: AnalysisResult | None = None
            for y in avail_years:
                y_kpis, y_analysis = _compute_year_kpis(db, y)
                all_year_kpis[y] = y_kpis
                if y == target_year:
                    target_analysis = y_analysis

            if target_year not in all_year_kpis or target_analysis is None:
                curr_kpis, target_analysis = _compute_year_kpis(db, target_year)
            else:
                curr_kpis = all_year_kpis[target_year]

            prev_candidates = [y for y in avail_years if y < target_year]
            prev_year = prev_candidates[-1] if prev_candidates else None
            if prev_year is not None:
                prev_kpis = all_year_kpis[prev_year]
                deltas = {
                    "prev_year": prev_year,
                    "produced_pct": _pct_delta(
                        curr_kpis["total_produced_cwt"], prev_kpis["total_produced_cwt"]
                    ),
                    "yield_pct": _pct_delta(
                        curr_kpis["avg_yield_kg"], prev_kpis["avg_yield_kg"]
                    ),
                    "profit_with_sub_pct": _pct_delta(
                        curr_kpis["profit_with_sub_k"], prev_kpis["profit_with_sub_k"]
                    ),
                    "profit_no_sub_pct": _pct_delta(
                        curr_kpis["profit_no_sub_k"], prev_kpis["profit_no_sub_k"]
                    ),
                    "profit_comparable_basis": (
                        "with_sub"
                        if (curr_kpis["total_subsidy_k"] > 0 and prev_kpis["total_subsidy_k"] > 0)
                        else "no_sub"
                    ),
                    "herd_pct": _pct_delta(
                        curr_kpis["total_herd"], prev_kpis["total_herd"]
                    ),
                    "prev_farm_count": prev_kpis["farm_count"],
                    "farm_count_diff": curr_kpis["farm_count"] - prev_kpis["farm_count"],
                }
            else:
                deltas = {
                    "prev_year": None,
                    "produced_pct": None,
                    "yield_pct": None,
                    "profit_with_sub_pct": None,
                    "profit_no_sub_pct": None,
                    "profit_comparable_basis": "with_sub",
                    "herd_pct": None,
                    "prev_farm_count": None,
                    "farm_count_diff": None,
                }

            trends = [all_year_kpis[y] for y in avail_years]

            # Разбивка по природно-экономическим зонам
            by_zone: dict[str, list[FarmMetrics]] = {}
            for fm in target_analysis.farms:
                by_zone.setdefault(fm.record.zona_name, []).append(fm)

            zones: list[dict[str, Any]] = []
            for zona_name, z_farms in by_zone.items():
                zs = aggregate_metrics(z_farms)
                z_herd = sum(fm.record.herd_count for fm in z_farms)
                z_produced = sum(fm.record.produced_cwt for fm in z_farms)
                zones.append(
                    {
                        "zona_name": zona_name,
                        "farm_count": zs.farm_count,
                        "total_herd": z_herd,
                        "total_produced_cwt": z_produced,
                        "avg_yield_kg": _safe_ratio(z_produced, z_herd, 100.0),
                        "total_revenue_k": zs.total_revenue_k,
                        "total_subsidy_k": zs.total_subsidy_k,
                        "profit_no_sub_k": zs.profit_no_sub_k,
                        "profit_with_sub_k": zs.profit_with_sub_k,
                        "profitability_no_sub_pct": zs.profitability_no_sub_pct,
                        "profitability_with_sub_pct": zs.profitability_with_sub_pct,
                        "sustainable_count": zs.sustainable_count,
                        "dependent_count": zs.dependent_count,
                        "loss_count": zs.loss_count,
                    }
                )

            no_data_count = sum(1 for fm in target_analysis.farms if fm.status == STATUS_NO_DATA)
            status_distribution = {
                "sustainable": target_analysis.summary.sustainable_count,
                "dependent": target_analysis.summary.dependent_count,
                "loss": target_analysis.summary.loss_count,
                "no_data": no_data_count,
            }

            farms_with_herd = [
                fm for fm in target_analysis.farms if fm.record.herd_count > 0.0
            ]
            farms_with_herd.sort(
                key=lambda fm: (fm.record.produced_cwt / fm.record.herd_count) * 100.0,
                reverse=True,
            )
            top_farms_by_yield = [
                {
                    "org_id": fm.record.org_id,
                    "org_name": fm.record.org_name,
                    "raion_name": fm.record.raion_name,
                    "zona_name": fm.record.zona_name,
                    "herd_count": fm.record.herd_count,
                    "produced_cwt": fm.record.produced_cwt,
                    "avg_yield_kg": round(
                        (fm.record.produced_cwt / fm.record.herd_count) * 100.0, 2
                    ),
                    "revenue_k": fm.record.revenue_k,
                    "subsidy_k": fm.record.subsidy_k,
                    "profit_with_sub_k": fm.profit_with_sub_k,
                    "profitability_with_sub_pct": fm.profitability_with_sub_pct,
                    "status": fm.status,
                }
                for fm in farms_with_herd[:8]
            ]

            return _sanitize_json(
                {
                    **curr_kpis,
                    "total_org_count": db.get_organization_count(target_year),
                    "deltas": deltas,
                    "trends": trends,
                    "zones": zones,
                    "status_distribution": status_distribution,
                    "top_farms_by_yield": top_farms_by_yield,
                    "warnings": target_analysis.warnings,
                }
            )
    except (DatabaseError, ValueError, ExcelIOError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/farms/{org_name:path}/profile")
def get_farm_profile(org_name: str) -> dict[str, Any]:
    """Возвращает многолетний профиль хозяйства в сравнении со средними по краю и зоне."""
    try:
        with Database(DB_PATH) as db:
            avail_years = sorted(int(y) for y in db.get_available_years())
            org_by_year: dict[int, dict[str, Any]] = {}
            raion_name: str | None = None
            zona_name: str | None = None

            for y in avail_years:
                db.cursor.execute(
                    """
                    SELECT o.id, o.ploshad_selskoxozyastvennih_ugodiy, r.nazvanie, z.nazvanie
                    FROM organization o
                    JOIN raion r ON r.id = o.id_raion
                    JOIN zona z ON z.id = r.id_zona
                    WHERE o.nazvanie = ? AND o.god = ?
                    LIMIT 1
                    """,
                    (org_name, y),
                )
                row = db.cursor.fetchone()
                if row is not None:
                    org_by_year[y] = {
                        "org_id": int(row[0]),
                        "area_ha": None if row[1] is None else float(row[1]),
                        "raion_name": str(row[2]),
                        "zona_name": str(row[3]),
                    }
                    raion_name = str(row[2])
                    zona_name = str(row[3])

            if not org_by_year:
                raise HTTPException(
                    status_code=404,
                    detail=f"Организация «{org_name}» не найдена",
                )

            years_payload: list[dict[str, Any]] = []
            for y in avail_years:
                records = load_records(db, y)
                analysis = analyze(records)

                reg_herd = sum(fm.record.herd_count for fm in analysis.farms)
                reg_produced = sum(fm.record.produced_cwt for fm in analysis.farms)
                region_avg_yield_kg = _safe_ratio(reg_produced, reg_herd, 100.0)
                region_avg_prof_no_sub_pct = analysis.summary.profitability_no_sub_pct

                org_info = org_by_year.get(y)
                target_zona = org_info["zona_name"] if org_info is not None else zona_name
                z_farms = [fm for fm in analysis.farms if fm.record.zona_name == target_zona]
                zs = aggregate_metrics(z_farms)
                z_herd = sum(fm.record.herd_count for fm in z_farms)
                z_produced = sum(fm.record.produced_cwt for fm in z_farms)
                zone_avg_yield_kg = _safe_ratio(z_produced, z_herd, 100.0)
                zone_avg_prof_no_sub_pct = zs.profitability_no_sub_pct

                fm_match: FarmMetrics | None = None
                if org_info is not None:
                    target_org_id = org_info["org_id"]
                    fm_match = next(
                        (fm for fm in analysis.farms if fm.record.org_id == target_org_id),
                        None,
                    )

                if fm_match is not None:
                    rec = fm_match.record
                    db.cursor.execute(
                        """
                        SELECT zatrati_na_molochnoe_stado
                        FROM cow
                        WHERE id_organization = ? AND god = ?
                        LIMIT 1
                        """,
                        (rec.org_id, y),
                    )
                    cow_row = db.cursor.fetchone()
                    cow_cost_k = (
                        float(cow_row[0])
                        if (cow_row is not None and cow_row[0] is not None)
                        else None
                    )

                    db.cursor.execute(
                        """
                        SELECT proizvodstvennaya_sebestoimost_moloka
                        FROM milk
                        WHERE id_organization = ? AND god = ?
                        LIMIT 1
                        """,
                        (rec.org_id, y),
                    )
                    milk_row = db.cursor.fetchone()
                    milk_prod_cost_k = (
                        float(milk_row[0])
                        if (milk_row is not None and milk_row[0] is not None)
                        else None
                    )

                    years_payload.append(
                        {
                            "year": y,
                            "has_data": True,
                            "area_ha": rec.area_ha,
                            "herd_count": rec.herd_count,
                            "produced_cwt": rec.produced_cwt,
                            "sold_cwt": rec.sold_cwt,
                            "yield_kg": _safe_ratio(rec.produced_cwt, rec.herd_count, 100.0),
                            "cost_per_cow_k": (
                                _safe_ratio(cow_cost_k, rec.herd_count, 1.0)
                                if cow_cost_k is not None
                                else None
                            ),
                            "prod_cost_per_cwt": (
                                _safe_ratio(milk_prod_cost_k, rec.produced_cwt, 1000.0)
                                if milk_prod_cost_k is not None
                                else None
                            ),
                            "avg_sale_price_per_cwt": fm_match.avg_price_per_cwt,
                            "revenue_k": rec.revenue_k,
                            "subsidy_k": rec.subsidy_k,
                            "profit_no_sub_k": fm_match.profit_no_sub_k,
                            "profit_with_sub_k": fm_match.profit_with_sub_k,
                            "profitability_no_sub_pct": fm_match.profitability_no_sub_pct,
                            "profitability_with_sub_pct": fm_match.profitability_with_sub_pct,
                            "status": fm_match.status,
                            "region_avg_yield_kg": region_avg_yield_kg,
                            "region_avg_prof_no_sub_pct": region_avg_prof_no_sub_pct,
                            "zone_avg_yield_kg": zone_avg_yield_kg,
                            "zone_avg_prof_no_sub_pct": zone_avg_prof_no_sub_pct,
                        }
                    )
                else:
                    years_payload.append(
                        {
                            "year": y,
                            "has_data": False,
                            "area_ha": org_info["area_ha"] if org_info is not None else None,
                            "herd_count": None,
                            "produced_cwt": None,
                            "sold_cwt": None,
                            "yield_kg": None,
                            "cost_per_cow_k": None,
                            "prod_cost_per_cwt": None,
                            "avg_sale_price_per_cwt": None,
                            "revenue_k": None,
                            "subsidy_k": None,
                            "profit_no_sub_k": None,
                            "profit_with_sub_k": None,
                            "profitability_no_sub_pct": None,
                            "profitability_with_sub_pct": None,
                            "status": "Нет отчётности",
                            "region_avg_yield_kg": region_avg_yield_kg,
                            "region_avg_prof_no_sub_pct": region_avg_prof_no_sub_pct,
                            "zone_avg_yield_kg": zone_avg_yield_kg,
                            "zone_avg_prof_no_sub_pct": zone_avg_prof_no_sub_pct,
                        }
                    )

            return _sanitize_json(
                {
                    "org_name": org_name,
                    "raion_name": raion_name,
                    "zona_name": zona_name,
                    "years": years_payload,
                }
            )
    except HTTPException:
        raise
    except (DatabaseError, ValueError, ExcelIOError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# -------------------- 3. Таблицы и CRUD --------------------


@router.get("/tables/{table_name:path}")
def get_table_data(
    table_name: str,
    year: int | None = None,
    columns: str | None = None,
) -> dict[str, Any]:
    """Возвращает строки таблицы БД или расчётного показателя с метаданными и аномалиями."""
    try:
        with Database(DB_PATH) as db:
            if table_name in VALUES_CB_CALCULATE:
                avail = db.get_available_years()
                year_val = year if year is not None else (int(avail[0]) if avail else 2022)
                analytics = AnalyticsService(db)
                cols, rows = analytics.calculate_metric(
                    table_name, year=year_val, resolve_org_name=True
                )
                return _sanitize_json(
                    {
                        "name": table_name,
                        "display": table_name,
                        "kind": "metric",
                        "year": year_val,
                        "editable": False,
                        "columns": cols,
                        "column_labels": {c: get_column_display_name(c) for c in cols},
                        "rows": [list(r) for r in rows],
                        "anomaly": None,
                    }
                )

            sys_name = db.resolve_table_name(table_name)
            display = TABLE_NAME_TO_DISPLAY.get(sys_name, sys_name)

            selected_cols: list[str] | None = None
            if columns is not None and columns.strip():
                raw_cols = [c.strip() for c in columns.split(",") if c.strip()]
                if sys_name in ("cow", "milk"):
                    selected_cols = [
                        "god",
                        *[c for c in raw_cols if c not in ("god", "id_organization")],
                        "id_organization",
                    ]
                else:
                    selected_cols = raw_cols
            elif sys_name in ("cow", "milk"):
                selected_cols = None

            year_val = year if (year is not None and sys_name in YEARLY_TABLES) else None
            cols, rows = db.fetch_table_rows(
                sys_name, columns=selected_cols, year=year_val, resolve_fk=True
            )

            anomaly_payload: dict[str, Any] | None = None
            if sys_name in ("cow", "milk", "organization") and year_val is not None:
                report = AnalyticsService(db).detect_table_anomalies(sys_name, year_val)
                if report is not None:
                    anomaly_payload = {
                        "method": report.method,
                        "count": len(report.items),
                        "items": [dataclasses.asdict(item) for item in report.items],
                        "message": report.format_message(),
                    }

            return _sanitize_json(
                {
                    "name": sys_name,
                    "display": display,
                    "kind": "table",
                    "year": year_val,
                    "editable": True,
                    "columns": cols,
                    "column_labels": {c: get_column_display_name(c) for c in cols},
                    "rows": rows,
                    "anomaly": anomaly_payload,
                }
            )
    except (DatabaseError, ValueError, ExcelIOError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/references/{table_name:path}")
def get_reference_names(table_name: str, year: int | None = None) -> dict[str, Any]:
    """Возвращает отсортированный список наименований справочной таблицы."""
    try:
        with Database(DB_PATH) as db:
            sys_name = db.resolve_table_name(table_name)
            names = db.get_names(sys_name, year=year, order_by_name=True)
            return {"names": names}
    except (DatabaseError, ValueError, ExcelIOError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/tables/{table_name:path}")
def create_table_record(table_name: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Добавляет новую запись в указанную таблицу (или атомарно в cow + milk)."""
    _require_writable()
    try:
        target = table_name.strip()
        with Database(DB_PATH) as db:
            if target != "cow_milk":
                target = db.resolve_table_name(target)

            if target == "subject":
                body = SubjectCreate.model_validate(payload)
                db.insert_subject(body.name)
            elif target == "zona":
                body = ZonaCreate.model_validate(payload)
                db.insert_zona(body.name, body.subject_name)
            elif target == "raion":
                body = RaionCreate.model_validate(payload)
                db.insert_raion(body.name, body.zona_name)
            elif target == "organization":
                body = OrganizationCreate.model_validate(payload)
                db.insert_organization(body.year, body.name, body.area, body.raion_name)
            elif target == "cow_milk":
                body = CowMilkCreate.model_validate(payload)
                db.insert_cow_and_milk(body.year, body.org_name, body.cow_values, body.milk_values)
            else:
                raise DatabaseError(f"Добавление для таблицы '{table_name}' не поддерживается")

            return {"ok": True, "years": db.get_available_years()}
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except (DatabaseError, ValueError, ExcelIOError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.put("/tables/{table_name:path}")
def update_table_record(table_name: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Обновляет существующую запись в указанной таблице."""
    _require_writable()
    try:
        with Database(DB_PATH) as db:
            target = db.resolve_table_name(table_name.strip())

            if target == "subject":
                body = SubjectUpdate.model_validate(payload)
                db.update_subject(body.record_id, body.name)
            elif target == "zona":
                body = ZonaUpdate.model_validate(payload)
                db.update_zona(body.record_id, body.name, body.subject_name)
            elif target == "raion":
                body = RaionUpdate.model_validate(payload)
                db.update_raion(body.record_id, body.name, body.zona_name)
            elif target == "organization":
                body = OrganizationUpdate.model_validate(payload)
                db.update_organization(
                    body.record_id, body.year, body.name, body.area, body.raion_name
                )
            elif target == "cow":
                body = CowUpdate.model_validate(payload)
                db.update_cow(
                    body.old_year, body.old_org_name, body.new_year, body.new_org_name, body.cow_values
                )
            elif target == "milk":
                body = MilkUpdate.model_validate(payload)
                db.update_milk(
                    body.old_year, body.old_org_name, body.new_year, body.new_org_name, body.milk_values
                )
            else:
                raise DatabaseError(f"Обновление для таблицы '{table_name}' не поддерживается")

            return {"ok": True, "years": db.get_available_years()}
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except (DatabaseError, ValueError, ExcelIOError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/tables/{table_name:path}")
def delete_table_record(table_name: str, payload: DeleteRecordRequest) -> dict[str, Any]:
    """Удаляет запись из указанной таблицы с проверкой ссылочной целостности."""
    _require_writable()
    try:
        with Database(DB_PATH) as db:
            db.delete_record(table_name, payload.row_values)
            return {"ok": True, "years": db.get_available_years()}
    except (DatabaseError, ValueError, ExcelIOError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# -------------------- 4. Excel импорт и экспорт --------------------


@router.post("/excel/export")
def export_excel(payload: ExcelExportRequest) -> Response:
    """Экспортирует таблицу в файл .xlsx и возвращает бинарный поток."""
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = Path(tmpdir) / "export.xlsx"
            export_table_to_excel(out_path, payload.header_lines, payload.columns, payload.rows)
            content = out_path.read_bytes()
        headers = {"Content-Disposition": _build_content_disposition(payload.filename)}
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers=headers,
        )
    except (DatabaseError, ValueError, ExcelIOError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/excel/template")
def download_excel_template() -> Response:
    """Генерирует и отдаёт шаблон .xlsx для импорта данных по коровам и молоку."""
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            tpl_path = Path(tmpdir) / "template.xlsx"
            create_import_template(tpl_path)
            content = tpl_path.read_bytes()
        headers = {"Content-Disposition": _build_content_disposition("Шаблон_импорта.xlsx")}
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers=headers,
        )
    except (DatabaseError, ValueError, ExcelIOError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/excel/import")
def import_excel(
    file: UploadFile = File(...),
    year: str = Form(...),
) -> dict[str, Any]:
    """Импортирует данные по коровам и молоку из загруженного .xlsx файла."""
    _require_writable()
    try:
        raw_bytes = file.file.read()
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir) / (file.filename or "import.xlsx")
            tmp_path.write_bytes(raw_bytes)
            with Database(DB_PATH) as db:
                summary = import_cow_milk_from_excel(db, tmp_path, year)
                years = db.get_available_years()
        return _sanitize_json(
            {
                "inserted": summary.inserted,
                "skipped": summary.skipped,
                "errors": summary.errors,
                "years": years,
            }
        )
    except (DatabaseError, ValueError, ExcelIOError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# -------------------- 5. Отчёты, группировки и дашборд --------------------


@router.post("/reports/query")
def run_report_query(payload: ReportQueryRequest) -> dict[str, Any]:
    """Выполняет один из 5 готовых аналитических запросов."""
    try:
        op_symbol = payload.op_symbol.strip()
        if payload.query_id == 5:
            lower = op_symbol.lower()
            if lower == "рентабельные":
                op_symbol = "рентабельных"
            elif lower == "нерентабельные":
                op_symbol = "нерентабельных"
            else:
                op_symbol = lower

        threshold: float | str | None = payload.threshold
        if isinstance(threshold, str) and threshold != "Среднее значение":
            cleaned = threshold.strip().replace(",", ".")
            threshold = cleaned

        with Database(DB_PATH) as db:
            analytics = AnalyticsService(db)
            result = analytics.run_report_query(
                payload.query_id, op_symbol, threshold, payload.year
            )

        return _sanitize_json(
            {
                "query_id": payload.query_id,
                "title": REPORT_QUERY_TITLES.get(payload.query_id, f"Запрос №{payload.query_id}"),
                "columns": result.columns,
                "column_labels": {c: get_column_display_name(c) for c in result.columns},
                "rows": result.rows,
                "summary_text": result.summary_text,
            }
        )
    except (DatabaseError, ValueError, ExcelIOError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/reports/sturges")
def get_sturges_groups(year: int = 2022) -> dict[str, Any]:
    """Вычисляет число организаций и оптимальное число групп по формуле Стерджеса."""
    try:
        with Database(DB_PATH) as db:
            analytics = AnalyticsService(db)
            org_count = db.get_organization_count(year)
            groups_count = analytics.compute_sturges_groups(year)
        return {"year": year, "org_count": org_count, "groups_count": groups_count}
    except (DatabaseError, ValueError, ExcelIOError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/reports/grouping")
def run_grouping(payload: GroupingRequest) -> dict[str, Any]:
    """Строит интервальную группировку хозяйств за указанный год."""
    try:
        if payload.group_type not in (0, 1):
            raise ValueError(f"Неизвестный тип группировки: {payload.group_type}")

        with Database(DB_PATH) as db:
            analytics = AnalyticsService(db)
            if payload.use_sturges:
                groups_count = analytics.compute_sturges_groups(payload.year)
            elif payload.groups_count is not None:
                groups_count = payload.groups_count
            else:
                raise ValueError("Укажите количество групп или включите формулу Стерджеса")

            interval = analytics.compute_grouping_interval(
                payload.group_type, groups_count, payload.year
            )
            headers, values = analytics.build_grouping(
                interval, groups_count, payload.group_type, payload.year
            )

        return _sanitize_json(
            {
                "title": GROUP_MODULE_TITLES[payload.group_type],
                "group_type": payload.group_type,
                "year": payload.year,
                "groups_count": groups_count,
                "interval": interval,
                "headers": headers,
                "rows": [list(row) for row in values],
            }
        )
    except (DatabaseError, ValueError, ExcelIOError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/reports/dashboard-data")
def get_dashboard_data(payload: DashboardDataRequest) -> dict[str, Any]:
    """Возвращает транспонированные данные группировок для конструктора дашборда и рекомендации."""
    try:
        with Database(DB_PATH) as db:
            analytics = AnalyticsService(db)
            metric_headers, data = analytics.build_dashboard_table(
                payload.table_title, payload.groups_count, payload.year
            )

        headers_list = list(metric_headers)
        categories = [row[0] for row in data]
        series_by_metric = {
            metric_name: [row[idx + 1] for row in data]
            for idx, metric_name in enumerate(headers_list)
        }

        by_metric_rec: dict[str, dict[str, Any]] = {}
        for m_name in headers_list:
            chart_type, chart_reason = _get_chart_recommendation(m_name)
            by_metric_rec[m_name] = {
                "chart_type": chart_type,
                "chart_reason": chart_reason,
                "related_metric": RELATED_METRICS.get(m_name),
            }

        target_metric = payload.metric if payload.metric in headers_list else (headers_list[0] if headers_list else "")
        target_rec = by_metric_rec.get(
            target_metric,
            {"chart_type": None, "chart_reason": None, "related_metric": None},
        )
        recommendations = {
            "metric": target_metric,
            "chart_type": target_rec["chart_type"],
            "chart_reason": target_rec["chart_reason"],
            "related_metric": target_rec["related_metric"],
            "by_metric": by_metric_rec,
        }

        return _sanitize_json(
            {
                "table_title": payload.table_title,
                "year": payload.year,
                "groups_count": payload.groups_count,
                "headers": headers_list,
                "categories": categories,
                "series_by_metric": series_by_metric,
                "rows": data,
                "recommendations": recommendations,
            }
        )
    except (DatabaseError, ValueError, ExcelIOError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# -------------------- 6. Корреляция и регрессия (stateless) --------------------


def _build_pair_curve_points(reg: dict[str, Any], model_type: str, num_points: int = 100) -> list[list[float]]:
    """Генерирует отсортированную по X гладкую кривую регрессии."""
    x_arr = np.asarray(reg["x"], dtype=float)
    if len(x_arr) == 0:
        return []
    x_min, x_max = float(np.min(x_arr)), float(np.max(x_arr))
    xs = np.linspace(x_min, x_max, num_points)
    if model_type == "Линейная":
        ys = reg["slope"] * xs + reg["intercept"]
    elif model_type == "Степенная":
        ys = reg["a"] * (xs ** reg["b"])
    elif model_type == "Полиномиальная":
        ys = reg["c"] * (xs ** 2) + reg["b"] * xs + reg["a"]
    elif model_type == "Экспоненциальная":
        ys = reg["a"] * np.exp(reg["b"] * xs)
    else:
        return []
    return [[float(xv), float(yv)] for xv, yv in zip(xs, ys)]


@router.post("/correlation/analyze")
def analyze_correlation(payload: CorrelationAnalyzeRequest) -> dict[str, Any]:
    """Выполняет парный или множественный корреляционно-регрессионный анализ (stateless)."""
    try:
        if not payload.x_names:
            raise ValueError("Выберите хотя бы один X-показатель")

        with Database(DB_PATH) as db:
            analytics = AnalyticsService(db)
            dataset = analytics.collect_correlation_data(
                payload.x_names, [payload.y_name], payload.year
            )

        if len(dataset.organizations) < 3:
            raise ValueError(
                f"Недостаточно данных для анализа (найдено {len(dataset.organizations)} организаций). "
                "Требуется минимум 3 организации с полными данными."
            )

        mode = "pair" if len(dataset.x_names) == 1 else "multiple"
        source_columns = ["Организация", *dataset.x_names, *dataset.y_names]
        source_rows = [
            [
                org,
                *[dataset.x_values_dict[x_n][idx] for x_n in dataset.x_names],
                *[dataset.y_values_dict[y_n][idx] for y_n in dataset.y_names],
            ]
            for idx, org in enumerate(dataset.organizations)
        ]

        factor_scatters: list[dict[str, Any]] = []
        if mode == "pair":
            x_name = dataset.x_names[0]
            reg = fit_pair_regression(
                x_name,
                payload.y_name,
                dataset.x_values_dict[x_name],
                dataset.y_values_dict[payload.y_name],
                payload.model_type,
            )
            reg_out = dict(reg)
            reg_out["curve_points"] = _build_pair_curve_points(reg, payload.model_type, 100)
            report_text = format_pair_report(reg)
        else:
            reg = fit_multiple_regression(
                dataset.x_names,
                payload.y_name,
                dataset.x_values_dict,
                dataset.y_values_dict[payload.y_name],
                payload.model_type,
            )
            if reg is None:
                raise ValueError("Недостаточно данных для множественной регрессии выбранного типа.")
            report_text = format_multiple_report(reg)
            reg_out = {
                k: v for k, v in reg.items() if k not in ("model", "poly_transformer")
            }

            y_arr = np.asarray(dataset.y_values_dict[payload.y_name], dtype=float)
            for x_name in dataset.x_names:
                x_arr = np.asarray(dataset.x_values_dict[x_name], dtype=float)
                mask = ~(np.isnan(x_arr) | np.isnan(y_arr))
                x_clean, y_clean = x_arr[mask], y_arr[mask]
                if len(x_clean) < 3:
                    continue
                slope, intercept, r_val, _, _ = stats.linregress(x_clean, y_clean)
                x_min, x_max = float(np.min(x_clean)), float(np.max(x_clean))
                factor_scatters.append(
                    {
                        "x_name": x_name,
                        "x": x_clean.tolist(),
                        "y": y_clean.tolist(),
                        "slope": float(slope),
                        "intercept": float(intercept),
                        "r_squared": float(r_val ** 2),
                        "line_points": [
                            [x_min, float(slope * x_min + intercept)],
                            [x_max, float(slope * x_max + intercept)],
                        ],
                    }
                )

        return _sanitize_json(
            {
                "mode": mode,
                "year": payload.year,
                "model_type": payload.model_type,
                "y_name": payload.y_name,
                "x_names": dataset.x_names,
                "organizations": dataset.organizations,
                "skipped_x": dataset.skipped_x,
                "report_text": report_text,
                "source_columns": source_columns,
                "source_rows": source_rows,
                "result": reg_out,
                "factor_scatters": factor_scatters,
            }
        )
    except (DatabaseError, ValueError, ExcelIOError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/correlation/predict")
def predict_correlation(payload: CorrelationPredictRequest) -> dict[str, Any]:
    """Переобучает модель без сохранения состояния и рассчитывает прогноз."""
    try:
        if not payload.x_names:
            raise ValueError("Выберите хотя бы один X-показатель")

        with Database(DB_PATH) as db:
            analytics = AnalyticsService(db)
            dataset = analytics.collect_correlation_data(
                payload.x_names, [payload.y_name], payload.year
            )

        if len(dataset.organizations) < 3:
            raise ValueError("Недостаточно данных для построения прогноза (минимум 3 организации).")

        if isinstance(payload.x_values, dict):
            x_vec = [float(payload.x_values[xn]) for xn in dataset.x_names]
        else:
            if len(payload.x_values) == len(payload.x_names):
                val_map = {xn: float(xv) for xn, xv in zip(payload.x_names, payload.x_values)}
                x_vec = [val_map[xn] for xn in dataset.x_names]
            elif len(payload.x_values) == len(dataset.x_names):
                x_vec = [float(xv) for xv in payload.x_values]
            else:
                raise ValueError("Количество значений X не соответствует списку показателей.")

        ci_mean: list[float] | None = None
        ci_pred: list[float] | None = None

        if len(dataset.x_names) == 1:
            x_name = dataset.x_names[0]
            reg = fit_pair_regression(
                x_name,
                payload.y_name,
                dataset.x_values_dict[x_name],
                dataset.y_values_dict[payload.y_name],
                payload.model_type,
            )
            x_pred = float(x_vec[0])
            text = predict_pair(reg, x_pred)

            if payload.model_type == "Линейная":
                predicted_y = float(reg["slope"] * x_pred + reg["intercept"])
                n = reg["n"]
                mean_x = reg["mean_x"]
                ssx = reg["ssx"]
                mse = reg["mse"]
                if n > 2 and ssx > 0 and mse is not None and not np.isnan(mse):
                    t_val = float(student_t.ppf(0.975, df=n - 2))
                    se_mean = float(np.sqrt(mse * (1.0 / n + ((x_pred - mean_x) ** 2) / ssx)))
                    se_pred = float(np.sqrt(mse * (1.0 + 1.0 / n + ((x_pred - mean_x) ** 2) / ssx)))
                    ci_mean = [predicted_y - t_val * se_mean, predicted_y + t_val * se_mean]
                    ci_pred = [predicted_y - t_val * se_pred, predicted_y + t_val * se_pred]
            elif payload.model_type == "Степенная":
                if x_pred <= 0:
                    raise ValueError("Для степенной модели значение X должно быть строго больше 0.")
                predicted_y = float(reg["a"] * (x_pred ** reg["b"]))
            elif payload.model_type == "Экспоненциальная":
                predicted_y = float(reg["a"] * np.exp(reg["b"] * x_pred))
            elif payload.model_type == "Полиномиальная":
                predicted_y = float(reg["a"] + reg["b"] * x_pred + reg["c"] * (x_pred ** 2))
            else:
                raise ValueError(f"Неподдерживаемый тип модели: {payload.model_type}")
        else:
            reg = fit_multiple_regression(
                dataset.x_names,
                payload.y_name,
                dataset.x_values_dict,
                dataset.y_values_dict[payload.y_name],
                payload.model_type,
            )
            if reg is None:
                raise ValueError("Недостаточно данных для множественной регрессии выбранного типа.")

            x_arr = np.asarray(x_vec, dtype=float).reshape(1, -1)
            model = reg["model"]
            if payload.model_type == "Линейная":
                predicted_y = float(model.predict(x_arr)[0])
            elif payload.model_type == "Полиномиальная":
                poly = reg.get("poly_transformer")
                if poly is None:
                    raise ValueError("Трансформер полиномиальных признаков не найден.")
                predicted_y = float(model.predict(poly.transform(x_arr))[0])
            elif payload.model_type == "Степенная":
                if np.any(x_arr <= 0):
                    raise ValueError("Для степенной модели все значения X должны быть строго больше 0.")
                predicted_y = float(np.exp(model.predict(np.log(x_arr))[0]))
            elif payload.model_type == "Экспоненциальная":
                predicted_y = float(np.exp(model.predict(x_arr)[0]))
            else:
                raise ValueError(f"Неподдерживаемый тип модели: {payload.model_type}")

            text = predict_multiple(reg, x_vec)

        return _sanitize_json(
            {
                "predicted_y": predicted_y,
                "ci_mean": ci_mean,
                "ci_pred": ci_pred,
                "text": text,
            }
        )
    except KeyError as exc:
        raise HTTPException(status_code=400, detail=f"Отсутствует значение для фактора: {exc}") from exc
    except (DatabaseError, ValueError, ExcelIOError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# -------------------- 7. Моделирование и оптимизация господдержки --------------------


@router.get("/simulation/scopes")
def get_simulation_scopes(year: int = 2022) -> dict[str, Any]:
    """Возвращает доступные фильтры охвата (зоны, районы, хозяйства) и бюджет по умолчанию."""
    try:
        with Database(DB_PATH) as db:
            records = load_records(db, year)
        analysis = analyze(records)
        summary = analysis.summary
        default_budget_k = (
            round(summary.total_subsidy_k, 1)
            if summary.total_subsidy_k > 0.0
            else round(summary.total_deficit_k, 1)
        )
        return _sanitize_json(
            {
                "year": year,
                "zones": get_scope_values(records, SCOPE_ZONE),
                "raions": get_scope_values(records, SCOPE_RAION),
                "farms": get_scope_values(records, SCOPE_FARM),
                "default_budget_k": default_budget_k,
                "active_count": summary.active_count,
                "total_deficit_k": summary.total_deficit_k,
            }
        )
    except (DatabaseError, ValueError, ExcelIOError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/simulation/analyze")
def run_simulation_analyze(payload: SimulationAnalyzeRequest) -> dict[str, Any]:
    """Оценивает окупаемость и зависимость хозяйств от субсидий."""
    try:
        with Database(DB_PATH) as db:
            records = load_records(db, payload.year)
        filtered = filter_records(records, payload.scope_level, payload.scope_value)
        result = analyze(filtered)
        return _sanitize_json(_serialize_analysis_result(result))
    except (DatabaseError, ValueError, ExcelIOError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/simulation/whatif")
def run_simulation_whatif(payload: SimulationWhatIfRequest) -> dict[str, Any]:
    """Выполняет сценарное моделирование по выбранному охвату."""
    try:
        with Database(DB_PATH) as db:
            records = load_records(db, payload.year)
        filtered = filter_records(records, payload.scope_level, payload.scope_value)
        params = ScenarioParams(
            price_delta_pct=payload.price_delta_pct,
            cost_delta_pct=payload.cost_delta_pct,
            volume_delta_pct=payload.volume_delta_pct,
            subsidy_delta_pct=payload.subsidy_delta_pct,
        )
        result = simulate(filtered, params)
        return _sanitize_json(_serialize_scenario_result(result))
    except (DatabaseError, ValueError, ExcelIOError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/simulation/optimize")
def run_simulation_optimize(payload: SimulationOptimizeRequest) -> dict[str, Any]:
    """Оптимизирует распределение бюджета господдержки между хозяйствами."""
    try:
        with Database(DB_PATH) as db:
            records = load_records(db, payload.year)
        filtered = filter_records(records, payload.scope_level, payload.scope_value)
        result = optimize_subsidies(
            filtered,
            strategy=payload.strategy,
            budget_k=payload.budget_k,
            per_farm_cap_k=payload.per_farm_cap_k,
            distribute_remainder=payload.distribute_remainder,
        )
        return _sanitize_json(_serialize_optimization_result(result))
    except (DatabaseError, ValueError, ExcelIOError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# -------------------- 8. ИИ-отчёт --------------------


@router.post("/ai/report")
def generate_ai_report(payload: AIReportRequest) -> dict[str, Any]:
    """Отправляет табличные данные в Mistral AI и возвращает аналитический отчёт."""
    try:
        service = AIService()
        report = service.analyze(payload.rows)
        return {"report": report, "model": service.model}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

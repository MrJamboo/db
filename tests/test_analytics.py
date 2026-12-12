"""Тесты аналитического сервиса (app.services.analytics)."""

from __future__ import annotations

import pytest

from app.config import (
    DB_PATH,
    GROUP_MODULE_ROWS_1,
    GROUP_MODULE_ROWS_2,
    GROUP_MODULE_TITLES,
    METRIC_GROSS_PROFITABILITY,
    METRIC_HERD_PER_100HA,
    METRIC_YIELD,
    VALUES_CB_CALCULATE,
)
from app.database import Database
from app.services.analytics import AnalyticsService


@pytest.fixture(scope="module")
def analytics() -> AnalyticsService:
    db = Database(DB_PATH)
    svc = AnalyticsService(db)
    yield svc
    db.close()


@pytest.mark.parametrize("year", [2022, 2023, 2024])
def test_all_calculated_metrics_return_consistent_counts(analytics: AnalyticsService, year: int) -> None:
    expected_counts = {2022: 57, 2023: 55, 2024: 51}
    for metric in VALUES_CB_CALCULATE:
        cols, rows = analytics.calculate_metric(metric, year, resolve_org_name=False)
        assert cols == ["god", metric, "id_organization"]
        assert len(rows) == expected_counts[year]
        assert all(row[0] == year for row in rows)


@pytest.mark.parametrize("group_type,expected_rows", [(0, len(GROUP_MODULE_ROWS_1)), (1, len(GROUP_MODULE_ROWS_2))])
@pytest.mark.parametrize("year,expected_orgs", [(2022, 57), (2023, 55), (2024, 51)])
def test_grouping_never_drops_organizations_with_empty_bins(
    analytics: AnalyticsService,
    group_type: int,
    expected_rows: int,
    year: int,
    expected_orgs: int,
) -> None:
    groups_count = 6
    interval = analytics.compute_grouping_interval(group_type, groups_count, year)
    headers, rows = analytics.build_grouping(interval, groups_count, group_type, year)

    assert len(headers) == groups_count + 1
    assert headers[0] == "Показатель"
    assert len(rows) == expected_rows
    # Сумма хозяйств по всем группам обязана строго совпадать с общим числом хозяйств за год
    assert sum(rows[0][1:]) == expected_orgs


def test_sturges_groups(analytics: AnalyticsService) -> None:
    assert analytics.compute_sturges_groups(2022) == 6  # 1 + int(log2(57)) = 6


def test_dashboard_table_shape(analytics: AnalyticsService) -> None:
    headers, data = analytics.build_dashboard_table(GROUP_MODULE_TITLES[0], 6, 2022)
    assert headers == GROUP_MODULE_ROWS_1
    assert len(data) == 6
    assert all(len(row) == len(GROUP_MODULE_ROWS_1) + 1 for row in data)


def test_report_queries_1_to_5(analytics: AnalyticsService) -> None:
    q1 = analytics.run_report_query(1, ">", "Среднее значение", 2022)
    assert len(q1.rows) > 0
    assert "Общее количество организаций: 57" in q1.summary_text

    q2 = analytics.run_report_query(2, ">=", 5, 2022)
    assert len(q2.rows) > 0

    q3 = analytics.run_report_query(3, ">", 6000, 2022)
    assert len(q3.rows) > 0

    # Проверка отсутствия падения при пустой выборке
    q3_empty = analytics.run_report_query(3, ">", 999999, 2022)
    assert q3_empty.rows == []
    assert "0.0" in q3_empty.summary_text

    q4 = analytics.run_report_query(4, "<", 10, 2022)
    assert len(q4.rows) > 0

    # Проверка исправления перепутанных счётчиков рентабельных/нерентабельных
    q5_prof = analytics.run_report_query(5, "рентабельных", None, 2022)
    q5_unprof = analytics.run_report_query(5, "нерентабельных", None, 2022)
    assert len(q5_prof.rows) + len(q5_unprof.rows) == 57
    assert f"Количество рентабельных организаций: {len(q5_prof.rows)}" in q5_prof.summary_text
    assert f"Количество нерентабельных организаций: {len(q5_unprof.rows)}" in q5_prof.summary_text
    assert f"Количество рентабельных организаций: {len(q5_prof.rows)}" in q5_unprof.summary_text


def test_correlation_dataset_uses_correct_year_org_ids(analytics: AnalyticsService) -> None:
    # В БД организации повторяются по названиям в 2022/2023/2024; проверяем, что пересечение по 2022 полное
    ds = analytics.collect_correlation_data(
        x_names=["Средне-годовое поголовье (гол.)", METRIC_HERD_PER_100HA],
        y_names=[METRIC_YIELD],
        year=2022,
    )
    assert len(ds.organizations) == 57
    assert len(ds.y_values_dict[METRIC_YIELD]) == 57
    assert len(ds.x_values_dict[METRIC_HERD_PER_100HA]) == 57


def test_detect_anomalies(analytics: AnalyticsService) -> None:
    cols, rows = analytics.db.fetch_table_rows("Данные по коровам", year=2022, resolve_fk=True)
    report = analytics.detect_anomalies(rows, cols, "Данные по коровам")
    assert report is not None
    assert 1 <= len(report.items) <= 3
    assert report.items[0].deviation_pct >= report.items[-1].deviation_pct
    assert "Обнаружены аномалии" in report.format_message()

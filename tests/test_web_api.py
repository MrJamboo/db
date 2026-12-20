"""Компактные интеграционные тесты REST API и SPA (app.web)."""

from __future__ import annotations

import json
import math
import shutil
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.config import DB_PATH, GROUP_MODULE_TITLES, METRIC_YIELD
from app.services.simulation import (
    STRAT_MAX_BREAKEVEN,
    STRAT_MAX_MIN_PROF,
    STRAT_PROPORTIONAL,
)
import app.web.api as web_api
from app.web.server import create_app


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(create_app())


def _strict_json(response: Any) -> Any:
    """Парсит JSON, запрещая невалидные константы NaN / Infinity."""

    def _reject_constant(val: str) -> Any:
        raise ValueError(f"Invalid JSON constant: {val}")

    return json.loads(response.text, parse_constant=_reject_constant)


def test_spa_index_and_unknown_api_404(client: TestClient) -> None:
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    res = client.get("/")
    assert res.status_code == 200
    assert '<div id="root">' in res.text

    missing = client.get("/api/does-not-exist")
    assert missing.status_code == 404


def test_meta_and_overview_2022_2023(client: TestClient) -> None:
    meta = _strict_json(client.get("/api/meta"))
    assert meta["years"] == ["2022", "2023", "2024"]
    assert len(meta["tables"]) == 6
    assert len(meta["simulation_strategies"]) == 3
    assert METRIC_YIELD in meta["calculated_metrics"]
    assert "about_text" not in meta
    assert meta["read_only"] is False

    ov22 = _strict_json(client.get("/api/overview", params={"year": 2022}))
    assert ov22["year"] == 2022
    assert ov22["farm_count"] == 57
    assert ov22["total_org_count"] == 57
    assert ov22["deltas"]["profit_comparable_basis"] == "with_sub"
    assert ov22["deltas"]["profit_no_sub_pct"] is None
    assert [t["year"] for t in ov22["trends"]] == [2022, 2023, 2024]
    assert len(ov22["zones"]) >= 3
    assert sum(ov22["status_distribution"].values()) == 57
    assert ov22["total_subsidy_k"] > 0

    ov23 = _strict_json(client.get("/api/overview", params={"year": 2023}))
    assert ov23["year"] == 2023
    assert ov23["farm_count"] == 55
    assert ov23["total_org_count"] == 57
    assert ov23["deltas"]["profit_comparable_basis"] == "no_sub"
    assert ov23["deltas"]["profit_no_sub_pct"] is not None
    assert ov23["deltas"]["prev_farm_count"] == 57
    assert ov23["deltas"]["farm_count_diff"] == -2
    assert [t["year"] for t in ov23["trends"]] == [2022, 2023, 2024]
    assert sum(ov23["status_distribution"].values()) == 55
    assert ov23["total_subsidy_k"] == 0.0
    assert any("субсид" in w.lower() or "поддерж" in w.lower() for w in ov23["warnings"])


def test_tables_metric_with_slash_and_crud(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Чтение таблицы и расчётного показателя со слэшем в пути URL
    milk = _strict_json(client.get("/api/tables/milk", params={"year": 2022}))
    assert milk["kind"] == "table"
    assert milk["name"] == "milk"
    assert len(milk["rows"]) == 57
    assert milk["anomaly"] is not None
    assert milk["anomaly"]["count"] == len(milk["anomaly"]["items"])
    assert any(item["kind"] == "logic" for item in milk["anomaly"]["items"])
    assert any(item["kind"] == "iqr" for item in milk["anomaly"]["items"])

    metric_res = client.get(f"/api/tables/{METRIC_YIELD}", params={"year": 2022})
    assert metric_res.status_code == 200
    metric = _strict_json(metric_res)
    assert metric["kind"] == "metric"
    assert metric["name"] == METRIC_YIELD
    assert len(metric["rows"]) == 57

    # CRUD только на временной копии БД
    db_copy = tmp_path / "test_web.db"
    shutil.copy2(DB_PATH, db_copy)
    monkeypatch.setattr(web_api, "DB_PATH", db_copy)

    created = client.post("/api/tables/subject", json={"name": "Тестовый край"})
    assert created.status_code == 200 and created.json()["ok"] is True

    rows = client.get("/api/tables/subject").json()["rows"]
    added = next(r for r in rows if r[1] == "Тестовый край")

    updated = client.put(
        "/api/tables/subject",
        json={"record_id": added[0], "name": "Обновлённый край"},
    )
    assert updated.status_code == 200 and updated.json()["ok"] is True

    rows_after = client.get("/api/tables/subject").json()["rows"]
    edited = next(r for r in rows_after if r[0] == added[0])
    assert edited[1] == "Обновлённый край"

    deleted = client.request("DELETE", "/api/tables/subject", json={"row_values": edited})
    assert deleted.status_code == 200 and deleted.json()["ok"] is True
    final_names = [r[1] for r in client.get("/api/tables/subject").json()["rows"]]
    assert "Обновлённый край" not in final_names


def test_excel_export_and_template(client: TestClient) -> None:
    exp = client.post(
        "/api/excel/export",
        json={
            "filename": "test_export.xlsx",
            "header_lines": ["Тестовый отчёт"],
            "columns": ["Организация", "Удой"],
            "rows": [['ООО "Тест"', 6500.5]],
        },
    )
    assert exp.status_code == 200
    assert exp.content.startswith(b"PK")
    assert "spreadsheetml" in exp.headers["content-type"]

    tpl = client.get("/api/excel/template")
    assert tpl.status_code == 200
    assert tpl.content.startswith(b"PK")
    assert "spreadsheetml" in tpl.headers["content-type"]


def test_reports_query_grouping_and_dashboard(client: TestClient) -> None:
    q1 = _strict_json(
        client.post(
            "/api/reports/query",
            json={"query_id": 1, "op_symbol": ">", "threshold": "Среднее значение", "year": 2022},
        )
    )
    assert q1["query_id"] == 1
    assert len(q1["rows"]) > 0
    assert q1["summary_text"]

    grp = _strict_json(
        client.post(
            "/api/reports/grouping",
            json={"group_type": 0, "year": 2022, "use_sturges": True},
        )
    )
    assert grp["groups_count"] >= 2
    assert len(grp["rows"]) == 18

    dash = _strict_json(
        client.post(
            "/api/reports/dashboard-data",
            json={
                "table_title": GROUP_MODULE_TITLES[0],
                "groups_count": 5,
                "year": 2022,
                "metric": METRIC_YIELD,
            },
        )
    )
    assert len(dash["categories"]) == 5
    assert METRIC_YIELD in dash["series_by_metric"]
    assert dash["recommendations"]["chart_type"] is not None


def test_correlation_pair_linear_and_multiple_polynomial(client: TestClient) -> None:
    x1 = "Средне-годовое поголовье (гол.)"
    x2 = "Затраты на молочное стадо - всего (тыс. руб.)"
    y = "Произведено молока (ц)"

    # Парная линейная регрессия + прогноз
    pair_res = client.post(
        "/api/correlation/analyze",
        json={"year": 2022, "model_type": "Линейная", "y_name": y, "x_names": [x1]},
    )
    assert pair_res.status_code == 200
    pair = _strict_json(pair_res)
    assert pair["mode"] == "pair"
    assert len(pair["result"]["curve_points"]) == 100
    assert "model" not in pair["result"]

    pair_pred = _strict_json(
        client.post(
            "/api/correlation/predict",
            json={
                "year": 2022,
                "model_type": "Линейная",
                "y_name": y,
                "x_names": [x1],
                "x_values": [500.0],
            },
        )
    )
    assert math.isfinite(pair_pred["predicted_y"])
    assert len(pair_pred["ci_mean"]) == 2
    assert len(pair_pred["ci_pred"]) == 2

    # Множественная полиномиальная регрессия + прогноз
    multi_res = client.post(
        "/api/correlation/analyze",
        json={"year": 2022, "model_type": "Полиномиальная", "y_name": y, "x_names": [x1, x2]},
    )
    assert multi_res.status_code == 200
    multi = _strict_json(multi_res)
    assert multi["mode"] == "multiple"
    assert "model" not in multi["result"]
    assert "poly_transformer" not in multi["result"]
    assert len(multi["factor_scatters"]) == 2

    multi_pred = _strict_json(
        client.post(
            "/api/correlation/predict",
            json={
                "year": 2022,
                "model_type": "Полиномиальная",
                "y_name": y,
                "x_names": [x1, x2],
                "x_values": {x1: 500.0, x2: 120000.0},
            },
        )
    )
    assert math.isfinite(multi_pred["predicted_y"])
    assert multi_pred["text"]

    # Нулевая дисперсия в 2023 (господдержка = 0 у всех хозяйств) -> 400 с понятным русским сообщением
    zero_var_res = client.post(
        "/api/correlation/analyze",
        json={
            "year": 2023,
            "model_type": "Линейная",
            "y_name": y,
            "x_names": ["Государственная поддержка молочной отрасли (тыс. руб.)"],
        },
    )
    assert zero_var_res.status_code == 400
    assert "дисперсия = 0" in zero_var_res.json()["detail"].lower()


def test_simulation_scopes_analyze_whatif_and_optimize(client: TestClient) -> None:
    scopes = _strict_json(client.get("/api/simulation/scopes", params={"year": 2022}))
    assert len(scopes["zones"]) >= 3
    assert len(scopes["farms"]) == 57
    budget_k = scopes["default_budget_k"]
    assert budget_k > 0

    analysis = _strict_json(
        client.post("/api/simulation/analyze", json={"year": 2022})
    )
    assert len(analysis["farms"]) == 57
    assert analysis["summary"]["sustainable_count"] == 45
    assert analysis["summary"]["dependent_count"] == 3
    assert analysis["summary"]["loss_count"] == 6

    whatif = _strict_json(
        client.post(
            "/api/simulation/whatif",
            json={"year": 2022, "subsidy_delta_pct": -100.0},
        )
    )
    assert whatif["scenario"]["summary"]["total_subsidy_k"] == 0.0
    assert whatif["scenario"]["summary"]["loss_count"] == 9
    assert len(whatif["comparisons"]) == 57

    for strategy in (STRAT_MAX_BREAKEVEN, STRAT_MAX_MIN_PROF, STRAT_PROPORTIONAL):
        opt_res = client.post(
            "/api/simulation/optimize",
            json={"year": 2022, "strategy": strategy, "budget_k": budget_k},
        )
        assert opt_res.status_code == 200
        opt = _strict_json(opt_res)
        assert opt["solver_success"] is True
        assert opt["strategy"] == strategy
        assert len(opt["rows"]) == 57
        assert opt["allocated_budget_k"] <= budget_k + 1e-3


def test_farm_profile_and_read_only_mode(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    prof_res = client.get('/api/farms/АО "ИСКРА"/profile')
    assert prof_res.status_code == 200
    prof = _strict_json(prof_res)
    assert prof["org_name"] == 'АО "ИСКРА"'
    assert prof["raion_name"] and prof["zona_name"]
    assert [y["year"] for y in prof["years"]] == [2022, 2023, 2024]
    assert all(y["has_data"] is True for y in prof["years"])
    assert all(y["region_avg_yield_kg"] is not None for y in prof["years"])
    assert all(y["zone_avg_yield_kg"] is not None for y in prof["years"])

    # Отсутствующая организация -> 404
    missing = client.get("/api/farms/Несуществующее хозяйство/profile")
    assert missing.status_code == 404

    # Режим DEMO_READ_ONLY=1 блокирует запись с кодом 403
    monkeypatch.setenv("DEMO_READ_ONLY", "1")
    meta_ro = _strict_json(client.get("/api/meta"))
    assert meta_ro["read_only"] is True
    blocked = client.post("/api/tables/subject", json={"name": "Заблокированный край"})
    assert blocked.status_code == 403


def test_ensure_runtime_db_copies_seed_once(tmp_path: Path) -> None:
    from app.config import ensure_runtime_db

    seed = tmp_path / "seed" / "db.db"
    seed.parent.mkdir(parents=True)
    seed.write_bytes(b"seed-db-v1")

    target = tmp_path / "runtime" / "db.db"
    resolved = ensure_runtime_db(target_path=target, seed_path=seed)
    assert resolved == target
    assert target.read_bytes() == b"seed-db-v1"

    # Повторный вызов не перезаписывает пользовательские изменения в рабочей БД
    target.write_bytes(b"user-modified-db")
    ensure_runtime_db(target_path=target, seed_path=seed)
    assert target.read_bytes() == b"user-modified-db"

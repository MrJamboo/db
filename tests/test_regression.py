"""Тесты сервиса корреляционно-регрессионного анализа (app.services.regression)."""

from __future__ import annotations

import numpy as np
import pytest

from app.services.regression import (
    fit_multiple_regression,
    fit_pair_regression,
    format_multiple_report,
    format_pair_report,
    predict_multiple,
    predict_pair,
)


def test_pair_linear_regression_and_prediction() -> None:
    x = [1.0, 2.0, 3.0, 4.0, 5.0]
    y = [3.1, 4.9, 7.2, 8.8, 11.1]
    reg = fit_pair_regression("X", "Y", x, y, "Линейная")
    assert reg["r_squared"] > 0.99
    assert reg["correlation"] > 0.99
    assert reg["p_value"] < 0.01

    pred_text = predict_pair(reg, 6.0)
    assert "95% доверительный интервал" in pred_text
    assert "95% интервал предсказания" in pred_text

    report = format_pair_report(reg)
    assert "Уравнение регрессии" in report
    assert "Сильная положительная корреляция" in report


@pytest.mark.parametrize("model_type", ["Степенная", "Полиномиальная", "Экспоненциальная"])
def test_pair_nonlinear_models_and_predictions(model_type: str) -> None:
    x = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
    if model_type == "Степенная":
        y = [2.0 * (v ** 1.5) for v in x]
    elif model_type == "Экспоненциальная":
        y = [3.0 * float(np.exp(0.3 * v)) for v in x]
    else:
        y = [1.0 + 2.0 * v + 0.5 * (v ** 2) for v in x]

    reg = fit_pair_regression("X", "Y", x, y, model_type)
    assert reg["r_squared"] > 0.999
    pred_text = predict_pair(reg, 7.0)
    assert "Ŷ =" in pred_text


def test_pair_power_and_exp_with_non_positive_values_no_recursion() -> None:
    # Регрессионный тест: ранее не положительные значения вызывали RecursionError
    x = [0.0, 1.0, 2.0, 3.0, 4.0]
    y = [-5.0, 2.0, 4.0, 8.0, 16.0]

    reg_pow = fit_pair_regression("X", "Y", x, y, "Степенная")
    assert "Исключено наблюдений" in reg_pow["note"]
    assert len(reg_pow["x"]) == 4

    reg_exp = fit_pair_regression("X", "Y", x, y, "Экспоненциальная")
    assert "Исключено наблюдений" in reg_exp["note"]
    assert len(reg_exp["y"]) == 4

    with pytest.raises(ValueError):
        fit_pair_regression("X", "Y", [-1.0, 0.0, -2.0], [1.0, 2.0, 3.0], "Степенная")


@pytest.mark.parametrize("model_type", ["Линейная", "Степенная", "Экспоненциальная", "Полиномиальная"])
def test_multiple_regression_all_models_and_predictions(model_type: str) -> None:
    rng = np.random.default_rng(42)
    x1 = np.linspace(1.0, 10.0, 20)
    x2 = np.linspace(2.0, 8.0, 20) + rng.normal(0, 0.5, 20)
    x2 = np.abs(x2) + 1.0

    if model_type == "Линейная":
        y = 5.0 + 2.0 * x1 - 0.8 * x2 + rng.normal(0, 0.1, 20)
    elif model_type == "Степенная":
        y = 3.0 * (x1 ** 0.7) * (x2 ** 0.4)
    elif model_type == "Экспоненциальная":
        y = 2.0 * np.exp(0.15 * x1 + 0.1 * x2)
    else:
        y = 1.0 + 0.5 * x1 + 0.3 * x2 + 0.2 * (x1 ** 2) + 0.1 * x1 * x2

    reg = fit_multiple_regression(
        x_names=["X1", "X2"],
        y_name="Y",
        x_values_dict={"X1": x1.tolist(), "X2": x2.tolist()},
        y_values=y.tolist(),
        model_type=model_type,
    )
    assert reg is not None
    assert reg["r_squared"] > 0.95

    report = format_multiple_report(reg)
    assert "Уравнение регрессии" in report
    assert "Коэффициенты регрессии" in report

    pred = predict_multiple(reg, [5.0, 4.0])
    assert "Прогноз Y =" in pred

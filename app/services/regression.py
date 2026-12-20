"""Сервис парного и множественного корреляционно-регрессионного анализа."""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np
from scipy import stats
from scipy.stats import t as student_t
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score
from sklearn.preprocessing import PolynomialFeatures


def format_pvalue(p: float | None) -> str:
    """Форматирует p-value со звёздочками уровня значимости."""
    if p is None or (isinstance(p, float) and np.isnan(p)):
        return "—"
    if p < 0.001:
        return f"{p:.4e} ***"
    if p < 0.01:
        return f"{p:.4f} **"
    if p < 0.05:
        return f"{p:.4f} *"
    return f"{p:.4f}"


def correlation_strength_label(r: float) -> tuple[str, str]:
    """Возвращает (силу связи, направление связи) по шкале Чеддока."""
    corr_abs = abs(r)
    if corr_abs >= 0.7:
        strength = "Сильная"
    elif corr_abs >= 0.5:
        strength = "Средняя"
    elif corr_abs >= 0.3:
        strength = "Слабая"
    else:
        strength = "Очень слабая"
    direction = "положительная" if r >= 0 else "отрицательная"
    return strength, direction


def _check_zero_variance(values: np.ndarray, indicator_name: str) -> None:
    """Проверяет, что показатель имеет ненулевой размах (дисперсию) перед регрессией."""
    if len(values) > 0 and float(np.ptp(values)) == 0.0:
        raise ValueError(
            f"Показатель «{indicator_name}» имеет одинаковые значения за выбранный год "
            "(дисперсия = 0) — корреляционно-регрессионный анализ невозможен."
        )


# -------------------- Парная регрессия --------------------


def fit_pair_regression(
    x_name: str,
    y_name: str,
    x_values: Sequence[float],
    y_values: Sequence[float],
    model_type: str,
) -> dict[str, Any]:
    """Строит парную регрессионную модель выбранного типа.

    Поддерживаемые типы: «Линейная», «Степенная», «Полиномиальная», «Экспоненциальная».
    """
    x_all = np.asarray(x_values, dtype=float)
    y_all = np.asarray(y_values, dtype=float)
    valid_nan = ~(np.isnan(x_all) | np.isnan(y_all))
    x_clean = x_all[valid_nan]
    y_clean = y_all[valid_nan]

    if len(x_clean) < 3:
        raise ValueError("Недостаточно наблюдений для парной регрессии (требуется минимум 3).")

    _check_zero_variance(x_clean, x_name)
    _check_zero_variance(y_clean, y_name)

    note = ""
    if model_type == "Линейная":
        slope, intercept, r_value, p_value, _ = stats.linregress(x_clean, y_clean)
        predictions = slope * x_clean + intercept
        n = len(x_clean)
        residuals = y_clean - predictions
        mse = float(np.sum(residuals ** 2) / (n - 2)) if n > 2 else float("nan")
        mean_x = float(np.mean(x_clean))
        ssx = float(np.sum((x_clean - mean_x) ** 2))

        if ssx > 0 and mse >= 0:
            se_slope = float(np.sqrt(mse / ssx))
            se_intercept = float(np.sqrt(mse * (1.0 / n + (mean_x ** 2) / ssx)))
            t_slope = float(slope / se_slope) if se_slope > 0 else float("nan")
            t_intercept = float(intercept / se_intercept) if se_intercept > 0 else float("nan")
            p_slope = float(2 * (1 - student_t.cdf(abs(t_slope), n - 2))) if not np.isnan(t_slope) else None
            p_intercept = float(2 * (1 - student_t.cdf(abs(t_intercept), n - 2))) if not np.isnan(t_intercept) else None
        else:
            t_slope = t_intercept = None
            p_slope = p_intercept = None

        return {
            "x_name": x_name,
            "y_name": y_name,
            "x": x_clean.tolist(),
            "y": y_clean.tolist(),
            "model_type": model_type,
            "slope": float(slope),
            "intercept": float(intercept),
            "equation": f"Y = {slope:.4f} * X + {intercept:.4f}",
            "r_squared": float(r_value ** 2),
            "correlation": float(r_value),
            "p_value": float(p_value),
            "t_slope": t_slope,
            "t_intercept": t_intercept,
            "p_slope": p_slope,
            "p_intercept": p_intercept,
            "n": n,
            "mean_x": mean_x,
            "ssx": ssx,
            "mse": mse,
            "predictions": predictions.tolist(),
            "note": note,
        }

    if model_type == "Степенная":
        mask = (x_clean > 0) & (y_clean > 0)
        excluded = int(np.sum(~mask))
        x_pos, y_pos = x_clean[mask], y_clean[mask]
        if len(x_pos) < 3:
            raise ValueError(
                "Для степенной модели требуются минимум 3 наблюдения со строго положительными X и Y."
            )
        _check_zero_variance(x_pos, x_name)
        _check_zero_variance(y_pos, y_name)
        if excluded > 0:
            note = f"Исключено наблюдений с неположительными X или Y: {excluded}."
        log_x, log_y = np.log(x_pos), np.log(y_pos)
        slope, intercept, r_value, p_value, _ = stats.linregress(log_x, log_y)
        a, b = float(np.exp(intercept)), float(slope)
        predictions = a * (x_pos ** b)
        return {
            "x_name": x_name,
            "y_name": y_name,
            "x": x_pos.tolist(),
            "y": y_pos.tolist(),
            "model_type": model_type,
            "a": a,
            "b": b,
            "equation": f"Y = {a:.4f} * X^{b:.4f}",
            "r_squared": float(r_value ** 2),
            "correlation": float(r_value),
            "p_value": float(p_value),
            "predictions": predictions.tolist(),
            "note": note,
        }

    if model_type == "Полиномиальная":
        coeffs = np.polyfit(x_clean, y_clean, 2)
        c, b, a = float(coeffs[0]), float(coeffs[1]), float(coeffs[2])
        predictions = c * (x_clean ** 2) + b * x_clean + a
        r2 = float(r2_score(y_clean, predictions))
        corr = float(np.corrcoef(y_clean, predictions)[0, 1]) if np.std(predictions) > 0 else 0.0
        return {
            "x_name": x_name,
            "y_name": y_name,
            "x": x_clean.tolist(),
            "y": y_clean.tolist(),
            "model_type": model_type,
            "a": a,
            "b": b,
            "c": c,
            "equation": f"Y = {c:.4f} * X² + {b:.4f} * X + {a:.4f}",
            "r_squared": r2,
            "correlation": corr,
            "p_value": None,
            "predictions": predictions.tolist(),
            "note": note,
        }

    if model_type == "Экспоненциальная":
        mask = y_clean > 0
        excluded = int(np.sum(~mask))
        x_pos, y_pos = x_clean[mask], y_clean[mask]
        if len(x_pos) < 3:
            raise ValueError(
                "Для экспоненциальной модели требуются минимум 3 наблюдения со строго положительным Y."
            )
        _check_zero_variance(x_pos, x_name)
        _check_zero_variance(y_pos, y_name)
        if excluded > 0:
            note = f"Исключено наблюдений с неположительным Y: {excluded}."
        log_y = np.log(y_pos)
        slope, intercept, r_value, p_value, _ = stats.linregress(x_pos, log_y)
        a, b = float(np.exp(intercept)), float(slope)
        predictions = a * np.exp(b * x_pos)
        return {
            "x_name": x_name,
            "y_name": y_name,
            "x": x_pos.tolist(),
            "y": y_pos.tolist(),
            "model_type": model_type,
            "a": a,
            "b": b,
            "equation": f"Y = {a:.4f} * e^({b:.4f} * X)",
            "r_squared": float(r_value ** 2),
            "correlation": float(r_value),
            "p_value": float(p_value),
            "predictions": predictions.tolist(),
            "note": note,
        }

    raise ValueError(f"Неподдерживаемый тип модели: {model_type}")


def predict_pair(model_info: dict[str, Any], x_pred: float) -> str:
    """Рассчитывает точечный (и для линейной — интервальный) прогноз парной регрессии."""
    model_type = model_info["model_type"]

    if model_type == "Линейная":
        slope = model_info["slope"]
        intercept = model_info["intercept"]
        y_pred = slope * x_pred + intercept
        n = model_info["n"]
        mean_x = model_info["mean_x"]
        ssx = model_info["ssx"]
        mse = model_info["mse"]

        lines = [f"Прогноз Y для X = {x_pred:.4f}:", f"  Ŷ = {y_pred:.4f}"]
        if n > 2 and ssx > 0 and not np.isnan(mse):
            t_val = float(student_t.ppf(0.975, df=n - 2))
            se_mean = float(np.sqrt(mse * (1.0 / n + ((x_pred - mean_x) ** 2) / ssx)))
            se_pred = float(np.sqrt(mse * (1.0 + 1.0 / n + ((x_pred - mean_x) ** 2) / ssx)))
            lines.append(
                f"95% доверительный интервал для среднего: "
                f"[{y_pred - t_val * se_mean:.4f}; {y_pred + t_val * se_mean:.4f}]"
            )
            lines.append(
                f"95% интервал предсказания: "
                f"[{y_pred - t_val * se_pred:.4f}; {y_pred + t_val * se_pred:.4f}]"
            )
        return "\n".join(lines)

    if model_type == "Степенная":
        if x_pred <= 0:
            return "Для степенной модели значение X должно быть строго больше 0."
        y_pred = model_info["a"] * (x_pred ** model_info["b"])
        return (
            f"Прогноз Y для X = {x_pred:.4f}:\n"
            f"  Ŷ = {y_pred:.4f}\n"
            "(Доверительный интервал не рассчитывается для степенной модели)"
        )

    if model_type == "Экспоненциальная":
        y_pred = model_info["a"] * float(np.exp(model_info["b"] * x_pred))
        return (
            f"Прогноз Y для X = {x_pred:.4f}:\n"
            f"  Ŷ = {y_pred:.4f}\n"
            "(Доверительный интервал не рассчитывается для экспоненциальной модели)"
        )

    if model_type == "Полиномиальная":
        y_pred = model_info["a"] + model_info["b"] * x_pred + model_info["c"] * (x_pred ** 2)
        return (
            f"Прогноз Y для X = {x_pred:.4f}:\n"
            f"  Ŷ = {y_pred:.4f}\n"
            "(Доверительный интервал не рассчитывается для полиномиальной модели)"
        )

    return "Неподдерживаемый тип модели"


# -------------------- Множественная регрессия --------------------


def fit_multiple_regression(
    x_names: Sequence[str],
    y_name: str,
    x_values_dict: dict[str, Sequence[float]],
    y_values: Sequence[float],
    model_type: str,
) -> dict[str, Any] | None:
    """Строит множественную регрессионную модель (линейную, степенную, экспоненциальную, полиномиальную)."""
    x_raw = np.column_stack([np.asarray(x_values_dict[name], dtype=float) for name in x_names])
    y_raw = np.asarray(y_values, dtype=float)

    valid_raw = ~(np.isnan(y_raw) | np.isnan(x_raw).any(axis=1))
    x_raw_valid = x_raw[valid_raw]
    y_raw_valid = y_raw[valid_raw]
    if len(y_raw_valid) >= 2:
        _check_zero_variance(y_raw_valid, y_name)
        for idx, name in enumerate(x_names):
            _check_zero_variance(x_raw_valid[:, idx], name)

    poly_transformer: PolynomialFeatures | None = None
    coef_names: list[str] = list(x_names)
    transform_y = False

    if model_type == "Линейная":
        x_mat, y_vec = x_raw, y_raw
    elif model_type == "Степенная":
        mask = (y_raw > 0) & np.all(x_raw > 0, axis=1)
        if not np.any(mask):
            return None
        x_mat = np.log(x_raw[mask])
        y_vec = np.log(y_raw[mask])
        transform_y = True
    elif model_type == "Экспоненциальная":
        mask = y_raw > 0
        if not np.any(mask):
            return None
        x_mat = x_raw[mask]
        y_vec = np.log(y_raw[mask])
        transform_y = True
    elif model_type == "Полиномиальная":
        poly_transformer = PolynomialFeatures(degree=2, include_bias=False)
        x_mat = poly_transformer.fit_transform(x_raw)
        y_vec = y_raw
        coef_names = list(x_names)
        for i in range(len(x_names)):
            for j in range(i, len(x_names)):
                if i == j:
                    coef_names.append(f"{x_names[i]}²")
                else:
                    coef_names.append(f"{x_names[i]}·{x_names[j]}")
    else:
        return None

    mask_final = ~(np.isnan(y_vec) | np.isnan(x_mat).any(axis=1))
    x_clean = x_mat[mask_final]
    y_clean = y_vec[mask_final]
    n = len(y_clean)
    k = x_clean.shape[1]
    if n <= k + 1:
        return None

    _check_zero_variance(y_clean, y_name)
    for idx in range(k):
        _check_zero_variance(x_clean[:, idx], coef_names[idx])

    model = LinearRegression()
    model.fit(x_clean, y_clean)
    pred_model_space = model.predict(x_clean)

    if transform_y:
        y_true_orig = np.exp(y_clean)
        pred_orig = np.exp(pred_model_space)
    else:
        y_true_orig = y_clean
        pred_orig = pred_model_space

    r2 = float(r2_score(y_true_orig, pred_orig))
    corr = float(np.corrcoef(y_true_orig, pred_orig)[0, 1]) if np.std(pred_orig) > 0 else 0.0
    r2_adj = 1.0 - (1.0 - r2) * (n - 1) / (n - k - 1)

    # Уравнение регрессии
    if model_type == "Линейная":
        parts = [f"{model.intercept_:.4f}"]
        for i, name in enumerate(x_names):
            coef = float(model.coef_[i])
            sign = "+" if coef >= 0 else "-"
            parts.append(f" {sign} {abs(coef):.4f} * {name}")
        equation = "Y = " + "".join(parts)
    elif model_type == "Степенная":
        a = float(np.exp(model.intercept_))
        parts = [f"{a:.4f}"]
        for i, name in enumerate(x_names):
            parts.append(f" * {name}^{model.coef_[i]:.4f}")
        equation = "Y = " + "".join(parts)
    elif model_type == "Экспоненциальная":
        a = float(np.exp(model.intercept_))
        sum_exp = " + ".join(f"{model.coef_[i]:.4f}*{name}" for i, name in enumerate(x_names))
        equation = f"Y = {a:.4f} * exp( {sum_exp} )"
    else:  # Полиномиальная
        parts = [f"{model.intercept_:.4f}"]
        for i, name in enumerate(coef_names):
            coef = float(model.coef_[i])
            if abs(coef) < 1e-8:
                continue
            sign = "+" if coef >= 0 else "-"
            parts.append(f" {sign} {abs(coef):.4f} * {name}")
        equation = "Y = " + "".join(parts)

    # Статистики значимости (вычисляются в пространстве, где оценивалась линейная модель)
    x_design = np.column_stack([np.ones(n), x_clean])
    try:
        residuals_space = y_clean - pred_model_space
        mse_space = float(np.sum(residuals_space ** 2) / (n - k - 1))
        cov_matrix = mse_space * np.linalg.inv(x_design.T @ x_design)
        diag = np.diag(cov_matrix)
        std_errors = np.sqrt(np.maximum(diag, 0.0))
        t_intercept = float(model.intercept_ / std_errors[0]) if std_errors[0] > 0 else float("nan")
        t_stats = [
            float(model.coef_[i] / std_errors[i + 1]) if std_errors[i + 1] > 0 else float("nan")
            for i in range(k)
        ]
        p_intercept = (
            float(2 * (1 - student_t.cdf(abs(t_intercept), n - k - 1)))
            if not np.isnan(t_intercept)
            else None
        )
        p_values_coef = [
            float(2 * (1 - student_t.cdf(abs(ts), n - k - 1))) if not np.isnan(ts) else None
            for ts in t_stats
        ]
    except np.linalg.LinAlgError:
        t_intercept = float("nan")
        t_stats = [float("nan")] * k
        p_intercept = None
        p_values_coef = [None] * k
        mse_space = float("nan")

    if n > k + 1 and not np.isnan(mse_space) and mse_space > 0 and r2 < 1.0:
        f_stat = float((r2 / k) / ((1.0 - r2) / (n - k - 1)))
        p_value_model = float(1.0 - stats.f.cdf(f_stat, k, n - k - 1))
    else:
        f_stat = float("inf") if r2 >= 1.0 else 0.0
        p_value_model = 0.0 if r2 >= 1.0 else 1.0

    return {
        "y_name": y_name,
        "x_names": list(x_names),
        "model_type": model_type,
        "equation": equation,
        "r_squared": r2,
        "r_squared_adjusted": float(r2_adj),
        "correlation": corr,
        "predictions": pred_orig.tolist(),
        "coefficients": {name: float(model.coef_[i]) for i, name in enumerate(coef_names)},
        "p_values": {name: p_values_coef[i] for i, name in enumerate(coef_names)},
        "t_values": {name: t_stats[i] for i, name in enumerate(coef_names)},
        "intercept": float(model.intercept_),
        "intercept_tstat": t_intercept,
        "intercept_pvalue": p_intercept,
        "f_statistic": f_stat,
        "p_value_model": p_value_model,
        "X_clean": x_clean.tolist(),
        "y_clean": y_true_orig.tolist(),
        "model": model,
        "poly_transformer": poly_transformer,
        "poly_features": coef_names if model_type == "Полиномиальная" else None,
    }


def predict_multiple(model_info: dict[str, Any], x_vals: Sequence[float]) -> str:
    """Рассчитывает точечный прогноз множественной регрессии для всех поддерживаемых типов."""
    model_type = model_info["model_type"]
    model: LinearRegression = model_info["model"]
    x_arr = np.asarray(x_vals, dtype=float).reshape(1, -1)

    if model_type == "Линейная":
        y_pred = float(model.predict(x_arr)[0])
    elif model_type == "Полиномиальная":
        poly: PolynomialFeatures | None = model_info.get("poly_transformer")
        if poly is None:
            return "Трансформер полиномиальных признаков не найден."
        y_pred = float(model.predict(poly.transform(x_arr))[0])
    elif model_type == "Степенная":
        if np.any(x_arr <= 0):
            return "Для степенной модели все значения X должны быть строго больше 0."
        y_pred = float(np.exp(model.predict(np.log(x_arr))[0]))
    elif model_type == "Экспоненциальная":
        y_pred = float(np.exp(model.predict(x_arr)[0]))
    else:
        return "Прогноз для выбранного типа модели не поддерживается."

    return (
        f"Прогноз Y = {y_pred:.4f}\n"
        "(Доверительный интервал для множественной регрессии не рассчитывается)"
    )


# -------------------- Форматирование текстового отчёта --------------------


def format_pair_report(reg: dict[str, Any]) -> str:
    """Форматирует текстовый отчёт для одной парной регрессионной модели."""
    lines: list[str] = []
    if reg.get("note"):
        lines.append(f"Примечание: {reg['note']}\n")

    r2 = reg["r_squared"]
    r = reg["correlation"]
    strength, direction = correlation_strength_label(r)

    lines.append(f"Уравнение регрессии: {reg['equation']}\n")
    lines.append(f"Коэффициент детерминации R² = {r2:.4f}")
    lines.append(f"Коэффициент корреляции r = {r:.4f}")
    lines.append(f"Характер связи: {strength} {direction} корреляция")
    lines.append(
        "  (|r| > 0.7 — сильная, 0.5–0.7 — средняя, 0.3–0.5 — слабая, < 0.3 — очень слабая; "
        "знак указывает направление)"
    )
    lines.append(f"Доля объяснённой дисперсии: {r2 * 100:.1f}%")

    p_model = reg.get("p_value") if reg.get("p_value") is not None else reg.get("p_slope")
    if p_model is not None:
        lines.append(f"p-value (значимость модели) = {format_pvalue(p_model)}")
        lines.append("  (p-value < 0.05 — модель статистически значима)")
    lines.append("")

    lines.append("Оценки коэффициентов:")
    if reg["model_type"] == "Линейная":
        lines.append(f"  • Свободный член = {reg['intercept']:.4f}")
        if reg.get("t_intercept") is not None and reg.get("p_intercept") is not None:
            lines.append(
                f"    t-статистика = {reg['t_intercept']:.4f}, "
                f"p-value = {format_pvalue(reg['p_intercept'])}"
            )
        lines.append(f"  • Коэффициент при X = {reg['slope']:.4f}")
        if reg.get("t_slope") is not None and reg.get("p_slope") is not None:
            lines.append(
                f"    t-статистика = {reg['t_slope']:.4f}, "
                f"p-value = {format_pvalue(reg.get('p_value', reg['p_slope']))}"
            )
    else:
        for key in ("a", "b", "c"):
            if key in reg:
                lines.append(f"  • {key} = {reg[key]:.4f}")
        if reg.get("p_value") is not None:
            lines.append(f"  • p-value для коэффициента при X = {format_pvalue(reg['p_value'])}")

    lines.append(
        "\nПояснение: p-value — это вероятность ошибочно отвергнуть гипотезу о том, "
        "что коэффициент равен нулю.\n"
        "  p < 0.05 — чем меньше p-value, тем значимее влияние фактора.\n"
    )
    return "\n".join(lines)


def format_multiple_report(reg: dict[str, Any]) -> str:
    """Форматирует текстовый отчёт для множественной регрессионной модели."""
    lines: list[str] = [
        f"Уравнение регрессии:\n{reg['equation']}\n",
        f"Коэффициент детерминации R² = {reg['r_squared']:.4f}",
        f"Скорректированный R² (Adj. R²) = {reg['r_squared_adjusted']:.4f}",
    ]
    if reg.get("p_value_model") is not None:
        lines.append(
            f"F-статистика = {reg['f_statistic']:.4f}, "
            f"p-value для модели = {format_pvalue(reg['p_value_model'])}"
        )
        lines.append("  (если p-value < 0.05, модель в целом статистически значима)")
    lines.append(f"Множественный коэффициент корреляции R = {reg['correlation']:.4f}")
    lines.append(
        "  (Adj. R² штрафует за добавление лишних переменных; чем ближе к R², тем лучше)\n"
    )

    lines.append("Коэффициенты регрессии:")
    lines.append(f"  • Свободный член (const): {reg['intercept']:.4f}")
    if (
        reg.get("intercept_tstat") is not None
        and not np.isnan(reg["intercept_tstat"])
        and reg.get("intercept_pvalue") is not None
    ):
        lines.append(
            f"    t-статистика = {reg['intercept_tstat']:.4f}, "
            f"p-value = {format_pvalue(reg['intercept_pvalue'])}"
        )

    for x_name, coef in reg["coefficients"].items():
        p_val = reg["p_values"].get(x_name)
        t_val = reg["t_values"].get(x_name)
        p_text = format_pvalue(p_val)
        sig_mark = " (значим)" if (p_val is not None and p_val < 0.05) else ""
        t_text = f", t = {t_val:.4f}" if (t_val is not None and not np.isnan(t_val)) else ""
        lines.append(f"  • {x_name}: β = {coef:.4f}{t_text}, p-value = {p_text}{sig_mark}")

    lines.append(
        "\nПояснение: p-value — это вероятность ошибочно отвергнуть гипотезу о том, "
        "что коэффициент равен нулю.\n"
        "  p < 0.05 — чем меньше p-value, тем значимее влияние фактора.\n"
    )
    return "\n".join(lines)

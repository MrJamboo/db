import React, { useMemo, useState } from "react";
import type { EChartsOption } from "echarts";
import { AlertTriangle, Calculator, Play, Search } from "lucide-react";
import { api } from "../api/client";
import type {
  CorrelationAnalyzeResponse,
  CorrelationPredictResponse,
  MetaResponse,
} from "../api/types";
import { DataTable } from "../components/DataTable";
import { EChartBox } from "../components/EChartBox";
import { KpiCard } from "../components/KpiCard";
import { useToast } from "../components/Toast";
import {
  AXIS_LABEL_STYLE,
  AXIS_LINE_STYLE,
  SPLIT_LINE_STYLE,
  baseChartOptions,
} from "../lib/chartTheme";
import { formatNumber, formatPValue, isFiniteNumber } from "../lib/format";

interface CorrelationPageProps {
  year: string;
  meta: MetaResponse;
}

type CorrSubTab = "summary" | "charts" | "data" | "predict";

export const CorrelationPage: React.FC<CorrelationPageProps> = ({ year, meta }) => {
  const { showToast } = useToast();
  const indicators = useMemo(
    () => meta.correlation_indicators ?? [],
    [meta.correlation_indicators]
  );
  const models = useMemo(
    () =>
      meta.regression_models?.length
        ? meta.regression_models
        : ["Линейная", "Степенная", "Полиномиальная", "Экспоненциальная"],
    [meta.regression_models]
  );

  const [searchTerm, setSearchTerm] = useState("");
  const [yName, setYName] = useState<string>(() => {
    const preferred = "Среднегодовой удой на 1 корову (кг/гол.)";
    return indicators.includes(preferred) ? preferred : indicators[0] ?? "";
  });
  const [xNames, setXNames] = useState<string[]>(() => {
    const preferredX = "Средние затраты на одну корову в год (тыс. руб.)";
    if (indicators.includes(preferredX)) return [preferredX];
    const fallback = indicators.find((i) => i !== yName);
    return fallback ? [fallback] : [];
  });
  const [modelType, setModelType] = useState<string>(models[0] ?? "Линейная");
  const [subTab, setSubTab] = useState<CorrSubTab>("summary");

  const [loading, setLoading] = useState(false);
  const [analysis, setAnalysis] = useState<CorrelationAnalyzeResponse | null>(null);
  const [xInputs, setXInputs] = useState<Record<string, string>>({});
  const [predLoading, setPredLoading] = useState(false);
  const [prediction, setPrediction] = useState<CorrelationPredictResponse | null>(null);

  const filteredIndicators = useMemo(() => {
    const q = searchTerm.trim().toLowerCase();
    if (!q) return indicators;
    return indicators.filter((ind) => ind.toLowerCase().includes(q));
  }, [indicators, searchTerm]);

  const handleSelectY = (name: string) => {
    setYName(name);
    setXNames((prev) => prev.filter((x) => x !== name));
  };

  const handleToggleX = (name: string) => {
    if (name === yName) return;
    setXNames((prev) =>
      prev.includes(name) ? prev.filter((x) => x !== name) : [...prev, name]
    );
  };

  const handleAnalyze = async () => {
    if (!yName) {
      showToast("Выберите зависимую переменную Y", "warning");
      return;
    }
    if (xNames.length === 0) {
      showToast("Выберите хотя бы один фактор X", "warning");
      return;
    }
    setLoading(true);
    setPrediction(null);
    try {
      const res = await api.analyzeCorrelation({
        year: Number(year),
        model_type: modelType,
        y_name: yName,
        x_names: xNames,
      });
      setAnalysis(res);

      // Pre-fill prediction inputs with sample means from source_rows
      const initialInputs: Record<string, string> = {};
      for (const xKey of res.x_names) {
        const colIdx = res.source_columns.indexOf(xKey);
        if (colIdx >= 0 && res.source_rows.length > 0) {
          const vals = res.source_rows
            .map((r) => Number(r[colIdx]))
            .filter((n) => Number.isFinite(n));
          if (vals.length > 0) {
            const mean = vals.reduce((a, b) => a + b, 0) / vals.length;
            initialInputs[xKey] = mean.toFixed(2);
            continue;
          }
        }
        initialInputs[xKey] = "";
      }
      setXInputs(initialInputs);

      if (res.skipped_x && res.skipped_x.length > 0) {
        showToast(
          `Пропущены показатели без данных: ${res.skipped_x.join(", ")}`,
          "warning"
        );
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Ошибка анализа", "error");
    } finally {
      setLoading(false);
    }
  };

  const handlePredict = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!analysis) return;
    const values: number[] = [];
    for (const xKey of analysis.x_names) {
      const raw = (xInputs[xKey] ?? "").replace(",", ".").trim();
      const num = Number(raw);
      if (!raw || !Number.isFinite(num)) {
        showToast(`Введите корректное число для фактора «${xKey}»`, "warning");
        return;
      }
      values.push(num);
    }
    setPredLoading(true);
    try {
      const res = await api.predictCorrelation({
        year: analysis.year,
        model_type: analysis.model_type,
        y_name: analysis.y_name,
        x_names: analysis.x_names,
        x_values: values,
      });
      setPrediction(res);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Ошибка расчёта прогноза", "error");
    } finally {
      setPredLoading(false);
    }
  };

  const summaryStats = useMemo(() => {
    if (!analysis) return null;
    const r = analysis.result ?? {};
    const r2 = typeof r.r_squared === "number" ? r.r_squared : null;
    const r2Adj = typeof r.r_squared_adjusted === "number" ? r.r_squared_adjusted : null;
    const corr = typeof r.correlation === "number" ? r.correlation : null;
    const pVal =
      typeof r.p_value_model === "number"
        ? r.p_value_model
        : typeof r.p_value === "number"
          ? r.p_value
          : typeof r.p_slope === "number"
            ? r.p_slope
            : null;
    const equation = typeof r.equation === "string" ? r.equation : "";
    const nObs = analysis.organizations.length;

    const coefRows: Array<{ name: string; beta: number | null; t: number | null; p: number | null }> = [];
    if (analysis.mode === "pair") {
      if (typeof r.intercept === "number") {
        coefRows.push({
          name: "Свободный член (const)",
          beta: r.intercept,
          t: typeof r.t_intercept === "number" ? r.t_intercept : null,
          p: typeof r.p_intercept === "number" ? r.p_intercept : null,
        });
      }
      if (typeof r.slope === "number") {
        coefRows.push({
          name: analysis.x_names[0] ?? "X",
          beta: r.slope,
          t: typeof r.t_slope === "number" ? r.t_slope : null,
          p: typeof r.p_slope === "number" ? r.p_slope : pVal,
        });
      }
      for (const k of ["a", "b", "c"]) {
        if (typeof r[k] === "number") {
          coefRows.push({
            name: `Параметр ${k}`,
            beta: r[k] as number,
            t: null,
            p: k === "b" ? pVal : null,
          });
        }
      }
    } else {
      if (typeof r.intercept === "number") {
        coefRows.push({
          name: "Свободный член (const)",
          beta: r.intercept,
          t: typeof r.intercept_tstat === "number" ? r.intercept_tstat : null,
          p: typeof r.intercept_pvalue === "number" ? r.intercept_pvalue : null,
        });
      }
      const coefs = (r.coefficients as Record<string, number> | undefined) ?? {};
      const tVals = (r.t_values as Record<string, number | null> | undefined) ?? {};
      const pVals = (r.p_values as Record<string, number | null> | undefined) ?? {};
      for (const [name, beta] of Object.entries(coefs)) {
        coefRows.push({
          name,
          beta: typeof beta === "number" ? beta : null,
          t: typeof tVals[name] === "number" ? tVals[name] : null,
          p: typeof pVals[name] === "number" ? pVals[name] : null,
        });
      }
    }

    return { r2, r2Adj, corr, pVal, equation, nObs, coefRows };
  }, [analysis]);

  const actualVsPredOption = useMemo<EChartsOption>(() => {
    if (!analysis || analysis.mode !== "multiple") return {};
    const res = analysis.result ?? {};
    const yClean = Array.isArray(res.y_clean) ? (res.y_clean as number[]) : [];
    const preds = Array.isArray(res.predictions) ? (res.predictions as number[]) : [];
    if (yClean.length === 0 || preds.length === 0) return {};

    const minV = Math.min(...yClean, ...preds);
    const maxV = Math.max(...yClean, ...preds);

    return {
      ...baseChartOptions(),
      grid: { top: 28, right: 28, bottom: 44, left: 16, containLabel: true },
      tooltip: {
        ...baseChartOptions().tooltip,
        trigger: "item",
        formatter: (p: unknown) => {
          const item = p as { data: [number, number, string] };
          return `<strong>${item.data[2] ?? "Организация"}</strong><br/>Факт Y: ${formatNumber(item.data[0], 2)}<br/>Прогноз Ŷ: ${formatNumber(item.data[1], 2)}`;
        },
      },
      xAxis: {
        type: "value",
        name: "Факт Y",
        nameLocation: "middle",
        nameGap: 26,
        nameTextStyle: { color: "#4E5D55", fontSize: 12 },
        scale: true,
        axisLabel: AXIS_LABEL_STYLE,
        splitLine: SPLIT_LINE_STYLE,
      },
      yAxis: {
        type: "value",
        name: "Прогноз Ŷ",
        nameTextStyle: { color: "#4E5D55", fontSize: 12 },
        scale: true,
        axisLabel: AXIS_LABEL_STYLE,
        splitLine: SPLIT_LINE_STYLE,
      },
      series: [
        {
          name: "Наблюдения",
          type: "scatter",
          symbolSize: 9,
          itemStyle: { color: "#1B5E3F", opacity: 0.85 },
          data: yClean.map((yv, idx) => [yv, preds[idx], analysis.organizations[idx] ?? ""]),
        },
        {
          name: "Идеальное совпадение (Ŷ = Y)",
          type: "line",
          symbol: "none",
          lineStyle: { color: "#C97A16", width: 2, type: "dashed" },
          data: [
            [minV, minV],
            [maxV, maxV],
          ],
        },
      ],
    };
  }, [analysis]);

  const effectiveScatters = useMemo(() => {
    if (!analysis) return [];
    if (analysis.factor_scatters && analysis.factor_scatters.length > 0) {
      return analysis.factor_scatters;
    }
    if (analysis.mode === "pair" && analysis.result) {
      const r = analysis.result;
      const xArr = Array.isArray(r.x) ? (r.x as number[]) : [];
      const yArr = Array.isArray(r.y) ? (r.y as number[]) : [];
      if (xArr.length > 0 && yArr.length > 0) {
        return [
          {
            x_name: String(r.x_name ?? analysis.x_names[0] ?? "X"),
            x: xArr,
            y: yArr,
            predictions: Array.isArray(r.predictions) ? (r.predictions as number[]) : undefined,
            curve_points: Array.isArray(r.curve_points)
              ? (r.curve_points as Array<[number, number]>)
              : undefined,
            equation: typeof r.equation === "string" ? r.equation : undefined,
            r_squared: typeof r.r_squared === "number" ? r.r_squared : undefined,
          },
        ];
      }
    }
    return [];
  }, [analysis]);

  const buildScatterOption = (
    scatter: {
      x_name: string;
      x: number[];
      y: number[];
      predictions?: number[];
      line_points?: Array<[number, number]>;
      curve_points?: Array<[number, number]>;
    },
    yLabel: string
  ): EChartsOption => {
    const pts = scatter.x.map((xv, idx) => ({
      x: xv,
      y: scatter.y[idx],
      pred: scatter.predictions?.[idx],
      org: analysis?.organizations[idx] ?? `Организация ${idx + 1}`,
    }));

    const lineSeriesData: Array<[number, number]> = scatter.curve_points?.length
      ? scatter.curve_points
      : scatter.line_points?.length
        ? scatter.line_points
        : [...pts]
            .filter((p) => isFiniteNumber(p.pred))
            .sort((a, b) => a.x - b.x)
            .map((p) => [p.x, p.pred!]);

    return {
      ...baseChartOptions(),
      tooltip: {
        ...baseChartOptions().tooltip,
        trigger: "item",
        formatter: (p: unknown) => {
          const item = p as { seriesName: string; data: number[] | { value: number[]; org?: string } };
          if (item.seriesName === "Линия регрессии") {
            const arr = Array.isArray(item.data) ? item.data : item.data.value;
            return `Модель: X=${formatNumber(arr[0], 2)}, Ŷ=${formatNumber(arr[1], 2)}`;
          }
          const d = item.data as { value: number[]; org?: string };
          return `<strong>${d.org}</strong><br/>${scatter.x_name}: ${formatNumber(d.value[0], 2)}<br/>${yLabel}: ${formatNumber(d.value[1], 2)}`;
        },
      },
      xAxis: {
        type: "value",
        name: scatter.x_name,
        nameLocation: "middle",
        nameGap: 26,
        scale: true,
        axisLine: AXIS_LINE_STYLE,
        axisLabel: AXIS_LABEL_STYLE,
        splitLine: SPLIT_LINE_STYLE,
      },
      yAxis: {
        type: "value",
        scale: true,
        axisLabel: AXIS_LABEL_STYLE,
        splitLine: SPLIT_LINE_STYLE,
      },
      series: [
        {
          name: "Наблюдения",
          type: "scatter",
          symbolSize: 9,
          itemStyle: { color: "#1D6F8A", opacity: 0.85 },
          data: pts.map((p) => ({ value: [p.x, p.y], org: p.org })),
        },
        ...(lineSeriesData.length > 0
          ? [
              {
                name: "Линия регрессии",
                type: "line" as const,
                smooth: analysis?.model_type !== "Линейная",
                symbol: "none",
                lineStyle: { color: "#1B5E3F", width: 2.5 },
                data: lineSeriesData,
              },
            ]
          : []),
      ],
    };
  };

  return (
    <div className="grid-sidebar-split" data-testid="correlation-page">
      {/* Left parameter panel */}
      <aside className="card" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
        <div>
          <h2 className="card-title">Параметры модели ({year} г.)</h2>
          <p className="card-subtitle">Выберите 1 зависимую переменную Y и 1+ факторов X</p>
        </div>

        <div className="field-group">
          <span className="field-label">Тип регрессии</span>
          <div className="segmented" style={{ flexWrap: "wrap", width: "100%" }}>
            {models.map((m) => (
              <button
                key={m}
                type="button"
                className={`segmented-btn ${modelType === m ? "is-active" : ""}`}
                style={{ flex: "1 1 auto" }}
                onClick={() => setModelType(m)}
                data-testid={`corr-model-${m}`}
              >
                {m}
              </button>
            ))}
          </div>
        </div>

        <div className="datatable-search" style={{ maxWidth: "100%" }}>
          <Search size={14} className="datatable-search-icon" />
          <input
            type="search"
            className="input input-sm"
            placeholder="Поиск показателей..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            data-testid="corr-indicator-search"
          />
        </div>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "34px 34px minmax(0, 1fr)",
            gap: 6,
            padding: "0 10px",
            fontSize: 11.5,
            fontWeight: 700,
            color: "#7D8A82",
          }}
        >
          <span>Y</span>
          <span>X</span>
          <span>Показатель</span>
        </div>

        <div className="indicator-list" data-testid="corr-indicator-list">
          {filteredIndicators.map((ind) => {
            const isY = yName === ind;
            const isX = xNames.includes(ind);
            return (
              <div
                key={ind}
                className={`indicator-row ${isY ? "is-y" : isX ? "is-x" : ""}`}
              >
                <input
                  type="radio"
                  name="corr-y-radio"
                  checked={isY}
                  onChange={() => handleSelectY(ind)}
                  aria-label={`Выбрать Y: ${ind}`}
                  data-testid={`corr-y-${ind}`}
                />
                <input
                  type="checkbox"
                  checked={isX}
                  disabled={isY}
                  onChange={() => handleToggleX(ind)}
                  aria-label={`Выбрать X: ${ind}`}
                  data-testid={`corr-x-${ind}`}
                />
                <span style={{ lineHeight: 1.3 }}>{ind}</span>
              </div>
            );
          })}
        </div>

        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", fontSize: 12, color: "#4E5D55" }}>
          <span>Выбрано факторов X: <strong>{xNames.length}</strong></span>
          {xNames.length > 0 && (
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => setXNames([])}
            >
              Сбросить X
            </button>
          )}
        </div>

        <button
          type="button"
          className="btn btn-primary"
          disabled={loading}
          onClick={handleAnalyze}
          data-testid="corr-run-btn"
        >
          <Play size={15} />
          {loading ? "Расчёт модели..." : "Рассчитать модель"}
        </button>
      </aside>

      {/* Right results workspace */}
      <div style={{ display: "flex", flexDirection: "column", gap: 16, minWidth: 0 }}>
        <div className="subtabs" role="tablist">
          {(
            [
              ["summary", "Сводка"],
              ["charts", "Интерактивные графики"],
              ["data", "Исходные данные"],
              ["predict", "Прогноз"],
            ] as const
          ).map(([id, label]) => (
            <button
              key={id}
              type="button"
              role="tab"
              aria-selected={subTab === id}
              className={`subtab-btn ${subTab === id ? "is-active" : ""}`}
              onClick={() => setSubTab(id)}
              data-testid={`corr-tab-${id}`}
            >
              {label}
            </button>
          ))}
        </div>

        {!analysis && !loading && (
          <div className="card empty-state" data-testid="corr-empty">
            <div className="empty-state-title">Настройте переменные и запустите расчёт</div>
            <span>
              Выберите зависимый показатель Y, один или несколько факторов X, тип регрессии и
              нажмите «Рассчитать модель».
            </span>
          </div>
        )}

        {loading && (
          <div className="loading-box" data-testid="corr-loading">
            <div className="spinner" />
            <span>Выполняем регрессионный анализ...</span>
          </div>
        )}

        {analysis && !loading && summaryStats && (
          <>
            {analysis.skipped_x.length > 0 && (
              <div className="alert alert-amber">
                <div className="alert-content">
                  <AlertTriangle size={16} className="alert-icon" />
                  <span>
                    Исключены факторы без данных за {analysis.year} г.:{" "}
                    {analysis.skipped_x.join(", ")}
                  </span>
                </div>
              </div>
            )}

            {subTab === "summary" && (
              <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
                <div className="kpi-grid-4">
                  <KpiCard
                    label="Коэффициент детерминации R²"
                    value={formatNumber(summaryStats.r2, 4)}
                    footnote={
                      summaryStats.r2 !== null
                        ? `Объяснено ${formatNumber(summaryStats.r2 * 100, 1)}% дисперсии`
                        : undefined
                    }
                    testId="corr-kpi-r2"
                  />
                  <KpiCard
                    label={analysis.mode === "pair" ? "Корреляция (r)" : "Множ. корреляция (R)"}
                    value={formatNumber(summaryStats.corr, 4)}
                  />
                  <KpiCard
                    label={
                      analysis.mode === "multiple" ? "Скоррект. R² (Adj. R²)" : "Наблюдений (n)"
                    }
                    value={
                      analysis.mode === "multiple"
                        ? formatNumber(summaryStats.r2Adj, 4)
                        : String(summaryStats.nObs)
                    }
                    footnote={
                      analysis.mode === "multiple" ? `Организаций: ${summaryStats.nObs}` : undefined
                    }
                  />
                  <KpiCard
                    label="Значимость модели (p-value)"
                    value={formatPValue(summaryStats.pVal)}
                    footnote={
                      summaryStats.pVal !== null
                        ? summaryStats.pVal < 0.05
                          ? "Статистически значима"
                          : "Незначима (p ≥ 0.05)"
                        : undefined
                    }
                  />
                </div>

                {summaryStats.equation && (
                  <div className="card card-compact">
                    <div className="field-label" style={{ marginBottom: 6 }}>
                      Уравнение регрессии ({analysis.model_type})
                    </div>
                    <div
                      style={{
                        fontFamily: "var(--font-mono)",
                        fontSize: 13.5,
                        color: "#1B5E3F",
                        fontWeight: 600,
                        wordBreak: "break-word",
                      }}
                      data-testid="corr-equation"
                    >
                      {summaryStats.equation}
                    </div>
                  </div>
                )}

                {summaryStats.coefRows.length > 0 && (
                  <div className="datatable-wrap">
                    <div className="datatable-toolbar">
                      <strong style={{ fontSize: 14 }}>Оценки параметров модели</strong>
                    </div>
                    <div className="datatable-scroll">
                      <table className="data-table">
                        <thead>
                          <tr>
                            <th>Параметр / Фактор</th>
                            <th style={{ textAlign: "right" }}>Коэффициент β</th>
                            <th style={{ textAlign: "right" }}>t-статистика</th>
                            <th style={{ textAlign: "right" }}>p-value</th>
                            <th>Значимость</th>
                          </tr>
                        </thead>
                        <tbody>
                          {summaryStats.coefRows.map((row) => (
                            <tr key={row.name}>
                              <td>{row.name}</td>
                              <td className="cell-num">{formatNumber(row.beta, 4)}</td>
                              <td className="cell-num">
                                {row.t !== null ? formatNumber(row.t, 4) : "—"}
                              </td>
                              <td className="cell-num">{formatPValue(row.p)}</td>
                              <td>
                                {row.p === null ? (
                                  <span className="badge badge-slate">—</span>
                                ) : row.p < 0.05 ? (
                                  <span className="badge badge-brand">Значим (p &lt; 0.05)</span>
                                ) : (
                                  <span className="badge badge-amber">Незначим</span>
                                )}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                <div className="card card-compact">
                  <div className="field-label" style={{ marginBottom: 8 }}>
                    Полный статистический отчёт
                  </div>
                  <pre className="report-pre" data-testid="corr-report-text">
                    {analysis.report_text}
                  </pre>
                </div>
              </div>
            )}

            {subTab === "charts" && (
              <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
                {analysis.mode === "multiple" && (
                  <div className="card">
                    <div className="card-header">
                      <div>
                        <h3 className="card-title">Фактические vs прогнозные значения (Y и Ŷ)</h3>
                        <p className="card-subtitle">
                          Чем ближе точки к оранжевой диагонали, тем точнее множественная модель
                        </p>
                      </div>
                    </div>
                    <EChartBox
                      option={actualVsPredOption}
                      height={320}
                      testId="corr-actual-vs-pred"
                    />
                  </div>
                )}

                <div className={effectiveScatters.length > 1 ? "grid-2" : "grid-1"}>
                  {effectiveScatters.map((sc) => (
                    <div key={sc.x_name} className="card">
                      <div className="card-header">
                        <div>
                          <h3 className="card-title" style={{ fontSize: 14 }}>
                            {sc.x_name} → {analysis.y_name}
                          </h3>
                          <p className="card-subtitle">
                            {sc.equation ? `${sc.equation}` : ""}
                            {isFiniteNumber(sc.r_squared)
                              ? ` · R² = ${formatNumber(sc.r_squared, 3)}`
                              : ""}
                          </p>
                        </div>
                      </div>
                      <EChartBox
                        option={buildScatterOption(sc, analysis.y_name)}
                        height={290}
                      />
                    </div>
                  ))}
                </div>
              </div>
            )}

            {subTab === "data" && (
              <DataTable
                columns={analysis.source_columns}
                rows={analysis.source_rows}
                exportFilename={`correlation_data_${year}.xlsx`}
                exportHeaderLines={[`Исходные данные: ${analysis.y_name} (${year} г.)`]}
                selectable={false}
                testId="corr-source-table"
              />
            )}

            {subTab === "predict" && (
              <div className="card" style={{ display: "flex", flexDirection: "column", gap: 16 }}>
                <div>
                  <h3 className="card-title">Прогнозирование зависимого показателя</h3>
                  <p className="card-subtitle">
                    Целевой показатель Y: <strong>{analysis.y_name}</strong> ({analysis.model_type})
                  </p>
                </div>

                <form onSubmit={handlePredict} style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                  <div className="form-grid-2">
                    {analysis.x_names.map((xKey) => (
                      <div className="field-group" key={xKey}>
                        <label className="field-label" htmlFor={`pred-x-${xKey}`}>
                          {xKey}
                        </label>
                        <input
                          id={`pred-x-${xKey}`}
                          type="number"
                          step="any"
                          required
                          className="input"
                          value={xInputs[xKey] ?? ""}
                          onChange={(e) =>
                            setXInputs((prev) => ({ ...prev, [xKey]: e.target.value }))
                          }
                          data-testid={`corr-pred-input-${xKey}`}
                        />
                      </div>
                    ))}
                  </div>

                  <div>
                    <button
                      type="submit"
                      className="btn btn-primary"
                      disabled={predLoading}
                      data-testid="corr-predict-btn"
                    >
                      <Calculator size={15} />
                      {predLoading ? "Вычисляем..." : "Рассчитать прогноз"}
                    </button>
                  </div>
                </form>

                {prediction && (
                  <div
                    style={{ display: "flex", flexDirection: "column", gap: 12 }}
                    data-testid="corr-predict-result"
                  >
                    <div className="kpi-grid-3">
                      <KpiCard
                        label="Прогнозное значение Ŷ"
                        value={formatNumber(prediction.predicted_y, 2)}
                      />
                      <KpiCard
                        label="95% дов. интервал среднего"
                        value={
                          prediction.ci_mean
                            ? `[${formatNumber(prediction.ci_mean[0], 2)}; ${formatNumber(
                                prediction.ci_mean[1],
                                2
                              )}]`
                            : "Только для парн. линейной"
                        }
                      />
                      <KpiCard
                        label="95% интервал предсказания"
                        value={
                          prediction.ci_pred
                            ? `[${formatNumber(prediction.ci_pred[0], 2)}; ${formatNumber(
                                prediction.ci_pred[1],
                                2
                              )}]`
                            : "Только для парн. линейной"
                        }
                      />
                    </div>
                    <pre className="report-pre">{prediction.text}</pre>
                  </div>
                )}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
};

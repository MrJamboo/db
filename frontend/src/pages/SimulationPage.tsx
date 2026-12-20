import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { EChartsOption } from "echarts";
import { AlertTriangle, CheckCircle2, Play, RotateCcw } from "lucide-react";
import { api } from "../api/client";
import type {
  MetaResponse,
  ScenarioParams,
  SimulationAnalyzeResponse,
  SimulationOptimizeResponse,
  SimulationScopesResponse,
  SimulationWhatIfResponse,
  TableRow,
} from "../api/types";
import { DataTable } from "../components/DataTable";
import { EChartBox } from "../components/EChartBox";
import { FarmProfileModal } from "../components/FarmProfileModal";
import { KpiCard } from "../components/KpiCard";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../components/Toast";
import {
  AXIS_LABEL_STYLE,
  AXIS_LINE_STYLE,
  SPLIT_LINE_STYLE,
  STATUS_COLOR_MAP,
  baseChartOptions,
} from "../lib/chartTheme";
import {
  formatCompactCurrencyK,
  formatDelta,
  formatNumber,
  formatPercent,
} from "../lib/format";

interface SimulationPageProps {
  year: string;
  meta: MetaResponse;
}

type SimSubTab = "payback" | "whatif" | "optimize";

const DEFAULT_PRESETS: Record<string, ScenarioParams> = {
  "Сброс": { price_delta_pct: 0, cost_delta_pct: 0, volume_delta_pct: 0, subsidy_delta_pct: 0 },
  "Без субсидий": { price_delta_pct: 0, cost_delta_pct: 0, volume_delta_pct: 0, subsidy_delta_pct: -100 },
  "Рост затрат +15%": { price_delta_pct: 0, cost_delta_pct: 15, volume_delta_pct: 0, subsidy_delta_pct: 0 },
  "Падение цены −10%": { price_delta_pct: -10, cost_delta_pct: 0, volume_delta_pct: 0, subsidy_delta_pct: 0 },
};

const DEFAULT_STRATEGIES: Array<{ key: string; label: string }> = [
  { key: "max_breakeven", label: "Максимум хозяйств в безубыточность" },
  { key: "max_min_prof", label: "Выравнивание минимальной рентабельности (LP)" },
  { key: "proportional", label: "Пропорционально объёму реализации" },
];

function normalizePresets(raw: MetaResponse["simulation_presets"]): Array<{ name: string; params: ScenarioParams }> {
  if (!raw) {
    return Object.entries(DEFAULT_PRESETS).map(([name, params]) => ({ name, params }));
  }
  if (Array.isArray(raw)) {
    return raw.map((item) => ({
      name: item.name,
      params: item.params ?? {
        price_delta_pct: item.price_delta_pct ?? 0,
        cost_delta_pct: item.cost_delta_pct ?? 0,
        volume_delta_pct: item.volume_delta_pct ?? 0,
        subsidy_delta_pct: item.subsidy_delta_pct ?? 0,
      },
    }));
  }
  return Object.entries(raw).map(([name, params]) => ({ name, params }));
}

function normalizeStrategies(raw: MetaResponse["simulation_strategies"]): Array<{ key: string; label: string }> {
  if (!raw) return DEFAULT_STRATEGIES;
  if (Array.isArray(raw)) {
    return raw.map((s) => ({
      key: s.id ?? s.key ?? s.value ?? "",
      label: s.label,
    }));
  }
  return Object.entries(raw).map(([key, label]) => ({ key, label }));
}

export const SimulationPage: React.FC<SimulationPageProps> = ({ year, meta }) => {
  const { showToast } = useToast();
  const [subTab, setSubTab] = useState<SimSubTab>("payback");
  const [selectedFarm, setSelectedFarm] = useState<string | null>(null);

  const scopeLevels = useMemo(
    () =>
      meta.simulation_scope_levels?.length
        ? meta.simulation_scope_levels
        : ["Весь край", "Зона", "Район", "Хозяйство"],
    [meta.simulation_scope_levels]
  );
  const presets = useMemo(() => normalizePresets(meta.simulation_presets), [meta.simulation_presets]);
  const strategies = useMemo(
    () => normalizeStrategies(meta.simulation_strategies),
    [meta.simulation_strategies]
  );

  // Shared scope filter
  const [scopeLevel, setScopeLevel] = useState<string>("Весь край");
  const [scopeValue, setScopeValue] = useState<string>("");
  const [scopes, setScopes] = useState<SimulationScopesResponse | null>(null);

  // Tab 1: Payback
  const [payback, setPayback] = useState<SimulationAnalyzeResponse | null>(null);
  const [paybackLoading, setPaybackLoading] = useState(false);

  // Tab 2: What-if
  const [params, setParams] = useState<ScenarioParams>({
    price_delta_pct: 0,
    cost_delta_pct: 0,
    volume_delta_pct: 0,
    subsidy_delta_pct: 0,
  });
  const [whatIf, setWhatIf] = useState<SimulationWhatIfResponse | null>(null);
  const [whatIfLoading, setWhatIfLoading] = useState(false);
  const whatIfTimer = useRef<number | null>(null);

  // Tab 3: Optimize
  const [strategy, setStrategy] = useState<string>(strategies[0]?.key ?? "max_breakeven");
  const [budgetK, setBudgetK] = useState<string>("500000");
  const [capK, setCapK] = useState<string>("");
  const [distributeRemainder, setDistributeRemainder] = useState<boolean>(false);
  const [optResult, setOptResult] = useState<SimulationOptimizeResponse | null>(null);
  const [optLoading, setOptLoading] = useState(false);

  // Load scopes for active year
  useEffect(() => {
    api
      .getSimulationScopes(Number(year))
      .then((res) => {
        setScopes(res);
        const suggested =
          res.default_budget_k > 0
            ? res.default_budget_k
            : res.total_deficit_k > 0
              ? res.total_deficit_k
              : 100000;
        setBudgetK(String(Math.round(suggested)));
      })
      .catch((err) => {
        showToast(err instanceof Error ? err.message : "Ошибка загрузки фильтров", "error");
      });
  }, [year, showToast]);

  const scopeValueOptions = useMemo(() => {
    if (!scopes) return [];
    if (scopeLevel === "Зона") return scopes.zones;
    if (scopeLevel === "Район") return scopes.raions;
    if (scopeLevel === "Хозяйство") return scopes.farms;
    return [];
  }, [scopes, scopeLevel]);

  useEffect(() => {
    if (scopeLevel === "Весь край") {
      setScopeValue("");
    } else if (scopeValueOptions.length > 0 && !scopeValueOptions.includes(scopeValue)) {
      setScopeValue(scopeValueOptions[0]);
    }
  }, [scopeLevel, scopeValueOptions, scopeValue]);

  const effectiveScopeValue = scopeLevel === "Весь край" ? null : scopeValue || null;

  // Load Payback analysis
  const loadPayback = useCallback(() => {
    if (scopeLevel !== "Весь край" && !effectiveScopeValue) return;
    setPaybackLoading(true);
    api
      .analyzeSimulation({
        year: Number(year),
        scope_level: scopeLevel,
        scope_value: effectiveScopeValue,
      })
      .then((res) => setPayback(res))
      .catch((err) => {
        showToast(err instanceof Error ? err.message : "Ошибка расчёта окупаемости", "error");
      })
      .finally(() => setPaybackLoading(false));
  }, [year, scopeLevel, effectiveScopeValue, showToast]);

  useEffect(() => {
    if (subTab === "payback") {
      loadPayback();
    }
  }, [subTab, loadPayback]);

  // Debounced What-If
  const runWhatIfNow = useCallback(
    (p: ScenarioParams) => {
      if (scopeLevel !== "Весь край" && !effectiveScopeValue) return;
      setWhatIfLoading(true);
      api
        .runWhatIf({
          year: Number(year),
          scope_level: scopeLevel,
          scope_value: effectiveScopeValue,
          ...p,
        })
        .then((res) => setWhatIf(res))
        .catch((err) => {
          showToast(err instanceof Error ? err.message : "Ошибка моделирования", "error");
        })
        .finally(() => setWhatIfLoading(false));
    },
    [year, scopeLevel, effectiveScopeValue, showToast]
  );

  useEffect(() => {
    if (subTab !== "whatif") return;
    if (whatIfTimer.current) window.clearTimeout(whatIfTimer.current);
    whatIfTimer.current = window.setTimeout(() => {
      runWhatIfNow(params);
    }, 200);
    return () => {
      if (whatIfTimer.current) window.clearTimeout(whatIfTimer.current);
    };
  }, [subTab, params, runWhatIfNow]);

  // Optimization submit
  const handleOptimize = async (e?: React.FormEvent) => {
    e?.preventDefault();
    const bVal = Number(budgetK.replace(",", "."));
    if (!Number.isFinite(bVal) || bVal < 0) {
      showToast("Укажите корректный бюджет господдержки", "warning");
      return;
    }
    let cVal: number | null = null;
    if (capK.trim() !== "") {
      const parsedCap = Number(capK.replace(",", "."));
      if (!Number.isFinite(parsedCap) || parsedCap < 0) {
        showToast("Укажите корректный лимит на хозяйство", "warning");
        return;
      }
      cVal = parsedCap;
    }

    setOptLoading(true);
    try {
      const res = await api.optimizeSubsidies({
        year: Number(year),
        scope_level: scopeLevel,
        scope_value: effectiveScopeValue,
        strategy,
        budget_k: bVal,
        per_farm_cap_k: cVal,
        distribute_remainder: distributeRemainder,
      });
      setOptResult(res);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Ошибка оптимизации", "error");
    } finally {
      setOptLoading(false);
    }
  };

  // ==================== Charts ====================

  const paybackProfitChartOption = useMemo<EChartsOption>(() => {
    if (!payback) return {};
    const sorted = [...payback.farms]
      .sort((a, b) => a.profit_with_sub_k - b.profit_with_sub_k)
      .slice(0, 15);
    return {
      ...baseChartOptions(),
      grid: { top: 24, right: 24, bottom: 24, left: 16, containLabel: true },
      tooltip: {
        ...baseChartOptions().tooltip,
        trigger: "axis",
        axisPointer: { type: "shadow" },
        valueFormatter: (v) => `${formatNumber(Number(v), 1)} тыс. ₽`,
      },
      legend: { top: 0, right: 12, textStyle: { color: "#4E5D55", fontSize: 12 } },
      xAxis: {
        type: "value",
        axisLabel: { ...AXIS_LABEL_STYLE, formatter: (v: number) => formatNumber(v, 0) },
        splitLine: SPLIT_LINE_STYLE,
      },
      yAxis: {
        type: "category",
        data: sorted.map((f) => f.org_name ?? f.record?.org_name ?? "—"),
        axisLine: AXIS_LINE_STYLE,
        axisLabel: { ...AXIS_LABEL_STYLE, width: 150, overflow: "truncate" },
      },
      series: [
        {
          name: "Прибыль без субсидий",
          type: "bar",
          data: sorted.map((f) => f.profit_no_sub_k),
          itemStyle: { color: "#64746B", borderRadius: [0, 3, 3, 0] },
        },
        {
          name: "Прибыль с субсидиями",
          type: "bar",
          data: sorted.map((f) => f.profit_with_sub_k),
          itemStyle: { color: "#1B5E3F", borderRadius: [0, 3, 3, 0] },
        },
      ],
    };
  }, [payback]);

  const paybackStatusChartOption = useMemo<EChartsOption>(() => {
    if (!payback) return {};
    const s = payback.summary;
    const data = [
      { name: "Устойчиво прибыльное", value: s.sustainable_count },
      { name: "Зависимо от субсидий", value: s.dependent_count },
      { name: "Убыточное", value: s.loss_count },
      { name: "Нет реализации", value: s.inactive_count },
    ].filter((d) => d.value > 0);

    const total = data.reduce((acc, d) => acc + d.value, 0);
    return {
      ...baseChartOptions(),
      tooltip: {
        ...baseChartOptions().tooltip,
        trigger: "item",
        formatter: (p: unknown) => {
          const item = p as { name: string; value: number; percent: number };
          return `<strong>${item.name}</strong><br/>Хозяйств: ${item.value} (${item.percent}%)`;
        },
      },
      legend: {
        bottom: 0,
        icon: "circle",
        itemWidth: 9,
        itemHeight: 9,
        textStyle: { color: "#4E5D55", fontSize: 12 },
      },
      series: [
        {
          type: "pie",
          radius: ["52%", "74%"],
          center: ["50%", "44%"],
          avoidLabelOverlap: true,
          itemStyle: { borderColor: "#FFFFFF", borderWidth: 2 },
          label: {
            show: true,
            position: "center",
            formatter: () => `{total|${total}}\n{sub|хозяйств}`,
            rich: {
              total: { fontSize: 22, fontWeight: 700, color: "#16201B", lineHeight: 26 },
              sub: { fontSize: 12, color: "#7D8A82", lineHeight: 16 },
            },
          },
          data: data.map((d) => ({
            ...d,
            itemStyle: { color: STATUS_COLOR_MAP[d.name] ?? "#64746B" },
          })),
        },
      ],
    };
  }, [payback]);

  const whatIfChartOption = useMemo<EChartsOption>(() => {
    if (!whatIf) return {};
    const b = whatIf.base.summary;
    const sc = whatIf.scenario.summary;
    return {
      ...baseChartOptions(),
      tooltip: {
        ...baseChartOptions().tooltip,
        trigger: "axis",
        axisPointer: { type: "shadow" },
        valueFormatter: (v) => `${formatNumber(Number(v), 1)} млн ₽`,
      },
      legend: { top: 0, right: 12, textStyle: { color: "#4E5D55", fontSize: 12 } },
      xAxis: {
        type: "category",
        data: ["Выручка", "Полная себестоимость", "Субсидии", "Прибыль с субс."],
        axisLine: AXIS_LINE_STYLE,
        axisLabel: AXIS_LABEL_STYLE,
      },
      yAxis: {
        type: "value",
        name: "млн ₽",
        axisLabel: { ...AXIS_LABEL_STYLE, formatter: (v: number) => formatNumber(v, 0) },
        splitLine: SPLIT_LINE_STYLE,
      },
      series: [
        {
          name: "База",
          type: "bar",
          barMaxWidth: 34,
          itemStyle: { color: "#64746B", borderRadius: [4, 4, 0, 0] },
          data: [
            b.total_revenue_k / 1000,
            b.total_cost_k / 1000,
            b.total_subsidy_k / 1000,
            b.profit_with_sub_k / 1000,
          ],
        },
        {
          name: "Сценарий",
          type: "bar",
          barMaxWidth: 34,
          itemStyle: { color: "#1B5E3F", borderRadius: [4, 4, 0, 0] },
          data: [
            sc.total_revenue_k / 1000,
            sc.total_cost_k / 1000,
            sc.total_subsidy_k / 1000,
            sc.profit_with_sub_k / 1000,
          ],
        },
      ],
    };
  }, [whatIf]);

  const optChartOption = useMemo<EChartsOption>(() => {
    if (!optResult) return {};
    const topRows = [...optResult.rows]
      .sort((a, b) => b.opt_subsidy_k - a.opt_subsidy_k)
      .slice(0, 15);
    return {
      ...baseChartOptions(),
      grid: { top: 32, right: 20, bottom: 52, left: 56, containLabel: true },
      tooltip: {
        ...baseChartOptions().tooltip,
        trigger: "axis",
        axisPointer: { type: "shadow" },
        valueFormatter: (v) => `${formatNumber(Number(v), 1)} тыс. ₽`,
      },
      legend: { top: 0, right: 12, textStyle: { color: "#4E5D55", fontSize: 12 } },
      xAxis: {
        type: "category",
        data: topRows.map((r) => r.org_name ?? r.record?.org_name ?? "—"),
        axisLine: AXIS_LINE_STYLE,
        axisLabel: { ...AXIS_LABEL_STYLE, rotate: 24, width: 110, overflow: "truncate" },
      },
      yAxis: {
        type: "value",
        name: "тыс. ₽",
        axisLabel: { ...AXIS_LABEL_STYLE, formatter: (v: number) => formatNumber(v, 0) },
        splitLine: SPLIT_LINE_STYLE,
      },
      series: [
        {
          name: "Фактические субсидии",
          type: "bar",
          itemStyle: { color: "#64746B", borderRadius: [4, 4, 0, 0] },
          data: topRows.map((r) => r.fact_subsidy_k),
        },
        {
          name: "Оптимальные субсидии",
          type: "bar",
          itemStyle: { color: "#1B5E3F", borderRadius: [4, 4, 0, 0] },
          data: topRows.map((r) => r.opt_subsidy_k),
        },
      ],
    };
  }, [optResult]);

  // ==================== Table Data ====================

  const paybackRows: TableRow[] = useMemo(() => {
    if (!payback) return [];
    return payback.farms.map((f) => {
      const orgName = f.org_name ?? f.record?.org_name ?? "—";
      const raionName = f.raion_name ?? f.record?.raion_name ?? "—";
      const zonaName = f.zona_name ?? f.record?.zona_name ?? "—";
      const soldCwt = f.sold_cwt ?? f.record?.sold_cwt ?? 0;
      const fullCostK = f.full_cost_k ?? f.record?.full_cost_k ?? 0;
      const revenueK = f.revenue_k ?? f.record?.revenue_k ?? 0;
      const subsidyK = f.subsidy_k ?? f.record?.subsidy_k ?? 0;
      return [
        orgName,
        raionName,
        zonaName,
        Math.round(soldCwt),
        Number(fullCostK.toFixed(1)),
        Number(revenueK.toFixed(1)),
        Number(subsidyK.toFixed(1)),
        Number(f.profit_no_sub_k.toFixed(1)),
        Number(f.profit_with_sub_k.toFixed(1)),
        f.profitability_no_sub_pct !== null ? Number(f.profitability_no_sub_pct.toFixed(1)) : null,
        f.profitability_with_sub_pct !== null ? Number(f.profitability_with_sub_pct.toFixed(1)) : null,
        f.breakeven_price_no_sub !== null ? Number(f.breakeven_price_no_sub.toFixed(0)) : null,
        f.status,
      ];
    });
  }, [payback]);

  const whatIfRows: TableRow[] = useMemo(() => {
    if (!whatIf) return [];
    return whatIf.comparisons.map((c) => [
      c.base.org_name ?? c.base.record?.org_name ?? "—",
      c.base.raion_name ?? c.base.record?.raion_name ?? "—",
      Number(c.base.profit_with_sub_k.toFixed(1)),
      Number(c.scenario.profit_with_sub_k.toFixed(1)),
      Number(c.delta_profit_with_sub_k.toFixed(1)),
      c.base.profitability_with_sub_pct !== null
        ? Number(c.base.profitability_with_sub_pct.toFixed(1))
        : null,
      c.scenario.profitability_with_sub_pct !== null
        ? Number(c.scenario.profitability_with_sub_pct.toFixed(1))
        : null,
      c.delta_prof_with_sub_pct !== null ? Number(c.delta_prof_with_sub_pct.toFixed(1)) : null,
      c.base.status,
      c.scenario.status,
    ]);
  }, [whatIf]);

  const optRows: TableRow[] = useMemo(() => {
    if (!optResult) return [];
    return optResult.rows.map((r) => [
      r.org_name ?? r.record?.org_name ?? "—",
      r.raion_name ?? r.record?.raion_name ?? "—",
      Number(r.fact_subsidy_k.toFixed(1)),
      Number(r.opt_subsidy_k.toFixed(1)),
      Number(r.delta_subsidy_k.toFixed(1)),
      Number(r.fact_profit_k.toFixed(1)),
      Number(r.opt_profit_k.toFixed(1)),
      r.fact_prof_pct !== null ? Number(r.fact_prof_pct.toFixed(1)) : null,
      r.opt_prof_pct !== null ? Number(r.opt_prof_pct.toFixed(1)) : null,
      r.fact_status,
      r.opt_status,
    ]);
  }, [optResult]);

  const activeWarnings = useMemo(() => {
    if (subTab === "payback") return payback?.warnings ?? [];
    if (subTab === "whatif") return whatIf?.warnings ?? [];
    return optResult?.warnings ?? [];
  }, [subTab, payback, whatIf, optResult]);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }} data-testid="simulation-page">
      {/* Shared Scope Filter Bar */}
      <div className="filter-bar" style={{ justifyContent: "space-between" }}>
        <div style={{ display: "flex", alignItems: "flex-end", gap: 14, flexWrap: "wrap", flex: 1 }}>
          <div className="field-group">
            <span className="field-label">Охват моделирования ({year} г.)</span>
            <div className="segmented" role="group" aria-label="Уровень охвата">
              {scopeLevels.map((lvl) => (
                <button
                  key={lvl}
                  type="button"
                  className={`segmented-btn ${scopeLevel === lvl ? "is-active" : ""}`}
                  onClick={() => setScopeLevel(lvl)}
                  data-testid={`sim-scope-${lvl}`}
                >
                  {lvl}
                </button>
              ))}
            </div>
          </div>

          {scopeLevel !== "Весь край" && (
            <div className="field-group" style={{ minWidth: 260, flex: "1 1 260px", maxWidth: 380 }}>
              <label className="field-label" htmlFor="sim-scope-value">
                {scopeLevel}
              </label>
              <select
                id="sim-scope-value"
                className="select"
                value={scopeValue}
                onChange={(e) => setScopeValue(e.target.value)}
                data-testid="sim-scope-value"
              >
                {scopeValueOptions.map((val) => (
                  <option key={val} value={val}>
                    {val}
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>

        {scopes && (
          <div style={{ fontSize: 12.5, color: "#4E5D55", textAlign: "right" }}>
            <div>
              Активных хозяйств в крае: <strong className="tabular">{scopes.active_count}</strong>
            </div>
            <div>
              Совокупный дефицит:{" "}
              <strong className="tabular">{formatCompactCurrencyK(scopes.total_deficit_k)}</strong>
            </div>
          </div>
        )}
      </div>

      {/* Sub-tabs */}
      <div className="subtabs" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={subTab === "payback"}
          className={`subtab-btn ${subTab === "payback" ? "is-active" : ""}`}
          onClick={() => setSubTab("payback")}
          data-testid="sim-tab-payback"
        >
          Окупаемость и субсидии
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={subTab === "whatif"}
          className={`subtab-btn ${subTab === "whatif" ? "is-active" : ""}`}
          onClick={() => setSubTab("whatif")}
          data-testid="sim-tab-whatif"
        >
          Сценарное моделирование
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={subTab === "optimize"}
          className={`subtab-btn ${subTab === "optimize" ? "is-active" : ""}`}
          onClick={() => setSubTab("optimize")}
          data-testid="sim-tab-optimize"
        >
          Оптимизация господдержки
        </button>
      </div>

      {activeWarnings.length > 0 && (
        <div className="alert alert-amber" data-testid="sim-warnings">
          <div className="alert-content">
            <AlertTriangle size={17} className="alert-icon" />
            <div style={{ display: "flex", flexDirection: "column", gap: 3 }}>
              {activeWarnings.map((w, i) => (
                <span key={i}>{w}</span>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* ==================== TAB 1: Окупаемость и субсидии ==================== */}
      {subTab === "payback" && (
        <>
          {paybackLoading && (
            <div className="loading-box">
              <div className="spinner" />
              <span>Расчёт окупаемости...</span>
            </div>
          )}

          {payback && !paybackLoading && (
            <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
              <section className="kpi-grid">
                <KpiCard
                  label="Прибыль без субсидий"
                  value={formatCompactCurrencyK(payback.summary.profit_no_sub_k)}
                  footnote={`Окупаемость: ${
                    payback.summary.cost_recovery_no_sub !== null
                      ? formatNumber(payback.summary.cost_recovery_no_sub, 2)
                      : "—"
                  }`}
                />
                <KpiCard
                  label="Прибыль с субсидиями"
                  value={formatCompactCurrencyK(payback.summary.profit_with_sub_k)}
                  footnote={`Субсидии: ${formatCompactCurrencyK(payback.summary.total_subsidy_k)}`}
                />
                <KpiCard
                  label="Рентабельность (с / без субс.)"
                  value={formatPercent(payback.summary.profitability_with_sub_pct, 1)}
                  footnote={`Без субс.: ${formatPercent(payback.summary.profitability_no_sub_pct, 1)}`}
                />
                <KpiCard
                  label="Цена безубыточности"
                  value={formatNumber(payback.summary.breakeven_price_with_sub, 0)}
                  unit="₽/ц"
                  footnote={`Ср. цена: ${formatNumber(payback.summary.avg_price_per_cwt, 0)} ₽/ц`}
                />
                <KpiCard
                  label="Финансовый профиль"
                  value={`${payback.summary.sustainable_count} / ${payback.summary.dependent_count} / ${payback.summary.loss_count}`}
                  footnote="Устойч. / Завис. / Убыт."
                />
              </section>

              <section className="grid-2">
                <div className="card">
                  <div className="card-header">
                    <div>
                      <h3 className="card-title">Прибыль хозяйств (до и после субсидий)</h3>
                      <p className="card-subtitle">Нижние 15 хозяйств по прибыли с субсидиями</p>
                    </div>
                  </div>
                  <EChartBox option={paybackProfitChartOption} height={320} />
                </div>

                <div className="card">
                  <div className="card-header">
                    <div>
                      <h3 className="card-title">Структура финансовой устойчивости</h3>
                      <p className="card-subtitle">Зависимость хозяйств выборки от господдержки</p>
                    </div>
                  </div>
                  <EChartBox option={paybackStatusChartOption} height={320} />
                </div>
              </section>

              <DataTable
                columns={[
                  "Хозяйство",
                  "Район",
                  "Зона",
                  "Реализ. (ц)",
                  "Себест. (тыс. ₽)",
                  "Выручка (тыс. ₽)",
                  "Субсидии (тыс. ₽)",
                  "Прибыль б/с (тыс. ₽)",
                  "Прибыль с/с (тыс. ₽)",
                  "Рент. б/с (%)",
                  "Рент. с/с (%)",
                  "Порог б/у (₽/ц)",
                  "Статус",
                ]}
                rows={paybackRows}
                exportFilename={`payback_${year}.xlsx`}
                exportHeaderLines={[`Окупаемость и субсидии (${year} г., ${scopeLevel})`]}
                selectable={false}
                renderCell={(col, val) => {
                  if (col === "Хозяйство" && val && String(val) !== "—") {
                    const name = String(val);
                    return (
                      <button
                        type="button"
                        className="farm-link-btn"
                        onClick={(e) => {
                          e.stopPropagation();
                          setSelectedFarm(name);
                        }}
                        title="Открыть профиль хозяйства за 2022–2024 гг."
                      >
                        {name}
                      </button>
                    );
                  }
                  if (col === "Статус") return <StatusBadge status={String(val ?? "")} />;
                  return undefined;
                }}
                testId="sim-payback-table"
              />
            </div>
          )}
        </>
      )}

      {/* ==================== TAB 2: Сценарное моделирование ==================== */}
      {subTab === "whatif" && (
        <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
          <div className="card" style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 10 }}>
              <div>
                <h2 className="card-title">Рычаги сценария показателей</h2>
                <p className="card-subtitle">
                  Сценарное моделирование и стресс-тестирование: изменяйте параметры в реальном времени или используйте готовый стресс-пресет
                </p>
              </div>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                {presets.map((pr) => (
                  <button
                    key={pr.name}
                    type="button"
                    className={`btn btn-sm ${pr.name === "Сброс" ? "btn-ghost" : "btn-soft"}`}
                    onClick={() => setParams(pr.params)}
                    data-testid={`sim-preset-${pr.name}`}
                  >
                    {pr.name === "Сброс" && <RotateCcw size={13} />}
                    {pr.name}
                  </button>
                ))}
              </div>
            </div>

            <div className="form-grid-2">
              <div className="slider-row">
                <div className="slider-header">
                  <span>Цена реализации молока</span>
                  <span className="slider-val">
                    {params.price_delta_pct > 0 ? `+${params.price_delta_pct}%` : `${params.price_delta_pct}%`}
                  </span>
                </div>
                <input
                  type="range"
                  min={-50}
                  max={50}
                  step={1}
                  className="range-input"
                  value={params.price_delta_pct}
                  onChange={(e) =>
                    setParams((p) => ({ ...p, price_delta_pct: Number(e.target.value) }))
                  }
                  data-testid="sim-slider-price"
                />
              </div>

              <div className="slider-row">
                <div className="slider-header">
                  <span>Полная себестоимость</span>
                  <span className="slider-val">
                    {params.cost_delta_pct > 0 ? `+${params.cost_delta_pct}%` : `${params.cost_delta_pct}%`}
                  </span>
                </div>
                <input
                  type="range"
                  min={-50}
                  max={50}
                  step={1}
                  className="range-input"
                  value={params.cost_delta_pct}
                  onChange={(e) =>
                    setParams((p) => ({ ...p, cost_delta_pct: Number(e.target.value) }))
                  }
                  data-testid="sim-slider-cost"
                />
              </div>

              <div className="slider-row">
                <div className="slider-header">
                  <span>Объём реализации</span>
                  <span className="slider-val">
                    {params.volume_delta_pct > 0 ? `+${params.volume_delta_pct}%` : `${params.volume_delta_pct}%`}
                  </span>
                </div>
                <input
                  type="range"
                  min={-50}
                  max={50}
                  step={1}
                  className="range-input"
                  value={params.volume_delta_pct}
                  onChange={(e) =>
                    setParams((p) => ({ ...p, volume_delta_pct: Number(e.target.value) }))
                  }
                  data-testid="sim-slider-volume"
                />
              </div>

              <div className="slider-row">
                <div className="slider-header">
                  <span>Государственная поддержка</span>
                  <span className="slider-val">
                    {params.subsidy_delta_pct > 0
                      ? `+${params.subsidy_delta_pct}%`
                      : `${params.subsidy_delta_pct}%`}
                  </span>
                </div>
                <input
                  type="range"
                  min={-100}
                  max={100}
                  step={5}
                  className="range-input"
                  value={params.subsidy_delta_pct}
                  onChange={(e) =>
                    setParams((p) => ({ ...p, subsidy_delta_pct: Number(e.target.value) }))
                  }
                  data-testid="sim-slider-subsidy"
                />
              </div>
            </div>
          </div>

          {whatIf && (
            <>
              <section className="kpi-grid-4">
                {(() => {
                  const b = whatIf.base.summary;
                  const sc = whatIf.scenario.summary;
                  const dProfK = sc.profit_with_sub_k - b.profit_with_sub_k;
                  const dProfPct =
                    sc.profitability_with_sub_pct !== null && b.profitability_with_sub_pct !== null
                      ? sc.profitability_with_sub_pct - b.profitability_with_sub_pct
                      : null;
                  const dBreakeven =
                    sc.sustainable_count +
                    sc.dependent_count -
                    (b.sustainable_count + b.dependent_count);
                  const dSafety =
                    sc.safety_margin_with_sub_pct !== null && b.safety_margin_with_sub_pct !== null
                      ? sc.safety_margin_with_sub_pct - b.safety_margin_with_sub_pct
                      : null;

                  const profitDelta = formatDelta(dProfK / 1000, 1, " млн ₽");
                  const profDelta = formatDelta(dProfPct, 1, " п.п.");
                  const beDelta = formatDelta(dBreakeven, 0, " хоз.");
                  const safDelta = formatDelta(dSafety, 1, " п.п.");

                  return (
                    <>
                      <KpiCard
                        label="Прибыль по сценарию"
                        value={formatCompactCurrencyK(sc.profit_with_sub_k)}
                        deltaText={profitDelta.text}
                        deltaTone={profitDelta.tone}
                        footnote={`База: ${formatCompactCurrencyK(b.profit_with_sub_k)}`}
                      />
                      <KpiCard
                        label="Рентабельность с субсидиями"
                        value={formatPercent(sc.profitability_with_sub_pct, 1)}
                        deltaText={profDelta.text}
                        deltaTone={profDelta.tone}
                        footnote={`База: ${formatPercent(b.profitability_with_sub_pct, 1)}`}
                      />
                      <KpiCard
                        label="Безубыточных хозяйств"
                        value={`${sc.sustainable_count + sc.dependent_count}`}
                        unit={`из ${sc.farm_count}`}
                        deltaText={beDelta.text}
                        deltaTone={beDelta.tone}
                        footnote={`Убыточных: ${sc.loss_count}`}
                      />
                      <KpiCard
                        label="Запас фин. прочности"
                        value={formatPercent(sc.safety_margin_with_sub_pct, 1)}
                        deltaText={safDelta.text}
                        deltaTone={safDelta.tone}
                        footnote={whatIfLoading ? "Обновление..." : undefined}
                      />
                    </>
                  );
                })()}
              </section>

              <div className="card">
                <div className="card-header">
                  <div>
                    <h3 className="card-title">Сравнение финансовых потоков: База vs Сценарий</h3>
                    <p className="card-subtitle">Агрегированные показатели по выбранной совокупности</p>
                  </div>
                </div>
                <EChartBox option={whatIfChartOption} height={290} testId="sim-whatif-chart" />
              </div>

              <DataTable
                columns={[
                  "Хозяйство",
                  "Район",
                  "База прибыль (тыс. ₽)",
                  "Сцен. прибыль (тыс. ₽)",
                  "Δ Прибыль (тыс. ₽)",
                  "База рент. (%)",
                  "Сцен. рент. (%)",
                  "Δ Рент. (п.п.)",
                  "Статус (база)",
                  "Статус (сцен.)",
                ]}
                rows={whatIfRows}
                exportFilename={`whatif_${year}.xlsx`}
                exportHeaderLines={[`Сценарное моделирование (${year} г., ${scopeLevel})`]}
                selectable={false}
                renderCell={(col, val) => {
                  if (col === "Хозяйство" && val && String(val) !== "—") {
                    const name = String(val);
                    return (
                      <button
                        type="button"
                        className="farm-link-btn"
                        onClick={(e) => {
                          e.stopPropagation();
                          setSelectedFarm(name);
                        }}
                        title="Открыть профиль хозяйства за 2022–2024 гг."
                      >
                        {name}
                      </button>
                    );
                  }
                  if (col.startsWith("Статус")) return <StatusBadge status={String(val ?? "")} />;
                  return undefined;
                }}
                testId="sim-whatif-table"
              />
            </>
          )}
        </div>
      )}

      {/* ==================== TAB 3: Оптимизация господдержки ==================== */}
      {subTab === "optimize" && (
        <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
          <form className="card" onSubmit={handleOptimize} style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            <div>
              <h2 className="card-title">Математическая оптимизация распределения субсидий</h2>
              <p className="card-subtitle">
                Линейное и смешанно-целочисленное программирование (MILP / LP / Пропорционально)
              </p>
            </div>

            <div className="field-group">
              <span className="field-label">Целевая стратегия</span>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                {strategies.map((st) => (
                  <button
                    key={st.key}
                    type="button"
                    className={`chip ${strategy === st.key ? "is-active" : ""}`}
                    onClick={() => setStrategy(st.key)}
                    data-testid={`sim-strategy-${st.key}`}
                  >
                    {st.label}
                  </button>
                ))}
              </div>
            </div>

            <div style={{ display: "flex", alignItems: "flex-end", gap: 14, flexWrap: "wrap" }}>
              <div className="field-group" style={{ width: 220 }}>
                <label className="field-label" htmlFor="opt-budget-input">
                  Бюджет господдержки (тыс. ₽)
                </label>
                <input
                  id="opt-budget-input"
                  type="number"
                  step="any"
                  min={0}
                  required
                  className="input"
                  value={budgetK}
                  onChange={(e) => setBudgetK(e.target.value)}
                  data-testid="sim-opt-budget"
                />
              </div>

              <div className="field-group" style={{ width: 220 }}>
                <label className="field-label" htmlFor="opt-cap-input">
                  Лимит на 1 хозяйство (тыс. ₽)
                </label>
                <input
                  id="opt-cap-input"
                  type="number"
                  step="any"
                  min={0}
                  placeholder="Без ограничения"
                  className="input"
                  value={capK}
                  onChange={(e) => setCapK(e.target.value)}
                  data-testid="sim-opt-cap"
                />
              </div>

              {strategy === "max_breakeven" && (
                <label
                  style={{
                    display: "inline-flex",
                    alignItems: "center",
                    gap: 7,
                    height: 36,
                    cursor: "pointer",
                    fontSize: 13,
                    color: "#4E5D55",
                  }}
                >
                  <input
                    type="checkbox"
                    checked={distributeRemainder}
                    onChange={(e) => setDistributeRemainder(e.target.checked)}
                    data-testid="sim-opt-remainder"
                  />
                  Дораспределить остаток бюджета пропорционально реализации
                </label>
              )}

              <button
                type="submit"
                className="btn btn-primary"
                disabled={optLoading}
                data-testid="sim-opt-run"
              >
                <Play size={15} />
                {optLoading ? "Оптимизация..." : "Оптимизировать распределение"}
              </button>
            </div>
          </form>

          {optResult && (
            <>
              <div
                className={`alert ${optResult.solver_success ? "alert-brand" : "alert-amber"}`}
                data-testid="sim-opt-status"
              >
                <div className="alert-content">
                  <CheckCircle2 size={17} className="alert-icon" />
                  <span>{optResult.status_message}</span>
                </div>
              </div>

              <section className="kpi-grid-4">
                <KpiCard
                  label="Распределено бюджета"
                  value={formatCompactCurrencyK(optResult.allocated_budget_k)}
                  footnote={`Остаток: ${formatCompactCurrencyK(optResult.unspent_budget_k)}`}
                />
                <KpiCard
                  label="Безубыточных хозяйств"
                  value={`${optResult.opt_summary.sustainable_count + optResult.opt_summary.dependent_count}`}
                  unit={`из ${optResult.opt_summary.farm_count}`}
                  footnote={`Факт: ${optResult.fact_summary.sustainable_count + optResult.fact_summary.dependent_count}`}
                />
                <KpiCard
                  label="Мин. рентабельность"
                  value={formatPercent(optResult.opt_min_prof_pct, 1)}
                  footnote={`Факт: ${formatPercent(optResult.fact_min_prof_pct, 1)}`}
                />
                <KpiCard
                  label="Совокупная прибыль"
                  value={formatCompactCurrencyK(optResult.opt_summary.profit_with_sub_k)}
                  footnote={`Факт: ${formatCompactCurrencyK(optResult.fact_summary.profit_with_sub_k)}`}
                />
              </section>

              <div className="card">
                <div className="card-header">
                  <div>
                    <h3 className="card-title">Фактические vs оптимальные субсидии (топ-15 получателей)</h3>
                    <p className="card-subtitle">Сравнение распределения бюджетных средств по хозяйствам</p>
                  </div>
                </div>
                <EChartBox option={optChartOption} height={310} testId="sim-opt-chart" />
              </div>

              <DataTable
                columns={[
                  "Хозяйство",
                  "Район",
                  "Факт субс. (тыс. ₽)",
                  "Опт. субс. (тыс. ₽)",
                  "Δ Субс. (тыс. ₽)",
                  "Факт приб. (тыс. ₽)",
                  "Опт. приб. (тыс. ₽)",
                  "Факт рент. (%)",
                  "Опт. рент. (%)",
                  "Факт статус",
                  "Опт. статус",
                ]}
                rows={optRows}
                exportFilename={`optimization_${optResult.strategy}_${year}.xlsx`}
                exportHeaderLines={[optResult.status_message]}
                selectable={false}
                renderCell={(col, val) => {
                  if (col === "Хозяйство" && val && String(val) !== "—") {
                    const name = String(val);
                    return (
                      <button
                        type="button"
                        className="farm-link-btn"
                        onClick={(e) => {
                          e.stopPropagation();
                          setSelectedFarm(name);
                        }}
                        title="Открыть профиль хозяйства за 2022–2024 гг."
                      >
                        {name}
                      </button>
                    );
                  }
                  if (col.endsWith("статус")) return <StatusBadge status={String(val ?? "")} />;
                  return undefined;
                }}
                testId="sim-opt-table"
              />
            </>
          )}

          {!optResult && !optLoading && (
            <div className="card empty-state">
              <div className="empty-state-title">Задайте параметры бюджета и запустите оптимизацию</div>
              <span>
                Выберите одну из трёх стратегий, укажите доступный объём субсидий и при
                необходимости лимит на одно хозяйство.
              </span>
            </div>
          )}
        </div>
      )}

      <FarmProfileModal orgName={selectedFarm} onClose={() => setSelectedFarm(null)} />
    </div>
  );
};

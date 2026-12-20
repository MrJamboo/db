import React, { useEffect, useMemo, useState } from "react";
import type { EChartsOption } from "echarts";
import { AlertTriangle, Info, RefreshCw } from "lucide-react";
import { api } from "../api/client";
import type { OverviewKpiItem, OverviewResponse, TableRow } from "../api/types";
import { DataTable } from "../components/DataTable";
import { EChartBox } from "../components/EChartBox";
import { FarmProfileModal } from "../components/FarmProfileModal";
import { KpiCard } from "../components/KpiCard";
import { StatusBadge } from "../components/StatusBadge";
import {
  AGRARIAN_PALETTE,
  AXIS_LABEL_STYLE,
  AXIS_LINE_STYLE,
  SPLIT_LINE_STYLE,
  STATUS_COLOR_MAP,
  baseChartOptions,
} from "../lib/chartTheme";
import {
  formatCompactCurrencyK,
  formatDelta,
  formatInteger,
  formatNumber,
  isFiniteNumber,
} from "../lib/format";

interface OverviewPageProps {
  year: string;
  onFarmCountKnown?: (count: number) => void;
}

interface NormalizedKpi {
  key: string;
  label: string;
  value: string;
  unit?: string;
  deltaText?: string;
  deltaTone: "positive" | "negative" | "neutral";
  footnote?: string;
}

function asNum(v: unknown): number | null {
  return typeof v === "number" && Number.isFinite(v) ? v : null;
}

function normalizeKpis(data: OverviewResponse): NormalizedKpi[] {
  const raw = data.kpis;
  if (Array.isArray(raw)) {
    return raw.slice(0, 5).map((item: OverviewKpiItem, idx) => {
      const decimals = item.decimals ?? (item.unit === "%" ? 1 : 0);
      const valStr = isFiniteNumber(item.value)
        ? decimals === 0
          ? formatInteger(item.value)
          : formatNumber(item.value, decimals)
        : "—";
      const deltaVal = asNum(item.delta) ?? asNum(item.delta_pct);
      const suffix = item.delta_pct !== undefined && item.delta === undefined ? "%" : "";
      const d = deltaVal !== null ? formatDelta(deltaVal, 1, suffix) : null;
      return {
        key: item.key ?? String(idx),
        label: item.label ?? item.title ?? `Показатель ${idx + 1}`,
        value: valStr,
        unit: item.unit,
        deltaText: d ? `${d.text} г/г` : undefined,
        deltaTone: d ? d.tone : "neutral",
      };
    });
  }

  const obj = (raw && typeof raw === "object" ? raw : data) as Record<string, unknown>;
  const deltas = data.deltas;
  const prevLabel = deltas?.prev_year ? `к ${deltas.prev_year} г.` : "г/г";

  const getNum = (...keys: string[]): number | null => {
    for (const k of keys) {
      const v = obj[k];
      if (typeof v === "number" && Number.isFinite(v)) return v;
      if (v && typeof v === "object" && "value" in v) {
        const inner = (v as { value: unknown }).value;
        if (typeof inner === "number" && Number.isFinite(inner)) return inner;
      }
    }
    return null;
  };

  const orgCount = getNum("org_count", "farm_count", "active_count");
  const activeCount = getNum("active_count", "farm_count");
  const herd = getNum("total_herd", "herd_count");
  const milk = getNum("total_produced_cwt", "total_milk_cwt", "produced_cwt");
  const avgYield = getNum("avg_yield_kg", "avg_yield");
  const prof = getNum("profitability_with_sub_pct", "profitability_pct");
  const sub = getNum("total_subsidy_k", "subsidy_k");

  const mkDelta = (pct: number | null | undefined, suffix = "%", customLabel?: string) => {
    if (!isFiniteNumber(pct)) return { text: undefined, tone: "neutral" as const };
    const d = formatDelta(pct, 1, suffix);
    return { text: `${d.text} ${customLabel ?? prevLabel}`, tone: d.tone };
  };

  const dHerd = mkDelta(deltas?.herd_pct);
  const dMilk = mkDelta(deltas?.produced_pct);
  const dYield = mkDelta(deltas?.yield_pct);
  const useNoSubDelta =
    deltas?.profit_comparable_basis === "no_sub" && isFiniteNumber(deltas?.profit_no_sub_pct);
  const noSubPrevLabel = deltas?.prev_year
    ? `к ${deltas.prev_year} (без субс.)`
    : "(без субс.)";
  const dProfit = useNoSubDelta
    ? mkDelta(deltas?.profit_no_sub_pct, "%", noSubPrevLabel)
    : mkDelta(deltas?.profit_with_sub_pct);

  return [
    {
      key: "orgs",
      label: "Хозяйств в отчётности",
      value: formatInteger(orgCount),
      unit: "орг.",
      deltaTone: "neutral",
      footnote: activeCount !== null ? `Активных в молочном стаде: ${activeCount}` : undefined,
    },
    {
      key: "herd",
      label: "Поголовье молочного стада",
      value: formatInteger(herd),
      unit: "гол.",
      deltaText: dHerd.text,
      deltaTone: dHerd.tone,
    },
    {
      key: "milk",
      label: "Валовое производство молока",
      value: formatNumber(milk, 0),
      unit: "ц",
      deltaText: dMilk.text,
      deltaTone: dMilk.tone,
    },
    {
      key: "yield",
      label: "Среднегодовой удой на 1 корову",
      value: formatNumber(avgYield, 0),
      unit: "кг/гол.",
      deltaText: dYield.text,
      deltaTone: dYield.tone,
    },
    {
      key: "prof",
      label: "Валовая рентабельность (с субс.)",
      value: formatNumber(prof, 1),
      unit: "%",
      deltaText: dProfit.text,
      deltaTone: dProfit.tone,
      footnote:
        sub !== null && sub > 0
          ? `Субсидии: ${formatCompactCurrencyK(sub)}`
          : "Субсидии = 0 ₽",
    },
  ];
}

interface TrendMetricSpec {
  id: string;
  label: string;
  keys: string[];
  unit: string;
}

const TREND_METRICS: TrendMetricSpec[] = [
  { id: "milk", label: "Производство молока", keys: ["total_produced_cwt", "total_milk_cwt", "produced_cwt"], unit: "ц" },
  { id: "yield", label: "Средний удой", keys: ["avg_yield_kg", "avg_yield", "yield_kg"], unit: "кг/гол." },
  { id: "herd", label: "Поголовье", keys: ["total_herd", "herd_count"], unit: "гол." },
  {
    id: "prof",
    label: "Рентабельность",
    keys: ["profitability_with_sub_pct", "profitability_pct"],
    unit: "%",
  },
  { id: "subsidy", label: "Господдержка", keys: ["total_subsidy_k", "subsidy_k"], unit: "тыс. ₽" },
];

export const OverviewPage: React.FC<OverviewPageProps> = ({ year, onFarmCountKnown }) => {
  const [data, setData] = useState<OverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [trendMetric, setTrendMetric] = useState<string>("milk");
  const [zoneMetric, setZoneMetric] = useState<string>("produced_cwt");
  const [selectedFarm, setSelectedFarm] = useState<string | null>(null);

  const loadData = () => {
    setLoading(true);
    setError(null);
    api
      .getOverview(year)
      .then((res) => {
        setData(res);
        if (onFarmCountKnown) {
          const count = res.farm_count ?? res.org_count ?? res.active_count ?? null;
          if (typeof count === "number") {
            onFarmCountKnown(count);
          } else if (Array.isArray(res.kpis) && res.kpis[0] && isFiniteNumber(res.kpis[0].value)) {
            onFarmCountKnown(res.kpis[0].value);
          }
        }
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Не удалось загрузить сводку");
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [year]);

  const kpis = useMemo(() => (data ? normalizeKpis(data) : []), [data]);

  const trendOption = useMemo<EChartsOption>(() => {
    if (!data) return {};
    const spec = TREND_METRICS.find((m) => m.id === trendMetric) ?? TREND_METRICS[0];
    let years: string[] = [];
    let values: number[] = [];

    if (Array.isArray(data.trends)) {
      years = data.trends.map((row) => String(row.year ?? row.god ?? ""));
      values = data.trends.map((row) => {
        for (const k of spec.keys) {
          const val = row[k];
          if (typeof val === "number" && Number.isFinite(val)) return val;
        }
        return 0;
      });
    } else if (data.trends && typeof data.trends === "object") {
      years = (data.trends.years ?? []).map(String);
      const series = data.trends.series ?? {};
      for (const k of spec.keys) {
        if (Array.isArray(series[k])) {
          values = series[k];
          break;
        }
      }
    }

    return {
      ...baseChartOptions(),
      tooltip: {
        ...baseChartOptions().tooltip,
        trigger: "axis",
        valueFormatter: (val) => `${formatNumber(Number(val), 1)} ${spec.unit}`,
      },
      xAxis: {
        type: "category",
        data: years,
        axisLine: AXIS_LINE_STYLE,
        axisLabel: AXIS_LABEL_STYLE,
      },
      yAxis: {
        type: "value",
        name: spec.unit,
        nameTextStyle: { color: "#7D8A82", fontSize: 11 },
        axisLabel: {
          ...AXIS_LABEL_STYLE,
          formatter: (val: number) => formatNumber(val, 0),
        },
        splitLine: SPLIT_LINE_STYLE,
      },
      series: [
        {
          name: spec.label,
          type: "line",
          smooth: 0.25,
          symbolSize: 8,
          data: values,
          lineStyle: { width: 3, color: "#1B5E3F" },
          itemStyle: { color: "#1B5E3F", borderWidth: 2, borderColor: "#FFFFFF" },
          areaStyle: {
            color: {
              type: "linear",
              x: 0,
              y: 0,
              x2: 0,
              y2: 1,
              colorStops: [
                { offset: 0, color: "rgba(27, 94, 63, 0.16)" },
                { offset: 1, color: "rgba(27, 94, 63, 0.01)" },
              ],
            },
          },
        },
      ],
    };
  }, [data, trendMetric]);

  const zoneOption = useMemo<EChartsOption>(() => {
    if (!data || !Array.isArray(data.zones)) return {};
    const metricMap: Record<string, { label: string; keys: string[]; unit: string }> = {
      produced_cwt: { label: "Производство молока (ц)", keys: ["total_produced_cwt", "produced_cwt", "total_milk_cwt"], unit: "ц" },
      avg_yield: { label: "Средний удой (кг/гол.)", keys: ["avg_yield_kg", "avg_yield", "yield_kg"], unit: "кг/гол." },
      profitability: { label: "Рентабельность (%)", keys: ["profitability_with_sub_pct", "profitability_pct"], unit: "%" },
    };
    const spec = metricMap[zoneMetric] ?? metricMap.produced_cwt;

    const pairs = data.zones
      .map((z) => {
        const fullName = String(z.zona ?? z.zona_name ?? z.name ?? z.zone ?? "—");
        const shortName = fullName.replace(/\s+группа районов$/i, "");
        let val = 0;
        for (const k of spec.keys) {
          if (typeof z[k] === "number" && Number.isFinite(z[k])) {
            val = z[k] as number;
            break;
          }
        }
        return { fullName, shortName, val };
      })
      .sort((a, b) => a.val - b.val);

    const fmtAxis = (v: number) => {
      const abs = Math.abs(v);
      if (abs >= 1_000_000) return `${formatNumber(v / 1_000_000, 1)} млн`;
      if (abs >= 10_000) return `${formatNumber(v / 1_000, 0)} тыс.`;
      return formatNumber(v, 0);
    };

    return {
      ...baseChartOptions(),
      grid: { top: 20, right: 28, bottom: 24, left: 12, containLabel: true },
      tooltip: {
        ...baseChartOptions().tooltip,
        trigger: "axis",
        axisPointer: { type: "shadow" },
        formatter: (params: unknown) => {
          const list = Array.isArray(params) ? params : [params];
          const first = list[0] as { dataIndex: number; value: number };
          const row = pairs[first.dataIndex];
          return `<strong>${row?.fullName ?? ""}</strong><br/>${spec.label}: ${formatNumber(Number(first.value), 1)} ${spec.unit}`;
        },
      },
      xAxis: {
        type: "value",
        splitNumber: 4,
        axisLabel: { ...AXIS_LABEL_STYLE, formatter: fmtAxis },
        splitLine: SPLIT_LINE_STYLE,
      },
      yAxis: {
        type: "category",
        data: pairs.map((p) => p.shortName),
        axisLine: AXIS_LINE_STYLE,
        axisLabel: { ...AXIS_LABEL_STYLE, width: 130, overflow: "truncate" },
      },
      series: [
        {
          name: spec.label,
          type: "bar",
          barMaxWidth: 22,
          data: pairs.map((p) => ({
            value: p.val,
            itemStyle: {
              color: p.val >= 0 ? "#1B5E3F" : "#C0392B",
              borderRadius: p.val >= 0 ? [0, 5, 5, 0] : [5, 0, 0, 5],
            },
          })),
        },
      ],
    };
  }, [data, zoneMetric]);

  const statusOption = useMemo<EChartsOption>(() => {
    if (!data) return {};
    const labelMap: Record<string, string> = {
      sustainable: "Устойчиво прибыльное",
      dependent: "Зависимо от субсидий",
      loss: "Убыточное",
      no_data: "Нет реализации",
    };

    let entries: Array<{ name: string; value: number }> = [];
    if (Array.isArray(data.status_distribution)) {
      entries = data.status_distribution.map((item) => {
        const rawName = String(item.status ?? item.name ?? "—");
        return {
          name: labelMap[rawName] ?? rawName,
          value: Number(item.count ?? 0),
        };
      });
    } else if (data.status_distribution && typeof data.status_distribution === "object") {
      entries = Object.entries(data.status_distribution)
        .map(([name, value]) => ({
          name: labelMap[name] ?? name,
          value: Number(value),
        }))
        .filter((e) => e.value > 0);
    }

    const total = entries.reduce((acc, e) => acc + e.value, 0);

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
          name: "Статус окупаемости",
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
          data: entries.map((e, idx) => ({
            name: e.name,
            value: e.value,
            itemStyle: {
              color: STATUS_COLOR_MAP[e.name] ?? AGRARIAN_PALETTE[idx % AGRARIAN_PALETTE.length],
            },
          })),
        },
      ],
    };
  }, [data]);

  const topFarmsTable = useMemo<{
    columns: string[];
    labels: string[];
    rows: TableRow[];
  }>(() => {
    if (!data || !data.top_farms_by_yield) return { columns: [], labels: [], rows: [] };
    if (!Array.isArray(data.top_farms_by_yield)) {
      const t = data.top_farms_by_yield;
      return {
        columns: t.columns ?? [],
        labels: t.column_labels ?? t.columns ?? [],
        rows: t.rows ?? [],
      };
    }
    const items = data.top_farms_by_yield;
    if (items.length === 0) return { columns: [], labels: [], rows: [] };
    const cols = ["rank", "org_name", "raion_name", "zona_name", "avg_yield_kg", "herd_count", "profitability_pct", "status"];
    const labels = ["№", "Организация", "Район", "Зона", "Удой (кг/гол.)", "Поголовье", "Рентаб. (%)", "Статус"];
    const rows: TableRow[] = items.map((item, idx) => [
      idx + 1,
      String(item.org_name ?? item.organization ?? item.nazvanie ?? "—"),
      String(item.raion_name ?? item.raion ?? "—"),
      String(item.zona_name ?? item.zona ?? "—").replace(/\s+группа районов$/i, ""),
      asNum(item.avg_yield_kg) ?? asNum(item.yield_kg) ?? asNum(item.value) ?? 0,
      asNum(item.herd_count) ?? 0,
      asNum(item.profitability_with_sub_pct) ?? asNum(item.profitability_pct),
      String(item.status ?? "—"),
    ]);
    return { columns: cols, labels, rows };
  }, [data]);

  if (loading) {
    return (
      <div className="loading-box" data-testid="overview-loading">
        <div className="spinner" />
        <span>Загружаем сводные показатели за {year} год...</span>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="alert alert-crimson" data-testid="overview-error">
        <div className="alert-content">
          <AlertTriangle size={18} className="alert-icon" />
          <div>
            <strong>Ошибка загрузки сводки:</strong> {error ?? "Пустой ответ сервера"}
          </div>
        </div>
        <button type="button" className="btn btn-sm" onClick={loadData}>
          <RefreshCw size={14} />
          Повторить
        </button>
      </div>
    );
  }

  const farmDiff = data.deltas?.farm_count_diff;
  const showSampleNote = isFiniteNumber(farmDiff) && farmDiff !== 0;
  const reportedFarms = data.farm_count ?? data.org_count;
  const totalOrgs = data.total_org_count;
  const prevYear = data.deltas?.prev_year;
  const diffFormatted = isFiniteNumber(farmDiff)
    ? farmDiff > 0
      ? `+${farmDiff}`
      : `−${Math.abs(farmDiff)}`
    : "";

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }} data-testid="overview-page">
      {data.warnings && data.warnings.length > 0 && (
        <div className="alert alert-amber" data-testid="overview-warnings">
          <div className="alert-content">
            <AlertTriangle size={17} className="alert-icon" />
            <div style={{ display: "flex", flexDirection: "column", gap: 3 }}>
              {data.warnings.map((w, i) => (
                <span key={i}>{w}</span>
              ))}
            </div>
          </div>
        </div>
      )}

      {showSampleNote && (
        <div className="alert alert-teal" data-testid="overview-sample-note">
          <div className="alert-content">
            <Info size={17} className="alert-icon" />
            <span>
              В отчётности за {data.year} г. {reportedFarms ?? "—"}
              {isFiniteNumber(totalOrgs) ? ` из ${totalOrgs}` : ""} хозяйств (
              {diffFormatted}
              {prevYear ? ` к ${prevYear} г.` : ""}) — динамика валовых объёмов частично отражает
              изменение состава выборки.
            </span>
          </div>
        </div>
      )}

      <section className="kpi-grid" aria-label="Ключевые показатели">
        {kpis.map((k) => (
          <KpiCard
            key={k.key}
            label={k.label}
            value={k.value}
            unit={k.unit}
            deltaText={k.deltaText}
            deltaTone={k.deltaTone}
            footnote={k.footnote}
            testId={`overview-kpi-${k.key}`}
          />
        ))}
      </section>

      <section className="card">
        <div className="card-header" style={{ flexWrap: "wrap" }}>
          <div>
            <h2 className="card-title">Динамика отрасли по годам</h2>
            <p className="card-subtitle">Сравнение агрегированных показателей молочного скотоводства</p>
          </div>
          <div className="segmented" role="group" aria-label="Показатель динамики">
            {TREND_METRICS.map((m) => (
              <button
                key={m.id}
                type="button"
                className={`segmented-btn ${trendMetric === m.id ? "is-active" : ""}`}
                onClick={() => setTrendMetric(m.id)}
                data-testid={`trend-tab-${m.id}`}
              >
                {m.label}
              </button>
            ))}
          </div>
        </div>
        <EChartBox option={trendOption} height={300} testId="overview-trend-chart" />
      </section>

      <section className="grid-2">
        <div className="card">
          <div className="card-header" style={{ flexWrap: "wrap" }}>
            <div>
              <h2 className="card-title">Разрез по природно-климатическим зонам</h2>
              <p className="card-subtitle">Сравнение зон за {year} год</p>
            </div>
            <div className="segmented" role="group" aria-label="Метрика по зонам">
              <button
                type="button"
                className={`segmented-btn ${zoneMetric === "produced_cwt" ? "is-active" : ""}`}
                onClick={() => setZoneMetric("produced_cwt")}
              >
                Молоко
              </button>
              <button
                type="button"
                className={`segmented-btn ${zoneMetric === "avg_yield" ? "is-active" : ""}`}
                onClick={() => setZoneMetric("avg_yield")}
              >
                Удой
              </button>
              <button
                type="button"
                className={`segmented-btn ${zoneMetric === "profitability" ? "is-active" : ""}`}
                onClick={() => setZoneMetric("profitability")}
              >
                Рентабельность
              </button>
            </div>
          </div>
          <EChartBox option={zoneOption} height={310} testId="overview-zones-chart" />
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Финансовая устойчивость хозяйств</h2>
              <p className="card-subtitle">Распределение по статусам окупаемости за {year} год</p>
            </div>
          </div>
          <EChartBox option={statusOption} height={310} testId="overview-status-chart" />
        </div>
      </section>

      <section>
        <div style={{ marginBottom: 10 }}>
          <h2 className="card-title">Лидеры по продуктивности коров ({year} г.)</h2>
          <p className="card-subtitle">
            Ведущие организации региона по среднегодовому удою на 1 корову (нажмите на хозяйство для
            просмотра 3-летнего профиля)
          </p>
        </div>
        <DataTable
          columns={topFarmsTable.columns}
          columnLabels={topFarmsTable.labels}
          rows={topFarmsTable.rows}
          exportFilename={`top_farms_${year}.xlsx`}
          exportHeaderLines={[`Лидеры по продуктивности за ${year} год`]}
          selectable={false}
          renderCell={(col, val) => {
            if (
              (col === "org_name" || col === "Организация" || col === "organization") &&
              val &&
              String(val) !== "—"
            ) {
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
            if (col === "status") return <StatusBadge status={String(val ?? "")} />;
            return undefined;
          }}
          testId="overview-top-farms-table"
        />
      </section>

      <FarmProfileModal orgName={selectedFarm} onClose={() => setSelectedFarm(null)} />
    </div>
  );
};

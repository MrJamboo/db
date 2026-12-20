import React, { useEffect, useMemo, useState } from "react";
import type { EChartsOption } from "echarts";
import {
  BarChart3,
  Lightbulb,
  Plus,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";
import { api } from "../api/client";
import type {
  DashboardDataResponse,
  DashboardRecommendation,
  MetaResponse,
  TableRow,
} from "../api/types";
import { AiReportModal } from "../components/AiReportModal";
import { EChartBox } from "../components/EChartBox";
import { useToast } from "../components/Toast";
import {
  AGRARIAN_PALETTE,
  AXIS_LABEL_STYLE,
  AXIS_LINE_STYLE,
  SPLIT_LINE_STYLE,
  baseChartOptions,
} from "../lib/chartTheme";
import { formatNumber } from "../lib/format";

interface DashboardPageProps {
  year: string;
  meta: MetaResponse;
  aiConfigured?: boolean;
}

interface DashboardCardItem {
  id: number;
  table: string;
  year: string;
  groupsCount: number;
  metric: string;
  chartType: string;
  categories: string[];
  values: number[];
}

function getGroupMetricsForTable(meta: MetaResponse, tableTitle: string, tableIndex: number): string[] {
  const gr = meta.group_rows;
  if (Array.isArray(gr)) {
    return gr[tableIndex] ?? gr[0] ?? [];
  }
  if (gr && typeof gr === "object") {
    return gr[tableTitle] ?? gr[String(tableIndex)] ?? Object.values(gr)[tableIndex] ?? [];
  }
  return [];
}

function localRecommendation(metric: string): DashboardRecommendation | null {
  const lower = metric.toLowerCase();
  let chart_type: string | null = null;
  let message: string | null = null;
  if (lower.includes("удельный") || lower.includes("доля")) {
    chart_type = "Круговая";
    message = "Для отображения удельных весов и процентных долей рекомендуется круговая диаграмма.";
  } else if (
    lower.includes("среднее") ||
    lower.includes("в среднем") ||
    lower.includes("на 1 хозяйство") ||
    lower.includes("средняя")
  ) {
    chart_type = "Столбчатая";
    message = "Для сравнения средних значений между группами удобнее всего столбчатая диаграмма.";
  } else if (
    lower.includes("рентабельность") ||
    lower.includes("прибыль") ||
    lower.includes("себестоимость") ||
    lower.includes("затраты")
  ) {
    chart_type = "Точечная";
    message = "Для выявления взаимосвязи между показателями рекомендуется точечная диаграмма.";
  } else if (lower.includes("товарность")) {
    chart_type = "Линейная";
    message = "Для анализа динамики уровня товарности рекомендуется линейная диаграмма.";
  } else if (lower) {
    chart_type = "Столбчатая";
    message = "Для наглядного сравнения значений между интервальными группами подходит столбчатая диаграмма.";
  }

  const relatedMap: Record<string, string> = {
    "Производственная себестоимость 1 ц молока (руб.)": "Средняя цена реализации 1 ц молока (руб.)",
    "Средняя цена реализации 1 ц молока (руб.)": "Производственная себестоимость 1 ц молока (руб.)",
    "Удельный вес группы по поголовью молочного стада (%)":
      "Удельный вес группы по производству молока (%)",
    "Удельный вес группы по производству молока (%)":
      "Удельный вес группы по поголовью молочного стада (%)",
    "Среднегодовой удой на 1 корову (кг/гол.)":
      "Средние затраты на одну корову в год (тыс. руб.)",
    "Средние затраты на одну корову в год (тыс. руб.)":
      "Среднегодовой удой на 1 корову (кг/гол.)",
    "Валовая рентабельность реализованного молока (%)":
      "Производственная себестоимость 1 ц молока (руб.)",
  };

  return {
    chart_type,
    message,
    related_metric: relatedMap[metric] ?? null,
  };
}

let nextCardId = 1;

function buildCardOption(card: DashboardCardItem): EChartsOption {
  const { categories, values, chartType, metric } = card;

  if (chartType === "Круговая") {
    const pairs = categories
      .map((cat, idx) => ({ name: cat, value: values[idx] ?? 0 }))
      .filter((d) => d.value > 0);
    return {
      ...baseChartOptions(),
      tooltip: {
        ...baseChartOptions().tooltip,
        trigger: "item",
        formatter: (p: unknown) => {
          const item = p as { name: string; value: number; percent: number };
          return `<strong>${item.name}</strong><br/>${formatNumber(item.value, 1)} (${item.percent}%)`;
        },
      },
      legend: {
        bottom: 0,
        type: "scroll",
        textStyle: { color: "#4E5D55", fontSize: 11.5 },
      },
      series: [
        {
          name: metric,
          type: "pie",
          radius: ["42%", "70%"],
          center: ["50%", "44%"],
          itemStyle: { borderColor: "#FFFFFF", borderWidth: 2 },
          data: pairs.map((d, idx) => ({
            ...d,
            itemStyle: { color: AGRARIAN_PALETTE[idx % AGRARIAN_PALETTE.length] },
          })),
        },
      ],
    };
  }

  if (chartType === "Линейная") {
    return {
      ...baseChartOptions(),
      tooltip: {
        ...baseChartOptions().tooltip,
        trigger: "axis",
        valueFormatter: (v) => formatNumber(Number(v), 1),
      },
      xAxis: {
        type: "category",
        data: categories,
        axisLine: AXIS_LINE_STYLE,
        axisLabel: { ...AXIS_LABEL_STYLE, rotate: categories.length > 4 ? 18 : 0 },
      },
      yAxis: {
        type: "value",
        axisLabel: { ...AXIS_LABEL_STYLE, formatter: (v: number) => formatNumber(v, 0) },
        splitLine: SPLIT_LINE_STYLE,
      },
      series: [
        {
          name: metric,
          type: "line",
          smooth: 0.2,
          symbolSize: 7,
          data: values,
          lineStyle: { width: 2.5, color: "#1B5E3F" },
          itemStyle: { color: "#1B5E3F" },
          areaStyle: { color: "rgba(27, 94, 63, 0.10)" },
        },
      ],
    };
  }

  if (chartType === "Точечная") {
    return {
      ...baseChartOptions(),
      tooltip: {
        ...baseChartOptions().tooltip,
        trigger: "item",
        formatter: (p: unknown) => {
          const item = p as { name: string; value: [number, number] };
          const idx = item.value[0];
          const label = categories[idx] ?? "";
          return `<strong>${label}</strong><br/>Значение: ${formatNumber(item.value[1], 1)}`;
        },
      },
      xAxis: {
        type: "category",
        data: categories,
        axisLine: AXIS_LINE_STYLE,
        axisLabel: { ...AXIS_LABEL_STYLE, rotate: categories.length > 4 ? 18 : 0 },
      },
      yAxis: {
        type: "value",
        axisLabel: { ...AXIS_LABEL_STYLE, formatter: (v: number) => formatNumber(v, 0) },
        splitLine: SPLIT_LINE_STYLE,
      },
      series: [
        {
          name: metric,
          type: "scatter",
          symbolSize: 13,
          data: values.map((v, idx) => [idx, v]),
          itemStyle: { color: "#1D6F8A", opacity: 0.88 },
        },
      ],
    };
  }

  // Столбчатая
  return {
    ...baseChartOptions(),
    tooltip: {
      ...baseChartOptions().tooltip,
      trigger: "axis",
      axisPointer: { type: "shadow" },
      valueFormatter: (v) => formatNumber(Number(v), 1),
    },
    xAxis: {
      type: "category",
      data: categories,
      axisLine: AXIS_LINE_STYLE,
      axisLabel: { ...AXIS_LABEL_STYLE, rotate: categories.length > 4 ? 18 : 0 },
    },
    yAxis: {
      type: "value",
      axisLabel: { ...AXIS_LABEL_STYLE, formatter: (v: number) => formatNumber(v, 0) },
      splitLine: SPLIT_LINE_STYLE,
    },
    series: [
      {
        name: metric,
        type: "bar",
        barMaxWidth: 40,
        data: values.map((v) => ({
          value: v,
          itemStyle: {
            color: v >= 0 ? "#1B5E3F" : "#C0392B",
            borderRadius: v >= 0 ? [5, 5, 0, 0] : [0, 0, 5, 5],
          },
        })),
      },
    ],
  };
}

export const DashboardPage: React.FC<DashboardPageProps> = ({ year, meta, aiConfigured }) => {
  const { showToast } = useToast();
  const isAiReady = aiConfigured ?? Boolean(meta.ai_configured);
  const groupTitles = useMemo(
    () =>
      meta.group_titles?.length
        ? meta.group_titles
        : [
            "Группы хозяйств по поголовью молочного стада на 100 га с.-х. угодий (гол.)",
            "Группы хозяйств по уровню продуктивности (кг/гол.)",
          ],
    [meta.group_titles]
  );
  const chartTypes = useMemo(
    () =>
      meta.dashboard_chart_types?.length
        ? meta.dashboard_chart_types
        : ["Столбчатая", "Линейная", "Точечная", "Круговая"],
    [meta.dashboard_chart_types]
  );

  const [selectedTable, setSelectedTable] = useState<string>(groupTitles[0]);
  const [groupsCount, setGroupsCount] = useState<string>("5");
  const availableMetrics = useMemo(() => {
    const idx = Math.max(0, groupTitles.indexOf(selectedTable));
    return getGroupMetricsForTable(meta, selectedTable, idx);
  }, [meta, groupTitles, selectedTable]);

  const [selectedMetric, setSelectedMetric] = useState<string>(availableMetrics[0] ?? "");
  const [selectedChartType, setSelectedChartType] = useState<string>(chartTypes[0]);
  const [columnsCount, setColumnsCount] = useState<1 | 2 | 3>(2);
  const [cards, setCards] = useState<DashboardCardItem[]>([]);
  const [adding, setAdding] = useState(false);
  const [serverRec, setServerRec] = useState<DashboardRecommendation | null>(null);
  const [aiModalOpen, setAiModalOpen] = useState(false);

  useEffect(() => {
    if (availableMetrics.length > 0 && !availableMetrics.includes(selectedMetric)) {
      setSelectedMetric(availableMetrics[0]);
    }
  }, [availableMetrics, selectedMetric]);

  const recommendation = useMemo<DashboardRecommendation | null>(() => {
    if (serverRec?.by_metric && selectedMetric && serverRec.by_metric[selectedMetric]) {
      return serverRec.by_metric[selectedMetric];
    }
    if (serverRec && serverRec.metric === selectedMetric) {
      return serverRec;
    }
    return selectedMetric ? localRecommendation(selectedMetric) : null;
  }, [serverRec, selectedMetric]);

  const fetchAndAddCard = async (
    metricName: string,
    chartTypeName: string,
    tableTitle = selectedTable,
    gCount = Number(groupsCount)
  ): Promise<DashboardDataResponse | null> => {
    if (!Number.isInteger(gCount) || gCount <= 0) {
      showToast("Укажите корректное количество групп (целое число > 0)", "warning");
      return null;
    }
    const res = await api.getDashboardData({
      table_title: tableTitle,
      groups_count: gCount,
      year: Number(year),
      metric: metricName,
    });

    if (res.recommendations && typeof res.recommendations === "object") {
      setServerRec(res.recommendations);
    }

    let values = res.series_by_metric?.[metricName];
    if (!values && res.headers && res.rows) {
      const mIdx = res.headers.indexOf(metricName);
      if (mIdx >= 0) {
        values = res.rows.map((r) => Number(r[mIdx + 1] ?? 0));
      }
    }
    if (!values) {
      showToast(`Показатель «${metricName}» не найден в таблице`, "error");
      return res;
    }

    setCards((prev) => [
      ...prev,
      {
        id: nextCardId++,
        table: res.table_title || tableTitle,
        year: String(res.year || year),
        groupsCount: res.groups_count || gCount,
        metric: metricName,
        chartType: chartTypeName,
        categories: res.categories,
        values: values.map((v) => (Number.isFinite(Number(v)) ? Number(v) : 0)),
      },
    ]);
    return res;
  };

  const handleAddGraph = async () => {
    if (!selectedMetric) return;
    setAdding(true);
    try {
      const res = await fetchAndAddCard(selectedMetric, selectedChartType);
      if (res) {
        showToast(`График «${selectedMetric}» добавлен`, "success");
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Ошибка построения графика", "error");
    } finally {
      setAdding(false);
    }
  };

  const handleBuildDemo = async () => {
    const gCount = Number(groupsCount) > 0 ? Number(groupsCount) : 5;
    setAdding(true);
    try {
      const res = await api.getDashboardData({
        table_title: groupTitles[0],
        groups_count: gCount,
        year: Number(year),
      });
      const demoSpecs: Array<{ metric: string; chartType: string }> = [
        { metric: "Среднегодовой удой на 1 корову (кг/гол.)", chartType: "Столбчатая" },
        { metric: "Валовая рентабельность реализованного молока (%)", chartType: "Столбчатая" },
        { metric: "Удельный вес группы по производству молока (%)", chartType: "Круговая" },
        { metric: "Средние затраты на одну корову в год (тыс. руб.)", chartType: "Линейная" },
      ];
      const newCards: DashboardCardItem[] = [];
      for (const spec of demoSpecs) {
        const vals = res.series_by_metric?.[spec.metric];
        if (vals) {
          newCards.push({
            id: nextCardId++,
            table: res.table_title || groupTitles[0],
            year: String(res.year || year),
            groupsCount: res.groups_count || gCount,
            metric: spec.metric,
            chartType: spec.chartType,
            categories: res.categories,
            values: vals.map((v) => (Number.isFinite(Number(v)) ? Number(v) : 0)),
          });
        }
      }
      if (newCards.length > 0) {
        setCards(newCards);
        showToast("Собран типовой дашборд из 4 графиков", "success");
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Не удалось собрать дашборд", "error");
    } finally {
      setAdding(false);
    }
  };

  const aiPayloadRows = useMemo<TableRow[] | null>(() => {
    if (cards.length === 0) return null;
    const rows: TableRow[] = [];
    for (const c of cards) {
      rows.push([`Данные по таблице "${c.table}":`]);
      rows.push([`Показатели за ${c.year} год`, ...c.categories]);
      rows.push([c.metric, ...c.values]);
    }
    return rows;
  }, [cards]);

  const gridClass =
    columnsCount === 1 ? "grid-1" : columnsCount === 3 ? "grid-3" : "grid-2";

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }} data-testid="dashboard-page">
      <div className="filter-bar">
        <div className="field-group" style={{ minWidth: 260, flex: "2 1 260px" }}>
          <label className="field-label" htmlFor="dash-table-select">
            Таблица группировки
          </label>
          <select
            id="dash-table-select"
            className="select"
            value={selectedTable}
            onChange={(e) => setSelectedTable(e.target.value)}
            data-testid="dash-table-select"
          >
            {groupTitles.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </div>

        <div className="field-group" style={{ width: 100 }}>
          <label className="field-label" htmlFor="dash-groups-input">
            Групп
          </label>
          <input
            id="dash-groups-input"
            type="number"
            min={2}
            max={15}
            className="input"
            value={groupsCount}
            onChange={(e) => setGroupsCount(e.target.value)}
            data-testid="dash-groups-input"
          />
        </div>

        <div className="field-group" style={{ minWidth: 280, flex: "2 1 300px" }}>
          <label className="field-label" htmlFor="dash-metric-select">
            Показатель
          </label>
          <select
            id="dash-metric-select"
            className="select"
            value={selectedMetric}
            onChange={(e) => setSelectedMetric(e.target.value)}
            data-testid="dash-metric-select"
          >
            {availableMetrics.map((m) => (
              <option key={m} value={m}>
                {m}
              </option>
            ))}
          </select>
        </div>

        <div className="field-group" style={{ width: 155 }}>
          <label className="field-label" htmlFor="dash-type-select">
            Тип диаграммы
          </label>
          <select
            id="dash-type-select"
            className="select"
            value={selectedChartType}
            onChange={(e) => setSelectedChartType(e.target.value)}
            data-testid="dash-type-select"
          >
            {chartTypes.map((ct) => (
              <option key={ct} value={ct}>
                {ct}
              </option>
            ))}
          </select>
        </div>

        <button
          type="button"
          className="btn btn-primary"
          disabled={adding || !selectedMetric}
          onClick={handleAddGraph}
          data-testid="dash-add-btn"
        >
          <Plus size={16} />
          Добавить график
        </button>

        <div className="segmented" role="group" aria-label="Число колонок сетки">
          {([1, 2, 3] as const).map((n) => (
            <button
              key={n}
              type="button"
              className={`segmented-btn ${columnsCount === n ? "is-active" : ""}`}
              onClick={() => setColumnsCount(n)}
              data-testid={`dash-cols-${n}`}
            >
              {n} кол.
            </button>
          ))}
        </div>

        <button
          type="button"
          className={`btn ${isAiReady ? "btn-soft" : "btn-muted-ai"}`}
          disabled={cards.length === 0 || !isAiReady}
          title={
            !isAiReady
              ? "Для ИИ-анализа задайте MISTRAL_API_KEY в .env или переменных окружения"
              : cards.length === 0
                ? "Добавьте хотя бы один график"
                : "Сформировать аналитический отчёт по графикам с помощью Mistral AI"
          }
          onClick={() => setAiModalOpen(true)}
          data-testid="dash-ai-btn"
        >
          <Sparkles size={15} />
          Анализ ИИ
        </button>

        {cards.length > 0 && (
          <button
            type="button"
            className="btn btn-danger-outline"
            onClick={() => setCards([])}
            data-testid="dash-clear-btn"
          >
            <Trash2 size={15} />
            Очистить все
          </button>
        )}
      </div>

      {recommendation && (recommendation.chart_type || recommendation.related_metric) && (
        <div className="alert alert-brand" data-testid="dash-recommendation">
          <div className="alert-content">
            <Lightbulb size={17} className="alert-icon" />
            <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
              {recommendation.chart_type && (
                <span>
                  <strong>Рекомендация:</strong> {recommendation.chart_type} диаграмма —{" "}
                  {recommendation.chart_reason ?? recommendation.message}
                </span>
              )}
              {recommendation.related_metric &&
                availableMetrics.includes(recommendation.related_metric) && (
                  <span style={{ fontSize: 12.5 }}>
                    Связанный показатель для сравнения:{" "}
                    <strong>{recommendation.related_metric}</strong>
                  </span>
                )}
            </div>
          </div>

          <div style={{ display: "flex", gap: 8, flexShrink: 0, flexWrap: "wrap" }}>
            {recommendation.chart_type &&
              recommendation.chart_type !== selectedChartType &&
              chartTypes.includes(recommendation.chart_type) && (
                <button
                  type="button"
                  className="btn btn-sm btn-soft"
                  onClick={() => setSelectedChartType(recommendation.chart_type!)}
                  data-testid="dash-apply-rec-type"
                >
                  Выбрать: {recommendation.chart_type}
                </button>
              )}
            {recommendation.related_metric &&
              availableMetrics.includes(recommendation.related_metric) && (
                <button
                  type="button"
                  className="btn btn-sm"
                  disabled={adding}
                  onClick={() =>
                    fetchAndAddCard(
                      recommendation.related_metric!,
                      localRecommendation(recommendation.related_metric!)?.chart_type ?? "Столбчатая"
                    ).catch((err) =>
                      showToast(err instanceof Error ? err.message : "Ошибка", "error")
                    )
                  }
                  data-testid="dash-add-related"
                >
                  + Добавить связанный
                </button>
              )}
          </div>
        </div>
      )}

      {cards.length === 0 ? (
        <div className="card empty-state" data-testid="dash-empty-state">
          <BarChart3 size={42} color="#1B5E3F" strokeWidth={1.6} />
          <div className="empty-state-title">Конструктор графиков группировок пока пуст</div>
          <span style={{ maxWidth: 480 }}>
            Выберите таблицу группировки, показатель и тип диаграммы в панели выше или соберите
            готовый набор показателей в один клик.
          </span>
          <button
            type="button"
            className="btn btn-primary"
            style={{ marginTop: 8 }}
            disabled={adding}
            onClick={handleBuildDemo}
            data-testid="dash-demo-btn"
          >
            <BarChart3 size={16} />
            Собрать типовой набор графиков
          </button>
        </div>
      ) : (
        <div className={gridClass} data-testid="dash-cards-grid">
          {cards.map((card) => (
            <div key={card.id} className="card" data-testid={`dash-card-${card.id}`}>
              <div className="card-header" style={{ marginBottom: 10 }}>
                <div style={{ minWidth: 0 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 5, flexWrap: "wrap" }}>
                    <span className="badge badge-brand">{card.year} г.</span>
                    <span className="badge badge-slate">{card.chartType}</span>
                  </div>
                  <h3 className="card-title" style={{ fontSize: 14 }}>
                    {card.metric}
                  </h3>
                  <p className="card-subtitle" style={{ fontSize: 11.5 }}>
                    {card.table} ({card.groupsCount} групп)
                  </p>
                </div>
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  aria-label="Удалить график"
                  onClick={() => setCards((prev) => prev.filter((c) => c.id !== card.id))}
                >
                  <X size={15} />
                </button>
              </div>
              <EChartBox option={buildCardOption(card)} height={270} />
            </div>
          ))}
        </div>
      )}

      <AiReportModal
        open={aiModalOpen}
        onClose={() => setAiModalOpen(false)}
        rows={aiPayloadRows}
        aiConfigured={isAiReady}
        title="ИИ-анализ графиков группировок"
      />
    </div>
  );
};

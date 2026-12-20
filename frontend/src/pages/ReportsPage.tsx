import React, { useEffect, useMemo, useState } from "react";
import type { EChartsOption } from "echarts";
import {
  AlertTriangle,
  BarChart2,
  PieChart,
  Play,
  Sparkles,
} from "lucide-react";
import { api } from "../api/client";
import type {
  GroupingResponse,
  MetaResponse,
  ReportQueryMetaItem,
  ReportQueryResponse,
  TableRow,
} from "../api/types";
import { AiReportModal } from "../components/AiReportModal";
import { DataTable } from "../components/DataTable";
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

interface ReportsPageProps {
  year: string;
  meta: MetaResponse;
  aiConfigured?: boolean;
}

const DEFAULT_QUERIES: ReportQueryMetaItem[] = [
  {
    id: 1,
    title: "Организации со среднегодовым удоем по уровню",
    allow_mean: true,
    threshold_label: "Удой (кг/гол.)",
  },
  {
    id: 2,
    title: "Организации по поголовью на 100 га с.-х. угодий",
    threshold_label: "Поголовье (гол./100 га)",
    parse_as_int: true,
  },
  {
    id: 3,
    title: "Себестоимость 1 ц молока при заданном удое",
    threshold_label: "Удой (кг/гол.)",
  },
  {
    id: 4,
    title: "Среднегодовой удой при заданной плотности поголовья",
    threshold_label: "Поголовье (гол./100 га)",
    parse_as_int: true,
  },
  {
    id: 5,
    title: "Доля рентабельных и нерентабельных организаций",
    is_profitability_mode: true,
  },
];

function normalizeQueries(raw: MetaResponse["report_queries"]): ReportQueryMetaItem[] {
  if (!Array.isArray(raw) || raw.length === 0) return DEFAULT_QUERIES;
  return raw.map((item, idx) => {
    if (Array.isArray(item)) {
      const id = Number(item[0] ?? idx + 1);
      const fallback = DEFAULT_QUERIES.find((q) => q.id === id);
      return {
        ...(fallback ?? { id }),
        id,
        title: String(item[1] ?? fallback?.title ?? `Запрос ${id}`),
      };
    }
    const id = Number(item.id ?? idx + 1);
    const fallback = DEFAULT_QUERIES.find((q) => q.id === id);
    return {
      ...fallback,
      ...item,
      id,
      title: item.title ?? item.label ?? fallback?.title ?? `Запрос ${id}`,
    };
  });
}

const OPS = [">", ">=", "<", "<=", "="];

export const ReportsPage: React.FC<ReportsPageProps> = ({ year, meta, aiConfigured }) => {
  const { showToast } = useToast();
  const isAiReady = aiConfigured ?? Boolean(meta.ai_configured);
  const [subTab, setSubTab] = useState<"queries" | "grouping">("queries");

  // Sub-tab 1: Queries
  const queries = useMemo(() => normalizeQueries(meta.report_queries), [meta.report_queries]);
  const [queryId, setQueryId] = useState<number>(1);
  const [opSymbol, setOpSymbol] = useState<string>(">");
  const [threshold, setThreshold] = useState<string>("5000");
  const [useMean, setUseMean] = useState<boolean>(false);
  const [profMode, setProfMode] = useState<"рентабельных" | "нерентабельных">("рентабельных");
  const [queryResult, setQueryResult] = useState<ReportQueryResponse | null>(null);
  const [queryLoading, setQueryLoading] = useState(false);

  // Sub-tab 2: Groupings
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
  const [groupType, setGroupType] = useState<number>(0);
  const [useSturges, setUseSturges] = useState<boolean>(true);
  const [groupsCount, setGroupsCount] = useState<string>("6");
  const [sturgesInfo, setSturgesInfo] = useState<{ org_count: number; groups_count: number } | null>(
    null
  );
  const [groupingResult, setGroupingResult] = useState<GroupingResponse | null>(null);
  const [groupingLoading, setGroupingLoading] = useState(false);
  const [selectedRowIdx, setSelectedRowIdx] = useState<number>(0);
  const [rowChartKind, setRowChartKind] = useState<"bar" | "pie">("bar");
  const [aiModalOpen, setAiModalOpen] = useState(false);

  const activeQuerySpec = useMemo(
    () => queries.find((q) => q.id === queryId) ?? queries[0],
    [queries, queryId]
  );

  // Update default threshold on query switch for convenience
  useEffect(() => {
    setUseMean(false);
    if (queryId === 1 || queryId === 3) setThreshold("5000");
    else if (queryId === 2 || queryId === 4) setThreshold("10");
  }, [queryId]);

  const handleRunQuery = async (e?: React.FormEvent) => {
    e?.preventDefault();
    const isProf = queryId === 5 || activeQuerySpec?.is_profitability_mode;
    let payloadOp = opSymbol;
    let payloadThreshold: number | string | null = null;

    if (isProf) {
      payloadOp = profMode;
      payloadThreshold = null;
    } else if (queryId === 1 && useMean) {
      payloadThreshold = "Среднее значение";
    } else {
      const parsed = Number(threshold.replace(",", "."));
      if (!Number.isFinite(parsed)) {
        showToast("Введите корректное числовое пороговое значение", "warning");
        return;
      }
      payloadThreshold = parsed;
    }

    setQueryLoading(true);
    try {
      const res = await api.runReportQuery({
        query_id: queryId,
        op_symbol: payloadOp,
        threshold: payloadThreshold,
        year: Number(year),
      });
      setQueryResult(res);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Ошибка выполнения запроса", "error");
    } finally {
      setQueryLoading(false);
    }
  };

  // Load Sturges recommendation when year changes or checkbox is active
  useEffect(() => {
    api
      .getSturges(Number(year))
      .then((res) => {
        setSturgesInfo({ org_count: res.org_count, groups_count: res.groups_count });
        if (useSturges) {
          setGroupsCount(String(res.groups_count));
        }
      })
      .catch(() => setSturgesInfo(null));
  }, [year, useSturges]);

  const handleRunGrouping = async (e?: React.FormEvent) => {
    e?.preventDefault();
    const cnt = Number(groupsCount);
    if (!useSturges && (!Number.isInteger(cnt) || cnt <= 0)) {
      showToast("Укажите положительное целое количество групп", "warning");
      return;
    }
    setGroupingLoading(true);
    try {
      const res = await api.runGrouping({
        group_type: groupType,
        groups_count: useSturges ? sturgesInfo?.groups_count ?? cnt : cnt,
        year: Number(year),
        use_sturges: useSturges,
      });
      setGroupingResult(res);
      setSelectedRowIdx(0);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Ошибка построения группировки", "error");
    } finally {
      setGroupingLoading(false);
    }
  };

  // Auto-run grouping once when entering tab if empty
  useEffect(() => {
    if (subTab === "grouping" && !groupingResult && !groupingLoading) {
      handleRunGrouping();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [subTab]);

  const selectedGroupingRow = useMemo(() => {
    if (!groupingResult || groupingResult.rows.length === 0) return null;
    return groupingResult.rows[selectedRowIdx] ?? groupingResult.rows[0];
  }, [groupingResult, selectedRowIdx]);

  const groupingRowChartOption = useMemo<EChartsOption>(() => {
    if (!groupingResult || !selectedGroupingRow) return {};
    const categories = groupingResult.headers.slice(1);
    const values = selectedGroupingRow.slice(1).map((v) => {
      const n = Number(v);
      return Number.isFinite(n) ? n : 0;
    });
    const metricTitle = String(selectedGroupingRow[0] ?? "");

    if (rowChartKind === "pie") {
      const pieData = categories
        .map((cat, idx) => ({ name: cat, value: values[idx] ?? 0 }))
        .filter((d) => d.value > 0);
      return {
        ...baseChartOptions(),
        tooltip: {
          ...baseChartOptions().tooltip,
          trigger: "item",
          formatter: (p: unknown) => {
            const item = p as { name: string; value: number; percent: number };
            return `<strong>${item.name}</strong><br/>${metricTitle}: ${formatNumber(item.value, 1)} (${item.percent}%)`;
          },
        },
        legend: {
          bottom: 0,
          type: "scroll",
          textStyle: { color: "#4E5D55", fontSize: 12 },
        },
        series: [
          {
            name: metricTitle,
            type: "pie",
            radius: ["45%", "72%"],
            center: ["50%", "44%"],
            itemStyle: { borderColor: "#FFFFFF", borderWidth: 2 },
            data: pieData.map((d, i) => ({
              ...d,
              itemStyle: { color: AGRARIAN_PALETTE[i % AGRARIAN_PALETTE.length] },
            })),
          },
        ],
      };
    }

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
        axisLabel: { ...AXIS_LABEL_STYLE, rotate: categories.length > 5 ? 20 : 0 },
      },
      yAxis: {
        type: "value",
        axisLabel: { ...AXIS_LABEL_STYLE, formatter: (v: number) => formatNumber(v, 0) },
        splitLine: SPLIT_LINE_STYLE,
      },
      series: [
        {
          name: metricTitle,
          type: "bar",
          barMaxWidth: 44,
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
  }, [groupingResult, selectedGroupingRow, rowChartKind]);

  const aiPayloadRows = useMemo<TableRow[] | null>(() => {
    if (!groupingResult) return null;
    return [
      [groupingResult.title, `Год: ${groupingResult.year}`],
      groupingResult.headers,
      ...groupingResult.rows,
    ];
  }, [groupingResult]);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }} data-testid="reports-page">
      <div className="subtabs" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={subTab === "queries"}
          className={`subtab-btn ${subTab === "queries" ? "is-active" : ""}`}
          onClick={() => setSubTab("queries")}
          data-testid="reports-tab-queries"
        >
          Готовые аналитические запросы (5)
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={subTab === "grouping"}
          className={`subtab-btn ${subTab === "grouping" ? "is-active" : ""}`}
          onClick={() => setSubTab("grouping")}
          data-testid="reports-tab-grouping"
        >
          Интервальные группировки
        </button>
      </div>

      {subTab === "queries" && (
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          <form className="filter-bar" onSubmit={handleRunQuery}>
            <div className="field-group" style={{ minWidth: 320, flex: "2 1 340px" }}>
              <label className="field-label" htmlFor="report-query-select">
                Аналитический запрос
              </label>
              <select
                id="report-query-select"
                className="select"
                value={queryId}
                onChange={(e) => setQueryId(Number(e.target.value))}
                data-testid="report-query-select"
              >
                {queries.map((q) => (
                  <option key={q.id} value={q.id}>
                    {q.id}. {q.title}
                  </option>
                ))}
              </select>
            </div>

            {queryId === 5 || activeQuerySpec?.is_profitability_mode ? (
              <div className="field-group" style={{ minWidth: 200 }}>
                <label className="field-label" htmlFor="report-prof-mode">
                  Выборка организаций
                </label>
                <select
                  id="report-prof-mode"
                  className="select"
                  value={profMode}
                  onChange={(e) =>
                    setProfMode(e.target.value as "рентабельных" | "нерентабельных")
                  }
                  data-testid="report-prof-mode"
                >
                  <option value="рентабельных">Рентабельные</option>
                  <option value="нерентабельных">Нерентабельные</option>
                </select>
              </div>
            ) : (
              <>
                <div className="field-group" style={{ width: 92 }}>
                  <label className="field-label" htmlFor="report-op-select">
                    Условие
                  </label>
                  <select
                    id="report-op-select"
                    className="select"
                    value={opSymbol}
                    onChange={(e) => setOpSymbol(e.target.value)}
                    data-testid="report-op-select"
                  >
                    {OPS.map((op) => (
                      <option key={op} value={op}>
                        {op}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="field-group" style={{ width: 170 }}>
                  <label className="field-label" htmlFor="report-threshold-input">
                    {activeQuerySpec?.threshold_label ?? "Пороговое значение"}
                  </label>
                  <input
                    id="report-threshold-input"
                    type="number"
                    step="any"
                    className="input"
                    disabled={queryId === 1 && useMean}
                    value={queryId === 1 && useMean ? "" : threshold}
                    placeholder={queryId === 1 && useMean ? "Среднее значение" : ""}
                    onChange={(e) => setThreshold(e.target.value)}
                    data-testid="report-threshold-input"
                  />
                </div>

                {queryId === 1 && (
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
                      checked={useMean}
                      onChange={(e) => setUseMean(e.target.checked)}
                      data-testid="report-use-mean"
                    />
                    Среднее по краю
                  </label>
                )}
              </>
            )}

            <button
              type="submit"
              className="btn btn-primary"
              disabled={queryLoading}
              data-testid="report-run-query"
            >
              <Play size={15} />
              {queryLoading ? "Выполнение..." : "Выполнить запрос"}
            </button>
          </form>

          {queryResult ? (
            <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              <div className="card card-compact" data-testid="report-query-summary">
                <div className="card-header" style={{ marginBottom: 8 }}>
                  <h2 className="card-title">{queryResult.title}</h2>
                </div>
                <pre className="report-pre" style={{ padding: "12px 14px" }}>
                  {queryResult.summary_text}
                </pre>
              </div>

              <DataTable
                columns={queryResult.columns}
                columnLabels={queryResult.column_labels}
                rows={queryResult.rows}
                exportFilename={`query_${queryResult.query_id}_${year}.xlsx`}
                exportHeaderLines={[queryResult.title, `Год: ${year}`]}
                selectable={true}
                testId="report-query-table"
              />
            </div>
          ) : (
            <div className="card empty-state">
              <div className="empty-state-title">Выберите запрос и параметры фильтрации</div>
              <span>Нажмите «Выполнить запрос», чтобы получить статистику и выгрузить её в Excel.</span>
            </div>
          )}
        </div>
      )}

      {subTab === "grouping" && (
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          <form className="filter-bar" onSubmit={handleRunGrouping}>
            <div className="field-group" style={{ minWidth: 320, flex: "2 1 360px" }}>
              <label className="field-label" htmlFor="grouping-type-select">
                Признак интервальной группировки
              </label>
              <select
                id="grouping-type-select"
                className="select"
                value={groupType}
                onChange={(e) => setGroupType(Number(e.target.value))}
                data-testid="grouping-type-select"
              >
                {groupTitles.map((title, idx) => (
                  <option key={idx} value={idx}>
                    {title}
                  </option>
                ))}
              </select>
            </div>

            <div className="field-group" style={{ width: 120 }}>
              <label className="field-label" htmlFor="grouping-count-input">
                Число групп
              </label>
              <input
                id="grouping-count-input"
                type="number"
                min={1}
                max={20}
                className="input"
                disabled={useSturges}
                value={groupsCount}
                onChange={(e) => setGroupsCount(e.target.value)}
                data-testid="grouping-count-input"
              />
            </div>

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
                checked={useSturges}
                onChange={(e) => setUseSturges(e.target.checked)}
                data-testid="grouping-sturges-checkbox"
              />
              По формуле Стерджеса
              {sturgesInfo && (
                <span className="badge badge-slate tabular">k = {sturgesInfo.groups_count}</span>
              )}
            </label>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={groupingLoading}
              data-testid="grouping-run-btn"
            >
              <Play size={15} />
              {groupingLoading ? "Расчёт..." : "Построить группировку"}
            </button>

            <button
              type="button"
              className={`btn ${isAiReady ? "btn-soft" : "btn-muted-ai"}`}
              disabled={!groupingResult || !isAiReady}
              title={
                !isAiReady
                  ? "Для ИИ-анализа задайте MISTRAL_API_KEY в .env или переменных окружения"
                  : !groupingResult
                    ? "Сначала постройте группировку"
                    : "Сформировать аналитический отчёт с помощью Mistral AI"
              }
              onClick={() => setAiModalOpen(true)}
              data-testid="grouping-ai-btn"
            >
              <Sparkles size={15} />
              Анализ ИИ
            </button>
          </form>

          {groupingResult && (
            <>
              <div className="card">
                <div className="card-header" style={{ flexWrap: "wrap" }}>
                  <div>
                    <h2 className="card-title">
                      {selectedGroupingRow
                        ? String(selectedGroupingRow[0])
                        : "Визуализация строки группировки"}
                    </h2>
                    <p className="card-subtitle">
                      Нажмите на любую строку таблицы ниже, чтобы обновить график. Шаг интервала:{" "}
                      <strong className="tabular">{groupingResult.interval}</strong>
                    </p>
                  </div>
                  <div className="segmented" role="group" aria-label="Тип диаграммы строки">
                    <button
                      type="button"
                      className={`segmented-btn ${rowChartKind === "bar" ? "is-active" : ""}`}
                      onClick={() => setRowChartKind("bar")}
                      data-testid="grouping-chart-bar"
                    >
                      <BarChart2 size={14} style={{ verticalAlign: "-2px", marginRight: 4 }} />
                      Столбчатая
                    </button>
                    <button
                      type="button"
                      className={`segmented-btn ${rowChartKind === "pie" ? "is-active" : ""}`}
                      onClick={() => setRowChartKind("pie")}
                      data-testid="grouping-chart-pie"
                    >
                      <PieChart size={14} style={{ verticalAlign: "-2px", marginRight: 4 }} />
                      Круговая
                    </button>
                  </div>
                </div>
                <EChartBox
                  option={groupingRowChartOption}
                  height={280}
                  testId="grouping-row-chart"
                />
              </div>

              <DataTable
                columns={groupingResult.headers}
                rows={groupingResult.rows}
                exportFilename={`grouping_${groupType}_${year}.xlsx`}
                exportHeaderLines={[groupingResult.title, `Год: ${year}`]}
                selectable={false}
                activeRowIndex={selectedRowIdx}
                onRowClick={(idx) => setSelectedRowIdx(idx)}
                testId="grouping-table"
              />
            </>
          )}

          {!groupingResult && !groupingLoading && (
            <div className="alert alert-amber">
              <div className="alert-content">
                <AlertTriangle size={16} className="alert-icon" />
                <span>Нажмите «Построить группировку» для расчёта интервального ряда.</span>
              </div>
            </div>
          )}
        </div>
      )}

      <AiReportModal
        open={aiModalOpen}
        onClose={() => setAiModalOpen(false)}
        rows={aiPayloadRows}
        aiConfigured={isAiReady}
        title="ИИ-анализ интервальной группировки"
      />
    </div>
  );
};

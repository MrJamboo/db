export type TableCell = string | number | boolean | null;
export type TableRow = TableCell[];

export interface TableMetaItem {
  name?: string;
  display?: string;
  kind?: string;
  editable?: boolean;
  columns?: string[];
}

export interface ReportQueryMetaItem {
  id: number;
  title?: string;
  label?: string;
  description?: string;
  op_label?: string;
  threshold_label?: string;
  allow_mean?: boolean;
  is_profitability_mode?: boolean;
  parse_as_int?: boolean;
}

export interface ScenarioParams {
  price_delta_pct: number;
  cost_delta_pct: number;
  volume_delta_pct: number;
  subsidy_delta_pct: number;
}

export interface MetaResponse {
  years: string[];
  tables: Array<string | TableMetaItem>;
  calculated_metrics: string[];
  column_display_names: Record<string, string>;
  group_titles: string[];
  group_rows: Record<string, string[]> | string[][];
  dashboard_chart_types: string[];
  report_queries: Array<ReportQueryMetaItem | [number, string]>;
  correlation_indicators: string[];
  regression_models: string[];
  simulation_scope_levels: string[];
  simulation_presets:
    | Record<string, ScenarioParams>
    | Array<{ name: string; params?: ScenarioParams } & Partial<ScenarioParams>>;
  simulation_strategies:
    | Record<string, string>
    | Array<{ id?: string; key?: string; value?: string; label: string }>;
  import_example_rows:
    | Array<[string, string, string]>
    | Array<{ key?: string; description?: string; field?: string; label?: string; example: string }>;
  ai_configured: boolean;
  read_only?: boolean;
}

export interface OverviewKpiItem {
  key?: string;
  label?: string;
  title?: string;
  value: number | null;
  unit?: string;
  delta?: number | null;
  delta_pct?: number | null;
  prev_value?: number | null;
  decimals?: number;
}

export interface OverviewResponse {
  year: number;
  org_count?: number;
  farm_count?: number;
  total_org_count?: number;
  active_count?: number;
  inactive_count?: number;
  total_herd?: number;
  total_produced_cwt?: number;
  total_sold_cwt?: number;
  total_revenue_k?: number;
  total_cost_k?: number;
  total_subsidy_k?: number;
  profit_no_sub_k?: number;
  profit_with_sub_k?: number;
  avg_yield_kg?: number | null;
  profitability_no_sub_pct?: number | null;
  profitability_with_sub_pct?: number | null;
  avg_price_per_cwt?: number | null;
  marketability_pct?: number | null;
  deltas?: {
    prev_year?: number | null;
    produced_pct?: number | null;
    yield_pct?: number | null;
    profit_with_sub_pct?: number | null;
    profit_no_sub_pct?: number | null;
    profit_comparable_basis?: "with_sub" | "no_sub";
    prev_farm_count?: number | null;
    farm_count_diff?: number | null;
    herd_pct?: number | null;
  };
  kpis?: OverviewKpiItem[] | Record<string, unknown>;
  trends:
    | Array<Record<string, unknown>>
    | { years: Array<string | number>; series: Record<string, number[]> };
  zones: Array<Record<string, unknown>>;
  status_distribution:
    | Array<{ status?: string; name?: string; count: number; share_pct?: number }>
    | Record<string, number>;
  top_farms_by_yield:
    | Array<Record<string, unknown>>
    | { columns: string[]; column_labels?: string[]; rows: TableRow[] };
  warnings: string[];
}

export interface FarmProfileYear {
  year: number;
  has_data: boolean;
  area_ha: number | null;
  herd_count: number | null;
  produced_cwt: number | null;
  sold_cwt: number | null;
  yield_kg: number | null;
  cost_per_cow_k: number | null;
  prod_cost_per_cwt: number | null;
  avg_sale_price_per_cwt: number | null;
  revenue_k: number | null;
  subsidy_k: number | null;
  profit_no_sub_k: number | null;
  profit_with_sub_k: number | null;
  profitability_no_sub_pct: number | null;
  profitability_with_sub_pct: number | null;
  status: string;
  region_avg_yield_kg: number | null;
  region_avg_prof_no_sub_pct: number | null;
  zone_avg_yield_kg: number | null;
  zone_avg_prof_no_sub_pct: number | null;
}

export interface FarmProfileResponse {
  org_name: string;
  raion_name: string;
  zona_name: string;
  years: FarmProfileYear[];
}

export interface AnomalyItem {
  kind: "logic" | "iqr";
  severity: "error" | "warning";
  organization: string;
  metric_name: string;
  message: string;
  value?: number | null;
  median?: number | null;
  lower_bound?: number | null;
  upper_bound?: number | null;
}

export interface AnomalyReport {
  method: string;
  count: number;
  message?: string;
  items: AnomalyItem[];
}

export interface TableDataResponse {
  name: string;
  display: string;
  kind: string;
  year: number;
  editable: boolean;
  columns: string[];
  column_labels: string[] | Record<string, string>;
  rows: TableRow[];
  anomaly: AnomalyReport | null;
}

export interface ReferencesResponse {
  names: string[];
}

export interface MutationResponse {
  ok: boolean;
  years?: string[];
}

export interface ImportExcelResponse {
  inserted: number;
  skipped: number;
  errors: string[];
  years?: string[];
}

export interface ReportQueryResponse {
  query_id: number;
  title: string;
  columns: string[];
  column_labels: string[] | Record<string, string>;
  rows: TableRow[];
  summary_text: string;
}

export interface SturgesResponse {
  year: number;
  org_count: number;
  groups_count: number;
}

export interface GroupingResponse {
  title: string;
  group_type: number;
  year: number;
  groups_count: number;
  interval: number;
  headers: string[];
  rows: TableRow[];
}

export interface DashboardRecommendation {
  metric?: string;
  chart_type?: string | null;
  chart_reason?: string | null;
  message?: string | null;
  related_metric?: string | null;
  by_metric?: Record<
    string,
    { chart_type?: string | null; chart_reason?: string | null; related_metric?: string | null }
  >;
}

export interface DashboardDataResponse {
  table_title: string;
  year: number;
  groups_count: number;
  headers: string[];
  categories: string[];
  series_by_metric: Record<string, number[]>;
  rows: TableRow[];
  recommendations?: DashboardRecommendation | null;
}

export interface FactorScatter {
  x_name: string;
  x: number[];
  y: number[];
  predictions?: number[];
  line_points?: Array<[number, number]>;
  curve_points?: Array<[number, number]>;
  equation?: string;
  r_squared?: number;
  correlation?: number;
  p_value?: number | null;
  slope?: number;
  intercept?: number;
  note?: string;
}

export interface CorrelationAnalyzeResponse {
  mode: "pair" | "multiple" | string;
  year: number;
  model_type: string;
  y_name: string;
  x_names: string[];
  organizations: string[];
  skipped_x: string[];
  report_text: string;
  source_columns: string[];
  source_rows: TableRow[];
  result: Record<string, unknown>;
  factor_scatters: FactorScatter[];
}

export interface CorrelationPredictResponse {
  text: string;
  predicted_y: number | null;
  ci_mean: [number, number] | null;
  ci_pred: [number, number] | null;
}

export interface SimulationScopesResponse {
  year: number;
  zones: string[];
  raions: string[];
  farms: string[];
  default_budget_k: number;
  active_count: number;
  total_deficit_k: number;
}

export interface FarmFinancialRecord {
  org_id: number;
  year: number;
  org_name: string;
  raion_name: string;
  zona_name: string;
  area_ha: number;
  herd_count: number;
  produced_cwt: number;
  sold_cwt: number;
  full_cost_k: number;
  revenue_k: number;
  subsidy_k: number;
}

export interface FarmMetrics extends Partial<FarmFinancialRecord> {
  record?: FarmFinancialRecord;
  profit_no_sub_k: number;
  profit_with_sub_k: number;
  profitability_no_sub_pct: number | null;
  profitability_with_sub_pct: number | null;
  cost_recovery_no_sub: number | null;
  cost_recovery_with_sub: number | null;
  avg_price_per_cwt: number | null;
  full_cost_per_cwt: number | null;
  breakeven_price_no_sub: number | null;
  breakeven_price_with_sub: number | null;
  safety_margin_no_sub_pct: number | null;
  safety_margin_with_sub_pct: number | null;
  subsidy_per_cwt: number | null;
  subsidy_share_pct: number | null;
  status: string;
}

export interface AggregatedMetrics {
  farm_count: number;
  active_count: number;
  inactive_count: number;
  total_sold_cwt: number;
  total_cost_k: number;
  total_revenue_k: number;
  total_subsidy_k: number;
  total_deficit_k: number;
  profit_no_sub_k: number;
  profit_with_sub_k: number;
  profitability_no_sub_pct: number | null;
  profitability_with_sub_pct: number | null;
  cost_recovery_no_sub: number | null;
  cost_recovery_with_sub: number | null;
  avg_price_per_cwt: number | null;
  breakeven_price_no_sub: number | null;
  breakeven_price_with_sub: number | null;
  safety_margin_no_sub_pct: number | null;
  safety_margin_with_sub_pct: number | null;
  sustainable_count: number;
  dependent_count: number;
  loss_count: number;
}

export interface SimulationAnalyzeResponse {
  farms: FarmMetrics[];
  summary: AggregatedMetrics;
  warnings: string[];
}

export interface ScenarioFarmComparison {
  base: FarmMetrics;
  scenario: FarmMetrics;
  delta_profit_with_sub_k: number;
  delta_prof_with_sub_pct: number | null;
}

export interface SimulationWhatIfResponse {
  params: ScenarioParams;
  base: SimulationAnalyzeResponse;
  scenario: SimulationAnalyzeResponse;
  comparisons: ScenarioFarmComparison[];
  warnings: string[];
}

export interface OptimizationFarmRow extends Partial<FarmFinancialRecord> {
  record?: FarmFinancialRecord;
  fact_subsidy_k: number;
  opt_subsidy_k: number;
  delta_subsidy_k: number;
  fact_profit_k: number;
  opt_profit_k: number;
  fact_prof_pct: number | null;
  opt_prof_pct: number | null;
  fact_status: string;
  opt_status: string;
}

export interface SimulationOptimizeResponse {
  strategy: string;
  requested_budget_k: number;
  allocated_budget_k: number;
  unspent_budget_k: number;
  per_farm_cap_k: number | null;
  fact_summary: AggregatedMetrics;
  opt_summary: AggregatedMetrics;
  fact_min_prof_pct: number | null;
  opt_min_prof_pct: number | null;
  status_message: string;
  warnings: string[];
  solver_success: boolean;
  rows: OptimizationFarmRow[];
}

export interface AiReportResponse {
  report: string;
  model: string;
}

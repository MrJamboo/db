import type {
  AiReportResponse,
  CorrelationAnalyzeResponse,
  CorrelationPredictResponse,
  DashboardDataResponse,
  FarmProfileResponse,
  GroupingResponse,
  ImportExcelResponse,
  MetaResponse,
  MutationResponse,
  OverviewResponse,
  ReferencesResponse,
  ReportQueryResponse,
  SimulationAnalyzeResponse,
  SimulationOptimizeResponse,
  SimulationScopesResponse,
  SimulationWhatIfResponse,
  SturgesResponse,
  TableCell,
  TableDataResponse,
  TableRow,
} from "./types";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status = 500) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function extractErrorMessage(res: Response): Promise<string> {
  const fallback = `Ошибка сервера (${res.status})`;
  try {
    const text = await res.text();
    if (!text) return fallback;
    try {
      const parsed = JSON.parse(text) as { detail?: unknown; message?: unknown };
      if (typeof parsed.detail === "string") return parsed.detail;
      if (Array.isArray(parsed.detail)) {
        const msgs = parsed.detail
          .map((item) => {
            if (typeof item === "string") return item;
            if (item && typeof item === "object" && "msg" in item) {
              return String((item as { msg: unknown }).msg);
            }
            return JSON.stringify(item);
          })
          .filter(Boolean);
        if (msgs.length) return msgs.join("; ");
      }
      if (typeof parsed.message === "string") return parsed.message;
    } catch {
      return text;
    }
    return fallback;
  } catch {
    return fallback;
  }
}

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: {
      Accept: "application/json",
      ...(init?.body && !(init.body instanceof FormData)
        ? { "Content-Type": "application/json" }
        : {}),
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!res.ok) {
    throw new ApiError(await extractErrorMessage(res), res.status);
  }
  return (await res.json()) as T;
}

export function triggerBlobDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export const api = {
  getMeta(): Promise<MetaResponse> {
    return requestJson<MetaResponse>("/api/meta");
  },

  getOverview(year: number | string): Promise<OverviewResponse> {
    return requestJson<OverviewResponse>(`/api/overview?year=${encodeURIComponent(String(year))}`);
  },

  getFarmProfile(orgName: string): Promise<FarmProfileResponse> {
    return requestJson<FarmProfileResponse>(`/api/farms/${encodeURIComponent(orgName)}/profile`);
  },

  getTableData(
    name: string,
    year?: number | string,
    columns?: string[]
  ): Promise<TableDataResponse> {
    const params = new URLSearchParams();
    if (year !== undefined && year !== null && String(year) !== "") {
      params.set("year", String(year));
    }
    if (columns && columns.length > 0) {
      params.set("columns", columns.join(","));
    }
    const qs = params.toString();
    return requestJson<TableDataResponse>(
      `/api/tables/${encodeURIComponent(name)}${qs ? `?${qs}` : ""}`
    );
  },

  getReferences(tableName: string, year?: number | string): Promise<ReferencesResponse> {
    const qs = year !== undefined && year !== null ? `?year=${encodeURIComponent(String(year))}` : "";
    return requestJson<ReferencesResponse>(`/api/references/${encodeURIComponent(tableName)}${qs}`);
  },

  createRecord(tableName: string, payload: Record<string, unknown>): Promise<MutationResponse> {
    return requestJson<MutationResponse>(`/api/tables/${encodeURIComponent(tableName)}`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  updateRecord(tableName: string, payload: Record<string, unknown>): Promise<MutationResponse> {
    return requestJson<MutationResponse>(`/api/tables/${encodeURIComponent(tableName)}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  },

  deleteRecord(tableName: string, rowValues: TableCell[]): Promise<MutationResponse> {
    return requestJson<MutationResponse>(`/api/tables/${encodeURIComponent(tableName)}`, {
      method: "DELETE",
      body: JSON.stringify({ row_values: rowValues }),
    });
  },

  async exportExcel(params: {
    filename: string;
    header_lines: string[];
    columns: string[];
    rows: TableRow[];
  }): Promise<void> {
    const res = await fetch("/api/excel/export", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(params),
    });
    if (!res.ok) {
      throw new ApiError(await extractErrorMessage(res), res.status);
    }
    const blob = await res.blob();
    const fname = params.filename.endsWith(".xlsx") ? params.filename : `${params.filename}.xlsx`;
    triggerBlobDownload(blob, fname);
  },

  async downloadExcelTemplate(): Promise<void> {
    const res = await fetch("/api/excel/template");
    if (!res.ok) {
      throw new ApiError(await extractErrorMessage(res), res.status);
    }
    const blob = await res.blob();
    triggerBlobDownload(blob, "import_template.xlsx");
  },

  async importExcel(file: File, year: number | string): Promise<ImportExcelResponse> {
    const form = new FormData();
    form.append("file", file);
    form.append("year", String(year));
    const res = await fetch("/api/excel/import", {
      method: "POST",
      body: form,
    });
    if (!res.ok) {
      throw new ApiError(await extractErrorMessage(res), res.status);
    }
    return (await res.json()) as ImportExcelResponse;
  },

  runReportQuery(payload: {
    query_id: number;
    op_symbol: string;
    threshold: number | string | null;
    year: number;
  }): Promise<ReportQueryResponse> {
    return requestJson<ReportQueryResponse>("/api/reports/query", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  getSturges(year: number): Promise<SturgesResponse> {
    return requestJson<SturgesResponse>(`/api/reports/sturges?year=${encodeURIComponent(String(year))}`);
  },

  runGrouping(payload: {
    group_type: number;
    groups_count: number;
    year: number;
    use_sturges: boolean;
  }): Promise<GroupingResponse> {
    return requestJson<GroupingResponse>("/api/reports/grouping", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  getDashboardData(payload: {
    table_title: string;
    groups_count: number;
    year: number;
    metric?: string;
  }): Promise<DashboardDataResponse> {
    return requestJson<DashboardDataResponse>("/api/reports/dashboard-data", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  analyzeCorrelation(payload: {
    year: number;
    model_type: string;
    y_name: string;
    x_names: string[];
  }): Promise<CorrelationAnalyzeResponse> {
    return requestJson<CorrelationAnalyzeResponse>("/api/correlation/analyze", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  predictCorrelation(payload: {
    year: number;
    model_type: string;
    y_name: string;
    x_names: string[];
    x_values: number[];
  }): Promise<CorrelationPredictResponse> {
    return requestJson<CorrelationPredictResponse>("/api/correlation/predict", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  getSimulationScopes(year: number): Promise<SimulationScopesResponse> {
    return requestJson<SimulationScopesResponse>(
      `/api/simulation/scopes?year=${encodeURIComponent(String(year))}`
    );
  },

  analyzeSimulation(payload: {
    year: number;
    scope_level: string;
    scope_value: string | null;
  }): Promise<SimulationAnalyzeResponse> {
    return requestJson<SimulationAnalyzeResponse>("/api/simulation/analyze", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  runWhatIf(payload: {
    year: number;
    scope_level: string;
    scope_value: string | null;
    price_delta_pct: number;
    cost_delta_pct: number;
    volume_delta_pct: number;
    subsidy_delta_pct: number;
  }): Promise<SimulationWhatIfResponse> {
    return requestJson<SimulationWhatIfResponse>("/api/simulation/whatif", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  optimizeSubsidies(payload: {
    year: number;
    scope_level: string;
    scope_value: string | null;
    strategy: string;
    budget_k: number;
    per_farm_cap_k: number | null;
    distribute_remainder: boolean;
  }): Promise<SimulationOptimizeResponse> {
    return requestJson<SimulationOptimizeResponse>("/api/simulation/optimize", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  generateAiReport(rows: TableRow[]): Promise<AiReportResponse> {
    return requestJson<AiReportResponse>("/api/ai/report", {
      method: "POST",
      body: JSON.stringify({ rows }),
    });
  },
};

import React, { useEffect, useMemo, useState } from "react";
import type { EChartsOption } from "echarts";
import { AlertTriangle, Building2, MapPin } from "lucide-react";
import { api } from "../api/client";
import type { FarmProfileResponse } from "../api/types";
import {
  AXIS_LABEL_STYLE,
  AXIS_LINE_STYLE,
  SPLIT_LINE_STYLE,
  baseChartOptions,
} from "../lib/chartTheme";
import { formatInteger, formatNumber, formatPercent, isFiniteNumber } from "../lib/format";
import { EChartBox } from "./EChartBox";
import { Modal } from "./Modal";
import { StatusBadge } from "./StatusBadge";

interface FarmProfileModalProps {
  orgName: string | null;
  onClose: () => void;
}

export const FarmProfileModal: React.FC<FarmProfileModalProps> = ({ orgName, onClose }) => {
  const [profile, setProfile] = useState<FarmProfileResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!orgName) {
      setProfile(null);
      setError(null);
      return;
    }

    let cancelled = false;
    setLoading(true);
    setError(null);
    setProfile(null);

    api
      .getFarmProfile(orgName)
      .then((res) => {
        if (!cancelled) setProfile(res);
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Не удалось загрузить профиль хозяйства");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [orgName]);

  const yieldChartOption = useMemo<EChartsOption>(() => {
    if (!profile) return {};
    const years = profile.years.map((y) => `${y.year}`);
    const farmYield = profile.years.map((y) => (y.has_data && isFiniteNumber(y.yield_kg) ? y.yield_kg : null));
    const regionYield = profile.years.map((y) => (isFiniteNumber(y.region_avg_yield_kg) ? y.region_avg_yield_kg : null));

    return {
      ...baseChartOptions(),
      grid: { top: 38, right: 16, bottom: 28, left: 52, containLabel: true },
      tooltip: {
        ...baseChartOptions().tooltip,
        trigger: "axis",
        valueFormatter: (val) => (isFiniteNumber(Number(val)) ? `${formatNumber(Number(val), 0)} кг/гол.` : "—"),
      },
      legend: {
        top: 0,
        right: 4,
        itemWidth: 12,
        itemHeight: 8,
        textStyle: { color: "#4E5D55", fontSize: 11.5 },
      },
      xAxis: {
        type: "category",
        data: years,
        axisLine: AXIS_LINE_STYLE,
        axisLabel: AXIS_LABEL_STYLE,
      },
      yAxis: {
        type: "value",
        name: "кг/гол.",
        nameTextStyle: { color: "#7D8A82", fontSize: 11 },
        axisLabel: {
          ...AXIS_LABEL_STYLE,
          formatter: (val: number) => formatNumber(val, 0),
        },
        splitLine: SPLIT_LINE_STYLE,
      },
      series: [
        {
          name: "Хозяйство",
          type: "bar",
          barMaxWidth: 34,
          data: farmYield,
          itemStyle: { color: "#1B5E3F", borderRadius: [5, 5, 0, 0] },
        },
        {
          name: "Средний по краю",
          type: "line",
          smooth: 0.2,
          symbol: "circle",
          symbolSize: 7,
          connectNulls: true,
          data: regionYield,
          lineStyle: { width: 2.2, type: "dashed", color: "#1D6F8A" },
          itemStyle: { color: "#1D6F8A", borderWidth: 2, borderColor: "#FFFFFF" },
        },
      ],
    };
  }, [profile]);

  const profChartOption = useMemo<EChartsOption>(() => {
    if (!profile) return {};
    const years = profile.years.map((y) => `${y.year}`);
    const farmProf = profile.years.map((y) => {
      if (!y.has_data || !isFiniteNumber(y.profitability_no_sub_pct)) return null;
      const val = y.profitability_no_sub_pct;
      return {
        value: val,
        itemStyle: {
          color: val >= 0 ? "#1B5E3F" : "#C0392B",
          borderRadius: val >= 0 ? [5, 5, 0, 0] : [0, 0, 5, 5],
        },
      };
    });
    const regionProf = profile.years.map((y) =>
      isFiniteNumber(y.region_avg_prof_no_sub_pct) ? y.region_avg_prof_no_sub_pct : null
    );

    return {
      ...baseChartOptions(),
      grid: { top: 38, right: 16, bottom: 28, left: 48, containLabel: true },
      tooltip: {
        ...baseChartOptions().tooltip,
        trigger: "axis",
        valueFormatter: (val) => (isFiniteNumber(Number(val)) ? `${formatNumber(Number(val), 1)}%` : "—"),
      },
      legend: {
        top: 0,
        right: 4,
        itemWidth: 12,
        itemHeight: 8,
        textStyle: { color: "#4E5D55", fontSize: 11.5 },
      },
      xAxis: {
        type: "category",
        data: years,
        axisLine: AXIS_LINE_STYLE,
        axisLabel: AXIS_LABEL_STYLE,
      },
      yAxis: {
        type: "value",
        name: "%",
        nameTextStyle: { color: "#7D8A82", fontSize: 11 },
        axisLabel: {
          ...AXIS_LABEL_STYLE,
          formatter: (val: number) => `${formatNumber(val, 0)}%`,
        },
        splitLine: SPLIT_LINE_STYLE,
      },
      series: [
        {
          name: "Хозяйство",
          type: "bar",
          barMaxWidth: 34,
          data: farmProf,
        },
        {
          name: "Средняя по краю",
          type: "line",
          smooth: 0.2,
          symbol: "circle",
          symbolSize: 7,
          connectNulls: true,
          data: regionProf,
          lineStyle: { width: 2.2, type: "dashed", color: "#1D6F8A" },
          itemStyle: { color: "#1D6F8A", borderWidth: 2, borderColor: "#FFFFFF" },
        },
      ],
    };
  }, [profile]);

  const title = profile?.org_name ?? orgName ?? "Профиль хозяйства";

  return (
    <Modal
      open={Boolean(orgName)}
      title={title}
      onClose={onClose}
      size="lg"
      testId="farm-profile-modal"
      footer={
        <button type="button" className="btn" onClick={onClose} data-testid="farm-profile-close">
          Закрыть
        </button>
      }
    >
      {loading && (
        <div className="loading-box" data-testid="farm-profile-loading">
          <div className="spinner" />
          <span>Загружаем профиль хозяйства за 2022–2024 гг...</span>
        </div>
      )}

      {error && !loading && (
        <div className="alert alert-crimson" data-testid="farm-profile-error">
          <div className="alert-content">
            <AlertTriangle size={16} className="alert-icon" />
            <span>{error}</span>
          </div>
        </div>
      )}

      {profile && !loading && (
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              flexWrap: "wrap",
              gap: 10,
              padding: "10px 14px",
              backgroundColor: "var(--bg-subtle)",
              border: "1px solid var(--border)",
              borderRadius: "var(--radius-sm)",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 14, flexWrap: "wrap", fontSize: 13 }}>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 6, color: "var(--ink)" }}>
                <Building2 size={15} color="#1B5E3F" />
                <strong>{profile.org_name}</strong>
              </span>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 5, color: "var(--ink-secondary)" }}>
                <MapPin size={14} />
                {profile.raion_name || "—"}
              </span>
            </div>
            {profile.zona_name && (
              <span className="badge badge-brand" data-testid="farm-profile-zone">
                {profile.zona_name}
              </span>
            )}
          </div>

          <div className="grid-2">
            <div className="card card-compact">
              <div className="card-header" style={{ marginBottom: 6 }}>
                <div>
                  <h4 className="card-title" style={{ fontSize: 13.5 }}>
                    Среднегодовой удой (кг/гол.)
                  </h4>
                  <p className="card-subtitle" style={{ fontSize: 11.5 }}>
                    Хозяйство в сравнении со средним по краю
                  </p>
                </div>
              </div>
              <EChartBox option={yieldChartOption} height={225} testId="farm-profile-yield-chart" />
            </div>

            <div className="card card-compact">
              <div className="card-header" style={{ marginBottom: 6 }}>
                <div>
                  <h4 className="card-title" style={{ fontSize: 13.5 }}>
                    Рентабельность без субсидий (%)
                  </h4>
                  <p className="card-subtitle" style={{ fontSize: 11.5 }}>
                    Сопоставимая операционная рентабельность
                  </p>
                </div>
              </div>
              <EChartBox option={profChartOption} height={225} testId="farm-profile-prof-chart" />
            </div>
          </div>

          <div className="datatable-wrap" data-testid="farm-profile-table">
            <div className="datatable-scroll" style={{ maxHeight: "none" }}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Год</th>
                    <th style={{ textAlign: "right" }}>Поголовье</th>
                    <th style={{ textAlign: "right" }}>Произведено, ц</th>
                    <th style={{ textAlign: "right" }}>Удой, кг</th>
                    <th style={{ textAlign: "right" }}>Себестоимость 1 ц</th>
                    <th style={{ textAlign: "right" }}>Цена 1 ц</th>
                    <th style={{ textAlign: "right" }}>Рентаб. без субс.</th>
                    <th>Статус</th>
                  </tr>
                </thead>
                <tbody>
                  {profile.years.map((row) => (
                    <tr key={row.year}>
                      <td style={{ fontWeight: 600 }}>{row.year}</td>
                      {row.has_data ? (
                        <>
                          <td className="cell-num">{formatInteger(row.herd_count)}</td>
                          <td className="cell-num">{formatNumber(row.produced_cwt, 0)}</td>
                          <td className="cell-num">{formatNumber(row.yield_kg, 0)}</td>
                          <td className="cell-num">
                            {isFiniteNumber(row.prod_cost_per_cwt)
                              ? `${formatNumber(row.prod_cost_per_cwt, 0)} ₽`
                              : "—"}
                          </td>
                          <td className="cell-num">
                            {isFiniteNumber(row.avg_sale_price_per_cwt)
                              ? `${formatNumber(row.avg_sale_price_per_cwt, 0)} ₽`
                              : "—"}
                          </td>
                          <td className="cell-num">{formatPercent(row.profitability_no_sub_pct, 1)}</td>
                          <td>
                            <StatusBadge status={row.status || "—"} />
                          </td>
                        </>
                      ) : (
                        <td
                          colSpan={7}
                          style={{
                            textAlign: "center",
                            color: "var(--ink-muted)",
                            fontStyle: "italic",
                          }}
                        >
                          Нет отчётности
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </Modal>
  );
};

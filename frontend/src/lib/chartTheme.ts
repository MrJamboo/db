import type { EChartsOption } from "echarts";

export const AGRARIAN_PALETTE = [
  "#1B5E3F", // Deep Forest Emerald
  "#1D6F8A", // Slate Teal
  "#C97A16", // Amber
  "#4C8B6B", // Muted Sage Emerald
  "#3B8AA3", // Light Teal
  "#64746B", // Slate
  "#C0392B", // Crimson
  "#916B3A", // Warm Ochre
];

export const STATUS_COLOR_MAP: Record<string, string> = {
  "Устойчиво прибыльное": "#1B5E3F",
  "Зависимо от субсидий": "#C97A16",
  "Убыточное": "#C0392B",
  "Нет реализации": "#64746B",
};

export const FONT_FAMILY =
  '"Inter", "Manrope", "Segoe UI", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif';

export function baseChartOptions(): Partial<EChartsOption> {
  return {
    color: AGRARIAN_PALETTE,
    textStyle: {
      fontFamily: FONT_FAMILY,
      color: "#16201B",
    },
    tooltip: {
      backgroundColor: "#FFFFFF",
      borderColor: "#DFE4DC",
      borderWidth: 1,
      padding: [10, 12],
      textStyle: {
        color: "#16201B",
        fontSize: 12.5,
        fontFamily: FONT_FAMILY,
      },
      extraCssText: "box-shadow: 0 4px 14px rgba(22, 32, 27, 0.10); border-radius: 8px;",
    },
    grid: {
      top: 40,
      right: 20,
      bottom: 42,
      left: 56,
      containLabel: true,
    },
  };
}

export const AXIS_LINE_STYLE = {
  lineStyle: {
    color: "#DFE4DC",
  },
};

export const SPLIT_LINE_STYLE = {
  lineStyle: {
    color: "#EFF2EC",
    type: "dashed" as const,
  },
};

export const AXIS_LABEL_STYLE = {
  color: "#4E5D55",
  fontSize: 11.5,
  fontFamily: FONT_FAMILY,
};

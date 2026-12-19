import React, { useEffect, useRef } from "react";
import * as echarts from "echarts";
import type { EChartsOption } from "echarts";

interface EChartBoxProps {
  option: EChartsOption;
  height?: number | string;
  testId?: string;
  onPointClick?: (params: unknown) => void;
}

export const EChartBox: React.FC<EChartBoxProps> = ({
  option,
  height = 320,
  testId,
  onPointClick,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const chart = echarts.init(el, undefined, { renderer: "canvas" });
    chartRef.current = chart;

    const observer = new ResizeObserver(() => {
      chart.resize();
    });
    observer.observe(el);

    return () => {
      observer.disconnect();
      chart.dispose();
      chartRef.current = null;
    };
  }, []);

  useEffect(() => {
    const chart = chartRef.current;
    if (!chart) return;
    chart.setOption(option, { notMerge: true, lazyUpdate: false });
  }, [option]);

  useEffect(() => {
    const chart = chartRef.current;
    if (!chart || !onPointClick) return;
    const handler = (params: unknown) => onPointClick(params);
    chart.on("click", handler);
    return () => {
      chart.off("click", handler);
    };
  }, [onPointClick]);

  return (
    <div
      ref={containerRef}
      data-testid={testId}
      style={{
        width: "100%",
        height: typeof height === "number" ? `${height}px` : height,
      }}
    />
  );
};

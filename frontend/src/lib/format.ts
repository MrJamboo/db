export function isFiniteNumber(v: unknown): v is number {
  return typeof v === "number" && Number.isFinite(v);
}

export function formatNumber(
  value: number | null | undefined,
  decimals = 1
): string {
  if (!isFiniteNumber(value)) return "—";
  return value.toLocaleString("ru-RU", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

export function formatInteger(value: number | null | undefined): string {
  if (!isFiniteNumber(value)) return "—";
  return Math.round(value).toLocaleString("ru-RU");
}

export function formatCompactCurrencyK(valueK: number | null | undefined): string {
  if (!isFiniteNumber(valueK)) return "—";
  const abs = Math.abs(valueK);
  if (abs >= 1_000_000) {
    return `${formatNumber(valueK / 1_000_000, 2)} млрд ₽`;
  }
  if (abs >= 1_000) {
    return `${formatNumber(valueK / 1_000, 1)} млн ₽`;
  }
  return `${formatNumber(valueK, 1)} тыс. ₽`;
}

export function formatPercent(
  value: number | null | undefined,
  decimals = 1
): string {
  if (!isFiniteNumber(value)) return "—";
  return `${formatNumber(value, decimals)}%`;
}

export function formatDelta(
  value: number | null | undefined,
  decimals = 1,
  suffix = ""
): { text: string; tone: "positive" | "negative" | "neutral" } {
  if (!isFiniteNumber(value)) {
    return { text: "—", tone: "neutral" };
  }
  if (Math.abs(value) < 1e-6) {
    return { text: `0${suffix ? ` ${suffix}` : ""}`, tone: "neutral" };
  }
  const sign = value > 0 ? "+" : "−";
  const formatted = formatNumber(Math.abs(value), decimals);
  return {
    text: `${sign}${formatted}${suffix}`,
    tone: value > 0 ? "positive" : "negative",
  };
}

export function formatCell(value: unknown): string {
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "number") {
    if (!Number.isFinite(value)) return "—";
    if (Number.isInteger(value)) {
      // Avoid thousand-separator confusion on 4-digit years like 2022
      if (value >= 1900 && value <= 2100) return String(value);
      return value.toLocaleString("ru-RU");
    }
    return value.toLocaleString("ru-RU", {
      minimumFractionDigits: 1,
      maximumFractionDigits: 2,
    });
  }
  return String(value);
}

export function formatPValue(p: number | null | undefined): string {
  if (!isFiniteNumber(p)) return "—";
  if (p < 0.001) return `${p.toExponential(2)} ***`;
  if (p < 0.01) return `${p.toFixed(4)} **`;
  if (p < 0.05) return `${p.toFixed(4)} *`;
  return p.toFixed(4);
}

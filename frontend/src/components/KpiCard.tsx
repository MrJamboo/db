import React from "react";
import { ArrowDownRight, ArrowUpRight, Minus } from "lucide-react";

interface KpiCardProps {
  label: string;
  value: string;
  unit?: string;
  deltaText?: string;
  deltaTone?: "positive" | "negative" | "neutral";
  footnote?: string;
  testId?: string;
}

export const KpiCard: React.FC<KpiCardProps> = ({
  label,
  value,
  unit,
  deltaText,
  deltaTone = "neutral",
  footnote,
  testId,
}) => {
  return (
    <div className="kpi-card" data-testid={testId}>
      <div className="kpi-card-label">{label}</div>
      <div className="kpi-card-value">
        {value}
        {unit && <span className="kpi-card-unit">{unit}</span>}
      </div>
      {(deltaText || footnote) && (
        <div className="kpi-card-footer">
          {deltaText ? (
            <span className={`kpi-delta is-${deltaTone}`}>
              {deltaTone === "positive" && <ArrowUpRight size={13} />}
              {deltaTone === "negative" && <ArrowDownRight size={13} />}
              {deltaTone === "neutral" && <Minus size={13} />}
              {deltaText}
            </span>
          ) : (
            <span />
          )}
          {footnote && <span>{footnote}</span>}
        </div>
      )}
    </div>
  );
};

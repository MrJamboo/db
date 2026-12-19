import React from "react";

interface StatusBadgeProps {
  status: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status }) => {
  const s = status.trim();
  let cls = "badge-slate";
  if (s === "Устойчиво прибыльное" || s === "Рентабельное") {
    cls = "badge-brand";
  } else if (s === "Зависимо от субсидий") {
    cls = "badge-amber";
  } else if (s === "Убыточное" || s === "Нерентабельное") {
    cls = "badge-crimson";
  } else if (s === "Нет реализации") {
    cls = "badge-slate";
  }
  return <span className={`badge ${cls}`}>{status || "—"}</span>;
};

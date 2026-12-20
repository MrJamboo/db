import React from "react";
import { Lock, Menu, Printer } from "lucide-react";

interface TopBarProps {
  title: string;
  subtitle: string;
  years: string[];
  activeYear: string;
  onYearChange: (year: string) => void;
  readOnly?: boolean;
  actions?: React.ReactNode;
  onOpenMobileMenu: () => void;
}

export const TopBar: React.FC<TopBarProps> = ({
  title,
  subtitle,
  years,
  activeYear,
  onYearChange,
  readOnly = false,
  actions,
  onOpenMobileMenu,
}) => {
  return (
    <header className="topbar">
      <div className="topbar-left">
        <button
          type="button"
          className="topbar-menu-btn"
          onClick={onOpenMobileMenu}
          aria-label="Открыть меню"
        >
          <Menu size={18} />
        </button>
        <div className="topbar-titles">
          <h1 className="topbar-title" data-testid="page-title">
            {title}
          </h1>
          <p className="topbar-subtitle">{subtitle}</p>
        </div>
      </div>

      <div className="topbar-right">
        {readOnly && (
          <span
            className="badge badge-amber"
            title="Демо-режим (только чтение): редактирование базы данных отключено"
            data-testid="topbar-readonly-badge"
          >
            <Lock size={12} />
            Демо-режим
          </span>
        )}
        {actions}
        <button
          type="button"
          className="btn btn-sm"
          onClick={() => window.print()}
          title="Печать или сохранение отчёта в PDF"
          aria-label="Печать / PDF"
          data-testid="topbar-print-btn"
        >
          <Printer size={15} />
          <span className="topbar-print-label">Печать / PDF</span>
        </button>
        {years.length > 0 && (
          <div
            className="segmented"
            role="group"
            aria-label="Выбор отчётного года"
            data-testid="global-year-toggle"
          >
            {years.map((y) => (
              <button
                key={y}
                type="button"
                className={`segmented-btn ${activeYear === y ? "is-active" : ""}`}
                onClick={() => onYearChange(y)}
                data-testid={`year-btn-${y}`}
              >
                {y}
              </button>
            ))}
          </div>
        )}
      </div>
    </header>
  );
};

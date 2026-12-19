import React from "react";
import { Menu } from "lucide-react";

interface TopBarProps {
  title: string;
  subtitle: string;
  years: string[];
  activeYear: string;
  onYearChange: (year: string) => void;
  actions?: React.ReactNode;
  onOpenMobileMenu: () => void;
}

export const TopBar: React.FC<TopBarProps> = ({
  title,
  subtitle,
  years,
  activeYear,
  onYearChange,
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
        {actions}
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

import React from "react";
import {
  BarChart3,
  Database,
  FileSpreadsheet,
  GitBranch,
  Info,
  LayoutDashboard,
  SlidersHorizontal,
  type LucideIcon,
} from "lucide-react";

export type NavPageId =
  | "overview"
  | "database"
  | "reports"
  | "dashboard"
  | "correlation"
  | "simulation"
  | "about";

interface NavItem {
  id: NavPageId;
  label: string;
  icon: LucideIcon;
  section: "main" | "analytics" | "system";
}

export const NAV_ITEMS: NavItem[] = [
  { id: "overview", label: "Главная сводка", icon: LayoutDashboard, section: "main" },
  { id: "database", label: "База данных", icon: Database, section: "main" },
  { id: "reports", label: "Запросы и группировки", icon: FileSpreadsheet, section: "analytics" },
  { id: "dashboard", label: "Графики группировок", icon: BarChart3, section: "analytics" },
  { id: "correlation", label: "Корреляция и регрессия", icon: GitBranch, section: "analytics" },
  { id: "simulation", label: "Сценарии и субсидии", icon: SlidersHorizontal, section: "analytics" },
  { id: "about", label: "О программе", icon: Info, section: "system" },
];

interface SidebarProps {
  activePage: NavPageId;
  onNavigate: (page: NavPageId) => void;
  activeYear: string;
  farmCount: number | null;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activePage,
  onNavigate,
  activeYear,
  farmCount,
  mobileOpen,
  onCloseMobile,
}) => {
  const renderItems = (section: NavItem["section"]) =>
    NAV_ITEMS.filter((item) => item.section === section).map((item) => {
      const Icon = item.icon;
      const isActive = activePage === item.id;
      return (
        <button
          key={item.id}
          type="button"
          className={`sidebar-link ${isActive ? "is-active" : ""}`}
          onClick={() => {
            onNavigate(item.id);
            onCloseMobile();
          }}
          data-testid={`nav-${item.id}`}
        >
          <Icon size={17} strokeWidth={isActive ? 2.1 : 1.8} />
          <span>{item.label}</span>
        </button>
      );
    });

  return (
    <>
      {mobileOpen && (
        <div
          onClick={onCloseMobile}
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(22, 32, 27, 0.35)",
            zIndex: 25,
          }}
        />
      )}
      <aside className={`sidebar ${mobileOpen ? "is-open" : ""}`} aria-label="Навигация">
        <div className="sidebar-brand">
          <div className="sidebar-emblem" aria-hidden="true">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
              <path
                d="M4 19V11M9 19V7M14 19V13M19 19V5"
                stroke="currentColor"
                strokeWidth="2.2"
                strokeLinecap="round"
              />
              <path
                d="M19 5C19 5 16.5 8 14 9.5"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinecap="round"
              />
            </svg>
          </div>
          <div className="sidebar-brand-text">
            <span className="sidebar-brand-title">Красноярский ГАУ</span>
            <span className="sidebar-brand-sub">Аналитика АПК</span>
          </div>
        </div>

        <nav className="sidebar-nav">
          <div className="sidebar-section-label">Данные</div>
          {renderItems("main")}

          <div className="sidebar-section-label" style={{ marginTop: 8 }}>
            Аналитика
          </div>
          {renderItems("analytics")}

          <div className="sidebar-section-label" style={{ marginTop: 8 }}>
            Справка
          </div>
          {renderItems("system")}
        </nav>

        <div className="sidebar-footer" data-testid="sidebar-footer">
          <div className="sidebar-footer-row">
            <span>Активный год БД</span>
            <span className="sidebar-footer-val">{activeYear || "—"}</span>
          </div>
          <div className="sidebar-footer-row">
            <span>Хозяйств в выборке</span>
            <span className="sidebar-footer-val">
              {farmCount !== null ? farmCount.toLocaleString("ru-RU") : "—"}
            </span>
          </div>
        </div>
      </aside>
    </>
  );
};

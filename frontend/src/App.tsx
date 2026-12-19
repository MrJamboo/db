import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle, RefreshCw } from "lucide-react";
import { api } from "./api/client";
import type { MetaResponse } from "./api/types";
import { Sidebar, type NavPageId } from "./components/Sidebar";
import { ToastProvider } from "./components/Toast";
import { TopBar } from "./components/TopBar";
import { AboutPage } from "./pages/AboutPage";
import { CorrelationPage } from "./pages/CorrelationPage";
import { DashboardPage } from "./pages/DashboardPage";
import { DatabasePage } from "./pages/DatabasePage";
import { OverviewPage } from "./pages/OverviewPage";
import { ReportsPage } from "./pages/ReportsPage";
import { SimulationPage } from "./pages/SimulationPage";

const PAGE_HEADERS: Record<NavPageId, { title: string; subtitle: string }> = {
  overview: {
    title: "Главная сводка",
    subtitle: "Ключевые показатели отрасли, динамика и финансовая устойчивость хозяйств",
  },
  database: {
    title: "База данных",
    subtitle: "Таблицы, расчётные показатели, контроль аномалий и импорт/экспорт Excel",
  },
  reports: {
    title: "Запросы и группировки",
    subtitle: "Готовые аналитические запросы и интервальные группировки по Стерджесу",
  },
  dashboard: {
    title: "Дашборд аналитики",
    subtitle: "Интерактивный конструктор диаграмм с умными рекомендациями и отчётом ИИ",
  },
  correlation: {
    title: "Корреляция и регрессия",
    subtitle: "Парное и множественное регрессионное моделирование и прогнозирование",
  },
  simulation: {
    title: "Сценарии и субсидии",
    subtitle: "Оценка окупаемости, симулятор «Что-если» и оптимизация господдержки",
  },
  about: {
    title: "О программе",
    subtitle: "Сведения об университете, авторах, модулях системы и статусе сервисов",
  },
};

const AppShell: React.FC = () => {
  const [meta, setMeta] = useState<MetaResponse | null>(null);
  const [metaError, setMetaError] = useState<string | null>(null);
  const [activePage, setActivePage] = useState<NavPageId>("overview");
  const [activeYear, setActiveYear] = useState<string>("2022");
  const [farmCount, setFarmCount] = useState<number | null>(null);
  const [mobileOpen, setMobileOpen] = useState(false);

  const loadMeta = useCallback(() => {
    setMetaError(null);
    api
      .getMeta()
      .then((res) => {
        setMeta(res);
        const years = (res.years ?? []).map(String);
        setActiveYear((prev) => {
          if (years.includes(prev)) return prev;
          return years.includes("2022") ? "2022" : years[0] ?? "2022";
        });
      })
      .catch((err) => {
        setMetaError(err instanceof Error ? err.message : "Не удалось подключиться к API");
      });
  }, []);

  useEffect(() => {
    loadMeta();
  }, [loadMeta]);

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "auto" });
  }, [activePage]);

  const handleYearsUpdated = useCallback(
    (newYears?: string[]) => {
      if (newYears && newYears.length > 0) {
        setMeta((prev) => (prev ? { ...prev, years: newYears.map(String) } : prev));
      } else {
        loadMeta();
      }
    },
    [loadMeta]
  );

  if (metaError) {
    return (
      <div className="workspace" style={{ maxWidth: 680, marginTop: 64 }}>
        <div className="alert alert-crimson" data-testid="app-meta-error">
          <div className="alert-content">
            <AlertTriangle size={18} className="alert-icon" />
            <div>
              <strong>Сервер аналитики недоступен</strong>
              <div style={{ marginTop: 4 }}>{metaError}</div>
            </div>
          </div>
          <button type="button" className="btn btn-sm" onClick={loadMeta}>
            <RefreshCw size={14} />
            Повторить
          </button>
        </div>
      </div>
    );
  }

  if (!meta) {
    return (
      <div className="loading-box" style={{ minHeight: "100vh" }} data-testid="app-loading">
        <div className="spinner" />
        <span>Инициализация аналитической платформы Красноярского ГАУ...</span>
      </div>
    );
  }

  const headerInfo = PAGE_HEADERS[activePage];

  return (
    <div className="app-shell">
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
        activeYear={activeYear}
        farmCount={farmCount}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      <div className="main-area">
        <TopBar
          title={headerInfo.title}
          subtitle={headerInfo.subtitle}
          years={meta.years.map(String)}
          activeYear={activeYear}
          onYearChange={setActiveYear}
          onOpenMobileMenu={() => setMobileOpen(true)}
        />

        <main className="workspace">
          {activePage === "overview" && (
            <OverviewPage year={activeYear} onFarmCountKnown={setFarmCount} />
          )}
          {activePage === "database" && (
            <DatabasePage year={activeYear} meta={meta} onYearsUpdated={handleYearsUpdated} />
          )}
          {activePage === "reports" && <ReportsPage year={activeYear} meta={meta} />}
          {activePage === "dashboard" && <DashboardPage year={activeYear} meta={meta} />}
          {activePage === "correlation" && <CorrelationPage year={activeYear} meta={meta} />}
          {activePage === "simulation" && <SimulationPage year={activeYear} meta={meta} />}
          {activePage === "about" && (
            <AboutPage
              meta={meta}
              activeYear={activeYear}
              farmCount={farmCount}
              onNavigate={setActivePage}
            />
          )}
        </main>
      </div>
    </div>
  );
};

export const App: React.FC = () => (
  <ToastProvider>
    <AppShell />
  </ToastProvider>
);

export default App;

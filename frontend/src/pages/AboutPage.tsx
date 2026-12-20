import React from "react";
import {
  BarChart3,
  CheckCircle2,
  Database,
  FileSpreadsheet,
  GitBranch,
  GraduationCap,
  LayoutDashboard,
  SlidersHorizontal,
  Sparkles,
  AlertTriangle,
  type LucideIcon,
} from "lucide-react";
import type { MetaResponse } from "../api/types";
import type { NavPageId } from "../components/Sidebar";

interface AboutPageProps {
  meta: MetaResponse;
  activeYear: string;
  farmCount: number | null;
  onNavigate: (page: NavPageId) => void;
}

const MODULE_GUIDE: Array<{
  id: NavPageId;
  title: string;
  desc: string;
  icon: LucideIcon;
}> = [
  {
    id: "overview",
    title: "Главная сводка",
    desc: "Ключевые KPI молочного скотоводства, многолетние тренды (2022–2024), разрез по зонам края и лидеры по удою.",
    icon: LayoutDashboard,
  },
  {
    id: "database",
    title: "База данных",
    desc: "Просмотр и редактирование 6 базовых таблиц, 9 расчётных показателей, контроль аномалий и импорт/экспорт Excel.",
    icon: Database,
  },
  {
    id: "reports",
    title: "Запросы и группировки",
    desc: "5 готовых аналитических запросов по порогам и интервальные группировки по формуле Стерджеса с ИИ-анализом.",
    icon: FileSpreadsheet,
  },
  {
    id: "dashboard",
    title: "Графики группировок",
    desc: "Конструктор интерактивных диаграмм по таблицам группировок с умными рекомендациями и выводом в ИИ-отчёт.",
    icon: BarChart3,
  },
  {
    id: "correlation",
    title: "Корреляция и регрессия",
    desc: "Парный и множественный анализ (линейная, степенная, полиномиальная, экспоненциальная модели) и прогнозирование.",
    icon: GitBranch,
  },
  {
    id: "simulation",
    title: "Сценарии и субсидии",
    desc: "Оценка финансовой устойчивости, сценарное моделирование и стресс-тестирование, математическая оптимизация господдержки (MILP / LP).",
    icon: SlidersHorizontal,
  },
];

export const AboutPage: React.FC<AboutPageProps> = ({
  meta,
  activeYear,
  farmCount,
  onNavigate,
}) => {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }} data-testid="about-page">
      <section className="grid-2">
        <div className="card" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <div className="sidebar-emblem" style={{ width: 42, height: 42 }}>
              <GraduationCap size={22} />
            </div>
            <div>
              <h2 className="card-title" style={{ fontSize: 16 }}>
                Красноярский государственный аграрный университет
              </h2>
              <p className="card-subtitle">
                Информационно-аналитическая система молочного скотоводства АПК
              </p>
            </div>
          </div>

          <p style={{ margin: 0, color: "#4E5D55", lineHeight: 1.6 }}>
            Система предназначена для специалистов агропромышленного комплекса — зоотехников,
            экономистов, ветеринаров, а также преподавателей и студентов аграрных и экономических
            направлений подготовки.
          </p>

          <div
            style={{
              padding: "12px 14px",
              backgroundColor: "var(--bg-subtle)",
              border: "1px solid var(--border)",
              borderRadius: "var(--radius-sm)",
              fontSize: 13,
            }}
          >
            <strong>Разработчики:</strong> студенты Красноярского ГАУ{" "}
            <strong>Голубцов Георгий</strong> и <strong>Павлов Кирилл</strong>.
          </div>
        </div>

        <div className="card" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          <h2 className="card-title" style={{ fontSize: 16 }}>
            Состояние системы и базы данных
          </h2>

          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div className="sidebar-footer-row" style={{ fontSize: 13.5 }}>
              <span>Доступные годы отчётности</span>
              <span className="sidebar-footer-val">{meta.years.join(", ") || "—"}</span>
            </div>
            <div className="sidebar-footer-row" style={{ fontSize: 13.5 }}>
              <span>Активный год</span>
              <span className="sidebar-footer-val">{activeYear}</span>
            </div>
            <div className="sidebar-footer-row" style={{ fontSize: 13.5 }}>
              <span>Организаций за активный год</span>
              <span className="sidebar-footer-val">{farmCount ?? "—"}</span>
            </div>
            <div className="sidebar-footer-row" style={{ fontSize: 13.5 }}>
              <span>Модуль ИИ-аналитики (Mistral AI)</span>
              {meta.ai_configured ? (
                <span className="badge badge-brand">
                  <CheckCircle2 size={13} />
                  Подключён
                </span>
              ) : (
                <span
                  className="badge badge-amber"
                  title="Для ИИ-анализа задайте MISTRAL_API_KEY в .env или переменных окружения"
                >
                  <AlertTriangle size={13} />
                  Не настроен (.env)
                </span>
              )}
            </div>
            <div className="sidebar-footer-row" style={{ fontSize: 13.5 }}>
              <span>Расчётных показателей</span>
              <span className="sidebar-footer-val">{meta.calculated_metrics.length}</span>
            </div>
          </div>
        </div>
      </section>

      <section className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Руководство по модулям (6 рабочих разделов)</h2>
            <p className="card-subtitle">Нажмите на карточку модуля для быстрого перехода</p>
          </div>
        </div>

        <div className="grid-3">
          {MODULE_GUIDE.map((mod) => {
            const Icon = mod.icon;
            return (
              <button
                key={mod.id}
                type="button"
                onClick={() => onNavigate(mod.id)}
                className="card card-compact"
                style={{
                  textAlign: "left",
                  cursor: "pointer",
                  display: "flex",
                  flexDirection: "column",
                  gap: 8,
                  transition: "border-color 140ms ease, background-color 140ms ease",
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 8, color: "#1B5E3F" }}>
                  <Icon size={17} />
                  <strong style={{ fontSize: 14, color: "#16201B" }}>{mod.title}</strong>
                </div>
                <span style={{ fontSize: 12.5, color: "#4E5D55", lineHeight: 1.45 }}>
                  {mod.desc}
                </span>
              </button>
            );
          })}
        </div>
      </section>

      <section className="card card-compact">
        <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
          <Sparkles size={15} color="#1B5E3F" />
          <h2 className="card-title">Назначение системы</h2>
        </div>
        <p style={{ margin: 0, color: "#4E5D55", lineHeight: 1.6, fontSize: 13.5 }}>
          Одним из основных направлений деятельности Красноярского ГАУ является научная разработка
          обоснованных предложений и практических рекомендаций по эффективному развитию отраслей и
          подкомплексов АПК, включая молочное скотоводство. Платформа объединяет учётную базу данных,
          аналитические группировки, корреляционно-регрессионное моделирование, сценарное
          моделирование и стресс-тестирование, а также математическую оптимизацию распределения
          государственной поддержки.
        </p>
      </section>
    </div>
  );
};

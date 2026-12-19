import React, { useEffect, useState } from "react";
import { Copy, Download, Sparkles, AlertTriangle } from "lucide-react";
import { api, triggerBlobDownload } from "../api/client";
import type { TableRow } from "../api/types";
import { Modal } from "./Modal";
import { useToast } from "./Toast";

interface AiReportModalProps {
  open: boolean;
  onClose: () => void;
  rows: TableRow[] | null;
  aiConfigured?: boolean;
  title?: string;
}

export const AiReportModal: React.FC<AiReportModalProps> = ({
  open,
  onClose,
  rows,
  aiConfigured = true,
  title = "Аналитический отчёт ИИ",
}) => {
  const { showToast } = useToast();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [report, setReport] = useState<string>("");
  const [model, setModel] = useState<string>("");

  useEffect(() => {
    if (!open || !rows || rows.length === 0) return;
    let cancelled = false;
    setLoading(true);
    setError(null);
    setReport("");

    api
      .generateAiReport(rows)
      .then((res) => {
        if (cancelled) return;
        setReport(res.report);
        setModel(res.model);
      })
      .catch((err) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : "Не удалось сформировать ИИ-отчёт");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [open, rows]);

  const handleCopy = async () => {
    if (!report) return;
    try {
      await navigator.clipboard.writeText(report);
      showToast("Текст отчёта скопирован в буфер обмена", "success");
    } catch {
      showToast("Не удалось скопировать текст", "error");
    }
  };

  const handleDownloadTxt = () => {
    if (!report) return;
    const blob = new Blob([report], { type: "text/plain;charset=utf-8" });
    triggerBlobDownload(blob, "ai_analytics_report.txt");
    showToast("Файл отчёта сохранён", "success");
  };

  return (
    <Modal
      open={open}
      title={title}
      onClose={onClose}
      size="lg"
      testId="ai-report-modal"
      footer={
        <>
          <button
            type="button"
            className="btn"
            onClick={handleCopy}
            disabled={!report || loading}
            data-testid="ai-report-copy"
          >
            <Copy size={15} />
            Копировать
          </button>
          <button
            type="button"
            className="btn btn-primary"
            onClick={handleDownloadTxt}
            disabled={!report || loading}
            data-testid="ai-report-download"
          >
            <Download size={15} />
            Скачать .txt
          </button>
        </>
      }
    >
      {!aiConfigured && (
        <div className="alert alert-amber">
          <div className="alert-content">
            <AlertTriangle size={16} className="alert-icon" />
            <span>
              API-ключ Mistral AI не настроен на сервере. Добавьте{" "}
              <code>MISTRAL_API_KEY</code> в файл <code>.env</code> для генерации отчётов.
            </span>
          </div>
        </div>
      )}

      {loading && (
        <div className="loading-box" data-testid="ai-report-loading">
          <div className="spinner" />
          <span>Формируем аналитический отчёт на основе статистических данных...</span>
        </div>
      )}

      {error && !loading && (
        <div className="alert alert-crimson" data-testid="ai-report-error">
          <div className="alert-content">
            <AlertTriangle size={16} className="alert-icon" />
            <span>{error}</span>
          </div>
        </div>
      )}

      {report && !loading && (
        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          {model && (
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: 6,
                fontSize: 12,
                color: "#4E5D55",
              }}
            >
              <Sparkles size={14} color="#1B5E3F" />
              <span>Модель: {model}</span>
            </div>
          )}
          <pre className="report-pre" data-testid="ai-report-text">
            {report}
          </pre>
        </div>
      )}
    </Modal>
  );
};

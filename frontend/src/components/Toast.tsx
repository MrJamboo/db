import React, { createContext, useCallback, useContext, useState } from "react";
import { AlertCircle, CheckCircle2, Info, AlertTriangle, X } from "lucide-react";

export type ToastLevel = "success" | "error" | "warning" | "info";

interface ToastItem {
  id: number;
  message: string;
  level: ToastLevel;
}

interface ToastContextValue {
  showToast: (message: string, level?: ToastLevel) => void;
}

const ToastContext = createContext<ToastContextValue | null>(null);

let nextId = 1;

export const ToastProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  const removeToast = useCallback((id: number) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const showToast = useCallback(
    (message: string, level: ToastLevel = "info") => {
      const id = nextId++;
      setToasts((prev) => [...prev, { id, message, level }]);
      window.setTimeout(() => removeToast(id), 4200);
    },
    [removeToast]
  );

  return (
    <ToastContext.Provider value={{ showToast }}>
      {children}
      <div className="toast-stack" aria-live="polite" data-testid="toast-stack">
        {toasts.map((t) => (
          <div key={t.id} className={`toast is-${t.level}`} role="status">
            <span style={{ flexShrink: 0, marginTop: 1 }}>
              {t.level === "success" && <CheckCircle2 size={16} color="#1B5E3F" />}
              {t.level === "error" && <AlertCircle size={16} color="#C0392B" />}
              {t.level === "warning" && <AlertTriangle size={16} color="#C97A16" />}
              {t.level === "info" && <Info size={16} color="#1D6F8A" />}
            </span>
            <span style={{ flex: 1 }}>{t.message}</span>
            <button
              type="button"
              className="btn-ghost"
              onClick={() => removeToast(t.id)}
              aria-label="Закрыть уведомление"
              style={{
                border: "none",
                background: "transparent",
                padding: 2,
                cursor: "pointer",
                color: "#7D8A82",
              }}
            >
              <X size={14} />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
};

export function useToast(): ToastContextValue {
  const ctx = useContext(ToastContext);
  if (!ctx) {
    throw new Error("useToast must be used within ToastProvider");
  }
  return ctx;
}

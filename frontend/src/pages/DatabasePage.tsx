import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  Download,
  FileSpreadsheet,
  Lock,
  Pencil,
  Plus,
  Trash2,
  Upload,
} from "lucide-react";
import { api } from "../api/client";
import type {
  ImportExcelResponse,
  MetaResponse,
  TableDataResponse,
  TableRow,
} from "../api/types";
import { DataTable } from "../components/DataTable";
import { Modal } from "../components/Modal";
import { useToast } from "../components/Toast";

interface DatabasePageProps {
  year: string;
  meta: MetaResponse;
  onYearsUpdated: (years?: string[]) => void;
}

const COW_COLUMNS: Array<{ key: string; label: string }> = [
  { key: "god", label: "Год" },
  { key: "srednegodovoe_pogolovie", label: "Средне-годовое поголовье (гол.)" },
  { key: "zatrati_na_molochnoe_stado", label: "Затраты на молочное стадо (тыс. руб.)" },
  { key: "priplod", label: "Приплод (гол.)" },
  { key: "id_organization", label: "Организация" },
];

const MILK_COLUMNS: Array<{ key: string; label: string }> = [
  { key: "god", label: "Год" },
  { key: "proizvedeno_moloka", label: "Произведено молока (ц)" },
  { key: "proizvodstvennaya_sebestoimost_moloka", label: "Производственная себестоимость (тыс. руб.)" },
  { key: "realizovano_moloka", label: "Реализовано молока (ц)" },
  { key: "polnaya_sebestoimost_realizovanogo_moloka", label: "Полная себестоимость (тыс. руб.)" },
  { key: "virychka_ot_realizacii_moloka", label: "Выручка от реализации (тыс. руб.)" },
  { key: "gosudarstvennaya_podderska_molochnoy_otrasli", label: "Господдержка (тыс. руб.)" },
  { key: "id_organization", label: "Организация" },
];

const COW_INPUT_FIELDS = COW_COLUMNS.filter((c) => c.key !== "god" && c.key !== "id_organization");
const MILK_INPUT_FIELDS = MILK_COLUMNS.filter((c) => c.key !== "god" && c.key !== "id_organization");

const ADD_TABLE_TYPES = [
  { value: "subject", label: "Субъекты" },
  { value: "zona", label: "Зоны" },
  { value: "raion", label: "Районы" },
  { value: "organization", label: "Организации" },
  { value: "cow_milk", label: "Данные по молоку и коровам" },
] as const;

type AddTableType = (typeof ADD_TABLE_TYPES)[number]["value"];

function normalizeBaseTables(meta: MetaResponse): Array<{ value: string; label: string }> {
  return meta.tables.map((t) =>
    typeof t === "string"
      ? { value: t, label: t }
      : { value: t.name ?? t.display ?? "", label: t.display ?? t.name ?? "" }
  );
}

function normalizeExampleRows(
  raw: MetaResponse["import_example_rows"]
): Array<{ field: string; label: string; example: string }> {
  if (!Array.isArray(raw)) return [];
  return raw.map((item) => {
    if (Array.isArray(item)) {
      return { field: String(item[0]), label: String(item[1]), example: String(item[2]) };
    }
    return {
      field: String(item.key ?? item.field ?? ""),
      label: String(item.description ?? item.label ?? ""),
      example: String(item.example ?? ""),
    };
  });
}

export const DatabasePage: React.FC<DatabasePageProps> = ({ year, meta, onYearsUpdated }) => {
  const { showToast } = useToast();

  const baseTables = useMemo(() => normalizeBaseTables(meta), [meta]);
  const calcMetrics = useMemo(() => meta.calculated_metrics ?? [], [meta]);

  const [selectedName, setSelectedName] = useState<string>(() => {
    const milk = baseTables.find((t) => t.value === "milk" || t.label === "Данные по молоку");
    return milk ? milk.value : baseTables[0]?.value ?? "Данные по молоку";
  });

  const [selectedColumns, setSelectedColumns] = useState<string[]>([]);
  const [tableData, setTableData] = useState<TableDataResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedIndices, setSelectedIndices] = useState<number[]>([]);

  // Modals
  const [addOpen, setAddOpen] = useState(false);
  const [editOpen, setEditOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [importOpen, setImportOpen] = useState(false);

  // Add Modal state
  const [addType, setAddType] = useState<AddTableType>("cow_milk");
  const [addYear, setAddYear] = useState<string>(year);
  const [addName, setAddName] = useState("");
  const [addArea, setAddArea] = useState("");
  const [addParent, setAddParent] = useState("");
  const [addRefNames, setAddRefNames] = useState<string[]>([]);
  const [addCowValues, setAddCowValues] = useState<Record<string, string>>({});
  const [addMilkValues, setAddMilkValues] = useState<Record<string, string>>({});
  const [submitting, setSubmitting] = useState(false);

  // Edit Modal state
  const [editRow, setEditRow] = useState<TableRow | null>(null);
  const [editName, setEditName] = useState("");
  const [editYear, setEditYear] = useState("");
  const [editArea, setEditArea] = useState("");
  const [editParent, setEditParent] = useState("");
  const [editRefNames, setEditRefNames] = useState<string[]>([]);
  const [editValues, setEditValues] = useState<Record<string, string>>({});

  // Import Modal state
  const [importFile, setImportFile] = useState<File | null>(null);
  const [importYear, setImportYear] = useState<string>(year);
  const [importResult, setImportResult] = useState<ImportExcelResponse | null>(null);
  const [importing, setImporting] = useState(false);

  const isCowOrMilk =
    tableData?.name === "cow" ||
    tableData?.name === "milk" ||
    selectedName === "cow" ||
    selectedName === "milk" ||
    selectedName === "Данные по коровам" ||
    selectedName === "Данные по молоку";

  const availableColDefs = useMemo(() => {
    if (tableData?.name === "cow" || selectedName === "cow" || selectedName === "Данные по коровам") {
      return COW_COLUMNS;
    }
    if (tableData?.name === "milk" || selectedName === "milk" || selectedName === "Данные по молоку") {
      return MILK_COLUMNS;
    }
    return [];
  }, [tableData?.name, selectedName]);

  const loadTable = useCallback(() => {
    setLoading(true);
    setError(null);
    setSelectedIndices([]);
    api
      .getTableData(
        selectedName,
        year,
        isCowOrMilk && selectedColumns.length > 0 ? selectedColumns : undefined
      )
      .then((res) => {
        setTableData(res);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Ошибка загрузки таблицы");
      })
      .finally(() => setLoading(false));
  }, [selectedName, year, isCowOrMilk, selectedColumns]);

  useEffect(() => {
    loadTable();
  }, [loadTable]);

  const handleTableSelect = (val: string) => {
    setSelectedName(val);
    setSelectedColumns([]);
    setSelectedIndices([]);
  };

  const toggleColumnChip = (colKey: string) => {
    const allKeys = availableColDefs.map((c) => c.key);
    const current = selectedColumns.length > 0 ? selectedColumns : allKeys;
    const exists = current.includes(colKey);
    if (exists && current.length <= 1) {
      showToast("Должен остаться хотя бы один столбец", "warning");
      return;
    }
    const nextSet = new Set(exists ? current.filter((c) => c !== colKey) : [...current, colKey]);
    const ordered = allKeys.filter((k) => nextSet.has(k));
    setSelectedColumns(ordered.length === allKeys.length ? [] : ordered);
  };

  // Load references for Add modal
  useEffect(() => {
    if (!addOpen) return;
    let refTable: string | null = null;
    let refYear: string | undefined = undefined;
    if (addType === "zona") refTable = "subject";
    else if (addType === "raion") refTable = "zona";
    else if (addType === "organization") refTable = "raion";
    else if (addType === "cow_milk") {
      refTable = "organization";
      refYear = addYear;
    }

    if (!refTable) {
      setAddRefNames([]);
      setAddParent("");
      return;
    }

    api
      .getReferences(refTable, refYear)
      .then((res) => {
        setAddRefNames(res.names);
        setAddParent((prev) => (res.names.includes(prev) ? prev : res.names[0] ?? ""));
      })
      .catch(() => {
        setAddRefNames([]);
      });
  }, [addOpen, addType, addYear]);

  const openAddModal = () => {
    setAddYear(year);
    setAddName("");
    setAddArea("");
    setAddCowValues({});
    setAddMilkValues({});
    setAddOpen(true);
  };

  const handleAddSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      let payload: Record<string, unknown> = {};
      if (addType === "subject") {
        payload = { name: addName };
      } else if (addType === "zona") {
        payload = { name: addName, subject_name: addParent };
      } else if (addType === "raion") {
        payload = { name: addName, zona_name: addParent };
      } else if (addType === "organization") {
        payload = { year: addYear, name: addName, area: addArea, raion_name: addParent };
      } else if (addType === "cow_milk") {
        const cow_values: Record<string, string> = {};
        for (const f of COW_INPUT_FIELDS) cow_values[f.key] = addCowValues[f.key] ?? "";
        const milk_values: Record<string, string> = {};
        for (const f of MILK_INPUT_FIELDS) milk_values[f.key] = addMilkValues[f.key] ?? "";
        payload = { year: addYear, org_name: addParent, cow_values, milk_values };
      }

      const res = await api.createRecord(addType, payload);
      showToast("Запись успешно добавлена", "success");
      setAddOpen(false);
      onYearsUpdated(res.years);
      loadTable();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Ошибка добавления", "error");
    } finally {
      setSubmitting(false);
    }
  };

  // Single selected row for Edit/Delete
  const singleSelectedRow: TableRow | null = useMemo(() => {
    if (!tableData || selectedIndices.length !== 1) return null;
    return tableData.rows[selectedIndices[0]] ?? null;
  }, [tableData, selectedIndices]);

  const canEditSelected = Boolean(
    tableData?.editable &&
      singleSelectedRow &&
      (tableData.name !== "cow" || tableData.columns.length === COW_COLUMNS.length) &&
      (tableData.name !== "milk" || tableData.columns.length === MILK_COLUMNS.length)
  );

  // Load references for Edit modal when editYear changes
  useEffect(() => {
    if (!editOpen || !tableData) return;
    let refTable: string | null = null;
    let refYear: string | undefined = undefined;
    if (tableData.name === "zona") refTable = "subject";
    else if (tableData.name === "raion") refTable = "zona";
    else if (tableData.name === "organization") refTable = "raion";
    else if (tableData.name === "cow" || tableData.name === "milk") {
      refTable = "organization";
      refYear = editYear;
    }

    if (!refTable) {
      setEditRefNames([]);
      return;
    }
    api
      .getReferences(refTable, refYear)
      .then((res) => {
        setEditRefNames(res.names);
        if (res.names.length > 0 && !res.names.includes(editParent)) {
          setEditParent(res.names[0]);
        }
      })
      .catch(() => setEditRefNames([]));
  }, [editOpen, tableData, editYear, editParent]);

  const openEditModal = () => {
    if (!tableData || !singleSelectedRow) return;
    if (
      (tableData.name === "cow" && singleSelectedRow.length !== COW_COLUMNS.length) ||
      (tableData.name === "milk" && singleSelectedRow.length !== MILK_COLUMNS.length)
    ) {
      showToast("Для редактирования отобразите все столбцы таблицы", "warning");
      return;
    }

    setEditRow(singleSelectedRow);
    const tName = tableData.name;
    if (tName === "subject") {
      setEditName(String(singleSelectedRow[1] ?? ""));
    } else if (tName === "zona" || tName === "raion") {
      setEditName(String(singleSelectedRow[1] ?? ""));
      setEditParent(String(singleSelectedRow[singleSelectedRow.length - 1] ?? ""));
    } else if (tName === "organization") {
      setEditYear(String(singleSelectedRow[1] ?? ""));
      setEditName(String(singleSelectedRow[2] ?? ""));
      setEditArea(String(singleSelectedRow[3] ?? ""));
      setEditParent(String(singleSelectedRow[singleSelectedRow.length - 1] ?? ""));
    } else if (tName === "cow") {
      setEditYear(String(singleSelectedRow[0] ?? ""));
      const vals: Record<string, string> = {};
      COW_INPUT_FIELDS.forEach((f, idx) => {
        vals[f.key] = String(singleSelectedRow[idx + 1] ?? "");
      });
      setEditValues(vals);
      setEditParent(String(singleSelectedRow[singleSelectedRow.length - 1] ?? ""));
    } else if (tName === "milk") {
      setEditYear(String(singleSelectedRow[0] ?? ""));
      const vals: Record<string, string> = {};
      MILK_INPUT_FIELDS.forEach((f, idx) => {
        vals[f.key] = String(singleSelectedRow[idx + 1] ?? "");
      });
      setEditValues(vals);
      setEditParent(String(singleSelectedRow[singleSelectedRow.length - 1] ?? ""));
    }
    setEditOpen(true);
  };

  const handleEditSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!tableData || !editRow) return;
    setSubmitting(true);
    try {
      const tName = tableData.name;
      let payload: Record<string, unknown> = {};
      if (tName === "subject") {
        payload = { record_id: editRow[0], name: editName };
      } else if (tName === "zona") {
        payload = { record_id: editRow[0], name: editName, subject_name: editParent };
      } else if (tName === "raion") {
        payload = { record_id: editRow[0], name: editName, zona_name: editParent };
      } else if (tName === "organization") {
        payload = {
          record_id: editRow[0],
          year: editYear,
          name: editName,
          area: editArea,
          raion_name: editParent,
        };
      } else if (tName === "cow") {
        payload = {
          old_year: editRow[0],
          old_org_name: String(editRow[editRow.length - 1]),
          new_year: editYear,
          new_org_name: editParent,
          cow_values: editValues,
        };
      } else if (tName === "milk") {
        payload = {
          old_year: editRow[0],
          old_org_name: String(editRow[editRow.length - 1]),
          new_year: editYear,
          new_org_name: editParent,
          milk_values: editValues,
        };
      }

      const res = await api.updateRecord(tName, payload);
      showToast("Изменения сохранены", "success");
      setEditOpen(false);
      onYearsUpdated(res.years);
      loadTable();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Ошибка обновления", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteConfirm = async () => {
    if (!tableData || !singleSelectedRow) return;
    setSubmitting(true);
    try {
      const res = await api.deleteRecord(tableData.name, singleSelectedRow);
      showToast("Запись удалена", "success");
      setDeleteOpen(false);
      onYearsUpdated(res.years);
      loadTable();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Ошибка удаления", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleImportSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!importFile) {
      showToast("Выберите файл .xlsx", "warning");
      return;
    }
    setImporting(true);
    setImportResult(null);
    try {
      const res = await api.importExcel(importFile, importYear);
      setImportResult(res);
      if (res.inserted > 0) {
        showToast(`Импортировано записей: ${res.inserted}`, "success");
        onYearsUpdated(res.years);
        loadTable();
      } else {
        showToast("Новые записи не добавлены", "warning");
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Ошибка импорта Excel", "error");
    } finally {
      setImporting(false);
    }
  };

  const exampleRows = useMemo(() => normalizeExampleRows(meta.import_example_rows), [meta]);
  const isReadOnly = Boolean(meta.read_only);
  const readOnlyTooltip = "Редактирование отключено в демо-режиме";

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }} data-testid="database-page">
      <div className="filter-bar" style={{ justifyContent: "space-between" }}>
        <div style={{ display: "flex", alignItems: "flex-end", gap: 14, flexWrap: "wrap", flex: 1 }}>
          <div className="field-group" style={{ minWidth: 320, flex: "1 1 320px", maxWidth: 460 }}>
            <label className="field-label" htmlFor="db-table-select">
              Таблица БД или расчётный показатель
            </label>
            <select
              id="db-table-select"
              className="select"
              value={selectedName}
              onChange={(e) => handleTableSelect(e.target.value)}
              data-testid="db-table-select"
            >
              <optgroup label="Таблицы базы данных">
                {baseTables.map((t) => (
                  <option key={t.value} value={t.value}>
                    {t.label}
                  </option>
                ))}
              </optgroup>
              <optgroup label="Расчётные показатели">
                {calcMetrics.map((m) => (
                  <option key={m} value={m}>
                    {m}
                  </option>
                ))}
              </optgroup>
            </select>
          </div>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
          {isReadOnly && (
            <span
              className="badge badge-amber"
              title={readOnlyTooltip}
              data-testid="db-readonly-badge"
            >
              <Lock size={12} />
              Демо-режим (только чтение)
            </span>
          )}
          <button
            type="button"
            className="btn btn-primary"
            disabled={isReadOnly}
            title={isReadOnly ? readOnlyTooltip : "Добавить новую запись"}
            onClick={() => {
              if (!isReadOnly) openAddModal();
            }}
            data-testid="db-add-btn"
          >
            <Plus size={16} />
            Добавить
          </button>
          <button
            type="button"
            className="btn"
            disabled={isReadOnly || !canEditSelected}
            onClick={() => {
              if (!isReadOnly) openEditModal();
            }}
            title={
              isReadOnly
                ? readOnlyTooltip
                : !tableData?.editable
                  ? "Расчётные показатели нельзя редактировать"
                  : selectedIndices.length !== 1
                    ? "Выберите ровно одну строку"
                    : "Редактировать выбранную строку"
            }
            data-testid="db-edit-btn"
          >
            <Pencil size={15} />
            Редактировать
          </button>
          <button
            type="button"
            className="btn btn-danger-outline"
            disabled={isReadOnly || !tableData?.editable || selectedIndices.length !== 1}
            title={
              isReadOnly
                ? readOnlyTooltip
                : !tableData?.editable
                  ? "Расчётные показатели нельзя удалять"
                  : selectedIndices.length !== 1
                    ? "Выберите ровно одну строку"
                    : "Удалить выбранную строку"
            }
            onClick={() => {
              if (!isReadOnly) setDeleteOpen(true);
            }}
            data-testid="db-delete-btn"
          >
            <Trash2 size={15} />
            Удалить
          </button>
          <button
            type="button"
            className="btn btn-soft"
            disabled={isReadOnly}
            title={isReadOnly ? readOnlyTooltip : "Импорт данных из файла Excel"}
            onClick={() => {
              if (isReadOnly) return;
              setImportFile(null);
              setImportResult(null);
              setImportYear(year);
              setImportOpen(true);
            }}
            data-testid="db-import-btn"
          >
            <Upload size={15} />
            Импорт Excel
          </button>
        </div>
      </div>

      {isCowOrMilk && availableColDefs.length > 0 && (
        <div className="card card-compact">
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 8 }}>
            <span className="field-label">Отображаемые столбцы</span>
            {selectedColumns.length > 0 && (
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={() => setSelectedColumns([])}
              >
                Показать все
              </button>
            )}
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
            {availableColDefs.map((col) => {
              const active =
                selectedColumns.length === 0 || selectedColumns.includes(col.key);
              return (
                <button
                  key={col.key}
                  type="button"
                  className={`chip ${active ? "is-active" : ""}`}
                  onClick={() => toggleColumnChip(col.key)}
                  data-testid={`col-chip-${col.key}`}
                >
                  {col.label}
                </button>
              );
            })}
          </div>
        </div>
      )}

      {tableData?.anomaly && tableData.anomaly.items.length > 0 && (
        <details className="alert alert-amber" open data-testid="db-anomaly-banner" style={{ display: "block" }}>
          <summary
            style={{
              cursor: "pointer",
              listStyle: "none",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 12,
              fontWeight: 600,
            }}
          >
            <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
              <AlertTriangle size={17} className="alert-icon" />
              Контроль качества данных ({tableData.anomaly.items.length}) —{" "}
              <span style={{ fontWeight: 400 }}>{tableData.anomaly.method}</span>
            </span>
            <span style={{ fontSize: 12, opacity: 0.8 }}>Свернуть / развернуть</span>
          </summary>
          <ul style={{ margin: "10px 0 2px", paddingLeft: 0, listStyle: "none", display: "flex", flexDirection: "column", gap: 6 }}>
            {tableData.anomaly.items.map((item, idx) => (
              <li key={idx} style={{ display: "flex", alignItems: "baseline", gap: 8, flexWrap: "wrap", fontSize: 13 }}>
                <span
                  className={`badge ${
                    item.severity === "error"
                      ? "badge-crimson"
                      : item.kind === "logic"
                        ? "badge-amber"
                        : "badge-teal"
                  }`}
                >
                  {item.kind === "logic" ? "Логика" : "IQR-выброс"}
                </span>
                <strong>{item.organization}</strong>
                <span style={{ color: "var(--ink-secondary)" }}>({item.metric_name}):</span>
                <span>{item.message}</span>
              </li>
            ))}
          </ul>
        </details>
      )}

      {loading && (
        <div className="loading-box" data-testid="db-loading">
          <div className="spinner" />
          <span>Загружаем таблицу...</span>
        </div>
      )}

      {error && !loading && (
        <div className="alert alert-crimson">
          <div className="alert-content">
            <AlertTriangle size={17} className="alert-icon" />
            <span>{error}</span>
          </div>
        </div>
      )}

      {tableData && !loading && (
        <DataTable
          columns={tableData.columns}
          columnLabels={tableData.column_labels}
          rows={tableData.rows}
          exportFilename={`${tableData.name}_${year}.xlsx`}
          exportHeaderLines={[`${tableData.display} (${year} г.)`]}
          selectable={true}
          selectedRowIndices={selectedIndices}
          onSelectionChange={setSelectedIndices}
          onRowClick={(idx) =>
            setSelectedIndices((prev) => (prev.length === 1 && prev[0] === idx ? [] : [idx]))
          }
          testId="db-data-table"
        />
      )}

      {/* Add Record Modal */}
      <Modal
        open={addOpen}
        title="Добавить запись в базу данных"
        onClose={() => setAddOpen(false)}
        size="lg"
        testId="db-add-modal"
        footer={
          <>
            <button type="button" className="btn" onClick={() => setAddOpen(false)}>
              Отмена
            </button>
            <button
              type="submit"
              form="db-add-form"
              className="btn btn-primary"
              disabled={submitting}
              data-testid="db-add-submit"
            >
              {submitting ? "Сохранение..." : "Добавить запись"}
            </button>
          </>
        }
      >
        <form id="db-add-form" onSubmit={handleAddSubmit} style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div className="field-group">
            <label className="field-label" htmlFor="add-table-type">
              Целевая таблица
            </label>
            <select
              id="add-table-type"
              className="select"
              value={addType}
              onChange={(e) => setAddType(e.target.value as AddTableType)}
              data-testid="db-add-type"
            >
              {ADD_TABLE_TYPES.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          {addType === "subject" && (
            <div className="field-group">
              <label className="field-label" htmlFor="add-name">
                Наименование субъекта РФ
              </label>
              <input
                id="add-name"
                className="input"
                required
                value={addName}
                onChange={(e) => setAddName(e.target.value)}
                placeholder="Например: Красноярский край"
              />
            </div>
          )}

          {(addType === "zona" || addType === "raion") && (
            <div className="form-grid-2">
              <div className="field-group">
                <label className="field-label" htmlFor="add-name">
                  Наименование
                </label>
                <input
                  id="add-name"
                  className="input"
                  required
                  value={addName}
                  onChange={(e) => setAddName(e.target.value)}
                />
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="add-parent">
                  {addType === "zona" ? "Субъект" : "Зона"}
                </label>
                <select
                  id="add-parent"
                  className="select"
                  value={addParent}
                  onChange={(e) => setAddParent(e.target.value)}
                >
                  {addRefNames.map((n) => (
                    <option key={n} value={n}>
                      {n}
                    </option>
                  ))}
                </select>
              </div>
            </div>
          )}

          {addType === "organization" && (
            <div className="form-grid-2">
              <div className="field-group">
                <label className="field-label" htmlFor="add-org-year">
                  Год
                </label>
                <input
                  id="add-org-year"
                  type="number"
                  className="input"
                  required
                  value={addYear}
                  onChange={(e) => setAddYear(e.target.value)}
                />
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="add-org-name">
                  Наименование организации
                </label>
                <input
                  id="add-org-name"
                  className="input"
                  required
                  value={addName}
                  onChange={(e) => setAddName(e.target.value)}
                />
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="add-org-area">
                  Площадь с.-х. угодий (га)
                </label>
                <input
                  id="add-org-area"
                  type="number"
                  step="any"
                  className="input"
                  required
                  value={addArea}
                  onChange={(e) => setAddArea(e.target.value)}
                />
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="add-org-raion">
                  Район
                </label>
                <select
                  id="add-org-raion"
                  className="select"
                  value={addParent}
                  onChange={(e) => setAddParent(e.target.value)}
                >
                  {addRefNames.map((n) => (
                    <option key={n} value={n}>
                      {n}
                    </option>
                  ))}
                </select>
              </div>
            </div>
          )}

          {addType === "cow_milk" && (
            <>
              <div className="form-grid-2">
                <div className="field-group">
                  <label className="field-label" htmlFor="add-cm-year">
                    Год
                  </label>
                  <select
                    id="add-cm-year"
                    className="select"
                    value={addYear}
                    onChange={(e) => setAddYear(e.target.value)}
                  >
                    {meta.years.map((y) => (
                      <option key={y} value={y}>
                        {y}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field-group">
                  <label className="field-label" htmlFor="add-cm-org">
                    Организация
                  </label>
                  <select
                    id="add-cm-org"
                    className="select"
                    required
                    value={addParent}
                    onChange={(e) => setAddParent(e.target.value)}
                  >
                    {addRefNames.map((n) => (
                      <option key={n} value={n}>
                        {n}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="field-label" style={{ marginTop: 4 }}>
                Показатели по коровам
              </div>
              <div className="form-grid-3">
                {COW_INPUT_FIELDS.map((f) => (
                  <div className="field-group" key={f.key}>
                    <label className="field-label" htmlFor={`add-cow-${f.key}`}>
                      {f.label}
                    </label>
                    <input
                      id={`add-cow-${f.key}`}
                      type="number"
                      step="any"
                      required
                      className="input"
                      value={addCowValues[f.key] ?? ""}
                      onChange={(e) =>
                        setAddCowValues((prev) => ({ ...prev, [f.key]: e.target.value }))
                      }
                    />
                  </div>
                ))}
              </div>

              <div className="field-label" style={{ marginTop: 4 }}>
                Показатели по молоку
              </div>
              <div className="form-grid-3">
                {MILK_INPUT_FIELDS.map((f) => (
                  <div className="field-group" key={f.key}>
                    <label className="field-label" htmlFor={`add-milk-${f.key}`}>
                      {f.label}
                    </label>
                    <input
                      id={`add-milk-${f.key}`}
                      type="number"
                      step="any"
                      required
                      className="input"
                      value={addMilkValues[f.key] ?? ""}
                      onChange={(e) =>
                        setAddMilkValues((prev) => ({ ...prev, [f.key]: e.target.value }))
                      }
                    />
                  </div>
                ))}
              </div>
            </>
          )}
        </form>
      </Modal>

      {/* Edit Record Modal */}
      <Modal
        open={editOpen}
        title={`Редактировать: ${tableData?.display ?? ""}`}
        onClose={() => setEditOpen(false)}
        size={tableData?.name === "milk" ? "lg" : "md"}
        testId="db-edit-modal"
        footer={
          <>
            <button type="button" className="btn" onClick={() => setEditOpen(false)}>
              Отмена
            </button>
            <button
              type="submit"
              form="db-edit-form"
              className="btn btn-primary"
              disabled={submitting}
              data-testid="db-edit-submit"
            >
              {submitting ? "Сохранение..." : "Сохранить изменения"}
            </button>
          </>
        }
      >
        <form id="db-edit-form" onSubmit={handleEditSubmit} style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          {tableData?.name === "subject" && (
            <div className="field-group">
              <label className="field-label" htmlFor="edit-subj-name">
                Наименование
              </label>
              <input
                id="edit-subj-name"
                className="input"
                required
                value={editName}
                onChange={(e) => setEditName(e.target.value)}
              />
            </div>
          )}

          {(tableData?.name === "zona" || tableData?.name === "raion") && (
            <div className="form-grid-2">
              <div className="field-group">
                <label className="field-label" htmlFor="edit-zr-name">
                  Наименование
                </label>
                <input
                  id="edit-zr-name"
                  className="input"
                  required
                  value={editName}
                  onChange={(e) => setEditName(e.target.value)}
                />
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="edit-zr-parent">
                  {tableData.name === "zona" ? "Субъект" : "Зона"}
                </label>
                <select
                  id="edit-zr-parent"
                  className="select"
                  value={editParent}
                  onChange={(e) => setEditParent(e.target.value)}
                >
                  {editRefNames.map((n) => (
                    <option key={n} value={n}>
                      {n}
                    </option>
                  ))}
                </select>
              </div>
            </div>
          )}

          {tableData?.name === "organization" && (
            <div className="form-grid-2">
              <div className="field-group">
                <label className="field-label" htmlFor="edit-org-year">
                  Год
                </label>
                <input
                  id="edit-org-year"
                  type="number"
                  className="input"
                  required
                  value={editYear}
                  onChange={(e) => setEditYear(e.target.value)}
                />
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="edit-org-name">
                  Наименование
                </label>
                <input
                  id="edit-org-name"
                  className="input"
                  required
                  value={editName}
                  onChange={(e) => setEditName(e.target.value)}
                />
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="edit-org-area">
                  Площадь с.-х. угодий (га)
                </label>
                <input
                  id="edit-org-area"
                  type="number"
                  step="any"
                  className="input"
                  required
                  value={editArea}
                  onChange={(e) => setEditArea(e.target.value)}
                />
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="edit-org-raion">
                  Район
                </label>
                <select
                  id="edit-org-raion"
                  className="select"
                  value={editParent}
                  onChange={(e) => setEditParent(e.target.value)}
                >
                  {editRefNames.map((n) => (
                    <option key={n} value={n}>
                      {n}
                    </option>
                  ))}
                </select>
              </div>
            </div>
          )}

          {(tableData?.name === "cow" || tableData?.name === "milk") && (
            <>
              <div className="form-grid-2">
                <div className="field-group">
                  <label className="field-label" htmlFor="edit-cm-year">
                    Год
                  </label>
                  <select
                    id="edit-cm-year"
                    className="select"
                    value={editYear}
                    onChange={(e) => setEditYear(e.target.value)}
                  >
                    {meta.years.map((y) => (
                      <option key={y} value={y}>
                        {y}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field-group">
                  <label className="field-label" htmlFor="edit-cm-org">
                    Организация
                  </label>
                  <select
                    id="edit-cm-org"
                    className="select"
                    value={editParent}
                    onChange={(e) => setEditParent(e.target.value)}
                  >
                    {editRefNames.map((n) => (
                      <option key={n} value={n}>
                        {n}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="form-grid-3">
                {(tableData.name === "cow" ? COW_INPUT_FIELDS : MILK_INPUT_FIELDS).map((f) => (
                  <div className="field-group" key={f.key}>
                    <label className="field-label" htmlFor={`edit-val-${f.key}`}>
                      {f.label}
                    </label>
                    <input
                      id={`edit-val-${f.key}`}
                      type="number"
                      step="any"
                      required
                      className="input"
                      value={editValues[f.key] ?? ""}
                      onChange={(e) =>
                        setEditValues((prev) => ({ ...prev, [f.key]: e.target.value }))
                      }
                    />
                  </div>
                ))}
              </div>
            </>
          )}
        </form>
      </Modal>

      {/* Delete Confirm Modal */}
      <Modal
        open={deleteOpen}
        title="Подтверждение удаления"
        onClose={() => setDeleteOpen(false)}
        size="sm"
        testId="db-delete-modal"
        footer={
          <>
            <button type="button" className="btn" onClick={() => setDeleteOpen(false)}>
              Отмена
            </button>
            <button
              type="button"
              className="btn btn-danger"
              disabled={submitting}
              onClick={handleDeleteConfirm}
              data-testid="db-delete-confirm"
            >
              {submitting ? "Удаление..." : "Удалить"}
            </button>
          </>
        }
      >
        <p style={{ margin: 0, lineHeight: 1.55 }}>
          {tableData?.name === "cow" && singleSelectedRow
            ? `Удаление записи по коровам также удалит связанные данные по молоку для организации «${singleSelectedRow[singleSelectedRow.length - 1]}» за ${singleSelectedRow[0]} год.`
            : tableData?.name === "milk" && singleSelectedRow
              ? `Удаление записи по молоку также удалит связанные данные по коровам для организации «${singleSelectedRow[singleSelectedRow.length - 1]}» за ${singleSelectedRow[0]} год.`
              : "Вы уверены, что хотите удалить выбранную запись из базы данных?"}
        </p>
      </Modal>

      {/* Import Excel Modal */}
      <Modal
        open={importOpen}
        title="Импорт данных по коровам и молоку из Excel"
        onClose={() => setImportOpen(false)}
        size="lg"
        testId="db-import-modal"
        footer={
          <>
            <button
              type="button"
              className="btn"
              onClick={() =>
                api.downloadExcelTemplate().catch((err) =>
                  showToast(err instanceof Error ? err.message : "Ошибка скачивания шаблона", "error")
                )
              }
              data-testid="db-download-template"
            >
              <Download size={15} />
              Скачать шаблон .xlsx
            </button>
            <button
              type="submit"
              form="db-import-form"
              className="btn btn-primary"
              disabled={importing || !importFile}
              data-testid="db-import-submit"
            >
              <FileSpreadsheet size={15} />
              {importing ? "Импортируем..." : "Загрузить и импортировать"}
            </button>
          </>
        }
      >
        <form id="db-import-form" onSubmit={handleImportSubmit} style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div className="form-grid-2">
            <div className="field-group">
              <label className="field-label" htmlFor="import-file-input">
                Файл Excel (.xlsx)
              </label>
              <input
                id="import-file-input"
                type="file"
                accept=".xlsx"
                className="input"
                style={{ paddingTop: 6 }}
                onChange={(e) => {
                  const file = e.target.files?.[0] ?? null;
                  setImportFile(file);
                  if (file) {
                    const match = file.name.match(/(20\d{2}|19\d{2})/);
                    if (match) setImportYear(match[1]);
                  }
                }}
                data-testid="db-import-file"
              />
            </div>

            <div className="field-group">
              <label className="field-label" htmlFor="import-year-input">
                Год отчётности (4 цифры)
              </label>
              <input
                id="import-year-input"
                type="number"
                min={1990}
                max={2100}
                required
                className="input"
                value={importYear}
                onChange={(e) => setImportYear(e.target.value)}
                data-testid="db-import-year"
              />
            </div>
          </div>

          {importResult && (
            <div
              className={`alert ${importResult.errors.length > 0 ? "alert-amber" : "alert-brand"}`}
              data-testid="db-import-result"
            >
              <div className="alert-content">
                <div style={{ display: "flex", flexDirection: "column", gap: 6, width: "100%" }}>
                  <strong>
                    Итоги импорта: добавлено {importResult.inserted}, пропущено {importResult.skipped}
                  </strong>
                  {importResult.errors.length > 0 && (
                    <ul style={{ margin: 0, paddingLeft: 18, maxHeight: 160, overflowY: "auto" }}>
                      {importResult.errors.map((err, i) => (
                        <li key={i}>{err}</li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
            </div>
          )}

          {exampleRows.length > 0 && (
            <div>
              <div className="field-label" style={{ marginBottom: 6 }}>
                Обязательная структура столбцов шаблона
              </div>
              <div className="datatable-wrap">
                <div className="datatable-scroll" style={{ maxHeight: 240 }}>
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Технический ключ</th>
                        <th>Описание</th>
                        <th>Пример</th>
                      </tr>
                    </thead>
                    <tbody>
                      {exampleRows.map((r) => (
                        <tr key={r.field}>
                          <td>
                            <code>{r.field}</code>
                          </td>
                          <td>{r.label}</td>
                          <td className="tabular">{r.example}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}
        </form>
      </Modal>
    </div>
  );
};

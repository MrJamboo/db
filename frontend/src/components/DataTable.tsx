import React, { useMemo, useState } from "react";
import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  Download,
  FileSpreadsheet,
  Search,
} from "lucide-react";
import { api } from "../api/client";
import type { TableCell, TableRow } from "../api/types";
import { formatCell } from "../lib/format";
import { useToast } from "./Toast";

export interface DataTableProps {
  columns: string[];
  columnLabels?: string[] | Record<string, string>;
  rows: TableRow[];
  exportFilename?: string;
  exportHeaderLines?: string[];
  selectable?: boolean;
  selectedRowIndices?: number[];
  onSelectionChange?: (indices: number[]) => void;
  activeRowIndex?: number | null;
  onRowClick?: (rowIndex: number, row: TableRow) => void;
  renderCell?: (colName: string, value: TableCell, rowIndex: number, row: TableRow) => React.ReactNode;
  extraToolbarActions?: React.ReactNode;
  emptyText?: string;
  testId?: string;
  hideSearch?: boolean;
  hideExport?: boolean;
}

type SortDirection = "asc" | "desc" | null;

function resolveLabel(
  col: string,
  idx: number,
  columnLabels?: string[] | Record<string, string>
): string {
  if (!columnLabels) return col;
  if (Array.isArray(columnLabels)) return columnLabels[idx] ?? col;
  return columnLabels[col] ?? col;
}

function toComparableNumber(val: TableCell): number | null {
  if (typeof val === "number") return Number.isFinite(val) ? val : null;
  if (typeof val === "string") {
    const cleaned = val.trim().replace(/\s+/g, "").replace(",", ".");
    if (!cleaned || cleaned === "—") return null;
    const n = Number(cleaned);
    return Number.isFinite(n) ? n : null;
  }
  return null;
}

export const DataTable: React.FC<DataTableProps> = ({
  columns,
  columnLabels,
  rows,
  exportFilename = "export.xlsx",
  exportHeaderLines = [],
  selectable = true,
  selectedRowIndices,
  onSelectionChange,
  activeRowIndex = null,
  onRowClick,
  renderCell,
  extraToolbarActions,
  emptyText = "Нет данных для отображения",
  testId,
  hideSearch = false,
  hideExport = false,
}) => {
  const { showToast } = useToast();
  const [search, setSearch] = useState("");
  const [sortCol, setSortCol] = useState<number | null>(null);
  const [sortDir, setSortDir] = useState<SortDirection>(null);
  const [internalSelected, setInternalSelected] = useState<number[]>([]);
  const [exporting, setExporting] = useState(false);

  const selectedSet = useMemo(
    () => new Set(selectedRowIndices ?? internalSelected),
    [selectedRowIndices, internalSelected]
  );

  const setSelected = (next: number[]) => {
    if (onSelectionChange) {
      onSelectionChange(next);
    } else {
      setInternalSelected(next);
    }
  };

  // Preserve original row index so selection/edit/delete operate on true row indices
  const indexedRows = useMemo(
    () => rows.map((row, originalIndex) => ({ row, originalIndex })),
    [rows]
  );

  const filteredRows = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return indexedRows;
    return indexedRows.filter(({ row }) =>
      row.some((cell) => String(cell ?? "").toLowerCase().includes(q))
    );
  }, [indexedRows, search]);

  const sortedRows = useMemo(() => {
    if (sortCol === null || sortDir === null) return filteredRows;
    const copy = [...filteredRows];
    copy.sort((a, b) => {
      const va = a.row[sortCol] ?? null;
      const vb = b.row[sortCol] ?? null;
      const na = toComparableNumber(va);
      const nb = toComparableNumber(vb);
      let cmp = 0;
      if (na !== null && nb !== null) {
        cmp = na - nb;
      } else {
        cmp = String(va ?? "").localeCompare(String(vb ?? ""), "ru", {
          numeric: true,
          sensitivity: "base",
        });
      }
      return sortDir === "asc" ? cmp : -cmp;
    });
    return copy;
  }, [filteredRows, sortCol, sortDir]);

  const numericColumns = useMemo(() => {
    return columns.map((_, colIdx) => {
      let hasNum = false;
      for (const row of rows.slice(0, 50)) {
        const val = row[colIdx];
        if (val === null || val === undefined || val === "" || val === "—") continue;
        if (toComparableNumber(val) === null) return false;
        hasNum = true;
      }
      return hasNum;
    });
  }, [columns, rows]);

  const handleSort = (colIdx: number) => {
    if (sortCol !== colIdx) {
      setSortCol(colIdx);
      setSortDir("asc");
    } else if (sortDir === "asc") {
      setSortDir("desc");
    } else {
      setSortCol(null);
      setSortDir(null);
    }
  };

  const allVisibleSelected =
    sortedRows.length > 0 && sortedRows.every((r) => selectedSet.has(r.originalIndex));

  const toggleAllVisible = () => {
    if (allVisibleSelected) {
      const visibleSet = new Set(sortedRows.map((r) => r.originalIndex));
      setSelected(Array.from(selectedSet).filter((idx) => !visibleSet.has(idx)));
    } else {
      const next = new Set(selectedSet);
      for (const r of sortedRows) next.add(r.originalIndex);
      setSelected(Array.from(next));
    }
  };

  const toggleOne = (originalIndex: number) => {
    const next = new Set(selectedSet);
    if (next.has(originalIndex)) {
      next.delete(originalIndex);
    } else {
      next.add(originalIndex);
    }
    setSelected(Array.from(next));
  };

  const handleExport = async (onlySelected: boolean) => {
    const targetRows = onlySelected
      ? sortedRows.filter((r) => selectedSet.has(r.originalIndex)).map((r) => r.row)
      : sortedRows.map((r) => r.row);
    if (targetRows.length === 0) {
      showToast("Нет строк для экспорта", "warning");
      return;
    }
    setExporting(true);
    try {
      await api.exportExcel({
        filename: exportFilename,
        header_lines: exportHeaderLines,
        columns,
        rows: targetRows,
      });
      showToast(`Файл ${exportFilename} сформирован`, "success");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Ошибка экспорта Excel", "error");
    } finally {
      setExporting(false);
    }
  };

  const selectedCount = selectedSet.size;

  return (
    <div className="datatable-wrap" data-testid={testId}>
      {(!hideSearch || !hideExport || extraToolbarActions) && (
        <div className="datatable-toolbar">
          {!hideSearch ? (
            <div className="datatable-search">
              <Search size={15} className="datatable-search-icon" />
              <input
                type="search"
                className="input input-sm"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Поиск по таблице..."
                aria-label="Поиск по таблице"
                data-testid={testId ? `${testId}-search` : undefined}
              />
            </div>
          ) : (
            <div />
          )}

          <div className="datatable-actions">
            {extraToolbarActions}
            {!hideExport && selectable && selectedCount > 0 && (
              <button
                type="button"
                className="btn btn-soft btn-sm"
                disabled={exporting}
                onClick={() => handleExport(true)}
                data-testid={testId ? `${testId}-export-selected` : undefined}
              >
                <FileSpreadsheet size={15} />
                Экспорт выбранных ({selectedCount})
              </button>
            )}
            {!hideExport && (
              <button
                type="button"
                className="btn btn-sm"
                disabled={exporting || sortedRows.length === 0}
                onClick={() => handleExport(false)}
                data-testid={testId ? `${testId}-export-all` : undefined}
              >
                <Download size={15} />
                Экспорт в Excel
              </button>
            )}
          </div>
        </div>
      )}

      <div className="datatable-scroll">
        <table className="data-table">
          <thead>
            <tr>
              {selectable && (
                <th style={{ width: 40, textAlign: "center" }}>
                  <input
                    type="checkbox"
                    checked={allVisibleSelected}
                    onChange={toggleAllVisible}
                    aria-label="Выбрать все строки"
                  />
                </th>
              )}
              {columns.map((col, colIdx) => {
                const label = resolveLabel(col, colIdx, columnLabels);
                const isSorted = sortCol === colIdx;
                return (
                  <th
                    key={`${col}-${colIdx}`}
                    className="is-sortable"
                    onClick={() => handleSort(colIdx)}
                    style={{ textAlign: numericColumns[colIdx] ? "right" : "left" }}
                  >
                    <span className="th-inner">
                      <span>{label}</span>
                      {isSorted && sortDir === "asc" && <ArrowUp size={13} />}
                      {isSorted && sortDir === "desc" && <ArrowDown size={13} />}
                      {!isSorted && <ArrowUpDown size={12} style={{ opacity: 0.4 }} />}
                    </span>
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody>
            {sortedRows.length === 0 ? (
              <tr>
                <td
                  colSpan={columns.length + (selectable ? 1 : 0)}
                  style={{ textAlign: "center", padding: "36px 16px", color: "#7D8A82" }}
                >
                  {emptyText}
                </td>
              </tr>
            ) : (
              sortedRows.map(({ row, originalIndex }) => {
                const isSelected =
                  selectedSet.has(originalIndex) || activeRowIndex === originalIndex;
                return (
                  <tr
                    key={originalIndex}
                    className={`${isSelected ? "is-selected" : ""} ${
                      onRowClick ? "is-clickable" : ""
                    }`.trim()}
                    onClick={() => onRowClick?.(originalIndex, row)}
                    data-row-index={originalIndex}
                  >
                    {selectable && (
                      <td
                        style={{ textAlign: "center" }}
                        onClick={(e) => e.stopPropagation()}
                      >
                        <input
                          type="checkbox"
                          checked={selectedSet.has(originalIndex)}
                          onChange={() => toggleOne(originalIndex)}
                          aria-label={`Выбрать строку ${originalIndex + 1}`}
                        />
                      </td>
                    )}
                    {columns.map((col, colIdx) => {
                      const cell = row[colIdx] ?? null;
                      const custom = renderCell?.(col, cell, originalIndex, row);
                      return (
                        <td
                          key={`${originalIndex}-${colIdx}`}
                          className={numericColumns[colIdx] && !custom ? "cell-num" : undefined}
                        >
                          {custom !== undefined ? custom : formatCell(cell)}
                        </td>
                      );
                    })}
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>

      <div className="datatable-footer">
        <span>
          Показано строк: <strong>{sortedRows.length}</strong> из {rows.length}
        </span>
        {selectable && selectedCount > 0 && (
          <span>Выбрано: <strong>{selectedCount}</strong></span>
        )}
      </div>
    </div>
  );
};

"""Сервис импорта и экспорта данных Excel (.xlsx)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter

from app.config import (
    IMPORT_COW_FIELDS,
    IMPORT_MILK_FIELDS,
    IMPORT_OPTIONAL_FIELDS,
    IMPORT_REQUIRED_COLUMNS,
    IMPORT_TEMPLATE_SPEC,
    get_column_display_name,
)
from app.database import Database, DatabaseError


class ExcelIOError(Exception):
    """Ошибка чтения, валидации или записи Excel-файла."""


@dataclass(frozen=True)
class ImportSummary:
    inserted: int
    skipped: int
    errors: list[str]


def _normalize_excel_cell(value: Any) -> Any:
    """Преобразует строковое число в float/int для корректной записи в Excel (не портя текстовые названия)."""
    if isinstance(value, (int, float)):
        return value
    if value is None:
        return ""
    text = str(value).strip()
    if not text:
        return ""
    try:
        if "." in text:
            return float(text)
        return int(text)
    except ValueError:
        return text


def export_table_to_excel(
    file_path: str | Path,
    header_lines: Sequence[str],
    columns: Sequence[str],
    rows: Sequence[Sequence[Any]],
) -> Path:
    """Экспортирует заголовок и табличные данные в книгу Excel (.xlsx)."""
    target = Path(file_path)
    try:
        if target.exists():
            wb = load_workbook(filename=str(target), read_only=False)
            sheet_name = f"Отчет{len(wb.sheetnames) + 1}" if "Отчет" in wb.sheetnames else "Отчет"
            ws = wb.create_sheet(sheet_name)
        else:
            wb = Workbook()
            ws = wb.active
            ws.title = "Отчет"

        for line in header_lines:
            ws.append(line.split("///"))

        display_columns = [get_column_display_name(col) for col in columns]
        ws.append(display_columns)

        for row in rows:
            ws.append([_normalize_excel_cell(cell) for cell in row])

        for idx in range(1, len(display_columns) + 1):
            ws.column_dimensions[get_column_letter(idx)].width = 35

        wb.save(str(target))
        return target
    except PermissionError as exc:
        raise ExcelIOError("Необходимо закрыть табличный редактор") from exc


def create_import_template(file_path: str | Path) -> Path:
    """Создаёт шаблон Excel для импорта данных по молоку и коровам."""
    target = Path(file_path)
    try:
        wb = Workbook()
        ws = wb.active
        ws.title = "Импорт"

        human_headers = [item[1] for item in IMPORT_TEMPLATE_SPEC]
        tech_keys = [item[0] for item in IMPORT_TEMPLATE_SPEC]
        sample_row = [item[2] for item in IMPORT_TEMPLATE_SPEC]

        ws.append(human_headers)
        ws.append(tech_keys)
        ws.append(sample_row)

        for idx in range(1, len(tech_keys) + 1):
            ws.column_dimensions[get_column_letter(idx)].width = 30

        wb.save(str(target))
        return target
    except PermissionError as exc:
        raise ExcelIOError("Необходимо закрыть табличный редактор") from exc


def _parse_excel_number(value: Any) -> float:
    """Преобразует значение ячейки Excel в float (поддерживает запятую и неразрывные пробелы)."""
    if value is None or (isinstance(value, str) and value.strip() == ""):
        raise ValueError("пустое значение")
    if isinstance(value, (int, float)):
        return float(value)
    cleaned = str(value).strip().replace(" ", "").replace("\xa0", "").replace(",", ".")
    return float(cleaned)


def infer_year_from_filename(file_path: str | Path) -> str | None:
    """Пытается извлечь 4-значный год из имени файла (например, 2024.xlsx -> '2024')."""
    stem = os.path.splitext(os.path.basename(str(file_path)))[0]
    digits = "".join(ch for ch in stem if ch.isdigit())
    return digits if len(digits) == 4 else None


def import_cow_milk_from_excel(
    db: Database,
    file_path: str | Path,
    year_text: str | int,
) -> ImportSummary:
    """Импортирует данные по коровам и молоку из файла .xlsx за указанный год."""
    year_str = str(year_text).strip()
    if not year_str.isdigit() or len(year_str) != 4:
        raise ExcelIOError("Укажите корректный год (4 цифры)")
    year = int(year_str)

    try:
        wb = load_workbook(filename=str(file_path), read_only=True, data_only=True)
    except FileNotFoundError as exc:
        raise ExcelIOError("Файл не найден") from exc
    except PermissionError as exc:
        raise ExcelIOError("Закройте файл в Excel и повторите") from exc
    except Exception as exc:
        raise ExcelIOError("Не удалось открыть файл. Убедитесь, что это файл .xlsx") from exc

    try:
        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
    finally:
        wb.close()

    if not rows:
        raise ExcelIOError("Файл пустой")

    header_idx: int | None = None
    header: list[str] = []
    for idx, row in enumerate(rows):
        cells = [str(cell).strip() if cell is not None else "" for cell in row]
        if "id_organization" in cells:
            header_idx = idx
            header = cells
            break

    if header_idx is None:
        raise ExcelIOError(
            'Не найдена строка заголовков.\nПервый столбец должен называться '
            '"id_organization". Нажмите "Показать пример"'
        )

    col_index = {name: idx for idx, name in enumerate(header) if name}
    missing = [col for col in IMPORT_REQUIRED_COLUMNS if col not in col_index]
    if missing:
        raise ExcelIOError("В файле отсутствуют обязательные столбцы:\n" + ", ".join(missing))

    data_rows = rows[header_idx + 1 :]
    if not any(any(cell is not None for cell in r) for r in data_rows):
        raise ExcelIOError("В файле нет данных для импорта")

    inserted = 0
    skipped = 0
    errors: list[str] = []

    for row_num, row in enumerate(data_rows, start=header_idx + 2):
        if not any(cell is not None and str(cell).strip() != "" for cell in row):
            continue

        org_col = col_index["id_organization"]
        org_raw = row[org_col] if org_col < len(row) else None
        if org_raw is None or str(org_raw).strip() == "":
            errors.append(f"Строка {row_num}: не указана организация")
            continue
        org_name = str(org_raw).strip()

        org_id = db.find_id_by_name("organization", org_name, year=year)
        if org_id is None:
            errors.append(f'Строка {row_num}: организация "{org_name}" не найдена за {year} год')
            continue

        if db.cow_record_exists(org_id, year):
            errors.append(f'Строка {row_num}: данные для "{org_name}" за {year} год уже существуют')
            skipped += 1
            continue

        try:
            cow_values: dict[str, float] = {}
            for field in IMPORT_COW_FIELDS:
                idx = col_index[field]
                cow_values[field] = _parse_excel_number(row[idx] if idx < len(row) else None)

            milk_values: dict[str, float] = {}
            for field in IMPORT_MILK_FIELDS:
                if field in col_index:
                    idx = col_index[field]
                    raw = row[idx] if idx < len(row) else None
                    if field in IMPORT_OPTIONAL_FIELDS and (raw is None or str(raw).strip() == ""):
                        milk_values[field] = 0.0
                    else:
                        milk_values[field] = _parse_excel_number(raw)
                else:
                    milk_values[field] = 0.0
        except ValueError:
            errors.append(f'Строка {row_num} ("{org_name}"): некорректное числовое значение')
            continue

        try:
            db.insert_cow_and_milk_by_org_id(year, org_id, cow_values, milk_values, commit=True)
            inserted += 1
        except DatabaseError:
            errors.append(f'Строка {row_num} ("{org_name}"): ошибка записи в базу данных')

    return ImportSummary(inserted=inserted, skipped=skipped, errors=errors)

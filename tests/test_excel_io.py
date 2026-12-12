"""Тесты импорта и экспорта Excel (app.services.excel_io)."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

from app.config import DB_PATH
from app.database import Database
from app.services.excel_io import (
    ExcelIOError,
    create_import_template,
    export_table_to_excel,
    import_cow_milk_from_excel,
    infer_year_from_filename,
)


@pytest.fixture()
def temp_db(tmp_path: Path) -> Database:
    db_copy = tmp_path / "test.db"
    shutil.copy2(DB_PATH, db_copy)
    db = Database(db_copy)
    yield db
    db.close()


def test_export_wide_table_more_than_8_columns_and_preserves_org_dots(tmp_path: Path) -> None:
    out_file = tmp_path / "wide_export.xlsx"
    columns = [f"col_{i}" for i in range(12)]
    rows = [[f'ООО "А.Б.В."', "123.45", "10", *range(9)]]

    saved = export_table_to_excel(out_file, ["Заголовок отчета"], columns, rows)
    assert saved.exists()

    wb = load_workbook(saved)
    ws = wb.active
    loaded_rows = list(ws.iter_rows(values_only=True))
    assert loaded_rows[0][0] == "Заголовок отчета"
    assert len(loaded_rows[1]) == 12
    assert loaded_rows[2][0] == 'ООО "А.Б.В."'  # Точки в названии не заменены на запятые
    assert loaded_rows[2][1] == 123.45
    assert loaded_rows[2][2] == 10


def test_create_import_template_and_infer_year(tmp_path: Path) -> None:
    tpl = tmp_path / "2025.xlsx"
    create_import_template(tpl)
    assert tpl.exists()
    assert infer_year_from_filename(tpl) == "2025"
    assert infer_year_from_filename("report_no_year.xlsx") is None


def test_import_cow_milk_valid_duplicate_and_errors(temp_db: Database, tmp_path: Path) -> None:
    raion = temp_db.get_names("raion")[0]
    temp_db.insert_organization(2025, 'ООО "Новое"', 2000.0, raion)
    temp_db.insert_organization(2025, 'ООО "БезПоддержки"', 1500.0, raion)

    excel_file = tmp_path / "import_2025.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.append(["Человекочитаемая строка заголовков"])
    ws.append([
        "id_organization",
        "srednegodovoe_pogolovie",
        "zatrati_na_molochnoe_stado",
        "priplod",
        "proizvedeno_moloka",
        "proizvodstvennaya_sebestoimost_moloka",
        "realizovano_moloka",
        "polnaya_sebestoimost_realizovanogo_moloka",
        "virychka_ot_realizacii_moloka",
        "gosudarstvennaya_podderska_molochnoy_otrasli",
    ])
    # Валидная строка с запятыми в дробных числах
    ws.append(['ООО "Новое"', "500,5", "120000", "450", "35000,2", "90000", "33000", "95000", "120000", "15000"])
    # Валидная строка с пустой необязательной гос. поддержкой
    ws.append(['ООО "БезПоддержки"', 300, 80000, 280, 20000, 50000, 19000, 52000, 70000, None])
    # Неизвестная организация
    ws.append(['ООО "Несуществующая"', 100, 100, 100, 100, 100, 100, 100, 100, 0])
    # Некорректное число
    ws.append(['ООО "Новое"', "abc", 100, 100, 100, 100, 100, 100, 100, 0])
    wb.save(excel_file)

    summary = import_cow_milk_from_excel(temp_db, excel_file, "2025")
    assert summary.inserted == 2
    assert summary.skipped == 1  # Вторая строка ООО "Новое" пропущена как дубликат
    assert len(summary.errors) == 2

    # Повторный импорт того же файла пропускает обе уже вставленные записи
    summary2 = import_cow_milk_from_excel(temp_db, excel_file, 2025)
    assert summary2.inserted == 0
    assert summary2.skipped == 3


def test_import_validation_errors(temp_db: Database, tmp_path: Path) -> None:
    bad_file = tmp_path / "bad.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.append(["col1", "col2"])
    wb.save(bad_file)

    with pytest.raises(ExcelIOError, match="корректный год"):
        import_cow_milk_from_excel(temp_db, bad_file, "25")

    with pytest.raises(ExcelIOError, match="id_organization"):
        import_cow_milk_from_excel(temp_db, bad_file, "2025")

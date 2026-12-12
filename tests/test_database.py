"""Тесты слоя доступа к базе данных (app.database)."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from app.config import DB_PATH
from app.database import Database, DatabaseError


@pytest.fixture()
def temp_db(tmp_path: Path) -> Database:
    db_copy = tmp_path / "test.db"
    shutil.copy2(DB_PATH, db_copy)
    db = Database(db_copy)
    yield db
    db.close()


def test_available_years(temp_db: Database) -> None:
    years = temp_db.get_available_years()
    assert years == ["2022", "2023", "2024"]


def test_invalid_table_and_column_rejected(temp_db: Database) -> None:
    with pytest.raises(DatabaseError):
        temp_db.get_table_columns("subject; DROP TABLE cow;--")
    with pytest.raises(DatabaseError):
        temp_db.fetch_table_rows("cow", columns=["god", "nonexistent_col"])


def test_crud_with_quotes_and_special_chars(temp_db: Database) -> None:
    # Проверка защиты от SQL-инъекций и кавычек в названиях
    tricky_subject = "Край 'Тест' \"Агро\"; DROP TABLE cow;--"
    temp_db.insert_subject(tricky_subject)
    assert tricky_subject in temp_db.get_names("subject")

    subj_id = temp_db.find_id_by_name("subject", tricky_subject)
    assert subj_id is not None

    temp_db.insert_zona("Зона 'Север'", tricky_subject)
    zona_id = temp_db.find_id_by_name("zona", "Зона 'Север'")
    assert zona_id is not None

    # Нельзя удалить субъект, пока есть связанная зона
    with pytest.raises(DatabaseError, match="связанные данные"):
        temp_db.delete_record("Субъекты", (subj_id, tricky_subject))

    # Обновление и удаление зоны, затем субъекта
    temp_db.update_zona(zona_id, "Зона 'Юг'", tricky_subject)
    assert "Зона 'Юг'" in temp_db.get_names("zona")
    temp_db.delete_record("Зоны", (zona_id, "Зона 'Юг'", tricky_subject))
    temp_db.delete_record("Субъекты", (subj_id, tricky_subject))
    assert tricky_subject not in temp_db.get_names("subject")


def test_organization_and_cow_milk_atomic_crud(temp_db: Database) -> None:
    raion_name = temp_db.get_names("raion")[0]
    temp_db.insert_organization(2025, 'ООО "Тест.Мол"', 1500.5, raion_name)
    assert "2025" in temp_db.get_available_years()

    org_id = temp_db.find_id_by_name("organization", 'ООО "Тест.Мол"', year=2025)
    assert org_id is not None

    cow_data = {
        "srednegodovoe_pogolovie": 500,
        "zatrati_na_molochnoe_stado": 120000,
        "priplod": 450,
    }
    milk_data = {
        "proizvedeno_moloka": 35000,
        "proizvodstvennaya_sebestoimost_moloka": 90000,
        "realizovano_moloka": 33000,
        "polnaya_sebestoimost_realizovanogo_moloka": 95000,
        "virychka_ot_realizacii_moloka": 120000,
        "gosudarstvennaya_podderska_molochnoy_otrasli": 10000,
    }
    temp_db.insert_cow_and_milk(2025, 'ООО "Тест.Мол"', cow_data, milk_data)
    assert temp_db.cow_record_exists(org_id, 2025)

    # Обновление cow и milk
    cow_data["priplod"] = 480
    temp_db.update_cow(2025, 'ООО "Тест.Мол"', 2025, 'ООО "Тест.Мол"', cow_data)
    _, cow_rows = temp_db.fetch_table_rows("Данные по коровам", year=2025, resolve_fk=True)
    assert len(cow_rows) == 1
    assert cow_rows[0][3] == 480.0
    assert cow_rows[0][-1] == 'ООО "Тест.Мол"'

    # Удаление cow должно удалить и milk
    temp_db.delete_record("Данные по коровам", cow_rows[0])
    assert not temp_db.cow_record_exists(org_id, 2025)
    _, milk_rows = temp_db.fetch_table_rows("Данные по молоку", year=2025, resolve_fk=True)
    assert milk_rows == []


def test_empty_name_raises_error(temp_db: Database) -> None:
    with pytest.raises(DatabaseError, match="пустыми"):
        temp_db.insert_subject("   ")

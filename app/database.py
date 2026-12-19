"""Слой доступа к базе данных SQLite с параметризованными запросами."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Iterable, Sequence

from app.config import (
    ALL_TABLES,
    DB_PATH,
    DEPENDENT_TABLE_MAP,
    PARENT_TABLE_MAP,
    TABLE_DISPLAY_TO_NAME,
    YEARLY_TABLES,
)


class DatabaseError(Exception):
    """Ошибка операции с базой данных или валидации данных."""


class Database:
    """Единый интерфейс для работы с SQLite базой данных."""

    def __init__(self, db_path: str | Path = DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.conn = sqlite3.connect(str(self.db_path))
        self.cursor = self.conn.cursor()

    def __enter__(self) -> Database:
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()

    def close(self) -> None:
        """Закрывает соединение с БД."""
        self.conn.close()

    # -------------------- Валидация идентификаторов --------------------

    @staticmethod
    def _validate_table(table_name: str) -> str:
        if table_name not in ALL_TABLES:
            raise DatabaseError(f"Неизвестная таблица: {table_name}")
        return table_name

    def _validate_columns(self, table_name: str, columns: Sequence[str]) -> list[str]:
        valid_columns = set(self.get_table_columns(table_name))
        result: list[str] = []
        for col in columns:
            if col not in valid_columns:
                raise DatabaseError(f"Неизвестный столбец '{col}' в таблице '{table_name}'")
            result.append(col)
        return result

    @staticmethod
    def resolve_table_name(table_or_display: str) -> str:
        """Преобразует отображаемое или системное имя таблицы в имя таблицы БД."""
        if table_or_display in ALL_TABLES:
            return table_or_display
        if table_or_display in TABLE_DISPLAY_TO_NAME:
            return TABLE_DISPLAY_TO_NAME[table_or_display]
        raise DatabaseError(f"Неизвестная таблица: {table_or_display}")

    # -------------------- Метаданные и справочники --------------------

    def get_table_columns(self, table_name: str) -> list[str]:
        """Возвращает список столбцов таблицы."""
        table = self._validate_table(table_name)
        self.cursor.execute(f"PRAGMA table_info({table})")
        return [row[1] for row in self.cursor.fetchall()]

    def get_available_years(self) -> list[str]:
        """Возвращает отсортированный список доступных лет (строками)."""
        self.cursor.execute(
            """
            SELECT DISTINCT god FROM cow
            UNION
            SELECT DISTINCT god FROM organization
            ORDER BY god
            """
        )
        return [str(row[0]) for row in self.cursor.fetchall() if row[0] is not None]

    def get_names(
        self,
        table_name: str,
        year: int | None = None,
        order_by_name: bool = False,
    ) -> list[str]:
        """Возвращает список наименований из справочной таблицы."""
        table = self._validate_table(table_name)
        order_clause = " ORDER BY nazvanie" if order_by_name else ""
        if year is not None and table in YEARLY_TABLES:
            self.cursor.execute(
                f"SELECT nazvanie FROM {table} WHERE god = ?{order_clause}",
                (int(year),),
            )
        else:
            self.cursor.execute(f"SELECT nazvanie FROM {table}{order_clause}")
        return [str(row[0]) for row in self.cursor.fetchall()]

    def get_id_to_name_map(self, table_name: str) -> dict[int, str]:
        """Возвращает словарь {id: nazvanie} для указанной таблицы."""
        table = self._validate_table(table_name)
        self.cursor.execute(f"SELECT id, nazvanie FROM {table}")
        return {int(row[0]): str(row[1]) for row in self.cursor.fetchall()}

    def find_id_by_name(
        self,
        table_name: str,
        name: str,
        year: int | None = None,
    ) -> int | None:
        """Находит id записи по наименованию (и году для таблиц с полем god)."""
        table = self._validate_table(table_name)
        if year is not None and table in YEARLY_TABLES:
            self.cursor.execute(
                f"SELECT id FROM {table} WHERE nazvanie = ? AND god = ?",
                (name, int(year)),
            )
        else:
            self.cursor.execute(
                f"SELECT id FROM {table} WHERE nazvanie = ?",
                (name,),
            )
        row = self.cursor.fetchone()
        return int(row[0]) if row is not None else None

    def get_organization_count(self, year: int) -> int:
        """Возвращает количество организаций за указанный год."""
        self.cursor.execute("SELECT COUNT(*) FROM organization WHERE god = ?", (int(year),))
        row = self.cursor.fetchone()
        return int(row[0]) if row else 0

    def cow_record_exists(self, org_id: int, year: int) -> bool:
        """Проверяет, есть ли уже запись в таблице cow для организации за указанный год."""
        self.cursor.execute(
            "SELECT 1 FROM cow WHERE id_organization = ? AND god = ?",
            (int(org_id), int(year)),
        )
        return self.cursor.fetchone() is not None

    # -------------------- Чтение таблиц и данных --------------------

    def resolve_foreign_keys(self, rows: Sequence[Sequence[Any]], table_name: str) -> list[list[Any]]:
        """Заменяет внешний ключ в последнем столбце каждой строки на наименование родительской сущности."""
        table = self._validate_table(table_name)
        parent_table = PARENT_TABLE_MAP.get(table)
        if not parent_table or not rows:
            return [list(r) for r in rows]

        id_to_name = self.get_id_to_name_map(parent_table)
        resolved: list[list[Any]] = []
        for row in rows:
            row_list = list(row)
            fk_val = row_list[-1]
            if fk_val in id_to_name:
                row_list[-1] = id_to_name[fk_val]
            resolved.append(row_list)
        return resolved

    def fetch_table_rows(
        self,
        table_or_display: str,
        columns: Sequence[str] | None = None,
        year: int | None = None,
        resolve_fk: bool = True,
    ) -> tuple[list[str], list[list[Any]]]:
        """Возвращает (список_столбцов, строки) для таблицы."""
        table = self.resolve_table_name(table_or_display)
        if columns is None:
            selected_cols = self.get_table_columns(table)
        else:
            selected_cols = self._validate_columns(table, columns)

        cols_sql = ", ".join(f"{table}.{c}" for c in selected_cols)
        if year is not None and table in YEARLY_TABLES:
            self.cursor.execute(
                f"SELECT {cols_sql} FROM {table} WHERE {table}.god = ?",
                (int(year),),
            )
        else:
            self.cursor.execute(f"SELECT {cols_sql} FROM {table}")

        rows = self.cursor.fetchall()
        if resolve_fk:
            return selected_cols, self.resolve_foreign_keys(rows, table)
        return selected_cols, [list(r) for r in rows]

    def get_direct_indicator(self, table_name: str, column_name: str, year: int) -> dict[int, float]:
        """Возвращает словарь {id_organization: значение} для прямого показателя за год."""
        table = self._validate_table(table_name)
        self._validate_columns(table, [column_name])
        if table == "organization":
            self.cursor.execute(
                f"SELECT id, {column_name} FROM organization WHERE god = ?",
                (int(year),),
            )
        else:
            self.cursor.execute(
                f"SELECT id_organization, {column_name} FROM {table} WHERE god = ?",
                (int(year),),
            )
        return {int(row[0]): float(row[1]) for row in self.cursor.fetchall() if row[1] is not None}

    def fetch_values_by_org_ids(
        self,
        table_name: str,
        column_name: str,
        org_ids: Iterable[int],
        year: int | None = None,
    ) -> list[float]:
        """Возвращает список числовых значений столбца для указанных id организаций."""
        ids = [int(i) for i in org_ids]
        if not ids:
            return []
        table = self._validate_table(table_name)
        self._validate_columns(table, [column_name])
        id_col = "id" if table == "organization" else "id_organization"
        placeholders = ", ".join("?" for _ in ids)
        params: list[Any] = list(ids)
        sql = f"SELECT {column_name} FROM {table} WHERE {id_col} IN ({placeholders})"
        if year is not None and table in YEARLY_TABLES:
            sql += " AND god = ?"
            params.append(int(year))
        self.cursor.execute(sql, params)
        return [float(row[0]) for row in self.cursor.fetchall() if row[0] is not None]

    def fetch_simulation_records(self, year: int) -> list[dict[str, Any]]:
        """Возвращает объединённые производственно-финансовые данные хозяйств за указанный год."""
        self.cursor.execute(
            """
            SELECT
                o.id AS org_id,
                o.god AS year,
                o.nazvanie AS org_name,
                o.ploshad_selskoxozyastvennih_ugodiy AS area_ha,
                r.id AS raion_id,
                r.nazvanie AS raion_name,
                z.id AS zona_id,
                z.nazvanie AS zona_name,
                COALESCE(c.srednegodovoe_pogolovie, 0.0) AS herd_count,
                COALESCE(m.proizvedeno_moloka, 0.0) AS produced_cwt,
                COALESCE(m.realizovano_moloka, 0.0) AS sold_cwt,
                COALESCE(m.polnaya_sebestoimost_realizovanogo_moloka, 0.0) AS full_cost_k,
                COALESCE(m.virychka_ot_realizacii_moloka, 0.0) AS revenue_k,
                COALESCE(m.gosudarstvennaya_podderska_molochnoy_otrasli, 0.0) AS subsidy_k
            FROM milk m
            JOIN organization o ON o.id = m.id_organization AND o.god = m.god
            JOIN raion r ON r.id = o.id_raion
            JOIN zona z ON z.id = r.id_zona
            LEFT JOIN cow c ON c.id_organization = m.id_organization AND c.god = m.god
            WHERE m.god = ?
            ORDER BY z.id, r.nazvanie, o.nazvanie
            """,
            (int(year),),
        )
        columns = [desc[0] for desc in self.cursor.description]
        return [dict(zip(columns, row)) for row in self.cursor.fetchall()]

    # -------------------- Добавление записей --------------------

    @staticmethod
    def _require_non_empty(text: str, message: str = "Поля не должны быть пустыми") -> str:
        cleaned = text.strip()
        if not cleaned:
            raise DatabaseError(message)
        return cleaned

    @staticmethod
    def _parse_float(value: Any) -> float:
        try:
            text = str(value).strip().replace(",", ".")
            return float(text)
        except (ValueError, TypeError) as exc:
            raise DatabaseError("Значения введены неверно") from exc

    @staticmethod
    def _parse_int(value: Any) -> int:
        try:
            return int(str(value).strip())
        except (ValueError, TypeError) as exc:
            raise DatabaseError("Значения введены неверно") from exc

    def insert_subject(self, name: str) -> None:
        cleaned = self._require_non_empty(name)
        try:
            self.cursor.execute("INSERT INTO subject (nazvanie) VALUES (?)", (cleaned,))
            self.conn.commit()
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError("Значения введены неверно") from exc

    def insert_zona(self, name: str, subject_name: str) -> None:
        cleaned = self._require_non_empty(name)
        subject_id = self.find_id_by_name("subject", subject_name)
        if subject_id is None:
            raise DatabaseError("Значения введены неверно")
        try:
            self.cursor.execute(
                "INSERT INTO zona (nazvanie, id_subject) VALUES (?, ?)",
                (cleaned, subject_id),
            )
            self.conn.commit()
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError("Значения введены неверно") from exc

    def insert_raion(self, name: str, zona_name: str) -> None:
        cleaned = self._require_non_empty(name)
        zona_id = self.find_id_by_name("zona", zona_name)
        if zona_id is None:
            raise DatabaseError("Значения введены неверно")
        try:
            self.cursor.execute(
                "INSERT INTO raion (nazvanie, id_zona) VALUES (?, ?)",
                (cleaned, zona_id),
            )
            self.conn.commit()
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError("Значения введены неверно") from exc

    def insert_organization(self, year: Any, name: str, area: Any, raion_name: str) -> None:
        cleaned = self._require_non_empty(name)
        year_int = self._parse_int(year)
        area_float = self._parse_float(area)
        raion_id = self.find_id_by_name("raion", raion_name)
        if raion_id is None:
            raise DatabaseError("Значения введены неверно")
        try:
            self.cursor.execute(
                """
                INSERT INTO organization (god, nazvanie, ploshad_selskoxozyastvennih_ugodiy, id_raion)
                VALUES (?, ?, ?, ?)
                """,
                (year_int, cleaned, area_float, raion_id),
            )
            self.conn.commit()
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError("Значения введены неверно") from exc

    def insert_cow_and_milk(
        self,
        year: Any,
        org_name: str,
        cow_values: dict[str, Any],
        milk_values: dict[str, Any],
    ) -> None:
        year_int = self._parse_int(year)
        org_id = self.find_id_by_name("organization", org_name, year=year_int)
        if org_id is None:
            raise DatabaseError("Значения введены неверно")
        parsed_cow = {k: self._parse_float(v) for k, v in cow_values.items()}
        parsed_milk = {k: self._parse_float(v) for k, v in milk_values.items()}
        self.insert_cow_and_milk_by_org_id(year_int, org_id, parsed_cow, parsed_milk, commit=True)

    def insert_cow_and_milk_by_org_id(
        self,
        year: int,
        org_id: int,
        cow_values: dict[str, float],
        milk_values: dict[str, float],
        commit: bool = True,
    ) -> None:
        """Атомарно вставляет связанные записи в таблицы cow и milk."""
        try:
            self.cursor.execute(
                """
                INSERT INTO cow (
                    god, srednegodovoe_pogolovie, zatrati_na_molochnoe_stado,
                    priplod, id_organization
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    int(year),
                    float(cow_values["srednegodovoe_pogolovie"]),
                    float(cow_values["zatrati_na_molochnoe_stado"]),
                    float(cow_values["priplod"]),
                    int(org_id),
                ),
            )
            self.cursor.execute(
                """
                INSERT INTO milk (
                    god, proizvedeno_moloka, proizvodstvennaya_sebestoimost_moloka,
                    realizovano_moloka, polnaya_sebestoimost_realizovanogo_moloka,
                    virychka_ot_realizacii_moloka,
                    gosudarstvennaya_podderska_molochnoy_otrasli, id_organization
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    int(year),
                    float(milk_values["proizvedeno_moloka"]),
                    float(milk_values["proizvodstvennaya_sebestoimost_moloka"]),
                    float(milk_values["realizovano_moloka"]),
                    float(milk_values["polnaya_sebestoimost_realizovanogo_moloka"]),
                    float(milk_values["virychka_ot_realizacii_moloka"]),
                    float(milk_values.get("gosudarstvennaya_podderska_molochnoy_otrasli", 0.0)),
                    int(org_id),
                ),
            )
            if commit:
                self.conn.commit()
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError("Значения введены неверно") from exc

    # -------------------- Обновление записей --------------------

    def update_subject(self, record_id: Any, name: str) -> None:
        cleaned = self._require_non_empty(name)
        try:
            self.cursor.execute(
                "UPDATE subject SET nazvanie = ? WHERE id = ?",
                (cleaned, self._parse_int(record_id)),
            )
            self.conn.commit()
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError("Введены неверные значения") from exc

    def update_zona(self, record_id: Any, name: str, subject_name: str) -> None:
        cleaned = self._require_non_empty(name)
        subject_id = self.find_id_by_name("subject", subject_name)
        if subject_id is None:
            raise DatabaseError("Введены неверные значения")
        try:
            self.cursor.execute(
                "UPDATE zona SET nazvanie = ?, id_subject = ? WHERE id = ?",
                (cleaned, subject_id, self._parse_int(record_id)),
            )
            self.conn.commit()
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError("Введены неверные значения") from exc

    def update_raion(self, record_id: Any, name: str, zona_name: str) -> None:
        cleaned = self._require_non_empty(name)
        zona_id = self.find_id_by_name("zona", zona_name)
        if zona_id is None:
            raise DatabaseError("Введены неверные значения")
        try:
            self.cursor.execute(
                "UPDATE raion SET nazvanie = ?, id_zona = ? WHERE id = ?",
                (cleaned, zona_id, self._parse_int(record_id)),
            )
            self.conn.commit()
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError("Введены неверные значения") from exc

    def update_organization(
        self,
        record_id: Any,
        year: Any,
        name: str,
        area: Any,
        raion_name: str,
    ) -> None:
        cleaned = self._require_non_empty(name)
        year_int = self._parse_int(year)
        area_float = self._parse_float(area)
        raion_id = self.find_id_by_name("raion", raion_name)
        if raion_id is None:
            raise DatabaseError("Введены неверные значения")
        try:
            self.cursor.execute(
                """
                UPDATE organization
                SET god = ?, nazvanie = ?, ploshad_selskoxozyastvennih_ugodiy = ?, id_raion = ?
                WHERE id = ?
                """,
                (year_int, cleaned, area_float, raion_id, self._parse_int(record_id)),
            )
            self.conn.commit()
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError("Введены неверные значения") from exc

    def update_cow(
        self,
        old_year: Any,
        old_org_name: str,
        new_year: Any,
        new_org_name: str,
        cow_values: dict[str, Any],
    ) -> None:
        old_year_int = self._parse_int(old_year)
        new_year_int = self._parse_int(new_year)
        old_org_id = self.find_id_by_name("organization", old_org_name, year=old_year_int)
        new_org_id = self.find_id_by_name("organization", new_org_name, year=new_year_int)
        if old_org_id is None or new_org_id is None:
            raise DatabaseError("Введены неверные значения")
        try:
            self.cursor.execute(
                """
                UPDATE cow
                SET god = ?, srednegodovoe_pogolovie = ?, zatrati_na_molochnoe_stado = ?,
                    priplod = ?, id_organization = ?
                WHERE god = ? AND id_organization = ?
                """,
                (
                    new_year_int,
                    self._parse_float(cow_values["srednegodovoe_pogolovie"]),
                    self._parse_float(cow_values["zatrati_na_molochnoe_stado"]),
                    self._parse_float(cow_values["priplod"]),
                    new_org_id,
                    old_year_int,
                    old_org_id,
                ),
            )
            self.conn.commit()
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError("Введены неверные значения") from exc

    def update_milk(
        self,
        old_year: Any,
        old_org_name: str,
        new_year: Any,
        new_org_name: str,
        milk_values: dict[str, Any],
    ) -> None:
        old_year_int = self._parse_int(old_year)
        new_year_int = self._parse_int(new_year)
        old_org_id = self.find_id_by_name("organization", old_org_name, year=old_year_int)
        new_org_id = self.find_id_by_name("organization", new_org_name, year=new_year_int)
        if old_org_id is None or new_org_id is None:
            raise DatabaseError("Введены неверные значения")
        try:
            self.cursor.execute(
                """
                UPDATE milk
                SET god = ?, proizvedeno_moloka = ?, proizvodstvennaya_sebestoimost_moloka = ?,
                    realizovano_moloka = ?, polnaya_sebestoimost_realizovanogo_moloka = ?,
                    virychka_ot_realizacii_moloka = ?,
                    gosudarstvennaya_podderska_molochnoy_otrasli = ?, id_organization = ?
                WHERE god = ? AND id_organization = ?
                """,
                (
                    new_year_int,
                    self._parse_float(milk_values["proizvedeno_moloka"]),
                    self._parse_float(milk_values["proizvodstvennaya_sebestoimost_moloka"]),
                    self._parse_float(milk_values["realizovano_moloka"]),
                    self._parse_float(milk_values["polnaya_sebestoimost_realizovanogo_moloka"]),
                    self._parse_float(milk_values["virychka_ot_realizacii_moloka"]),
                    self._parse_float(milk_values["gosudarstvennaya_podderska_molochnoy_otrasli"]),
                    new_org_id,
                    old_year_int,
                    old_org_id,
                ),
            )
            self.conn.commit()
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError("Введены неверные значения") from exc

    # -------------------- Удаление записей --------------------

    def delete_record(self, table_or_display: str, row_values: Sequence[Any]) -> None:
        """Удаляет запись из таблицы с проверкой ссылочной целостности."""
        table = self.resolve_table_name(table_or_display)
        if table in ("cow", "milk"):
            year = self._parse_int(row_values[0])
            org_name = str(row_values[-1])
            org_id = self.find_id_by_name("organization", org_name, year=year)
            if org_id is None:
                raise DatabaseError("Организация не найдена")
            try:
                self.cursor.execute(
                    "DELETE FROM milk WHERE god = ? AND id_organization = ?",
                    (year, org_id),
                )
                self.cursor.execute(
                    "DELETE FROM cow WHERE god = ? AND id_organization = ?",
                    (year, org_id),
                )
                self.conn.commit()
            except sqlite3.Error as exc:
                self.conn.rollback()
                raise DatabaseError("Ошибка при удалении записи") from exc
            return

        record_id = self._parse_int(row_values[0])
        dep = DEPENDENT_TABLE_MAP.get(table)
        if dep is not None:
            child_table, fk_col = dep
            self.cursor.execute(
                f"SELECT 1 FROM {child_table} WHERE {fk_col} = ? LIMIT 1",
                (record_id,),
            )
            if self.cursor.fetchone() is not None:
                raise DatabaseError("Необходимо удалить связанные данные")

        try:
            self.cursor.execute(f"DELETE FROM {table} WHERE id = ?", (record_id,))
            self.conn.commit()
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError("Ошибка при удалении записи") from exc

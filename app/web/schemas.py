"""Pydantic v2 схемы запросов для REST API веб-приложения."""

from __future__ import annotations

from typing import Any

from pydantic import AliasChoices, BaseModel, ConfigDict, Field

from app.services.simulation import SCOPE_ALL


# -------------------- CRUD для таблиц --------------------


class SubjectCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str


class ZonaCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str
    subject_name: str


class RaionCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str
    zona_name: str


class OrganizationCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")
    year: int | str
    name: str
    area: float | int | str
    raion_name: str


class CowMilkCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")
    year: int | str
    org_name: str
    cow_values: dict[str, float | int | str]
    milk_values: dict[str, float | int | str]


class SubjectUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")
    record_id: int | str = Field(validation_alias=AliasChoices("record_id", "id"))
    name: str


class ZonaUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")
    record_id: int | str = Field(validation_alias=AliasChoices("record_id", "id"))
    name: str
    subject_name: str


class RaionUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")
    record_id: int | str = Field(validation_alias=AliasChoices("record_id", "id"))
    name: str
    zona_name: str


class OrganizationUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")
    record_id: int | str = Field(validation_alias=AliasChoices("record_id", "id"))
    year: int | str
    name: str
    area: float | int | str
    raion_name: str


class CowUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")
    old_year: int | str
    old_org_name: str
    new_year: int | str
    new_org_name: str
    cow_values: dict[str, float | int | str]


class MilkUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")
    old_year: int | str
    old_org_name: str
    new_year: int | str
    new_org_name: str
    milk_values: dict[str, float | int | str]


class DeleteRecordRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    row_values: list[Any]


# -------------------- Excel --------------------


class ExcelExportRequest(BaseModel):
    filename: str = "export.xlsx"
    header_lines: list[str] = Field(default_factory=list)
    columns: list[str]
    rows: list[list[Any]]


# -------------------- Отчёты, группировки и дашборд --------------------


class ReportQueryRequest(BaseModel):
    query_id: int
    op_symbol: str
    threshold: float | int | str | None = None
    year: int


class GroupingRequest(BaseModel):
    group_type: int
    groups_count: int | None = None
    year: int
    use_sturges: bool = False


class DashboardDataRequest(BaseModel):
    table_title: str
    groups_count: int
    year: int
    metric: str | None = None


# -------------------- Корреляционно-регрессионный анализ --------------------


class CorrelationAnalyzeRequest(BaseModel):
    year: int
    model_type: str
    y_name: str
    x_names: list[str]


class CorrelationPredictRequest(BaseModel):
    year: int
    model_type: str
    y_name: str
    x_names: list[str]
    x_values: list[float] | dict[str, float]


# -------------------- Сценарное моделирование и оптимизация --------------------


class SimulationAnalyzeRequest(BaseModel):
    year: int
    scope_level: str = SCOPE_ALL
    scope_value: str | None = None


class SimulationWhatIfRequest(BaseModel):
    year: int
    scope_level: str = SCOPE_ALL
    scope_value: str | None = None
    price_delta_pct: float = 0.0
    cost_delta_pct: float = 0.0
    volume_delta_pct: float = 0.0
    subsidy_delta_pct: float = 0.0


class SimulationOptimizeRequest(BaseModel):
    year: int
    scope_level: str = SCOPE_ALL
    scope_value: str | None = None
    strategy: str
    budget_k: float
    per_farm_cap_k: float | None = None
    distribute_remainder: bool = False


# -------------------- ИИ-отчёт --------------------


class AIReportRequest(BaseModel):
    rows: list[list[Any]]

"""Конфигурация, константы и справочники приложения."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

IS_FROZEN = bool(getattr(sys, "frozen", False))
BASE_DIR = Path(__file__).resolve().parent.parent
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR)).resolve() if IS_FROZEN else BASE_DIR
APP_DATA_DIR = Path(sys.executable).resolve().parent if IS_FROZEN else BASE_DIR

BUNDLED_DB_PATH = RESOURCE_DIR / "db.db"
DB_PATH = APP_DATA_DIR / "db.db"
STATIC_DIR = RESOURCE_DIR / "app" / "web" / "static"


def ensure_runtime_db(
    target_path: Path | None = None,
    seed_path: Path | None = None,
) -> Path:
    """Гарантирует наличие рабочей БД рядом с приложением (при первом запуске .exe копирует эталонную БД)."""
    target = Path(target_path) if target_path is not None else DB_PATH
    if target.exists():
        return target

    seed = Path(seed_path) if seed_path is not None else BUNDLED_DB_PATH
    if seed.exists() and seed.resolve() != target.resolve():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(seed, target)
        return target

    raise FileNotFoundError(
        f"Файл базы данных не найден: {target}. Поместите db.db рядом с приложением."
    )


def _load_dotenv(env_path: Path) -> None:
    """Загружает переменные окружения из локального файла .env (если он существует)."""
    if not env_path.exists():
        return
    try:
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key:
                os.environ.setdefault(key, value)
    except OSError:
        pass


_load_dotenv(APP_DATA_DIR / ".env")

# Настройки Mistral AI (задаются через .env или переменную окружения MISTRAL_API_KEY)
MISTRAL_API_KEY = os.environ.get("MISTRAL_API_KEY", "")
MISTRAL_MODEL = os.environ.get("MISTRAL_MODEL", "mistral-small-latest")


def get_mistral_api_key() -> str:
    """Возвращает API-ключ Mistral AI из окружения (при необходимости перечитывая .env)."""
    key = os.environ.get("MISTRAL_API_KEY", "").strip()
    if not key:
        _load_dotenv(APP_DATA_DIR / ".env")
        key = os.environ.get("MISTRAL_API_KEY", "").strip()
    return key

AI_SYSTEM_PROMPT = (
    "Ты — опытный аналитик сельскохозяйственных данных. Изучи предоставленные "
    "статистические данные, оформленные в виде интервального ряда распределения показателей.\n"
    "Задача:\n"
    "Составить подробный аналитический отчет, который обязательно должен включать следующие разделы:\n"
    "1. Общая характеристика распределения. Опиши тип распределения (симметричное, асимметричное, "
    "равномерное), его форму и основные свойства на основе предоставленных частот. Укажи, в каких "
    "границах сконцентрирована основная масса хозяйств.\n"
    "2. Выявление аномалий и особенностей данных. Особое внимание удели наличию пустых или нулевых "
    "значений частот, а также резким разрывам в данных. Если в данных присутствуют группировочные "
    "признаки с разными единицами измерения (например, проценты и абсолютные значения), опиши "
    "особенности анализа для каждого случая. Сделай предположение о возможных причинах возникновения "
    "аномалий.\n"
    "3. Тенденции и закономерности. Проанализируй динамику изменения частот или средних значений "
    "при переходе от одной группы к другой. Сформулируй основные тенденции, свойственные данной "
    "совокупности хозяйств в 2022 году.\n"
    "4. Рекомендации по дальнейшему анализу. Предложи конкретные шаги для углубленного исследования "
    "(например, расчет статистических показателей вариации, сравнение с другими годами, анализ причин "
    "попадания хозяйств в крайние группы).\n"
    "Отчет должен быть структурированным, информативным, написанным на основе сухих фактов и "
    "логических умозаключений.\n"
    "При оформлении ответа не используй жирный шрифт, курсив и подчеркивания.\n"
)

# Иерархия справочных таблиц БД
HIERARCHY_TABLES: tuple[str, ...] = ("subject", "zona", "raion", "organization")
ALL_TABLES: frozenset[str] = frozenset(HIERARCHY_TABLES + ("cow", "milk"))

# Родительская таблица для разрешения внешних ключей (последнего столбца таблицы)
PARENT_TABLE_MAP: dict[str, str] = {
    "zona": "subject",
    "raion": "zona",
    "organization": "raion",
    "cow": "organization",
    "milk": "organization",
}

# Зависимые таблицы, препятствующие удалению записи: table -> (child_table, fk_column)
DEPENDENT_TABLE_MAP: dict[str, tuple[str, str]] = {
    "subject": ("zona", "id_subject"),
    "zona": ("raion", "id_zona"),
    "raion": ("organization", "id_raion"),
    "organization": ("cow", "id_organization"),
}

# Таблицы с полем года (god)
YEARLY_TABLES: frozenset[str] = frozenset({"organization", "cow", "milk"})

# Отображаемые названия таблиц
TABLE_DISPLAY_TO_NAME: dict[str, str] = {
    "Субъекты": "subject",
    "Зоны": "zona",
    "Районы": "raion",
    "Организации": "organization",
    "Данные по молоку": "milk",
    "Данные по коровам": "cow",
}
TABLE_NAME_TO_DISPLAY: dict[str, str] = {v: k for k, v in TABLE_DISPLAY_TO_NAME.items()}

VALUES_CB: tuple[str, ...] = (
    "Субъекты",
    "Зоны",
    "Районы",
    "Организации",
    "Данные по молоку",
    "Данные по коровам",
)

# Отображаемые названия столбцов БД
COLUMN_DISPLAY_NAMES: dict[str, str] = {
    "id": "ID",
    "god": "Год",
    "nazvanie": "Наименование",
    "id_subject": "Субъект",
    "id_zona": "Зона",
    "id_raion": "Район",
    "id_organization": "Организация",
    "ploshad_selskoxozyastvennih_ugodiy": "Площадь сельскохозяйственных угодий (га)",
    "srednegodovoe_pogolovie": "Средне-годовое поголовье (гол.)",
    "zatrati_na_molochnoe_stado": "Затраты на молочное стадо - всего (тыс. руб.)",
    "priplod": "Приплод (гол.)",
    "proizvedeno_moloka": "Произведено молока (ц)",
    "proizvodstvennaya_sebestoimost_moloka": "Производственная себестоимость молока - всего (тыс. руб.)",
    "realizovano_moloka": "Реализовано молока (ц)",
    "polnaya_sebestoimost_realizovanogo_moloka": "Полная себестоимость реализованного молока (тыс. руб.)",
    "virychka_ot_realizacii_moloka": "Выручка от реализации молока - всего (тыс. руб.)",
    "gosudarstvennaya_podderska_molochnoy_otrasli": "Государственная поддержка молочной отрасли (тыс. руб.)",
}

DISPLAY_TO_COLUMN_NAME: dict[str, str] = {v: k for k, v in COLUMN_DISPLAY_NAMES.items()}

# Расчётные показатели (порядок важен для совместимости интерфейса)
METRIC_YIELD = "Среднегодовой удой на 1 корову (кг/гол.)"
METRIC_CALVES_PER_100 = "Получено приплода на 100 коров (гол.)"
METRIC_COST_PER_COW = "Средние затраты на одну корову в год (тыс. руб.)"
METRIC_PROFIT_PER_CWT = "Получено прибыли от реализации 1 ц молока (руб.)"
METRIC_MARKETABILITY = "Уровень товарности (%)"
METRIC_HERD_PER_100HA = "Поголовье молочного стада на 100 га с.-х. угодий (гол.)"
METRIC_PROD_COST_PER_CWT = "Производственная себестоимость 1 ц молока (руб.)"
METRIC_GROSS_PROFITABILITY = "Валовая рентабельность реализованного молока (%)"
METRIC_AVG_SALE_PRICE = "Средняя цена реализации 1 ц молока (руб.)"

VALUES_CB_CALCULATE: tuple[str, ...] = (
    METRIC_YIELD,
    METRIC_CALVES_PER_100,
    METRIC_COST_PER_COW,
    METRIC_PROFIT_PER_CWT,
    METRIC_MARKETABILITY,
    METRIC_HERD_PER_100HA,
    METRIC_PROD_COST_PER_CWT,
    METRIC_GROSS_PROFITABILITY,
    METRIC_AVG_SALE_PRICE,
)

# Заголовки и строки модуля группировок
GROUP_MODULE_TITLES: tuple[str, ...] = (
    "Группы хозяйств по поголовью молочного стада на 100 га с.-х. угодий (гол.)",
    "Группы хозяйств по уровню продуктивности (кг/гол.)",
)

GROUP_MODULE_ROWS_1: tuple[str, ...] = (
    "Количество хозяйств в группе",
    "Среднее значение группировочного признака",
    "Площадь сельскохозяйственных угодий, приходящаяся в среднем на 1 хозяйство (га)",
    "Удельный вес группы по площади сельскохозяйственных угодий (га)",
    "Поголовье коров в среднем на 1 хозяйство (гол.)",
    "Удельный вес группы по поголовью молочного стада (%)",
    "Производство молока в среднем на 1 хозяйство (ц)",
    "Удельный вес группы по производству молока (%)",
    METRIC_YIELD,
    METRIC_CALVES_PER_100,
    METRIC_COST_PER_COW,
    METRIC_PROD_COST_PER_CWT,
    METRIC_AVG_SALE_PRICE,
    METRIC_PROFIT_PER_CWT,
    METRIC_MARKETABILITY,
    "Сумма государственной поддержки отрасли, приходящаяся в среднем на 1 хозяйство (тыс. руб.)",
    "Удельный вес группы по сумме полученной государственной поддержки (%)",
    METRIC_GROSS_PROFITABILITY,
)

GROUP_MODULE_ROWS_2: tuple[str, ...] = (
    "Количество хозяйств в группе",
    "Среднее значение группировочного признака",
    "Поголовье коров в среднем на 1 хозяйство (гол.)",
    "Удельный вес группы по поголовью молочного стада (%)",
    "Производство молока в среднем на 1 хозяйство (ц)",
    "Удельный вес группы по производству молока (%)",
    METRIC_CALVES_PER_100,
    METRIC_COST_PER_COW,
    METRIC_PROD_COST_PER_CWT,
    METRIC_AVG_SALE_PRICE,
    METRIC_PROFIT_PER_CWT,
    METRIC_MARKETABILITY,
    "Сумма государственной поддержки отрасли, приходящаяся в среднем на 1 хозяйство (тыс. руб.)",
    "Удельный вес группы по сумме полученной государственной поддержки (%)",
    METRIC_GROSS_PROFITABILITY,
)

# Корреляционно-регрессионный анализ
TYPE_CORRELATION_REGRESS: tuple[str, ...] = (
    "Линейная",
    "Степенная",
    "Полиномиальная",
    "Экспоненциальная",
)

CORRELATION_REGRESS_COLUMNS: tuple[str, ...] = (
    "Средне-годовое поголовье (гол.)",
    "Затраты на молочное стадо - всего (тыс. руб.)",
    "Приплод (гол.)",
    "Произведено молока (ц)",
    "Производственная себестоимость молока - всего (тыс. руб.)",
    METRIC_PROD_COST_PER_CWT,
    "Реализовано молока (ц)",
    "Полная себестоимость реализованного молока (тыс. руб.)",
    "Выручка от реализации молока - всего (тыс. руб.)",
    METRIC_AVG_SALE_PRICE,
    METRIC_GROSS_PROFITABILITY,
    "Площадь сельскохозяйственных угодий, га",
    "Государственная поддержка молочной отрасли (тыс. руб.)",
    METRIC_HERD_PER_100HA,
    METRIC_YIELD,
    METRIC_CALVES_PER_100,
    METRIC_COST_PER_COW,
    METRIC_PROFIT_PER_CWT,
    METRIC_MARKETABILITY,
)

DIRECT_INDICATOR_MAPPING: dict[str, tuple[str, str]] = {
    "Средне-годовое поголовье (гол.)": ("cow", "srednegodovoe_pogolovie"),
    "Затраты на молочное стадо - всего (тыс. руб.)": ("cow", "zatrati_na_molochnoe_stado"),
    "Приплод (гол.)": ("cow", "priplod"),
    "Произведено молока (ц)": ("milk", "proizvedeno_moloka"),
    "Производственная себестоимость молока - всего (тыс. руб.)": ("milk", "proizvodstvennaya_sebestoimost_moloka"),
    "Реализовано молока (ц)": ("milk", "realizovano_moloka"),
    "Полная себестоимость реализованного молока (тыс. руб.)": ("milk", "polnaya_sebestoimost_realizovanogo_moloka"),
    "Выручка от реализации молока - всего (тыс. руб.)": ("milk", "virychka_ot_realizacii_moloka"),
    "Государственная поддержка молочной отрасли (тыс. руб.)": ("milk", "gosudarstvennaya_podderska_molochnoy_otrasli"),
    "Площадь сельскохозяйственных угодий, га": ("organization", "ploshad_selskoxozyastvennih_ugodiy"),
    "Площадь сельскохозяйственных угодий (га)": ("organization", "ploshad_selskoxozyastvennih_ugodiy"),
}

# Импорт данных из Excel
IMPORT_COW_FIELDS: tuple[str, ...] = (
    "srednegodovoe_pogolovie",
    "zatrati_na_molochnoe_stado",
    "priplod",
)

IMPORT_MILK_FIELDS: tuple[str, ...] = (
    "proizvedeno_moloka",
    "proizvodstvennaya_sebestoimost_moloka",
    "realizovano_moloka",
    "polnaya_sebestoimost_realizovanogo_moloka",
    "virychka_ot_realizacii_moloka",
    "gosudarstvennaya_podderska_molochnoy_otrasli",
)

IMPORT_OPTIONAL_FIELDS: frozenset[str] = frozenset({"gosudarstvennaya_podderska_molochnoy_otrasli"})

IMPORT_REQUIRED_COLUMNS: tuple[str, ...] = (
    "id_organization",
    *IMPORT_COW_FIELDS,
    *(f for f in IMPORT_MILK_FIELDS if f not in IMPORT_OPTIONAL_FIELDS),
)

IMPORT_TEMPLATE_SPEC: tuple[tuple[str, str, object], ...] = (
    ("id_organization", "Организация", 'ООО "Пример"'),
    ("srednegodovoe_pogolovie", "Средне-годовое поголовье (гол.)", 1000),
    ("zatrati_na_molochnoe_stado", "Затраты на молочное стадо (тыс. руб.)", 250000),
    ("priplod", "Приплод (гол.)", 1200),
    ("proizvedeno_moloka", "Произведено молока (ц)", 100000),
    ("proizvodstvennaya_sebestoimost_moloka", "Производственная себестоимость молока (тыс. руб.)", 220000),
    ("realizovano_moloka", "Реализовано молока (ц)", 95000),
    ("polnaya_sebestoimost_realizovanogo_moloka", "Полная себестоимость реализованного молока (тыс. руб.)", 210000),
    ("virychka_ot_realizacii_moloka", "Выручка от реализации молока (тыс. руб.)", 320000),
    ("gosudarstvennaya_podderska_molochnoy_otrasli", "Государственная поддержка (тыс. руб.)", 40000),
)

IMPORT_EXAMPLE_ROWS: tuple[tuple[str, str, str], ...] = (
    ("id_organization", "Наименование организации", 'ООО "Мана"'),
    ("srednegodovoe_pogolovie", "Средне-годовое поголовье (гол.)", "1181"),
    ("zatrati_na_molochnoe_stado", "Затраты на молочное стадо (тыс. руб.)", "454314"),
    ("priplod", "Приплод (гол.)", "1585"),
    ("proizvedeno_moloka", "Произведено молока (ц)", "128364.2"),
    ("proizvodstvennaya_sebestoimost_moloka", "Производств. себестоимость молока (тыс. руб.)", "408883"),
    ("realizovano_moloka", "Реализовано молока (ц)", "123714.2"),
    ("polnaya_sebestoimost_realizovanogo_moloka", "Полная себестоимость реализ. молока (тыс. руб.)", "394085"),
    ("virychka_ot_realizacii_moloka", "Выручка от реализации молока (тыс. руб.)", "459457"),
    ("gosudarstvennaya_podderska_molochnoy_otrasli", "Гос. поддержка отрасли (тыс. руб.), необязательно", "40000"),
)

# Палитра UI
COLORS = {
    "primary": "#4CAF50",
    "primary_hover": "#45a049",
    "danger": "#f44336",
    "danger_hover": "#d32f2f",
    "warning": "#ff9800",
    "info": "#2196F3",
    "neutral": "#6c757d",
    "neutral_hover": "#5a6268",
    "bg_page": "#ebebeb",
    "bg_toolbar": "#dbdbdb",
    "stripe_odd": "#ededed",
    "stripe_even": "white",
    "text_dark": "#333333",
    "text_muted": "#666666",
    "border": "#cccccc",
    "border_light": "#e0e0e0",
}

ABOUT_PROGRAM = """
    Основным из назначений Красноярского ГАУ является научная деятельность по разработке
научно-обоснованных предложений и практических рекомендаций по эффективному развитию отраслей и подкомплексов АПК, в том числе молочного скотоводства.

    База данных будет полезна для специалистов агропромышленного комплекса: зоотехников,
ветеринаров, экономистов, а также преподавателей и студентов экономических специальностей и различных направлений подготовки.

    Во вкладке «Главная» можно просмотреть все основные данные из предоставленной базы
данных.

    Во вкладке «Таблицы» можно получить необходимую информацию по каждой таблице,
отредактировать значения или добавить новые.

    Во вкладке «Отчеты» можно выполнить готовые запросы и получить результат в виде таблицы и напечатанной статистики.

    Инструкции:

    Чтобы отредактировать таблицу, выполните следующие шаги:
        1. Откройте нужную таблицу
        2. Выберите строку, которую хотите редактировать
        3. Нажмите на кнопку «Редактировать»

    Чтобы добавить данные, выполните следующие шаги:
        1. Нажмите на кнопку «Добавить»
        2. Выберите нужную таблицу

Программу разработали студенты Красноярского Государственного Аграрного университета
Голубцов Георгий и Павлов Кирилл.
"""


def get_column_display_name(column_name: str) -> str:
    """Возвращает человекочитаемое название столбца (или исходное имя, если его нет в справочнике)."""
    return COLUMN_DISPLAY_NAMES.get(column_name, column_name)

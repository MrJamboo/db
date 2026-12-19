"""Скрипт сборки автономного исполняемого файла KgauDairyBI через PyInstaller."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

APP_NAME = "KgauDairyBI"
ROOT_DIR = Path(__file__).resolve().parent
STATIC_DIR = ROOT_DIR / "app" / "web" / "static"
DB_FILE = ROOT_DIR / "db.db"

HIDDEN_IMPORTS = [
    # Uvicorn dynamic loaders
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.auto",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.http.h11_impl",
    "uvicorn.protocols.websockets",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan",
    "uvicorn.lifespan.on",
    # FastAPI file upload (Excel import)
    "multipart",
    "python_multipart",
    # SciPy HiGHS LP/MILP solver & special funcs
    "scipy.optimize._highs._highs_wrapper",
    "scipy.optimize._highs._highs_constants",
    "scipy.special._cdflib",
    # scikit-learn Cython internals
    "sklearn.utils._typedefs",
    "sklearn.utils._heap",
    "sklearn.utils._sorting",
    "sklearn.utils._vector_sentinel",
    "sklearn.neighbors._partition_nodes",
    # Optional Mistral AI client (loaded lazily when MISTRAL_API_KEY is configured)
    "mistralai",
]

COLLECT_SUBMODULES = [
    "scipy.optimize",
    "sklearn.linear_model",
    "sklearn.preprocessing",
    "sklearn.metrics",
]

COLLECT_BINARIES = [
    "scipy",
]

EXCLUDE_MODULES = [
    "tkinter",
    "customtkinter",
    "matplotlib",
    "PIL",
    "PyQt5",
    "PySide6",
    "pytest",
]


def build() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except OSError:
                pass

    index_html = STATIC_DIR / "index.html"
    if not index_html.is_file():
        raise FileNotFoundError(
            f"Не найдена собранная статика фронтенда: {index_html}. "
            "Сначала выполните: npm --prefix frontend run build"
        )
    if not DB_FILE.is_file():
        raise FileNotFoundError(f"Не найден файл базы данных: {DB_FILE}")

    sep = os.pathsep
    cmd: list[str] = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--onefile",
        "--console",
        "--clean",
        "--noconfirm",
        "--name",
        APP_NAME,
        "--add-data",
        f"{STATIC_DIR}{sep}app/web/static",
        "--add-data",
        f"{DB_FILE}{sep}.",
    ]

    for mod in HIDDEN_IMPORTS:
        cmd.extend(["--hidden-import", mod])
    for pkg in COLLECT_SUBMODULES:
        cmd.extend(["--collect-submodules", pkg])
    for pkg in COLLECT_BINARIES:
        cmd.extend(["--collect-binaries", pkg])
    for mod in EXCLUDE_MODULES:
        cmd.extend(["--exclude-module", mod])

    cmd.append(str(ROOT_DIR / "main.py"))

    print("Запуск PyInstaller:", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT_DIR, check=True)

    ext = ".exe" if os.name == "nt" else ""
    out_path = ROOT_DIR / "dist" / f"{APP_NAME}{ext}"
    if out_path.is_file():
        size_mb = out_path.stat().st_size / (1024 * 1024)
        print(f"\nГотово! Собран файл: {out_path} ({size_mb:.1f} МБ)")


if __name__ == "__main__":
    build()

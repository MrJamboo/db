"""Точка входа веб-приложения анализа данных молочного скотоводства."""

from __future__ import annotations

import argparse
import multiprocessing
import os
import socket
import sys
import threading
import time
import webbrowser

import uvicorn

from app.config import IS_FROZEN, ensure_runtime_db
from app.web.server import create_app


def _configure_console_encoding() -> None:
    """Настраивает UTF-8 вывод в консоль (важно для Windows cp866/cp1251)."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except OSError:
                pass


def _find_free_port(host: str, start_port: int = 8000, end_port: int = 8050) -> int:
    """Находит свободный TCP-порт в указанном диапазоне."""
    bind_host = "127.0.0.1" if host in ("0.0.0.0", "::", "") else host
    for port in range(start_port, end_port + 1):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind((bind_host, port))
                return port
            except OSError:
                continue
    raise RuntimeError(f"Не удалось найти свободный порт в диапазоне {start_port}–{end_port}.")


def _open_browser_when_ready(host: str, port: int, url: str, timeout: float = 10.0) -> None:
    """Ждёт готовности TCP-порта и открывает браузер."""
    connect_host = "127.0.0.1" if host in ("0.0.0.0", "::", "") else host
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((connect_host, port), timeout=0.25):
                webbrowser.open(url)
                return
        except OSError:
            time.sleep(0.1)


def main() -> None:
    """Разбирает аргументы CLI, инициализирует БД, запускает uvicorn и при необходимости открывает браузер."""
    multiprocessing.freeze_support()
    _configure_console_encoding()

    env_port = os.environ.get("PORT", "").strip()
    default_port = int(env_port) if env_port.isdigit() else None

    parser = argparse.ArgumentParser(
        description="Веб-приложение анализа данных молочного скотоводства (Красноярский ГАУ)"
    )
    parser.add_argument(
        "--host",
        default=os.environ.get("HOST", "127.0.0.1"),
        help="Хост для привязки сервера (по умолчанию 127.0.0.1 или переменная HOST)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=default_port,
        help="Порт сервера (по умолчанию переменная PORT или автопоиск 8000–8050)",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Не открывать браузер автоматически после запуска",
    )
    args = parser.parse_args()

    try:
        db_file = ensure_runtime_db()
        host: str = args.host
        port: int = args.port if args.port is not None else _find_free_port(host, 8000, 8050)
        display_host = "127.0.0.1" if host in ("0.0.0.0", "::", "") else host
        url = f"http://{display_host}:{port}"

        if not args.no_browser:
            thread = threading.Thread(
                target=_open_browser_when_ready,
                args=(host, port, url),
                daemon=True,
            )
            thread.start()

        print("=" * 60)
        print("  Красноярский ГАУ — Аналитика молочного скотоводства")
        print(f"  Веб-интерфейс: {url}")
        print(f"  База данных:   {db_file}")
        print("  Не закрывайте это окно во время работы (Ctrl+C — выход)")
        print("=" * 60)
        uvicorn.run(
            create_app(),
            host=host,
            port=port,
            log_level="warning",
            proxy_headers=True,
            forwarded_allow_ips="*",
        )
    except KeyboardInterrupt:
        print("\nСервер остановлен.")
    except Exception as exc:  # pragma: no cover - защитный вывод при ошибке запуска .exe
        print(f"\nОшибка запуска приложения: {exc}", file=sys.stderr)
        if IS_FROZEN and sys.stdin and sys.stdin.isatty():
            try:
                input("Нажмите Enter для выхода...")
            except EOFError:
                pass
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
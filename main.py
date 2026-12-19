"""Точка входа веб-приложения анализа данных молочного скотоводства."""

from __future__ import annotations

import argparse
import socket
import threading
import time
import webbrowser

import uvicorn

from app.web.server import create_app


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


def _open_browser_when_ready(host: str, port: int, url: str, timeout: float = 5.0) -> None:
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
    """Разбирает аргументы CLI, запускает сервер uvicorn и при необходимости открывает браузер."""
    parser = argparse.ArgumentParser(
        description="Веб-приложение анализа данных молочного скотоводства"
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Хост для привязки сервера (по умолчанию 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="Порт сервера (по умолчанию автопоиск 8000–8050)",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Не открывать браузер автоматически после запуска",
    )
    args = parser.parse_args()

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

    print(f"Веб-сервер запущен: {url}")
    print("Для остановки нажмите Ctrl+C")
    uvicorn.run(create_app(), host=host, port=port, log_level="warning")


if __name__ == "__main__":
    main()
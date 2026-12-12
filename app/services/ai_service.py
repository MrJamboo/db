"""Сервис генерации аналитических отчётов через Mistral AI."""

from __future__ import annotations

from typing import Any, Sequence

from app.config import AI_SYSTEM_PROMPT, MISTRAL_MODEL, get_mistral_api_key


class AIService:
    """Обёртка над клиентом Mistral AI для анализа статистических таблиц."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str = MISTRAL_MODEL,
        system_prompt: str = AI_SYSTEM_PROMPT,
    ) -> None:
        self._api_key = api_key
        self.model = model
        self.system_prompt = system_prompt

    @staticmethod
    def format_data(rows: Sequence[Sequence[Any]]) -> str:
        """Преобразует табличные данные в текстовый формат для промпта."""
        lines = ["Данные для анализа:", ""]
        for row in rows:
            lines.append(" | ".join(str(cell) for cell in row))
        return "\n".join(lines) + "\n"

    def analyze(self, rows: Sequence[Sequence[Any]], status_callback=None) -> str:
        """Отправляет данные в Mistral AI и возвращает текст отчёта."""
        api_key = (self._api_key if self._api_key is not None else get_mistral_api_key()).strip()
        if not api_key:
            raise ValueError(
                "Не задан API-ключ Mistral AI. Создайте файл .env в корне проекта "
                "со строкой MISTRAL_API_KEY=ваш_ключ (см. .env.example)."
            )

        from mistralai import Mistral

        text = self.format_data(rows)
        if status_callback:
            status_callback("📊 Подключаюсь к AI сервису...")

        client = Mistral(api_key=api_key)

        if status_callback:
            status_callback("🧠 Отправляю запрос на анализ...")

        response = client.chat.complete(
            model=self.model,
            messages=[
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": text},
            ],
        )
        return response.choices[0].message.content

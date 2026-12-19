FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HOST=0.0.0.0 \
    PORT=7860

WORKDIR /app

# Создаём непривилегированного пользователя UID 1000 (требование Hugging Face Spaces и best-practice для Render)
RUN useradd -m -u 1000 user && chown -R user:user /app

COPY requirements.txt ./
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY --chown=user:user app ./app
COPY --chown=user:user main.py db.db ./

USER user

EXPOSE 7860

# Автоматически подхватывает $PORT (Render задаёт 10000, Hugging Face Spaces использует 7860)
CMD ["sh", "-c", "python main.py --host 0.0.0.0 --port ${PORT:-7860} --no-browser"]

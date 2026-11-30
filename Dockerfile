
FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /uvx /bin/

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY pyproject.toml uv.lock README.md ./

RUN uv sync --locked --no-dev

COPY . .

RUN groupadd --gid 10001 appuser \
    && useradd --uid 10001 --gid 10001 --no-create-home appuser \
    && chown -R 10001:10001 /app

USER 10001:10001

EXPOSE 3000

CMD [".venv/bin/uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "3000"]

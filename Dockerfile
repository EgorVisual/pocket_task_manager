FROM python:3.12-bookworm AS base
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*
RUN pip install -U pip poetry==2.1.4
RUN poetry config virtualenvs.create false
WORKDIR /app
COPY pyproject.toml ./

FROM base AS dev
RUN poetry install --only main
COPY . .
RUN useradd --create-home --uid 10001 app
USER app
ENTRYPOINT ["sh", "/app/startup.sh"]

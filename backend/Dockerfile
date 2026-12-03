FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OVELAH_STORAGE_DIR=/var/lib/ovelah/storage
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fontconfig fonts-liberation \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system --gid 10001 ovelah \
    && useradd --system --uid 10001 --gid ovelah ovelah \
    && install -d -o ovelah -g ovelah /var/lib/ovelah/storage

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=ovelah:ovelah app ./app
COPY --chown=ovelah:ovelah migrations ./migrations
COPY --chown=ovelah:ovelah alembic.ini create_database.py bootstrap_owner.py migrate_ies.py migrate_files.py ./
USER ovelah
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]

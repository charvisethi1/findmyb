# Postgres 16 + PostGIS 3 + pgvector, built from the official multi-arch image
# (the postgis/postgis image has no arm64 build for every tag).
FROM postgres:16-bookworm
RUN apt-get update \
 && apt-get install -y --no-install-recommends postgresql-16-postgis-3 postgresql-16-pgvector \
 && rm -rf /var/lib/apt/lists/*
COPY init.sql /docker-entrypoint-initdb.d/00-extensions.sql

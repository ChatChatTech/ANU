# PostgreSQL 16 + pgvector 0.8 + Apache AGE 1.5 (PG16 release branch)
#
# Base: pgvector/pgvector:pg16 ships pgvector pre-baked.
# We add Apache AGE on top by compiling from the release branch.
#
# Build:  docker build -t anu/postgres:16-pgvector-age ./infra/postgres
# Pin:    We tag this image and pin in docker-compose; do not chase "latest".

FROM pgvector/pgvector:pg16

ARG AGE_VERSION=PG16/v1.5.0
ARG DEBIAN_FRONTEND=noninteractive

# Install build deps, compile AGE, then strip the toolchain to keep the image lean.
RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
        build-essential \
        ca-certificates \
        git \
        flex \
        bison \
        libreadline-dev \
        zlib1g-dev \
        postgresql-server-dev-16 ; \
    cd /tmp; \
    git clone --depth 1 --branch "release/${AGE_VERSION}" https://github.com/apache/age.git; \
    cd age; \
    make PG_CONFIG=/usr/bin/pg_config; \
    make PG_CONFIG=/usr/bin/pg_config install; \
    cd /; \
    rm -rf /tmp/age; \
    apt-get purge -y --auto-remove \
        build-essential \
        git \
        flex \
        bison \
        libreadline-dev \
        zlib1g-dev \
        postgresql-server-dev-16; \
    rm -rf /var/lib/apt/lists/*

# Pre-load shared libs so AGE is available out of the box.
# session_preload_libraries is per-connection-safe; users can still SET search_path.
RUN echo "shared_preload_libraries = 'age'"            >> /usr/share/postgresql/postgresql.conf.sample; \
    echo "session_preload_libraries = 'age'"           >> /usr/share/postgresql/postgresql.conf.sample

LABEL org.opencontainers.image.title="anu/postgres" \
      org.opencontainers.image.description="PG16 + pgvector + Apache AGE for ANU" \
      org.opencontainers.image.vendor="ANet University"

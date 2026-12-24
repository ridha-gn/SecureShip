# syntax=docker/dockerfile:1

# Alpine is used because it ships far fewer packages than the Debian images,
# which means far fewer known vulnerabilities to carry (see docs/STUDY-GUIDE.md
# for the measured comparison).
#
# The base image is pinned by digest (in both stages) so every build starts
# from exactly the same bytes. Dependabot opens a pull request when a newer
# digest is published.

# --- Stage 1: install dependencies -------------------------------------------
FROM python:3.14-alpine@sha256:9d944bbbe74e157fd2489f44c5217fdf29c5edde90a11f1a99626570ae0ce193 AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# The virtual environment is created without pip: pip is only needed here, in
# the build stage, to install into it.
RUN python -m venv --without-pip /opt/venv

COPY requirements.txt .
# --require-hashes refuses any package whose file does not match the hash
# recorded in requirements.txt, which blocks tampered or swapped packages.
RUN pip --python /opt/venv/bin/python install --require-hashes --requirement requirements.txt

# --- Stage 2: runtime image ---------------------------------------------------
FROM python:3.14-alpine@sha256:9d944bbbe74e157fd2489f44c5217fdf29c5edde90a11f1a99626570ae0ce193 AS runtime

ARG COMMIT_SHA=unknown

LABEL org.opencontainers.image.title="SecureShip" \
      org.opencontainers.image.description="FastAPI service deployed through a security-gated pipeline" \
      org.opencontainers.image.source="https://github.com/ridha-gn/SecureShip" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.revision="${COMMIT_SHA}"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:${PATH}" \
    PORT=8000 \
    SECURESHIP_ENVIRONMENT=production \
    SECURESHIP_COMMIT_SHA=${COMMIT_SHA}

# 1. Apply the security updates Alpine has published since the base image was
#    built. Trivy reports these as fixable, so they would fail the gate.
# 2. Remove pip. It is a build tool, not a runtime dependency: without it,
#    code running in the container cannot install anything, and pip's bundled
#    libraries (one of which Trivy reports as vulnerable) leave the filesystem.
# 3. Create a dedicated unprivileged user with no home and no login shell.
RUN apk upgrade --no-cache \
    && pip uninstall --yes pip \
    && addgroup -S -g 10001 app \
    && adduser -S -D -H -u 10001 -G app -s /sbin/nologin app

WORKDIR /app

# Files stay owned by root and read-only for the app user, so a compromised
# process cannot rewrite its own code or dependencies.
COPY --from=builder /opt/venv /opt/venv
COPY app/ ./app/

USER 10001:10001

EXPOSE 8000

# Uses the Python standard library so curl does not have to be installed.
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('PORT', '8000') + '/health', timeout=2)"]

# "exec" makes uvicorn PID 1 so it receives SIGTERM and shuts down cleanly.
# Render injects its own PORT; 8000 is the default everywhere else.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --no-server-header"]

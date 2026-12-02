# ---- Étape 1 : build (installation des dépendances) ----
FROM python:3.12-slim AS build

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---- Étape 2 : image finale ----
FROM python:3.12-slim

ARG APP_VERSION=0.0.0-dev
ENV APP_VERSION=${APP_VERSION} \
    VINCITASKS_DB=/tmp/vincitasks.db \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Correctifs de sécurité de l'OS (PSSI R3/R5)
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

# Outils d'installation inutiles à l'exécution : retirés pour réduire la surface d'attaque (R5)
RUN pip uninstall -y pip setuptools wheel || true
    
# Utilisateur non root
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin appuser

# Dépendances installées à l'étape build
COPY --from=build /install /usr/local

WORKDIR /app
COPY app/ ./app/
COPY wsgi.py .

USER 10001
EXPOSE 8000

# python:3.12-slim n'a pas curl : le healthcheck passe par Python
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=2)" || exit 1

CMD ["gunicorn", "-b", "0.0.0.0:8000", "wsgi:app"]
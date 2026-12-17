FROM python:3.13-slim-bookworm AS runtime
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DJANGO_SETTINGS_MODULE=config.production
COPY requirements.txt .
RUN pip install --no-cache-dir --only-binary=:all: -r requirements.txt && mkdir -p /run/parser && chown 10001:10001 /run/parser
COPY . .
USER 10001:10001
CMD ["gunicorn","config.wsgi:application","-c","gunicorn.conf.py"]

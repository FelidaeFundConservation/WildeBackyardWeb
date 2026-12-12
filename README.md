# Wilde Backyard Web

Django web application for Wilde Backyard project.

## Setup

This project uses `uv` for package management.

### Installation

```bash
# Install dependencies
uv sync

# Install development dependencies
uv pip install -r requirements-dev.txt

# Install pre-commit hooks
uv run pre-commit install
```

### Running the Application

```bash
# Run development server
uv run python manage.py runserver

# Run with specific settings
uv run python manage.py runserver --settings=config.settings.local
```

### Testing

```bash
# Run tests
uv run pytest

# Run tests with coverage
uv run pytest --cov=siteapps --cov=config
```

### Pre-commit Hooks

This project uses pre-commit hooks for code quality:

```bash
# Install hooks
uv run pre-commit install

# Run hooks manually
uv run pre-commit run --all-files
```

## Project Structure

- `config/` - Django configuration
- `siteapps/` - Application modules
- `staticfiles/` - Static files

## Development

- Python 3.12+
- Django 5.2+
- PostgreSQL database

## Staging deployment

Deploy `staging.yaml` from the repository root, not the production `app.yaml`.
Collect static files first using build-only settings, then deploy without
promoting the new version:

```bash
DJANGO_SECRET_KEY=build-only-key \
CLOUD_SQL_DATABASE_URL_STAGING=postgres://build:build@localhost/build \
uv run python manage.py collectstatic --noinput --settings=config.settings.staging
gcloud app deploy staging.yaml --project=wildepod-339517 --no-promote
```

The staging runtime reads the existing web signing key and database password
from Secret Manager. The App Engine service account needs secret access.
Staging currently connects to the **live production database** and the
`prodtest-1211` staging API version; writes affect production. Do not remove
that API version while the web staging service uses it.

## Production deployment

The production `app.yaml` targets the Python 3.14 `wildebackyard-web` service
and the production Cloud SQL database. It reads the web signing key and database
password from Google Secret Manager. Collect static files with production's
manifest storage before deploying:

```bash
DJANGO_SECRET_KEY=build-only-key \
CLOUD_SQL_DATABASE_URL_STAGING=postgres://build:build@localhost/build \
DJANGO_SETTINGS_MODULE=config.settings.staging uv run python - <<'PY'
from django.conf import settings
settings.STORAGES["staticfiles"]["BACKEND"] = "whitenoise.storage.CompressedManifestStaticFilesStorage"
import django
django.setup()
from django.core.management import call_command
call_command("collectstatic", interactive=False)
PY
```

Deploy with `--no-promote`, verify the new version and its production API
connection, then shift traffic.

import importlib
import os
import sys
from unittest import TestCase
from unittest.mock import patch


class StagingDeploymentTests(TestCase):
    def test_app_engine_loads_secrets_and_trusts_its_version(self):
        environment = {
            "GAE_APPLICATION": "test-app",
            "GAE_VERSION": "test-version",
            "DJANGO_SECRET_KEY_SECRET_ID": "web-key",
            "CLOUD_SQL_CONNECTION_NAME": "test-project:region:instance",
            "CLOUD_SQL_DATABASE_NAME_STAGING": "staging-db",
            "CLOUD_SQL_DATABASE_USER_STAGING": "staging-user",
            "STAGING_DB_PASSWORD_SECRET_ID": "db-password",
        }
        with patch.dict(os.environ, environment, clear=True):
            with patch("config.staging_secrets.read_secret", side_effect=["signing-key", "database-password"]) as read:
                module = sys.modules.get("config.settings.staging")
                staging = importlib.reload(module) if module else importlib.import_module("config.settings.staging")

        self.assertEqual(staging.SECRET_KEY, "signing-key")
        self.assertEqual(staging.DATABASES["default"]["PASSWORD"], "database-password")
        self.assertEqual(staging.DATABASES["default"]["HOST"], "/cloudsql/test-project:region:instance")
        self.assertEqual([call.args[0] for call in read.call_args_list], ["web-key", "db-password"])
        self.assertIn(
            "https://test-version-dot-wildebackyard-web-staging-dot-wildepod-339517.wl.r.appspot.com",
            staging.CSRF_TRUSTED_ORIGINS,
        )

    def test_secret_access_failure_is_not_silenced(self):
        with patch.dict(os.environ, {"GCP_PROJECT_ID": "test-project"}, clear=True):
            with patch("config.staging_secrets.secretmanager.SecretManagerServiceClient") as client:
                client.return_value.access_secret_version.side_effect = PermissionError("access denied")
                from config.staging_secrets import read_secret

                with self.assertRaises(PermissionError):
                    read_secret("web-key")


class ProductionDeploymentTests(TestCase):
    def test_app_engine_loads_production_secrets_and_cloud_sql(self):
        environment = {
            "GAE_APPLICATION": "test-app",
            "GAE_VERSION": "test-version",
            "DJANGO_SECRET_KEY_SECRET_ID": "web-key",
            "DB_PASSWORD_SECRET_ID": "db-password",
            "CLOUD_SQL_CONNECTION_NAME": "test-project:region:instance",
            "DB_NAME": "production-db",
            "DB_USER": "production-user",
        }
        with patch.dict(os.environ, environment, clear=True):
            with patch("config.staging_secrets.read_secret", side_effect=["signing-key", "database-password"]) as read:
                module = sys.modules.get("config.settings.prod")
                production = importlib.reload(module) if module else importlib.import_module("config.settings.prod")

        self.assertEqual(production.SECRET_KEY, "signing-key")
        self.assertEqual(production.DATABASES["default"]["NAME"], "production-db")
        self.assertEqual(production.DATABASES["default"]["PASSWORD"], "database-password")
        self.assertEqual(production.DATABASES["default"]["HOST"], "/cloudsql/test-project:region:instance")
        self.assertEqual([call.args[0] for call in read.call_args_list], ["web-key", "db-password"])
        self.assertIn(
            "https://test-version-dot-wildebackyard-web-dot-wildepod-339517.wl.r.appspot.com",
            production.CSRF_TRUSTED_ORIGINS,
        )

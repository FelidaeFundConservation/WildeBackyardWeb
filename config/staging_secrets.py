import os

from google.cloud import secretmanager


def read_secret(secret_id):
    project = os.environ["GCP_PROJECT_ID"]
    name = f"projects/{project}/secrets/{secret_id}/versions/latest"
    client = secretmanager.SecretManagerServiceClient()
    value = client.access_secret_version(request={"name": name}).payload.data.decode("utf-8")
    if not value:
        raise ValueError(f"Secret {secret_id} is empty")
    return value

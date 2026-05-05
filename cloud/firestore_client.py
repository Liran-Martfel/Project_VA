import os
from functools import lru_cache

from google.cloud import firestore


@lru_cache(maxsize=1)
def get_firestore_client() -> firestore.Client:
    """
    On Cloud Run: uses the default service account automatically.
    Locally: set GOOGLE_APPLICATION_CREDENTIALS to a service account json path.
    """
    project = os.environ.get("GOOGLE_CLOUD_PROJECT") or os.environ.get("GCP_PROJECT")
    if project:
        return firestore.Client(project=project, database="lifeos")
    return firestore.Client(database="lifeos")


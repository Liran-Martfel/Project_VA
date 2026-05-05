import os
from google.cloud import firestore_admin_v1

def list_databases():
    project = "life-os-494317"
    client = firestore_admin_v1.FirestoreAdminClient()
    parent = f"projects/{project}"
    
    print(f"Listing databases for {parent}...")
    try:
        databases = client.list_databases(parent=parent)
        for db in databases:
            print(f"Database: {db.name}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "service_account.json"
    list_databases()

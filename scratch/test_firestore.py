import os
from google.cloud import firestore

def test_connection():
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "service_account.json"
    try:
        db = firestore.Client()
        print(f"Project: {db.project}")
        # Try to write
        db.collection("test").add({"msg": "hello"})
        print("Success: Wrote to (default) database.")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_connection()

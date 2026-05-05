import os
import datetime
from typing import Any, Optional

from cloud.firestore_client import get_firestore_client


def is_firestore_enabled() -> bool:
    return os.environ.get("LIFE_OS_STORAGE", "").lower().strip() in ("firestore", "cloud")


class FirestoreStorage:
    """
    Minimal storage layer for Cloud deployment.
    Collections:
      - tasks
      - habits
      - habit_logs
    """

    def __init__(self):
        self.db = get_firestore_client()

    # -----------------
    # Tasks
    # -----------------
    def add_task(self, title: str, category: str = "Inbox", status: str = "Pending", due_date: Optional[str] = None):
        now = datetime.datetime.utcnow().isoformat()
        doc = {
            "title": title,
            "category": category,
            "status": status,
            "due_date": due_date,
            "created_at": now,
        }
        self.db.collection("tasks").add(doc)

    def list_open_tasks(self) -> list[dict[str, Any]]:
        q = (
            self.db.collection("tasks")
            .where("status", "not-in", ["Done", "completed", "Completed"])
        )
        return [d.to_dict() | {"_id": d.id} for d in q.stream()]

    # -----------------
    # Habits
    # -----------------
    def list_habits(self) -> list[dict[str, Any]]:
        return [d.to_dict() | {"_id": d.id} for d in self.db.collection("habits").stream()]

    def list_habit_logs(self, habit_id: str) -> list[dict[str, Any]]:
        q = self.db.collection("habit_logs").where("habit_id", "==", habit_id).order_by("date", direction="DESCENDING")
        return [d.to_dict() for d in q.stream()]

    def add_habit_log(self, habit_id: str, date_iso: str):
        # idempotency: use deterministic doc id "habitId_YYYY-MM-DD"
        doc_id = f"{habit_id}_{date_iso}"
        self.db.collection("habit_logs").document(doc_id).set(
            {"habit_id": habit_id, "date": date_iso, "created_at": datetime.datetime.utcnow().isoformat()},
            merge=True,
        )

    # -----------------
    # Learning
    # -----------------
    def list_learning(self) -> list[dict[str, Any]]:
        return [d.to_dict() | {"_id": d.id} for d in self.db.collection("learning").stream()]

    def update_learning_progress(self, item_id: str, progress: int):
        self.db.collection("learning").document(item_id).update({
            "progress": progress,
            "last_updated": datetime.datetime.utcnow().isoformat()
        })

    # -----------------
    # Financials
    # -----------------
    def list_financial_goals(self) -> list[dict[str, Any]]:
        return [d.to_dict() | {"_id": d.id} for d in self.db.collection("financial_goals").stream()]

    def add_transaction(self, date: str, description: str, amount: float, tx_type: str, category: str = "Uncategorized"):
        import hashlib
        # Create a unique deterministic ID to prevent duplicates
        raw_id = f"{date}_{description}_{amount}_{tx_type}"
        uid = hashlib.md5(raw_id.encode()).hexdigest()
        
        doc = {
            "date": date,
            "description": description,
            "amount": amount,
            "type": tx_type,
            "category": category,
            "created_at": datetime.datetime.utcnow().isoformat()
        }
        self.db.collection("transactions").document(uid).set(doc)

    def list_transactions(self, start_date: str) -> list[dict[str, Any]]:
        q = self.db.collection("transactions").where("date", ">=", start_date)
        return [d.to_dict() | {"_id": d.id} for d in q.stream()]

    # -----------------
    # Reminders
    # -----------------
    def add_reminder(self, chat_id: int, text: str, remind_at: str):
        self.db.collection("reminders").add({
            "chat_id": chat_id,
            "text": text,
            "remind_at": remind_at,
            "status": "pending"
        })

    def list_pending_reminders(self) -> list[dict[str, Any]]:
        q = self.db.collection("reminders").where("status", "==", "pending")
        return [d.to_dict() | {"_id": d.id} for d in q.stream()]

    def mark_reminder_done(self, reminder_id: str):
        self.db.collection("reminders").document(reminder_id).update({"status": "done"})


import sqlite3
import datetime
from cloud.storage import FirestoreStorage

def migrate():
    print("Starting Migration: SQLite -> Firestore")
    fs = FirestoreStorage()
    conn = sqlite3.connect('life_os.db')
    cursor = conn.cursor()

    # 1. Migrate Tasks
    print("--- Migrating Tasks ---")
    cursor.execute("SELECT title, category, status, due_date, created_at FROM tasks")
    tasks = cursor.fetchall()
    for t in tasks:
        title, cat, status, due, created = t
        doc = {
            "title": title,
            "category": cat,
            "status": status,
            "due_date": due,
            "created_at": created
        }
        fs.db.collection("tasks").add(doc)
    print(f"Migrated {len(tasks)} tasks.")

    # 2. Migrate Habits
    print("--- Migrating Habits ---")
    cursor.execute("SELECT id, name FROM habits")
    habits = cursor.fetchall()
    for h in habits:
        h_id, name = h
        doc_ref = fs.db.collection("habits").document(str(h_id))
        doc_ref.set({"name": name, "created_at": datetime.datetime.utcnow().isoformat()})
    print(f"Migrated {len(habits)} habits.")

    # 3. Migrate Habit Logs
    print("--- Migrating Habit Logs ---")
    cursor.execute("SELECT habit_id, date FROM habit_logs")
    logs = cursor.fetchall()
    for l in logs:
        h_id, d_iso = l
        fs.add_habit_log(str(h_id), d_iso)
    print(f"Migrated {len(logs)} habit logs.")

    # 4. Migrate Learning
    print("--- Migrating Learning ---")
    cursor.execute("SELECT name, category, progress, status, last_updated FROM learning")
    learning = cursor.fetchall()
    for item in learning:
        name, cat, prog, status, updated = item
        doc = {
            "name": name,
            "category": cat,
            "progress": prog,
            "status": status,
            "last_updated": updated
        }
        fs.db.collection("learning").add(doc)
    print(f"Migrated {len(learning)} learning items.")

    # 5. Migrate Transactions
    print("--- Migrating Transactions ---")
    cursor.execute("SELECT date, description, amount, type, category FROM transactions")
    txs = cursor.fetchall()
    for tx in txs:
        d, desc, amt, t, cat = tx
        fs.add_transaction(d, desc, amt, t, cat)
    print(f"Migrated {len(txs)} transactions.")

    # 6. Migrate Financial Goals
    print("--- Migrating Financial Goals ---")
    cursor.execute("SELECT goal_name, target_amount, current_amount FROM financial_goals")
    goals = cursor.fetchall()
    for g in goals:
        name, target, current = g
        fs.db.collection("financial_goals").add({
            "goal_name": name,
            "target_amount": target,
            "current_amount": current
        })
    print(f"Migrated {len(goals)} financial goals.")

    conn.close()
    print("\nMigration Complete! Everything is now in Firestore.")

if __name__ == "__main__":
    migrate()

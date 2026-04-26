import sqlite3
import os

def init_db():
    db_path = 'life_os.db'
    
    # Remove existing DB if it exists to start fresh (Optional, but good for Step 2 setup)
    # if os.path.exists(db_path):
    #     os.remove(db_path)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    print("Initializing Database...")

    # 1. Tasks Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        description TEXT,
        category TEXT,
        priority TEXT CHECK(priority IN ('High', 'medium', 'Small')),
        status TEXT DEFAULT 'Pending',
        due_date DATE,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    # 2. Habits Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS habits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        frequency TEXT,
        streak INTEGER DEFAULT 0,
        last_completed DATE,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    # 3. Finances Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS finances (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date DATE NOT NULL,
        description TEXT,
        amount REAL NOT NULL,
        category TEXT,
        type TEXT CHECK(type IN ('Expense', 'Income', 'Saving', 'Investment')),
        account_source TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    # 4. Metadata Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS metadata (
        config_key TEXT PRIMARY KEY,
        config_value TEXT
    )
    ''')

    # Insert default settings into Metadata
    cursor.execute("INSERT OR IGNORE INTO metadata (config_key, config_value) VALUES (?, ?)", ('theme', 'Dark'))
    cursor.execute("INSERT OR IGNORE INTO metadata (config_key, config_value) VALUES (?, ?)", ('daily_quote', 'Start where you are. Use what you have. Do what you can.'))

    conn.commit()
    conn.close()
    print(f"Database 'life_os.db' initialized successfully in {os.getcwd()}")

if __name__ == "__main__":
    init_db()

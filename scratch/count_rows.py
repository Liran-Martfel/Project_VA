import sqlite3
conn = sqlite3.connect('life_os.db')
cursor = conn.cursor()
tables = ['tasks', 'habits', 'habit_logs', 'learning', 'transactions', 'financial_goals']
for t in tables:
    try:
        cursor.execute(f"SELECT COUNT(*) FROM {t}")
        print(f"{t}: {cursor.fetchone()[0]}")
    except:
        print(f"{t}: Table not found")
conn.close()

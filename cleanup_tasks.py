import sqlite3
conn = sqlite3.connect('life_os.db')
conn.execute("DELETE FROM tasks WHERE title LIKE 'Email:%'")
conn.commit()
conn.close()
print("Cleanup successful.")

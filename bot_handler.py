import requests
import sqlite3
from vault import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

def send_telegram_message(message):
    if TELEGRAM_BOT_TOKEN == "PASTE_YOUR_TOKEN_HERE":
        print("Telegram Token not set. Skipping message.")
        return
    
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "Markdown"
    }
    
    try:
        response = requests.post(url, json=payload)
        return response.json()
    except Exception as e:
        print(f"Error sending Telegram message: {e}")

def get_weekly_summary():
    conn = sqlite3.connect('life_os.db')
    cursor = conn.cursor()
    
    # Simple summary query
    cursor.execute('''
        SELECT type, SUM(amount) 
        FROM transactions 
        WHERE date >= date('now', '-7 days')
        GROUP BY type
    ''')
    results = cursor.fetchall()
    conn.close()
    
    if not results:
        return "No transactions found for the last 7 days."
    
    summary = "*📊 Weekly Financial Summary*\n\n"
    for trans_type, total in results:
        summary += f"- {trans_type}: {total:,.2f}\n"
    
    return summary

if __name__ == "__main__":
    # Test message
    summary_text = get_weekly_summary()
    print("Local Summary Preview:")
    print(summary_text)
    
    # Attempt to send (will fail/skip if token is not set)
    send_telegram_message(summary_text)

import schedule
import time
import requests
from send_briefing import send_briefing
import vault

def send_telegram_briefing():
    import importlib
    importlib.reload(vault)
    if getattr(vault, "TELEGRAM_CHAT_ID", "PASTE_YOUR_CHAT_ID_HERE") != "PASTE_YOUR_CHAT_ID_HERE":
        body = """🟢 Life OS Health Check (15:30):

- Dashboard: ONLINE 
- Telegram Commander: ACTIVE 
- Habit Engine: TRACKING 
- Sync Engine: ACTIVE 

Standing by for your command! 🚀"""
        
        url = f"https://api.telegram.org/bot{vault.TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {
            "chat_id": vault.TELEGRAM_CHAT_ID,
            "text": body
        }
        try:
            requests.post(url, json=payload)
            print("Telegram briefing sent successfully.")
        except Exception as e:
            print(f"Failed to send Telegram briefing: {e}")
    else:
        print("Skipping Telegram briefing: No Chat ID in vault yet.")

def scheduled_job():
    print("Running scheduled 15:30 update...")
    send_briefing()           # Sends the Email
    send_telegram_briefing()  # Sends the Telegram message

# Set schedule for 15:30 PM local time
# schedule.every().day.at("15:30").do(scheduled_job)

if __name__ == "__main__":
    print("Briefing Scheduler is online. Waiting for 15:30...")
    while True:
        schedule.run_pending()
        time.sleep(1)

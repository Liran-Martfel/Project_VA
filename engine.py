import schedule
import time
import datetime
from gmail_sync import sync_gmail_intel
from bridge_sync import sync_bridge_to_db

def sync_job():
    now = datetime.datetime.now().strftime("%H:%M:%S")
    print(f"[{now}] Running 30-second synchronization...")
    try:
        sync_gmail_intel()
        sync_bridge_to_db()
    except Exception as e:
        print(f"Sync Error: {e}")

# Schedule
schedule.every(30).seconds.do(sync_job)

if __name__ == "__main__":
    print("Life OS Engine started. Heartbeat active (30s).")
    # Run once at startup
    sync_job()
    
    while True:
        schedule.run_pending()
        time.sleep(1)

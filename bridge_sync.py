import gspread
from oauth2client.service_account import ServiceAccountCredentials
import sqlite3
import os

# --- CONFIGURATION ---
DB_PATH = 'life_os.db'
SHEET_NAME = 'Life OS Bridge'
CREDS_FILE = 'service_account.json'

def push_calendar_event(title, start_time, end_time):
    print(f"Pushing event to Calendar: {title}...")
    try:
        scope = ["https://spreadsheets.google.com/feeds", 'https://www.googleapis.com/auth/spreadsheets',
                 "https://www.googleapis.com/auth/drive.file", "https://www.googleapis.com/auth/drive"]
        creds = ServiceAccountCredentials.from_json_keyfile_name(CREDS_FILE, scope)
        client = gspread.authorize(creds)
        spreadsheet = client.open(SHEET_NAME)
        cal_sheet = spreadsheet.worksheet("CalendarSync")
        
        cal_sheet.append_row([title, start_time.strftime('%Y-%m-%d %H:%M:%S'), end_time.strftime('%Y-%m-%d %H:%M:%S')])
        print(f"Event '{title}' added to bridge. Run Apps Script to finalize.")
    except Exception as e:
        print(f"Error pushing to calendar: {e}")

def sync_bridge_to_db():
    print(f"Connecting to Google Sheet: {SHEET_NAME}...")
    
    try:
        # 1. Authenticate with the Robot
        scope = ["https://spreadsheets.google.com/feeds", 'https://www.googleapis.com/auth/spreadsheets',
                 "https://www.googleapis.com/auth/drive.file", "https://www.googleapis.com/auth/drive"]
        
        creds = ServiceAccountCredentials.from_json_keyfile_name(CREDS_FILE, scope)
        client = gspread.authorize(creds)
        
        # 2. Open the Sheet
        spreadsheet = client.open(SHEET_NAME)
        # Target the main bridge tab specifically
        try:
            sheet = spreadsheet.worksheet("Life OS Bridge")
        except:
            sheet = spreadsheet.sheet1 # Fallback
        
        # --- SYNC BACK (Push Done Tasks to Sheet) ---
        sync_back_sheet = spreadsheet.worksheet("SyncBack")
        
        # New: Target the Date Update sheet
        try:
            update_date_sheet = spreadsheet.worksheet("UpdateDate")
        except:
            # Create it if it doesn't exist? No, better to ask Liran to create it.
            # But let's assume it exists for now or we use sheet index
            update_date_sheet = None

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # 1. Sync Done Tasks
        cursor.execute("SELECT id, title FROM tasks WHERE category IN ('Google', 'Calendar') AND status = 'Done'")
        to_sync_back = cursor.fetchall()
        
        if to_sync_back:
            for t_id, t_title in to_sync_back:
                clean_title = t_title.split(": ")[-1]
                sync_back_sheet.append_row([clean_title, "DONE"]) # Added "DONE" status for Apps Script
                print(f"Synced back (Done): {clean_title}")
                cursor.execute("DELETE FROM tasks WHERE id = ?", (t_id,))
                conn.commit()

        # 1b. Sync NEW Tasks (from Bot/Manual)
        cursor.execute("SELECT id, title FROM tasks WHERE sync_flag = 'new'")
        to_push_new = cursor.fetchall()
        if to_push_new:
            for t_id, t_title in to_push_new:
                sync_back_sheet.append_row([t_title, "NEW"])
                print(f"Synced back (New): {t_title}")
                cursor.execute("UPDATE tasks SET sync_flag = 'none', category = 'Google' WHERE id = ?", (t_id,))
                conn.commit()

        # 2. Sync Date Updates
        cursor.execute("SELECT id, title, due_date FROM tasks WHERE sync_flag = 'date_updated'")
        to_update_date = cursor.fetchall()
        
        if to_update_date and update_date_sheet:
            for t_id, t_title, t_due in to_update_date:
                clean_title = t_title.split(": ")[-1]
                update_date_sheet.append_row([clean_title, t_due])
                print(f"Synced back (Date Update): {clean_title} -> {t_due}")
                cursor.execute("UPDATE tasks SET sync_flag = 'none' WHERE id = ?", (t_id,))
                conn.commit()

        # --- SYNC FORWARD (Ingest from Sheet) ---
        data = sheet.get_all_records()
        
        if not data:
            print("No data found in the sheet. Aborting to preserve local data.")
            conn.close()
            return

        # 1. WIPE PREVIOUS SYNCED DATA ONLY
        # Don't wipe 'Inbox' anymore, let it be manual/local storage
        cursor.execute("DELETE FROM tasks WHERE category IN ('Google', 'Calendar')")
        conn.commit()

        print(f"Ingesting {len(data)} items from the bridge...")

        for row in data:
            title = row.get('Title')
            due_date = row.get('Due Date')
            raw_status = row.get('Status')
            source = row.get('Source')
            
            if not title: continue
            
            # Smart status logic
            if raw_status == 'Calendar':
                status = 'Confirmed'
                category = 'Calendar'
            else:
                status = 'Done' if raw_status == 'completed' else 'Pending'
                category = 'Google'
            
            # Format title
            task_title = f"{source.split(':')[0]}: {title}"
            
            # Prevent duplicates
            cursor.execute("SELECT id FROM tasks WHERE title = ?", (task_title,))
            if not cursor.fetchone():
                try:
                    print(f"Adding: {source}") # Don't print full title to avoid encoding crash
                except: pass
                
                cursor.execute('''
                    INSERT INTO tasks (title, description, category, priority, status, due_date)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (task_title, f"Synced via Bridge from {source}", category, 'medium', status, due_date if due_date != "No Date" else None))
                conn.commit() # Commit each one to be safe
        
        conn.close()
        print("Bridge Sync Complete.")

    except Exception as e:
        print(f"Error syncing bridge: {e}")

if __name__ == "__main__":
    sync_bridge_to_db()

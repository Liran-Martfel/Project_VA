import imaplib
import email
from email.header import decode_header
import sqlite3
import re
from datetime import datetime, timedelta
from vault import GMAIL_EMAIL, GMAIL_APP_PASSWORD

# --- CONFIGURATION ---
DB_PATH = 'life_os.db'
IMAP_SERVER = "imap.gmail.com"

def decode_mime_words(s):
    if not s: return "(No Subject)"
    decoded_parts = decode_header(s)
    result = []
    for content, encoding in decoded_parts:
        if isinstance(content, bytes):
            enc = encoding if encoding else 'utf-8'
            try:
                result.append(content.decode(enc))
            except:
                try: result.append(content.decode('iso-8859-8'))
                except: result.append(content.decode('latin-1'))
        else:
            result.append(str(content))
    return "".join(result)

def scan_for_deadline(text):
    """Simple regex to find dates or keywords in text"""
    # Look for patterns like DD/MM, MM/DD, or 'tomorrow', 'next week'
    today = datetime.now()
    
    if any(word in text.lower() for word in ['deadline', 'due', 'urgent', 'by tomorrow']):
        return today + timedelta(days=1)
        
    # Regex for DD/MM or DD.MM
    date_match = re.search(r'(\d{1,2})[/\.](\d{1,2})', text)
    if date_match:
        day, month = map(int, date_match.groups())
        try:
            return datetime(today.year, month, day)
        except:
            return None
    return None

def sync_gmail_intel():
    print(f"Connecting to Gmail for {GMAIL_EMAIL}...")
    
    try:
        mail = imaplib.IMAP4_SSL(IMAP_SERVER)
        mail.login(GMAIL_EMAIL, GMAIL_APP_PASSWORD)
        
        conn = sqlite3.connect(DB_PATH, timeout=20)
        cursor = conn.cursor()

        # --- SYNC BACK (Mark Read in Gmail) ---
        cursor.execute("SELECT id, title FROM tasks WHERE category = 'Inbox' AND status = 'Done'")
        to_sync_back = cursor.fetchall()
        
        if to_sync_back:
            mail.select('"[Gmail]/Important"')
            for t_id, t_title in to_sync_back:
                # Remove "Email: " prefix to find subject
                subject_to_find = t_title.replace("Email: ", "")
                status, search_res = mail.search(None, f'SUBJECT "{subject_to_find}"')
                if search_res[0]:
                    for msg_id in search_res[0].split():
                        mail.store(msg_id, '+FLAGS', '\\Seen')
                    print(f"Synced back: Marked '{subject_to_find}' as Read.")
                # Permanently remove from DB now that it's synced
                cursor.execute("DELETE FROM tasks WHERE id = ?", (t_id,))
                conn.commit()

        # --- SYNC FORWARD (Fetch Unread) ---
        mail.select('"[Gmail]/Important"')
        status, messages = mail.search(None, 'UNSEEN')
        email_ids = messages[0].split()
        
        print(f"Found {len(email_ids)} unread important emails...")

        for e_id in email_ids:
            res, data = mail.fetch(e_id, '(RFC822.HEADER)')
            msg_raw = email.message_from_bytes(data[0][1])
            
            subject = decode_mime_words(msg_raw["Subject"])
            sender = msg_raw["From"]
            
            detected_deadline = scan_for_deadline(subject)
            priority = 'medium'
            due_date = (datetime.now() + timedelta(days=7)).strftime('%Y-%m-%d')
            
            if detected_deadline:
                due_date = detected_deadline.strftime('%Y-%m-%d')
                if detected_deadline <= (datetime.now() + timedelta(days=7)):
                    priority = 'High'
            
            task_title = f"Email: {subject}"
            task_desc = f"Source: Gmail (Unread Important) | From: {sender}"

            cursor.execute("SELECT id FROM tasks WHERE title = ?", (task_title,))
            if not cursor.fetchone():
                try:
                    print(f"Syncing Unread Important: {subject[:50]}...")
                except:
                    print("Syncing an unread important email...")
                
                cursor.execute('''
                    INSERT INTO tasks (title, description, category, priority, status, due_date)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (task_title, task_desc, 'Inbox', priority, 'Pending', due_date))
                conn.commit()

        conn.close()
        mail.logout()
        print("Gmail Intel Sync Complete.")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    sync_gmail_intel()

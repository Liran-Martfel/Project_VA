import imaplib
import email
from email.header import decode_header
import sqlite3
import re
from datetime import datetime, timedelta
from vault import GMAIL_EMAIL, GMAIL_APP_PASSWORD, GEMINI_API_KEY
import google.genai as genai

# --- CONFIGURATION ---
DB_PATH = 'life_os.db'
IMAP_SERVER = "imap.gmail.com"

# Hebrew keywords to match in subject lines
SUBJECT_KEYWORDS = ['חשבונית', 'חשבונית מס', 'הזמנה']

client = genai.Client(api_key=GEMINI_API_KEY)

def decode_mime_words(s):
    if not s: return "(No Subject)"
    decoded_parts = decode_header(s)
    result = []
    for content, encoding in decoded_parts:
        if isinstance(content, bytes):
            enc = encoding if encoding else 'utf-8'
            try: result.append(content.decode(enc))
            except:
                try: result.append(content.decode('iso-8859-8'))
                except: result.append(content.decode('latin-1'))
        else:
            result.append(str(content))
    return "".join(result)

def extract_body(msg_raw):
    body = ""
    if msg_raw.is_multipart():
        for part in msg_raw.walk():
            if part.get_content_type() == "text/plain":
                try:
                    body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                    break
                except:
                    pass
    else:
        try:
            body = msg_raw.get_payload(decode=True).decode('utf-8', errors='ignore')
        except:
            pass
    return body

def scan_for_deadline_ai(subject, body):
    prompt = f"""
    You are an AI assistant parsing an email.
    Subject: {subject}
    Body snippet: {body[:1000]}
    
    Does this email mention a specific due date, deadline, or timeframe for an action?
    If yes, output the date in YYYY-MM-DD format.
    If no, output strictly the word "NONE".
    Only output the date or "NONE", nothing else.
    Assume today is {datetime.now().strftime('%Y-%m-%d')}.
    """
    try:
        response = client.models.generate_content(model='gemini-2.5-flash', contents=prompt)
        text = response.text.strip()
        if "NONE" in text.upper():
            return None
        match = re.search(r'\d{4}-\d{2}-\d{2}', text)
        if match:
            dt = datetime.strptime(match.group(0), '%Y-%m-%d')
            return dt
    except Exception as e:
        print(f"Gemini extraction error: {e}")
    return None

def subject_has_keyword(subject):
    """Check if subject line contains any of the Hebrew keywords."""
    for kw in SUBJECT_KEYWORDS:
        if kw in subject:
            return True
    return False

def task_exists(title, cursor):
    cursor.execute("SELECT id FROM tasks WHERE title = ? AND status = 'Pending'", (title,))
    return cursor.fetchone() is not None

def get_unread_from_folder(mail, folder):
    """Select a folder and return list of unread message IDs."""
    res, _ = mail.select(f'"{folder}"')
    if res != 'OK':
        print(f"  Could not select folder: {folder}")
        return []
    status, msgs = mail.search(None, 'UNSEEN')
    if msgs[0]:
        return msgs[0].split()
    return []

def fetch_headers(mail, e_id):
    """Fetch only headers for an email ID."""
    res, data = mail.fetch(e_id, '(RFC822.HEADER)')
    if data and data[0]:
        msg_raw = email.message_from_bytes(data[0][1])
        subject = decode_mime_words(msg_raw.get("Subject", ""))
        sender = decode_mime_words(msg_raw.get("From", ""))
        return subject, sender
    return "(No Subject)", ""

def fetch_full(mail, e_id):
    """Fetch full email for body extraction."""
    res, data = mail.fetch(e_id, '(RFC822)')
    if data and data[0]:
        msg_raw = email.message_from_bytes(data[0][1])
        subject = decode_mime_words(msg_raw.get("Subject", ""))
        sender = decode_mime_words(msg_raw.get("From", ""))
        body = extract_body(msg_raw)
        return subject, sender, body
    return "(No Subject)", "", ""

def sync_gmail_intel():
    print(f"Connecting to Gmail for {GMAIL_EMAIL}...")
    
    try:
        mail = imaplib.IMAP4_SSL(IMAP_SERVER)
        mail.login(GMAIL_EMAIL, GMAIL_APP_PASSWORD)
        
        from cloud.storage import is_firestore_enabled, FirestoreStorage
        _fs = FirestoreStorage() if is_firestore_enabled() else None
        
        conn = sqlite3.connect(DB_PATH, timeout=20)
        cursor = conn.cursor()

        # --- SYNC BACK (Mark Read in Gmail when user marks email task as Done) ---
        cursor.execute("SELECT id, title FROM tasks WHERE category = 'Inbox' AND status = 'Done'")
        to_sync_back = cursor.fetchall()
        if to_sync_back:
            mail.select('"[Gmail]/All Mail"')
            for t_id, t_title in to_sync_back:
                cursor.execute("DELETE FROM tasks WHERE id = ?", (t_id,))
                conn.commit()
                print(f"Cleaned up done email task: {t_title}")

        tasks_to_add = []

        # --- STRATEGY 1: Unread emails from the "Work" label folder ---
        print("\nChecking 'Work' label...")
        work_ids = get_unread_from_folder(mail, "Work")
        if not work_ids:
            # Fallback: scan All Mail and filter by X-GM-LABELS
            mail.select('"[Gmail]/All Mail"')
            status, msgs = mail.search(None, 'UNSEEN')
            all_unseen = msgs[0].split() if msgs[0] else []
            work_ids = []
            for e_id in all_unseen[:50]:
                res, ldata = mail.fetch(e_id, '(X-GM-LABELS)')
                if ldata and ldata[0]:
                    label_str = ldata[0].decode('utf-8', errors='ignore')
                    if 'Work' in label_str:
                        work_ids.append(e_id)
        print(f"  Found {len(work_ids)} unread emails in Work label.")
        
        for e_id in work_ids[:10]:  # cap at 10
            subject, sender, body = fetch_full(mail, e_id)
            title = f"Email: {subject}"
            if task_exists(title, cursor):
                continue
            dt = scan_for_deadline_ai(subject, body)
            if dt:
                tasks_to_add.append({
                    "title": title,
                    "desc": f"Source: Gmail (Work Label) | From: {sender}",
                    "due_date": dt.strftime('%Y-%m-%d'),
                    "priority": "High" if dt <= (datetime.now() + timedelta(days=7)) else "medium"
                })
                print(f"  -> Work email with deadline found")

        # --- STRATEGY 2: Scan INBOX for Hebrew keyword subjects (local filter) ---
        print("\nChecking INBOX for Hebrew keyword subjects...")
        inbox_ids = get_unread_from_folder(mail, "INBOX")
        print(f"  Found {len(inbox_ids)} unread emails in INBOX total.")
        
        keyword_count = 0
        for e_id in inbox_ids:
            subject, sender = fetch_headers(mail, e_id)
            if subject_has_keyword(subject):
                keyword_count += 1
                title = f"Email: {subject}"
                if task_exists(title, cursor) or any(t['title'] == title for t in tasks_to_add):
                    continue
                tasks_to_add.append({
                    "title": title,
                    "desc": f"Source: Gmail (Hebrew Keyword) | From: {sender}",
                    "due_date": None,
                    "priority": "High"
                })
                print(f"  -> Keyword match found")
        
        print(f"  Found {keyword_count} emails with Hebrew keywords.")

        # --- WRITE TO DATABASE ---
        added = 0
        for task in tasks_to_add:
            if not task_exists(task["title"], cursor):
                cursor.execute('''
                    INSERT INTO tasks (title, description, category, priority, status, due_date)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (task["title"], task["desc"], 'Inbox', task["priority"], 'Pending', task["due_date"]))
                if _fs:
                    _fs.add_task(title=task["title"], category='Inbox', status='Pending', due_date=task["due_date"])
                added += 1
        
        conn.commit()
        conn.close()
        mail.logout()
        print(f"\nGmail Intel Sync Complete. Added {added} new email tasks.")

    except Exception as e:
        import traceback
        print(f"Error: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    sync_gmail_intel()

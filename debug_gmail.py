import imaplib
import email
from email.header import decode_header
from vault import GMAIL_EMAIL, GMAIL_APP_PASSWORD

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

mail = imaplib.IMAP4_SSL("imap.gmail.com")
mail.login(GMAIL_EMAIL, GMAIL_APP_PASSWORD)
print(f"Logged in as {GMAIL_EMAIL}")

# Test 1: select All Mail
res, data = mail.select('"[Gmail]/All Mail"')
print(f"\n[1] Select All Mail: {res}")

# Test 2: simple UNSEEN search (no charset)
status, msgs = mail.search(None, 'UNSEEN')
count = len(msgs[0].split()) if msgs[0] else 0
print(f"[2] Total UNSEEN emails: {count}")

# Test 3: X-GM-RAW keyword search for Hebrew subject words
keywords = ['חשבונית', 'הזמנה', 'חשבונית מס']
for kw in keywords:
    query = f'is:unread subject:{kw}'.encode('utf-8')
    try:
        status, msgs = mail.search('UTF-8', b'X-GM-RAW', query)
        n = len(msgs[0].split()) if msgs[0] else 0
        print(f"[3] X-GM-RAW for '{kw}': {status}, count={n}")
    except Exception as e:
        print(f"[3] X-GM-RAW for '{kw}' FAILED: {e}")

# Test 4: SUBJECT search directly (no X-GM-RAW)
for kw in keywords:
    try:
        kw_bytes = kw.encode('utf-8')
        status, msgs = mail.search('UTF-8', 'UNSEEN', 'SUBJECT', kw_bytes)
        n = len(msgs[0].split()) if msgs[0] else 0
        print(f"[4] SUBJECT search for '{kw}': {status}, count={n}")
    except Exception as e:
        print(f"[4] SUBJECT search for '{kw}' FAILED: {e}")

# Test 5: List all labels to find the 'work' label
res2, labels = mail.list()
print(f"\n[5] Your Gmail labels:")
for lbl in labels:
    print("  ", lbl.decode('utf-8', errors='ignore'))

mail.logout()
print("\nDone.")

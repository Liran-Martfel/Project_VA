import logging
import sqlite3
import json
import datetime
import os
import atexit
import re
from pathlib import Path
from google import genai
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters, CallbackQueryHandler
from telegram.error import Conflict
import vault
import smtplib
from email.mime.text import MIMEText
from cloud.storage import is_firestore_enabled, FirestoreStorage

# --- CONFIGURATION ---
DB_PATH = 'life_os.db'
client = genai.Client(api_key=vault.GEMINI_API_KEY)
LOCK_PATH = Path(".telegram_commander.lock")

_fs = FirestoreStorage() if is_firestore_enabled() else None

# --- GOOGLE TASK LISTS ---
TASK_LISTS = {
    "DCM": "MTc1NjkzMDQ0MTAxNjM1MDM2NzE6MDow",
    "לימודים": "S0RNVFJ1R1M3OGtqelNPNg",
    "חיים אישיים": "WEJNZmtyUVhoS2tYNGtYUQ",
    "כללי": "Um5YSUt4NnNuSlB1V3N3dQ",
    "לג'נה ולי": "YjRITjg4V3NwWkRMVW5kVg"
}

# --- LOGGING ---
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
# Force console logging
console = logging.StreamHandler()
console.setLevel(logging.INFO)
logging.getLogger('').addHandler(console)

# Reduce noisy HTTP logs (and avoid printing token-bearing URLs).
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("telegram").setLevel(logging.INFO)

def acquire_single_instance_lock():
    """
    Prevent multiple polling instances for the same bot token.
    Telegram enforces single long-poll consumer; duplicates cause 409 Conflict.
    """
    try:
        fd = os.open(str(LOCK_PATH), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(str(os.getpid()))
    except FileExistsError:
        # Stale lock recovery (e.g. previous crash). If PID inside isn't running, clear it.
        try:
            pid_txt = LOCK_PATH.read_text(encoding="utf-8").strip()
            pid = int(pid_txt) if pid_txt.isdigit() else None
        except Exception:
            pid = None

        def _pid_alive(p: int | None) -> bool:
            if not p: return False
            try:
                # Windows-specific check
                import ctypes
                PROCESS_QUERY_INFORMATION = 0x0400
                process_handle = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_INFORMATION, False, p)
                if process_handle == 0: return False
                ctypes.windll.kernel32.CloseHandle(process_handle)
                return True
            except Exception:
                try:
                    os.kill(p, 0)
                    return True
                except Exception:
                    return False

        if not _pid_alive(pid):
            logging.info("Detected stale lock file from a previous session. Recovering...")
            release_single_instance_lock()
            return acquire_single_instance_lock()

        raise RuntimeError(
            f"Another Telegram Commander instance appears to be running (pid={pid}). "
            "Stop all other 'telegram_commander.py' processes and try again."
        )

def release_single_instance_lock():
    try:
        if LOCK_PATH.exists():
            LOCK_PATH.unlink()
    except Exception:
        # Best-effort cleanup; don't crash on exit.
        pass

def send_simple_email(to_email, subject, body):
    msg = MIMEText(body)
    msg['Subject'] = subject
    msg['From'] = vault.GMAIL_EMAIL
    msg['To'] = to_email
    
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(vault.GMAIL_EMAIL, vault.GMAIL_APP_PASSWORD)
        server.send_message(msg)

atexit.register(release_single_instance_lock)

def get_db_context():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, name FROM habits")
    habits = cursor.fetchall()
    conn.close()
    return habits  # list of (id, name) tuples

async def send_reminder_callback(context: ContextTypes.DEFAULT_TYPE):
    job = context.job
    data = job.data
    chat_id = data['chat_id']
    text = data['text']
    remind_at = data['remind_at']
    
    await context.bot.send_message(chat_id=chat_id, text=f"⏰ תזכורת: {text}")
    
    # Mark as done in DB
    if _fs:
        # Find the specific reminder doc by chat_id/text/time (simplified)
        reminders = _fs.list_pending_reminders()
        for r in reminders:
            if r['chat_id'] == chat_id and r['text'] == text and r['remind_at'] == remind_at:
                _fs.mark_reminder_done(r['_id'])
                break
    else:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("UPDATE reminders SET status = 'done' WHERE chat_id = ? AND text = ? AND remind_at = ?", (chat_id, text, remind_at))
        conn.commit()
        conn.close()

async def load_persistent_reminders(application):
    logging.info("Loading persistent reminders from database...")
    now = datetime.datetime.now()
    
    reminders = []
    if _fs:
        reminders = _fs.list_pending_reminders()
    else:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT chat_id, text, remind_at FROM reminders WHERE status = 'pending'")
        rows = cursor.fetchall()
        for r in rows:
            reminders.append({"chat_id": r[0], "text": r[1], "remind_at": r[2]})
        conn.close()

    count = 0
    for r in reminders:
        try:
            run_at = datetime.datetime.fromisoformat(r['remind_at'])
            if run_at > now:
                delay = (run_at - now).total_seconds()
                application.job_queue.run_once(
                    callback=send_reminder_callback,
                    when=delay,
                    name=f"reminder_{r['chat_id']}_{int(run_at.timestamp())}",
                    data=r
                )
                count += 1
            else:
                # If time passed while bot was down, notify immediately or mark as missed
                application.job_queue.run_once(
                    callback=send_reminder_callback,
                    when=0,
                    data=r
                )
                count += 1
        except Exception as e:
            logging.error(f"Failed to reload reminder: {e}")
    
    logging.info(f"Successfully reloaded {count} reminders.")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    chat_id = update.message.chat_id
    logging.info(f"Received message from {chat_id}: {user_text}")


    # If chat id isn't configured, tell the user what to set (never auto-edit secrets files).
    if str(vault.TELEGRAM_CHAT_ID).strip() in ("", "PASTE_YOUR_CHAT_ID_HERE"):
        await update.message.reply_text(
            f"📌 מזהה הצ'אט שלך הוא: {chat_id}\n"
            "עדכן אותו ידנית ב-`vault.py` תחת TELEGRAM_CHAT_ID ואז נסה שוב."
        )
        return
    
    habits_raw = get_db_context()
    habits_str = ", ".join([h[1] for h in habits_raw]) if habits_raw else "No habits set yet"

    prompt = f"""
You are the Life OS AI Liaison. The user talks to you via Telegram in Hebrew or English.
User Message: "{user_text}"

Known Habits in database: {habits_str}

- If reporting a completed habit (e.g. "I worked out", "עשיתי מדיטציה"), set intent to "habit_update" and match the habit_name.
- If adding a new task (e.g. "buy milk"), set intent to "add_task" and provide task_title.
- If marking a task as DONE/COMPLETED (e.g. "done with buy milk", "סיימתי לקנות חלב"), set intent to "complete_task" and provide task_title (try to match existing tasks).
- If the user wants to change an existing task (e.g. "move buy milk to tomorrow", "change category of X to Work"), set intent to "modify_task" and provide task_title and new_due_date or new_category.
- If sending an email (e.g. "send email to boss@work.com subject Hello body I am late"), set intent to "send_email" and extract email_to, email_subject, email_body.
- If the user is explicitly asking for a reminder at a time/date, set intent to "reminder" and extract remind_text and remind_when.
- If the user asks what you can do, or general help, set intent to "chat" and provide a helpful list of skills in response_hebrew.
- Otherwise set intent to "chat".

Respond ONLY with valid JSON:
{{
    "intent": "habit_update" | "add_task" | "complete_task" | "modify_task" | "send_email" | "reminder" | "chat",
    "habit_name": "...",
    "task_title": "...",
    "new_due_date": "YYYY-MM-DD",
    "new_category": "...",
    "email_to": "...",
    "email_subject": "...",
    "email_body": "...",
    "remind_text": "...",
    "remind_when": "...",
    "response_hebrew": "Hebrew confirmation"
}}
"""

    try:
        response = client.models.generate_content(
            model='gemini-pro-latest',
            contents=prompt
        )
        res_text = response.text.strip()
        # Better JSON extraction
        json_match = re.search(r'\{.*\}', res_text, re.DOTALL)
        if json_match:
            res_text = json_match.group(0)
        
        data = json.loads(res_text)

        reply = data.get('response_hebrew', 'הבנתי!')
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        today = datetime.date.today().strftime('%Y-%m-%d')

        if data.get('intent') == 'habit_update':
            h_name = data.get('habit_name', '')
            # Find habit id by name (case-insensitive match)
            cursor.execute("SELECT id FROM habits WHERE LOWER(name) = LOWER(?)", (h_name,))
            h_row = cursor.fetchone()
            if h_row:
                h_id = h_row[0]
                if _fs:
                    _fs.add_habit_log(str(h_id), today)
                    reply = reply + f" הסטריק של {h_name} עודכן בענן! 🔥"
                else:
                    cursor.execute("SELECT id FROM habit_logs WHERE habit_id = ? AND date = ?", (h_id, today))
                    if not cursor.fetchone():
                        cursor.execute("INSERT INTO habit_logs (habit_id, date) VALUES (?, ?)", (h_id, today))
                        conn.commit()
                        reply = reply + f" הסטריק של {h_name} עודכן!"
                    else:
                        reply = f"כבר עדכנתי את {h_name} להיום!"
            else:
                reply = f"לא מצאתי הרגל בשם '{h_name}'. הרגלים הידועים לי: {habits_str}"

        elif data.get('intent') == 'add_task':
            t_title = data.get('task_title', 'New Task')
            # Save to context for callback
            context.user_data['pending_task'] = t_title
            
            keyboard = []
            for name, list_id in TASK_LISTS.items():
                keyboard.append([InlineKeyboardButton(name, callback_data=f"list|{list_id}|{name}")])
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text(f"לאיזו רשימה להוסיף את '{t_title}'?", reply_markup=reply_markup)
            return # Wait for callback

        elif data.get('intent') == 'complete_task':
            t_title = data.get('task_title', '')
            found = False
            full_title = ""
            
            if _fs:
                tasks = _fs.list_open_tasks()
                match = next((t for t in tasks if t_title.lower() in t.get('title', '').lower()), None)
                if match:
                    _fs.db.collection("tasks").document(match['_id']).update({"status": "Done"})
                    full_title = match.get('title')
                    found = True
            else:
                cursor.execute("SELECT id, title FROM tasks WHERE title LIKE ? AND status != 'Done'", (f"%{t_title}%",))
                t_row = cursor.fetchone()
                if t_row:
                    t_id, full_title = t_row
                    cursor.execute("UPDATE tasks SET status = 'Done' WHERE id = ?", (t_id,))
                    conn.commit()
                    found = True
            
            if found:
                # Immediate push to Google Tasks (Completion)
                try:
                    from google_tasks_sync import complete_google_task
                    google_success = complete_google_task(full_title)
                    if google_success:
                        reply = reply + f" סימנתי את המשימה '{full_title}' כבוצעה גם בגוגל! ✅"
                    else:
                        reply = reply + f" סימנתי את המשימה '{full_title}' בענן (סנכרון לגוגל נכשל)."
                except Exception as e:
                    logging.error(f"Google Task completion failed: {e}")
                    reply = reply + f" סימנתי את המשימה '{full_title}' בענן."
            else:
                reply = f"לא מצאתי משימה פתוחה שמתאימה ל-'{t_title}'. וודא שהשם נכון או בדוק בלוח הבקרה."

        elif data.get('intent') == 'modify_task':
            t_title = data.get('task_title', '')
            new_due = data.get('new_due_date')
            new_cat = data.get('new_category')
            found = False
            
            if _fs:
                tasks = _fs.list_open_tasks()
                match = next((t for t in tasks if t_title.lower() in t.get('title', '').lower()), None)
                if match:
                    updates = {}
                    if new_due: updates["due_date"] = new_due
                    if new_cat: updates["category"] = new_cat
                    if updates:
                        _fs.db.collection("tasks").document(match['_id']).update(updates)
                        reply = reply + f" עדכנתי את המשימה '{match.get('title')}'! ✍️"
                    else:
                        reply = "לא ציינת מה לשנות במשימה."
                    found = True
            else:
                cursor.execute("SELECT id, title FROM tasks WHERE title LIKE ? AND status != 'Done'", (f"%{t_title}%",))
                t_row = cursor.fetchone()
                if t_row:
                    t_id, full_title = t_row
                    updates = {}
                    if new_due: updates["due_date"] = new_due
                    if new_cat: updates["category"] = new_cat
                    if updates:
                        set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
                        cursor.execute(f"UPDATE tasks SET {set_clause}, sync_flag = 'date_updated' WHERE id = ?", list(updates.values()) + [t_id])
                        conn.commit()
                        reply = reply + f" עדכנתי את המשימה '{full_title}'! ✍️"
                    else:
                        reply = "לא ציינת מה לשנות במשימה."
                    found = True
            
            if not found:
                reply = f"לא מצאתי משימה בשם '{t_title}' לעדכון."

        elif data.get('intent') == 'send_email':
            e_to = data.get('email_to')
            e_sub = data.get('email_subject', 'Update from Life OS')
            e_body = data.get('email_body', '')
            if e_to and e_body:
                try:
                    send_simple_email(e_to, e_sub, e_body)
                    reply = reply + f" המייל נשלח בהצלחה ל-{e_to}!"
                except Exception as e:
                    reply = f"שגיאה בשליחת המייל: {str(e)}"
            else:
                reply = "חסרים פרטים לשליחת המייל (נמען או תוכן)."

        elif data.get('intent') == 'reminder':
            remind_text = (data.get('remind_text') or '').strip()
            remind_when = (data.get('remind_when') or '').strip()
            if not remind_text:
                reply = "מה להזכיר לך? כתוב למשל: תזכיר לי ב-18:30 לשלם שכירות."
            else:
                run_at = None
                m_full = re.match(r"^\s*(\d{4}-\d{2}-\d{2})\s+(\d{1,2}):(\d{2})\s*$", remind_when)
                m_time = re.match(r"^\s*(\d{1,2}):(\d{2})\s*$", remind_when)
                m_rel = re.search(r"(\d+)\s*(minute|minutes|min|hour|hours|hr|דקה|דקות|שעה|שעות)", remind_when.lower())
                
                now = datetime.datetime.now()
                try:
                    if m_full:
                        d = datetime.date.fromisoformat(m_full.group(1))
                        hh = int(m_full.group(2)); mm = int(m_full.group(3))
                        run_at = datetime.datetime(d.year, d.month, d.day, hh, mm)
                    elif m_time:
                        hh = int(m_time.group(1)); mm = int(m_time.group(2))
                        run_at = datetime.datetime(now.year, now.month, now.day, hh, mm)
                        if run_at <= now: run_at += datetime.timedelta(days=1)
                    elif m_rel:
                        val = int(m_rel.group(1))
                        unit = m_rel.group(2)
                        if any(x in unit for x in ['hour', 'שעה', 'שעות', 'hr']):
                            run_at = now + datetime.timedelta(hours=val)
                        else:
                            run_at = now + datetime.timedelta(minutes=val)
                    
                    if run_at:
                        delay_s = max(0, int((run_at - now).total_seconds()))
                        if _fs:
                            _fs.add_reminder(chat_id=chat_id, text=remind_text, remind_at=run_at.isoformat())
                        else:
                            cursor.execute("INSERT INTO reminders (chat_id, text, remind_at, status) VALUES (?, ?, ?, 'pending')",
                                           (chat_id, remind_text, run_at.isoformat()))
                            conn.commit()

                        context.job_queue.run_once(
                            callback=send_reminder_callback,
                            when=delay_s,
                            name=f"reminder_{chat_id}_{int(run_at.timestamp())}",
                            data={"text": remind_text, "chat_id": chat_id, "remind_at": run_at.isoformat()}
                        )
                        reply = reply + f" ⏰ קבעתי לך תזכורת: '{remind_text}' ל-{(run_at.strftime('%H:%M'))}."
                    else:
                        reply = "לא הצלחתי להבין מתי להזכיר לך. נסה 'בעוד 15 דקות' או שעה מדויקת."
                except Exception as e:
                    import traceback
                    logging.error(f"Reminder error: {e}")
                    logging.error(traceback.format_exc())
                    reply = f"שגיאה בקביעת התזכורת: {str(e)}. וודא שהזמן כתוב בפורמט ברור (למשל 'בעוד 5 דקות' או '20:00')."

        conn.close()
        await update.message.reply_text(reply)

    except json.JSONDecodeError:
        await update.message.reply_text("הבנתי, אבל לא הצלחתי לעבד את התשובה. נסה שוב!")
    except Exception as e:
        import traceback
        error_msg = f"Handler error: {type(e).__name__}: {str(e)}"
        logging.error(error_msg)
        logging.error(traceback.format_exc())
        await update.message.reply_text("שגיאה טכנית קטנה. נסה שוב בעוד רגע!")


async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    document = update.message.document
    if not document.file_name.lower().endswith('.pdf'):
        await update.message.reply_text("אנא שלח קובץ PDF של בנק לאומי.")
        return
        
    await update.message.reply_text("📥 קובץ התקבל. מפענח נתונים (Leumi Parser)...")
    
    try:
        file = await context.bot.get_file(document.file_id)
        import io
        # Download PDF into memory
        file_data = await file.download_as_bytearray()
        file_bytes = io.BytesIO(file_data)

        import pdfplumber
        import pandas as pd
        import sqlite3

        all_rows = []
        all_text = ""
        with pdfplumber.open(file_bytes) as pdf:
            for page in pdf.pages:
                tables = page.extract_tables({
                    "vertical_strategy": "text",
                    "horizontal_strategy": "text"
                })
                for table in tables or []:
                    cleaned_table = [[" ".join(str(cell).split()) if cell else "" for cell in row] for row in table]
                    all_rows.extend(cleaned_table)
                t = page.extract_text()
                if t:
                    all_text += t + "\n"

        if not all_rows:
            # Fallback debug: keep raw text for inspection.
            with open("pdf_debug.txt", "w", encoding="utf-8") as f:
                f.write(f"Raw Text Extraction:\n{all_text[:4000]}")
            await update.message.reply_text("❌ לא מצאתי טבלאות ב-PDF. שמרתי לוג ב-pdf_debug.txt.")
            return
            
        df = pd.DataFrame(all_rows)
        header_idx = None
        for idx, row in df.iterrows():
            row_str = " ".join([str(x) for x in row.values])
            if ('תאריך' in row_str or 'ךיראת' in row_str) and ('חובה' in row_str or 'הבוח' in row_str) and ('זכות' in row_str or 'תוכז' in row_str):
                header_idx = idx
                break
                
        if header_idx is None:
            with open("pdf_debug.txt", "w", encoding="utf-8") as f:
                f.write(f"Raw DataFrame:\n{df.head(20).to_string()}")
            await update.message.reply_text("❌ העמודות (תאריך, זכות, חובה) לא זוהו בטבלה. הטבלה הגולמית נשמרה ב-pdf_debug.txt לבדיקה.")
            return
            
        df.columns = df.iloc[header_idx]
        df = df.iloc[header_idx + 1:]
        
        conn = None
        cursor = None
        if not _fs:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
        
        inserted_count = 0
        
        for _, row in df.iterrows():
            try:
                cols = list(df.columns)
                date_col = next((c for c in cols if 'תאריך' in c), None)
                desc_col = next((c for c in cols if 'סוג' in c or 'פרטים' in c or 'תיאור' in c), None)
                inc_col = next((c for c in cols if 'זכות' in c), None)
                exp_col = next((c for c in cols if 'חובה' in c), None)
                
                if not (date_col and desc_col and inc_col and exp_col): continue
                
                date_str = str(row[date_col]).strip()
                if not date_str or len(date_str) < 6: continue
                
                parts = date_str.replace('.', '/').replace('-', '/').split('/')
                if len(parts) == 3:
                    day, month, year = parts
                    if len(year) == 2: year = "20" + year
                    d_formatted = f"{year}-{month.zfill(2)}-{day.zfill(2)}"
                else: continue
                
                desc = str(row[desc_col]).strip()
                inc_str = str(row[inc_col]).replace(',', '').strip()
                exp_str = str(row[exp_col]).replace(',', '').strip()
                
                amt = 0.0
                typ = ""
                
                if exp_str and exp_str != '0' and exp_str != '0.00':
                    amt = float(exp_str)
                    typ = 'Expense'
                elif inc_str and inc_str != '0' and inc_str != '0.00':
                    amt = float(inc_str)
                    typ = 'Income'
                    
                if amt > 0:
                    if _fs:
                        # Cloud save (FirestoreStorage handles duplicates/logic)
                        _fs.add_transaction(d_formatted, desc, amt, typ, "Uncategorized")
                        inserted_count += 1
                    else:
                        cursor.execute("SELECT id FROM transactions WHERE date=? AND description=? AND amount=? AND type=?", (d_formatted, desc, amt, typ))
                        if not cursor.fetchone():
                            cursor.execute("INSERT INTO transactions (date, description, amount, type, category) VALUES (?, ?, ?, ?, 'Uncategorized')", 
                                         (d_formatted, desc, amt, typ))
                            inserted_count += 1
            except Exception as e:
                continue
                
        if not _fs:
            conn.commit()
            conn.close()
        await update.message.reply_text(f"✅ הצלחה! סונכרנו {inserted_count} עסקאות חדשות למערכת הפיננסית (בענן)." if _fs else f"✅ הצלחה! סונכרנו {inserted_count} עסקאות חדשות למערכת הפיננסית.")
        
    except Exception as e:
        await update.message.reply_text(f"❌ שגיאה טכנית: {e}")

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    data = query.data.split("|")
    if data[0] == "list":
        list_id = data[1]
        list_name = data[2]
        t_title = context.user_data.get('pending_task', 'New Task')
        
        if _fs:
            _fs.add_task(title=t_title, category=list_name, status="Pending")
            try:
                from google_tasks_sync import add_task_to_google
                success = add_task_to_google(t_title, list_id=list_id)
                if success:
                    await query.edit_message_text(f"המשימה '{t_title}' נוספה לרשימת '{list_name}'! 🚀")
                else:
                    await query.edit_message_text(f"המשימה '{t_title}' נוספה לענן (סנכרון לגוגל נכשל).")
            except Exception as e:
                logging.error(f"Callback push failed: {e}")
                await query.edit_message_text(f"המשימה '{t_title}' נוספה לענן.")
        else:
            await query.edit_message_text(f"המשימה '{t_title}' נוספה (מצב לוקאלי).")

if __name__ == '__main__':
    try:
        acquire_single_instance_lock()
        application = ApplicationBuilder().token(vault.TELEGRAM_BOT_TOKEN).post_init(load_persistent_reminders).build()
        application.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message))
        application.add_handler(MessageHandler(filters.Document.PDF, handle_document))
        application.add_handler(CallbackQueryHandler(handle_callback))
        print("Telegram Commander standing by...")
        application.run_polling()
    except Conflict:
        logging.error(
            "Telegram polling conflict (409): another instance is already calling getUpdates. "
            "Stop the other instance and restart this one."
        )
        raise
    except Exception:
        release_single_instance_lock()
        raise

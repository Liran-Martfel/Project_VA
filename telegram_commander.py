import logging
import sqlite3
import json
import datetime
from google import genai
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters
import vault

# --- CONFIGURATION ---
DB_PATH = 'life_os.db'
client = genai.Client(api_key=vault.GEMINI_API_KEY)

# --- LOGGING ---
logging.basicConfig(
    format='%(asctime)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

def get_db_context():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, name FROM habits")
    habits = cursor.fetchall()
    conn.close()
    return habits  # list of (id, name) tuples

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    chat_id = update.message.chat_id

    # Automatically save Chat ID to vault if not set
    if vault.TELEGRAM_CHAT_ID == "PASTE_YOUR_CHAT_ID_HERE":
        with open("vault.py", "r", encoding="utf-8") as f:
            content = f.read()
        content = content.replace('"PASTE_YOUR_CHAT_ID_HERE"', f'"{chat_id}"')
        with open("vault.py", "w", encoding="utf-8") as f:
            f.write(content)
        importlib.reload(vault)
    
    habits_raw = get_db_context()
    habits_str = ", ".join([h[1] for h in habits_raw]) if habits_raw else "No habits set yet"

    prompt = f"""
You are the Life OS AI Liaison. The user talks to you via Telegram in Hebrew or English.
User Message: "{user_text}"

Known Habits in database: {habits_str}

Determine the user's intent:
- If reporting a completed habit (e.g. "I worked out", "עשיתי מדיטציה", "התאמנתי"), set intent to "habit_update" and match the habit_name to the closest name from the Known Habits list.
- If adding a new task or reminder (e.g. "buy milk", "תזכיר לי לקנות חלב"), set intent to "add_task" and provide a clean English task_title.
- Otherwise set intent to "chat".

Respond ONLY with valid JSON, no markdown, no extra text:
{{
    "intent": "habit_update",
    "habit_name": "exact name from Known Habits",
    "response_hebrew": "short Hebrew confirmation"
}}

OR:
{{
    "intent": "add_task",
    "task_title": "Clean English title",
    "response_hebrew": "short Hebrew confirmation"
}}

OR:
{{
    "intent": "chat",
    "response_hebrew": "short Hebrew reply"
}}
"""

    try:
        response = client.models.generate_content(
            model='models/gemini-2.5-flash',
            contents=prompt
        )
        res_text = response.text.strip().replace('```json', '').replace('```', '').strip()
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
            cursor.execute(
                "INSERT INTO tasks (title, category, status) VALUES (?, 'Inbox', 'Pending')",
                (t_title,)
            )
            conn.commit()
            reply = reply + f" המשימה '{t_title}' נוספה לאינבוקס!"

        conn.close()
        await update.message.reply_text(reply)

    except json.JSONDecodeError:
        await update.message.reply_text("הבנתי, אבל לא הצלחתי לעבד את התשובה. נסה שוב!")
    except Exception as e:
        logging.error(f"Handler error: {type(e).__name__}: {str(e)[:200]}")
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
        file_bytes = io.BytesIO()
        # use await file.download_to_memory for recent versions of python-telegram-bot
        # but to be safe with older v20 versions we can use bytearray
        file_data = await file.download_as_bytearray()
        file_bytes = io.BytesIO(file_data)
        
        import pdfplumber
        import pandas as pd
        import sqlite3
        
        with pdfplumber.open(file_bytes) as pdf:
            all_rows = []
            for page in pdf.pages:
                # Bank Leumi PDFs often lack visible grid lines.
                # We force pdfplumber to guess the table based on text alignment.
                tables = page.extract_tables({
                    "vertical_strategy": "text", 
                    "horizontal_strategy": "text"
                })
                for table in tables:
                    cleaned_table = [[" ".join(str(cell).split()) if cell else "" for cell in row] for row in table]
                    all_rows.extend(cleaned_table)
                    
        if not all_rows:
            # Fallback: try raw text parsing if table extraction completely fails
            all_text = ""
            for page in pdf.pages:
                t = page.extract_text()
                if t: all_text += t + "\n"
            
            with open("pdf_debug.txt", "w", encoding="utf-8") as f:
                f.write(f"Raw Text Extraction:\n{all_text[:2000]}")
            await update.message.reply_text("❌ לא מצאתי טבלאות. שמרתי לוג ב-pdf_debug.txt.")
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
                    cursor.execute("SELECT id FROM transactions WHERE date=? AND description=? AND amount=? AND type=?", (d_formatted, desc, amt, typ))
                    if not cursor.fetchone():
                        cursor.execute("INSERT INTO transactions (date, description, amount, type, category) VALUES (?, ?, ?, ?, 'Uncategorized')", 
                                     (d_formatted, desc, amt, typ))
                        inserted_count += 1
            except Exception as e:
                continue
                
        conn.commit()
        conn.close()
        await update.message.reply_text(f"✅ הצלחה! סונכרנו {inserted_count} עסקאות חדשות למערכת הפיננסית.")
        
    except Exception as e:
        await update.message.reply_text(f"❌ שגיאה טכנית: {e}")

if __name__ == '__main__':
    application = ApplicationBuilder().token(vault.TELEGRAM_BOT_TOKEN).build()
    application.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message))
    application.add_handler(MessageHandler(filters.Document.PDF, handle_document))
    print("Telegram Commander standing by...")
    application.run_polling()

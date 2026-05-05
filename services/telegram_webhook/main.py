import os
import logging
import json
import re
import datetime
from google import genai
from fastapi import FastAPI, Request, Response
from telegram import Update
from telegram.ext import Application, MessageHandler, ContextTypes, filters

from cloud.storage import FirestoreStorage


logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "")
STORAGE = os.environ.get("LIFE_OS_STORAGE", "firestore")

app = FastAPI()
tg_app: Application | None = None
store = FirestoreStorage()
gemini_client = genai.Client(api_key=GEMINI_KEY) if GEMINI_KEY else None


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    user_text = update.message.text.strip()
    chat_id = update.message.chat_id
    logging.info(f"Cloud Webhook: Received message from {chat_id}: {user_text}")

    if not gemini_client:
        await update.message.reply_text("❌ Gemini API Key is missing in Cloud Environment.")
        return

    # Fetch habits for context
    habits_raw = store.list_habits()
    habits_str = ", ".join([h.get('name', 'Unknown') for h in habits_raw]) if habits_raw else "No habits set yet"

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
        response = gemini_client.models.generate_content(
            model='gemini-pro-latest',
            contents=prompt
        )
        res_text = response.text.strip()
        json_match = re.search(r'\{.*\}', res_text, re.DOTALL)
        if json_match:
            res_text = json_match.group(0)
        
        data = json.loads(res_text)
        intent = data.get('intent')
        reply = data.get('response_hebrew', 'הבנתי!')
        today = datetime.date.today().strftime('%Y-%m-%d')

        if intent == 'habit_update':
            h_name = data.get('habit_name', '').lower()
            target_habit = next((h for h in habits_raw if h.get('name', '').lower() == h_name), None)
            if target_habit:
                store.add_habit_log(target_habit['_id'], today)
                reply += f" הסטריק של {target_habit['name']} עודכן בענן! 🔥"
            else:
                reply = f"לא מצאתי הרגל בשם '{h_name}'. הרגלים קיימים: {habits_str}"

        elif intent == 'add_task':
            t_title = data.get('task_title', 'New Task')
            store.add_task(title=t_title, category="Inbox", status="Pending")
            reply += f" המשימה '{t_title}' נוספה ל-Inbox בענן! 🚀"

        elif intent == 'complete_task':
            t_title = data.get('task_title', '')
            # Find open task by title
            tasks = store.list_open_tasks()
            match = next((t for t in tasks if t_title.lower() in t.get('title', '').lower()), None)
            if match:
                store.db.collection("tasks").document(match['_id']).update({"status": "Done"})
                reply += f" סימנתי את המשימה '{match.get('title')}' כבוצעה!"
            else:
                reply = f"לא מצאתי משימה פתוחה בשם '{t_title}'."

        elif intent == 'modify_task':
            t_title = data.get('task_title', '')
            new_due = data.get('new_due_date')
            new_cat = data.get('new_category')
            tasks = store.list_open_tasks()
            match = next((t for t in tasks if t_title.lower() in t.get('title', '').lower()), None)
            if match:
                updates = {}
                if new_due: updates["due_date"] = new_due
                if new_cat: updates["category"] = new_cat
                if updates:
                    store.db.collection("tasks").document(match['_id']).update(updates)
                    reply += f" עדכנתי את המשימה '{match.get('title')}'!"
                else:
                    reply = "לא ציינת מה לשנות במשימה."
            else:
                reply = f"לא מצאתי משימה בשם '{t_title}' לעדכון."

        elif intent == 'reminder':
            remind_text = data.get('remind_text')
            remind_when = data.get('remind_when')
            # For webhooks, we'll store it but actual execution depends on a separate worker
            # For now, we just save to Firestore
            store.add_reminder(chat_id=chat_id, text=remind_text, remind_at=remind_when or today)
            reply += f" ⏰ תזכורת נשמרה בענן עבור {remind_when}."

        await update.message.reply_text(reply)

    except Exception as e:
        logging.error(f"Error processing message: {e}")
        await update.message.reply_text("חלקי שגיאה בעיבוד ההודעה בענן. נסה שוב!")


@app.on_event("startup")
async def startup():
    global tg_app
    if not BOT_TOKEN:
        logging.error("Missing env var TELEGRAM_BOT_TOKEN")
        return

    tg_app = Application.builder().token(BOT_TOKEN).build()
    tg_app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message))
    await tg_app.initialize()


@app.post("/webhook")
async def webhook(req: Request):
    if tg_app is None:
        return Response(status_code=503, content="Bot not initialized")

    data = await req.json()
    update = Update.de_json(data, tg_app.bot)
    await tg_app.process_update(update)
    return {"ok": True}


@app.get("/health")
async def health():
    return {"ok": True}


# 📂 THE MASTER MANUAL: Life OS Dashboard
**Project Status**: Step 11 - Cloud Intelligence & Hybrid Mode | [▓▓▓▓▓▓▓▓▓▓] 95%
**Last Sync**: 2026-05-01 20:35
**System Protocol**: AI Managed (Direct Updates) | **Detail Level: ABSOLUTE**

---

## 🧾 LIVE LOGBOOK (AUTO-APPENDED)
*Rule: This section is append-only. We never delete entries — only add new ones every major milestone or ~20 minutes of work.*

### 🔷 2026-05-02 — ROADMAP & SYSTEM FIXES (CURRENT)
- **Milestone: Nika Engine & Dashboard Repair**
  - Upgraded Telegram Bot to use `gemini-2.5-flash` to resolve deprecated model API errors.
  - Fixed an `UnboundLocalError` in the Streamlit Financials component caused by shadowed pandas imports.
- **Milestone: Phase 1 Core System Fixes**
  - **Task 1: Google Tasks Sync:** Completely rewrote `sync_google_tasks` in `google_tasks_sync.py` to correctly map to local databases, ignore missing prefixes, and aggressively wipe Ghost Tasks.
  - **Task 2: Clean Slate Button:** Patched the SQLite date comparison string-matching bug in `app.py`. The Clean Slate feature now correctly sweeps strictly matching overdue IDs directly to 'Today'.
  - **Task 3: Gmail Intel Filtering:** Rewrote `gmail_sync.py` to target unread emails with the "work" label using `X-GM-RAW` queries and Gemini AI to extract strict due dates. It also natively pulls emails containing "חשבונית", "חשבונית מס", and "הזמנה" in the subject line. Added a dedicated "Sync Gmail" button to the UI.

### 🔷 2026-05-01 — THE GREAT CLOUD MIGRATION (COMPLETE)
- **Milestone: Cloud Intelligence Stabilization**
  - Ported Gemini 2.0 Flash intelligence to the Cloud Webhook service.
  - The bot now recognizes intents (tasks/habits) and writes directly to Firestore.

- **Milestone: Firestore Unified Storage Layer**
  - Expanded `cloud/storage.py` to support the full Life OS schema (Learning, Financials, Transactions).
  - Updated `app.py` components to work in "Hybrid Mode" (Auto-detects Firestore vs SQLite).

- **Milestone: Successful Data Migration**
  - Developed and executed `cloud/migrate_to_firestore.py`.
  - **Migrated**: 41 Tasks, 4 Habits, and 1 Financial Goal to the `lifeos` database in GCP.

- **Milestone: Communication Loop Closed**
  - Added `notify_telegram` to the Dashboard. Now, completing a task on the PC sends an instant confirmation to the phone via Telegram.

- **Milestone: AI Engine Stability & Quota Management (Completed)**
  - Migrated from Gemini 2.0-Flash to `gemini-flash-latest` (1.5) across the entire ecosystem (Bot + Cloud).
  - Resolved persistent 429 "Resource Exhausted" and 404 model errors.
  
- **Milestone: Nika (Liaison) Intelligence Upgrade (Completed)**
  - **Relative Time Support**: Nika now understands "remind me in 15 minutes" or "בעוד שעה".
  - **Modification Support**: Added natural language commands to move dates and categories.
  - **Help Skill**: Added discovery mode—ask Nika "מה את יכולה לעשות?".

- **Milestone: Google Tasks Integration (Completed)**
  - **Bidirectional Sync**: Nika now pushes tasks directly to the "Life OS" Google Tasks list.
  - **Dashboard Sync**: Added a "🔄 Sync Google Tasks" button to the Streamlit UI.
  - **Authentication**: Fully authenticated Google Tasks API via OAuth.

- **Milestone: Google Calendar Integration (Completed)**
  - **Sync Engine**: Created `google_calendar_sync.py` to fetch upcoming events and persist them to Firestore `calendar_events` collection.
  - **Dashboard Sync**: Added a "📅 Sync Calendar" button to the Streamlit UI under System Control.
  - **Visual Timeline**: The Calendar square now dynamically reads live events directly from Firestore instead of legacy SQLite.

- **Milestone: The Luxury Finish - Step 13 (Completed)**
  - Fully implemented the high-contrast "Cyberpunk/Minimalist" luxury aesthetics.
  - Added sophisticated micro-animations (slide-up fade-in, glowing hover transitions, interactive bento cards).
  - Enhanced glassmorphism effects and customized input/button styling for a premium, production-ready feel.

- **Milestone: Nika Hardening (Ongoing)**
  - Implemented Persistent Reminders (Cloud/Local).
  - Fixed Cloud PDF Ingestion and Transaction Deduplication.

---

### 🔷 2026-04-26 — GitHub + Telegram Commander Stabilization
- **Milestone: GitHub Repository Created**
  - Initialized git locally and pushed the project to GitHub.
  - **Repo**: `https://github.com/Liran-Martfel/Project_VA`
  - Added safety scaffolding:
    - `.gitignore` now blocks secrets and local data: `vault.py`, `life_os.db`, `credentials.json`, `service_account.json`, logs, caches.
    - Added `vault.example.py` (safe template) and `README.md` quick-start instructions.

- **Milestone: Telegram Commander — Root Cause Identified**
  - Reproduced Telegram error `409 Conflict`:
    - Cause: multiple bot instances were polling `getUpdates` at the same time (Telegram allows only one).
  - Stopped duplicate `telegram_commander.py` processes running in parallel.

- **Milestone: Telegram Commander — Hardening + New Capabilities (Work In Progress)**
  - Hardened startup:
    - Added a single-instance lock mechanism to prevent accidental double-runs.
    - Reduced noisy HTTP logs (to avoid printing token-bearing request URLs).
  - Safety fix:
    - Removed the behavior that auto-edited `vault.py` at runtime. If `TELEGRAM_CHAT_ID` is missing, the bot now replies with your chat id and asks you to set it manually.
  - Functional fixes in progress (based on Liran report):
    - **PDF ingestion via Telegram**: added better fallback text capture + debug logging to `pdf_debug.txt` (still needs full verification with a real Leumi PDF).
    - **“Remind me” requests**: added a new `reminder` intent that schedules an in-memory reminder via the bot job queue (needs verification; persistence across restarts still pending).

### 🔷 2026-04-26 — Architecture Decision: Make Life OS Online (Free) + 24/7 Telegram
- **Goal Clarified by Liran**:
  - Deploy the Life OS so it’s accessible online and the Telegram agent works **24/7 from phone** (even when the laptop is off).
  - Preferred hosting: **Google Cloud** (Liran already has a user/account).
- **Key Architectural Implication**:
  - To work when the PC is off, the bot + web + database must live in the cloud (or at least the bot + database).
  - The Telegram agent must write to the same cloud database that the website reads, so every command is instantly reflected in the UI and persisted.
- **Critical Constraint (to confirm in implementation phase)**:
  - “Completely free” on Google Cloud usually means **Free Tier / generous quota**, but GCP typically requires a **billing account** even for free-tier services.
  - We will design for **near-zero cost** with free-tier services and hard quotas/guards.

### 🔷 2026-04-26 — Cloud Readiness Milestone (GCP / Cloud Run / Firestore)
- **Objective**: Prepare the codebase so Telegram + Dashboard can share one cloud database and run 24/7 from phone.
- **Scaffolding Added (Repo-Level)**:
  - Added `requirements.txt` (base dependencies for dashboard + webhook bot + Firestore).
  - Added Cloud Run Dockerfiles:
    - `services/dashboard/Dockerfile` (Streamlit on port 8080)
    - `services/telegram_webhook/Dockerfile` (FastAPI + uvicorn webhook receiver)
- **Firestore Storage Layer (Initial)**:
  - Added `cloud/firestore_client.py` and `cloud/storage.py`
  - Initial implemented collections: `tasks`, `habits`, `habit_logs`
  - Goal: Telegram writes → Firestore → Dashboard reads (same source of truth)
- **Dashboard Cloud Mode (Partial)**:
  - Updated `app.py` with a Firestore-backed pathway for **creating tasks** + **listing open tasks** when `LIFE_OS_STORAGE=firestore`.
  - Note: other areas (financials/learning/habits UI) still use SQLite and will be migrated in later steps.
- **Telegram Cloud Bot (Webhook v1)**:
  - Added `services/telegram_webhook/main.py`:
    - Receives Telegram updates via `/webhook`
    - Saves incoming messages as Inbox tasks in Firestore (v1 minimal behavior)
  - Next: port full intent logic (habits, reminders, PDF ingestion) into the cloud webhook service.

---

## 🚀 THE ROADMAP: THE FINAL ASCENT
*The following steps represent the final path to a Production-Grade Life OS.*

### 🔷 2026-05-01 — Cloud Migration & Intelligence Stabilization (Phase A Start)
- **Status**: Commencing full cloud transition.
- **Goal**: Make Life OS accessible 24/7 via GCP while keeping everything within the **Free Tier**.
- **The Plan**:
    1. **Phase A: Intelligence Webhook**: Port Gemini 2.0 Flash logic to the cloud webhook.
    2. **Phase B: Unified Storage**: Expand Firestore to handle Habits, Learning, and Finances.
    3. **Phase C: Reporting Loop**: Implement Telegram notifications for Dashboard actions.
    4. **Phase D: Migration**: Port local SQLite data to Firestore.

---

## 🚀 THE ROADMAP: THE FINAL ASCENT
*The following steps represent the final path to a Production-Grade Life OS.*

### 🟦 STEP 11: CLOUD INTELLIGENCE (CURRENT MISSION)
- **Objective**: Full 24/7 autonomy via GCP.
- **Features**: Port Gemini AI to Cloud Webhook, Expand Firestore schema, and implement sync-back notifications.

### 🟦 STEP 12: DATA MIGRATION & HYBRID MODE
- **Objective**: Transfer local legacy data to the cloud and ensure PDF ingestion works in both environments.

### 🟦 STEP 13: THE LUXURY FINISH (UI/UX)
- **Objective**: Final aesthetic polish for a $10,000 app feel.
- **Features**: Custom typography, micro-animations, and glassmorphism shadows.

---

## 🏁 THE CHRONICLE: COMPLETED PHASES

### ✅ STEP 12: FINANCIAL INTELLIGENCE HUB
- **Objective**: Replace placeholders with real-time money tracking.
- **Database Brain**: Created `transactions` and `financial_goals` tables to permanently store financial data.
- **Dynamic Metrics**: The dashboard now calculates Monthly Income, Expenses, and Net Savings automatically.
- **Bank Leumi PDF Engine**: Replaced the standard CSV uploader with a highly specialized, privacy-first local PDF parser (`pdfplumber`).
    - It reads Bank Leumi statements locally (without sending data to the cloud).
    - It specifically targets and extracts data from the `תאריך`, `סוג תנועה`, `זכות`, and `חובה` columns.
- **Goal Tracking**: The "New Car" progress bar is now tied to live database fields (`current_amount` / `target_amount`).

### ✅ STEP 13: THE TELEGRAM COMMANDER
- **Objective**: Neural mobile control via AI-Bridge.
- **Neural Brain**: Integrated **Gemini 2.0 Flash Lite** to translate Hebrew/English and identify user intent.
- **Intent Logic**: 
    - Reporting Habits: AI maps spoken phrases (e.g. "התאמנתי") to specific database habit IDs.
    - Adding Tasks: AI translates Hebrew tasks and injects them into the "Inbox" category.
- **Real-Time Integration**: Bot updates the `habit_logs` and `tasks` tables instantly.

### ✅ STEP 11: THE HABIT ENGINE
- **Objective**: Turn daily discipline into visual data.
- **Habit Brain**: Created `habits` and `habit_logs` tables for persistent storage.
- **Streak Logic**: Implemented "Fire Streak" (🔥) calculation for consecutive days.
- **Visual Feedback**: Added a **7-Day Consistency Graph** using bar charts to track daily performance.

### ✅ STEP 10: THE LEARNING CENTER & NEXUS GRID
- **Objective**: Full lifecycle tracking of growth goals and a high-density task radar.
- **Feature 1: The Learning Brain**
    - **Logic**: Created a dedicated `learning` database table.
    - **UI**: Added a specialized square with **Progress Bars** and **Interactive Sliders**.
- **Feature 2: The Nexus Task Grid**
    - **Architecture**: Multi-column grid with **Smart Grouping** (Overdue, Today, This Week, Later, Timeless).
    - **Dual-Date View**: Every task now displays its **Opened Date** and **Deadline Date**.
- **Feature 3: Unified Visual Calendar**
    - **Logic**: month-grid "Heat Map" next to the Command Center showing tasks, emails, and events.

### ✅ STEP 9: RAPID SYNC & THREE-WAY BRIDGE
- **Objective**: achieve near real-time synchronization.
- **Rapid Sync Engine**: Upgraded `engine.py` to **30-second cycles**.
- **Two-Way Date Sync**: 
    - Implemented `sync_flag = 'date_updated'` logic in Python.
    - Created `UpdateDate` bridge tab and updated Apps Script to patch Google Tasks remotely.

### 📜 THE GOLDEN LAWS (REVISED)
1. **Privacy First**: All data stays on the local machine (`OneDrive\Desktop\project_VA`). No cloud-based storage or external tracking.
2. **Strict Approval Protocol**: No code is written and no phase is "completed" until Liran explicitly approves the current step. We move one step at a time.
3. **AI-Managed Documentation**: Claude and Gemini are responsible for maintaining this file. It must serve as a "Rebuild Blueprint."
4. **The Aesthetic Law**: Use rich aesthetics. High-end Glassmorphism. **Strictly Dark Mode** (Light Mode was rejected and removed in Step 4).
5. **The Bento Law**: The dashboard must use a "Bento Grid" layout of squares. No information density higher than "1 square" unless prioritized.

---

## 🛠 2. TECHNICAL ARCHITECTURE & STACK
- **Core**: Python 3.14
- **Database**: SQLite (Local file: `life_os.db`)
- **UI Framework**: Streamlit (Python-based)
- **Styling**: Custom CSS injection (Frosted glass effects, blur, semi-transparency).
- **Automation**: 
    - `schedule`: Used for daily background jobs.
    - `requests`: Used for the Telegram Bot notification system.
- **Integrations**: Google API Client (Tasks & Gmail).
- **Dependencies**: `streamlit`, `pandas`, `schedule`, `requests`, `google-auth-oauthlib`, `google-api-python-client`.

---

## 🚀 3. THE CHRONICLE: STEP-BY-STEP DEVELOPMENT

### 🟦 STEP 1: INITIALIZATION & STRATEGY
- **Date**: 2026-04-24
- **Objective**: Define the rules and setup the project folder.
- **Requests & Revisions**: Liran established the need for a "Project Master" document that acts as a full report of everything done.
- **Files Created**:
    - `project_vision`: The Master Project Charter.
    - `Project_updating.md`: This chronicle.

### 🟩 STEP 2: THE BRAIN (DATABASE ARCHITECTURE)
- **Objective**: Create the SQLite schema to store all data points.
- **Technical Logic**: Created `init_db.py` to handle the first-time setup.
- **Table 1: `tasks`**
    - Columns: `id`, `title`, `description`, `category`, `priority` (CHECK constraint: 'High', 'medium', 'Small'), `status` (Default: 'Pending'), `due_date`, `created_at`.
- **Table 2: `habits`**
    - Columns: `id`, `name`, `frequency`, `streak` (Default 0), `last_completed` (Date).
- **Table 3: `finances`**
    - Columns: `id`, `date`, `description`, `amount`, `category`, `type` (CHECK constraint: 'Expense', 'Income', 'Saving', 'Investment'), `account_source`.
- **Table 4: `metadata`**
    - Columns: `config_key` (Primary Key), `config_value` (Used for 'theme', 'daily_quote', 'financial_tips', 'dashboard_priority').
- **Table 5: `goals` (Added in Step 4 Revision)**
    - Columns: `id`, `name`, `target_amount`, `current_amount`.
- **Initialization**: Ran `python init_db.py` and verified tables via `sqlite3` CLI.

### 🟧 STEP 3: THE BACKGROUND ENGINE
- **Objective**: Automate the connection between bank files and the user's phone.
- **Component 1: `/imports` Folder**
    - A dedicated folder for dropping raw bank `.csv` files.
- **Component 2: `csv_parser.py` (The Ingestion Engine)**
    - **Logic**: Uses Python's `csv` module and `DictReader`. 
    - **Header Mapping**: Dynamically identifies 'Date', 'Description', and 'Amount' even if the names vary.
    - **Categorization Logic**: A hardcoded dictionary of keywords:
        - 'Aroma', 'McDonalds' -> **Food**
        - 'Rent' -> **Rent**
        - 'Binance', 'Stock' -> **Investing**
    - **Duplicate Prevention**: Moves files to `/imports/processed/` after reading.
- **Component 3: `bot_handler.py` (Telegram Hub)**
    - **Logic**: Queries `life_os.db` for transactions in the last 7 days.
    - **Formatting**: Uses Markdown to send a "Weekly Financial Summary" to Liran's Telegram.
- **Component 4: `engine.py` (The Scheduler)**
    - **Logic**: Uses the `schedule` library.
    - **Trigger**: Runs every morning at 09:00 AM.
- **Component 5: `vault.py` (Renamed from secrets.py)**
    - Stores `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `GMAIL_EMAIL`, and `GMAIL_APP_PASSWORD`.

### 🏗 STEP 4: UI/UX SHELL & FINANCIAL HUB
- **Liran's Custom Design Evolution**:
    - **Revision 1**: Liran rejected the initial "Market Trends" and "Light Mode" ideas.
    - **Revision 2**: Liran requested a "View from Above" landing page.
    - **Revision 3**: Liran requested the "Bento Grid" (Squares of information).
    - **Revision 4**: Liran requested "Dynamic Prioritization" (The ability to make one square bigger).
- **Technical Implementation (`app.py`)**:
    - **UI Style**: Custom CSS injected for **Glassmorphism**.
        - `backdrop-filter: blur(10px)` (The frosted glass effect).
        - `background: rgba(255, 255, 255, 0.05)` (The transparency).
    - **Layout Logic**: Uses `st.columns` with dynamic ratios (e.g., `[2, 1]`) based on the "Dashboard Priority" dropdown.
    - **Financial Hub Features**:
        - **MoM Comparison**: Calculates total expenses for the current month vs. the previous month.
        - **Goal Tracker**: Fetches the "New Car" goal from the `goals` table and calculates the % progress.
        - **Money Tips**: Displays 3 rotating tips stored in the `metadata` table.

### 🔌 STEP 5: GOOGLE INTEGRATION (PHASED APPROACH)
- **Objective**: Link the "Deadlines" square to real Google data.
- **Phase 1: Gmail Intelligence (COMPLETE)**:
    - **🔄 REVISION (The App Password Pivot)**:
        - To avoid Google Cloud credit card requirements, Liran switched to the **App Password Protocol**.
    - **🔄 REVISION (Intelligence Logic)**:
        - Liran requested scanning for **Important** mail, not just Starred.
        - **Priority Logic**: If an email contains a deadline date that is < 7 days away, it gets **High Priority**.
    - **Technical Implementation (`gmail_sync.py`)**:
        - **Library**: `imaplib` (Secure connection to `imap.gmail.com`).
        - **Scanning**: Target folder is `[Gmail]/Important`.
        - **Date Extraction**: Extracts the email's "Date" header to show when it was received.
        - **NLP/Regex**: Scans subject lines for keywords like 'deadline' or 'due'.
- **Phase 2: Tasks & Calendar (THE GOOGLE SHEET BRIDGE)**:
    - **🔄 REVISION (The Bridge Strategy)**:
        - To completely bypass browser login errors, Liran implemented a "Bridge" using **Google Sheets**.
        - **Bridge Logic**: A Google Apps Script in a sheet pulls Google Tasks AND Google Calendar data into rows. The Service Account (Robot) then reads the sheet locally.
    - **Technical Implementation**:
        - **Google Apps Script**: Fetches `Tasks.Tasks.list` and `CalendarApp.getEvents` and writes them to sheet rows.
        - **`bridge_sync.py`**: A Python script that uses `gspread` and the Service Account to ingest the sheet data into `life_os.db`.
    - **🏁 SUCCESS**: Successfully ingested the first 22 Google Tasks into the local dashboard on the first run.

### 🟦 STEP 6: DASHBOARD INTELLIGENCE & INTERACTION
- **Objective**: Transform the dashboard from a "View" into a "Control Center."
- **Feature 1: The Urgency Engine (Color Coding)**
    - **🔴 Red**: Automatically identifies and marks "Overdue" tasks (yesterday or earlier).
    - **🟡 Yellow**: Marks tasks due within the next 7 days.
    - **🟢 Green**: Marks future tasks (8+ days away).
- **Feature 2: Interactive Task Management**
    - **Interactive Buttons**: Added a "✅" button next to every task/email.
    - **Database Action**: Clicking the button triggers an immediate `DELETE` from the local database and a UI refresh.
- **Feature 3: Smart Category Filters**
    - Added a radio-button filter at the top of the Deadlines square.
    - Options: **All**, **Only Tasks** (Manual + Google), and **Only Emails** (Gmail Intelligence).
- **Feature 4: Local Quick-Add**
    - Added a "➕ Quick Add Task" expander for manual entry of local tasks with priority and date selection.

### 🟦 STEP 7: TWO-WAY SYNCHRONIZATION & DATE CONTROL
- **Objective**: Grant the user full control over their external cloud life from the local dashboard.
- **Feature 1: Inline Date Manipulation**
    - **Logic**: Added an `st.date_input` next to every task.
    - **Effect**: Changing the date on the dashboard instantly updates the `due_date` in the local `life_os.db`, which triggers a re-color of the urgency icon.
- **Feature 2: Gmail Sync-Back (Local ➔ Inbox)**
    - **Trigger**: Clicking ✅ on an email task.
    - **Logic**: The `gmail_sync.py` script identifies the task's subject, searches for the original email via IMAP, and marks it as `SEEN` (Read) in the real Gmail account.
- **Feature 3: Google Tasks Sync-Back (The Reverse Bridge)**
    - **Logic**:
        1. Clicking ✅ on a Google Task marks it as `status = 'Done'` locally.
        2. `bridge_sync.py` pushes the title to a new **`SyncBack`** tab in the Google Sheet.
        3. The **Google Apps Script** reads the `SyncBack` tab, uses the `Tasks API` to mark the real task as completed, and clears the bridge.

### ✅ STEP 10: THE LEARNING CENTER & NEXUS GRID
- **Objective**: Full lifecycle tracking of growth goals and a high-density task radar.
- **Learning Brain**: Database-tracked progress for courses and books with interactive sliders.
- **Nexus Task Grid**: Multi-column grid with smart grouping (Overdue, Today, Week, Later).
- **Multi-Calendar Support**: Integrated `CalendarApp.getAllCalendars()` for 60-day visibility.

### ✅ STEP 9: RAPID SYNC & THREE-WAY BRIDGE
- **Objective**: Achieve near real-time synchronization.
- **Rapid Sync**: Upgraded engine to 30-second cycles.
- **Three-Way Sync**: Full integration of Gmail (Read/Done), Tasks (Done/Sync), and Calendar (Push/Pull).

### 🟦 STEP 8: THE SECURITY GATE & ENTRY PORTAL
- **Objective**: Protect the Life OS with a private, high-end authentication layer.
- **Feature 1: The Login Layer**
    - **Logic**: Implemented a `st.session_state` authentication gate.
    - **UI**: A centered, glowing "Welcome to Life OS" portal.
- **Feature 2: Secure Passkey Management**
    - **Logic**: The passkey is externalized to `vault.py` (`DASHBOARD_PASSKEY`).
    - **Benefit**: Liran can change the password anytime without touching the app code.
- **Feature 3: The Aesthetic Signature**
    - **Final Choice**: Locked in the **Indigo/Blue Glassmorphism** (Mockup-Style) for its deep contrast and premium feel.
    - **Polish**: Removed all Streamlit default margins and headers for a "Full Screen Command" experience.

---

## 🖼 FINAL DESIGN REFERENCE
**File**: `life_os_bento_grid.png` (Copy located in project root).

![Bento Grid Mockup](./life_os_bento_grid.png)

---
*End of Document*
# Project_VA — Life OS (Local)

**Life OS** is a privacy-first, fully local dashboard that centralizes tasks, habits, learning, and financial tracking.

## Quick start

1. Create a secrets file:
   - Copy `vault.example.py` → `vault.py`
   - Fill in your local values (do not commit `vault.py`)
2. Initialize DB (first run only):
   - `python init_db.py`
3. Run the dashboard:
   - `streamlit run app.py`

## Cloud (Google Cloud Run) — Free-tier friendly
This repo now includes a path to run the **Dashboard** + **Telegram bot** online.

### Important notes
- Cloud Run / Firestore generally require a **billing account enabled**, but you can stay within **free tier quotas**.
- For cloud mode, we use Firestore as the shared database so Telegram actions show up instantly in the dashboard.

### Cloud services
- **Dashboard service**: Streamlit on Cloud Run (`services/dashboard/Dockerfile`)
- **Telegram service**: FastAPI webhook on Cloud Run (`services/telegram_webhook/Dockerfile`)
- **Database**: Firestore (one database per project gets free quota)

### Environment variables (Cloud Run)
Set these in each Cloud Run service:
- `LIFE_OS_STORAGE=firestore`
- `TELEGRAM_BOT_TOKEN=...` (telegram service only)
- `DASHBOARD_PASSKEY=...` (optional; current dashboard still reads from `vault.py` locally)

### Deploy (outline)
You’ll run these from a machine with `gcloud` installed:
- Build & deploy `services/dashboard`
- Build & deploy `services/telegram_webhook`
- Set Telegram webhook URL to `https://<telegram-service-url>/webhook`

## Important
- This repo intentionally ignores: `vault.py`, `life_os.db`, and Google credential JSON files.


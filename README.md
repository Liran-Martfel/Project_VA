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

## Important
- This repo intentionally ignores: `vault.py`, `life_os.db`, and Google credential JSON files.


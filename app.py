import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime, timedelta
import vault as secrets
import os
import requests

from cloud.storage import is_firestore_enabled, FirestoreStorage

# Access Secrets (Prefer Environment Variables for Cloud Run)
DASHBOARD_PASSKEY = os.environ.get("DASHBOARD_PASSKEY", str(secrets.DASHBOARD_PASSKEY))
BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", getattr(secrets, 'TELEGRAM_BOT_TOKEN', ""))
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", getattr(secrets, 'TELEGRAM_CHAT_ID', ""))

def notify_telegram(message: str):
    if not BOT_TOKEN or not CHAT_ID:
        return
    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": CHAT_ID, "text": message}, timeout=5)
    except Exception as e:
        print(f"Failed to send Telegram notification: {e}")

# --- PAGE CONFIG ---
st.set_page_config(page_title="Life OS Dashboard", layout="wide", initial_sidebar_state="collapsed")

# --- SESSION STATE ---
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False

# --- CSS INJECTION (RESTORING INDIGO MOCKUP) ---
def inject_custom_css():
    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600&display=swap');

        :root {
            --primary: #8b5cf6;
            --secondary: #3b82f6;
            --primary-glow: rgba(139, 92, 246, 0.4);
            --bg-dark: #09090b;
            --card-bg: rgba(24, 24, 27, 0.65);
            --card-border: rgba(255, 255, 255, 0.08);
            --text-main: #fafafa;
            --text-muted: #a1a1aa;
        }

        /* Global Reset */
        .stApp {
            background: radial-gradient(circle at top left, #171717, #09090b) !important;
            background-attachment: fixed !important;
            font-family: 'Outfit', sans-serif;
            color: var(--text-main);
            animation: fadeIn 0.8s ease-out;
        }
        
        @keyframes fadeIn {
            from { opacity: 0; }
            to { opacity: 1; }
        }

        header, footer, #MainMenu {visibility: hidden;}

        /* Modern Centering for Login */
        .login-wrapper {
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 70vh;
            width: 100%;
        }

        .login-card {
            background: var(--card-bg);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border: 1px solid var(--card-border);
            border-radius: 32px;
            padding: 50px;
            width: 450px;
            box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.7);
            text-align: center;
            animation: slideUp 0.6s cubic-bezier(0.16, 1, 0.3, 1);
        }
        
        @keyframes slideUp {
            from { transform: translateY(30px); opacity: 0; }
            to { transform: translateY(0); opacity: 1; }
        }

        /* Bento Grid Styling */
        .bento-card {
            background: var(--card-bg);
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            border: 1px solid var(--card-border);
            border-radius: 28px;
            padding: 28px;
            margin-bottom: 24px;
            box-shadow: 0 10px 30px -10px rgba(0,0,0,0.5);
            transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
            position: relative;
            overflow: hidden;
        }
        
        .bento-card::before {
            content: '';
            position: absolute;
            top: 0; left: -150%;
            width: 50%; height: 100%;
            background: linear-gradient(to right, transparent, rgba(255,255,255,0.04), transparent);
            transform: skewX(-20deg);
            transition: all 0.7s ease;
        }

        .bento-card:hover::before {
            left: 200%;
        }

        .bento-card:hover {
            border-color: rgba(139, 92, 246, 0.4);
            box-shadow: 0 15px 35px rgba(139, 92, 246, 0.15);
            transform: translateY(-6px);
        }

        h1, h2, h3 {
            color: var(--text-main) !important;
            font-weight: 600 !important;
            letter-spacing: -0.02em;
            margin-bottom: 1.2rem !important;
        }

        .stButton>button {
            width: 100%;
            background: linear-gradient(135deg, var(--primary) 0%, var(--secondary) 100%) !important;
            border: none !important;
            color: white !important;
            border-radius: 14px !important;
            padding: 14px !important;
            font-weight: 600 !important;
            letter-spacing: 0.5px;
            box-shadow: 0 4px 15px rgba(139, 92, 246, 0.3);
            transition: all 0.3s ease;
            position: relative;
            overflow: hidden;
        }
        
        .stButton>button:hover {
            box-shadow: 0 8px 25px var(--primary-glow);
            transform: translateY(-2px) scale(1.01);
        }
        
        .stButton>button:active {
            transform: translateY(1px);
        }

        input {
            border-radius: 14px !important;
            background: rgba(24, 24, 27, 0.8) !important;
            border: 1px solid var(--card-border) !important;
            color: white !important;
            transition: all 0.3s ease !important;
            padding: 12px 16px !important;
        }
        
        input:focus {
            border-color: var(--primary) !important;
            box-shadow: 0 0 0 2px rgba(139, 92, 246, 0.2) !important;
        }
        </style>
    """, unsafe_allow_html=True)

# --- LOGIN PAGE ---
def render_login_page():
    # Use a single markdown block for the wrapper to avoid Streamlit's auto-closing tags
    st.markdown('<div class="login-wrapper">', unsafe_allow_html=True)
    with st.container():
        st.markdown('<div class="login-card">', unsafe_allow_html=True)
        st.markdown('<h1>Life OS</h1>', unsafe_allow_html=True)
        st.markdown('<p style="color:#94a3b8; margin-bottom: 2rem;">Authorized Personnel Only</p>', unsafe_allow_html=True)
        
        password = st.text_input("Enter Passkey", type="password", key="pass_input", label_visibility="collapsed", placeholder="Enter Passkey...")
        if st.button("Unlock Dashboard", key="login_btn"):
            if password == DASHBOARD_PASSKEY:
                st.session_state.authenticated = True
                st.rerun()
            else:
                st.error("Access Denied.")
        
        st.markdown('</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

inject_custom_css()

if not st.session_state.authenticated:
    render_login_page()
    st.stop()

# --- DATABASE HELPERS ---
def get_db_connection():
    return sqlite3.connect('life_os.db')

def get_metadata(key):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT config_value FROM metadata WHERE config_key=?", (key,))
    res = cursor.fetchone()
    conn.close()
    return res[0] if res else None

_fs = FirestoreStorage() if is_firestore_enabled() else None

def add_task(title: str, due_date, category: str):
    if _fs:
        _fs.add_task(title=title, category=category, status="Pending", due_date=due_date.strftime('%Y-%m-%d') if due_date else None)
        return
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO tasks (title, due_date, category) VALUES (?, ?, ?)",
        (title, due_date.strftime('%Y-%m-%d') if due_date else None, category),
    )
    conn.commit()
    conn.close()

def fetch_open_tasks(view_filter: str) -> pd.DataFrame:
    if _fs:
        rows = _fs.list_open_tasks()
        if not rows:
            return pd.DataFrame(columns=["id", "title", "due_date", "created_at", "category"])
        df = pd.DataFrame(rows)
        df = df.rename(columns={"_id": "id"})
        # Normalize fields expected by UI
        for col in ["due_date", "created_at", "category", "title"]:
            if col not in df.columns:
                df[col] = None
        # Apply same filters used for SQLite
        if view_filter == "Only Tasks":
            df = df[~df["category"].isin(["Inbox", "Calendar"])]
        elif view_filter == "Only Emails":
            df = df[df["category"] == "Inbox"]
        elif view_filter == "Only Calendar":
            df = df[df["category"] == "Calendar"]
        return df[["id", "title", "due_date", "created_at", "category"]]

    conn = get_db_connection()
    where = "WHERE status NOT IN ('Done', 'completed', 'Completed')"
    if view_filter == "Only Tasks": where += " AND category NOT IN ('Inbox', 'Calendar')"
    elif view_filter == "Only Emails": where += " AND category = 'Inbox'"
    elif view_filter == "Only Calendar": where += " AND category = 'Calendar'"
    df = pd.read_sql_query(f"SELECT id, title, due_date, created_at, category FROM tasks {where}", conn)
    conn.close()
    return df

# --- COMPONENTS ---
def render_deadline_square():
    st.markdown('<div class="bento-card">', unsafe_allow_html=True)
    st.subheader("🏁 Command Center: Tasks & Emails")
    
    # --- FILTERS ---
    view_filter = st.radio("View", ["All", "Only Tasks", "Only Emails", "Only Calendar"], horizontal=True, label_visibility="collapsed")
    
    # --- QUICK ADD ---
    with st.expander("➕ New Task"):
        with st.form("new_task_form_grid", clear_on_submit=True):
            t = st.text_input("Task Title")
            d = st.date_input("Deadline", None)
            if st.form_submit_button("Launch"):
                if t:
                    add_task(t, d, "Personal")
                    st.rerun()

    # --- DATA FETCH ---
    df = fetch_open_tasks(view_filter)

    if not df.empty:
        today = datetime.now().date()
        today_ts = pd.Timestamp(today)  # needed for pandas datetime64 comparison
        overdue_df = df[pd.to_datetime(df['due_date'], errors='coerce') < today_ts]
        overdue_count = len(overdue_df)
        if overdue_count > 0:
            if st.button(f"🧹 Clean Slate: Move {overdue_count} Overdue to Today"):
                overdue_ids = overdue_df['id'].tolist()
                if _fs:
                    for t_id in overdue_ids:
                        _fs.db.collection("tasks").document(t_id).update({"due_date": today.strftime('%Y-%m-%d')})
                else:
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    # Securely format the IN clause
                    placeholders = ','.join(['?'] * len(overdue_ids))
                    params = [today.strftime('%Y-%m-%d')] + overdue_ids
                    cursor.execute(f"UPDATE tasks SET due_date = ?, sync_flag = 'date_updated' WHERE id IN ({placeholders})", params)
                    conn.commit()
                    conn.close()
                st.rerun()

    if df.empty:
        st.write("Radar is clear. 🕊️")
    else:
        today = datetime.now().date()
        today_ts = pd.Timestamp(today)  # for datetime64 comparison
        # Find next Sunday for the "This Week" boundary
        days_until_sunday = (6 - today.weekday()) % 7
        if days_until_sunday == 0: days_until_sunday = 7
        next_sunday_ts = pd.Timestamp(today + timedelta(days=days_until_sunday))
        
        # Keep as Timestamp for consistent comparisons — convert to .date() only for widgets
        df['due_date_ts'] = pd.to_datetime(df['due_date'], errors='coerce')
        df['created_at'] = pd.to_datetime(df['created_at'], errors='coerce').dt.date
        
        # --- HEADERS ---
        cols = st.columns([0.4, 0.15, 0.2, 0.25])
        cols[0].markdown("**Task / Subject**")
        cols[1].markdown("**Opened**")
        cols[2].markdown("**Adjust Deadline**")
        cols[3].markdown("**Actions**")
        st.write("---")

        # --- GROUPING LOGIC (all comparisons use Timestamp) ---
        groups = {
            "🚨 OVERDUE":   df[df['due_date_ts'] < today_ts],
            "📅 TODAY":     df[df['due_date_ts'] == today_ts],
            "🟡 THIS WEEK": df[(df['due_date_ts'] > today_ts) & (df['due_date_ts'] <= next_sunday_ts)],
            "🚀 LATER":     df[df['due_date_ts'] > next_sunday_ts],
            "⚪ NO DEADLINE": df[df['due_date_ts'].isna()]
        }

        for group_name, group_df in groups.items():
            if not group_df.empty:
                st.markdown(f"#### {group_name}")
                for _, row in group_df.iterrows():
                    dot = "🟢"
                    if group_name == "🚨 OVERDUE": dot = "🔴"
                    elif group_name == "📅 TODAY": dot = "🟡"
                    elif group_name == "🟡 THIS WEEK": dot = "🟡"
                    elif group_name == "⚪ NO DEADLINE": dot = "⚪"
                    
                    try:
                        opened_str = row['created_at'].strftime('%b %d') if pd.notna(row['created_at']) else "—"
                    except:
                        opened_str = "—"
                    
                    r_cols = st.columns([0.4, 0.15, 0.2, 0.25])
                    r_cols[0].write(f"{dot} {row['title'][:45]}")
                    r_cols[1].write(f"`{opened_str}`")
                    
                    # Column 3: Date picker — convert Timestamp → Python date for the widget
                    raw_ts = row['due_date_ts']
                    current_val = raw_ts.date() if pd.notna(raw_ts) else today
                        
                    new_due = r_cols[2].date_input("Adjust", value=current_val, key=f"adj_{row['id']}", label_visibility="collapsed")
                    
                    if new_due != current_val:
                        conn = get_db_connection(); cursor = conn.cursor()
                        cursor.execute("UPDATE tasks SET due_date = ?, sync_flag = 'date_updated' WHERE id = ?", (new_due.strftime('%Y-%m-%d'), row['id']))
                        conn.commit(); conn.close(); st.rerun()
                    
                    # Column 4: Actions
                    btn_cols = r_cols[3].columns(2)
                    if btn_cols[0].button("✅", key=f"done_{row['id']}"):
                        if _fs:
                            # Implementation for Firestore task completion
                            _fs.db.collection("tasks").document(row['id']).update({"status": "Done"})
                        else:
                            conn = get_db_connection(); cursor = conn.cursor()
                            cursor.execute("UPDATE tasks SET status = 'Done' WHERE id = ?", (row['id'],))
                            conn.commit(); conn.close()
                        
                        notify_telegram(f"✅ המשימה '{row['title']}' הושלמה בהצלחה!")
                        st.rerun()
                    
                    if btn_cols[1].button("📅", key=f"snz_{row['id']}"):
                        tomorrow = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
                        conn = get_db_connection(); cursor = conn.cursor()
                        cursor.execute("UPDATE tasks SET due_date = ? WHERE id = ?", (tomorrow, row['id']))
                        conn.commit(); conn.close(); st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)

def render_financial_square():
    st.markdown('<div class="bento-card">', unsafe_allow_html=True)
    st.subheader("💰 Financials")
    
    conn = get_db_connection()
    
    # 1. Calculate Monthly Metrics
    today = datetime.now()
    first_of_month = today.replace(day=1).strftime('%Y-%m-%d')
    
    if _fs:
        txs = _fs.list_transactions(start_date=first_of_month)
        df_tx = pd.DataFrame(txs) if txs else pd.DataFrame(columns=['amount', 'type'])
        goals = _fs.list_financial_goals()
        goal_df = pd.DataFrame(goals) if goals else pd.DataFrame(columns=['goal_name', 'target_amount', 'current_amount'])
    else:
        df_tx = pd.read_sql_query(f"SELECT amount, type FROM transactions WHERE date >= '{first_of_month}'", conn)
        goal_df = pd.read_sql_query("SELECT id, goal_name, target_amount, current_amount FROM financial_goals LIMIT 1", conn)

    expenses = df_tx[df_tx['type'] == 'Expense']['amount'].sum() if not df_tx.empty else 0
    income = df_tx[df_tx['type'] == 'Income']['amount'].sum() if not df_tx.empty else 0
    net_savings = income - expenses

    col1, col2, col3 = st.columns(3)
    with col1: st.metric("Monthly Income", f"₪{income:,.2f}")
    with col2: st.metric("Monthly Expenses", f"₪{expenses:,.2f}")
    with col3: st.metric("Net Savings", f"₪{net_savings:,.2f}")

    st.write("---")
    
    # 2. Financial Goal
    if not goal_df.empty:
        g_name = goal_df.iloc[0].get('goal_name', 'Saving Goal')
        t_amt = goal_df.iloc[0].get('target_amount', 0)
        c_amt = goal_df.iloc[0].get('current_amount', 0)
        pct = min(c_amt / t_amt, 1.0) if t_amt > 0 else 0
        
        c1, c2 = st.columns([0.8, 0.2])
        c1.write(f"**Goal: {g_name}**")
        c2.write(f"₪{c_amt:,.0f} / ₪{t_amt:,.0f}")
        st.progress(pct)
    
    st.write("---")
    
    # 3. Quick Actions (Upload & Manual)
    with st.expander("➕ Manage Transactions"):
        tab1, tab2 = st.tabs(["Upload CSV", "Manual Add"])
        
        with tab1:
            st.caption("🔒 Privacy-First PDF Ingestion Engine: **Bank Leumi**")
            uploaded_file = st.file_uploader("Upload Leumi PDF Statement", type=["pdf"], label_visibility="collapsed")
            if uploaded_file is not None:
                if st.button("Extract & Sync Data"):
                    try:
                        import pdfplumber
                        import io
                        
                        # Open the uploaded PDF directly from memory
                        with pdfplumber.open(uploaded_file) as pdf:
                            all_rows = []
                            for page in pdf.pages:
                                tables = page.extract_tables({
                                    "vertical_strategy": "text", 
                                    "horizontal_strategy": "text"
                                })
                                for table in tables:
                                    # Clean up None values and newlines
                                    cleaned_table = [[" ".join(str(cell).split()) if cell else "" for cell in row] for row in table]
                                    all_rows.extend(cleaned_table)
                                    
                        if not all_rows:
                            st.error("No tables found in this PDF.")
                        else:
                            df = pd.DataFrame(all_rows)
                            
                            # Find the header row by looking for Leumi keywords
                            header_idx = None
                            for idx, row in df.iterrows():
                                row_str = " ".join([str(x) for x in row.values])
                                if 'תאריך' in row_str and 'חובה' in row_str and 'זכות' in row_str:
                                    header_idx = idx
                                    break
                                    
                            if header_idx is None:
                                st.error("Could not find the standard Leumi table headers (תאריך, זכות, חובה) in this document.")
                            else:
                                # Set headers
                                df.columns = df.iloc[header_idx]
                                df = df.iloc[header_idx + 1:]
                                
                                cursor = conn.cursor()
                                inserted_count = 0
                                
                                for _, row in df.iterrows():
                                    try:
                                        # Get exact cells using Leumi's column names
                                        # Use fallback indices just in case the column names have extra spaces
                                        cols = list(df.columns)
                                        date_col = next((c for c in cols if 'תאריך' in c), None)
                                        desc_col = next((c for c in cols if 'סוג' in c or 'פרטים' in c or 'תיאור' in c), None)
                                        inc_col = next((c for c in cols if 'זכות' in c), None)
                                        exp_col = next((c for c in cols if 'חובה' in c), None)
                                        
                                        if not (date_col and desc_col and inc_col and exp_col):
                                            continue
                                            
                                        date_str = str(row[date_col]).strip()
                                        if not date_str or len(date_str) < 6:
                                            continue # skip empty/invalid rows
                                            
                                        # Convert DD/MM/YY or DD/MM/YYYY to YYYY-MM-DD
                                        parts = date_str.replace('.', '/').replace('-', '/').split('/')
                                        if len(parts) == 3:
                                            day, month, year = parts
                                            if len(year) == 2: year = "20" + year
                                            d_formatted = f"{year}-{month.zfill(2)}-{day.zfill(2)}"
                                        else:
                                            continue
                                            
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
                                            # Avoid duplicates
                                            cursor.execute("SELECT id FROM transactions WHERE date=? AND description=? AND amount=? AND type=?", (d_formatted, desc, amt, typ))
                                            if not cursor.fetchone():
                                                cursor.execute("INSERT INTO transactions (date, description, amount, type, category) VALUES (?, ?, ?, ?, 'Uncategorized')", 
                                                             (d_formatted, desc, amt, typ))
                                                inserted_count += 1
                                                
                                    except Exception as e:
                                        # Skip rows that fail to parse
                                        continue
                                        
                                conn.commit()
                                st.success(f"Successfully extracted and synced {inserted_count} new transactions!")
                                st.rerun()
                                
                    except Exception as e:
                        st.error(f"Error reading PDF: {e}")
        
        with tab2:
            with st.form("manual_tx_form"):
                tx_date = st.date_input("Date")
                tx_desc = st.text_input("Description")
                tx_amt = st.number_input("Amount (₪)", min_value=0.0)
                tx_type = st.selectbox("Type", ["Expense", "Income"])
                if st.form_submit_button("Add Transaction"):
                    if tx_desc and tx_amt > 0:
                        cursor = conn.cursor()
                        cursor.execute("INSERT INTO transactions (date, description, amount, type, category) VALUES (?, ?, ?, ?, 'Uncategorized')", 
                                     (tx_date.strftime('%Y-%m-%d'), tx_desc, tx_amt, tx_type))
                        conn.commit()
                        st.rerun()
                        
    conn.close()
    st.markdown('</div>', unsafe_allow_html=True)

def render_learning_square():
    st.markdown('<div class="bento-card">', unsafe_allow_html=True)
    st.subheader("📚 Learning Center")
    
    # --- QUICK ADD ---
    with st.expander("➕ Add Course/Book"):
        with st.form("add_learning_form", clear_on_submit=True):
            name = st.text_input("Title")
            cat = st.selectbox("Type", ["Course", "Book", "Skill"])
            if st.form_submit_button("Add to Tracker"):
                if name:
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute("INSERT INTO learning (name, category) VALUES (?, ?)", (name, cat))
                    conn.commit()
                    conn.close()
                    st.rerun()

    # --- LIST ---
    if _fs:
        learn_items = _fs.list_learning()
        df = pd.DataFrame(learn_items) if learn_items else pd.DataFrame()
        if not df.empty:
            df = df.rename(columns={"_id": "id"})
            # Firestore uses ISO strings, SQLite uses timestamps. We'll sort if possible.
            if 'last_updated' in df.columns:
                df = df.sort_values(by='last_updated', ascending=False)
    else:
        conn = get_db_connection()
        df = pd.read_sql_query("SELECT * FROM learning WHERE status = 'Active' ORDER BY last_updated DESC", conn)
        conn.close()
    
    if df.empty:
        st.write("What are we learning today? Add something above! 🚀")
    else:
        for index, row in df.iterrows():
            st.write(f"**{row['name']}** ({row['category']})")
            # Progress Bar
            st.progress(row['progress'] / 100)
            
            # Interactive Slider to update
            new_prog = st.slider("Update Progress", 0, 100, int(row['progress']), key=f"prog_{row['id']}", label_visibility="collapsed")
            if new_prog != row['progress']:
                if _fs:
                    _fs.update_learning_progress(row['id'], new_prog)
                else:
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute("UPDATE learning SET progress = ?, last_updated = CURRENT_TIMESTAMP WHERE id = ?", (new_prog, row['id']))
                    conn.commit()
                    conn.close()
                st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

def render_habit_square():
    st.markdown('<div class="bento-card">', unsafe_allow_html=True)
    st.subheader("⚡ Habit Engine")
    
    conn = get_db_connection() if not _fs else None
    
    # --- ADD HABIT ---
    with st.expander("➕ New Habit"):
        with st.form("new_habit_form", clear_on_submit=True):
            h_name = st.text_input("Habit Name")
            if st.form_submit_button("Start Streak"):
                if h_name:
                    if _fs:
                        _fs.db.collection("habits").add({"name": h_name, "created_at": datetime.now().isoformat()})
                    else:
                        cursor = conn.cursor()
                        cursor.execute("INSERT INTO habits (name) VALUES (?)", (h_name,))
                        conn.commit()
                    st.rerun()

    # --- FETCH HABITS ---
    if _fs:
        habits_list = _fs.list_habits()
        habits = pd.DataFrame(habits_list) if habits_list else pd.DataFrame()
        if not habits.empty: habits = habits.rename(columns={"_id": "id"})
    else:
        habits = pd.read_sql_query("SELECT id, name FROM habits", conn)
    
    today = datetime.now().date()
    
    if habits.empty:
        st.write("No habits set yet. Start your first streak! 🔥")
    else:
        for index, row in habits.iterrows():
            h_id, h_name = row['id'], row['name']
            
            # Check if done today
            if _fs:
                doc_id = f"{h_id}_{today.strftime('%Y-%m-%d')}"
                done_today_doc = _fs.db.collection("habit_logs").document(doc_id).get()
                is_done_val = done_today_doc.exists
            else:
                done_today = pd.read_sql_query(f"SELECT id FROM habit_logs WHERE habit_id = {h_id} AND date = '{today}'", conn)
                is_done_val = not done_today.empty
            
            # --- Streak Calculation ---
            streak = 0
            if _fs:
                logs = _fs.list_habit_logs(h_id)
                if logs:
                    log_dates = set(l['date'] for l in logs)
                    check_date = today
                    today_str = today.strftime('%Y-%m-%d')
                    if today_str not in log_dates: check_date = today - timedelta(days=1)
                    while check_date.strftime('%Y-%m-%d') in log_dates:
                        streak += 1
                        check_date -= timedelta(days=1)
            else:
                logs = pd.read_sql_query(f"SELECT date FROM habit_logs WHERE habit_id = {h_id} ORDER BY date DESC", conn)
                if not logs.empty:
                    check_date = today
                    log_dates = set(pd.to_datetime(logs['date']).dt.date)
                    if today not in log_dates: check_date = today - timedelta(days=1)
                    while check_date in log_dates:
                        streak += 1
                        check_date -= timedelta(days=1)

            cols = st.columns([0.1, 0.7, 0.2])
            is_done = cols[0].checkbox("", value=is_done_val, key=f"hab_{h_id}")
            
            if is_done and not is_done_val:
                if _fs: _fs.add_habit_log(h_id, today.strftime('%Y-%m-%d'))
                else: 
                    cursor = conn.cursor()
                    cursor.execute("INSERT INTO habit_logs (habit_id, date) VALUES (?, ?)", (h_id, today))
                    conn.commit()
                st.rerun()
            elif not is_done and is_done_val:
                if _fs: _fs.db.collection("habit_logs").document(f"{h_id}_{today.strftime('%Y-%m-%d')}").delete()
                else:
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM habit_logs WHERE habit_id = ? AND date = ?", (h_id, today))
                    conn.commit()
                st.rerun()
            
            cols[1].write(f"**{h_name}**")
            cols[2].write(f"{streak} 🔥" if streak > 0 else "0 ❄️")
    
    # --- HABIT PROGRESS GRAPH (RESTORED FOR CLOUD) ---
    st.write("---")
    st.caption("7-Day Consistency")
    history_days = [(today - timedelta(days=i)) for i in range(6, -1, -1)]
    history_counts = []
    
    if _fs:
        for d in history_days:
            d_str = d.strftime('%Y-%m-%d')
            # Query habit_logs where date == d_str
            day_logs = _fs.db.collection("habit_logs").where("date", "==", d_str).stream()
            history_counts.append(len(list(day_logs)))
    else:
        for d in history_days:
            count = pd.read_sql_query(f"SELECT COUNT(*) as c FROM habit_logs WHERE date = '{d}'", conn)['c'][0]
            history_counts.append(count)
    
    chart_data = pd.DataFrame({"Date": [d.strftime('%b %d') for d in history_days], "Habits": history_counts})
    st.bar_chart(chart_data, x="Date", y="Habits", color="#6366f1")

    if conn: conn.close()
    st.markdown('</div>', unsafe_allow_html=True)

def render_calendar_square():
    st.markdown('<div class="bento-card">', unsafe_allow_html=True)
    st.subheader("📅 Calendar Timeline")
    
    events = []
    if _fs:
        # Fetch from Firestore
        events_ref = _fs.db.collection("calendar_events").order_by("start").limit(20).stream()
        for doc in events_ref:
            events.append(doc.to_dict())
    else:
        # Fallback to SQLite (Legacy tasks with category 'Calendar')
        conn = get_db_connection()
        df = pd.read_sql_query("SELECT title, due_date as start, category FROM tasks WHERE category = 'Calendar' ORDER BY due_date ASC LIMIT 50", conn)
        conn.close()
        events = df.to_dict('records')
    
    if not events:
        st.write("Your schedule is wide open! 🕊️")
    else:
        for ev in events:
            try:
                start_dt = pd.to_datetime(ev['start'])
                d_str = start_dt.strftime('%b %d | %H:%M')
                st.write(f"**{d_str}** | {ev['title']}")
                if ev.get('location'):
                    st.caption(f"📍 {ev['location']}")
            except:
                st.write(f"**{ev.get('start', '')}** | {ev['title']}")
            st.write("---")
            
    st.markdown('</div>', unsafe_allow_html=True)

def render_visual_calendar():
    st.markdown('<div class="bento-card">', unsafe_allow_html=True)
    st.subheader("📅 Monthly Radar")
    
    import calendar
    now = datetime.now()
    year, month = now.year, now.month
    
    cal = calendar.monthcalendar(year, month)
    days = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]
    
    # Header
    cols = st.columns(7)
    for i, day in enumerate(days):
        cols[i].markdown(f"<p style='text-align:center; font-size:0.8rem; color:#64748b;'>{day}</p>", unsafe_allow_html=True)
    
    # Fetch all data for the month
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT due_date, status, category FROM tasks WHERE status != 'Done'", conn)
    conn.close()
    df['due_date'] = pd.to_datetime(df['due_date']).dt.date
    
    for week in cal:
        cols = st.columns(7)
        for i, day in enumerate(week):
            if day == 0:
                cols[i].write("")
            else:
                date_obj = datetime(year, month, day).date()
                day_data = df[df['due_date'] == date_obj]
                
                bg = "rgba(255,255,255,0.03)"
                if date_obj == now.date(): bg = "rgba(99, 102, 241, 0.2)"
                
                content = f"<div style='background:{bg}; border-radius:10px; padding:5px; text-align:center; min-height:45px; border:1px solid rgba(255,255,255,0.05);'>"
                content += f"<span style='font-size:0.9rem;'>{day}</span><br>"
                
                # Icons/Dots
                if not day_data.empty:
                    for _, row in day_data.iterrows():
                        if row['category'] == 'Inbox': content += "📧"
                        elif row['category'] == 'Calendar': content += "🔹"
                        else: content += "🔸"
                
                content += "</div>"
                cols[i].markdown(content, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

# --- MAIN DASHBOARD ---
st.markdown('<h1 style="text-align: center; margin-bottom: 40px;">Life OS Commander</h1>', unsafe_allow_html=True)

# System Control
st.markdown("### 🛠️ System Control")
col_sync1, col_sync2, col_sync3 = st.columns([1, 1, 1])

with col_sync1:
    if st.button("🔄 Sync Tasks"):
        try:
            from google_tasks_sync import sync_google_tasks
            sync_google_tasks()
            st.success("Google Tasks Synced!")
            st.rerun()
        except Exception as e:
            st.error(f"Sync failed: {e}")

with col_sync2:
    if st.button("📅 Sync Calendar"):
        try:
            from google_calendar_sync import sync_calendar_events
            sync_calendar_events()
            st.success("Google Calendar Synced!")
            st.rerun()
        except Exception as e:
            st.error(f"Sync failed: {e}")

with col_sync3:
    if st.button("📧 Sync Gmail"):
        try:
            from gmail_sync import sync_gmail_intel
            sync_gmail_intel()
            st.success("Gmail Inbox Synced!")
            st.rerun()
        except Exception as e:
            st.error(f"Sync failed: {e}")

st.write("---")

# Layout Toggle
priority = st.radio("Focus Area", ["Deadlines", "Calendar", "Financials", "Learning", "Habits"], horizontal=True, label_visibility="collapsed")
st.write("---")

# Layout Logic
col_main, col_side = st.columns([1.5, 1])

if priority == "Deadlines":
    with col_main: render_deadline_square()
    with col_side: render_visual_calendar()
elif priority == "Calendar":
    with col_main: render_calendar_square()
    with col_side: render_deadline_square()
elif priority == "Financials":
    with col_main: render_financial_square()
    with col_side: render_deadline_square()
elif priority == "Learning":
    with col_main: render_learning_square()
    with col_side: render_deadline_square()
elif priority == "Habits":
    with col_main: render_habit_square()
    with col_side: render_deadline_square()

st.write("")
b1, b2, b3 = st.columns(3)
with b1: 
    if priority != "Financials": render_financial_square()
    else: render_learning_square()
with b2:
    if priority != "Learning": render_learning_square()
    else: render_habit_square()
with b3:
    if priority != "Habits": render_habit_square()
    else: render_learning_square()

# --- STICKY BOTTOM BAR ---
quote = get_metadata('daily_quote') or "Make it happen."
st.markdown(f'<div class="bottom-bar">"{quote}"</div>', unsafe_allow_html=True)

import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime, timedelta
import vault as secrets

# Access Passkey from Vault
DASHBOARD_PASSKEY = str(secrets.DASHBOARD_PASSKEY)

# --- PAGE CONFIG ---
st.set_page_config(page_title="Life OS Dashboard", layout="wide", initial_sidebar_state="collapsed")

# --- SESSION STATE ---
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False

# --- CSS INJECTION (RESTORING INDIGO MOCKUP) ---
def inject_custom_css():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600&display=swap');
    
    .block-container {
        padding-top: 2rem !important;
        max-width: 95% !important;
    }

    .stApp {
        background: radial-gradient(circle at top left, #1e1b4b 0%, #0f172a 100%);
        color: #f8fafc;
        font-family: 'Inter', sans-serif;
    }

    /* Glassmorphism Card */
    .bento-card, .login-card {
        background: rgba(255, 255, 255, 0.05);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 24px;
        padding: 40px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.8);
    }

    .login-container {
        display: flex;
        justify-content: center;
        align-items: center;
        height: 80vh;
    }

    h1, h2 {
        color: #ffffff !important;
        font-weight: 600 !important;
        letter-spacing: -0.05em !important;
    }

    .stButton>button {
        background: linear-gradient(90deg, #6366f1 0%, #a855f7 100%) !important;
        border: none !important;
        color: white !important;
        border-radius: 12px !important;
        padding: 10px 30px !important;
        font-weight: 600 !important;
        transition: all 0.3s;
    }
    
    .stButton>button:hover {
        transform: scale(1.05);
        box-shadow: 0 0 20px rgba(99, 102, 241, 0.4);
    }
    </style>
    """, unsafe_allow_html=True)

# --- LOGIN PAGE ---
def render_login_page():
    st.markdown('<div class="login-container">', unsafe_allow_html=True)
    with st.container():
        st.markdown('<div class="login-card" style="text-align: center; width: 400px; margin: auto;">', unsafe_allow_html=True)
        st.markdown('<h1>Welcome to Life OS</h1>', unsafe_allow_html=True)
        st.write("---")
        password = st.text_input("Enter Passkey", type="password")
        if st.button("Unlock Dashboard"):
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
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute("INSERT INTO tasks (title, due_date, category) VALUES (?, ?, ?)", (t, d.strftime('%Y-%m-%d') if d else None, 'Personal'))
                    conn.commit(); conn.close(); st.rerun()

    # --- DATA FETCH ---
    conn = get_db_connection()
    where = "WHERE status NOT IN ('Done', 'completed', 'Completed')"
    if view_filter == "Only Tasks": where += " AND category NOT IN ('Inbox', 'Calendar')"
    elif view_filter == "Only Emails": where += " AND category = 'Inbox'"
    elif view_filter == "Only Calendar": where += " AND category = 'Calendar'"
    
    df = pd.read_sql_query(f"SELECT id, title, due_date, created_at, category FROM tasks {where}", conn)
    conn.close()

    if not df.empty:
        today = datetime.now().date()
        overdue_count = len(df[pd.to_datetime(df['due_date']).dt.date < today])
        if overdue_count > 0:
            if st.button(f"🧹 Clean Slate: Move {overdue_count} Overdue to Today"):
                conn = get_db_connection(); cursor = conn.cursor()
                cursor.execute("UPDATE tasks SET due_date = ?, sync_flag = 'date_updated' WHERE due_date < ?", (today.strftime('%Y-%m-%d'), today.strftime('%Y-%m-%d')))
                conn.commit(); conn.close(); st.rerun()

    if df.empty:
        st.write("Radar is clear. 🕊️")
    else:
        today = datetime.now().date()
        # Find next Sunday for the "This Week" boundary
        days_until_sunday = (6 - today.weekday()) % 7
        if days_until_sunday == 0: days_until_sunday = 7 # If today is Sunday, look at next Sunday
        next_sunday = today + timedelta(days=days_until_sunday)
        
        df['due_date'] = pd.to_datetime(df['due_date']).dt.date
        df['created_at'] = pd.to_datetime(df['created_at']).dt.date
        
        # --- HEADERS ---
        cols = st.columns([0.4, 0.15, 0.2, 0.25])
        cols[0].markdown("**Task / Subject**")
        cols[1].markdown("**Opened**")
        cols[2].markdown("**Adjust Deadline**")
        cols[3].markdown("**Actions**")
        st.write("---")

        # --- GROUPING LOGIC ---
        groups = {
            "🚨 OVERDUE": df[df['due_date'] < today],
            "📅 TODAY": df[df['due_date'] == today],
            "🟡 THIS WEEK": df[(df['due_date'] > today) & (df['due_date'] <= next_sunday)],
            "🚀 LATER": df[df['due_date'] > next_sunday],
            "⚪ NO DEADLINE": df[df['due_date'].isna()]
        }

        for group_name, group_df in groups.items():
            if not group_df.empty:
                st.markdown(f"#### {group_name}")
                for _, row in group_df.iterrows():
                    # Color Logic
                    dot = "🟢"
                    if group_name == "🚨 OVERDUE": dot = "🔴"
                    elif group_name == "📅 TODAY": dot = "🟡"
                    elif group_name == "🟡 THIS WEEK": dot = "🟡"
                    elif group_name == "⚪ NO DEADLINE": dot = "⚪"
                    
                    opened_str = row['created_at'].strftime('%b %d')
                    
                    r_cols = st.columns([0.4, 0.15, 0.2, 0.25])
                    # Column 1: Title
                    r_cols[0].write(f"{dot} {row['title'][:45]}")
                    
                    # Column 2: Opened
                    r_cols[1].write(f"`{opened_str}`")
                    
                    # Column 3: ADJUST DEADLINE (Date Input) - FIXED FOR NaT
                    raw_due = row['due_date']
                    # Check for NaT or None
                    if pd.isna(raw_due):
                        current_val = today
                    else:
                        current_val = raw_due
                        
                    new_due = r_cols[2].date_input("Adjust", value=current_val, key=f"adj_{row['id']}", label_visibility="collapsed")
                    
                    # Only update if the value actually changed from the original (or if it was None and we picked a date)
                    if (pd.isna(raw_due) and new_due != today) or (not pd.isna(raw_due) and new_due != raw_due):
                        conn = get_db_connection(); cursor = conn.cursor()
                        cursor.execute("UPDATE tasks SET due_date = ?, sync_flag = 'date_updated' WHERE id = ?", (new_due.strftime('%Y-%m-%d'), row['id']))
                        conn.commit(); conn.close(); st.rerun()
                    
                    # Column 4: Actions
                    btn_cols = r_cols[3].columns(2)
                    if btn_cols[0].button("✅", key=f"done_{row['id']}"):
                        conn = get_db_connection(); cursor = conn.cursor()
                        cursor.execute("UPDATE tasks SET status = 'Done' WHERE id = ?", (row['id'],))
                        conn.commit(); conn.close(); st.rerun()
                    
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
    
    df_tx = pd.read_sql_query(f"SELECT amount, type FROM transactions WHERE date >= '{first_of_month}'", conn)
    expenses = df_tx[df_tx['type'] == 'Expense']['amount'].sum() if not df_tx.empty else 0
    income = df_tx[df_tx['type'] == 'Income']['amount'].sum() if not df_tx.empty else 0
    net_savings = income - expenses

    col1, col2, col3 = st.columns(3)
    with col1: st.metric("Monthly Income", f"₪{income:,.2f}")
    with col2: st.metric("Monthly Expenses", f"₪{expenses:,.2f}")
    with col3: st.metric("Net Savings", f"₪{net_savings:,.2f}")

    st.write("---")
    
    # 2. Financial Goal
    goal_df = pd.read_sql_query("SELECT id, goal_name, target_amount, current_amount FROM financial_goals LIMIT 1", conn)
    if not goal_df.empty:
        g_name = goal_df.iloc[0]['goal_name']
        t_amt = goal_df.iloc[0]['target_amount']
        c_amt = goal_df.iloc[0]['current_amount']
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
                        import pandas as pd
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
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # --- ADD HABIT ---
    with st.expander("➕ New Habit"):
        with st.form("new_habit_form", clear_on_submit=True):
            h_name = st.text_input("Habit Name")
            if st.form_submit_button("Start Streak"):
                if h_name:
                    cursor.execute("INSERT INTO habits (name) VALUES (?)", (h_name,))
                    conn.commit(); st.rerun()

    # --- FETCH HABITS ---
    habits = pd.read_sql_query("SELECT id, name FROM habits", conn)
    today = datetime.now().date()
    
    if habits.empty:
        st.write("No habits set yet. Start your first streak! 🔥")
    else:
        for index, row in habits.iterrows():
            h_id, h_name = row['id'], row['name']
            
            # Check if done today
            done_today = pd.read_sql_query(f"SELECT id FROM habit_logs WHERE habit_id = {h_id} AND date = '{today}'", conn)
            
            # Calculate Streak
            logs = pd.read_sql_query(f"SELECT date FROM habit_logs WHERE habit_id = {h_id} ORDER BY date DESC", conn)
            streak = 0
            if not logs.empty:
                check_date = today
                log_dates = set(pd.to_datetime(logs['date']).dt.date)
                
                # If not done today, start checking from yesterday
                if today not in log_dates:
                    check_date = today - timedelta(days=1)
                
                while check_date in log_dates:
                    streak += 1
                    check_date -= timedelta(days=1)

            cols = st.columns([0.1, 0.7, 0.2])
            is_done = cols[0].checkbox("", value=not done_today.empty, key=f"hab_{h_id}")
            
            # Toggle Log
            if is_done and done_today.empty:
                cursor.execute("INSERT INTO habit_logs (habit_id, date) VALUES (?, ?)", (h_id, today))
                conn.commit(); st.rerun()
            elif not is_done and not done_today.empty:
                cursor.execute("DELETE FROM habit_logs WHERE habit_id = ? AND date = ?", (h_id, today))
                conn.commit(); st.rerun()
            
            cols[1].write(f"**{h_name}**")
            cols[2].write(f"{streak} 🔥" if streak > 0 else "0 ❄️")
    
    # --- HABIT PROGRESS GRAPH ---
    st.write("---")
    st.caption("7-Day Consistency")
    history_days = [(today - timedelta(days=i)) for i in range(6, -1, -1)]
    history_counts = []
    for d in history_days:
        count = pd.read_sql_query(f"SELECT COUNT(*) as c FROM habit_logs WHERE date = '{d}'", conn)['c'][0]
        history_counts.append(count)
    
    chart_data = pd.DataFrame({"Date": [d.strftime('%b %d') for d in history_days], "Habits": history_counts})
    st.bar_chart(chart_data, x="Date", y="Habits", color="#6366f1")

    conn.close()
    st.markdown('</div>', unsafe_allow_html=True)

def render_calendar_square():
    st.markdown('<div class="bento-card">', unsafe_allow_html=True)
    st.subheader("📅 Calendar Timeline")
    
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT title, due_date, category FROM tasks WHERE category = 'Calendar' ORDER BY due_date ASC LIMIT 50", conn)
    conn.close()
    
    if df.empty:
        st.write("Your schedule is wide open! 🕊️")
    else:
        for index, row in df.iterrows():
            d = pd.to_datetime(row['due_date']).strftime('%b %d')
            st.write(f"**{d}** | {row['title'].split(': ')[-1]}")
            st.caption(f"Source: {row['category']}")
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

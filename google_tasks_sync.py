import os.path
import sqlite3
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/tasks']
DB_PATH = 'life_os.db'

def sync_google_tasks():
    creds = None
    if os.path.exists('token_tasks.json'):
        creds = Credentials.from_authorized_user_file('token_tasks.json', SCOPES)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0, prompt='consent')
        with open('token_tasks.json', 'w') as token:
            token.write(creds.to_json())

    try:
        service = build('tasks', 'v1', credentials=creds)
        results = service.tasklists().list(maxResults=10).execute()
        items = results.get('items', [])

        if not items:
            print('No task lists found.')
            return

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        for tasklist in items:
            print(f"Syncing list: {tasklist['title']}")
            tasks_res = service.tasks().list(tasklist=tasklist['id']).execute()
            tasks = tasks_res.get('items', [])
            
            for task in tasks:
                title = task['title']
                status = 'Done' if task['status'] == 'completed' else 'Pending'
                due = task.get('due', None)
                if due:
                    due = due.split('T')[0]
                
                cursor.execute("SELECT id FROM tasks WHERE title = ?", (f"Task: {title}",))
                if not cursor.fetchone():
                    print(f"Adding Google Task: {title}")
                    cursor.execute('''
                        INSERT INTO tasks (title, description, category, priority, status, due_date)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (f"Task: {title}", f"Synced from Google Tasks: {tasklist['title']}", 'Google', 'medium', status, due))

        conn.commit()
        conn.close()
        print("Google Tasks Sync Complete.")

    except HttpError as err:
        print(f"An error occurred: {err}")

if __name__ == '__main__':
    sync_google_tasks()

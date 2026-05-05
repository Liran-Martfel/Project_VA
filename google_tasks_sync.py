import os.path
import sqlite3
import datetime
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from cloud.storage import FirestoreStorage

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/tasks']
DB_PATH = 'life_os.db'

def get_tasks_service():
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
    return build('tasks', 'v1', credentials=creds)

def add_task_to_google(title, due_date=None, list_id=None):
    try:
        service = get_tasks_service()
        
        if not list_id:
            # Fallback search for Life OS
            results = service.tasklists().list(maxResults=20).execute()
            items = results.get('items', [])
            list_id = "@default"
            for item in items:
                if item['title'] == 'Life OS':
                    list_id = item['id']
                    break
        
        task_body = {'title': title}
        if due_date:
            task_body['due'] = f"{due_date}T00:00:00Z"
        
        service.tasks().insert(tasklist=list_id, body=task_body).execute()
        print(f"Pushed task to Google list {list_id}: {title}")
        return True
    except Exception as e:
        print(f"Failed to push to Google: {e}")
        return False

def complete_google_task(title):
    try:
        service = get_tasks_service()
        results = service.tasklists().list(maxResults=10).execute()
        items = results.get('items', [])
        list_id = "@default"
        for item in items:
            if item['title'] == 'Life OS':
                list_id = item['id']
                break
        
        # Search for task by title
        tasks_res = service.tasks().list(tasklist=list_id, showCompleted=False).execute()
        tasks = tasks_res.get('items', [])
        for task in tasks:
            if title.lower() in task['title'].lower():
                task['status'] = 'completed'
                service.tasks().update(tasklist=list_id, task=task['id'], body=task).execute()
                print(f"Marked Google Task as Done: {task['title']}")
                return True
        return False
    except Exception as e:
        print(f"Failed to complete Google Task: {e}")
        return False

def sync_google_tasks():
    from cloud.storage import is_firestore_enabled, FirestoreStorage
    service = get_tasks_service()
    _fs = None
    if is_firestore_enabled():
        _fs = FirestoreStorage()

    try:
        results = service.tasklists().list(maxResults=10).execute()
        items = results.get('items', [])

        if not items:
            print('No task lists found.')
            return

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # Build a set of all active Google Tasks we fetched (bare titles)
        fetched_google_titles = set()
        google_categories = {"Google"} # We will populate this with list titles

        # Prefetch all firestore tasks to avoid querying in loop
        all_fs_tasks = []
        if _fs:
            docs = _fs.db.collection("tasks").stream()
            for d in docs:
                all_fs_tasks.append(d.to_dict() | {"_id": d.id})

        for tasklist in items:
            print(f"Syncing list: {tasklist['title']}")
            google_categories.add(tasklist['title'])
            tasks_res = service.tasks().list(tasklist=tasklist['id'], showCompleted=True, showHidden=True).execute()
            tasks = tasks_res.get('items', [])
            
            for task in tasks:
                title = task['title']
                status = 'Done' if task['status'] == 'completed' else 'Pending'
                due = task.get('due', None)
                if due:
                    due = due.split('T')[0]
                
                fetched_google_titles.add(title)
                
                # Firestore Sync
                if _fs:
                    # Match by exact title, or title prefixed with "Task: "
                    match = next((t for t in all_fs_tasks if t.get('title') == title or t.get('title') == f"Task: {title}"), None)
                    
                    if not match and status == 'Pending':
                        print(f"Adding Google Task to Firestore: {title}")
                        _fs.add_task(title=title, category=tasklist['title'], status=status, due_date=due)
                    elif match and match.get('status') != status:
                        print(f"Updating Google Task Status in Firestore: {title} -> {status}")
                        _fs.db.collection("tasks").document(match['_id']).update({"status": status})

        # --- GHOST TASK CALIBRATION ---
        if _fs:
            for fs_task in all_fs_tasks:
                t_title = fs_task.get('title', '')
                bare_title = t_title.replace("Task: ", "", 1) if t_title.startswith("Task: ") else t_title
                
                category = fs_task.get('category', '')
                
                # If this task belongs to a Google list, but is no longer in Google Tasks
                if category in google_categories:
                    if bare_title not in fetched_google_titles:
                        if fs_task.get('status') != 'Done':
                            print(f"Calibrating Ghost Task (Firestore): {t_title}")
                            _fs.db.collection("tasks").document(fs_task['_id']).update({"status": "Done"})
        # SQLite ghost task calibration
        cursor.execute("SELECT id, title, status, category FROM tasks")
        sqlite_tasks = cursor.fetchall()
        for t_id, t_title, t_status, t_category in sqlite_tasks:
            bare_title = t_title.replace("Task: ", "", 1) if t_title.startswith("Task: ") else t_title
            bare_title = bare_title.replace("Google Task: ", "", 1) if bare_title.startswith("Google Task: ") else bare_title
            
            if t_category in google_categories or t_category == 'Google':
                if bare_title not in fetched_google_titles and t_status != 'Done':
                    print(f"Calibrating Ghost Task (SQLite): {t_title}")
                    cursor.execute("UPDATE tasks SET status = 'Done' WHERE id = ?", (t_id,))

        conn.commit()
        conn.close()
        print("Google Tasks Sync Complete.")

    except HttpError as err:
        print(f"An error occurred: {err}")

if __name__ == '__main__':
    sync_google_tasks()

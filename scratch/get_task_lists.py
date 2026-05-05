import sys
import os
sys.path.append(os.getcwd())
from google_tasks_sync import get_tasks_service

service = get_tasks_service()
results = service.tasklists().list().execute()
with open('scratch/task_lists.txt', 'w', encoding='utf-8') as f:
    for item in results.get('items', []):
        f.write(f"{item['title']} : {item['id']}\n")
print("Done writing task lists.")

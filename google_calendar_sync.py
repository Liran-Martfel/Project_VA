import os.path
import datetime
import sqlite3
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from cloud.storage import FirestoreStorage

# Scopes for both Tasks and Calendar
SCOPES = [
    'https://www.googleapis.com/auth/tasks',
    'https://www.googleapis.com/auth/calendar.readonly'
]

def get_calendar_service():
    creds = None
    # We use the same token file for both services if possible
    token_path = 'token_google.json'
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_path, 'w') as token:
            token.write(creds.to_json())
    
    return build('calendar', 'v3', credentials=creds)

def sync_calendar_events():
    try:
        service = get_calendar_service()
        now = datetime.datetime.utcnow().isoformat() + 'Z'
        print('Getting the upcoming 10 events...')
        events_result = service.events().list(calendarId='primary', timeMin=now,
                                              maxResults=10, singleEvents=True,
                                              orderBy='startTime').execute()
        events = events_result.get('items', [])

        _fs = None
        if os.environ.get("LIFE_OS_STORAGE") == "firestore":
            _fs = FirestoreStorage()

        if not events:
            print('No upcoming events found.')
            return []

        cleaned_events = []
        for event in events:
            start = event['start'].get('dateTime', event['start'].get('date'))
            end = event['end'].get('dateTime', event['end'].get('date'))
            summary = event.get('summary', 'No Title')
            
            event_data = {
                "title": summary,
                "start": start,
                "end": end,
                "location": event.get('location', ''),
                "description": event.get('description', '')
            }
            cleaned_events.append(event_data)
            
            # Save to Firestore if enabled
            if _fs:
                # Use event ID as document ID to avoid duplicates
                _fs.db.collection("calendar_events").document(event['id']).set(event_data)
                print(f"Synced to Cloud: {summary}")

        print("Google Calendar Sync Complete.")
        return cleaned_events

    except HttpError as error:
        print(f'An error occurred: {error}')
        return []

if __name__ == '__main__':
    sync_calendar_events()

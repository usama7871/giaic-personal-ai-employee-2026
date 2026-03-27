import os.path
import base64
import json
import time
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from base_watcher import BaseWatcher
from config import config

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.modify']

class GmailWatcher(BaseWatcher):
    def __init__(self):
        super().__init__("gmail", interval=60)
        self.creds = None
        self.service = None
        self.setup_gmail()

    def setup_gmail(self):
        creds_path = os.getenv('GMAIL_CREDENTIALS_PATH', 'credentials.json')
        if not os.path.exists(creds_path):
            print("GMAIL_CREDENTIALS_PATH not found or invalid. Gmail watcher will not start.")
            return

        token_path = 'token.json'
        if os.path.exists(token_path):
            self.creds = Credentials.from_authorized_user_file(token_path, SCOPES)
        
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                self.creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(creds_path, SCOPES)
                self.creds = flow.run_local_server(port=8080)
            with open(token_path, 'w') as token:
                token.write(self.creds.to_json())

        try:
            self.service = build('gmail', 'v1', credentials=self.creds)
        except HttpError as error:
            print(f'An error occurred: {error}')

    def check(self):
        if not self.service:
            return

        try:
            results = self.service.users().messages().list(userId='me', labelIds=['INBOX', 'UNREAD']).execute()
            messages = results.get('messages', [])

            if not messages:
                print('No new messages.')
            else:
                for message in messages:
                    msg = self.service.users().messages().get(userId='me', id=message['id']).execute()
                    self.process_message(msg)
                    
                    # Mark as read
                    self.service.users().messages().modify(userId='me', id=message['id'], body={'removeLabelIds': ['UNREAD']}).execute()

        except HttpError as error:
            print(f'An error occurred: {error}')

    def process_message(self, msg):
        payload = msg['payload']
        headers = payload['headers']
        subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
        sender = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown')
        
        body = ""
        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    data = part['body']['data']
                    body += base64.urlsafe_b64decode(data).decode('utf-8')
        else:
             data = payload['body']['data']
             body += base64.urlsafe_b64decode(data).decode('utf-8')

        print(f"New Email from {sender}: {subject}")
        self.push_to_queue({
            "type": "email",
            "content": body,
            "subject": subject,
            "from": sender
        })

import os
import sys
import time
import logging
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
# # from googleapiclient.errors import HttpError

# Gmail API scopes - read-only access
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

class GmailConnection:
    def __init__(self):
        self.creds = None
        self.service = None

    def authenticate(self):

        # Check for credentials
        if os.path.exists("token.json"):
            self.creds = Credentials.from_authorized_user_file("token.json", SCOPES)

        # If no creds, get new ones
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                print("Refreshing credentials...")
                self.creds.refresh(Request())
            else:
                print("No valid credentials found.")
                print("Starting OAuth flow...browser will open")
                flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
                self.creds = flow.run_local_server(port=0)

            # Save the credentials for the next run
            with open("token.json", "w") as token:
                token.write(self.creds.to_json())
            
            print("Credentials saved to token.json")

        self.service = build("gmail", "v1", credentials=self.creds)
        return True

    def get_tag_email(self, label_name=None, sender_email=None):
        try:
            query_parts = []
            if label_name:
                query_parts.append(f"label:{label_name}")
            if sender_email:
                query_parts.append(f"from:{sender_email}")
            query = " ".join(query_parts)
            
            results = self.service.users().messages().list(userId="me", q=query, maxResults=1).execute()
            messages = results.get("messages", [])
            
            if not messages:
                print("No messages found.")
                return None
            
            message = self.service.users().messages().get(userId="me", id=messages[0]["id"], format="full").execute()
            
            return message

        except Exception as e:
            print(f"Error getting tag email: {e}")
            return None 
        
    def extract_subject(self, message):
        """Extract the subject line from Gmail API message"""
        headers = message['payload'].get('headers', [])
        for header in headers:
            if header['name'].lower() == 'subject':
                return header['value']
        return None
    

class TagFixtureAutomation:
    def __init__(self):
        self.gmail_connection = GmailConnection()   

def main():
    print("Hello from tag-fixture-automation!")


if __name__ == "__main__":

    GMAIL_LABEL = "Tag Fixtures"
    FIXTURES_SENDER = "noreply@spawtz.com"

    print("=" * 50)
    print("Tag Fixture Automation")
    print("=" * 50)

    connection = GmailConnection()
    if connection.authenticate():
        print("Authentication successful.")
    else:
        print("Authentication failed.")
        sys.exit(1)
    
    print("\n2. Fetching latest fixture email...")
    email = connection.get_tag_email(
        label_name=GMAIL_LABEL,
        sender_email=FIXTURES_SENDER
    )

    print("\n3. Extracting email subject...")
    subject = connection.extract_subject(email)
    if not subject:
        print("✗ Could not extract email subject")
    print(f"✓ Subject: {subject}")

    
    
    main()

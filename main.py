import os
import sys
import re
import time
import logging
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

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
    
class FixtureParser:
    """Parses fixture information from email text"""
    
    @staticmethod
    def parse(email_text, team_name=None):
        """Extract fixture details from email subject or body"""
        if team_name is None:
            print("No team name provided.")
            return None

        # Initialize fixture_info dictionary
        fixture_info = {
            "home_team": None,
            "away_team": None,
            "time": None,
            "date": None,
            "location": None
        }
        
        if not email_text:
            return fixture_info
        
        # Capture home_team, away_team, time, date, and location
        # Handles optional spaces before commas (e.g., "Team A vs Team B ,")
        pattern = r"(.*?)\s+vs\s+(.*?)\s*,\s*(\d{1,2}:\d{2})\s*,\s*([A-Za-z]+\s+\d{1,2}\s+[A-Za-z]+)\s*,\s*(.*)"

        match = re.search(pattern, email_text, re.IGNORECASE)
        
        if match:
            fixture_info["home_team"] = match.group(1).strip()
            fixture_info["away_team"] = match.group(2).strip()
            fixture_info["time"] = match.group(3).strip()
            fixture_info["date"] = match.group(4).strip()
            fixture_info["location"] = match.group(5).strip()
            return fixture_info
        
        return None

class WhatsAppClient:
    def __init__(self, profile_dir=None):
        # Default to environment variable, then to relative path if not set
        self.profile_dir = profile_dir or os.getenv("CHROME_PROFILE_PATH") or os.path.abspath("./tag_chrome_profile")
    
    def send_message(self, fixture_info, group_name):

        driver=None
        try:
            print(f"Opening WhatsApp using profile: {self.profile_dir}...")
            options = webdriver.ChromeOptions()
            options.add_argument(f"--user-data-dir={self.profile_dir}")
            options.add_argument("--profile-directory=Default")

            driver = webdriver.Chrome(
                service=Service(ChromeDriverManager().install()),
                options=options,
            )
            driver.get("https://web.whatsapp.com/")
            
            wait = WebDriverWait(driver, 60)
            search_box = wait.until(
                EC.presence_of_element_located((By.XPATH, '//div[@contenteditable="true"][@data-tab="3"]'))
            )

            print("WhatsApp Web loaded successfully!")
            time.sleep(7) # Needs to wait for contact names to load
            
            search_box.click()
            search_box.send_keys(group_name, Keys.ENTER)
            time.sleep(2)

            group = wait.until(
                EC.presence_of_element_located((By.XPATH, f'//span[@title="{group_name}"]'))
            )
            group.click()
            time.sleep(2)

            message_box = wait.until(
                EC.presence_of_element_located((By.XPATH, '//div[@contenteditable="true"][@data-tab="10"]'))
            )

            message_box.send_keys("Hello!")
            time.sleep(1)

            message_box.send_keys(Keys.ENTER)
            print("Message sent successfully!")
            time.sleep(3)
            

        except Exception as e:
            print(f"Error sending WhatsApp message: {e}")
            return False
        finally:
            if driver:
                driver.quit()

class TagFixtureAutomation:
    def __init__(self):
        self.gmail_connection = GmailConnection()
        if self.gmail_connection.authenticate():
            print("Authentication successful.")
        else:
            print("Authentication failed.")
            sys.exit(1)
        self.whatsapp = WhatsAppClient()
    
    def fetch_fixture(self):
        email = self.gmail_connection.get_tag_email(
            label_name=GMAIL_LABEL,
            sender_email=FIXTURES_SENDER
        )
        subject = self.gmail_connection.extract_subject(email)
        fixture_info = FixtureParser.parse(subject, team_name=TEAM_NAME)
        return fixture_info
    
    def send_whatsapp_message(self, fixture_info):
        self.whatsapp.send_message(fixture_info, TEAM_NAME)

def main():
    print("Hello from tag-fixture-automation!")


if __name__ == "__main__":

    TEAM_NAME = os.getenv("TEAM_NAME")
    GMAIL_LABEL = os.getenv("GMAIL_LABEL")
    FIXTURES_SENDER = os.getenv("FIXTURES_SENDER")

    print("=" * 50)
    print("Tag Fixture Automation")
    print("=" * 50)

    runner = TagFixtureAutomation()
    fixture_info = runner.fetch_fixture()
    print(fixture_info)
    # runner.send_whatsapp_message(fixture_info)

    # runner.whatsapp.send_message(
    #     fixture_info={
    #         "home_team": "Tonnes Of Brixs",
    #         "away_team": "Tonnes Of Brixs",
    #         "time": "12:00",
    #         "date": "2026-01-05",
    #         "location": "Tonnes Of Brixs"
    #     },
    #     group_name=TEAM_NAME
    # )

    # connection = GmailConnection()
    # if connection.authenticate():
    #     print("Authentication successful.")
    # else:
    #     print("Authentication failed.")
    #     sys.exit(1)
    
    # print("\n2. Fetching latest fixture email...")
    # email = connection.get_tag_email(
    #     label_name=GMAIL_LABEL,
    #     sender_email=FIXTURES_SENDER
    # )

    # print("\n3. Extracting email subject...")
    # subject = connection.extract_subject(email)
    # if not subject:
    #     print("✗ Could not extract email subject")
    # print(f"✓ Subject: {subject}")

    # print("\n4. Parsing fixture details...")
    # fixture_info = FixtureParser.parse(subject, team_name=TEAM_NAME)
    # if not any(fixture_info.values()):
    #     print("✗ Could not extract fixture details")
        
    # print("✓ Details extracted successfully:")
    # print(f"   Home: {fixture_info['home_team']}")
    # print(f"   Away: {fixture_info['away_team']}")
    # print(f"   Date: {fixture_info['date']}")
    # print(f"   Time: {fixture_info['time']}")
    # print(f"   Location: {fixture_info['location']}")
    
    main()

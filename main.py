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
from selenium.webdriver.common.action_chains import ActionChains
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
            "match":False,
            "home_team": None,
            "away_team": None,
            "time": None,
            "date": None,
            "location": None,
            "message": None
        }
        
        if not email_text:
            return fixture_info
        
        # Capture home_team, away_team, time, date, and location
        # Handles optional spaces before commas (e.g., "Team A vs Team B ,")
        pattern = r"(.*?)\s+vs\s+(.*?)\s*,\s*(\d{1,2}:\d{2})\s*,\s*([A-Za-z]+\s+\d{1,2}\s+[A-Za-z]+)\s*,\s*(.*)"

        match = re.search(pattern, email_text, re.IGNORECASE)
        
        if match:
            fixture_info["match"] = True
            fixture_info["home_team"] = match.group(1).strip()
            fixture_info["away_team"] = match.group(2).strip()
            fixture_info["time"] = match.group(3).strip()
            fixture_info["date"] = match.group(4).strip()
            fixture_info["location"] = match.group(5).strip()
            return fixture_info
        else: 
            fixture_info["message"] = email_text
            return fixture_info

    @staticmethod
    def format_message(fixture_info):
        """Create WhatsApp message from fixture info"""
        message_text = {
            "type": "message",
            "text": None
        }
        message = "🏉 *FIXTURE ALERT* 🏉\n\n"
        
        if fixture_info["message"]:
            message += fixture_info["message"]
        
        message_text["text"] = message
        return message_text

    @staticmethod
    def format_poll(fixture_info):
        """Create poll question and options from fixture info"""
        poll_text = {
            "type": "poll",
            "question": None,
            "options": []
        }

        question = "🏉 FIXTURE ALERT 🏉   "
        if fixture_info["home_team"] and fixture_info["away_team"]:
            question += f"{fixture_info['home_team']} vs {fixture_info['away_team']}   "
        
        details = []
        if fixture_info["date"]:
            details.append(f"📅 {fixture_info['date']}   ")
        if fixture_info["time"]:
            details.append(f"⏰ {fixture_info['time']}   ")
        if fixture_info["location"]:
            details.append(f"📍 {fixture_info['location']}   ")
        
        if details:
            question += " | ".join(details)
            
        poll_text["question"] = question
            
        options = [
            "✅ Yes - I'll be there",
            "❌ No - Can't make it",
            "❓ Maybe - Not sure yet"
        ]

        poll_text["options"] = options
        
        return poll_text

class WhatsAppClient:
    def __init__(self, profile_dir=None):
        # Default to environment variable, then to relative path if not set
        self.profile_dir = profile_dir or os.getenv("CHROME_PROFILE_PATH") or os.path.abspath("./tag_chrome_profile")
    
    def send_message(self, message, group_name):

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

            if message["type"] == "message":
                self.send_text(driver, wait, message["text"])
            elif message["type"] == "poll":
                self.send_poll(driver, wait, message["question"], message["options"])

        except Exception as e:
            print(f"Error sending WhatsApp message: {e}")
            return False
        finally:
            if driver:
                driver.quit()

    def send_poll(self, driver, wait, question, options):
        # Open attachment menu (Plus button)
        attach_btn = wait.until(
            EC.element_to_be_clickable((By.XPATH, '//button[@aria-label="Attach"]'))
        )
        attach_btn.click()
        time.sleep(1)

        # Click Poll option
        poll_btn = wait.until(
            EC.element_to_be_clickable((By.XPATH, '//div[@aria-label="Poll"]'))
        )
        poll_btn.click()
        time.sleep(2)

        # Find all contenteditable fields in the poll modal
        poll_inputs = wait.until(
            EC.presence_of_all_elements_located((By.XPATH, '//div[@contenteditable="true"]'))
        )
        
        # Question is the first input
        question_box = poll_inputs[0]
        driver.execute_script("arguments[0].focus(); document.execCommand('insertText', false, arguments[1]);", question_box, question)
        time.sleep(0.5)

        # Options start from the second input
        for i, option_text in enumerate(options):
            current_inputs = driver.find_elements(By.XPATH, '//div[@contenteditable="true"]')
            if i + 1 < len(current_inputs):
                option_box = current_inputs[i+1]
                driver.execute_script("arguments[0].focus(); document.execCommand('insertText', false, arguments[1]);", option_box, option_text)
                time.sleep(0.5)

        # Toggle "Allow multiple answers" switch
        single_option_switch = wait.until(
            EC.presence_of_element_located((By.XPATH, '//input[@id="polls-single-option-switch"]'))
        )
        driver.execute_script("arguments[0].click();", single_option_switch)
        time.sleep(1)

        # Click Send button in poll modal
        send_btn = wait.until(
            EC.element_to_be_clickable((By.XPATH, '//div[@aria-label="Send"]'))
        )
        send_btn.click()
        print("Poll sent successfully!")
        time.sleep(3)

    def send_text(self, driver, wait, message):
        message_box = wait.until(
            EC.presence_of_element_located((By.XPATH, '//div[@contenteditable="true"][@data-tab="10"]'))
        )
        lines = message.split('\n')
        for i, line in enumerate(lines):
            driver.execute_script("arguments[0].focus(); document.execCommand('insertText', false, arguments[1]);", message_box, line)
            if i < len(lines) - 1:
                actions = ActionChains(driver)
                actions.key_down(Keys.SHIFT).send_keys(Keys.ENTER).key_up(Keys.SHIFT).perform()
        
        time.sleep(1)
        message_box.send_keys(Keys.ENTER)
        print("Message sent successfully!")
        time.sleep(3)

class TagFixtureAutomation:
    def __init__(self):
        self.gmail_connection = GmailConnection()
        if self.gmail_connection.authenticate():
            print("Authentication successful.")
        else:
            print("Authentication failed. Please check your credentials.json and internet connection.")
            sys.exit(1)
        self.whatsapp = WhatsAppClient()
    
    def fetch_fixture(self):
        email = self.gmail_connection.get_tag_email(
            label_name=GMAIL_LABEL,
            sender_email=FIXTURES_SENDER
        )
        subject = self.gmail_connection.extract_subject(email)
        fixture_info = FixtureParser.parse(subject, team_name=TEAM_NAME)
        if fixture_info["match"]:
            message = FixtureParser.format_poll(fixture_info)
        else:
            message = FixtureParser.format_message(fixture_info)
        return fixture_info, message
    
    def send_whatsapp_message(self, message):
        self.whatsapp.send_message(message, TEAM_CHAT_NAME)

if __name__ == "__main__":

    TEAM_NAME = os.getenv("TEAM_NAME")
    TEAM_CHAT_NAME = os.getenv("TEAM_CHAT_NAME")
    GMAIL_LABEL = os.getenv("GMAIL_LABEL")
    FIXTURES_SENDER = os.getenv("FIXTURES_SENDER")

    required_vars = {
        "TEAM_NAME": TEAM_NAME,
        "TEAM_CHAT_NAME": TEAM_CHAT_NAME,
        "GMAIL_LABEL": GMAIL_LABEL,
        "FIXTURES_SENDER": FIXTURES_SENDER
    }

    missing_vars = [var for var, value in required_vars.items() if not value]
    
    if missing_vars:
        print(f"Error: Missing environment variables: {', '.join(missing_vars)}")
        print("Please check your .env file. See example.env for reference.")
        sys.exit(1)

    print("=" * 50)
    print("Tag Fixture Automation")
    print("=" * 50)

    try:
        runner = TagFixtureAutomation()
        fixture_info, message = runner.fetch_fixture()
        runner.send_whatsapp_message(message)
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        sys.exit(1)

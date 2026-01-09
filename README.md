# Tag Fixture Automation

Automate the extraction of sports fixtures from Gmail and post them as interactive polls or messages in WhatsApp groups.

## Features

- **Gmail Integration**: Automatically fetches the latest fixture emails based on labels and senders.
- **Intelligent Parsing**: Extracts teams, dates, times, and locations using regex.
- **WhatsApp Automation**: Uses Selenium to post fixtures directly to your team's WhatsApp group.
- **Interactive Polls**: Creates WhatsApp polls for "Yes/No/Maybe" availability if fixture details are fully parsed.

## Prerequisites

- [Python 3.13+](https://www.python.org/downloads/)
- [uv](https://github.com/astral-sh/uv) (Highly recommended for dependency management)
- A Google Cloud Project with the Gmail API enabled.
- Google Chrome installed.

## Setup Instructions

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/tag-fixture-automation.git
cd tag-fixture-automation
```

### 2. Install Dependencies

Using `uv`:

```bash
uv sync
```

### 3. Configure Gmail API

1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project.
3. Enable the **Gmail API**.
4. Configure the **OAuth Consent Screen** (Internal or External).
5. Create **OAuth 2.0 Client IDs** (Desktop App).
6. Download the JSON credentials file and save it as `credentials.json` in the project root.

### 4. Environment Variables

Create a `.env` file from the template:

```bash
cp example.env .env
```

Edit `.env` and fill in your details:

- `TEAM_NAME`: The name of your team (used for parsing).
- `TEAM_CHAT_NAME`: The exact name of the WhatsApp group.
- `GMAIL_LABEL`: The Gmail label applied to your fixture emails.
- `FIXTURES_SENDER`: The email address that sends the fixtures.
- `CHROME_PROFILE_PATH`: Path to a dedicated Chrome profile directory (e.g., `./tag_chrome_profile`).

### 5. Gmail Authentication

The first time you run the script, a browser window will open for you to log in to your Google account. This authorizes the application to read your emails and generates a `token.json` file for future runs.

### 6. WhatsApp Authentication

The script uses Selenium to automate WhatsApp Web. 

1. On the first run, the Chrome window will display a QR code.
2. Scan this code with your WhatsApp mobile app (**Settings > Linked Devices > Link a Device**).
3. Because the script uses a persistent profile (saved in the directory specified by `CHROME_PROFILE_PATH`), you will remain logged in for subsequent runs.

### 7. Usage

To run the automation:

```bash
uv run main.py
```


## Troubleshooting

### Chrome Profile Locking

This script uses a dedicated Chrome profile to maintain your WhatsApp session. 

> [!WARNING]
> **Important**: You cannot have another Chrome window open using the *same* profile while the script is running. This will cause a `WebDriverException`.

If you encounter errors related to profile access:
1. Ensure all Chrome instances using that profile are closed.
2. If the problem persists, check for hung `chrome.exe` processes in your Task Manager and end them.

### WhatsApp Web Loading

The script includes wait times to ensure WhatsApp Web loads correctly. If you have a slow internet connection, you might need to increase the `sleep` durations in `whatsapp client class`.

## License

MIT

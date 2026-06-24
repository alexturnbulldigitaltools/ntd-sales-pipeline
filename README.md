# NTD Sales Pipeline

A desktop sales prospecting tool built with Python and tkinter. It automates local business discovery, verifies contact emails, generates personalised cold emails using Claude AI, and manages a sales pipeline — all from a single native macOS app.

---

## What it does

**Prospects tab**
- Searches Google Places for local service businesses by industry and city
- Fetches business details: phone, website, address, GBP rating, review count, photo count
- Crawls each business's website and contact page to find real email addresses
- Flags guessed or invalid emails and hides them from results — only verified emails are shown
- Exports results to CSV

**Emails tab**
- Loads verified prospects into a review queue
- Generates a personalised cold email for each prospect using the Anthropic API (Claude), incorporating website content and GBP data as context
- Lets you review, edit, approve, or reject each email before sending
- Sends approved emails via the Gmail API
- Enforces a configurable daily send limit and supports a test mode that redirects sends to your own inbox
- Logs every send to a local CSV

**Pipeline tab**
- Kanban-style board with 10 stages (Not Contacted → Closed / Not Interested)
- Prospects move automatically when approved or emailed
- Persistent state saved locally to `pipeline_data.json`

---

## Tech stack

| Component | Technology |
|-----------|-----------|
| UI | Python `tkinter` (native macOS desktop app) |
| Business discovery | Google Places API (Nearby Search, Place Details, Geocoding) |
| Email finding | Custom scraper (`email_finder.py`) — crawls website and contact page |
| Email generation | Anthropic API (`claude-sonnet-4-6`) |
| Email sending | Gmail API via OAuth 2.0 |
| Credential loading | `python-dotenv` |
| Data persistence | JSON + CSV (local files) |

---

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/YOUR_USERNAME/ntd-sales-pipeline.git
cd ntd-sales-pipeline
```

### 2. Install dependencies

```bash
pip install anthropic requests python-dotenv \
  google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client \
  pillow
```

### 3. Create your `.env` file

```bash
cp .env.example .env
```

Fill in your own API keys:

```
GOOGLE_API_KEY=...        # Google Cloud — enable Places API + Geocoding API
ANTHROPIC_API_KEY=...     # console.anthropic.com
TEST_EMAIL_ADDRESS=...    # Your email — receives sends when Test Mode is ON
```

### 4. Set up Gmail API

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a project and enable the **Gmail API**
3. Create an OAuth 2.0 credential — type: **Desktop app**
4. Download the credential file and save it as `credentials.json` in this directory
5. On first run, a browser window will open asking you to authorise Gmail access — log in with the account you want to send from

### 5. Run the app

```bash
python3 ntd_app.py
```

---

## Project structure

```
ntd_app.py          # Main application — all UI and business logic
config.py           # Loads environment variables from .env
email_finder.py     # Website scraper for finding verified email addresses
gmail_sender.py     # Gmail API wrapper (OAuth 2.0)
.env.example        # Template for required environment variables
.env                # Your credentials — NOT committed
credentials.json    # Gmail OAuth client secret — NOT committed
token.json          # Gmail OAuth token (auto-generated) — NOT committed
```

---

## Security notes

- API keys are loaded from `.env` via `python-dotenv` — never hardcoded
- `credentials.json` and `token.json` are gitignored
- Prospect data (`pipeline_data.json`, `search_cache.json`, CSV exports) is gitignored
- Test Mode is on by default to prevent accidental sends to real prospects

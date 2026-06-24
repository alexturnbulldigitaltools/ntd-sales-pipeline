import os
from dotenv import load_dotenv

# Always load .env from the same directory as this config.py file
_here = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(_here, ".env"))

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

# Safety check — fail loudly if keys are missing
if not GOOGLE_API_KEY:
    raise RuntimeError("GOOGLE_API_KEY not found. Check your .env file.")

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
if not ANTHROPIC_API_KEY:
    raise RuntimeError("ANTHROPIC_API_KEY not found. Check your .env file.")

TEST_EMAIL_ADDRESS = os.getenv("TEST_EMAIL_ADDRESS", "")

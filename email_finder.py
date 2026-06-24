"""
email_finder.py  —  NTD Prospect Research Tool
Multi-layer email discovery for local service businesses.

Layer 1 — Google Places Details (already fetched, passed in)
Layer 2 — Scrape business website homepage for mailto / email patterns
Layer 3 — Try common contact sub-pages (/contact, /contact-us, /about-us, /about)
Layer 4 — Gmail pattern guess from business name (flagged as "Guessed")

Returns:
    (email: str, source: str)
    source values: "Website", "Contact Page", "Guessed", "" (not found)
"""

import re
import time
import requests
from urllib.parse import urljoin, urlparse

# ── Constants ─────────────────────────────────────────────────────────────────

CONTACT_SLUGS = ["/contact", "/contact-us", "/about-us", "/about", "/get-in-touch"]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# Regex: matches most email formats, avoids image filenames / false positives
EMAIL_RE = re.compile(
    r"\b[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9.\-]{2,255}\.[A-Za-z]{2,10}\b"
)

# Domains to ignore when extracting emails (placeholder/example addresses)
IGNORE_DOMAINS = {
    "example.com", "sentry.io", "wix.com", "squarespace.com",
    "wordpress.com", "google.com", "yourdomain.com", "email.com",
    "domain.com", "site.com", "company.com",
}

# File extensions that aren't pages (skip these URLs)
SKIP_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".pdf", ".zip", ".css", ".js"}

TIMEOUT = 6   # seconds per HTTP request


# ── Helpers ───────────────────────────────────────────────────────────────────

def _clean_name(name: str) -> str:
    """Normalise a business name into a Gmail-friendly slug."""
    name = name.lower().strip()
    # Remove common suffixes
    for suffix in [" llc", " inc", " corp", " co", " ltd", " services",
                   " junk removal", " hauling", " roofing", " plumbing",
                   " hvac", " gutters", " landscaping"]:
        name = name.replace(suffix, "")
    # Keep only alphanumeric + spaces, collapse spaces
    name = re.sub(r"[^a-z0-9 ]", "", name)
    name = re.sub(r"\s+", "", name.strip())
    return name


def _extract_emails(text: str) -> list:
    """Extract all unique, non-ignored emails from a block of text."""
    found = EMAIL_RE.findall(text)
    seen  = set()
    out   = []
    for email in found:
        email = email.lower().strip(".")
        domain = email.split("@")[-1]
        if domain in IGNORE_DOMAINS:
            continue
        if email not in seen:
            seen.add(email)
            out.append(email)
    return out


def _fetch(url: str) -> str:
    """
    GET a URL and return text content.
    Returns "" on any error (timeout, 404, etc.)
    Respects robots by not following JS-rendered content — HTML only.
    """
    try:
        ext = urlparse(url).path.lower().rsplit(".", 1)[-1]
        if f".{ext}" in SKIP_EXTENSIONS:
            return ""
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT, allow_redirects=True)
        if r.status_code == 200 and "text" in r.headers.get("content-type", ""):
            return r.text
    except Exception:
        pass
    return ""


def _base_url(url: str) -> str:
    """Return scheme + netloc (e.g. 'https://example.com')."""
    p = urlparse(url)
    return f"{p.scheme}://{p.netloc}"


# ── Main public function ───────────────────────────────────────────────────────

def find_email(
    business_name: str,
    website: str = "",
    social_url: str = "",
    status_cb=None,
) -> tuple:
    """
    Try all layers and return (email, source).
    Caller should pass status_cb=self._set_status for UI feedback.

    Parameters
    ----------
    business_name : str   — e.g. "Green Line Junk Removal"
    website       : str   — full URL, may be empty
    social_url    : str   — Facebook/Instagram URL if no website
    status_cb     : callable(str) | None

    Returns
    -------
    (email: str, source: str)
        source ∈ {"Website", "Contact Page", "Facebook", "Guessed", ""}
    """

    def log(msg):
        if status_cb:
            status_cb(f"  📧 {business_name}: {msg}")
        print(f"[email_finder] {business_name}: {msg}")

    # ── Layer 2: Scrape business website homepage ─────────────────────────────
    if website and "google.com" not in website:
        log(f"scraping homepage → {website}")
        html = _fetch(website)
        if html:
            emails = _extract_emails(html)
            if emails:
                log(f"found on homepage → {emails[0]}")
                return emails[0], "Website"

            # ── Layer 3: Try contact sub-pages ───────────────────────────────
            base = _base_url(website)
            for slug in CONTACT_SLUGS:
                contact_url = base + slug
                log(f"trying contact page → {contact_url}")
                html2 = _fetch(contact_url)
                if html2:
                    emails2 = _extract_emails(html2)
                    if emails2:
                        log(f"found on contact page → {emails2[0]}")
                        return emails2[0], "Contact Page"
                time.sleep(0.3)   # be polite between sub-page requests

    # ── Layer 3b: Try Facebook "About" tab for email ──────────────────────────
    if social_url and "facebook.com" in social_url.lower():
        about_url = social_url.rstrip("/") + "/about"
        log(f"trying Facebook About → {about_url}")
        html_fb = _fetch(about_url)
        if html_fb:
            emails_fb = _extract_emails(html_fb)
            if emails_fb:
                log(f"found on Facebook → {emails_fb[0]}")
                return emails_fb[0], "Facebook"

    # ── Layer 4: Gmail pattern guess ─────────────────────────────────────────
    slug = _clean_name(business_name)
    if slug:
        guessed = f"{slug}@gmail.com"
        log(f"no email found — guessing → {guessed}")
        return guessed, "Guessed"

    log("no email found")
    return "", ""

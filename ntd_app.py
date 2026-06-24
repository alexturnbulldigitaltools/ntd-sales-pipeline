#!/usr/bin/env python3
"""
NTD Sales Pipeline v2.0
Clean sidebar UI · NTD brand design system · Phase A (Prospects tab)
"""

import config
import tkinter as tk
from tkinter import ttk, messagebox
import requests
import csv
import json
import threading
import os
import time
import webbrowser
from datetime import datetime
from email_finder import find_email

try:
    import gmail_sender
    GMAIL_AVAILABLE = True
except ImportError:
    GMAIL_AVAILABLE = False

try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

# ── Paths ──────────────────────────────────────────────────────────────────────
API_KEY    = config.GOOGLE_API_KEY
_HERE      = os.path.dirname(os.path.abspath(__file__))
EXPORTS    = os.path.join(_HERE, "Exports")
LOGO_PATH  = os.path.join(_HERE, "logo.png")
CACHE_FILE    = os.path.join(os.path.dirname(os.path.abspath(__file__)), "search_cache.json")
PIPELINE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pipeline_data.json")
SEND_LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "send_log.csv")
DAILY_LIMIT   = 30

PIPELINE_STAGES = [
    "Not Contacted",
    "Email 1 Sent",
    "Awaiting Reply",
    "Email 2 Sent",
    "Awaiting Reply #2",
    "Call Due",
    "Demo Booked",
    "Final Meeting",
    "Closed",
    "Not Interested",
]

# ── Design system ──────────────────────────────────────────────────────────────
C = {
    "BG":         "#F8F9FB",
    "SIDEBAR":    "#0D1B2A",
    "ACCENT":     "#2B7FE0",
    "ACCENT_H":   "#1A6FD0",
    "TEXT":       "#1A1A2E",
    "TEXT2":      "#6B7280",
    "ON_DARK":    "#FFFFFF",
    "MUTED":      "#CBD5E1",
    "SUCCESS":    "#16A34A",
    "WARNING":    "#D97706",
    "DANGER":     "#DC2626",
    "BORDER":     "#E2E8F0",
    "ROW_ALT":    "#F1F5F9",
    "WHITE":      "#FFFFFF",
    "NAV_ACTIVE": "#1C3A5C",
    "NAV_HOVER":  "#162032",
    "SIDEBAR_SEP":"#1E3A5F",
    "SEL_ROW":    "#DBEAFE",
}

FONT_FAMILY = "-apple-system"

# ── Data constants ─────────────────────────────────────────────────────────────
INDUSTRIES = ["Junk Removal", "Roofing", "Plumbing", "HVAC", "Gutters", "Landscaping"]

INDUSTRY_KEYWORDS = {
    "Junk Removal":  ["junk removal", "junk hauling", "trash removal", "waste removal", "debris removal"],
    "Roofing":       ["roofing", "roofer", "roof repair", "roof replacement"],
    "Plumbing":      ["plumbing", "plumber", "drain cleaning", "pipe repair"],
    "HVAC":          ["hvac", "air conditioning", "heating cooling", "ac repair", "furnace repair"],
    "Gutters":       ["gutters", "gutter installation", "gutter cleaning", "gutter repair"],
    "Landscaping":   ["landscaping", "lawn care", "lawn service", "yard maintenance", "landscape design"],
}

CITIES = [
    "Middletown NY", "Newburgh NY", "Highland NY", "Kingston NY",
    "Monticello NY", "Fishkill NY", "Poughkeepsie NY",
]

SOCIAL_DOMAINS = {
    "facebook.com": "Facebook", "instagram.com": "Instagram",
    "twitter.com":  "Twitter",  "x.com":         "Twitter",
    "linkedin.com": "LinkedIn", "tiktok.com":    "TikTok",
    "yelp.com":     "Yelp",     "youtube.com":   "YouTube",
}

FRANCHISE_DOMAINS = {
    "mrrooter.com", "servpro.com", "angi.com", "homeadvisor.com",
    "thumbtack.com", "servicemaster.com", "stanleysteemer.com",
    "1800gotjunk.com", "junkluggers.com", "terminix.com",
    "orkin.com", "rentacenter.com", "jimsgroup.com",
}

FRANCHISE_KEYWORDS = [
    "mr. rooter", "mr rooter", "servpro", "stanley steemer",
    "1-800-got-junk", "1800 got junk", "junk luggers", "junkluggers",
    "service master", "servicemaster", "angi", "home advisor", "franchise",
]

# Full column list — used for CSV export and internal row storage
ALL_COLUMNS = (
    "Business Name", "Industry", "Phone", "Email", "Social",
    "Website", "Website Status", "Address", "City",
    "GBP Review Count", "GBP Rating", "GBP Photo Count",
    "GBP Quality", "Franchise Flag",
    "Priority", "Outreach Date", "Status", "Notes",
)
COL_IDX = {col: i for i, col in enumerate(ALL_COLUMNS)}

# Table display columns (subset of ALL_COLUMNS shown in the UI)
TABLE_COLS = (
    "Business Name", "Industry", "Phone", "Email",
    "Website Status", "GBP Quality", "GBP Reviews", "City", "Notes",
)
TABLE_WIDTHS = {
    "Business Name": 200, "Industry": 90,  "Phone": 110,
    "Email": 190, "Website Status": 120,   "GBP Quality": 115,
    "GBP Reviews": 95,    "City": 90,      "Notes": 150,
}
# Map each table display column → index in ALL_COLUMNS row tuple
DISPLAY_IDX = {
    "Business Name": COL_IDX["Business Name"],
    "Industry":      COL_IDX["Industry"],
    "Phone":         COL_IDX["Phone"],
    "Email":         COL_IDX["Email"],
    "Website Status":COL_IDX["Website Status"],
    "GBP Quality":   COL_IDX["GBP Quality"],
    "GBP Reviews":   COL_IDX["GBP Review Count"],
    "City":          COL_IDX["City"],
    "Notes":         COL_IDX["Notes"],
}

# ── Cache helpers ──────────────────────────────────────────────────────────────

def load_cache() -> set:
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE) as f:
                return set(json.load(f).get("seen_ids", []))
        except Exception:
            pass
    return set()

def save_cache(seen_ids: set):
    try:
        with open(CACHE_FILE, "w") as f:
            json.dump({"seen_ids": list(seen_ids)}, f)
    except Exception as exc:
        print(f"[cache] {exc}")

def load_pipeline() -> list:
    if os.path.exists(PIPELINE_FILE):
        try:
            with open(PIPELINE_FILE) as f:
                return json.load(f).get("cards", [])
        except Exception:
            pass
    return []

def save_pipeline(cards: list):
    try:
        with open(PIPELINE_FILE, "w") as f:
            json.dump({"cards": cards}, f, indent=2)
    except Exception as exc:
        print(f"[pipeline] {exc}")

# ── Social detection ───────────────────────────────────────────────────────────

def detect_social(url: str):
    if not url:
        return "", ""
    u = url.lower()
    for domain, name in SOCIAL_DOMAINS.items():
        if domain in u:
            return name, url
    return "", ""

# ── Google Places API ──────────────────────────────────────────────────────────

_GEOCODE_CACHE: dict = {}

def geocode_city(city: str) -> tuple:
    if city in _GEOCODE_CACHE:
        return _GEOCODE_CACHE[city]
    try:
        r = requests.get("https://maps.googleapis.com/maps/api/geocode/json",
                         params={"address": city, "key": API_KEY}, timeout=10)
        data = r.json()
    except Exception as exc:
        raise RuntimeError(f"Network error ({exc})") from exc
    status = data.get("status", "")
    if status == "ZERO_RESULTS":
        raise RuntimeError(f"City not found: '{city}'")
    if status == "OVER_QUERY_LIMIT":
        raise RuntimeError("API rate limit — try again in a minute")
    if status == "REQUEST_DENIED":
        raise RuntimeError(f"API key error: {data.get('error_message', '')}")
    if status != "OK":
        raise RuntimeError(f"Geocoding error ({status})")
    loc = data["results"][0]["geometry"]["location"]
    coords = (loc["lat"], loc["lng"])
    _GEOCODE_CACHE[city] = coords
    return coords

def nearby_search(lat: float, lng: float, keyword: str,
                  max_results: int = 40, status_cb=None) -> list:
    url     = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
    results = []
    params  = {"location": f"{lat},{lng}", "radius": 40000,
               "keyword": keyword, "key": API_KEY}
    page    = 0
    while page < 3:
        page += 1
        if status_cb:
            status_cb(f"'{keyword}' page {page}/3…")
        try:
            r    = requests.get(url, params=params, timeout=10)
            data = r.json()
        except Exception as exc:
            raise RuntimeError(f"Network error ({exc})") from exc
        status = data.get("status", "")
        if status == "ZERO_RESULTS":
            break
        if status == "OVER_QUERY_LIMIT":
            raise RuntimeError("API rate limit — try again in a minute")
        if status == "REQUEST_DENIED":
            raise RuntimeError(f"API key error: {data.get('error_message', '')}")
        if status != "OK":
            raise RuntimeError(f"Places API error ({status})")
        page_results = data.get("results", [])
        results.extend(page_results)
        token = data.get("next_page_token")
        if not token or len(results) >= max_results:
            break
        time.sleep(2)
        params = {"pagetoken": token, "key": API_KEY}
    return results

def places_text_search(query: str, max_results: int = 60, status_cb=None) -> list:
    url      = "https://maps.googleapis.com/maps/api/place/textsearch/json"
    results  = []
    params   = {"query": query, "key": API_KEY}
    max_pages = min(3, -(-max_results // 20))
    page      = 0
    while page < max_pages:
        page += 1
        try:
            r    = requests.get(url, params=params, timeout=10)
            data = r.json()
        except Exception as exc:
            raise RuntimeError(f"Network error ({exc})") from exc
        status = data.get("status", "")
        if status == "ZERO_RESULTS":
            break
        if status == "OVER_QUERY_LIMIT":
            raise RuntimeError("API rate limit — try again in a minute")
        if status == "REQUEST_DENIED":
            raise RuntimeError(f"API key error: {data.get('error_message', '')}")
        if status != "OK":
            raise RuntimeError(f"Places API error ({status})")
        results.extend(data.get("results", []))
        token = data.get("next_page_token")
        if not token or len(results) >= max_results:
            break
        time.sleep(2)
        params = {"pagetoken": token, "key": API_KEY}
    return results[:max_results]

def nearby_search_with_fallback(city: str, industry: str,
                                max_results: int = 40, status_cb=None):
    keywords = INDUSTRY_KEYWORDS.get(industry, [industry.lower()])
    try:
        lat, lng = geocode_city(city)
        seen_pids: dict = {}
        seen_keys: dict = {}
        keywords_with_hits = []
        keyword_counts: dict = {}
        for keyword in keywords:
            try:
                res   = nearby_search(lat, lng, keyword, max_results, status_cb)
                added = 0
                for r in res:
                    pid = r.get("place_id", "")
                    if pid:
                        if pid not in seen_pids:
                            seen_pids[pid] = r; added += 1
                    else:
                        key = (r.get("name","").lower(), r.get("vicinity","").lower())
                        if key not in seen_keys:
                            seen_keys[key] = r; added += 1
                keyword_counts[keyword] = added
                if res:
                    keywords_with_hits.append(keyword)
                if status_cb:
                    status_cb(f"'{keyword}': {added} new unique (total {len(seen_pids)+len(seen_keys)})")
            except RuntimeError as exc:
                msg = str(exc)
                if "rate limit" in msg.lower() or "api key" in msg.lower():
                    raise
                continue
        combined = list(seen_pids.values()) + list(seen_keys.values())
        if combined:
            kw_label = " + ".join(keywords_with_hits) if keywords_with_hits else keywords[0]
            return combined[:max_results], kw_label
    except RuntimeError as geo_exc:
        if status_cb:
            status_cb("Geocoding unavailable, switching to text search…")
        print(f"[geocode] {geo_exc}")
    # Text search fallback
    seen_pids_ts: dict = {}
    keywords_with_hits_ts = []
    for keyword in keywords:
        query = f"{keyword} in {city}"
        try:
            res   = places_text_search(query, max_results, status_cb)
            added = 0
            for r in res:
                pid = r.get("place_id", "")
                if pid and pid not in seen_pids_ts:
                    seen_pids_ts[pid] = r; added += 1
            if res:
                keywords_with_hits_ts.append(keyword)
        except RuntimeError as exc:
            msg = str(exc)
            if "rate limit" in msg.lower() or "api key" in msg.lower():
                raise
            continue
    combined_ts = list(seen_pids_ts.values())
    if combined_ts:
        kw_label = " + ".join(keywords_with_hits_ts) if keywords_with_hits_ts else keywords[0]
        return combined_ts[:max_results], kw_label
    return [], keywords[0]

def places_search_with_fallback(base_query: str):
    fallbacks = [
        base_query,
        base_query.replace(" in ", " "),
        base_query.replace(" in ", " near "),
        base_query + " services",
        base_query + " contractor",
    ]
    for query in fallbacks:
        try:
            res = places_text_search(query)
            if res:
                return res, query
        except RuntimeError:
            continue
    return [], base_query

def place_details(place_id: str) -> dict:
    url    = "https://maps.googleapis.com/maps/api/place/details/json"
    params = {
        "place_id": place_id,
        "fields": ("name,formatted_address,formatted_phone_number,"
                   "international_phone_number,website,url,"
                   "rating,user_ratings_total,business_status,photos"),
        "key": API_KEY,
    }
    try:
        r    = requests.get(url, params=params, timeout=10)
        data = r.json()
        if data.get("status") == "OK":
            return data.get("result", {})
        return {}
    except Exception:
        return {}

# ── Validation & enrichment ────────────────────────────────────────────────────

def validate_email(email: str) -> tuple:
    if not email:
        return "", ""
    e = email.strip().lower()
    INVALID_IMAGE_EXTS = (".webp", ".png", ".jpg", ".jpeg", ".gif", ".pdf", ".svg")
    INVALID_KEYWORDS   = ("mymail", "example", "test", "noreply", "no-reply",
                          "donotreply", "info@mailservice", "user@", "name@",
                          "email@", "your@")
    VALID_TLDS         = (".com", ".net", ".org", ".co", ".io", ".biz", ".us",
                          ".info", ".expert", ".pro", ".services", ".solutions",
                          ".contractors", ".construction", ".plumbing", ".tech")
    if e.count("@") != 1:
        return "", "⚠️ Invalid email removed"
    local, domain = e.split("@")
    if " " in e or "." not in domain:
        return "", "⚠️ Invalid email removed"
    if any(e.endswith(ext) for ext in INVALID_IMAGE_EXTS):
        return "", "⚠️ Invalid email removed"
    if any(kw in e for kw in INVALID_KEYWORDS):
        return "", "⚠️ Invalid email removed"
    if not any(domain.endswith(tld) for tld in VALID_TLDS):
        return "", "⚠️ Invalid email removed"
    return email.strip(), ""

def detect_franchise(business_name: str, website: str) -> str:
    name_lower = business_name.lower()
    url_lower  = website.lower() if website else ""
    for kw in FRANCHISE_KEYWORDS:
        if kw in name_lower:
            return "⚠️ Franchise — skip email"
    for domain in FRANCHISE_DOMAINS:
        if domain in url_lower:
            return "⚠️ Franchise — skip email"
    return ""

def gbp_quality_score(review_count, rating, photo_count) -> str:
    try:
        reviews = int(review_count)
    except (ValueError, TypeError):
        reviews = 0
    try:
        stars = float(rating)
    except (ValueError, TypeError):
        stars = 0.0
    try:
        photos = int(photo_count)
    except (ValueError, TypeError):
        photos = 0
    if reviews >= 50 and stars >= 4.0 and photos > 0:
        return "🟢 Strong GBP"
    if reviews >= 10 and stars >= 4.0 and photos > 0:
        return "🟡 Average GBP"
    return "🔴 Weak GBP"

def build_prospect(detail: dict, industry: str = "", city: str = "",
                   place_id: str = "", status_cb=None) -> dict:
    gbp_url  = f"https://www.google.com/maps/place/?q=place_id:{place_id}" if place_id else ""
    website  = detail.get("website", "").strip()
    if not website:
        alt = detail.get("url", "").strip()
        if alt and "google.com" not in alt.lower():
            website = alt
    if website and not website.lower().startswith("http"):
        website = "https://" + website

    social_name, social_url = detect_social(website)
    if social_name:
        website_status = "Social Only"
        actual_website = ""
    else:
        website_status = "Has Website" if website else "No Website"
        actual_website = website

    business_name = detail.get("name", "")
    email, email_source = find_email(
        business_name=business_name,
        website=actual_website,
        social_url=social_url if social_name else "",
        status_cb=status_cb,
    )

    review_count = detail.get("user_ratings_total", "Unknown")
    rating       = detail.get("rating", "Unknown")
    photos       = detail.get("photos", [])
    photo_count  = len(photos) if isinstance(photos, list) else "Unknown"

    email, validation_warning = validate_email(email)
    franchise_flag = detect_franchise(business_name, actual_website)

    notes = ""
    if validation_warning:
        notes = validation_warning
    elif email_source == "Guessed":
        notes = "⚠️ Email guessed (not verified)"
    elif email_source in ("Website", "Contact Page", "Facebook"):
        notes = f"✅ Email found via {email_source}"

    row = (
        business_name,
        industry,
        detail.get("formatted_phone_number", ""),
        email,
        social_name,
        actual_website,
        website_status,
        detail.get("formatted_address", ""),
        city,
        review_count,
        rating,
        photo_count,
        gbp_quality_score(review_count, rating, photo_count),
        franchise_flag,
        "",  # Priority
        "",  # Outreach Date
        "",  # Status
        notes,
    )
    return {"row": row, "gbp_url": gbp_url, "social_url": social_url,
            "website": actual_website}

def not_found_prospect(name: str) -> dict:
    row = (
        name, "", "", "", "", "",
        "Not Found", "", "", "Unknown", "Unknown", "Unknown",
        "", "", "", "", "", "Not found in Google Places",
    )
    return {"row": row, "gbp_url": "", "social_url": "", "website": ""}

# ── Placeholder check ─────────────────────────────────────────────────────────

def check_placeholders(text: str) -> bool:
    import re
    return bool(re.search(r'\[.+?\]|\{.+?\}', text))


# ── Email generator ────────────────────────────────────────────────────────────

def generate_email(business_name, industry, city, website_url,
                   website_status, gbp_quality, gbp_reviews, email_address):
    import anthropic, re

    # Fetch website text if available
    website_text = ""
    if website_url:
        try:
            r = requests.get(website_url, timeout=8,
                             headers={"User-Agent": "Mozilla/5.0"})
            raw = r.text
            raw = re.sub(r"<style[^>]*>.*?</style>", " ", raw, flags=re.S)
            raw = re.sub(r"<script[^>]*>.*?</script>", " ", raw, flags=re.S)
            raw = re.sub(r"<[^>]+>", " ", raw)
            raw = re.sub(r"\s+", " ", raw).strip()
            website_text = raw[:800]
        except Exception:
            pass

    # Build angle based on website status
    if website_status == "Has Website":
        angle = (
            "Pitch: Google Ads management\n"
            "Angle: They have a website and local presence but are likely missing calls "
            "because they aren't showing up at the top of Google search results when customers "
            "are actively searching. Reference their GBP strength or weakness as supporting evidence.\n"
            "Do NOT mention any pricing or dollar amounts."
        )
    elif website_status == "No Website":
        angle = (
            "Pitch: Website build + local SEO\n"
            "Angle: Their competitors have websites and are capturing all the online searches. "
            "They are invisible online and losing jobs every day because of it.\n"
            "Do NOT mention any pricing or dollar amounts."
        )
    else:
        angle = (
            "Pitch: Website build + local SEO\n"
            "Angle: Having only a Facebook page means they are completely dependent on one platform "
            "they don't own. A real website gives them a permanent online presence they control.\n"
            "Do NOT mention any pricing or dollar amounts."
        )

    web_section = ""
    if website_text:
        web_section = f"\nWebsite content (first 800 chars):\n{website_text}\n"

    user_prompt = (
        f"Write a cold email for this prospect:\n\n"
        f"Business: {business_name}\n"
        f"Industry: {industry}\n"
        f"City: {city}\n"
        f"Website status: {website_status}\n"
        f"GBP quality: {gbp_quality}\n"
        f"GBP review count: {gbp_reviews}\n"
        f"{web_section}\n"
        f"{angle}\n\n"
        "Write the email now. Start with 'Subject:' on the first line. "
        "Never mention pricing, costs, or any dollar amounts anywhere in the email."
    )

    system_prompt = (
        "You are an expert cold email copywriter for Next Tier Digital, a digital marketing "
        "agency specializing in Google Ads and local SEO for local service businesses.\n\n"
        "You write cold emails following these principles:\n"
        "- Open with a hook that implies you already checked their Google presence specifically. "
        "Something like: 'We checked, and [Business Name] isn't showing up at the top when someone "
        "in [City] searches for [Industry] services — and that's where the calls are coming from.' "
        "Make it feel like you did this research specifically for them, not a generic observation. "
        "The prospect should feel like you looked them up personally before reaching out. "
        "Never start with 'I' as the first word. Never use 'We checked' as the literal opening — "
        "vary the phrasing while keeping the same implication of prior research.\n"
        "- Frame a concrete problem in terms of calls and customers they are missing right now "
        "— never mention pricing, dollar amounts, or service costs of any kind\n"
        "- Make a bold, specific promise tied to a real outcome\n"
        "- Reference a relevant result from a similar client where possible (use plausible but "
        "realistic numbers — phone calls, leads, or jobs booked, never revenue or dollar figures)\n"
        "- End with a low-friction CTA — not 'book a call', something like "
        "'worth a quick 10 minute conversation?'\n"
        "- No fluff, no 'I hope this email finds you well'\n"
        "- Never open with a greeting like 'Hi', 'Hello', or 'Dear'. Never use [First Name], [Name], "
        "or any placeholder for a person's name. We do not have the recipient's first name. "
        "Start the email directly with the hook about their business.\n"
        "- Never start with 'I' as the first word\n"
        "- Never mention pricing, costs, fees, dollars, or any monetary amounts anywhere in the email\n"
        "- 200-250 words maximum, not including signature\n"
        "- Subject line included at the top, labeled 'Subject:'\n"
        "- Plain text only, no markdown, no bullet points in the email body\n"
        "- No HTML tags anywhere in the email, including the signature\n\n"
        "End every email with this exact signature on its own line, no variations:\n\n"
        "Alex Turnbull | Founder, Next Tier Digital | nexttierdigital.com\n\n"
        "No HTML. No line breaks between the parts. One single line exactly as shown above."
    )

    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )
    result = message.content[0].text.strip()
    time.sleep(2)
    return result

# ── Main application ───────────────────────────────────────────────────────────

class NTDApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Next Tier Digital — Sales Pipeline")
        self.geometry("1200x800")
        self.resizable(False, False)
        self.configure(bg=C["SIDEBAR"])
        self._center_window()

        # State
        self._rows: list     = []          # full row tuples (ALL_COLUMNS)
        self._links: dict    = {}          # item_id → {gbp_url, social_url, website}
        self._logo_img       = None
        self._stop_flag      = False
        self._seen_ids       = load_cache()
        self._search_mode    = tk.StringVar(value="Auto")
        self._approved_today = 0
        self._progress_anim  = False

        # Send tracking
        self._sent_today  = 0
        self._send_date   = datetime.now().strftime("%Y-%m-%d")

        # Pipeline state
        self._pipeline_cards:      list = load_pipeline()
        self._stage_card_frames:   dict = {}
        self._stage_count_labels:  dict = {}

        # Email tab state
        self._email_queue:       list = []
        self._email_statuses:    dict = {}
        self._email_bodies:      dict = {}
        self._email_subjects:    dict = {}
        self._current_eq_idx          = None
        self._queue_item_frames: list = []

        self._build_styles()
        self._build_layout()

    def _center_window(self):
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x  = (sw - 1200) // 2
        y  = (sh - 800)  // 2
        self.geometry(f"1200x800+{x}+{y}")

    # ── ttk styles ────────────────────────────────────────────────────────────

    def _build_styles(self):
        s = ttk.Style(self)
        s.theme_use("clam")

        s.configure("Treeview",
                    background=C["WHITE"],
                    fieldbackground=C["WHITE"],
                    foreground=C["TEXT"],
                    rowheight=36,
                    font=(FONT_FAMILY, 13),
                    borderwidth=0,
                    relief="flat")
        s.configure("Treeview.Heading",
                    background=C["ROW_ALT"],
                    foreground=C["TEXT2"],
                    font=(FONT_FAMILY, 11, "bold"),
                    relief="flat",
                    padding=[8, 6])
        s.map("Treeview",
              background=[("selected", C["SEL_ROW"])],
              foreground=[("selected", C["TEXT"])])
        s.map("Treeview.Heading",
              background=[("active", C["BORDER"])])

        s.configure("TScrollbar",
                    background=C["BG"],
                    troughcolor=C["BG"],
                    arrowcolor=C["TEXT2"],
                    borderwidth=0)
        s.configure("TProgressbar",
                    troughcolor=C["BG"],
                    background=C["ACCENT"],
                    thickness=4)
        s.configure("TCombobox",
                    fieldbackground=C["WHITE"],
                    background=C["WHITE"],
                    foreground=C["TEXT"],
                    arrowcolor=C["TEXT2"],
                    bordercolor=C["BORDER"],
                    lightcolor=C["WHITE"],
                    darkcolor=C["WHITE"])
        s.map("TCombobox",
              fieldbackground=[("readonly", C["WHITE"])],
              selectbackground=[("readonly", C["WHITE"])],
              selectforeground=[("readonly", C["TEXT"])])

    # ── Layout skeleton ───────────────────────────────────────────────────────

    def _build_layout(self):
        # Sidebar (220px left)
        self._sidebar = tk.Frame(self, bg=C["SIDEBAR"], width=220)
        self._sidebar.pack(side="left", fill="y")
        self._sidebar.pack_propagate(False)

        # Right column: content + status bar
        right = tk.Frame(self, bg=C["BG"])
        right.pack(side="left", fill="both", expand=True)

        # Content area (fills all but 32px status bar)
        self._content = tk.Frame(right, bg=C["BG"])
        self._content.pack(fill="both", expand=True)

        # Status bar (32px)
        self._build_status_bar(right)

        # Build sidebar contents
        self._build_sidebar()

        # Build tab frames (stacked, show/hide)
        self._tab_frames = {}
        self._build_prospects_tab()
        self._build_emails_tab()
        self._build_pipeline_tab()
        self._build_placeholder_tab("Settings",  "⚙️",  "Settings")

        # Show Prospects by default
        self._show_tab("Prospects")

    # ── Sidebar ───────────────────────────────────────────────────────────────

    def _build_sidebar(self):
        sb = self._sidebar

        # Logo area (80px)
        logo_area = tk.Frame(sb, bg=C["SIDEBAR"], height=80)
        logo_area.pack(fill="x")
        logo_area.pack_propagate(False)
        self._load_logo(logo_area)

        # "WORKSPACE" label
        tk.Label(sb, text="WORKSPACE", bg=C["SIDEBAR"], fg=C["TEXT2"],
                 font=(FONT_FAMILY, 10), anchor="w").pack(
                     fill="x", padx=16, pady=(20, 4))

        # Nav items
        self._nav_btns = {}
        nav_items = [
            ("Prospects", "🔍"),
            ("Emails",    "✉️"),
            ("Pipeline",  "📊"),
            ("Settings",  "⚙️"),
        ]
        for label, icon in nav_items:
            self._nav_btns[label] = self._make_nav_item(sb, label, icon)

        # Bottom: separator + version
        bottom = tk.Frame(sb, bg=C["SIDEBAR"])
        bottom.pack(side="bottom", fill="x", pady=(0, 16))
        tk.Frame(bottom, bg=C["SIDEBAR_SEP"], height=1).pack(fill="x", pady=(0, 8))
        tk.Label(bottom, text="v2.0 · Next Tier Digital",
                 bg=C["SIDEBAR"], fg="#4A6080",
                 font=(FONT_FAMILY, 11)).pack()

    def _make_nav_item(self, parent, label: str, icon: str) -> tk.Frame:
        frame = tk.Frame(parent, bg=C["SIDEBAR"], height=48, cursor="hand2")
        frame.pack(fill="x")
        frame.pack_propagate(False)

        inner = tk.Frame(frame, bg=C["SIDEBAR"])
        inner.place(relx=0, rely=0, relwidth=1, relheight=1)

        accent_bar = tk.Frame(inner, bg=C["SIDEBAR"], width=3)
        accent_bar.pack(side="left", fill="y")

        tk.Label(inner, text=f"  {icon}  {label}",
                 bg=C["SIDEBAR"], fg=C["MUTED"],
                 font=(FONT_FAMILY, 14), anchor="w").pack(
                     side="left", fill="both", expand=True)

        def on_enter(e, f=inner, b=accent_bar):
            if self._active_tab != label:
                f.configure(bg=C["NAV_HOVER"])
                b.configure(bg=C["NAV_HOVER"])
                for w in f.winfo_children():
                    if isinstance(w, tk.Label):
                        w.configure(bg=C["NAV_HOVER"], fg=C["ON_DARK"])

        def on_leave(e, f=inner, b=accent_bar):
            if self._active_tab != label:
                f.configure(bg=C["SIDEBAR"])
                b.configure(bg=C["SIDEBAR"])
                for w in f.winfo_children():
                    if isinstance(w, tk.Label):
                        w.configure(bg=C["SIDEBAR"], fg=C["MUTED"])

        def on_click(e, lbl=label):
            self._nav_click(lbl)

        for widget in [frame, inner, accent_bar] + list(inner.winfo_children()):
            widget.bind("<Enter>", on_enter)
            widget.bind("<Leave>", on_leave)
            widget.bind("<Button-1>", on_click)

        frame._inner = inner
        frame._bar   = accent_bar
        return frame

    def _active_tab_set_style(self, label: str):
        for lbl, frame in self._nav_btns.items():
            inner = frame._inner
            bar   = frame._bar
            if lbl == label:
                inner.configure(bg=C["NAV_ACTIVE"])
                bar.configure(bg=C["ACCENT"])
                for w in inner.winfo_children():
                    if isinstance(w, tk.Label):
                        w.configure(bg=C["NAV_ACTIVE"], fg=C["ON_DARK"])
            else:
                inner.configure(bg=C["SIDEBAR"])
                bar.configure(bg=C["SIDEBAR"])
                for w in inner.winfo_children():
                    if isinstance(w, tk.Label):
                        w.configure(bg=C["SIDEBAR"], fg=C["MUTED"])

    def _nav_click(self, label: str):
        if label in ("Prospects", "Emails", "Pipeline"):
            self._show_tab(label)
        else:
            self._show_tab(label)
            self._set_status(f"{label} coming in Phase B — July 2025")

    def _show_tab(self, label: str):
        self._active_tab = label
        for lbl, frame in self._tab_frames.items():
            if lbl == label:
                frame.pack(fill="both", expand=True)
            else:
                frame.pack_forget()
        self._active_tab_set_style(label)

    # ── Logo ──────────────────────────────────────────────────────────────────

    def _load_logo(self, parent):
        if PIL_AVAILABLE:
            try:
                img = Image.open(LOGO_PATH).convert("RGBA")
                img.thumbnail((160, 50), Image.LANCZOS)
                self._logo_img = ImageTk.PhotoImage(img)
                tk.Label(parent, image=self._logo_img,
                         bg=C["SIDEBAR"]).place(relx=0.5, rely=0.5, anchor="center")
                return
            except Exception:
                pass
        tk.Label(parent, text="NTD", bg=C["SIDEBAR"], fg=C["ON_DARK"],
                 font=(FONT_FAMILY, 18, "bold")).place(relx=0.5, rely=0.5, anchor="center")

    # ── Status bar ────────────────────────────────────────────────────────────

    def _build_status_bar(self, parent):
        bar = tk.Frame(parent, bg=C["BG"], height=32,
                       highlightthickness=1,
                       highlightbackground=C["BORDER"],
                       highlightcolor=C["BORDER"])
        bar.pack(fill="x", side="bottom")
        bar.pack_propagate(False)

        self._status_left  = tk.StringVar(value="— prospects loaded · — email-ready · — approved today")
        self._status_right = tk.StringVar(value=datetime.now().strftime("%a, %b %-d %Y"))

        tk.Label(bar, textvariable=self._status_left,
                 bg=C["BG"], fg=C["TEXT2"],
                 font=(FONT_FAMILY, 12), anchor="w").pack(
                     side="left", padx=12)
        tk.Label(bar, textvariable=self._status_right,
                 bg=C["BG"], fg=C["TEXT2"],
                 font=(FONT_FAMILY, 12), anchor="e").pack(
                     side="right", padx=12)

    def _set_status(self, msg: str):
        self._status_left.set(msg)
        self.update_idletasks()

    def _update_counts(self):
        total      = len(self._rows)
        email_rdy  = sum(1 for r in self._rows if r[COL_IDX["Email"]])
        approved   = self._approved_today
        self._status_left.set(
            f"{total} prospects loaded · {email_rdy} email-ready · {approved} approved today"
        )

    # ── Placeholder tabs ──────────────────────────────────────────────────────

    def _build_placeholder_tab(self, name: str, icon: str, title: str):
        frame = tk.Frame(self._content, bg=C["BG"])
        self._tab_frames[name] = frame

        center = tk.Frame(frame, bg=C["BG"])
        center.place(relx=0.5, rely=0.45, anchor="center")

        tk.Label(center, text=icon, bg=C["BG"], fg=C["MUTED"],
                 font=(FONT_FAMILY, 48)).pack()
        tk.Label(center, text=title, bg=C["BG"], fg=C["TEXT"],
                 font=(FONT_FAMILY, 24, "bold")).pack(pady=(8, 4))
        tk.Label(center, text="Coming in Phase B — July 2025",
                 bg=C["BG"], fg=C["TEXT2"],
                 font=(FONT_FAMILY, 14)).pack()

        badge = tk.Label(center, text="  PLANNED  ",
                         bg=C["ACCENT"], fg=C["ON_DARK"],
                         font=(FONT_FAMILY, 11, "bold"))
        badge.pack(pady=(12, 0), ipadx=4, ipady=3)

    # ── Prospects tab ─────────────────────────────────────────────────────────

    def _build_prospects_tab(self):
        frame = tk.Frame(self._content, bg=C["BG"])
        self._tab_frames["Prospects"] = frame

        # A. Tab header bar (48px)
        self._build_tab_header(frame)

        # B. Search controls bar (56px)
        self._build_search_controls(frame)

        # Progress bar (4px, hidden until search runs)
        self._progress_bar = ttk.Progressbar(frame, mode="indeterminate",
                                              style="TProgressbar", length=980)
        # Not packed yet — shown during search

        # C. Results table
        self._build_results_table(frame)

    def _build_tab_header(self, parent):
        bar = tk.Frame(parent, bg=C["BG"], height=48,
                       highlightthickness=1,
                       highlightbackground=C["BORDER"],
                       highlightcolor=C["BORDER"])
        bar.pack(fill="x")
        bar.pack_propagate(False)

        tk.Label(bar, text="Prospects", bg=C["BG"], fg=C["TEXT"],
                 font=(FONT_FAMILY, 20, "bold")).pack(side="left", padx=24, pady=8)

        btn_frame = tk.Frame(bar, bg=C["BG"])
        btn_frame.pack(side="right", padx=24, pady=8)

        self._export_btn = tk.Button(
            btn_frame, text="Export CSV",
            bg=C["WHITE"], fg=C["ACCENT"],
            font=(FONT_FAMILY, 13, "bold"),
            relief="solid", bd=1,
            highlightbackground=C["ACCENT"],
            padx=12, pady=4, cursor="hand2",
            command=self._export)
        self._export_btn.pack(side="right")

        tk.Button(
            btn_frame, text="Send to Emails",
            bg=C["ACCENT"], fg=C["ON_DARK"],
            font=(FONT_FAMILY, 13, "bold"),
            relief="solid", bd=0,
            highlightbackground=C["ACCENT"],
            highlightthickness=1,
            padx=12, pady=4, cursor="hand2",
            command=self._send_to_emails).pack(side="right", padx=(0, 8))

        self._search_btn = tk.Button(
            btn_frame, text="Search",
            bg=C["ACCENT"], fg=C["ON_DARK"],
            font=(FONT_FAMILY, 13, "bold"),
            relief="solid", bd=0,
            highlightbackground=C["ACCENT"],
            highlightthickness=1,
            padx=12, pady=4, cursor="hand2",
            activebackground=C["ACCENT_H"],
            activeforeground=C["ON_DARK"],
            command=self._start_search)
        self._search_btn.bind("<Enter>", lambda e: self._search_btn.configure(bg=C["ACCENT_H"], highlightbackground=C["ACCENT_H"]))
        self._search_btn.bind("<Leave>", lambda e: self._search_btn.configure(bg=C["ACCENT"],   highlightbackground=C["ACCENT"]))
        self._search_btn.pack(side="right", padx=(0, 8))

    def _build_search_controls(self, parent):
        bar = tk.Frame(parent, bg=C["WHITE"], height=56,
                       highlightthickness=1,
                       highlightbackground=C["BORDER"],
                       highlightcolor=C["BORDER"])
        bar.pack(fill="x")
        bar.pack_propagate(False)

        inner = tk.Frame(bar, bg=C["WHITE"])
        inner.place(relx=0, rely=0, relwidth=1, relheight=1)

        def labeled(parent, label_text, widget_fn):
            col = tk.Frame(parent, bg=C["WHITE"])
            col.pack(side="left", padx=(24, 12), pady=6)
            tk.Label(col, text=label_text, bg=C["WHITE"], fg=C["TEXT2"],
                     font=(FONT_FAMILY, 11)).pack(anchor="w")
            widget_fn(col)
            return col

        # Industry dropdown
        self._industry_var = tk.StringVar(value=INDUSTRIES[2])  # default Plumbing
        def make_ind(p):
            cb = ttk.Combobox(p, textvariable=self._industry_var,
                               values=INDUSTRIES, state="readonly", width=14,
                               font=(FONT_FAMILY, 13))
            cb.pack()
        labeled(inner, "Industry", make_ind)

        # City dropdown
        self._city_var = tk.StringVar(value=CITIES[3])  # default Kingston NY
        def make_city(p):
            cb = ttk.Combobox(p, textvariable=self._city_var,
                               values=CITIES, state="readonly", width=16,
                               font=(FONT_FAMILY, 13))
            cb.pack()
        labeled(inner, "City", make_city)

        # Mode toggle
        mode_col = tk.Frame(inner, bg=C["WHITE"])
        mode_col.pack(side="left", padx=(0, 12), pady=6)
        tk.Label(mode_col, text="Mode", bg=C["WHITE"], fg=C["TEXT2"],
                 font=(FONT_FAMILY, 11)).pack(anchor="w")

        pill_frame = tk.Frame(mode_col, bg=C["WHITE"])
        pill_frame.pack()

        self._mode_auto_btn = tk.Button(
            pill_frame, text="Auto",
            bg=C["ACCENT"], fg=C["ON_DARK"],
            font=(FONT_FAMILY, 12, "bold"),
            relief="flat", bd=0, padx=10, pady=2, cursor="hand2",
            command=lambda: self._set_mode("Auto"))
        self._mode_auto_btn.pack(side="left")

        self._mode_man_btn = tk.Button(
            pill_frame, text="Manual",
            bg=C["ROW_ALT"], fg=C["TEXT2"],
            font=(FONT_FAMILY, 12),
            relief="flat", bd=0, padx=10, pady=2, cursor="hand2",
            command=lambda: self._set_mode("Manual"))
        self._mode_man_btn.pack(side="left")

        # Limit dropdown
        self._limit_var = tk.IntVar(value=20)
        def make_limit(p):
            cb = ttk.Combobox(p, textvariable=self._limit_var,
                               values=[5, 10, 20, 30, 60],
                               state="readonly", width=5,
                               font=(FONT_FAMILY, 13))
            cb.pack()
        labeled(inner, "Limit", make_limit)

        # Search All checkbox
        self._search_all_var = tk.BooleanVar(value=False)
        all_col = tk.Frame(inner, bg=C["WHITE"])
        all_col.pack(side="left", padx=(0, 12), pady=6)
        tk.Label(all_col, text=" ", bg=C["WHITE"],
                 font=(FONT_FAMILY, 11)).pack(anchor="w")
        tk.Checkbutton(all_col, text="Search All Industries",
                       variable=self._search_all_var,
                       bg=C["WHITE"], fg=C["TEXT"],
                       font=(FONT_FAMILY, 13),
                       activebackground=C["WHITE"],
                       cursor="hand2").pack()

        # Clear Results button (right side)
        clr_col = tk.Frame(inner, bg=C["WHITE"])
        clr_col.pack(side="right", padx=24, pady=6)
        tk.Label(clr_col, text=" ", bg=C["WHITE"],
                 font=(FONT_FAMILY, 11)).pack()
        tk.Button(clr_col, text="Clear Results",
                  bg=C["BG"], fg=C["TEXT2"],
                  font=(FONT_FAMILY, 12), relief="flat", bd=0,
                  padx=8, pady=2, cursor="hand2",
                  command=self._clear_results).pack()

    def _set_mode(self, mode: str):
        self._search_mode.set(mode)
        if mode == "Auto":
            self._mode_auto_btn.configure(bg=C["ACCENT"], fg=C["ON_DARK"],
                                          font=(FONT_FAMILY, 12, "bold"))
            self._mode_man_btn.configure(bg=C["ROW_ALT"], fg=C["TEXT2"],
                                         font=(FONT_FAMILY, 12))
        else:
            self._mode_man_btn.configure(bg=C["ACCENT"], fg=C["ON_DARK"],
                                         font=(FONT_FAMILY, 12, "bold"))
            self._mode_auto_btn.configure(bg=C["ROW_ALT"], fg=C["TEXT2"],
                                          font=(FONT_FAMILY, 12))

    def _build_results_table(self, parent):
        wrap = tk.Frame(parent, bg=C["BG"])
        wrap.pack(fill="both", expand=True)

        vsb = ttk.Scrollbar(wrap, orient="vertical")
        hsb = ttk.Scrollbar(wrap, orient="horizontal")

        self._tree = ttk.Treeview(wrap, columns=TABLE_COLS, show="headings",
                                   yscrollcommand=vsb.set,
                                   xscrollcommand=hsb.set,
                                   selectmode="browse")

        for col in TABLE_COLS:
            self._tree.heading(col, text=col.upper(),
                               command=lambda c=col: self._sort(c))
            stretch = (col == "Notes")
            self._tree.column(col, width=TABLE_WIDTHS.get(col, 100),
                               minwidth=50, anchor="w", stretch=stretch)

        vsb.config(command=self._tree.yview)
        hsb.config(command=self._tree.xview)

        self._tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        wrap.rowconfigure(0, weight=1)
        wrap.columnconfigure(0, weight=1)

        # Row color tags
        self._tree.tag_configure("even",      background=C["WHITE"])
        self._tree.tag_configure("odd",       background=C["ROW_ALT"])
        self._tree.tag_configure("franchise", foreground="#9CA3AF")
        self._tree.tag_configure("skipped",   foreground="#9CA3AF")
        self._tree.tag_configure("success",   foreground=C["SUCCESS"])
        self._tree.tag_configure("warning",   foreground=C["WARNING"])
        self._tree.tag_configure("danger",    foreground=C["DANGER"])

        # Bindings
        self._tree.bind("<ButtonRelease-1>", self._on_click)
        self._tree.bind("<Button-2>",        self._on_right_click)
        self._tree.bind("<Button-3>",        self._on_right_click)
        self._tree.bind("<Motion>",          self._on_motion)
        self._tree.bind("<Leave>",  lambda _: self._tree.config(cursor=""))

        # Right-click context menu
        self._ctx_menu = tk.Menu(self, tearoff=0,
                                  bg=C["WHITE"], fg=C["TEXT"],
                                  activebackground=C["ACCENT"],
                                  activeforeground=C["ON_DARK"],
                                  font=(FONT_FAMILY, 13))
        self._ctx_menu.add_command(label="Open Website",    command=self._ctx_open_website)
        self._ctx_menu.add_command(label="Open GBP",        command=self._ctx_open_gbp)
        self._ctx_menu.add_command(label="Copy Email",      command=self._ctx_copy_email)
        self._ctx_menu.add_command(label="Mark as Priority",  command=self._ctx_mark_priority)
        self._ctx_menu.add_command(label="Add to Pipeline",   command=self._ctx_add_to_pipeline)
        self._ctx_menu.add_separator()
        self._ctx_menu.add_command(label="Skip this prospect",command=self._ctx_skip)

        self._ctx_item = None

    # ── Context menu actions ──────────────────────────────────────────────────

    def _on_right_click(self, event):
        item = self._tree.identify_row(event.y)
        if not item:
            return
        self._tree.selection_set(item)
        self._ctx_item = item
        self._ctx_menu.tk_popup(event.x_root, event.y_root)

    def _ctx_open_website(self):
        if self._ctx_item:
            url = self._links.get(self._ctx_item, {}).get("website", "")
            if url:
                webbrowser.open(url)
            else:
                self._set_status("No website available for this prospect")

    def _ctx_open_gbp(self):
        if self._ctx_item:
            url = self._links.get(self._ctx_item, {}).get("gbp_url", "")
            if url:
                webbrowser.open(url)
            else:
                self._set_status("No GBP URL available")

    def _ctx_copy_email(self):
        if self._ctx_item:
            vals = self._tree.item(self._ctx_item, "values")
            email_idx = list(TABLE_COLS).index("Email")
            email = vals[email_idx] if email_idx < len(vals) else ""
            if email:
                self.clipboard_clear()
                self.clipboard_append(email)
                self._set_status(f"Copied: {email}")
            else:
                self._set_status("No email for this prospect")

    def _ctx_mark_priority(self):
        if self._ctx_item:
            vals = list(self._tree.item(self._ctx_item, "values"))
            # Update the Notes display to show priority marker
            notes_idx = list(TABLE_COLS).index("Notes")
            current   = vals[notes_idx]
            if "⭐" not in current:
                vals[notes_idx] = f"⭐ Priority · {current}".strip(" · ")
            self._tree.item(self._ctx_item, values=vals)
            self._approved_today += 1
            self._update_counts()

    def _ctx_skip(self):
        if self._ctx_item:
            self._tree.item(self._ctx_item, tags=("skipped",))

    def _ctx_add_to_pipeline(self):
        if self._ctx_item:
            pos = self._tree.index(self._ctx_item)
            if pos < len(self._rows):
                row = self._rows[pos]
                self._pipeline_add(row, "Not Contacted")
                self._set_status(
                    f"Added to Pipeline: {row[COL_IDX['Business Name']]}")

    # ── Click & hover ─────────────────────────────────────────────────────────

    def _col_at(self, x):
        col_id = self._tree.identify_column(x)
        if not col_id:
            return None
        try:
            idx = int(col_id[1:]) - 1
        except ValueError:
            return None
        return TABLE_COLS[idx] if 0 <= idx < len(TABLE_COLS) else None

    def _on_click(self, event):
        if self._tree.identify_region(event.x, event.y) != "cell":
            return
        item = self._tree.identify_row(event.y)
        col  = self._col_at(event.x)
        if not item or not col:
            return
        links = self._links.get(item, {})
        if col == "Business Name" and links.get("gbp_url"):
            webbrowser.open(links["gbp_url"])

    def _on_motion(self, event):
        item = self._tree.identify_row(event.y)
        col  = self._col_at(event.x)
        if item and col == "Business Name" and self._links.get(item, {}).get("gbp_url"):
            self._tree.config(cursor="hand2")
        else:
            self._tree.config(cursor="")

    # ── Row management ────────────────────────────────────────────────────────

    def _add_row(self, full_row: tuple, gbp_url: str, social_url: str, website: str):
        notes = full_row[COL_IDX["Notes"]]
        # Only show verified emails — hide guessed, invalid, or unconfirmed
        if "guessed" in notes.lower() or "Invalid email removed" in notes:
            return
        if not notes.startswith("✅"):
            return

        # Extract display values from full row
        display_vals = tuple(full_row[DISPLAY_IDX[col]] for col in TABLE_COLS)

        # Choose row tag
        tag   = "even" if len(self._rows) % 2 == 0 else "odd"
        franchise = full_row[COL_IDX["Franchise Flag"]]

        if franchise:
            tag = "franchise"
        else:
            tag = "success"

        item_id = self._tree.insert("", "end", values=display_vals, tags=(tag,))
        self._links[item_id] = {"gbp_url": gbp_url, "social_url": social_url,
                                 "website": website}
        self._rows.append(full_row)
        self._update_counts()

    def _clear_results(self):
        self._rows.clear()
        self._links.clear()
        for item in self._tree.get_children():
            self._tree.delete(item)
        self._seen_ids = set()
        save_cache(self._seen_ids)
        self._update_counts()

    def _sort(self, col: str):
        data = [(self._tree.set(c, col).lower(), c)
                for c in self._tree.get_children("")]
        data.sort()
        for i, (_, child) in enumerate(data):
            self._tree.move(child, "", i)

    # ── Progress bar ──────────────────────────────────────────────────────────

    def _progress_start(self):
        self._progress_bar.pack(fill="x", before=self._tree.master)
        self._progress_bar.start(12)
        self._progress_anim = True

    def _progress_stop(self):
        self._progress_bar.stop()
        self._progress_bar.pack_forget()
        self._progress_anim = False

    # ── Search ────────────────────────────────────────────────────────────────

    def _start_search(self):
        if self._search_mode.get() == "Manual":
            self._set_status("Manual mode: switch to Auto to search Google Places")
            return
        self._clear_results()
        industry = self._industry_var.get()
        city     = self._city_var.get()
        search_all = self._search_all_var.get()
        industries = INDUSTRIES if search_all else [industry]

        self._search_btn.configure(text="Searching…", state="disabled",
                                    bg="#93B8EF")
        self._progress_start()
        self._stop_flag = False

        threading.Thread(target=self._search_worker,
                         args=(industries, city, self._limit_var.get()),
                         daemon=True).start()

    def _search_worker(self, industries: list, city: str, limit: int):
        seen: set        = set()
        seen_emails: set = set()
        new_count        = 0
        dup_count        = 0
        total            = len(industries)

        for idx, industry in enumerate(industries):
            if self._stop_flag:
                break
            prefix = f"[{idx+1}/{total}] {industry} in {city}"
            self.after(0, self._set_status, f"Searching {industry} in {city}…")

            def cb(msg, p=prefix):
                self.after(0, self._set_status,
                           f"{p} — {msg}")

            try:
                places, _ = nearby_search_with_fallback(
                    city, industry, max_results=limit, status_cb=cb)
            except RuntimeError as exc:
                self.after(0, self._set_status, f"Error: {exc}")
                continue

            self.after(0, self._set_status,
                       f"Searching {industry} in {city}… found {len(places)}, enriching…")

            for place in places:
                if self._stop_flag or new_count >= limit:
                    break

                addr_raw = place.get("vicinity",
                           place.get("formatted_address", "")).lower().strip()
                key = (place.get("name", "").lower().strip(), addr_raw)
                if key in seen:
                    continue
                seen.add(key)

                pid = place.get("place_id", "")
                if pid and pid in self._seen_ids:
                    dup_count += 1
                    continue

                detail = place_details(pid) if pid else {}
                merged = dict(place)
                merged.update({k: v for k, v in detail.items() if v or v == 0})

                prospect = build_prospect(merged, industry, city, pid)

                prospect_email = prospect["row"][COL_IDX["Email"]]
                if prospect_email and prospect_email in seen_emails:
                    print(f"[dedup] Skipped duplicate email: {prospect_email}")
                    continue
                if prospect_email:
                    seen_emails.add(prospect_email)

                if pid:
                    self._seen_ids.add(pid)
                new_count += 1

                self.after(0, self._add_row,
                           prospect["row"],
                           prospect["gbp_url"],
                           prospect["social_url"],
                           prospect["website"])

        save_cache(self._seen_ids)
        self.after(0, self._search_done, new_count, dup_count)

    def _search_done(self, new_count: int, dup_count: int):
        self._progress_stop()
        self._search_btn.configure(text="Search", state="normal", bg=C["ACCENT"])
        self._stop_flag = False
        total = len(self._rows)
        dup_word = "duplicate" if dup_count == 1 else "duplicates"
        if new_count or dup_count:
            self._set_status(
                f"Done — {new_count} new prospects found "
                f"({dup_count} {dup_word} skipped) · {total} total"
            )
        else:
            self._set_status(f"Done — {total} total prospects loaded")
        self._update_counts()

    # ── CSV export ────────────────────────────────────────────────────────────

    def _export(self):
        if not self._rows:
            messagebox.showinfo("Nothing to export", "Run a search first.")
            return
        os.makedirs(EXPORTS, exist_ok=True)
        now  = datetime.now()
        hour = str(int(now.strftime("%I")))
        ts   = now.strftime(f"%Y-%m-%d_{hour}-%M%p").lower()
        path = os.path.join(EXPORTS, f"prospects_{ts}.csv")

        headers = list(ALL_COLUMNS) + ["GBP URL", "Social URL"]
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f)
                w.writerow(headers)
                for item_id in self._tree.get_children():
                    # Find matching full row by position
                    pos  = self._tree.index(item_id)
                    if pos < len(self._rows):
                        full_row = list(self._rows[pos])
                        links    = self._links.get(item_id, {})
                        w.writerow(full_row + [
                            links.get("gbp_url", ""),
                            links.get("social_url", ""),
                        ])
            messagebox.showinfo(
                "Exported",
                f"Saved {len(self._rows)} records to:\n{path}\n\n"
                "Import into Google Sheets via File → Import.")
        except Exception as exc:
            messagebox.showerror("Export failed", str(exc))


    def _send_to_emails(self):
        if not self._rows:
            self._set_status(
                "No verified email prospects to send. Run a search first.")
            return
        self._load_email_queue()
        self._show_tab("Emails")
        self._set_status(
            f"{len(self._rows)} prospect(s) sent to Email Generator")

    # ── Emails tab ────────────────────────────────────────────────────────────

    def _build_emails_tab(self):
        frame = tk.Frame(self._content, bg=C["BG"])
        self._tab_frames["Emails"] = frame

        # A. Header bar (48px)
        header = tk.Frame(frame, bg=C["BG"], height=48,
                          highlightthickness=1,
                          highlightbackground=C["BORDER"],
                          highlightcolor=C["BORDER"])
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(header, text="Emails", bg=C["BG"], fg=C["TEXT"],
                 font=(FONT_FAMILY, 20, "bold")).pack(side="left", padx=24, pady=8)

        load_btn = tk.Button(
            header, text="Load Queue",
            bg=C["ACCENT"], fg=C["ON_DARK"],
            font=(FONT_FAMILY, 13, "bold"),
            relief="solid", bd=0,
            highlightbackground=C["ACCENT"],
            highlightthickness=1,
            padx=12, pady=4, cursor="hand2",
            command=self._load_email_queue)
        load_btn.pack(side="right", padx=24, pady=10)
        load_btn.bind("<Enter>", lambda e: load_btn.configure(
            bg=C["ACCENT_H"], highlightbackground=C["ACCENT_H"]))
        load_btn.bind("<Leave>", lambda e: load_btn.configure(
            bg=C["ACCENT"], highlightbackground=C["ACCENT"]))

        csv_btn = tk.Button(
            header, text="Load CSV",
            bg=C["WHITE"], fg=C["ACCENT"],
            font=(FONT_FAMILY, 13, "bold"),
            relief="solid", bd=1,
            highlightbackground=C["ACCENT"],
            padx=12, pady=4, cursor="hand2",
            command=self._load_csv_to_emails)
        csv_btn.pack(side="right", padx=(0, 8), pady=10)

        tk.Button(
            header, text="Clear Queue",
            bg=C["WHITE"], fg=C["DANGER"],
            font=(FONT_FAMILY, 13, "bold"),
            relief="solid", bd=1,
            highlightbackground=C["DANGER"],
            padx=12, pady=4, cursor="hand2",
            command=self._clear_email_queue).pack(side="right", padx=(0, 8), pady=10)

        # Test Mode toggle (default ON — prevents accidental real sends)
        self._test_mode_var = tk.BooleanVar(value=True)
        self._test_mode_btn = tk.Button(
            header, text="Test Mode ON",
            bg=C["WARNING"], fg=C["ON_DARK"],
            font=(FONT_FAMILY, 12, "bold"),
            relief="solid", bd=0,
            highlightbackground=C["WARNING"],
            highlightthickness=1,
            padx=10, pady=4, cursor="hand2",
            command=self._toggle_test_mode)
        self._test_mode_btn.pack(side="right", padx=(0, 8), pady=10)

        # B. Summary bar (40px)
        self._email_summary_var = tk.StringVar(
            value="0 ready  ·  0 approved  ·  0 sent  ·  0 rejected")
        summary_bar = tk.Frame(frame, bg=C["ROW_ALT"], height=40)
        summary_bar.pack(fill="x")
        summary_bar.pack_propagate(False)
        tk.Label(summary_bar, textvariable=self._email_summary_var,
                 bg=C["ROW_ALT"], fg=C["TEXT2"],
                 font=(FONT_FAMILY, 12)).pack(side="left", padx=24, pady=10)

        # Test Mode banner (shown below summary bar when test mode is ON)
        self._test_banner = tk.Label(
            frame,
            text="  ⚠️  Test Mode active — emails sending to"
                 f" {config.TEST_EMAIL_ADDRESS} only  ",
            bg="#FEF3C7", fg=C["WARNING"],
            font=(FONT_FAMILY, 12, "bold"),
            anchor="w")
        self._test_banner.pack(fill="x")   # visible by default (test mode ON)

        # C. Split panel
        split = tk.Frame(frame, bg=C["BG"])
        split.pack(fill="both", expand=True)

        # LEFT: scrollable prospect queue (320px)
        left = tk.Frame(split, bg=C["WHITE"], width=320,
                        highlightthickness=1,
                        highlightbackground=C["BORDER"],
                        highlightcolor=C["BORDER"])
        left.pack(side="left", fill="y")
        left.pack_propagate(False)

        self._queue_canvas = tk.Canvas(left, bg=C["WHITE"], highlightthickness=0)
        queue_vsb = ttk.Scrollbar(left, orient="vertical",
                                   command=self._queue_canvas.yview)
        self._queue_canvas.configure(yscrollcommand=queue_vsb.set)
        queue_vsb.pack(side="right", fill="y")
        self._queue_canvas.pack(side="left", fill="both", expand=True)

        self._queue_inner = tk.Frame(self._queue_canvas, bg=C["WHITE"])
        self._queue_canvas_win = self._queue_canvas.create_window(
            (0, 0), window=self._queue_inner, anchor="nw")

        self._queue_inner.bind("<Configure>",
            lambda e: self._queue_canvas.configure(
                scrollregion=self._queue_canvas.bbox("all")))
        self._queue_canvas.bind("<Configure>",
            lambda e: self._queue_canvas.itemconfig(
                self._queue_canvas_win, width=e.width))

        # RIGHT: email review area
        right_panel = tk.Frame(split, bg=C["WHITE"])
        right_panel.pack(side="left", fill="both", expand=True)

        # Empty state (shown until a queue item is selected)
        self._email_empty_frame = tk.Frame(right_panel, bg=C["WHITE"])
        self._email_empty_frame.place(relx=0.5, rely=0.45, anchor="center")
        tk.Label(self._email_empty_frame, text="✉️", bg=C["WHITE"], fg=C["MUTED"],
                 font=(FONT_FAMILY, 36)).pack()
        tk.Label(self._email_empty_frame,
                 text="Load Queue to get started",
                 bg=C["WHITE"], fg=C["TEXT2"],
                 font=(FONT_FAMILY, 14)).pack(pady=(8, 0))
        tk.Label(self._email_empty_frame,
                 text="Run a search on the Prospects tab first",
                 bg=C["WHITE"], fg=C["TEXT2"],
                 font=(FONT_FAMILY, 12)).pack(pady=(4, 0))

        # Review panel (placed over right_panel, hidden until prospect selected)
        self._email_review_frame = tk.Frame(right_panel, bg=C["WHITE"])

        # Prospect subheader
        self._email_prospect_var = tk.StringVar()
        tk.Label(self._email_review_frame,
                 textvariable=self._email_prospect_var,
                 bg=C["WHITE"], fg=C["TEXT"],
                 font=(FONT_FAMILY, 15, "bold"),
                 anchor="w").pack(fill="x", padx=24, pady=(16, 4))

        # Subject line
        subject_row = tk.Frame(self._email_review_frame, bg=C["WHITE"])
        subject_row.pack(fill="x", padx=24, pady=(0, 8))
        tk.Label(subject_row, text="Subject", bg=C["WHITE"], fg=C["TEXT2"],
                 font=(FONT_FAMILY, 11)).pack(anchor="w")
        self._email_subject_var = tk.StringVar()
        tk.Entry(subject_row,
                 textvariable=self._email_subject_var,
                 font=(FONT_FAMILY, 13),
                 bg=C["BG"], fg=C["TEXT"],
                 relief="solid", bd=1,
                 highlightbackground=C["BORDER"]).pack(fill="x", ipady=5)

        # Divider
        tk.Frame(self._email_review_frame, bg=C["BORDER"],
                 height=1).pack(fill="x", padx=24, pady=(0, 8))

        # Body label
        tk.Label(self._email_review_frame, text="Email Body",
                 bg=C["WHITE"], fg=C["TEXT2"],
                 font=(FONT_FAMILY, 11), anchor="w").pack(fill="x", padx=24, pady=(0, 4))

        # Bottom section packed before body frame so body expands into remaining space
        bottom_section = tk.Frame(self._email_review_frame, bg=C["WHITE"])
        bottom_section.pack(side="bottom", fill="x")

        # Placeholder warning (hidden by default)
        self._ph_warning = tk.Label(
            bottom_section,
            text="  ⚠  Placeholders detected — review before sending  ",
            bg="#FEF3C7", fg="#92400E",
            font=(FONT_FAMILY, 12, "bold"),
            anchor="w")

        # Action buttons
        btn_row = tk.Frame(bottom_section, bg=C["WHITE"])
        btn_row.pack(fill="x", padx=24, pady=12)

        self._email_send_btn = tk.Button(
            btn_row, text="Send Email",
            bg=C["ACCENT"], fg=C["ON_DARK"],
            font=(FONT_FAMILY, 13, "bold"),
            relief="solid", bd=0,
            highlightbackground=C["ACCENT"],
            highlightthickness=1,
            padx=14, pady=6, cursor="hand2",
            state="disabled",
            command=self._email_send)
        self._email_send_btn.pack(side="right", padx=(8, 0))

        self._email_approve_btn = tk.Button(
            btn_row, text="Approve",
            bg=C["SUCCESS"], fg=C["ON_DARK"],
            font=(FONT_FAMILY, 13, "bold"),
            relief="solid", bd=0,
            highlightbackground=C["SUCCESS"],
            highlightthickness=1,
            padx=14, pady=6, cursor="hand2",
            command=self._email_approve)
        self._email_approve_btn.pack(side="right", padx=(8, 0))

        tk.Button(
            btn_row, text="Regenerate",
            bg=C["ROW_ALT"], fg=C["TEXT"],
            font=(FONT_FAMILY, 13),
            relief="solid", bd=1,
            highlightbackground=C["BORDER"],
            highlightthickness=1,
            padx=14, pady=6, cursor="hand2",
            command=self._email_regenerate).pack(side="right", padx=(8, 0))

        tk.Button(
            btn_row, text="Reject",
            bg=C["WHITE"], fg=C["DANGER"],
            font=(FONT_FAMILY, 13, "bold"),
            relief="solid", bd=1,
            highlightbackground=C["DANGER"],
            highlightthickness=1,
            padx=14, pady=6, cursor="hand2",
            command=self._email_reject).pack(side="right")

        # Body text area (fills remaining space)
        body_frame = tk.Frame(self._email_review_frame, bg=C["WHITE"])
        body_frame.pack(fill="both", expand=True, padx=24, pady=(0, 8))

        body_vsb = ttk.Scrollbar(body_frame, orient="vertical")
        self._email_body_text = tk.Text(
            body_frame,
            font=(FONT_FAMILY, 13),
            bg=C["BG"], fg=C["TEXT"],
            relief="solid", bd=1,
            wrap="word",
            yscrollcommand=body_vsb.set,
            highlightbackground=C["BORDER"],
            padx=10, pady=8)
        body_vsb.config(command=self._email_body_text.yview)
        body_vsb.pack(side="right", fill="y")
        self._email_body_text.pack(side="left", fill="both", expand=True)

    def _load_csv_to_emails(self):
        from tkinter import filedialog
        import csv as _csv
        path = filedialog.askopenfilename(
            title="Select prospect CSV",
            initialdir=EXPORTS,
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
        if not path:
            return
        try:
            with open(path, newline="", encoding="utf-8-sig") as f:
                reader = _csv.DictReader(f)
                loaded = 0
                for csv_row in reader:
                    row = tuple(csv_row.get(col, "") for col in ALL_COLUMNS)
                    self._add_row(
                        row,
                        csv_row.get("GBP URL", ""),
                        csv_row.get("Social URL", ""),
                        csv_row.get("Website", ""),
                    )
                    loaded += 1
            if loaded == 0:
                messagebox.showinfo("No data", "No rows found in that CSV.")
                return
            self._load_email_queue()
            self._set_status(f"Loaded {loaded} prospect(s) from CSV")
        except Exception as exc:
            messagebox.showerror("CSV load failed", str(exc))

    def _toggle_test_mode(self):
        on = not self._test_mode_var.get()
        self._test_mode_var.set(on)
        if on:
            self._test_mode_btn.configure(
                text="Test Mode ON",
                bg=C["WARNING"], fg=C["ON_DARK"],
                highlightbackground=C["WARNING"])
            self._test_banner.pack(fill="x")
        else:
            self._test_mode_btn.configure(
                text="Test Mode OFF",
                bg=C["TEXT2"], fg=C["ON_DARK"],
                highlightbackground=C["TEXT2"])
            self._test_banner.pack_forget()
        # Update Send button label to match mode
        send_lbl = "Send Test" if on else "Send Email"
        self._email_send_btn.configure(text=send_lbl)

    def _clear_email_queue(self):
        if not messagebox.askyesno(
                "Clear queue",
                "Clear all prospects from the email queue?\nThis cannot be undone.",
                icon="warning"):
            return
        self._email_queue       = []
        self._email_statuses    = {}
        self._email_bodies      = {}
        self._email_subjects    = {}
        self._current_eq_idx    = None
        self._queue_item_frames = []
        self._render_queue()
        self._update_email_summary()
        self._email_review_frame.place_forget()
        self._email_empty_frame.place(relx=0.5, rely=0.45, anchor="center")
        self._set_status("Email queue cleared")

    def _load_email_queue(self):
        if not self._rows:
            self._set_status(
                "No prospects loaded — run a search on the Prospects tab first")
            return
        self._email_queue = [
            i for i, row in enumerate(self._rows)
            if row[COL_IDX["Email"]]
            and not row[COL_IDX["Franchise Flag"]]
            and row[COL_IDX["Website Status"]] != "Not Found"
        ]
        self._email_statuses    = {qi: "Pending" for qi in range(len(self._email_queue))}
        self._email_bodies      = {}
        self._email_subjects    = {}
        self._current_eq_idx    = None
        self._queue_item_frames = []
        self._render_queue()
        self._update_email_summary()
        self._email_review_frame.place_forget()
        self._email_empty_frame.place(relx=0.5, rely=0.45, anchor="center")
        if not self._email_queue:
            self._set_status(
                "No email-ready prospects — search for more or check the Prospects tab")
        else:
            self._email_empty_frame.place_forget()
            self._select_queue_item(0)

    def _render_queue(self):
        for w in self._queue_inner.winfo_children():
            w.destroy()
        self._queue_item_frames = []

        STATUS_COLORS = {
            "Pending":    C["TEXT2"],
            "Generating": C["ACCENT"],
            "Approved":   C["SUCCESS"],
            "Rejected":   C["DANGER"],
            "Sent":       C["ACCENT"],
        }
        STATUS_BADGES = {
            "Pending":    "· Pending",
            "Generating": "... Generating",
            "Approved":   "✓ Approved",
            "Rejected":   "✕ Rejected",
            "Sent":       "✉ Sent",
        }

        for qi, row_idx in enumerate(self._email_queue):
            row    = self._rows[row_idx]
            name   = row[COL_IDX["Business Name"]]
            city   = row[COL_IDX["City"]]
            status = self._email_statuses.get(qi, "Pending")
            bg     = C["SEL_ROW"] if qi == self._current_eq_idx else C["WHITE"]

            item_frame = tk.Frame(self._queue_inner, bg=bg, height=64, cursor="hand2")
            item_frame.pack(fill="x")
            item_frame.pack_propagate(False)

            tk.Frame(item_frame, bg=C["BORDER"], height=1).pack(
                side="bottom", fill="x")

            content = tk.Frame(item_frame, bg=bg)
            content.pack(fill="both", expand=True, padx=16, pady=8)

            name_lbl = tk.Label(content, text=name, bg=bg, fg=C["TEXT"],
                                 font=(FONT_FAMILY, 13, "bold"), anchor="w")
            name_lbl.pack(fill="x")

            row_bottom = tk.Frame(content, bg=bg)
            row_bottom.pack(fill="x")

            tk.Label(row_bottom, text=city, bg=bg, fg=C["TEXT2"],
                     font=(FONT_FAMILY, 11), anchor="w").pack(side="left")

            badge_color = STATUS_COLORS.get(status, C["TEXT2"])
            tk.Label(row_bottom,
                     text=STATUS_BADGES.get(status, status),
                     bg=bg, fg=badge_color,
                     font=(FONT_FAMILY, 11, "bold"),
                     anchor="e").pack(side="right")

            clickables = ([item_frame, content, name_lbl, row_bottom]
                          + list(row_bottom.winfo_children())
                          + list(content.winfo_children()))
            for w in clickables:
                w.bind("<Button-1>", lambda e, idx=qi: self._select_queue_item(idx))

            self._queue_item_frames.append(item_frame)

        self._queue_canvas.configure(
            scrollregion=self._queue_canvas.bbox("all"))

    def _select_queue_item(self, qi: int):
        self._current_eq_idx = qi
        self._render_queue()

        self._email_empty_frame.place_forget()
        self._email_review_frame.place(relx=0, rely=0, relwidth=1, relheight=1)

        row  = self._rows[self._email_queue[qi]]
        name = row[COL_IDX["Business Name"]]
        city = row[COL_IDX["City"]]
        self._email_prospect_var.set(f"{name}  ·  {city}")

        status = self._email_statuses.get(qi, "Pending")

        if status == "Generating":
            self._email_body_text.configure(state="normal")
            self._email_body_text.delete("1.0", "end")
            self._email_body_text.insert("1.0", "Generating email…")
            self._email_body_text.configure(state="disabled")
            self._email_send_btn.configure(state="disabled")
        elif qi in self._email_bodies:
            self._email_subject_var.set(self._email_subjects.get(qi, ""))
            self._email_body_text.configure(state="normal")
            self._email_body_text.delete("1.0", "end")
            self._email_body_text.insert("1.0", self._email_bodies[qi])
            self._check_and_show_placeholders()
            approved = (status == "Approved")
            self._email_send_btn.configure(
                state="normal" if approved else "disabled")
        else:
            self._trigger_generate(qi)

    def _trigger_generate(self, qi: int):
        self._email_statuses[qi] = "Generating"
        self._render_queue()

        self._email_body_text.configure(state="normal")
        self._email_body_text.delete("1.0", "end")
        self._email_body_text.insert("1.0", "Generating email…")
        self._email_body_text.configure(state="disabled")
        self._email_send_btn.configure(state="disabled")
        self._email_approve_btn.configure(
            state="disabled", bg=C["MUTED"], highlightbackground=C["MUTED"])

        row = self._rows[self._email_queue[qi]]
        threading.Thread(
            target=self._generate_worker,
            args=(qi, row),
            daemon=True).start()

    def _generate_worker(self, qi: int, row: tuple):
        try:
            result = generate_email(
                business_name  = row[COL_IDX["Business Name"]],
                industry       = row[COL_IDX["Industry"]],
                city           = row[COL_IDX["City"]],
                website_url    = row[COL_IDX["Website"]],
                website_status = row[COL_IDX["Website Status"]],
                gbp_quality    = row[COL_IDX["GBP Quality"]],
                gbp_reviews    = row[COL_IDX["GBP Review Count"]],
                email_address  = row[COL_IDX["Email"]],
            )
            self.after(0, self._generation_done, qi, result, None)
        except Exception as exc:
            self.after(0, self._generation_done, qi, None, str(exc))

    def _generation_done(self, qi: int, result, error):
        if error:
            self._email_statuses[qi]  = "Pending"
            self._email_bodies[qi]    = f"[Error generating email: {error}]"
            self._email_subjects[qi]  = ""
        else:
            lines   = result.strip().split("\n")
            subject = ""
            body    = result
            if lines and lines[0].lower().startswith("subject:"):
                subject = lines[0][8:].strip()
                body    = "\n".join(lines[1:]).strip()
            self._email_statuses[qi]  = "Pending"
            self._email_subjects[qi]  = subject
            self._email_bodies[qi]    = body

        self._render_queue()
        self._update_email_summary()

        if qi == self._current_eq_idx:
            self._email_subject_var.set(self._email_subjects.get(qi, ""))
            self._email_body_text.configure(state="normal")
            self._email_body_text.delete("1.0", "end")
            self._email_body_text.insert("1.0", self._email_bodies.get(qi, ""))
            self._check_and_show_placeholders()
            self._email_send_btn.configure(state="disabled")
            self._email_approve_btn.configure(
                state="normal"   if not error else "disabled",
                bg=C["SUCCESS"]  if not error else C["MUTED"],
                highlightbackground=C["SUCCESS"] if not error else C["MUTED"])

    def _check_and_show_placeholders(self):
        subject = self._email_subject_var.get()
        body    = self._email_body_text.get("1.0", "end")
        has_ph  = check_placeholders(subject + " " + body)
        if has_ph:
            self._ph_warning.pack(fill="x", pady=(0, 4))
        else:
            self._ph_warning.pack_forget()

    def _update_email_summary(self):
        total    = len(self._email_queue)
        approved = sum(1 for s in self._email_statuses.values() if s == "Approved")
        sent     = sum(1 for s in self._email_statuses.values() if s == "Sent")
        rejected = sum(1 for s in self._email_statuses.values() if s == "Rejected")
        self._email_summary_var.set(
            f"{total} ready  ·  {approved} approved  ·  {sent} sent  ·  {rejected} rejected")

    def _email_approve(self):
        qi = self._current_eq_idx
        if qi is None:
            return
        self._email_subjects[qi] = self._email_subject_var.get()
        self._email_bodies[qi]   = self._email_body_text.get("1.0", "end-1c")
        self._email_statuses[qi] = "Approved"
        self._approved_today    += 1
        row = self._rows[self._email_queue[qi]]
        self._update_counts()
        self._update_email_summary()
        self._render_queue()
        self._email_send_btn.configure(state="normal")
        self._pipeline_add(row)
        self._advance_to_next()

    def _email_reject(self):
        qi = self._current_eq_idx
        if qi is None:
            return
        self._email_statuses[qi] = "Rejected"
        self._update_email_summary()
        self._render_queue()
        self._email_send_btn.configure(state="disabled")
        self._advance_to_next()

    def _email_regenerate(self):
        qi = self._current_eq_idx
        if qi is None or self._email_statuses.get(qi) == "Generating":
            return
        self._email_bodies.pop(qi, None)
        self._email_subjects.pop(qi, None)
        self._email_statuses[qi] = "Pending"
        self._trigger_generate(qi)

    def _email_send(self):
        qi = self._current_eq_idx
        if qi is None:
            return

        if not self._check_daily_limit():
            messagebox.showwarning(
                "Daily limit reached",
                f"You've sent {DAILY_LIMIT} emails today.\n"
                "The limit resets at midnight.")
            return

        if not GMAIL_AVAILABLE:
            messagebox.showerror(
                "Gmail not available",
                "gmail_sender could not be imported.\n"
                "Check that the Gmail libraries are installed.")
            return

        row       = self._rows[self._email_queue[qi]]
        real_addr = row[COL_IDX["Email"]]
        subject   = self._email_subject_var.get()
        body      = self._email_body_text.get("1.0", "end-1c")

        if not real_addr:
            messagebox.showerror("No email address",
                                  "This prospect has no email address.")
            return

        test_mode = self._test_mode_var.get()
        to_addr   = config.TEST_EMAIL_ADDRESS if test_mode else real_addr

        self._email_send_btn.configure(text="Sending…", state="disabled")
        self.update_idletasks()

        threading.Thread(
            target=self._send_worker,
            args=(qi, real_addr, to_addr, subject, body, test_mode),
            daemon=True).start()

    def _send_worker(self, qi: int, real_addr: str, to_addr: str,
                     subject: str, body: str, test_mode: bool):
        try:
            msg_id = gmail_sender.send_email(to_addr, subject, body)
            self.after(0, self._send_done,
                       qi, real_addr, to_addr, subject, body, msg_id, test_mode)
        except Exception as exc:
            self.after(0, self._send_failed, str(exc))

    def _send_done(self, qi: int, real_addr: str, to_addr: str,
                   subject: str, body: str, msg_id: str, test_mode: bool):
        self._sent_today += 1
        status_label = "Test Send" if test_mode else "Sent"
        self._log_send(to_addr, subject, status_label)
        self._email_statuses[qi] = "Sent"
        self._render_queue()
        self._update_email_summary()
        self._pipeline_move_by_email(real_addr, "Email 1 Sent")
        self._update_counts()
        label = "Test send" if test_mode else "Sent"
        self._set_status(f"{label} → {to_addr}  ·  Gmail ID: {msg_id[:12]}…")
        send_lbl = "Send Test" if self._test_mode_var.get() else "Send Email"
        self._email_send_btn.configure(text=send_lbl, state="disabled")

    def _send_failed(self, error: str):
        self._email_send_btn.configure(text="Send Email", state="normal")
        messagebox.showerror("Send failed", f"Gmail returned an error:\n\n{error}")

    def _log_send(self, to_addr: str, subject: str, status: str = "Sent"):
        import csv as _csv
        file_exists = os.path.exists(SEND_LOG_FILE)
        try:
            with open(SEND_LOG_FILE, "a", newline="", encoding="utf-8-sig") as f:
                w = _csv.writer(f)
                if not file_exists:
                    w.writerow(["Date", "Time", "To", "Subject", "Status"])
                now = datetime.now()
                w.writerow([
                    now.strftime("%Y-%m-%d"),
                    now.strftime("%H:%M:%S"),
                    to_addr,
                    subject,
                    status,
                ])
        except Exception as exc:
            print(f"[send_log] {exc}")

    def _check_daily_limit(self) -> bool:
        today = datetime.now().strftime("%Y-%m-%d")
        if today != self._send_date:
            self._sent_today = 0
            self._send_date  = today
        return self._sent_today < DAILY_LIMIT

    def _pipeline_move_by_email(self, email: str, new_stage: str):
        for card in self._pipeline_cards:
            if card.get("email") == email:
                card["stage"] = new_stage
                break
        save_pipeline(self._pipeline_cards)
        self._render_pipeline()

    def _advance_to_next(self):
        qi = self._current_eq_idx
        if qi is None:
            return
        for next_qi in range(qi + 1, len(self._email_queue)):
            if self._email_statuses.get(next_qi) not in ("Approved", "Rejected"):
                self._select_queue_item(next_qi)
                return

    # ── Pipeline tab ──────────────────────────────────────────────────────────

    def _build_pipeline_tab(self):
        COL_W = 160
        STAGE_COLORS = {
            "Closed":         C["SUCCESS"],
            "Not Interested": "#9CA3AF",
        }
        CARD_LEFT = {
            "Closed":         C["SUCCESS"],
            "Not Interested": C["MUTED"],
        }

        frame = tk.Frame(self._content, bg=C["BG"])
        self._tab_frames["Pipeline"] = frame

        # A. Header bar (48px)
        header = tk.Frame(frame, bg=C["BG"], height=48,
                          highlightthickness=1,
                          highlightbackground=C["BORDER"],
                          highlightcolor=C["BORDER"])
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="Pipeline", bg=C["BG"], fg=C["TEXT"],
                 font=(FONT_FAMILY, 20, "bold")).pack(side="left", padx=24, pady=8)

        # B. Kanban board (horizontally scrollable)
        kanban_wrap = tk.Frame(frame, bg=C["BG"])
        kanban_wrap.pack(fill="both", expand=True)

        h_scroll = ttk.Scrollbar(kanban_wrap, orient="horizontal")
        h_scroll.pack(side="bottom", fill="x")

        self._kanban_canvas = tk.Canvas(kanban_wrap, bg=C["BG"],
                                         xscrollcommand=h_scroll.set,
                                         highlightthickness=0)
        h_scroll.config(command=self._kanban_canvas.xview)
        self._kanban_canvas.pack(fill="both", expand=True)

        self._kanban_inner = tk.Frame(self._kanban_canvas, bg=C["BG"])
        self._kanban_win   = self._kanban_canvas.create_window(
            (0, 0), window=self._kanban_inner, anchor="nw")

        self._kanban_inner.bind("<Configure>", lambda e: self._kanban_canvas.configure(
            scrollregion=self._kanban_canvas.bbox("all")))
        self._kanban_canvas.bind("<Configure>", lambda e: self._kanban_canvas.itemconfig(
            self._kanban_win, height=e.height))

        # Build one column per stage
        for stage in PIPELINE_STAGES:
            accent = STAGE_COLORS.get(stage, C["ACCENT"])

            col = tk.Frame(self._kanban_inner, bg=C["BG"], width=COL_W)
            col.pack(side="left", fill="y", padx=(0, 8), pady=8)
            col.pack_propagate(False)

            # Column header
            col_header = tk.Frame(col, bg=accent, height=40)
            col_header.pack(fill="x")
            col_header.pack_propagate(False)

            tk.Label(col_header, text=stage,
                     bg=accent, fg=C["ON_DARK"],
                     font=(FONT_FAMILY, 10, "bold"),
                     wraplength=COL_W - 30,
                     anchor="w").pack(side="left", padx=8, pady=6)

            count_lbl = tk.Label(col_header, text="0",
                                  bg=accent, fg=C["ON_DARK"],
                                  font=(FONT_FAMILY, 10, "bold"))
            count_lbl.pack(side="right", padx=6)
            self._stage_count_labels[stage] = count_lbl

            # Scrollable cards area
            cards_canvas = tk.Canvas(col, bg=C["BG"], highlightthickness=0)
            cards_vsb    = ttk.Scrollbar(col, orient="vertical",
                                          command=cards_canvas.yview)
            cards_canvas.configure(yscrollcommand=cards_vsb.set)
            cards_vsb.pack(side="right", fill="y")
            cards_canvas.pack(side="left", fill="both", expand=True)

            cards_inner = tk.Frame(cards_canvas, bg=C["BG"])
            win = cards_canvas.create_window((0, 0), window=cards_inner, anchor="nw")

            cards_inner.bind("<Configure>", lambda e, c=cards_canvas: c.configure(
                scrollregion=c.bbox("all")))
            cards_canvas.bind("<Configure>", lambda e, c=cards_canvas, w=win: c.itemconfig(
                w, width=e.width))

            self._stage_card_frames[stage] = (cards_inner, CARD_LEFT.get(stage, C["ACCENT"]))

        self._render_pipeline()

    def _render_pipeline(self):
        if not self._stage_card_frames:
            return
        # Group cards by stage
        by_stage: dict = {s: [] for s in PIPELINE_STAGES}
        for card in self._pipeline_cards:
            s = card.get("stage", "Not Contacted")
            if s in by_stage:
                by_stage[s].append(card)

        for stage in PIPELINE_STAGES:
            cards_inner, left_color = self._stage_card_frames[stage]
            for w in cards_inner.winfo_children():
                w.destroy()
            cards = by_stage[stage]
            for card in cards:
                self._make_pipeline_card(cards_inner, card, stage, left_color)
            if stage in self._stage_count_labels:
                self._stage_count_labels[stage].configure(text=str(len(cards)))

    def _make_pipeline_card(self, parent, card: dict,
                            stage: str, left_color: str):
        card_id = card["id"]

        outer = tk.Frame(parent, bg=C["BORDER"])
        outer.pack(fill="x", padx=6, pady=(6, 0))

        accent_bar = tk.Frame(outer, bg=left_color, width=3)
        accent_bar.pack(side="left", fill="y")

        inner = tk.Frame(outer, bg=C["WHITE"], padx=6, pady=6)
        inner.pack(side="left", fill="both", expand=True)

        # Top row: name + remove button
        top = tk.Frame(inner, bg=C["WHITE"])
        top.pack(fill="x")

        tk.Label(top, text=card["name"],
                 bg=C["WHITE"], fg=C["TEXT"],
                 font=(FONT_FAMILY, 10, "bold"),
                 anchor="w", wraplength=110,
                 justify="left").pack(side="left", fill="x", expand=True)

        remove_btn = tk.Button(top, text="×",
                                bg=C["WHITE"], fg=C["TEXT2"],
                                font=(FONT_FAMILY, 12),
                                relief="flat", bd=0,
                                padx=2, pady=0, cursor="hand2")
        remove_btn.configure(
            command=lambda cid=card_id: self._pipeline_remove(cid))
        remove_btn.pack(side="right")

        # Bottom row: city + move button
        bot = tk.Frame(inner, bg=C["WHITE"])
        bot.pack(fill="x", pady=(2, 0))

        city = card.get("city", "")
        tk.Label(bot, text=city,
                 bg=C["WHITE"], fg=C["TEXT2"],
                 font=(FONT_FAMILY, 9), anchor="w").pack(side="left")

        move_btn = tk.Button(bot, text="→",
                              bg=C["WHITE"], fg=C["ACCENT"],
                              font=(FONT_FAMILY, 11, "bold"),
                              relief="flat", bd=0,
                              padx=2, pady=0, cursor="hand2")
        move_btn.pack(side="right")
        move_btn.configure(
            command=lambda cid=card_id, s=stage, b=move_btn: \
                self._show_move_menu(cid, s, b))

    def _show_move_menu(self, card_id: str, current_stage: str, button: tk.Widget):
        menu = tk.Menu(self, tearoff=0,
                       bg=C["WHITE"], fg=C["TEXT"],
                       activebackground=C["ACCENT"],
                       activeforeground=C["ON_DARK"],
                       font=(FONT_FAMILY, 13))
        for stage in PIPELINE_STAGES:
            if stage != current_stage:
                menu.add_command(
                    label=stage,
                    command=lambda s=stage, cid=card_id: self._pipeline_move(cid, s))
        x = button.winfo_rootx()
        y = button.winfo_rooty() + button.winfo_height()
        menu.tk_popup(x, y)

    def _pipeline_add(self, row: tuple, stage: str = "Not Contacted"):
        name  = row[COL_IDX["Business Name"]]
        email = row[COL_IDX["Email"]]
        for card in self._pipeline_cards:
            if card["name"] == name and card["email"] == email:
                return
        card_id = f"{name}_{email}_{int(time.time() * 1000)}"
        self._pipeline_cards.append({
            "id":       card_id,
            "name":     name,
            "city":     row[COL_IDX["City"]],
            "email":    email,
            "industry": row[COL_IDX["Industry"]],
            "stage":    stage,
        })
        save_pipeline(self._pipeline_cards)
        self._render_pipeline()

    def _pipeline_move(self, card_id: str, new_stage: str):
        for card in self._pipeline_cards:
            if card["id"] == card_id:
                card["stage"] = new_stage
                break
        save_pipeline(self._pipeline_cards)
        self._render_pipeline()

    def _pipeline_remove(self, card_id: str):
        self._pipeline_cards = [
            c for c in self._pipeline_cards if c["id"] != card_id]
        save_pipeline(self._pipeline_cards)
        self._render_pipeline()

# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    os.makedirs(EXPORTS, exist_ok=True)
    app = NTDApp()
    app.mainloop()

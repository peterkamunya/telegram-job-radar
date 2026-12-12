
import os
import time
import sqlite3
import logging
import hashlib
import requests
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

# ==========================================
# TELEGRAM JOB RADAR
# ==========================================

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

CHECK_INTERVAL = 300  # Check every 5 minutes
DATABASE = "job_radar.db"

KEYWORDS = [
    "AI trainer", "AI training", "AI evaluator",
    "AI model evaluator", "LLM evaluator",
    "data annotator", "video annotator",
    "image annotator", "data labeling",
    "machine learning", "Python", "C++",
    "software engineer", "coding expert",
    "code reviewer", "programming",
    "online writer", "content writer",
    "technical writer", "copywriter",
    "proofreader", "editor", "transcription",
    "Swahili", "voice recording"
]

# Platforms you asked to exclude
EXCLUDED = [
    "afterquery", "mercor", "micro1",
    "outlier", "alignerr", "mindrift",
    "deccan ai", "workada"
]

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

session = requests.Session()
session.headers.update({
    "User-Agent": "TelegramJobRadar/1.0"
})


# ==========================================
# DATABASE: PREVENT DUPLICATE ALERTS
# ==========================================

def setup_database():
    with sqlite3.connect(DATABASE) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS seen_jobs (
                job_id TEXT PRIMARY KEY,
                title TEXT,
                date_found TEXT
            )
        """)


def already_seen(job_id):
    with sqlite3.connect(DATABASE) as db:
        result = db.execute(
            "SELECT 1 FROM seen_jobs WHERE job_id = ?",
            (job_id,)
        ).fetchone()
        return result is not None


def save_job(job_id, title):
    with sqlite3.connect(DATABASE) as db:
        db.execute(
            "INSERT OR IGNORE INTO seen_jobs VALUES (?, ?, ?)",
            (
                job_id,
                title,
                datetime.now(timezone.utc).isoformat()
            )
        )


# ==========================================
# FILTER MATCHING JOBS
# ==========================================

def matches_job(title, description):
    text = f"{title} {description}".lower()

    if any(word in text for word in EXCLUDED):
        return False

    return any(word.lower() in text for word in KEYWORDS)


def make_job_id(title, url):
    value = f"{title}|{url}".encode("utf-8")
    return hashlib.sha256(value).hexdigest()


# ==========================================
# TELEGRAM NOTIFICATIONS
# ==========================================

def send_telegram(message):
    if not BOT_TOKEN or not CHAT_ID:
        logging.error(
            "Telegram credentials are missing. "
            "Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID."
        )
        return False

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    try:
        response = session.post(
            url,
            data={
                "chat_id": CHAT_ID,
                "text": message,
                "disable_web_page_preview": True
            },
            timeout=20
        )
        response.raise_for_status()

        if not response.json().get("ok"):
            logging.error("Telegram rejected the message.")
            return False

        return True

    except requests.RequestException as error:
        logging.error("Telegram error: %s", error)
        return False


# ==========================================
# PROCESS JOB LISTINGS
# ==========================================

def process_job(title, company, description, url, source):
    if not title or not url:
        return

    if not matches_job(title, description):
        return

    job_id = make_job_id(title, url)

    if already_seen(job_id):
        return

    message = (
        "🚨 NEW JOB MATCH FOUND!\n\n"
        f"💼 Position: {title}\n"
        f"🏢 Company: {company or 'Not specified'}\n"
        f"🌐 Source: {source}\n\n"
        f"🔗 Apply / View: {url}\n\n"
        "Check the eligibility and application deadline."
    )

    if send_telegram(message):
        save_job(job_id, title)
        logging.info("New job alert sent: %s", title)


# ==========================================
# SOURCE 1: REMOTE OK
# ==========================================

def check_remoteok():
    url = "https://remoteok.com/api"

    try:
        response = session.get(url, timeout=30)
        response.raise_for_status()
        jobs = response.json()

        for job in jobs:
            if not isinstance(job, dict) or not job.get("position"):
                continue

            process_job(
                job.get("position", ""),
                job.get("company", ""),
                job.get("description", ""),
                job.get("url", ""),
                "Remote OK"
            )

    except Exception as error:
        logging.warning("Remote OK check failed: %s", error)


# ==========================================
# SOURCE 2: REMOTIVE
# ==========================================

def check_remotive():
    url = "https://remotive.com/api/remote-jobs"

    try:
        response = session.get(url, timeout=30)
        response.raise_for_status()

        for job in response.json().get("jobs", []):
            process_job(
                job.get("title", ""),
                job.get("company_name", ""),
                job.get("description", ""),
                job.get("url", ""),
                "Remotive"
            )

    except Exception as error:
        logging.warning("Remotive check failed: %s", error)


# ==========================================
# SOURCE 3: JOBICY
# ==========================================

def check_jobicy():
    url = "https://jobicy.com/api/v2/remote-jobs"

    try:
        response = session.get(
            url,
            params={"count": 50},
            timeout=30
        )
        response.raise_for_status()

        for job in response.json().get("jobs", []):
            process_job(
                job.get("jobTitle", ""),
                job.get("companyName", ""),
                job.get("jobDescription", ""),
                job.get("url", ""),
                "Jobicy"
            )

    except Exception as error:
        logging.warning("Jobicy check failed: %s", error)


# ==========================================
# SOURCE 4: WE WORK REMOTELY RSS
# ==========================================

def check_weworkremotely():
    url = "https://weworkremotely.com/categories/remote-programming-jobs.rss"

    try:
        response = session.get(url, timeout=30)
        response.raise_for_status()

        root = ET.fromstring(response.content)

        for item in root.findall(".//item"):
            title = item.findtext("title", default="")
            link = item.findtext("link", default="")
            description = item.findtext("description", default="")

            process_job(
                title,
                "",
                description,
                link,
                "We Work Remotely"
            )

    except Exception as error:
        logging.warning("We Work Remotely check failed: %s", error)


# ==========================================
# RUN ALL SOURCES
# ==========================================

def poll_once():
    logging.info("Checking job sources...")

    check_remoteok()
    check_remotive()
    check_jobicy()
    check_weworkremotely()

    logging.info("Job search cycle completed.")


def main():
    if not BOT_TOKEN or not CHAT_ID:
        print("ERROR: Telegram credentials are not configured.")
        print("Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID first.")
        return

    setup_database()

    print("===================================")
    print("       TELEGRAM JOB RADAR")
    print("===================================")
    print("Monitoring AI, annotation, coding and writing jobs.")
    print("Checking every 5 minutes.")
    print("Press CTRL + C to stop.")
    print("===================================")

    while True:
        try:
            poll_once()
            time.sleep(CHECK_INTERVAL)

        except KeyboardInterrupt:
            print("\nJob Radar stopped.")
            break

        except Exception as error:
            logging.exception("Unexpected error: %s", error)
            time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()

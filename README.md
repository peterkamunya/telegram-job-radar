**# telegram-job-radar

Python Telegram bot and remote-task radar that polls public job feeds, filters for remote-only AI/annotation/engineering roles, and classifies alerts with TF-IDF.

## Features

- **Remote-only filtering:** Skips onsite, hybrid, and in-office listings and focuses on AI training, annotation, evaluation, coding, and writing tasks.
- **Configurable polling:** Supports 15-second rapid checks (`remote_task_radar.py`) or longer scheduled loops (`job_radar.py`) with per-cycle send caps to reduce Telegram flood limits.
- **Deduplication & state:** Tracks already-sent items locally (`job_radar.db` / `seen_tasks.json`) so alerts do not repeat on every tick.
- **TF-IDF matching:** Uses `scikit-learn` (`TfidfVectorizer` + `cosine_similarity`) to score or route incoming prompts and task titles.
- **Environment-based secrets:** Reads `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` from environment variables rather than hardcoding credentials.

## Project Structure

```text
telegram-job-radar/
├── job_radar.py           # Main scheduled job-source poller and Telegram alerter
├── remote_task_radar.py   # 15-second remote-only task radar variant
├── platform_script.py     # Platform-specific polling helper
├── old_platform.py        # Legacy feed experiment
├── .gitignore             # Excludes local DBs, caches, venvs, and .env files
└── README.md
**

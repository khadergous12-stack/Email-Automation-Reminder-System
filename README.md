# 📧 Email Automation & Reminder System

> A production-grade Python automation system for scheduling, personalizing, and tracking emails — with a full Streamlit dashboard.

[![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B?logo=streamlit)](https://streamlit.io)
[![SQLite](https://img.shields.io/badge/DB-SQLite-003B57?logo=sqlite)](https://sqlite.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

---

## 🎯 What Is This Project?

The **Email Automation & Reminder System** is a complete Python application that:

- 📂 Reads contacts and campaigns from CSV/JSON data files
- ✉️ Personalizes email templates with Jinja2 and Markdown
- ⏰ Schedules one-off and recurring reminders (using RFC 5545 RRULE)
- 📬 Sends emails via SMTP (Gmail or any provider)
- 📊 Tracks delivery status (sent, failed, scheduled)
- 📋 Generates CSV reports
- 🚀 Provides an advanced Streamlit dashboard for full management

---

## 🏭 Industry Relevance

| Role | Use Case |
|------|----------|
| **HR Teams** | Interview reminders, onboarding welcome emails |
| **Educators** | Assignment deadlines, class session alerts |
| **Sales Teams** | Follow-up sequences, payment reminders |
| **Operations** | Daily standup nudges, SLA alerts |
| **Startups** | Drip campaigns, webinar reminders |

---

## ✨ Features

- ✅ Contact management with unsubscribe support
- ✅ Jinja2 + Markdown email templating
- ✅ One-off and recurring reminders (RRULE: daily, weekly, monthly)
- ✅ SMTP sending with TLS/SSL support
- ✅ **Dry-run mode** — safe testing without real sends
- ✅ SQLite database with full ORM (SQLAlchemy)
- ✅ Idempotent scheduling (no duplicate sends)
- ✅ Detailed logging to file + console
- ✅ CSV report generation
- ✅ Advanced Streamlit dashboard with Plotly charts
- ✅ Unit tests with pytest
- ✅ Environment variable-based credential management

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.10+ |
| Database | SQLite + SQLAlchemy ORM |
| Templating | Jinja2 + Markdown |
| Email | smtplib (SMTP_SSL / STARTTLS) |
| Scheduling | RRULE (dateutil) + custom ticker |
| Dashboard | Streamlit + Plotly |
| Data | Pandas + CSV/JSON |
| Testing | pytest |
| Config | python-dotenv |

---

## 📁 Folder Structure

```
Email-Automation-Reminder-System/
│
├── data/                    # Input data files
│   ├── contacts.csv         # Contact list
│   ├── campaigns.csv        # Campaign definitions
│   ├── reminders.csv        # Reminder schedule
│   └── templates.json       # Email templates
│
├── src/                     # Core modules
│   ├── __init__.py
│   ├── models.py            # SQLAlchemy ORM models
│   ├── mailer.py            # SMTP sending engine
│   ├── renderer.py          # Jinja2 + Markdown renderer
│   ├── scheduler.py         # Scheduling + dispatch logic
│   └── utils.py             # Logging, reporting, seeding
│
├── tests/                   # Unit tests
│   └── test_system.py
│
├── db/                      # SQLite database (auto-created)
├── outputs/                 # Generated CSV reports
├── logs/                    # Run logs
├── docs/                    # Documentation assets
├── images/                  # Screenshots
│
├── dashboard.py             # Streamlit dashboard
├── main.py                  # CLI entry point
├── run_worker.py            # Background worker loop
│
├── requirements.txt
├── .env.example             # Credential template (safe to commit)
├── .gitignore
└── README.md
```

---

## ⚙️ Setup Instructions

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/Email-Automation-Reminder-System.git
cd Email-Automation-Reminder-System
```

### 2. Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Mac/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

```bash
# Copy the example file
cp .env.example .env

# Edit .env with your credentials (never commit this file)
```

`.env` file:
```
SMTP_HOST=smtp.gmail.com
SMTP_PORT=465
SMTP_USER=your_gmail@gmail.com
SMTP_PASS=your_app_password
```

> 💡 **Gmail Users:** Enable 2FA → Generate App Password at https://myaccount.google.com/apppasswords

---

## 🚀 How to Run

### Option A: Streamlit Dashboard (Recommended)

```bash
streamlit run dashboard.py
```

Opens at http://localhost:8501 — full interactive dashboard.

### Option B: CLI — Dry-Run (Single Tick)

```bash
python main.py
```

### Option C: CLI — Live SMTP (Single Tick)

```bash
python main.py --live
```

### Option D: Continuous Worker Loop

```bash
python run_worker.py              # dry-run
python run_worker.py --live       # real sends
python run_worker.py --tick 30    # 30s interval
```

### Option E: Seed Database Only

```bash
python main.py --seed
```

### Option F: Generate Report Only

```bash
python main.py --report
```

### Option G: Run Tests

```bash
pytest tests/ -v
```

---

## 🔄 Workflow

```
contacts.csv + templates.json + reminders.csv
         ↓
    [Seeder] → SQLite DB
         ↓
    [Scheduler] checks due reminders every tick
         ↓
    [Renderer] personalizes Jinja2 + Markdown → HTML
         ↓
    [Mailer] sends via SMTP (or simulates in dry-run)
         ↓
    [Logger] records sent/failed status
         ↓
    [Reporter] generates CSV + Streamlit analytics
```

---

## 🧪 Dry-Run Mode

Dry-run mode lets you test the full system **without sending real emails**.

- All emails are simulated and logged
- Database is updated as if sends happened
- Dashboard shows full analytics
- No SMTP credentials required

Toggle dry-run in the sidebar of the dashboard, or use:
```bash
python main.py          # dry-run by default
python main.py --live   # real sends
```

---

## 📊 Sample Output

**Terminal (dry-run tick):**
```
2025-08-01 09:00:01 [INFO] ⏰ Tick at 2025-08-01 09:00:01 UTC
2025-08-01 09:00:01 [INFO] [Scheduler] Planned message for 'Python Class Tonight' → contact c001
2025-08-01 09:00:01 [INFO] [DRY-RUN] 📧 Would send → TO: arjun.sharma@example.com | SUBJECT: Reminder: Arjun Sharma, your Python session starts at 7 PM tonight!
2025-08-01 09:00:01 [INFO] ✅ Done — Planned=3 | Sent=3 | Failed=0
```

**Generated Report CSV:**
```
message_id,contact_name,contact_email,campaign_name,subject,status,scheduled_at_utc,...
abc123,Arjun Sharma,arjun.sharma@example.com,Python Bootcamp Reminders,...,sent,...
```

---

## 🔁 RRULE Examples

| Pattern | RRULE |
|---------|-------|
| Daily at 9 AM | `FREQ=DAILY;BYHOUR=9;BYMINUTE=0` |
| Every Monday | `FREQ=WEEKLY;BYDAY=MO` |
| Mon, Wed, Fri | `FREQ=WEEKLY;BYDAY=MO,WE,FR` |
| 1st of month | `FREQ=MONTHLY;BYMONTHDAY=1` |
| Weekdays | `FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR` |

---

## 🔒 Security Notes

- ✅ Credentials stored in `.env` — never committed to Git
- ✅ `.env` is in `.gitignore`
- ✅ `.env.example` provided as a safe template
- ✅ Unsubscribe flag respected — no emails to opted-out contacts
- ✅ Domain allowlist for dev/test environments

---

## 🎓 Learning Outcomes

After building this project, you will understand:

- Python modular application architecture
- SQLAlchemy ORM (models, sessions, queries)
- Email rendering (Jinja2 templating + Markdown-to-HTML)
- SMTP authentication and sending (Gmail App Passwords)
- Cron-like scheduling with RRULE
- Logging and error handling in production systems
- Streamlit for building data dashboards
- Plotly for interactive charts
- GitHub best practices (gitignore, env.example, commit hygiene)

---

## 📅 Day-wise Build Plan

| Day | Task | Commit Message |
|-----|------|----------------|
| Day 1 | Setup, venv, folder structure | `chore: initial project setup` |
| Day 2 | CSV data + templates | `feat: add sample contacts and email templates` |
| Day 3 | Renderer + mailer modules | `feat: implement Jinja2 renderer and SMTP mailer` |
| Day 4 | Scheduler + RRULE support | `feat: add scheduler with RRULE recurrence` |
| Day 5 | Logging + reports | `feat: add logging and CSV report generation` |
| Day 6 | Streamlit dashboard | `feat: advanced Streamlit dashboard with Plotly` |
| Day 7 | Tests + README + cleanup | `docs: final README, tests, GitHub ready` |

---

## 🎤 Interview Preparation

**Q: Explain your project.**
> I built a complete Email Automation & Reminder System in Python. It reads contact and campaign data from CSV files, personalizes email templates using Jinja2 and Markdown, schedules reminders with one-off and recurring RRULE patterns, sends emails through SMTP with Gmail, and tracks all delivery statuses in a SQLite database. There's a Streamlit dashboard for real-time monitoring, and a dry-run mode for safe testing without real sends.

**Q: What problem does it solve?**
> Manual follow-ups, missed reminders, and repetitive email tasks. It automates everything from scheduling to delivery to reporting.

**Q: What is RRULE and why did you use it?**
> RRULE is an RFC 5545 standard for recurring calendar events. I used `dateutil.rrule` to support patterns like "every Monday" or "daily at 9 AM" without hardcoding logic.

**Q: How did you handle security?**
> Credentials go in `.env` which is gitignored. I also implemented an unsubscribe flag, domain allowlisting in dev mode, and dry-run by default.

---

## 📌 GitHub Repository Info

- **Repo Name:** `email-automation-reminder-system`
- **Description:** Python email automation system with SMTP, SQLite, RRULE scheduling, and Streamlit dashboard
- **Tags:** `python`, `automation`, `email`, `streamlit`, `smtp`, `scheduler`, `sqlite`, `pandas`, `jinja2`

---

## 📄 License

MIT License — free to use, modify, and share.

---

*Built as a Python course project demonstrating automation engineering, backend systems, and data observability.*

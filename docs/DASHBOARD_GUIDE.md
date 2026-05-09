# Email Automation & Reminder System — Dashboard Input Guide

## What to Enter in Each Section

---

## ⚙️ Settings (top expandable panel)

| Field | What to enter | Example |
|-------|--------------|---------|
| Dry-Run Mode | Toggle ON for testing (no real emails sent), OFF for production | ON while testing |
| SMTP Host | Your email provider's SMTP server | `smtp.gmail.com` |
| SMTP User | Your sender email address | `youremail@gmail.com` |
| SMTP Password | App password (NOT your login password) | Gmail → Settings → App Passwords |

> **Gmail tip**: Go to Google Account → Security → 2-Step Verification → App Passwords → generate one for "Mail".

---

## 📋 Contacts

**Required fields:**
- **Full Name** — Person's display name (e.g. `Arjun Sharma`)
- **Email Address** — Valid email (e.g. `arjun@example.com`)
- **Timezone** — Their local timezone for scheduling (e.g. `Asia/Kolkata`)

You can also **toggle unsubscribe** status from the "All Contacts" tab.

---

## 📝 Templates

**Required fields:**
- **Template Name** — A unique internal identifier (e.g. `Class Reminder`, `Weekly Sync`)
- **Subject Line** — Email subject, can use variables:
  - `{{name}}` → contact's name
  - `{{email}}` → contact's email
  - `{{reminder_title}}` → reminder's title
  - Example: `Hi {{name}}, your session starts at 7 PM tonight!`
- **Body (Markdown)** — Email body using Markdown formatting + same variables
  - `**bold**`, `*italic*`, `- bullet`, `## heading` all work
  - Example:
    ```
    Hi {{name}},

    Your **{{reminder_title}}** is starting soon.

    Please:
    - Join 5 minutes early
    - Keep your notes ready

    — Coach Team
    ```

---

## 📣 Campaigns

A Campaign links a Template + Sender identity. Required:
- **Campaign Name** — Descriptive label (e.g. `Python Bootcamp Q3`)
- **Template** — Pick from your saved templates
- **Sender Name** — Display name for "From" field (e.g. `Coach Ravi`)
- **Sender Email** — From address (e.g. `ravi@bootcamp.com`)

---

## ⏰ Reminders

A Reminder links a Contact + Campaign + schedule. Required:
- **Reminder Title** — What this reminder is about (e.g. `Weekly Python Session`)
- **Contact** — Who receives it (select from your contacts)
- **Campaign** — Which campaign/template to use
- **Start Date & Time (UTC)** — When to first fire. Convert your local time to UTC (IST = UTC+5:30, so 7 PM IST = 13:30 UTC)
- **RRULE** — Optional recurrence rule (or use Quick Presets):
  - Leave blank → one-off email
  - `FREQ=DAILY;BYHOUR=9;BYMINUTE=0;BYSECOND=0` → every day at 9 AM UTC
  - `FREQ=WEEKLY;BYDAY=MO` → every Monday
  - `FREQ=WEEKLY;BYDAY=MO,WE,FR` → Mon, Wed, Fri
  - `FREQ=MONTHLY;BYMONTHDAY=1` → 1st of every month

---

## 🚀 Send Engine

**Manual Tick** — Click "Run Single Tick" to trigger the scheduler right now. It will:
1. Find all active reminders due to fire
2. Create Message records
3. Dispatch emails (or simulate in Dry-Run)

**Custom Time (checkbox)** — Set a past/future date to test if your reminders would have fired then.

**Quick Test Send** — Immediately send a test email to one contact using any template. Good for verifying SMTP credentials and template rendering.

---

## Recommended Setup Order

1. Add **Contacts**
2. Create **Templates** (write your email content)
3. Create **Campaigns** (link template + sender info)
4. Schedule **Reminders** (link contact + campaign + time)
5. Go to **Send Engine** → Run Single Tick
6. Check **Messages** tab to see delivery log
7. View **Reports** for analytics

---

## IST → UTC Time Conversion (quick reference)

| IST | UTC |
|-----|-----|
| 6:00 AM | 12:30 AM |
| 9:00 AM | 3:30 AM |
| 12:00 PM | 6:30 AM |
| 5:00 PM | 11:30 AM |
| 7:00 PM | 1:30 PM |
| 9:00 PM | 3:30 PM |

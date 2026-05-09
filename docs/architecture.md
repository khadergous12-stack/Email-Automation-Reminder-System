# System Architecture

## Text Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    EMAIL AUTOMATION SYSTEM                       │
└─────────────────────────────────────────────────────────────────┘

INPUT LAYER
───────────
  contacts.csv ──┐
  reminders.csv ─┼──► [Seeder / Utils] ──► SQLite DB
  campaigns.csv ─┤         │
  templates.json ┘         │
                           ▼
PROCESSING LAYER      ┌─────────┐
──────────────────    │ SQLite  │
  [Scheduler]   ─────►│   DB   │◄──── [FastQuery / ORM]
      │          reads│         │
      │               └─────────┘
      ▼
  [Renderer]
  Jinja2 + MD → HTML
      │
      ▼
  [Mailer]
  SMTP / DryRun
      │
      ├── ✅ Sent   → update message.status = 'sent'
      └── ❌ Failed → update message.status = 'failed'

OUTPUT LAYER
────────────
  logs/*.log          ← all events
  outputs/*.csv       ← delivery report
  Streamlit Dashboard ← live monitoring

DASHBOARD (Streamlit)
──────────────────────
  ┌──────────────────────────────────────────┐
  │  Sidebar: Settings, Nav, Mode Toggle     │
  ├──────────────────────────────────────────┤
  │  Overview: KPIs + Donut + Timeline       │
  │  Contacts: Table + Add + Unsubscribe     │
  │  Templates: Preview + Create             │
  │  Campaigns: List + Create                │
  │  Reminders: Schedule + RRULE             │
  │  Messages: Log + Filter + Search        │
  │  Send Engine: Manual Tick + Quick Test  │
  │  Reports: Analytics + Export            │
  └──────────────────────────────────────────┘
```

## Data Flow

1. **Seed** — CSV/JSON → SQLAlchemy models → SQLite
2. **Plan** — Scheduler scans active reminders, generates `Message` rows for due fires
3. **Render** — Jinja2 fills `{{name}}` etc. in subject + body_md → markdown → HTML
4. **Send** — Mailer sends via SMTP (or logs in dry-run)
5. **Track** — Message row updated with `status`, `sent_at_utc`, `error`
6. **Report** — Pandas reads messages table → CSV export + Plotly charts

## Idempotency

The scheduler checks for existing `Message` rows with the same `(reminder_id, scheduled_at_utc)` before inserting. This prevents duplicate sends if the worker restarts.

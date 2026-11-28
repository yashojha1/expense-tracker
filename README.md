<div align="center">

# Expense Tracker

**Pull, categorize, report, and email your expenses automatically.**

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![uv](https://img.shields.io/badge/Package%20Manager-uv-DE5FE9?logo=python&logoColor=white)](https://docs.astral.sh/uv/)
[![Node.js](https://img.shields.io/badge/Node.js-18+-339933?logo=nodedotjs&logoColor=white)](https://nodejs.org/)
[![Gmail API](https://img.shields.io/badge/Gmail-API-EA4335?logo=gmail&logoColor=white)](https://developers.google.com/gmail/api)
[![Platform](https://img.shields.io/badge/Platform-macOS%20%7C%20Windows-1F2937)](#-schedule-automated-delivery)

</div>

A reusable Python and web dashboard that pulls transaction alert emails from Gmail, parses and categorizes transactions, generates PDF reports, and sends the report by Gmail. It runs with your own Google account and local credentials.

> **Privacy:** The project processes financial data locally. OAuth credentials, refresh tokens, reports, and CSV data are excluded by `.gitignore` and must not be committed.

## Features

- Gmail alert discovery with configurable sender subjects and start date
- HDFC and ICICI parsing with category rules
- Interactive filterable dashboard
- Daily yesterday-expense PDF report
- Manual PDF download and email from the dashboard
- Fully unattended pull → PDF → Gmail delivery workflow
- Duplicate-send protection
- macOS `launchd` and Windows Task Scheduler installers

## Requirements

- Python 3.12 or newer
- [uv](https://docs.astral.sh/uv/) package manager
- Node.js 18 or newer
- A Google account
- Gmail API access enabled in Google Cloud

## Project Structure

```text
expense-tracker/
├── config/
│   ├── categories.example.json  # Reusable category-rule template
│   └── categories.json          # Your local rules (ignored by Git)
├── data/                     # Local generated CSV, progress, PDFs, logs
├── scripts/                  # macOS and Windows scheduling installers
├── src/expense_tracker/
│   ├── automate.py           # Pull + generate PDF + Gmail delivery
│   ├── categorize.py         # Category rule engine
│   ├── gmail_client.py       # OAuth, Gmail reads, and send delivery
│   ├── mail_server.py        # Loopback-only manual dashboard bridge
│   ├── parse.py              # Bank email parser
│   └── pull.py               # Gmail pull and CSV generation
├── tests/                    # Python tests
├── web/
│   ├── src/data/             # Filters, CSV, reports, and browser storage
│   ├── src/ui/               # Dashboard UI and PDF generation
│   └── test/                 # JavaScript tests
├── .env.example              # Optional reusable environment settings
├── pyproject.toml
└── README.md
```

## 1. Install

```bash
git clone <your-repository-url>
cd expense-tracker
uv sync
cd web
npm install
cd ..
```

Run Python tests and web tests:

```bash
uv run pytest
cd web
npm test
npm run build
cd ..
```

## 2. Configure Google OAuth

1. Open Google Cloud Console.
2. Create or select a project.
3. Enable the **Gmail API**.
4. Configure the OAuth consent screen.
5. Add the Google account as a test user if the app remains in testing mode.
6. Create **OAuth client ID** credentials with application type **Desktop app**.
7. Download the JSON file.
8. Save it as `credentials.json` in the project root.

The application requests only:

- `gmail.readonly` — to discover and read alert messages
- `gmail.send` — to deliver PDF reports

The first successful authorization creates `token.json`. It is a refresh credential and is ignored by Git. Never upload or share it.

## 3. Configure Your Mail Account and Bank Alerts

Defaults are included for HDFC and ICICI alert subjects. Override them with environment variables without changing source code.

Copy the example file as a reminder of available settings:

```bash
cp .env.example .env
```

The application does not automatically load every `.env` file. Export the variables in your shell or scheduler before running it.

macOS/Linux:

```bash
export EXPENSE_TRACKER_START_DATE=2026/01/01
export EXPENSE_TRACKER_GMAIL_SUBJECTS='A payment was made using your Credit Card||You have done a UPI txn'
export EXPENSE_TRACKER_MAIL_TO=you@example.com
```

Windows PowerShell:

```powershell
$env:EXPENSE_TRACKER_START_DATE='2026/01/01'
$env:EXPENSE_TRACKER_GMAIL_SUBJECTS='A payment was made using your Credit Card||You have done a UPI txn'
$env:EXPENSE_TRACKER_MAIL_TO='you@example.com'
```

Subject alternatives are separated with `||`. `EXPENSE_TRACKER_MAIL_TO` is optional; if omitted, reports are sent to the authenticated Gmail account.

### Custom file locations

All paths are optional:

| Variable | Purpose |
|---|---|
| `EXPENSE_TRACKER_ROOT` | Project root |
| `EXPENSE_TRACKER_CREDENTIALS` | OAuth desktop credential JSON |
| `EXPENSE_TRACKER_TOKEN` | Saved OAuth refresh token |
| `EXPENSE_TRACKER_DATA_DIR` | Generated reports and progress |
| `EXPENSE_TRACKER_OUTPUT_CSV` | Main transactions CSV |
| `EXPENSE_TRACKER_WEB_CSV` | Dashboard transactions CSV |
| `EXPENSE_TRACKER_RULES_FILE` | Shared category JSON |
| `EXPENSE_TRACKER_START_DATE` | Earliest Gmail search date |
| `EXPENSE_TRACKER_GMAIL_SUBJECTS` | Subject alternatives separated by `||` |
| `EXPENSE_TRACKER_MAIL_TO` | Optional report recipient |

## 4. Pull Bank Alerts

```bash
uv run expense-pull
```

The command:

- Lists matching Gmail messages after the configured start date
- Downloads only metadata and snippets
- Parses transactions
- Applies category rules
- Writes `data/transactions.csv`
- Copies the CSV to `web/public/transactions.csv`
- Writes progress to `data/progress.json`

The first authorization opens a browser. Later runs refresh the credential automatically.

## 5. Run the Dashboard

```bash
cd web
npm run dev
```

Open `http://localhost:5173`.

The dashboard can:

- Load generated or user-selected CSV files
- Filter and sort transactions
- Override categories locally
- Export edited CSV data
- Generate and download yesterday's PDF

## 6. Manual PDF Email

For the dashboard's **Yesterday PDF** button, start the loopback-only mail bridge:

```bash
uv run expense-mail-server
```

Keep the dashboard running, then click **Yesterday PDF**. The bridge validates the PDF filename and date and sends the exact generated attachment. It listens only on `127.0.0.1:8787` and does not expose Gmail delivery to other machines.

## 7. Automated Daily Delivery

The recommended scheduled workflow does not require the dashboard or manual mail server:

```bash
uv run expense-daily-report
```

It performs this pipeline:

1. Pull the latest Gmail alerts.
2. Select yesterday's local transactions.
3. Generate a PDF.
4. Send it through Gmail.
5. Save `data/reports/expense-report-YYYY-MM-DD.pdf`.
6. Write a delivery marker to prevent duplicate delivery.

Force an intentional resend:

```bash
uv run expense-daily-report --force
```

The first scheduled run may require one interactive OAuth authorization. After refresh credentials are created, scheduled runs are unattended.

## 8. Schedule on macOS

Install a launchd job for 6:00 AM:

```bash
uv sync
uv run python scripts/install_daily_report_job.py --hour 6 --minute 0
```

Set a custom recipient:

```bash
uv run python scripts/install_daily_report_job.py --hour 6 --minute 0 --recipient you@example.com
```

Remove the job:

```bash
launchctl bootout "gui/$(id -u)" "$HOME/Library/LaunchAgents/com.expense-tracker.daily-report.plist"
rm "$HOME/Library/LaunchAgents/com.expense-tracker.daily-report.plist"
```

View status and logs:

```bash
launchctl print "gui/$(id -u)/com.expense-tracker.daily-report"
tail -n 50 data/logs/daily-report.log
```

## 9. Schedule on Windows

From PowerShell on Windows:

```powershell
uv sync
uv run python scripts/install_daily_report_job_windows.py --hour 06:00
```

Set a custom recipient:

```powershell
uv run python scripts/install_daily_report_job_windows.py --hour 06:00 --recipient you@example.com
```

The installer creates the `ExpenseTracker-DailyReport` Task Scheduler task. Manage it with:

```powershell
Get-ScheduledTask -TaskName ExpenseTracker-DailyReport
Start-ScheduledTask -TaskName ExpenseTracker-DailyReport
Unregister-ScheduledTask -TaskName ExpenseTracker-DailyReport
```

Check the task log at:

```text
data/logs/daily-report.log
```

## Category Configuration

Create your local configuration from the reusable template:

```bash
cp config/categories.example.json config/categories.json
```

Then edit `config/categories.json` to add your merchants and preferred categories. `config/categories.json` is retained locally but ignored by Git, while `categories.example.json` is committed as a safe starting point.

Rules are tested from top to bottom and the first keyword match wins. Place narrow rules above broader rules.

```bash
uv run pytest
uv run expense-pull
```

## Security Practices

- Keep `credentials.json` and `token.json` out of Git.
- Restrict OAuth consent to the accounts that own the data.
- Use a separate Google Cloud project/client for public forks.
- Keep the manual mail bridge on loopback only.
- Avoid logs containing OAuth tokens or message snippets.
- Treat generated PDF, CSV, and report directories as sensitive data.
- Revoke OAuth access in Google Account permissions if a credential is no longer used.

## License

Add your preferred license before publishing this repository.

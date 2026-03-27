import os
import sqlite3
import yaml
import argparse
from pathlib import Path

# Try to import psycopg2 for Postgres support
try:
    import psycopg2
    HAS_PSYCOPG2 = True
except ImportError:
    HAS_PSYCOPG2 = False

def create_vault_structure(vault_path):
    """Creates the Obsidian vault folder structure for Bronze-Platinum tiers."""
    folders = [
        "Inbox", "Needs_Action", "In_Progress", "Plans", 
        "Done", "Pending_Approval", "Logs", "Accounting", 
        "Briefings", "Tickets"
    ]
    print(f"Initializing Obsidian Vault at: {vault_path}")
    for folder in folders:
        (vault_path / folder).mkdir(parents=True, exist_ok=True)

def create_initial_files(vault_path):
    """Creates initial Markdown files with CRM and Business logic."""
    
    # Dashboard.md
    dashboard_content = """# AI Employee Dashboard
## CRM Real-time Stats
- **Open Tickets:** 0
- **Resolved (24h):** 0
- **Customer Sentiment:** ⚖️ Neutral (3.5/5.0)
- **Revenue Processed (MTD):** PKR 0

## System Status
- **Reasoning Engine:** Gemini
- **Active Channels:** Gmail, WhatsApp, Web, Filesystem
- **Last Sync:** Never

## Active Plans
- [[Plans/]]
"""
    (vault_path / "Dashboard.md").write_text(dashboard_content, encoding='utf-8')

    # Company_Handbook.md
    handbook_content = """# Company Handbook - Rules of Engagement
## CRM Triage & Priority
- **P0 (Critical):** Payment issues, broken access, "asap", "urgent".
- **P1 (High):** Invoice requests, new leads.
- **P2 (Medium):** General support, feedback.

## Rules
1. **Always be polite.** Use professional greetings.
2. **Approval Gate:** Payments > PKR 50,000 MUST be moved to `Pending_Approval/`.
3. **Escalation:** If a ticket has > 3 interactions without resolution, flag for Human.
4. **Logging:** Every automated response must be logged in `Logs/`.
"""
    (vault_path / "Company_Handbook.md").write_text(handbook_content, encoding='utf-8')

    # Business_Goals.md
    goals_content = """# Business Goals - Q1 Metrics
| Metric | Goal | Current | Status |
| :--- | :--- | :--- | :--- |
| Avg Response Time | < 15 mins | N/A | ⚪ |
| Resolution Rate | > 85% | 0% | ⚪ |
| Revenue Target | PKR 1.5M | PKR 0 | ⚪ |
| Sentiment Score | > 4.5/5 | 3.5 | ⚪ |

## Key Objectives
- [ ] Fully automate Invoice generation via MCP.
- [ ] Connect WhatsApp Business API (Twilio).
- [ ] Implement Monday Morning Briefings.
"""
    (vault_path / "Business_Goals.md").write_text(goals_content, encoding='utf-8')

def setup_database(db_url):
    """Initializes the CRM database (SQLite/Postgres)."""
    print(f"Setting up database: {db_url}")
    
    schema = [
        """CREATE TABLE IF NOT EXISTS customers (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL
        );""",
        """CREATE TABLE IF NOT EXISTS tickets (
            id SERIAL PRIMARY KEY,
            customer_id INTEGER REFERENCES customers(id),
            channel TEXT,
            status TEXT DEFAULT 'open',
            priority TEXT DEFAULT 'medium',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );""",
        """CREATE TABLE IF NOT EXISTS messages (
            id SERIAL PRIMARY KEY,
            ticket_id INTEGER REFERENCES tickets(id),
            content TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );"""
    ]

    if db_url.startswith("postgresql://"):
        if not HAS_PSYCOPG2:
            print("Error: psycopg2 not installed. Falling back to SQLite for local init.")
            db_url = "sqlite:///crm.db"
        else:
            try:
                conn = psycopg2.connect(db_url)
                with conn.cursor() as cur:
                    for statement in schema:
                        cur.execute(statement)
                conn.commit()
                conn.close()
                return
            except Exception as e:
                print(f"Postgres Error: {e}. Check if DB is running.")
                return

    # SQLite fallback
    db_path = db_url.replace("sqlite:///", "")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    for statement in schema:
        stmt = statement.replace("SERIAL PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT")
        cursor.execute(stmt)
    conn.commit()
    conn.close()

def create_configs(vault_path, db_url):
    """Generates .env and .gitignore."""
    
    # .env
    env_content = f"""# --- AI EMPLOYEE CONFIGURATION ---

# 1. SYSTEM PATHS & MODES
VAULT_PATH={vault_path.absolute()}
DB_URL={db_url}
REASONING_ENGINE=gemini
POLL_INTERVAL=60
QUEUE_NAME=ticket_queue

# 2. CHANNEL ENABLING (true/false)
ENABLE_GMAIL=true
ENABLE_WHATSAPP=true
ENABLE_FILESYSTEM=true

# 3. TRIAGE & PRIORITY
# Comma-separated list of keywords that trigger HIGH priority
TRIAGE_HIGH=urgent,payment,asap,immediate,emergency,broken,help

# 4. REDIS CONFIG (Optional, falls back to file-based queue if unavailable)
REDIS_HOST=localhost
REDIS_PORT=6379

# 5. GOOGLE GMAIL API
# Path to credentials.json (download from Google Cloud Console)
GMAIL_CREDENTIALS_FILE=credentials.json
# token.json will be generated automatically after first login

# 6. WHATSAPP CONFIG
# Mode: 'playwright' (scrapes WhatsApp Web) or 'twilio' (official API)
WHATSAPP_MODE=playwright

# 7. TWILIO CONFIG (Required for 'twilio' mode or 'reply_whatsapp' tool)
TWILIO_SID=
TWILIO_AUTH_TOKEN=
TWILIO_WHATSAPP_NUMBER=

# 8. EMAIL SENDING (For 'send_email' tool via MCP)
EMAIL_USER=
EMAIL_PASS=

# 9. LLM API KEYS
GEMINI_API_KEY=
CLAUDE_API_KEY=

# 10. APP SETTINGS
API_PORT=3456
API_HOST=127.0.0.1
"""
    Path(".env").write_text(env_content)

    # .gitignore
    gitignore = """
.env
token.json
credentials.json
__pycache__/
*.db
whatsapp_session/
node_modules/
"""
    Path(".gitignore").write_text(gitignore.strip())

    # Docker Compose
    docker_compose = """
version: '3.8'
services:
  db:
    image: postgres:15
    environment:
      POSTGRES_USER: user
      POSTGRES_PASSWORD: pass
      POSTGRES_DB: crm_db
    ports:
      - "5432:5432"
  redis:
    image: redis:alpine
    ports:
      - "6379:6379"
"""
    Path("docker-compose.yaml").write_text(docker_compose.strip())

def main():
    parser = argparse.ArgumentParser(description="AI Employee FTE Setup")
    parser.add_argument("--path", default="AI_Employee_Vault", help="Vault path")
    parser.add_argument("--db", default="sqlite:///crm.db", help="Database URL")
    args = parser.parse_args()

    vault_path = Path(args.path)
    
    create_vault_structure(vault_path)
    create_initial_files(vault_path)
    setup_database(args.db)
    create_configs(vault_path, args.db)

    print("\n" + "="*40)
    print("      AI EMPLOYEE SETUP COMPLETE")
    print("="*40)
    print("\nNext Steps:")
    print("1. Install Dependencies:")
    print("   pip install pyyaml python-dotenv psycopg2-binary schedule fastapi uvicorn")
    print("2. Setup APIs:")
    print("   - Place 'credentials.json' in root for Gmail.")
    print("   - Fill '.env' with Twilio/Gemini keys.")
    print("3. Start the system:")
    print("   python orchestrator.py")
    print("\nHappy Hacking! 🚀")

if __name__ == "__main__":
    main()

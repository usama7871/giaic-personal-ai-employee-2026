import os
import sqlite3
import subprocess
import logging
from datetime import datetime
from pathlib import Path
import schedule
import time

# Configuration
VAULT_PATH = Path(os.getenv("VAULT_PATH", "./AI_Employee_Vault"))
DB_URL = os.getenv("DB_URL", "sqlite:///crm.db").replace("sqlite:///", "")
REASONING_ENGINE = os.getenv("REASONING_ENGINE", "gemini")

def get_crm_stats():
    """Queries CRM DB for ticket counts and basic sentiment."""
    try:
        db_path = DB_URL.replace("sqlite:///", "")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Resolved Tickets
        cursor.execute("SELECT COUNT(*) FROM tickets WHERE status = 'done'")
        resolved_count = cursor.fetchone()[0]
        
        # Simple NLP Sentiment (Basic Mock)
        cursor.execute("SELECT content FROM messages")
        messages = [m[0].lower() for m in cursor.fetchall()]
        positive = sum(1 for m in messages if any(word in m for word in ['happy', 'thanks', 'great', 'resolved']))
        negative = sum(1 for m in messages if any(word in m for word in ['bad', 'slow', 'angry', 'error']))
        
        total = positive + negative
        sentiment_score = (positive / total * 5) if total > 0 else 3.5
        
        conn.close()
        return resolved_count, round(sentiment_score, 1)
    except Exception as e:
        print(f"CRM DB Query Error: {e}")
        return 0, 3.0

def get_accounting_data():
    """Reads /Accounting files to sum up processed payments."""
    revenue = 0
    accounting_dir = VAULT_PATH / "Accounting"
    if accounting_dir.exists():
        for file in accounting_dir.glob("*.md"):
            # Mock logic: search for PKR or Amount in files
            content = file.read_text()
            if "Amount:" in content:
                try:
                    # Very simple extraction
                    line = [l for l in content.split("\n") if "Amount:" in l][0]
                    amount = int(''.join(filter(str.isdigit, line)))
                    revenue += amount
                except:
                    pass
    return revenue

def generate_briefing():
    """Core logic to aggregate data and prompt LLM for a briefing."""
    print(f"Generating Briefing for {datetime.now().strftime('%Y-%m-%d')}...")
    
    resolved, sentiment = get_crm_stats()
    revenue = get_accounting_data()
    
    # Summarize Done Tickets
    done_dir = VAULT_PATH / "Done"
    done_summaries = [f.name for f in done_dir.glob("*.md")][:10] # Top 10
    
    prompt = f"""
Analyze the following AI Employee performance data and generate a professional CEO Briefing:
- **Revenue Processed:** PKR {revenue}
- **Tickets Resolved:** {resolved}
- **Average Sentiment Score:** {sentiment}/5.0
- **Recent Completed Tasks:** {', '.join(done_summaries)}

Instructions:
1. Create a markdown table with: Metric, Value.
2. Analyze bottlenecks (e.g., if sentiment is low or revenue is high).
3. Provide 3 strategic suggestions for next week.
4. Output should be ready for /Briefings folder.
"""

    try:
        # Call LLM Engine CLI
        cmd = [REASONING_ENGINE, "ask", prompt]
        briefing_content = subprocess.check_output(cmd, text=True)
        
        # Save to Vault
        date_str = datetime.now().strftime("%Y-%m-%d")
        briefing_file = VAULT_PATH / "Briefings" / f"{date_str}_Briefing.md"
        briefing_file.parent.mkdir(parents=True, exist_ok=True)
        briefing_file.write_text(briefing_content)
        
        print(f"Briefing saved: {briefing_file}")
        
        # Optional: Send via MCP (Simulation)
        print("[MCP ACTION]: send_email(to='ceo@example.com', subject='Daily Briefing', body='Briefing Attached')")
        
    except Exception as e:
        print(f"Briefing Generation Failed: {e}")

def run_schedule():
    """Adaptable scheduling logic."""
    # Example: Run every Monday at 9:00 AM
    schedule.every().monday.at("09:00").do(generate_briefing)
    # Also run once immediately for testing
    generate_briefing()

    print("Briefing Scheduler active. Waiting for next trigger...")
    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == "__main__":
    print("\n--- AI Employee Briefing Generator ---")
    print("Dependencies: pip install schedule")
    run_schedule()

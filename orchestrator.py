import os
import time
import threading
import queue
import uuid
import sqlite3
import subprocess
from pathlib import Path
from dotenv import load_dotenv

# Import Watchers
from gmail_watcher import GmailWatcher
from whatsapp_watcher import WhatsAppWatcher
from filesystem_watcher import FilesystemWatcher

load_dotenv()

class Orchestrator:
    def __init__(self):
        self.update_queue = queue.Queue()
        self.stop_event = threading.Event()
        self.db_url = os.getenv("DB_URL", "sqlite:///crm.db").replace("sqlite:///", "")
        self.db_conn = sqlite3.connect(self.db_url, check_same_thread=False)
        self.vault_path = Path(os.getenv("VAULT_PATH", "./AI_Employee_Vault"))
        self.reasoning_engine = os.getenv("REASONING_ENGINE", "gemini")
        self._ensure_vault_dirs()

    def _ensure_vault_dirs(self):
        folders = ["Inbox", "Needs_Action", "In_Progress", "Done", "Plans", "Logs", "Pending_Approval"]
        for folder in folders:
            (self.vault_path / folder).mkdir(parents=True, exist_ok=True)

    def start_watchers(self):
        """Initializes and starts all channel watchers in separate threads."""
        watchers = []
        
        # Conditional watcher initialization based on config/env
        if os.getenv("ENABLE_GMAIL", "true").lower() == "true":
            try:
                watchers.append(GmailWatcher())
            except Exception as e:
                print(f"Failed to start GmailWatcher: {e}")

        if os.getenv("ENABLE_WHATSAPP", "true").lower() == "true":
            try:
                watchers.append(WhatsAppWatcher())
            except Exception as e:
                print(f"Failed to start WhatsAppWatcher: {e}")

        if os.getenv("ENABLE_FILESYSTEM", "true").lower() == "true":
            try:
                watchers.append(FilesystemWatcher(drop_dir=self.vault_path / "Inbox"))
            except Exception as e:
                print(f"Failed to start FilesystemWatcher: {e}")

        for watcher in watchers:
            # Patch the watcher's process_updates to push to our queue
            # Note: BaseWatcher uses _push_to_queue which uses Redis or File.
            # Here we are overriding the run behavior to push to the local orchestrator queue
            # for immediate processing if preferred, or we can just let it use the unified queue.
            # To keep it "more functioning", let's make it more unified.
            
            # If we want the orchestrator to process them immediately:
            original_push = watcher.push_to_queue
            def custom_push(item):
                original_push(item) # Still push to Redis/File
                self.update_queue.put(item) # Also put in local queue for immediate orchestration
            
            watcher._push_to_queue = custom_push
            
            thread = threading.Thread(target=watcher.run, daemon=True, name=f"Thread-{watcher.name}")
            thread.start()
            print(f"Started {watcher.name} watcher thread.")

    def run(self):
        """Main orchestrator loop."""
        self.start_watchers()
        print(f"Orchestrator running with {self.reasoning_engine} reasoning engine...")
        
        while not self.stop_event.is_set():
            try:
                # Wait for an update from any channel
                item = self.update_queue.get(timeout=1)
                self.process_item(item)
                self.update_queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                print(f"Orchestrator error: {e}")

    def process_item(self, item):
        """Creates a ticket and initiates the reasoning loop."""
        ticket_id = item.get('id', str(uuid.uuid4())[:8])
        file_name = f"TICKET_{ticket_id}.md"
        file_path = self.vault_path / "Needs_Action" / file_name

        print(f"Processing new {item['type']} request: {ticket_id}")

        # 1. Create the markdown file in Needs_Action
        content = f"""---
id: {ticket_id}
source: {item['type']}
from: {item.get('from', 'Unknown')}
priority: {item.get('priority', 'medium')}
status: pending
---
# Ticket: {item.get('subject', 'No Subject')}
**Content:**
{item.get('content') or item.get('content_snippet')}

## Suggested Plan
- [ ] Analyze request
- [ ] Execute action via MCP
"""
        file_path.write_text(content)

        # 2. Start Reasoning Loop (Ralph Wiggum mode)
        self.reasoning_loop(ticket_id, file_path)

    def reasoning_loop(self, ticket_id, file_path):
        """Iterative reasoning loop until task is complete or max iterations reached."""
        max_iterations = 5
        current_path = file_path

        for i in range(max_iterations):
            print(f"  [Iteration {i+1}/{max_iterations}] Reasoning for {ticket_id}...")
            
            # Move to In_Progress on first iteration
            if i == 0:
                new_path = self.vault_path / "In_Progress" / current_path.name
                os.rename(current_path, new_path)
                current_path = new_path

            # Call external reasoning engine (Simulated call to Gemini/Claude CLI)
            # In a real app, this would be: subprocess.run([self.reasoning_engine, "process", str(current_path)])
            result = self._simulate_llm_reasoning(current_path)

            if "<COMPLETE>" in result or "status: done" in result.lower():
                print(f"  Task {ticket_id} marked as COMPLETE.")
                final_path = self.vault_path / "Done" / current_path.name
                os.rename(current_path, final_path)
                self._update_db_status(ticket_id, "done")
                break
            
            time.sleep(2) # Throttle loop

    def _simulate_llm_reasoning(self, file_path):
        """Mock LLM interaction logic."""
        # This simulates the LLM reading the file and deciding to 'complete' it
        # Real logic would involve reading the handbook and calling MCP tools
        return "<COMPLETE> Action executed successfully."

    def _update_db_status(self, ticket_id, status):
        cursor = self.db_conn.cursor()
        cursor.execute("UPDATE tickets SET status = ? WHERE id = ?", (status, ticket_id))
        self.db_conn.commit()

if __name__ == "__main__":
    # Create Dockerfile
    dockerfile_content = """
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    curl \\
    gnupg \\
    && curl -sL https://deb.nodesource.com/setup_18.x | bash - \\
    && apt-get install -y nodejs \\
    && rm -rf /var/lib/apt/lists/*

# Install Playwright dependencies
RUN pip install playwright && playwright install-deps

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Run the app
CMD ["python", "orchestrator.py"]
"""
    Path("Dockerfile").write_text(dockerfile_content.strip())
    
    # Run Orchestrator
    orchestrator = Orchestrator()
    try:
        orchestrator.run()
    except KeyboardInterrupt:
        print("Shutting down...")
        orchestrator.stop_event.set()

import unittest
import os
import sqlite3
import time
import shutil
import uuid
from pathlib import Path
from orchestrator import Orchestrator

# Configuration for testing
TEST_VAULT = Path("./Test_Vault")
TEST_DB = "test_crm.db"

class TestAIEmployeeIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Setup a clean test environment."""
        if TEST_VAULT.exists():
            shutil.rmtree(TEST_VAULT)
        TEST_VAULT.mkdir()
        
        # Initialize Test DB
        conn = sqlite3.connect(TEST_DB)
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE IF NOT EXISTS tickets (id TEXT PRIMARY KEY, status TEXT)")
        conn.commit()
        conn.close()

    def setUp(self):
        # Patch environment for Orchestrator
        os.environ["VAULT_PATH"] = str(TEST_VAULT)
        os.environ["DB_URL"] = f"sqlite:///{TEST_DB}"
        self.orchestrator = Orchestrator()

    def test_filesystem_to_done_workflow(self):
        """Simulate a file drop and verify it reaches the 'Done' folder and DB is updated."""
        ticket_id = "TEST_FS_001"
        inbox_dir = TEST_VAULT / "Inbox"
        inbox_dir.mkdir(exist_ok=True)
        
        test_file = inbox_dir / f"test_{ticket_id}.txt"
        test_file.write_text("Urgent: Refund requested for order #123")

        # 1. Simulate the Watcher detecting the file
        item = {
            'id': ticket_id,
            'type': 'file',
            'from': 'Local User',
            'content': 'Refund requested for order #123',
            'priority': 'high'
        }
        
        # 2. Process the item
        self.orchestrator.process_item(item)

        # 3. Verify Filesystem Transitions
        # Needs_Action -> In_Progress -> Done (Orchestrator handles this)
        done_path = TEST_VAULT / "Done" / f"TICKET_{ticket_id}.md"
        self.assertTrue(done_path.exists(), "Ticket should be moved to Done folder")

        # 4. Verify DB Status
        conn = sqlite3.connect(TEST_DB)
        cursor = conn.cursor()
        cursor.execute("SELECT status FROM tickets WHERE id = ?", (ticket_id,))
        row = cursor.fetchone()
        self.assertEqual(row[0], "done", "DB status should be 'done'")
        conn.close()

    def test_mock_email_triage(self):
        """Verify that a mock email update is correctly triaged into Needs_Action."""
        email_item = {
            'id': 'EMAIL_MOCK_123',
            'type': 'gmail',
            'from': 'client@example.com',
            'subject': 'Help needed',
            'content': 'How do I reset my password?',
            'priority': 'medium'
        }
        
        self.orchestrator.process_item(email_item)
        
        # In_Progress because reasoning loop starts immediately
        ip_path = TEST_VAULT / "In_Progress" / f"TICKET_EMAIL_MOCK_123.md"
        self.assertTrue(ip_path.exists())

    @classmethod
    def tearDownClass(cls):
        """Clean up test artifacts."""
        if TEST_VAULT.exists():
            shutil.rmtree(TEST_VAULT)
        if os.path.exists(TEST_DB):
            os.remove(TEST_DB)

if __name__ == "__main__":
    print("\n--- Running AI Employee Integration Tests ---")
    unittest.main()

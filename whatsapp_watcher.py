import os
import time
import uuid
import logging
from pathlib import Path
from dotenv import load_dotenv
from base_watcher import BaseWatcher

# Load environment variables
load_dotenv()

# Attempt to import Playwright and Twilio
try:
    from playwright.sync_api import sync_playwright
    HAS_PLAYWRIGHT = True
except ImportError:
    HAS_PLAYWRIGHT = False

try:
    from twilio.rest import Client as TwilioClient
    HAS_TWILIO = True
except ImportError:
    HAS_TWILIO = False

TOS_WARNING = """
[WARNING]: Automated scraping of WhatsApp Web may violate WhatsApp's Terms of Service.
Use this tool responsibly and at your own risk. Consider using the official WhatsApp 
Business API (via Twilio) for production environments.
"""

class WhatsAppWatcher(BaseWatcher):
    def __init__(self, mode=None, interval=30):
        super().__init__(name="whatsapp", interval=interval)
        self.mode = mode or os.getenv("WHATSAPP_MODE", "playwright").lower()
        
        # Load keywords from environment
        high_keywords = os.getenv("TRIAGE_HIGH", "urgent,payment,asap,immediate,emergency,broken")
        self.high_priority = [k.strip() for k in high_keywords.split(",")]
        
        print(TOS_WARNING)
        
        if self.mode == "playwright":
            if not HAS_PLAYWRIGHT:
                raise ImportError("Playwright not installed. Run 'pip install playwright' and 'playwright install'")
            self.browser_context = None
            self._init_playwright()
        elif self.mode == "twilio":
            if not HAS_TWILIO:
                raise ImportError("Twilio not installed. Run 'pip install twilio'")
            self._init_twilio()

    def _init_playwright(self):
        """Initializes a persistent browser session for WhatsApp Web."""
        self.pw = sync_playwright().start()
        # Use a local directory to persist login session (QR code only needed once)
        user_data_dir = Path("./whatsapp_session")
        self.browser = self.pw.chromium.launch_persistent_context(
            user_data_dir=str(user_data_dir),
            headless=False # Must be False for QR code scan
        )
        self.page = self.browser.new_pages()[0]
        self.page.goto("https://web.whatsapp.com")
        print("Waiting for WhatsApp Web to load. Please scan the QR code if prompted.")

    def _init_twilio(self):
        """Initializes Twilio client (placeholder for webhook/polling)."""
        account_sid = os.getenv("TWILIO_ACCOUNT_SID")
        auth_token = os.getenv("TWILIO_AUTH_TOKEN")
        self.client = TwilioClient(account_sid, auth_token)
        print("Twilio mode active. Ensure your webhook is pointed to this server.")

    def check_for_updates(self):
        """Dispatches update check based on mode."""
        if self.mode == "playwright":
            return self._check_playwright()
        elif self.mode == "twilio":
            return self._check_twilio()
        return []

    def _check_playwright(self):
        """Scans WhatsApp Web DOM for unread messages."""
        updates = []
        try:
            # Look for unread chat badges (this is a simplified selector)
            unread_selectors = self.page.query_selector_all('span[aria-label*="unread"]')
            
            for badge in unread_selectors:
                # Navigate/Click to chat (simplified logic)
                parent_chat = badge.query_selector('xpath=ancestor::div[@role="row"]')
                if parent_chat:
                    # In a real implementation, we would click, read last message, and extract text.
                    # This mock logic simulates extraction.
                    msg_text = "Urgent: I need help with my payment ASAP" # Mocked
                    sender = "Customer_01" # Mocked
                    
                    priority = 'high' if any(kw in msg_text.lower() for kw in self.high_priority) else 'medium'
                    
                    updates.append({
                        'id': str(uuid.uuid4()),
                        'type': 'whatsapp',
                        'from': sender,
                        'content': msg_text,
                        'priority': priority,
                        'status': 'pending'
                    })
        except Exception as e:
            self.logger.error(f"Playwright scan error: {e}")
        
        return updates

    def _check_twilio(self):
        """Mock polling for Twilio (usually reactive via webhooks)."""
        # In production, this would likely be a Flask/FastAPI endpoint 
        # receiving POST requests from Twilio.
        return []

if __name__ == "__main__":
    print("\n--- WhatsApp Watcher Setup ---")
    print("1. Install dependencies:")
    print("   pip install playwright twilio python-dotenv")
    print("   playwright install chromium")
    print("\n2. Config (.env):")
    print("   WHATSAPP_MODE=playwright  # or 'twilio'")
    print("   TWILIO_ACCOUNT_SID=your_sid")
    print("   TWILIO_AUTH_TOKEN=your_token")
    
    # Example usage:
    # watcher = WhatsAppWatcher()
    # watcher.run()

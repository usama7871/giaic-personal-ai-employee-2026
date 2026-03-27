import threading
import time
from unified_ingest import ingestor

class BaseWatcher:
    def __init__(self, name, interval=60):
        self.name = name
        self.interval = interval
        self.stop_event = threading.Event()

    def run(self):
        print(f"Starting {self.name} watcher...")
        while not self.stop_event.is_set():
            try:
                self.check()
            except Exception as e:
                print(f"Error in {self.name} watcher: {e}")
            time.sleep(self.interval)

    def check(self):
        raise NotImplementedError

    def push_to_queue(self, data):
        data['source'] = self.name
        ingestor.push(data)

    def stop(self):
        self.stop_event.set()

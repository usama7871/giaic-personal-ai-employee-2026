import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from config import config
from base_watcher import BaseWatcher
import shutil

class Handler(FileSystemEventHandler):
    def __init__(self, callback):
        self.callback = callback

    def on_created(self, event):
        if not event.is_directory:
            self.callback(event.src_path)

class FilesystemWatcher(BaseWatcher):
    def __init__(self):
        super().__init__("filesystem", interval=0)
        self.watch_dir = config.vault_path / "Inbox"
        self.watch_dir.mkdir(parents=True, exist_ok=True)
        self.observer = Observer()

    def run(self):
        print(f"Starting {self.name} watcher on {self.watch_dir}...")
        event_handler = Handler(self.process_file)
        self.observer.schedule(event_handler, str(self.watch_dir), recursive=False)
        self.observer.start()
        try:
            while not self.stop_event.is_set():
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop_event.set()
        finally:
            self.observer.stop()
            self.observer.join()

    def process_file(self, file_path_str):
        path = path(file_path_str)
        # Ignore hidden files or the queue directory itself
        if "queue" in str(path) or path.name.startswith("."):
            return

        print(f"New file detected: {path}")
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            
            self.push_to_queue({
                "type": "file",
                "content": content,
                "filename": path.name,
                "subject": f"File: {path.name}"
            })
            
            # Move processed file to 'Updates'
            updates_dir = config.vault_path / "Updates"
            updates_dir.mkdir(exist_ok=True, parents=True)
            shutil.move(str(path), str(updates_dir / path.name))
            
        except Exception as e:
            print(f"Error processing file {path}: {e}")

    def check(self):
        pass # Not used since we use watchdog observer
